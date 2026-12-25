from fastapi import FastAPI
from pydantic import BaseModel, Field

from app.semantic_layer.sql_generator import generate_sql
from app.semantic_layer.query_executor import execute_read_only_query


app = FastAPI(title="Tomato Ads Analyst", version="1.1.0")


class AskRequest(BaseModel):
    question: str = Field(min_length=1)


def build_answer(question: str, result: dict) -> tuple[str, object, dict | None]:
    rows = result.get("rows", [])
    if not rows:
        return "The query returned no results.", None, None

    first_row = rows[0]
    if not isinstance(first_row, dict):
        return f"The query returned {len(rows)} rows.", None, None

    # A single-row, single-column result is a scalar KPI.
    if len(rows) == 1 and len(first_row) == 1:
        column, value = next(iter(first_row.items()))
        answer = f"{column.replace('_', ' ').title()}: {value}"
        return answer, value, None

    # For multi-row results, do not incorrectly treat year/week as the KPI.
    columns = {str(key).lower() for row in rows if isinstance(row, dict) for key in row}
    chart = None

    if "week_number" in columns and "gmv" in columns:
        chart = {
            "type": "line",
            "title": "Weekly Delivered GMV",
            "x": "week_number",
            "y": "gmv",
            "x_label": "Week",
            "y_label": "GMV (INR)",
            "data": rows,
        }
        answer = (
            f"Weekly delivered GMV results are ready. "
            f"The query returned {len(rows)} weekly rows."
        )
    else:
        answer = f"The query returned {len(rows)} rows."

    if result.get("truncated"):
        answer += " Results were limited to 1000 rows."

    return answer, None, chart


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.post("/api/ask")
def ask(payload: AskRequest):
    question = payload.question.strip()

    if not question:
        return {
            "answer": "Please provide a valid business question.",
            "value": None,
            "sql": "",
            "rows": [],
            "chart": None,
        }

    try:
        generated = generate_sql(question)

        if generated.get("status") == "clarification":
            return {
                "answer": generated.get(
                    "clarification", "Could you clarify your question?"
                ),
                "value": None,
                "sql": "",
                "rows": [],
                "chart": None,
            }

        if generated.get("status") != "ok":
            return {
                "answer": "I could not safely interpret this question. Please rephrase it.",
                "value": None,
                "sql": "",
                "rows": [],
                "chart": None,
            }

        sql = generated.get("sql", "")
        result = execute_read_only_query(sql)

        answer, value, chart = build_answer(question, result)

        return {
            "answer": answer,
            "value": value,
            "sql": result.get("sql", sql),
            "rows": result.get("rows", []),
            "chart": chart,
        }

    except ValueError as error:
        return {
            "answer": f"Request rejected: {error}",
            "value": None,
            "sql": "",
            "rows": [],
            "chart": None,
        }

    except Exception:
        return {
            "answer": "I could not process this question. Please try rephrasing it.",
            "value": None,
            "sql": "",
            "rows": [],
            "chart": None,
        }
