import duckdb

DB_PATH = "data/processed/tomato_ads.duckdb"

con = duckdb.connect(DB_PATH, read_only=True)

tables = con.execute("""
    SELECT table_name
    FROM information_schema.tables
    WHERE table_schema = 'main'
    ORDER BY table_name
""").fetchall()

print("\n========== DATABASE TABLES ==========\n")

for (table_name,) in tables:
    print(f"\nTABLE: {table_name}")

    columns = con.execute("""
        SELECT column_name, data_type
        FROM information_schema.columns
        WHERE table_name = ?
        ORDER BY ordinal_position
    """, [table_name]).fetchall()

    for column_name, data_type in columns:
        print(f"  {column_name}: {data_type}")

con.close()