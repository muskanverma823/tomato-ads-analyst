
from pathlib import Path

import duckdb

from app.semantic_layer.sql_validator import validate_sql


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DB_PATH = PROJECT_ROOT / "data" / "processed" / "tomato_ads.duckdb"

MAX_RESULT_ROWS = 1000


def execute_read_only_query(sql: str) -> dict:
    """
    Validate and execute one read-only SQL query.
    Only approved warehouse tables can be accessed.
    """

    safe_sql = validate_sql(sql)

    if not DB_PATH.exists():
        raise FileNotFoundError(f"Database not found: {DB_PATH}")

    con = duckdb.connect(
        database=str(DB_PATH),
        read_only=True,
        config={"enable_external_access": "false"}
    )

    try:
        cursor = con.execute(safe_sql)

        columns = [item[0] for item in cursor.description]
        records = cursor.fetchmany(MAX_RESULT_ROWS)

        rows = [
            dict(zip(columns, record))
            for record in records
        ]

        return {
            "columns": columns,
            "rows": rows,
            "row_count": len(rows),
            "truncated": len(rows) == MAX_RESULT_ROWS,
            "sql": safe_sql
        }

    finally:
        con.close()
