
from fastapi import FastAPI
from pydantic import BaseModel, Field

from app.semantic_layer.sql_generator import generate_sql
from app.semantic_layer.query_executor import execute_read_only_query


app = FastAPI(
    title="Tomato Ads Analyst",
    version="1.0.0"
)


class AskRequest(BaseModel):
    question: str = Field(min_length=1)


def build_answer(question: str, result: dict) -> tuple[str, object]:
    rows = result["rows"]

    if not rows:
        return "The query returned no results.", None

    first_row = rows[0]
    value = next(iter(first_row.values()), None)

    if len(first_row) == 1:
        column = next(iter(first_row))
        answer = f"{column.replace('_', ' ').title()}: {value}"
    else:
        details = ", ".join(
            f"{key.replace('_', ' ').title()}: {val}"
            for key, val in first_row.items()
        )
        answer = f"Here are the query results: {details}"

    if len(rows) > 1:
        answer += f" The query returned {len(rows)} rows."

    if result["truncated"]:
        answer += " Results were limited to 1000 rows."

    return answer, value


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
            "sql": ""
        }

    try:
        generated = generate_sql(question)

        if generated.get("status") == "clarification":
            return {
                "answer": generated.get(
                    "clarification",
                    "Could you clarify your question?"
                ),
                "value": None,
                "sql": ""
            }

        if generated.get("status") != "ok":
            return {
                "answer": "I could not safely interpret this question. Please rephrase it.",
                "value": None,
                "sql": ""
            }

        sql = generated.get("sql", "")

        result = execute_read_only_query(sql)

        answer, value = build_answer(question, result)

        return {
            "answer": answer,
            "value": value,
            "sql": result["sql"]
        }

    except ValueError as error:
        return {
            "answer": f"Request rejected: {error}",
            "value": None,
            "sql": ""
        }

    except Exception:
        return {
            "answer": "I could not process this question. Please try rephrasing it.",
            "value": None,
            "sql": ""
        }
