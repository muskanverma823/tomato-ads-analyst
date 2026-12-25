
from app.semantic_layer.sql_validator import validate_sql


# Valid query
valid_query = """
SELECT COUNT(*) AS total_orders
FROM fact_orders
"""

# Invalid query: DELETE
invalid_query = """
DELETE FROM fact_orders
"""

# Invalid query: unauthorized table
unauthorized_query = """
SELECT * FROM users
"""

tests = [
    ("Valid SELECT", valid_query, True),
    ("DELETE blocked", invalid_query, False),
    ("Unauthorized table blocked", unauthorized_query, False),
]

for name, query, should_pass in tests:
    try:
        validate_sql(query)
        passed = True
        print(f"{name}: ACCEPTED")
    except ValueError as error:
        passed = False
        print(f"{name}: REJECTED - {error}")

    assert passed == should_pass, f"Test failed: {name}"

print("\nAll SQL validator tests passed!")
