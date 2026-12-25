
from pathlib import Path
import duckdb

BASE = Path(__file__).resolve().parents[1]
DB_PATH = BASE / "data" / "processed" / "tomato_ads.duckdb"
OUTPUT_PATH = BASE / "data" / "processed" / "city_week_panel.csv"

con = duckdb.connect(str(DB_PATH), read_only=True)

query = """
WITH weekly_orders AS (
    SELECT
        city,
        CAST(DATE_TRUNC('week', CAST(order_ts AS DATE)) AS DATE)
            AS week_start,
        SUM(
            CASE WHEN status = 'delivered'
                 THEN items_value_inr ELSE 0 END
        ) AS gmv_inr,
        COUNT(*) FILTER (
            WHERE status = 'delivered'
        ) AS delivered_orders
    FROM fact_orders
    GROUP BY 1, 2
),

weekly_sessions AS (
    SELECT
        city,
        CAST(DATE_TRUNC('week', CAST(d.date_key AS DATE)) AS DATE)
        AS week_start,
        SUM(sessions) AS total_sessions
    FROM fact_sessions f
    JOIN dim_date d
        ON f.date_key = d.date_key
    GROUP BY 1, 2
)

SELECT
    o.city,
    o.week_start,
    o.gmv_inr,
    o.delivered_orders,
    COALESCE(s.total_sessions, 0) AS total_sessions,
    CASE
        WHEN o.city IN ('Bengaluru', 'Chennai', 'Hyderabad', 'Pune')
        THEN 1 ELSE 0
    END AS treatment_group,
    CASE
        WHEN o.week_start >= DATE '2026-06-01'
        THEN 1 ELSE 0
    END AS post_period
FROM weekly_orders o
LEFT JOIN weekly_sessions s
    ON o.city = s.city
    AND o.week_start = s.week_start
WHERE o.week_start >= DATE '2026-04-06'
  AND o.week_start <= DATE '2026-07-20'
ORDER BY o.city, o.week_start;
"""

df = con.execute(query).fetchdf()
con.close()

OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
df.to_csv(OUTPUT_PATH, index=False)

print("DiD dataset created successfully!")
print("Rows:", len(df))
print("Cities:", df["city"].nunique())
print("Weeks:", df["week_start"].nunique())
print("\nTreatment group:")
print(df.groupby("treatment_group")["city"].nunique())

print("\nDate range:")
print(df["week_start"].min(), "to", df["week_start"].max())

print("\nSample data:")
print(df.head(12).to_string(index=False))

