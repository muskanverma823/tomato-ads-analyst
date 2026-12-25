
import duckdb
import importlib.util

print("STREAMLIT CHECK")
print("=" * 50)

if importlib.util.find_spec("streamlit"):
    print("Streamlit is installed")
else:
    print("Streamlit is NOT installed")

con = duckdb.connect(
    "data/processed/tomato_ads.duckdb",
    read_only=True
)

tables = [
    "fact_orders",
    "fact_ad_clicks",
    "fact_impressions",
    "fact_sessions",
    "dim_campaign",
    "dim_restaurant",
    "dim_date"
]

for table in tables:
    print("\n" + "=" * 60)
    print("TABLE:", table)
    print("=" * 60)

    try:
        result = con.execute(
            f"DESCRIBE {table}"
        ).fetchdf()

        print(result.to_string(index=False))

    except Exception as e:
        print("ERROR:", e)

con.close()
