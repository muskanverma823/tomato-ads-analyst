
-- Q6: ROAS using provisional 7-day last-click attribution
WITH attributed_orders AS (
    SELECT
        o.order_id,
        o.items_value_inr,
        c.click_id,
        ROW_NUMBER() OVER (
            PARTITION BY o.order_id
            ORDER BY c.click_ts DESC
        ) AS attribution_rank
    FROM fact_orders o
    JOIN fact_ad_clicks c
        ON o.customer_id = c.customer_id
       AND o.restaurant_id = c.restaurant_id
       AND o.order_ts > c.click_ts
       AND o.order_ts <= c.click_ts + INTERVAL '7 days'
    WHERE o.status = 'delivered'
      AND o.customer_id IS NOT NULL
),
attributed_revenue AS (
    SELECT SUM(items_value_inr) AS revenue_inr
    FROM attributed_orders
    WHERE attribution_rank = 1
),
ad_spend AS (
    SELECT SUM(cost_inr) AS spend_inr
    FROM fact_ad_clicks
)
SELECT
    ROUND(revenue_inr, 2) AS attributed_revenue_inr,
    ROUND(spend_inr, 2) AS ad_spend_inr,
    ROUND(revenue_inr / NULLIF(spend_inr, 0), 4) AS roas
FROM attributed_revenue
CROSS JOIN ad_spend;


-- Q7: City with the highest CTR
WITH city_clicks AS (
    SELECT
        r.city,
        COUNT(*) AS clicks
    FROM fact_ad_clicks c
    JOIN dim_restaurant r
        ON c.restaurant_id = r.restaurant_id
    GROUP BY r.city
),
city_impressions AS (
    SELECT
        r.city,
        SUM(i.impressions) AS impressions,
        SUM(i.viewable_impressions) AS viewable_impressions
    FROM fact_impressions i
    JOIN dim_campaign cp
        ON i.campaign_id = cp.campaign_id
    JOIN dim_restaurant r
        ON cp.restaurant_id = r.restaurant_id
    GROUP BY r.city
)
SELECT
    i.city,
    COALESCE(c.clicks, 0) AS clicks,
    i.impressions,
    i.viewable_impressions,
    ROUND(100.0 * COALESCE(c.clicks, 0) / NULLIF(i.impressions, 0), 4)
        AS ctr_total_pct,
    ROUND(100.0 * COALESCE(c.clicks, 0) / NULLIF(i.viewable_impressions, 0), 4)
        AS ctr_viewable_pct
FROM city_impressions i
LEFT JOIN city_clicks c
    ON i.city = c.city
ORDER BY ctr_total_pct DESC;


-- Q8: Cuisine with the highest click-to-order conversion
SELECT
    r.cuisine,
    COUNT(*) AS total_clicks,
    SUM(
        CASE WHEN EXISTS (
            SELECT 1
            FROM fact_orders o
            WHERE o.customer_id = c.customer_id
              AND o.restaurant_id = c.restaurant_id
              AND o.status = 'delivered'
              AND o.order_ts > c.click_ts
              AND o.order_ts <= c.click_ts + INTERVAL '7 days'
        ) THEN 1 ELSE 0 END
    ) AS clicks_leading_to_order,
    ROUND(
        100.0 * SUM(
            CASE WHEN EXISTS (
                SELECT 1
                FROM fact_orders o
                WHERE o.customer_id = c.customer_id
                  AND o.restaurant_id = c.restaurant_id
                  AND o.status = 'delivered'
                  AND o.order_ts > c.click_ts
                  AND o.order_ts <= c.click_ts + INTERVAL '7 days'
            ) THEN 1 ELSE 0 END
        ) / NULLIF(COUNT(*), 0),
        4
    ) AS conversion_pct
FROM fact_ad_clicks c
JOIN dim_restaurant r
    ON c.restaurant_id = r.restaurant_id
GROUP BY r.cuisine
ORDER BY conversion_pct DESC;


-- Q9: AOV before vs after first Boost campaign launch
WITH first_boost AS (
    SELECT
        restaurant_id,
        MIN(start_date) AS first_boost_date
    FROM dim_campaign
    GROUP BY restaurant_id
),
restaurant_aov AS (
    SELECT
        CASE
            WHEN CAST(o.order_ts AS DATE) < b.first_boost_date
                THEN 'Before Boost'
            ELSE 'After Boost'
        END AS period,
        COUNT(*) AS delivered_orders,
        AVG(o.items_value_inr) AS avg_order_value_inr
    FROM fact_orders o
    JOIN first_boost b
        ON o.restaurant_id = b.restaurant_id
    WHERE o.status = 'delivered'
    GROUP BY period
),
aov_pivot AS (
    SELECT
        MAX(CASE WHEN period = 'Before Boost'
            THEN avg_order_value_inr END) AS before_aov,
        MAX(CASE WHEN period = 'After Boost'
            THEN avg_order_value_inr END) AS after_aov,
        MAX(CASE WHEN period = 'Before Boost'
            THEN delivered_orders END) AS before_orders,
        MAX(CASE WHEN period = 'After Boost'
            THEN delivered_orders END) AS after_orders
    FROM restaurant_aov
)
SELECT
    before_orders,
    after_orders,
    ROUND(before_aov, 2) AS before_aov_inr,
    ROUND(after_aov, 2) AS after_aov_inr,
    ROUND(after_aov - before_aov, 2) AS aov_difference_inr,
    ROUND(
        100.0 * (after_aov - before_aov) / NULLIF(before_aov, 0),
        2
    ) AS aov_change_pct
FROM aov_pivot;


-- Q10: Lowest GMV week in Kolkata and decline vs previous week
WITH weekly_gmv AS (
    SELECT
        CAST(DATE_TRUNC('week', order_ts) AS DATE) AS week_start,
        SUM(items_value_inr) AS gmv_inr
    FROM fact_orders
    WHERE status = 'delivered'
      AND city = 'Kolkata'
    GROUP BY CAST(DATE_TRUNC('week', order_ts) AS DATE)
),
weekly_comparison AS (
    SELECT
        week_start,
        gmv_inr,
        LAG(gmv_inr) OVER (ORDER BY week_start) AS previous_week_gmv
    FROM weekly_gmv
)
SELECT
    week_start,
    ROUND(gmv_inr, 2) AS gmv_inr,
    ROUND(previous_week_gmv, 2) AS previous_week_gmv_inr,
    ROUND(previous_week_gmv - gmv_inr, 2) AS decline_vs_previous_week_inr,
    ROUND(
        100.0 * (previous_week_gmv - gmv_inr)
        / NULLIF(previous_week_gmv, 0),
        2
    ) AS decline_pct
FROM weekly_comparison
ORDER BY gmv_inr ASC
LIMIT 1;
