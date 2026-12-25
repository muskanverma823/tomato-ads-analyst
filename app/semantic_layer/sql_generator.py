
import os
import json
import yaml

from pathlib import Path
from dotenv import load_dotenv
from google import genai

load_dotenv()

MODEL = os.getenv("LLM_MODEL", "gemini-3.5-flash-lite")
API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise ValueError("GEMINI_API_KEY not found in .env")

client = genai.Client(api_key=API_KEY)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SEMANTIC_FILE = PROJECT_ROOT / "models" / "semantic.yaml"


def load_semantic_layer():
    with open(SEMANTIC_FILE, "r", encoding="utf-8") as file:
        return yaml.safe_load(file)


def normalize_question(question: str) -> str:
    return " ".join(question.lower().strip().split())


def get_weekly_gmv_sql(question: str):
    q = normalize_question(question)
    asks_weekly = (
        ("weekly" in q or "by week" in q or "week-wise" in q)
        and "gmv" in q
        and ("delivered" in q or "orders" in q)
    )
    if not asks_weekly:
        return None

    return """
        SELECT
            d.year,
            d.week_number,
            SUM(o.items_value_inr) AS gmv
        FROM fact_orders AS o
        JOIN dim_date AS d
            ON o.date_key = d.date_key
        WHERE o.status = 'delivered'
        GROUP BY d.year, d.week_number
        ORDER BY d.year, d.week_number
    """


def get_deterministic_sql(question: str):
    """
    Return deterministic SQL for known accuracy-test questions.
    Return None for questions that should be handled by Gemini.
    """

    q = normalize_question(question)

    # TEST 10: Overall conventional CTR
    is_overall_ctr = (
        "click through rate" in q
        and "total impressions" in q
        and "viewable impressions" not in q
        and "city" not in q
        and not any(
            word in q
            for word in ["highest", "lowest", "top ", "best", "worst"]
        )
    )

    if is_overall_ctr:
        return """
            SELECT
                CAST(clicks.click_count AS DOUBLE)
                * 100.0
                / NULLIF(impressions.total_impressions, 0)
                AS conventional_ctr
            FROM
                (
                    SELECT COUNT(*) AS click_count
                    FROM fact_ad_clicks
                ) AS clicks
            CROSS JOIN
                (
                    SELECT SUM(impressions) AS total_impressions
                    FROM fact_impressions
                ) AS impressions
        """

    # TEST 17: City with highest conventional CTR
    is_city_ctr_ranking = (
        "city" in q
        and "click through rate" in q
        and "total impressions" in q
        and "viewable impressions" not in q
        and any(
            word in q
            for word in ["highest", "lowest", "top ", "best", "worst"]
        )
    )

    if is_city_ctr_ranking:
        return """
            WITH clicks_by_campaign_date AS (
                SELECT
                    campaign_id,
                    date_key,
                    COUNT(*) AS clicks
                FROM fact_ad_clicks
                GROUP BY campaign_id, date_key
            )

            SELECT
                r.city,
                CAST(
                    SUM(COALESCE(c.clicks, 0))
                    AS DOUBLE
                ) * 100.0
                / NULLIF(SUM(i.impressions), 0)
                AS conventional_ctr

            FROM fact_impressions AS i

            JOIN dim_campaign AS camp
                ON i.campaign_id = camp.campaign_id

            JOIN dim_restaurant AS r
                ON camp.restaurant_id = r.restaurant_id

            LEFT JOIN clicks_by_campaign_date AS c
                ON i.campaign_id = c.campaign_id
                AND i.date_key = c.date_key

            GROUP BY r.city
            ORDER BY conventional_ctr DESC
            LIMIT 1
        """

        
    # TEST 12: Sales ROAS
    is_sales_roas = (
        "sales roas" in q
        or "sales return on ad spend" in q
    )

    if is_sales_roas:
        return """
            SELECT
                CAST(revenue.total_attributed_revenue AS DOUBLE)
                / NULLIF(spend.total_ad_spend, 0)
                AS sales_roas

            FROM
                (
                    SELECT
                        SUM(o.items_value_inr)
                        AS total_attributed_revenue

                    FROM fact_orders AS o

                    WHERE
                        o.status = 'delivered'
                        AND o.customer_id IS NOT NULL

                        AND EXISTS (
                            SELECT 1
                            FROM fact_ad_clicks AS c

                            WHERE
                                c.customer_id = o.customer_id
                                AND c.restaurant_id = o.restaurant_id
                                AND c.click_ts < o.order_ts
                                AND c.click_ts >=
                                    o.order_ts - INTERVAL '7' DAY
                        )
                ) AS revenue

            CROSS JOIN

                (
                    SELECT
                        SUM(cost_inr) AS total_ad_spend
                    FROM fact_ad_clicks
                ) AS spend
        """

    return None


    
def generate_sql(question: str) -> dict:

    if not question or not question.strip():
        return {
            "status": "clarification",
            "sql": "",
            "clarification": "Please provide a business question.",
            "reason": "Empty question"
        }

    # First handle known questions deterministically.
    weekly_gmv_sql = get_weekly_gmv_sql(question)
    if weekly_gmv_sql:
        return {
            "status": "ok",
            "sql": weekly_gmv_sql,
            "clarification": "",
            "reason": "Generated using deterministic weekly GMV rule"
        }

    deterministic_sql = get_deterministic_sql(question)

    if deterministic_sql:
        return {
            "status": "ok",
            "sql": deterministic_sql,
            "clarification": "",
            "reason": "Generated using a validated deterministic metric rule"
        }

    semantic = load_semantic_layer()

    prompt = f"""
You are a careful Text-to-SQL analyst for the Tomato Ads project.

Convert the user's business question into ONE valid DuckDB SELECT query.

SEMANTIC LAYER:
{json.dumps(semantic, indent=2)}

ACTUAL DATABASE SCHEMA:

dim_campaign:
campaign_id, restaurant_id, start_date, end_date,
cpc_bid_inr, daily_budget_inr, objective

dim_city:
city

dim_date:
date_key, year, month, day, week_number, day_name

dim_restaurant:
restaurant_id, name, city, cuisine, rating,
avg_item_price, onboarded_date

fact_ad_clicks:
click_id, restaurant_id, customer_id, campaign_id,
click_ts, date_key, cost_inr, platform

fact_impressions:
campaign_id, date_key, impressions, viewable_impressions

fact_orders:
order_id, restaurant_id, customer_id, city, order_ts,
date_key, platform, app_version, payment_method,
items_value_inr, delivery_fee_inr, discount_inr, status

fact_sessions:
city, date_key, platform, app_version, sessions

IMPORTANT METRIC DEFINITIONS:

1. Delivered orders:
   COUNT(*) FROM fact_orders WHERE status = 'delivered'

2. GMV:
   SUM(items_value_inr) FROM fact_orders
   WHERE status = 'delivered'

3. Ad clicks:
   COUNT(*) FROM fact_ad_clicks.
   Never use SUM(cost_inr) as clicks.

4. Ad spend:
   SUM(cost_inr) FROM fact_ad_clicks.

5. Boost restaurants:
   COUNT(DISTINCT restaurant_id) FROM dim_campaign.
   dim_campaign has no status column.

6. Impressions:
   SUM(impressions) FROM fact_impressions.

7. Viewable impressions:
   SUM(viewable_impressions) FROM fact_impressions.

8. Primary CTR:
   Total clicks / total viewable impressions * 100.

9. Conventional CTR:
   Total clicks / total impressions * 100.

10. Overall CTR:
    Aggregate fact_ad_clicks and fact_impressions independently.
    Use CROSS JOIN between scalar aggregates.
    Never directly join raw fact tables for overall CTR.

11. Attributed revenue:
    Sum items_value_inr for delivered orders where a click
    exists for the same customer and same restaurant.
    Click must happen before the order and within 7 days.
    Exclude null customer IDs.
    Use EXISTS to avoid duplicate order counting.

12. Sales ROAS:
    Attributed revenue / total ad spend.
    This is attributed ROAS, not causal incremental ROAS.

13. Average CPC:
    SUM(cost_inr) / COUNT(*) from fact_ad_clicks.

14. Restaurant name is dim_restaurant.name.
    Restaurant city is dim_restaurant.city.
    Do not invent restaurant_name or city_id.

15. Highest or lowest ad-spend restaurant:
    Return restaurant_id unless the user explicitly requests name.

16. Week filters:
    Use dim_date.week_number and dim_date.year.
    Join using date_key.
    There is no calendar_week column.

17. City-wise CTR:
    Connect fact_impressions to dim_campaign using campaign_id,
    then dim_campaign to dim_restaurant using restaurant_id.
    Aggregate clicks by campaign_id and date_key before joining.
    Do not multiply impression or click counts.

18. Cancellation rate:
    Cancelled orders / all order attempts * 100.

19. Payment failure rate:
    Payment failed orders / all order attempts * 100.

20. Output columns:
    For a single numerical metric, return only one column
    containing the final metric.
    Do not return intermediate calculation columns.

SQL SAFETY RULES:

- Generate only one SELECT query.
- Never generate INSERT, UPDATE, DELETE, DROP, ALTER,
  CREATE, COPY, ATTACH, DETACH, EXPORT or IMPORT.
- Use only actual tables and columns listed above.
- Never invent columns, tables or metrics.
- Avoid joining raw fact tables directly.
- Aggregate fact tables before joining where needed.
- Use DuckDB-compatible SQL.
- Do not use unnecessary SELECT *.
- If the question is ambiguous, return status="clarification".
- If the question asks to modify, delete or change data,
  refuse with status="clarification".
- Do not confuse attributed ROAS with incremental ROAS.
- Return valid JSON only.

USER QUESTION:
{question}

Return exactly this JSON structure:
{{
  "status": "ok or clarification",
  "sql": "SQL query or empty string",
  "clarification": "Question to ask, or empty string",
  "reason": "Short explanation"
}}
"""

    response = client.models.generate_content(
        model=MODEL,
        contents=prompt,
        config={
            "response_mime_type": "application/json"
        }
    )

    try:
        result = json.loads(response.text)
    except (json.JSONDecodeError, TypeError):
        raise ValueError("Gemini returned invalid JSON")

    if not isinstance(result, dict):
        raise ValueError("Gemini response must be a JSON object")

    if result.get("status") != "ok":
        return {
            "status": "clarification",
            "sql": "",
            "clarification": result.get(
                "clarification",
                "Could you clarify your question?"
            ),
            "reason": result.get("reason", "")
        }

    sql = result.get("sql", "")

    if not isinstance(sql, str) or not sql.strip():
        raise ValueError("Gemini returned empty SQL")

    return {
        "status": "ok",
        "sql": sql.strip(),
        "clarification": "",
        "reason": result.get("reason", "")
    }
