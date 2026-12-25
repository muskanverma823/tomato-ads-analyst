
from app.semantic_layer.query_executor import execute_read_only_query


query = """
SELECT
    COUNT(*) AS total_orders,
    COUNT(DISTINCT restaurant_id) AS restaurants
FROM fact_orders
"""

result = execute_read_only_query(query)

print("\n========== QUERY RESULT ==========")
print("Columns:", result["columns"])
print("Rows:", result["rows"])
print("Row count:", result["row_count"])
print("SQL:", result["sql"])

assert result["row_count"] == 1
assert result["rows"][0]["total_orders"] > 0

print("\nQuery executor test passed!")

