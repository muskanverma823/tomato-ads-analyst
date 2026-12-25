
from pathlib import Path
import duckdb

BASE = Path(__file__).resolve().parents[1]
RAW = BASE / "data" / "raw"
PROCESSED = BASE / "data" / "processed"

DB_PATH = PROCESSED / "tomato_ads.duckdb"
PROCESSED.mkdir(parents=True, exist_ok=True)


def load_csv(con, table_name, file_path):
    path = file_path.as_posix().replace("'", "''")

    con.execute(f"""
        CREATE OR REPLACE TABLE {table_name} AS
        SELECT *
        FROM read_csv_auto('{path}', header = true, sample_size = -1)
    """)


def build_warehouse():

    print("\n========== BUILDING DATA WAREHOUSE ==========\n")

    con = duckdb.connect(str(DB_PATH))

    # 1. Load source tables
    files = {
        "stg_orders": PROCESSED / "orders_clean.csv",
        "stg_clicks": RAW / "ad_clicks.csv",
        "stg_impressions": RAW / "ad_impressions.csv",
        "stg_campaigns": RAW / "campaigns.csv",
        "stg_restaurants": RAW / "restaurants.csv",
        "stg_sessions": RAW / "sessions.csv",
        "stg_calendar": RAW / "calendar.csv"
    }

    for table, path in files.items():
        load_csv(con, table, path)
        print(f"Loaded: {table}")

    # 2. Dimension tables

    con.execute("""
        CREATE OR REPLACE TABLE dim_restaurant AS
        SELECT
            restaurant_id,
            name,
            city,
            cuisine,
            rating,
            avg_item_price,
            CAST(onboarded_at AS DATE) AS onboarded_date
        FROM stg_restaurants
    """)

    con.execute("""
        CREATE OR REPLACE TABLE dim_campaign AS
        SELECT
            campaign_id,
            restaurant_id,
            CAST(start_date AS DATE) AS start_date,
            CAST(end_date AS DATE) AS end_date,
            cpc_bid_inr,
            daily_budget_inr,
            objective
        FROM stg_campaigns
    """)

    con.execute("""
        CREATE OR REPLACE TABLE dim_city AS
        SELECT DISTINCT city
        FROM stg_restaurants
    """)

    con.execute("""
        CREATE OR REPLACE TABLE dim_date AS
        SELECT
            CAST(date AS DATE) AS date_key,
            EXTRACT(YEAR FROM CAST(date AS DATE)) AS year,
            EXTRACT(MONTH FROM CAST(date AS DATE)) AS month,
            EXTRACT(DAY FROM CAST(date AS DATE)) AS day,
            WEEK(CAST(date AS DATE)) AS week_number,
            STRFTIME(CAST(date AS DATE), '%A') AS day_name
        FROM stg_calendar
        GROUP BY CAST(date AS DATE)
    """)

    # 3. Fact tables

    con.execute("""
        CREATE OR REPLACE TABLE fact_orders AS
        SELECT
            order_id,
            restaurant_id,
            customer_id,
            city,
            CAST(order_ts AS TIMESTAMP) AS order_ts,
            CAST(order_ts AS DATE) AS date_key,
            platform,
            app_version,
            payment_method,
            items_value_inr,
            delivery_fee_inr,
            discount_inr,
            status
        FROM stg_orders
    """)

    con.execute("""
        CREATE OR REPLACE TABLE fact_ad_clicks AS
        SELECT
            click_id,
            restaurant_id,
            customer_id,
            campaign_id,
            CAST(click_ts AS TIMESTAMP) AS click_ts,
            CAST(click_ts AS DATE) AS date_key,
            cost_inr,
            platform
        FROM stg_clicks
    """)

    con.execute("""
        CREATE OR REPLACE TABLE fact_impressions AS
        SELECT
            campaign_id,
            CAST(date AS DATE) AS date_key,
            impressions,
            viewable_impressions
        FROM stg_impressions
    """)

    con.execute("""
        CREATE OR REPLACE TABLE fact_sessions AS
        SELECT
            city,
            CAST(date AS DATE) AS date_key,
            platform,
            app_version,
            sessions
        FROM stg_sessions
    """)

    con.execute("""
        CREATE OR REPLACE TABLE fact_calendar AS
        SELECT
            CAST(date AS DATE) AS date_key,
            city,
            rain_mm,
            is_festival,
            CAST(festival_name AS VARCHAR) AS festival_name
        FROM stg_calendar
    """)

    # 4. Print row counts

    tables = [
        "dim_restaurant",
        "dim_campaign",
        "dim_city",
        "dim_date",
        "fact_orders",
        "fact_ad_clicks",
        "fact_impressions",
        "fact_sessions",
        "fact_calendar"
    ]

    print("\n========== WAREHOUSE SUMMARY ==========\n")

    for table in tables:
        count = con.execute(
            f"SELECT COUNT(*) FROM {table}"
        ).fetchone()[0]

        print(f"{table}: {count:,} rows")

    print("\nDatabase created:", DB_PATH)

    con.close()


if __name__ == "__main__":
    build_warehouse()

