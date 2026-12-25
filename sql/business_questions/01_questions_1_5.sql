
-- =====================================================
-- Q1. Total GMV over 6 months
-- Definition: Delivered orders item value only
-- =====================================================

SELECT
    ROUND(SUM(items_value_inr), 2) AS total_gmv_inr,
    COUNT(*) AS delivered_orders
FROM fact_orders
WHERE status = 'delivered';


-- =====================================================
-- Q2. Restaurants that ran Boost at least once
-- Definition: Distinct restaurants with a campaign
-- =====================================================

SELECT
    COUNT(DISTINCT restaurant_id) AS boost_restaurants
FROM dim_campaign;


-- =====================================================
-- Q3. Overall CTR
-- Report both total and viewable impression CTR
-- =====================================================

WITH metrics AS (
    SELECT
        (SELECT COUNT(*) FROM fact_ad_clicks) AS total_clicks,
        (SELECT SUM(impressions) FROM fact_impressions)
            AS total_impressions,
        (SELECT SUM(viewable_impressions) FROM fact_impressions)
            AS viewable_impressions
)

SELECT
    total_clicks,
    total_impressions,
    viewable_impressions,

    ROUND(
        100.0 * total_clicks / NULLIF(total_impressions, 0),
        4
    ) AS ctr_total_pct,

    ROUND(
        100.0 * total_clicks / NULLIF(viewable_impressions, 0),
        4
    ) AS ctr_viewable_pct

FROM metrics;


-- =====================================================
-- Q4. Share of Boost clicks leading to an order
-- Provisional attribution window: 7 days
-- Same customer + same restaurant + click before order
-- Only delivered orders count
-- =====================================================

WITH click_attribution AS (

    SELECT
        c.click_id,

        CASE WHEN EXISTS (
            SELECT 1
            FROM fact_orders o
            WHERE o.customer_id = c.customer_id
              AND o.restaurant_id = c.restaurant_id
              AND o.status = 'delivered'
              AND o.order_ts > c.click_ts
              AND o.order_ts <=
                  c.click_ts + INTERVAL '7 days'
        )
        THEN 1 ELSE 0 END AS converted

    FROM fact_ad_clicks c
    WHERE c.customer_id IS NOT NULL

)

SELECT
    COUNT(*) AS eligible_clicks,

    SUM(converted) AS clicks_leading_to_order,

    ROUND(
        100.0 * SUM(converted) / NULLIF(COUNT(*), 0),
        4
    ) AS click_to_order_conversion_pct

FROM click_attribution;


-- =====================================================
-- Q5. Total ad spend
-- Definition: Sum of restaurant-paid click costs
-- =====================================================

SELECT
    ROUND(SUM(cost_inr), 2) AS total_ad_spend_inr,
    COUNT(*) AS total_paid_clicks,
    ROUND(AVG(cost_inr), 2) AS average_cost_per_click
FROM fact_ad_clicks;
