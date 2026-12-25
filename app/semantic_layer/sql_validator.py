
import sqlglot
from sqlglot import exp


ALLOWED_TABLES = {
    "fact_orders",
    "fact_ad_clicks",
    "fact_impressions",
    "fact_sessions",
    "fact_calendar",
    "dim_restaurant",
    "dim_campaign",
    "dim_city",
    "dim_date",
}

BLOCKED_NODES = (
    exp.Insert,
    exp.Update,
    exp.Delete,
    exp.Drop,
    exp.Alter,
    exp.Create,
    exp.Command,
)


def validate_sql(sql: str) -> str:
    if not sql or not sql.strip():
        raise ValueError("SQL query is empty")

    try:
        statements = sqlglot.parse(sql, read="duckdb")
    except Exception as error:
        raise ValueError(f"Invalid SQL syntax: {error}")

    # Exactly one SQL statement is allowed.
    if len(statements) != 1 or statements[0] is None:
        raise ValueError("Only one SQL statement is allowed")

    tree = statements[0]

    # Only SELECT queries are allowed.
    if not isinstance(tree, exp.Query):
        raise ValueError("Only SELECT queries are allowed")

    # Block write/DDL operations anywhere in the query.
    for node in tree.walk():
        if isinstance(node, BLOCKED_NODES):
            raise ValueError("Write or DDL operations are not allowed")

    # Collect CTE names so valid CTE references are accepted.
    cte_names = {
        cte.alias_or_name.lower()
        for cte in tree.find_all(exp.CTE)
    }

    # Check every referenced table.
    for table in tree.find_all(exp.Table):

        # Reject table functions and non-identifier sources.
        if not isinstance(table.this, exp.Identifier):
            raise ValueError("Table functions and external sources are not allowed")

        table_name = table.name.lower()

        # Reject schema-qualified or catalog-qualified tables.
        if table.db or table.catalog:
            raise ValueError("Schema-qualified tables are not allowed")

        if table_name not in ALLOWED_TABLES and table_name not in cte_names:
            raise ValueError(f"Table not allowed: {table_name}")

    return tree.sql(dialect="duckdb")

