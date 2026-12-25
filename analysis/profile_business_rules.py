
from pathlib import Path
import duckdb

BASE = Path(__file__).resolve().parents[1]
DB_PATH = BASE / "data" / "processed" / "tomato_ads.duckdb"

con = duckdb.connect(str(DB_PATH), read_only=True)

checks = {
    "Order statuses": """
        SELECT status, COUNT(*) AS records
        FROM fact_orders
        GROUP BY status
        ORDER BY records DESC
    """,

    "Order amount ranges": """
        SELECT
            MIN(items_value_inr),
            MAX(items_value_inr),
            MIN(delivery_fee_inr),
            MAX(delivery_fee_inr),
            MIN(discount_inr),
            MAX(discount_inr)
        FROM fact_orders
    """,

    "Ad click cost range": """
        SELECT MIN(cost_inr), MAX(cost_inr), AVG(cost_inr)
        FROM fact_ad_clicks
    """,

    "Impression validation": """
        SELECT
            COUNT(*) AS total_rows,
            SUM(CASE WHEN impressions < 0 THEN 1 ELSE 0 END)
                AS negative_impressions,
            SUM(CASE WHEN viewable_impressions < 0 THEN 1 ELSE 0 END)
                AS negative_viewable,
            SUM(CASE WHEN viewable_impressions > impressions
                THEN 1 ELSE 0 END) AS viewable_exceeds_total
        FROM fact_impressions
    """,

    "Session validation": """
        SELECT MIN(sessions), MAX(sessions),
               SUM(CASE WHEN sessions < 0 THEN 1 ELSE 0 END)
        FROM fact_sessions
    """
}

for name, query in checks.items():
    print("\n" + "=" * 55)
    print(name)
    print("=" * 55)

    result = con.execute(query)
    print(result.fetchdf().to_string(index=False))

con.close()
