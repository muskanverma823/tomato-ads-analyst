import duckdb
import pandas as pd
from itertools import permutations

DB_PATH = "data/processed/tomato_ads.duckdb"
con = duckdb.connect(DB_PATH, read_only=True)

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
weekly_orders AS (
    SELECT
        d.dataset_week AS week_number,
        o.city,
        COUNT(*) AS delivered_orders,
        SUM(o.items_value_inr) AS gmv_inr
    FROM fact_orders o
    JOIN date_map d ON o.date_key = d.date_key
    WHERE o.status = 'delivered'
      AND d.dataset_week IN (20, 21)
    GROUP BY 1, 2
),
weekly_sessions AS (
    SELECT
        d.dataset_week AS week_number,
        s.city,
        SUM(s.sessions) AS total_sessions
    FROM fact_sessions s
    JOIN date_map d ON s.date_key = d.date_key
    WHERE d.dataset_week IN (20, 21)
    GROUP BY 1, 2
)
SELECT
    o.week_number,
    o.city,
    o.delivered_orders,
    o.gmv_inr,
    s.total_sessions
FROM weekly_orders o
LEFT JOIN weekly_sessions s
    ON o.week_number = s.week_number
   AND o.city = s.city
ORDER BY o.week_number, o.city
"""

df = con.execute(query).fetchdf()
con.close()

if df["total_sessions"].isna().any() or (df["total_sessions"] <= 0).any():
    raise ValueError("Missing or invalid city-week sessions.")

df["conversion_rate"] = df["delivered_orders"] / df["total_sessions"]
df["aov_inr"] = df["gmv_inr"] / df["delivered_orders"]

print("\nCITY-WISE WEEKLY METRICS")
print(df.round(4).to_string(index=False))

national = (
    df.groupby("week_number")
    .agg(
        total_sessions=("total_sessions", "sum"),
        delivered_orders=("delivered_orders", "sum"),
        gmv_inr=("gmv_inr", "sum")
    )
    .reset_index()
)

national["conversion_rate"] = national["delivered_orders"] / national["total_sessions"]
national["aov_inr"] = national["gmv_inr"] / national["delivered_orders"]

print("\nALL-INDIA WEEKLY METRICS")
print(national.round(4).to_string(index=False))

w20 = national[national.week_number == 20].iloc[0]
w21 = national[national.week_number == 21].iloc[0]

factors = {
    "Traffic": (w20.total_sessions, w21.total_sessions),
    "Conversion": (w20.conversion_rate, w21.conversion_rate),
    "AOV": (w20.aov_inr, w21.aov_inr)
}

contributions = {name: 0.0 for name in factors}

for order in permutations(factors):
    current = {name: factors[name][0] for name in factors}
    previous_gmv = current["Traffic"] * current["Conversion"] * current["AOV"]

    for factor in order:
        current[factor] = factors[factor][1]
        new_gmv = current["Traffic"] * current["Conversion"] * current["AOV"]
        contributions[factor] += (new_gmv - previous_gmv) / 6
        previous_gmv = new_gmv

gmv_change = w21.gmv_inr - w20.gmv_inr

print("\nDATASET WEEK 20 TO 21 GMV CHANGE")
print(f"Week 20 GMV: Rs. {w20.gmv_inr:,.2f}")
print(f"Week 21 GMV: Rs. {w21.gmv_inr:,.2f}")
print(f"GMV change: Rs. {gmv_change:,.2f}")
print(f"GMV change %: {gmv_change / w20.gmv_inr * 100:.2f}%")

print("\nSHAPLEY CONTRIBUTIONS")
for factor, amount in contributions.items():
    print(f"{factor}: Rs. {amount:,.2f}")
print(f"Total explained: Rs. {sum(contributions.values()):,.2f}")

df.to_csv("data/processed/m4_city_week_metrics.csv", index=False)
national.to_csv("data/processed/m4_national_week_metrics.csv", index=False)

pd.DataFrame([
    {"factor": factor, "gmv_contribution_inr": amount}
    for factor, amount in contributions.items()
]).to_csv("data/processed/m4_shapley_decomposition.csv", index=False)

print("\nCorrected M4 decomposition files saved.")
