
import streamlit as st
import duckdb
import pandas as pd
import plotly.express as px
import requests
from pathlib import Path

# --------------------------------------------------
# CONFIG
# --------------------------------------------------

st.set_page_config(
    page_title="Tomato Ads Analytics",
    page_icon="🍅",
    layout="wide"
)

DB_PATH = Path(__file__).resolve().parents[1] / "data" / "processed" / "tomato_ads.duckdb"
AI_API_URL = "https://tomato-ads-analyst.onrender.com/api/ask"


@st.cache_resource
def get_connection():
    return duckdb.connect(str(DB_PATH), read_only=True)


con = get_connection()


def run_query(query, params=None):
    return con.execute(query, params or []).fetchdf()


# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.title("🍅 Tomato Ads Analytics")
st.caption("Advertising performance and restaurant insights")

# --------------------------------------------------
# SIDEBAR FILTERS
# --------------------------------------------------

st.sidebar.header("Dashboard Filters")

date_limits = run_query("""
    SELECT MIN(date_key), MAX(date_key)
    FROM dim_date
""")

min_date = pd.to_datetime(date_limits.iloc[0, 0]).date()
max_date = pd.to_datetime(date_limits.iloc[0, 1]).date()

date_range = st.sidebar.date_input(
    "Select date range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

if len(date_range) != 2:
    st.warning("Please select both start and end dates.")
    st.stop()

start_date, end_date = date_range

if start_date > end_date:
    st.error("Start date cannot be after end date.")
    st.stop()

cities = run_query("""
    SELECT DISTINCT city
    FROM dim_restaurant
    ORDER BY city
""")["city"].tolist()

selected_city = st.sidebar.selectbox(
    "Select city",
    ["All Cities"] + cities
)

city_filter = selected_city if selected_city != "All Cities" else "All"


# --------------------------------------------------
# DASHBOARD TABS
# --------------------------------------------------

ads_tab, restaurant_tab, ai_tab = st.tabs([
    "📊 Ads Team Dashboard",
    "🏪 Restaurant Dashboard",
    "🤖 AI Analyst"
])


# ==================================================
# ADS TEAM DASHBOARD
# ==================================================

with ads_tab:

    st.header("Ads Team Performance")

    # Business KPIs
    business_kpis = run_query("""
        SELECT
            COUNT(*) AS delivered_orders,
            SUM(items_value_inr) AS gmv
        FROM fact_orders
        WHERE status = 'delivered'
          AND date_key BETWEEN ? AND ?
          AND (? = 'All' OR city = ?)
    """, [start_date, end_date, city_filter, city_filter])

    ad_kpis = run_query("""
        SELECT
            COUNT(*) AS clicks,
            SUM(cost_inr) AS ad_spend
        FROM fact_ad_clicks c
        JOIN dim_restaurant r
            ON c.restaurant_id = r.restaurant_id
        WHERE c.date_key BETWEEN ? AND ?
          AND (? = 'All' OR r.city = ?)
    """, [start_date, end_date, city_filter, city_filter])

    impression_kpis = run_query("""
        SELECT
            SUM(i.impressions) AS impressions,
            SUM(i.viewable_impressions) AS viewable_impressions
        FROM fact_impressions i
        JOIN dim_campaign c
            ON i.campaign_id = c.campaign_id
        JOIN dim_restaurant r
            ON c.restaurant_id = r.restaurant_id
        WHERE i.date_key BETWEEN ? AND ?
          AND (? = 'All' OR r.city = ?)
    """, [start_date, end_date, city_filter, city_filter])

    session_kpis = run_query("""
        SELECT SUM(s.sessions) AS sessions
        FROM fact_sessions s
        WHERE s.date_key BETWEEN ? AND ?
          AND (? = 'All' OR s.city = ?)
    """, [start_date, end_date, city_filter, city_filter])

    gmv = float(business_kpis.iloc[0]["gmv"] or 0)
    orders = int(business_kpis.iloc[0]["delivered_orders"] or 0)

    clicks = int(ad_kpis.iloc[0]["clicks"] or 0)
    spend = float(ad_kpis.iloc[0]["ad_spend"] or 0)

    impressions_value = pd.to_numeric(
        impression_kpis.iloc[0]["impressions"],
        errors="coerce"
    )

    impressions = int(
        impressions_value if pd.notna(impressions_value) else 0
    )

    viewable_value = pd.to_numeric(
        impression_kpis.iloc[0]["viewable_impressions"],
        errors="coerce"
    )

    viewable = int(
        viewable_value if pd.notna(viewable_value) else 0
    )

    sessions = int(session_kpis.iloc[0]["sessions"] or 0)

    ctr = clicks / impressions * 100 if impressions else 0
    cpc = spend / clicks if clicks else 0
    conversion = orders / sessions * 100 if sessions else 0
    aov = gmv / orders if orders else 0

    # KPI cards
    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Delivered GMV", f"₹{gmv:,.0f}")
    c2.metric("Delivered Orders", f"{orders:,}")
    c3.metric("Ad Spend", f"₹{spend:,.0f}")
    c4.metric("Ad Clicks", f"{clicks:,}")

    c5, c6, c7, c8 = st.columns(4)

    c5.metric("Impressions", f"{impressions:,}")
    c6.metric("CTR", f"{ctr:.2f}%")
    c7.metric("Average CPC", f"₹{cpc:.2f}")
    c8.metric("AOV", f"₹{aov:,.2f}")

    st.divider()

    st.subheader("Business Funnel")

    f1, f2, f3 = st.columns(3)

    f1.metric("App Sessions", f"{sessions:,}")
    f2.metric("Session-to-Order Conversion", f"{conversion:.2f}%")
    f3.metric("Viewable Impressions", f"{viewable:,}")

    st.caption(
        "Session-to-order conversion = delivered orders / app sessions. "
        "CTR = ad clicks / impressions. "
        "These metrics use separate business and advertising datasets."
    )

    # City performance
    st.divider()
    st.subheader("City-wise Performance")

    city_data = run_query("""
        WITH orders AS (
            SELECT
                city,
                SUM(items_value_inr) AS gmv,
                COUNT(*) AS delivered_orders
            FROM fact_orders
            WHERE status = 'delivered'
              AND date_key BETWEEN ? AND ?
            GROUP BY city
        ),
        clicks AS (
            SELECT
                r.city,
                SUM(c.cost_inr) AS ad_spend,
                COUNT(*) AS clicks
            FROM fact_ad_clicks c
            JOIN dim_restaurant r
                ON c.restaurant_id = r.restaurant_id
            WHERE c.date_key BETWEEN ? AND ?
            GROUP BY r.city
        )
        SELECT
            o.city,
            o.gmv,
            o.delivered_orders,
            COALESCE(c.ad_spend, 0) AS ad_spend,
            COALESCE(c.clicks, 0) AS clicks
        FROM orders o
        LEFT JOIN clicks c
            ON o.city = c.city
        WHERE (? = 'All' OR o.city = ?)
        ORDER BY o.gmv DESC
    """, [
        start_date, end_date,
        start_date, end_date,
        city_filter, city_filter
    ])

    if not city_data.empty:
        st.dataframe(
            city_data,
            use_container_width=True,
            hide_index=True
        )

        fig = px.bar(
            city_data,
            x="city",
            y="gmv",
            title="Delivered GMV by City",
            labels={
                "city": "City",
                "gmv": "Delivered GMV (INR)"
            }
        )

        st.plotly_chart(fig, use_container_width=True)

    # Campaign performance
    st.divider()
    st.subheader("Campaign Performance")

    campaign_data = run_query("""
        WITH clicks AS (
            SELECT
                campaign_id,
                COUNT(*) AS clicks,
                SUM(cost_inr) AS spend
            FROM fact_ad_clicks
            WHERE date_key BETWEEN ? AND ?
            GROUP BY campaign_id
        ),
        impressions AS (
            SELECT
                campaign_id,
                SUM(impressions) AS impressions
            FROM fact_impressions
            WHERE date_key BETWEEN ? AND ?
            GROUP BY campaign_id
        )
        SELECT
            c.campaign_id,
            c.restaurant_id,
            r.name AS restaurant_name,
            r.city,
            c.objective,
            COALESCE(cl.clicks, 0) AS clicks,
            COALESCE(cl.spend, 0) AS spend,
            COALESCE(i.impressions, 0) AS impressions,
            CASE
                WHEN COALESCE(i.impressions, 0) > 0
                THEN 100.0 * COALESCE(cl.clicks, 0) / i.impressions
                ELSE 0
            END AS ctr
        FROM dim_campaign c
        JOIN dim_restaurant r
            ON c.restaurant_id = r.restaurant_id
        LEFT JOIN clicks cl
            ON c.campaign_id = cl.campaign_id
        LEFT JOIN impressions i
            ON c.campaign_id = i.campaign_id
        WHERE (? = 'All' OR r.city = ?)
        ORDER BY spend DESC
    """, [
        start_date, end_date,
        start_date, end_date,
        city_filter, city_filter
    ])

    st.dataframe(
        campaign_data.head(20),
        use_container_width=True,
        hide_index=True
    )


# ==================================================
# RESTAURANT DASHBOARD
# ==================================================

with restaurant_tab:

    st.header("Restaurant Performance Dashboard")

    restaurant_query = """
        SELECT
            restaurant_id,
            name,
            city,
            cuisine
        FROM dim_restaurant
        WHERE (? = 'All' OR city = ?)
        ORDER BY name
    """

    restaurants = run_query(
        restaurant_query,
        [city_filter, city_filter]
    )

    if restaurants.empty:
        st.warning("No restaurants found for this city.")
    else:

        restaurant_labels = {
            f"{row['name']} | {row['city']} | {row['restaurant_id']}":
            row["restaurant_id"]
            for _, row in restaurants.iterrows()
        }

        selected_label = st.selectbox(
            "Choose your restaurant",
            list(restaurant_labels.keys())
        )

        restaurant_id = restaurant_labels[selected_label]

        # Restaurant business metrics
        rest_orders = run_query("""
            SELECT
                COUNT(*) AS delivered_orders,
                SUM(items_value_inr) AS gmv,
                AVG(items_value_inr) AS aov
            FROM fact_orders
            WHERE restaurant_id = ?
              AND status = 'delivered'
              AND date_key BETWEEN ? AND ?
        """, [restaurant_id, start_date, end_date])

        rest_ads = run_query("""
            SELECT
                COUNT(*) AS clicks,
                SUM(cost_inr) AS spend
            FROM fact_ad_clicks
            WHERE restaurant_id = ?
              AND date_key BETWEEN ? AND ?
        """, [restaurant_id, start_date, end_date])

        rest_impressions = run_query("""
            SELECT
                SUM(i.impressions) AS impressions,
                SUM(i.viewable_impressions) AS viewable
            FROM fact_impressions i
            JOIN dim_campaign c
                ON i.campaign_id = c.campaign_id
            WHERE c.restaurant_id = ?
              AND i.date_key BETWEEN ? AND ?
        """, [restaurant_id, start_date, end_date])

        rest_gmv = float(rest_orders.iloc[0]["gmv"] or 0)
        rest_count = int(rest_orders.iloc[0]["delivered_orders"] or 0)
        rest_aov = float(rest_orders.iloc[0]["aov"] or 0)

        rest_clicks = int(rest_ads.iloc[0]["clicks"] or 0)
        rest_spend = float(rest_ads.iloc[0]["spend"] or 0)

        rest_impr = int(
            pd.to_numeric(
                rest_impressions.iloc[0]["impressions"],
                errors="coerce"
            )
            if pd.notna(rest_impressions.iloc[0]["impressions"])
            else 0
        )

        rest_viewable = int(
            pd.to_numeric(
                rest_impressions.iloc[0]["viewable"],
                errors="coerce"
            )
            if pd.notna(rest_impressions.iloc[0]["viewable"])
            else 0
        )

        rest_ctr = (
            rest_clicks / rest_impr * 100
            if rest_impr else 0
        )

        rest_cpc = (
            rest_spend / rest_clicks
            if rest_clicks else 0
        )

        # Restaurant KPI cards
        r1, r2, r3, r4 = st.columns(4)

        r1.metric("Delivered GMV", f"₹{rest_gmv:,.0f}")
        r2.metric("Delivered Orders", f"{rest_count:,}")
        r3.metric("Ad Spend", f"₹{rest_spend:,.2f}")
        r4.metric("Ad Clicks", f"{rest_clicks:,}")

        r5, r6, r7, r8 = st.columns(4)

        r5.metric("AOV", f"₹{rest_aov:,.2f}")
        r6.metric("Impressions", f"{rest_impr:,}")
        r7.metric("CTR", f"{rest_ctr:.2f}%")
        r8.metric("Average CPC", f"₹{rest_cpc:.2f}")

        st.caption(
            f"Viewable impressions: {rest_viewable:,}. "
            "Delivered GMV is total restaurant GMV, not necessarily "
            "revenue attributed to advertising."
        )

        # Daily trend
        st.divider()
        st.subheader("Daily GMV Trend")

        daily = run_query("""
            SELECT
                date_key,
                SUM(items_value_inr) AS gmv,
                COUNT(*) AS delivered_orders
            FROM fact_orders
            WHERE restaurant_id = ?
              AND status = 'delivered'
              AND date_key BETWEEN ? AND ?
            GROUP BY date_key
            ORDER BY date_key
        """, [restaurant_id, start_date, end_date])

        if not daily.empty:
            fig = px.line(
                daily,
                x="date_key",
                y="gmv",
                markers=True,
                title="Daily Delivered GMV",
                labels={
                    "date_key": "Date",
                    "gmv": "GMV (INR)"
                }
            )

            st.plotly_chart(fig, use_container_width=True)

        # Campaign details
        st.divider()
        st.subheader("Your Campaigns")

        rest_campaigns = run_query("""
            SELECT
                c.campaign_id,
                c.objective,
                c.start_date,
                c.end_date,
                c.cpc_bid_inr,
                c.daily_budget_inr
            FROM dim_campaign c
            WHERE c.restaurant_id = ?
            ORDER BY c.start_date DESC
        """, [restaurant_id])

        st.dataframe(
            rest_campaigns,
            use_container_width=True,
            hide_index=True
        )

st.sidebar.divider()
st.sidebar.caption("Tomato Ads Analytics | Assessment Project")


# ==================================================
# AI ANALYST
# ==================================================

with ai_tab:

    st.header("🤖 Tomato Ads AI Analyst")
    st.caption(
        "Ask business questions in plain English. The AI generates a read-only "
        "SQL query against the Tomato Ads warehouse."
    )

    st.info(
        "Examples: What is the total delivered GMV? Which city has the highest CTR? "
        "What is the Sales ROAS?"
    )

    with st.form("ai_analyst_form"):
        user_question = st.text_input(
            "Ask a question about Tomato Ads",
            placeholder="e.g. What is the total number of delivered orders?"
        )
        submitted = st.form_submit_button("Ask AI Analyst", type="primary")

    if submitted:
        if not user_question.strip():
            st.warning("Please enter a business question.")
        else:
            with st.spinner("Analyzing your question..."):
                try:
                    response = requests.post(
                        AI_API_URL,
                        json={"question": user_question.strip()},
                        headers={"Content-Type": "application/json"},
                        timeout=120
                    )

                    if response.status_code != 200:
                        st.error(
                            f"AI service returned HTTP {response.status_code}. "
                            "Please try again in a moment."
                        )
                        with st.expander("Technical details"):
                            st.code(response.text[:2000])
                    else:
                        payload = response.json()
                        answer = payload.get("answer", "No answer was returned.")
                        value = payload.get("value")
                        sql = payload.get("sql", "")

                        st.subheader("Answer")
                        st.success(answer)

                        if value is not None:
                            st.metric("Result value", f"{value:,}" if isinstance(value, (int, float)) else str(value))

                        # Render chart and tabular rows returned by the API.
                        chart_info = payload.get("chart")
                        rows = payload.get("rows") or []

                        if chart_info and rows:
                            result_df = pd.DataFrame(rows)

                            chart_type = chart_info.get("type")
                            x_col = chart_info.get("x")
                            y_col = chart_info.get("y")

                            if (
                                chart_type == "line"
                                and x_col in result_df.columns
                                and y_col in result_df.columns
                            ):
                                if "year" in result_df.columns and x_col == "week_number":
                                    result_df = result_df.sort_values(
                                        ["year", x_col]
                                    ).copy()
                                    result_df["period"] = (
                                        result_df["year"].astype(str)
                                        + " - Week "
                                        + result_df[x_col].astype(str)
                                    )
                                    x_col = "period"

                                fig = px.line(
                                    result_df,
                                    x=x_col,
                                    y=y_col,
                                    markers=True,
                                    title=chart_info.get(
                                        "title", "Query result trend"
                                    ),
                                    labels={
                                        x_col: chart_info.get("x_label", x_col),
                                        y_col: chart_info.get("y_label", y_col),
                                    },
                                )
                                fig.update_layout(
                                    xaxis_title=chart_info.get("x_label", "Period"),
                                    yaxis_title=chart_info.get("y_label", y_col),
                                    hovermode="x unified",
                                )
                                st.plotly_chart(fig, use_container_width=True)

                            st.subheader("Query results")
                            st.dataframe(
                                result_df,
                                use_container_width=True,
                                hide_index=True,
                            )

                        elif rows:
                            st.subheader("Query results")
                            st.dataframe(
                                pd.DataFrame(rows),
                                use_container_width=True,
                                hide_index=True,
                            )

                        if sql:
                            with st.expander("View generated SQL"):
                                st.code(sql, language="sql")
                        else:
                            st.caption(
                                "No SQL was executed. The AI may need clarification "
                                "or may have rejected the request."
                            )

                except requests.exceptions.Timeout:
                    st.error(
                        "The AI service took too long to respond. "
                        "It may be waking up from sleep; please try again."
                    )
                except requests.exceptions.RequestException as error:
                    st.error(f"Could not connect to the AI service: {error}")
                except ValueError:
                    st.error("The AI service returned an invalid response.")
