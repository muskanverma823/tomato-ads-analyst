
from pathlib import Path
import duckdb

BASE = Path(__file__).resolve().parents[1]
DB_PATH = BASE / "data" / "processed" / "tomato_ads.duckdb"


def run_tests():

    con = duckdb.connect(str(DB_PATH), read_only=True)

    passed = 0
    failed = 0

    def check(test_name, query):
        nonlocal passed, failed

        result = con.execute(query).fetchone()[0]

        if result == 0:
            print(f"PASS: {test_name}")
            passed += 1
        else:
            print(f"FAIL: {test_name} | Problem rows: {result}")
            failed += 1

    print("\n========== DATA QUALITY TESTS ==========\n")

    # 1. Primary key uniqueness
    unique_checks = {
        "dim_restaurant": "restaurant_id",
        "dim_campaign": "campaign_id",
        "fact_orders": "order_id",
        "fact_ad_clicks": "click_id"
    }

    for table, column in unique_checks.items():
        check(
            f"{table}.{column} is unique",
            f"""
            SELECT COUNT(*) - COUNT(DISTINCT {column})
            FROM {table}
            """
        )

    # 2. Not-null checks
    not_null_checks = {
        "dim_restaurant": ["restaurant_id"],
        "dim_campaign": ["campaign_id", "restaurant_id"],
        "fact_orders": ["order_id", "restaurant_id", "order_ts"],
        "fact_ad_clicks": [
            "click_id", "restaurant_id", "campaign_id", "click_ts"
        ],
        "fact_impressions": ["campaign_id", "date_key"],
        "fact_sessions": ["city", "date_key"],
        "fact_calendar": ["city", "date_key"]
    }

    for table, columns in not_null_checks.items():
        for column in columns:
            check(
                f"{table}.{column} is not null",
                f"""
                SELECT COUNT(*)
                FROM {table}
                WHERE {column} IS NULL
                """
            )

    # 3. Foreign key relationship checks

    relationships = [
        (
            "Orders -> Restaurants",
            """
            SELECT COUNT(*)
            FROM fact_orders f
            LEFT JOIN dim_restaurant d
                ON f.restaurant_id = d.restaurant_id
            WHERE d.restaurant_id IS NULL
            """
        ),
        (
            "Campaigns -> Restaurants",
            """
            SELECT COUNT(*)
            FROM dim_campaign c
            LEFT JOIN dim_restaurant r
                ON c.restaurant_id = r.restaurant_id
            WHERE r.restaurant_id IS NULL
            """
        ),
        (
            "Clicks -> Restaurants",
            """
            SELECT COUNT(*)
            FROM fact_ad_clicks f
            LEFT JOIN dim_restaurant d
                ON f.restaurant_id = d.restaurant_id
            WHERE d.restaurant_id IS NULL
            """
        ),
        (
            "Clicks -> Campaigns",
            """
            SELECT COUNT(*)
            FROM fact_ad_clicks f
            LEFT JOIN dim_campaign c
                ON f.campaign_id = c.campaign_id
            WHERE c.campaign_id IS NULL
            """
        ),
        (
            "Impressions -> Campaigns",
            """
            SELECT COUNT(*)
            FROM fact_impressions f
            LEFT JOIN dim_campaign c
                ON f.campaign_id = c.campaign_id
            WHERE c.campaign_id IS NULL
            """
        ),
        (
            "Sessions -> Cities",
            """
            SELECT COUNT(*)
            FROM fact_sessions f
            LEFT JOIN dim_city d
                ON f.city = d.city
            WHERE d.city IS NULL
            """
        ),
        (
            "Calendar -> Cities",
            """
            SELECT COUNT(*)
            FROM fact_calendar f
            LEFT JOIN dim_city d
                ON f.city = d.city
            WHERE d.city IS NULL
            """
        )
    ]

    for name, query in relationships:
        check(name, query)

    # 4. Date dimension relationships

    date_tables = [
        "fact_orders",
        "fact_ad_clicks",
        "fact_impressions",
        "fact_sessions",
        "fact_calendar"
    ]

    for table in date_tables:
        check(
            f"{table} -> dim_date",
            f"""
            SELECT COUNT(*)
            FROM {table} f
            LEFT JOIN dim_date d
                ON f.date_key = d.date_key
            WHERE d.date_key IS NULL
            """
        )


    
    # 5. Business rule validations

    check(
        "Order statuses are valid",
        """
        SELECT COUNT(*)
        FROM fact_orders
        WHERE status NOT IN (
            'delivered',
            'cancelled',
            'payment_failed'
        )
        OR status IS NULL
        """
    )

    check(
        "Order item values are non-negative",
        """
        SELECT COUNT(*)
        FROM fact_orders
        WHERE items_value_inr < 0
           OR items_value_inr IS NULL
        """
    )

    check(
        "Delivery fees are non-negative",
        """
        SELECT COUNT(*)
        FROM fact_orders
        WHERE delivery_fee_inr < 0
        OR delivery_fee_inr IS NULL
        """
    )

    check(
        "Discounts are non-negative",
        """
        SELECT COUNT(*)
        FROM fact_orders
        WHERE discount_inr < 0
        OR discount_inr IS NULL
        """
    )

    check(
        "Ad click costs are positive",
        """
        SELECT COUNT(*)
        FROM fact_ad_clicks
        WHERE cost_inr <= 0
           OR cost_inr IS NULL
        """
    )

    check(
        "Viewable impressions do not exceed total impressions",
        """
        SELECT COUNT(*)
        FROM fact_impressions
        WHERE viewable_impressions > impressions
           OR impressions < 0
           OR viewable_impressions < 0
        """
    )

    check(
        "Sessions are non-negative",
        """
        SELECT COUNT(*)
        FROM fact_sessions
        WHERE sessions < 0
        """
    )
    

    print("\n========== TEST SUMMARY ==========")
    print("Passed:", passed)
    print("Failed:", failed)

    con.close()

    if failed > 0:
        raise AssertionError(
            f"{failed} data quality tests failed."
        )

    print("\nAll data quality tests passed!")


if __name__ == "__main__":
    run_tests()
