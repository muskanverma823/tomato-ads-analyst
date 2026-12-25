
# Tomato Ads – Metric Definitions

## 1. GMV

Gross Merchandise Value:

SUM(items_value_inr) for delivered orders only.

Cancelled and payment_failed orders are excluded.

Delivery fees are excluded from item GMV.

## 2. Total Ad Spend

SUM(cost_inr) from fact_ad_clicks.

Represents the amount restaurants paid for Boost clicks.

## 3. CTR

Click Through Rate:

Total clicks / Total impressions.

Primary reporting denominator: viewable_impressions.

Also report conventional CTR using total impressions
as a sensitivity measure.

## 4. Click-to-Order Conversion Rate

Attributed delivered orders / Total ad clicks.

An attributed order must satisfy the approved
customer, restaurant and time-window matching rules.

## 5. ROAS

Return on Advertising Spend:

Attributed delivered order item revenue / Total ad spend.

This is an attributed ROAS measure, not causal incremental ROAS.

## 6. Incremental ROAS

Incremental ROAS:

Estimated incremental delivered order revenue /
Total ad spend.

Incremental revenue must be estimated using a causal
method such as Difference-in-Differences or synthetic control.

## 7. Average Order Value (AOV)

Delivered order item GMV / Number of delivered orders.

## 8. Order Cancellation Rate

Cancelled orders / Total order attempts.

## 9. Payment Failure Rate

Payment failed orders / Total order attempts.

## 10. Important Methodology Decisions

- Revenue basis: delivered order item value.
- Delivery fees and discounts are reported separately.
- Attribution window: pending validation and approval.
- Click attribution: same customer and same restaurant.
- Impression denominator: viewable impressions for primary CTR.
- Week definition: calendar week, to be validated against
  assignment's week 20 and week 21 references.
- Incrementality: estimated separately from attributed ROAS.

## 11. Limitations

Attribution is not proof of incrementality.

Restaurants self-select into Boost, so treated and untreated
restaurants may differ before campaign adoption.

Causal estimates must account for selection bias,
rollout timing and pre-treatment trends.
