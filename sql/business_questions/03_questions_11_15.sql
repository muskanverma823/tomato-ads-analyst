
-- QUESTION 11: Share of cancelled and payment_failed orders

SELECT
    status,
    COUNT(*) AS total_orders,
    ROUND(
        COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (),
        2
    ) AS percentage
FROM fact_orders
GROUP BY status
ORDER BY total_orders DESC;


-- QUESTION 12: Restaurant with highest ad spend

SELECT
    r.restaurant_id,
    r.name AS restaurant_name,
    ROUND(SUM(c.cost_inr), 2) AS total_ad_spend_inr
FROM fact_ad_clicks c
JOIN dim_restaurant r
    ON c.restaurant_id = r.restaurant_id
GROUP BY r.restaurant_id, r.name
ORDER BY total_ad_spend_inr DESC
LIMIT 1;


-- QUESTION 13: Share of ad spend from top 10% advertisers

WITH restaurant_spend AS (
    SELECT
        restaurant_id,
        SUM(cost_inr) AS total_spend
    FROM fact_ad_clicks
    GROUP BY restaurant_id
),
ranked AS (
    SELECT
        restaurant_id,
        total_spend,
        ROW_NUMBER() OVER (
            ORDER BY total_spend DESC
        ) AS spend_rank,
        COUNT(*) OVER () AS total_advertisers
    FROM restaurant_spend
),
top_advertisers AS (
    SELECT *
    FROM ranked
    WHERE spend_rank <= CEIL(total_advertisers * 0.10)
)
SELECT
    COUNT(*) AS top_10_percent_advertisers,
    ROUND(SUM(total_spend), 2) AS top_10_percent_spend_inr,
    ROUND(
        SUM(total_spend) * 100.0 /
        (SELECT SUM(total_spend) FROM restaurant_spend),
        2
    ) AS share_of_total_ad_spend_pct
FROM top_advertisers;


-- QUESTION 14: All-India GMV change in week 21 vs week 20
-- Week 1 starts from the first week available in the dataset.

WITH weekly_gmv AS (
    SELECT
        DATE_TRUNC('week', CAST(order_ts AS DATE)) AS week_start,
        SUM(
            CASE
                WHEN status = 'delivered'
                THEN items_value_inr
                ELSE 0
            END
        ) AS gmv_inr
    FROM fact_orders
    GROUP BY 1
),
numbered_weeks AS (
    SELECT
        week_start,
        gmv_inr,
        DATE_DIFF(
            'week',
            MIN(week_start) OVER (),
            week_start
        ) + 1 AS dataset_week_number
    FROM weekly_gmv
),
comparison AS (
    SELECT
        MAX(CASE WHEN dataset_week_number = 20
                 THEN gmv_inr END) AS week_20_gmv,
        MAX(CASE WHEN dataset_week_number = 21
                 THEN gmv_inr END) AS week_21_gmv
    FROM numbered_weeks
)
SELECT
    ROUND(week_20_gmv, 2) AS week_20_gmv_inr,
    ROUND(week_21_gmv, 2) AS week_21_gmv_inr,
    ROUND(week_21_gmv - week_20_gmv, 2) AS gmv_change_inr,
    ROUND(
        (week_21_gmv - week_20_gmv) * 100.0 /
        NULLIF(week_20_gmv, 0),
        2
    ) AS gmv_change_pct
FROM comparison;


-- QUESTION 15: Distinct customers who clicked an ad
-- and subsequently ordered from the same restaurant.
-- Provisional attribution window: 7 days.
-- Only delivered orders are counted.

SELECT
    COUNT(DISTINCT c.customer_id) AS distinct_customers
FROM fact_ad_clicks c
WHERE c.customer_id IS NOT NULL
AND EXISTS (
    SELECT 1
    FROM fact_orders o
    WHERE o.customer_id = c.customer_id
      AND o.restaurant_id = c.restaurant_id
      AND o.status = 'delivered'
      AND o.order_ts > c.click_ts
      AND o.order_ts <= c.click_ts + INTERVAL '7 days'
);
