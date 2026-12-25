
import duckdb

con = duckdb.connect(
    "data/processed/tomato_ads.duckdb",
    read_only=True
)

query = """
SELECT
    week_number,
    MIN(date_key) AS week_start,
    MAX(date_key) AS week_end,
    COUNT(DISTINCT date_key) AS days
FROM dim_date
GROUP BY week_number
ORDER BY week_number
"""

df = con.execute(query).fetchdf()

print("\nCALENDAR WEEK MAPPING")
print("=" * 65)
print(df.to_string(index=False))

print("\nWEEK 20 AND WEEK 21 DETAILS")
print("=" * 65)

print(
    df[df["week_number"].isin([20, 21])]
    .to_string(index=False)
)

con.close()
