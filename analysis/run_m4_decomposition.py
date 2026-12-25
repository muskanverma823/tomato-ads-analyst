
import duckdb
import pandas as pd
from itertools import permutations

DB_PATH = "data/processed/tomato_ads.duckdb"

con = duckdb.connect(DB_PATH, read_only=True)

# 1. Get Week 20 and Week 21 metrics by city
query = """
WITH weekly_orders AS (
    SELECT
        d.week_number,
        o.city,
        COUNT(*) AS delivered_orders,
        SUM(o.items_value_inr) AS gmv_inr
    FROM fact_orders o
    JOIN dim_date d
        ON o.date_key = d.date_key
    WHERE o.status = 'delivered'
      AND d.week_number IN (20, 21)
    GROUP BY d.week_number, o.city
),
weekly_sessions AS (
    SELECT
        d.week_number,
        s.city,
        SUM(s.sessions) AS total_sessions
    FROM fact_sessions s
    JOIN dim_date d
        ON s.date_key = d.date_key
    WHERE d.week_number IN (20, 21)
    GROUP BY d.week_number, s.city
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

if df["total_sessions"].isna().any():
    raise ValueError("Some city-week records have missing sessions.")

if (df["total_sessions"] <= 0).any():
    raise ValueError("Sessions must be greater than zero.")

# 2. Calculate metrics
df["conversion_rate"] = (
    df["delivered_orders"] / df["total_sessions"]
)

df["aov_inr"] = (
    df["gmv_inr"] / df["delivered_orders"]
)

print("\nCITY-WISE WEEKLY METRICS")
print("=" * 90)

print(
    df.round(4).to_string(index=False)
)

# 3. National totals
national = (
    df.groupby("week_number")
    .agg(
        total_sessions=("total_sessions", "sum"),
        delivered_orders=("delivered_orders", "sum"),
        gmv_inr=("gmv_inr", "sum")
    )
    .reset_index()
)

national["conversion_rate"] = (
    national["delivered_orders"] /
    national["total_sessions"]
)

national["aov_inr"] = (
    national["gmv_inr"] /
    national["delivered_orders"]
)

print("\nALL-INDIA WEEKLY METRICS")
print("=" * 90)
print(national.round(4).to_string(index=False))

# 4. Compare Week 20 and Week 21
w20 = national[national.week_number == 20].iloc[0]
w21 = national[national.week_number == 21].iloc[0]

factors = {
    "Traffic": (
        w20.total_sessions,
        w21.total_sessions
    ),
    "Conversion": (
        w20.conversion_rate,
        w21.conversion_rate
    ),
    "AOV": (
        w20.aov_inr,
        w21.aov_inr
    )
}

# 5. Shapley decomposition:
# Average each factor's marginal contribution
# across all possible factor-change orders.

factor_names = list(factors.keys())
contributions = {name: 0.0 for name in factor_names}

for order in permutations(factor_names):
    current = {
        name: factors[name][0]
        for name in factor_names
    }

    previous_gmv = (
        current["Traffic"] *
        current["Conversion"] *
        current["AOV"]
    )

    for factor in order:
        current[factor] = factors[factor][1]

        new_gmv = (
            current["Traffic"] *
            current["Conversion"] *
            current["AOV"]
        )

        contributions[factor] += (
            new_gmv - previous_gmv
        ) / 6

        previous_gmv = new_gmv

# 6. Print decomposition
gmv_change = w21.gmv_inr - w20.gmv_inr

print("\nGMV CHANGE: WEEK 20 TO WEEK 21")
print("=" * 90)

print(f"Week 20 GMV: ₹{w20.gmv_inr:,.2f}")
print(f"Week 21 GMV: ₹{w21.gmv_inr:,.2f}")
print(f"GMV change:  ₹{gmv_change:,.2f}")
print(
    f"GMV change %: "
    f"{gmv_change / w20.gmv_inr * 100:.2f}%"
)

print("\nSHAPLEY CONTRIBUTION")
print("-" * 60)

for factor, amount in contributions.items():
    print(f"{factor:15s}: ₹{amount:,.2f}")

print("-" * 60)
print(
    f"{'Total explained':15s}: "
    f"₹{sum(contributions.values()):,.2f}"
)

# 7. Save outputs
df.to_csv(
    "data/processed/m4_city_week_metrics.csv",
    index=False
)

national.to_csv(
    "data/processed/m4_national_week_metrics.csv",
    index=False
)

pd.DataFrame([
    {"factor": factor, "gmv_contribution_inr": amount}
    for factor, amount in contributions.items()
]).to_csv(
    "data/processed/m4_shapley_decomposition.csv",
    index=False
)

print("\nFiles saved successfully:")
print("1. m4_city_week_metrics.csv")
print("2. m4_national_week_metrics.csv")
print("3. m4_shapley_decomposition.csv")
