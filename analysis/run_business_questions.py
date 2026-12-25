
from pathlib import Path
import duckdb

BASE = Path(__file__).resolve().parents[1]

DB_PATH = BASE / "data" / "processed" / "tomato_ads.duckdb"

SQL_PATH = (
    BASE
    / "sql"
    / "business_questions"
    / "01_questions_1_5.sql"
)


def run_queries():

    con = duckdb.connect(str(DB_PATH), read_only=True)

    sql_content = SQL_PATH.read_text(encoding="utf-8")

    queries = [
        query.strip()
        for query in sql_content.split(";")
        if query.strip()
    ]

    for i, query in enumerate(queries, start=1):

        print("\n" + "=" * 60)
        print(f"QUESTION {i}")
        print("=" * 60)

        result = con.execute(query).fetchdf()

        print(result.to_string(index=False))

    con.close()


if __name__ == "__main__":
    run_queries()
