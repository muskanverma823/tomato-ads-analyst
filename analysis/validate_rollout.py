
from pathlib import Path
import duckdb

BASE = Path(__file__).resolve().parents[1]
DB_PATH = BASE / "data" / "processed" / "tomato_ads.duckdb"

con = duckdb.connect(str(DB_PATH), read_only=True)

# 1. City-wise order coverage
print("\n" + "=" * 65)
print("CITY-WISE ORDER COVERAGE")
print("=" * 65)

orders_query = """
SELECT
    city,
    MIN(CAST(order_ts AS DATE)) AS first_order_date,
    MAX(CAST(order_ts AS DATE)) AS last_order_date,
    COUNT(*) AS total_orders
FROM fact_orders
GROUP BY city
ORDER BY city;
"""

print(con.execute(orders_query).fetchdf().to_string(index=False))


# 2. City-wise campaign start dates
print("\n" + "=" * 65)
print("CAMPAIGN START DATES BY CITY")
print("=" * 65)

campaign_query = """
SELECT
    r.city,
    MIN(c.start_date) AS first_campaign_start,
    COUNT(DISTINCT c.campaign_id) AS total_campaigns
FROM dim_campaign c
JOIN dim_restaurant r
    ON c.restaurant_id = r.restaurant_id
GROUP BY r.city
ORDER BY r.city;
"""

print(con.execute(campaign_query).fetchdf().to_string(index=False))

con.close()
