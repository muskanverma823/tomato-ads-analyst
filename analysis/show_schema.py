
import duckdb

con = duckdb.connect(
    "data/processed/tomato_ads.duckdb",
    read_only=True
)

schema = con.execute("""
    SELECT
        table_name,
        column_name,
        data_type
    FROM information_schema.columns
    WHERE table_schema = 'main'
    ORDER BY table_name, ordinal_position
""").df()

print(schema.to_string(index=False))

con.close()
