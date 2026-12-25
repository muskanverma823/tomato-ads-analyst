
import duckdb

con = duckdb.connect(
    "data/processed/tomato_ads.duckdb",
    read_only=True
)

tables = [
    "fact_orders",
    "fact_sessions",
    "dim_date",
    "dim_restaurant"
]

for table in tables:
    print("\n" + "=" * 60)
    print(f"TABLE: {table}")
    print("=" * 60)

    result = con.execute(
        f"DESCRIBE {table}"
    ).fetchdf()

    print(result.to_string(index=False))

con.close()
