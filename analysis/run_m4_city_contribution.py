import duckdb
import pandas as pd
from itertools import permutations

con = duckdb.connect("data/processed/tomato_ads.duckdb", read_only=True)

query = """
WITH date_map AS (
    SELECT
        date_key,
        DATE_TRUNC('week', date_key) AS week_start,
        DATE_DIFF(
            'week',
            MIN(DATE_TRUNC('week', date_key)) OVER (),
            DATE_TRUNC('week', date_key)
        ) + 1 AS dataset_week
    FROM dim_date
),
orders AS (
    SELECT
        d.dataset_week,
        o.city,
        COUNT(*) AS orders,
        SUM(o.items_value_inr) AS gmv
    FROM fact_orders o
    JOIN date_map d ON o.date_key = d.date_key
    WHERE o.status = 'delivered'
      AND d.dataset_week IN (20, 21)
    GROUP BY 1, 2
),
sessions AS (
    SELECT
        d.dataset_week,
        s.city,
        SUM(s.sessions) AS sessions
    FROM fact_sessions s
    JOIN date_map d ON s.date_key = d.date_key
    WHERE d.dataset_week IN (20, 21)
    GROUP BY 1, 2
)
SELECT
    o.dataset_week,
    o.city,
    o.orders,
    o.gmv,
    s.sessions
FROM orders o
JOIN sessions s
  ON o.dataset_week = s.dataset_week
 AND o.city = s.city
ORDER BY o.city, o.dataset_week
"""

df = con.execute(query).fetchdf()
con.close()

rows = []

for city in sorted(df.city.unique()):
    city_df = df[df.city == city].set_index("dataset_week")

    w20 = city_df.loc[20]
    w21 = city_df.loc[21]

    factors = {
        "Traffic": (w20.sessions, w21.sessions),
        "Conversion": (
            w20.orders / w20.sessions,
            w21.orders / w21.sessions
        ),
        "AOV": (
            w20.gmv / w20.orders,
            w21.gmv / w21.orders
        )
    }

    contributions = {name: 0.0 for name in factors}

    for order in permutations(factors):
        current = {name: factors[name][0] for name in factors}
        previous = current["Traffic"] * current["Conversion"] * current["AOV"]

        for factor in order:
            current[factor] = factors[factor][1]
            new = current["Traffic"] * current["Conversion"] * current["AOV"]
            contributions[factor] += (new - previous) / 6
            previous = new

    rows.append({
        "city": city,
        "week20_gmv": w20.gmv,
        "week21_gmv": w21.gmv,
        "gmv_change": w21.gmv - w20.gmv,
        "traffic_contribution": contributions["Traffic"],
        "conversion_contribution": contributions["Conversion"],
        "aov_contribution": contributions["AOV"]
    })

result = pd.DataFrame(rows).sort_values("gmv_change")

print("\nCORRECTED CITY-WISE GMV CONTRIBUTION")
print(result.round(2).to_string(index=False))

result.to_csv(
    "data/processed/m4_city_contributions.csv",
    index=False
)

print("\nCorrected city contribution saved.")
