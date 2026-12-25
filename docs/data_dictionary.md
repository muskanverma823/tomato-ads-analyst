
# Tomato Ads – Data Dictionary

## 1. Project Overview

This document describes the source datasets, warehouse tables,
column definitions and data grains used in the Tomato Ads analysis.

Database: DuckDB
Database file: data/processed/tomato_ads.duckdb

## 2. Source Datasets

| Dataset | Grain | Description |
|---|---|---|
| orders | One row per order attempt | Customer order attempts and their status |
| ad_clicks | One row per ad click | Customer clicks and restaurant advertising cost |
| ad_impressions | Campaign x day | Total and viewable ad impressions |
| campaigns | One row per campaign | Campaign configuration and budget |
| restaurants | One row per restaurant | Restaurant profile and attributes |
| sessions | City x day x platform x app version | App traffic |
| calendar | City x day | Rain and festival information |

## 3. Dimension Tables

### dim_restaurant

Primary key: restaurant_id

| Column | Description |
|---|---|
| restaurant_id | Unique restaurant identifier |
| name | Restaurant name |
| city | Standardised city |
| cuisine | Restaurant cuisine |
| rating | Restaurant rating |
| avg_item_price | Average item price |
| onboarded_date | Restaurant onboarding date |

### dim_campaign

Primary key: campaign_id

| Column | Description |
|---|---|
| campaign_id | Unique campaign identifier |
| restaurant_id | Restaurant identifier |
| start_date | Campaign start date |
| end_date | Campaign end date |
| cpc_bid_inr | Cost-per-click bid |
| daily_budget_inr | Daily campaign budget |
| objective | Campaign objective |

### dim_city

Primary key: city

Contains the nine standardised cities.

### dim_date

Primary key: date_key

Contains calendar attributes such as year, month, day,
week number and day name.

## 4. Fact Tables

### fact_orders

Grain: One row per unique order attempt.

Primary key: order_id

| Column | Description |
|---|---|
| order_id | Unique order identifier |
| restaurant_id | Restaurant identifier |
| customer_id | Customer identifier; may be missing |
| city | Standardised city |
| order_ts | Order timestamp |
| date_key | Order date |
| platform | Customer platform |
| app_version | Application version |
| payment_method | Payment method |
| items_value_inr | Value of ordered items |
| delivery_fee_inr | Delivery fee |
| discount_inr | Applied discount |
| status | delivered, cancelled or payment_failed |

### fact_ad_clicks

Grain: One row per ad click.

Primary key: click_id

| Column | Description |
|---|---|
| click_id | Unique click identifier |
| restaurant_id | Restaurant identifier |
| customer_id | Customer identifier |
| campaign_id | Campaign identifier |
| click_ts | Click timestamp |
| date_key | Click date |
| cost_inr | Cost paid by restaurant |
| platform | Customer platform |

### fact_impressions

Grain: One campaign per day.

| Column | Description |
|---|---|
| campaign_id | Campaign identifier |
| date_key | Impression date |
| impressions | Total impressions |
| viewable_impressions | Viewable impressions |

### fact_sessions

Grain: City x day x platform x app version.

| Column | Description |
|---|---|
| city | City |
| date_key | Session date |
| platform | Platform |
| app_version | Application version |
| sessions | Number of sessions |

### fact_calendar

Grain: City x day.

| Column | Description |
|---|---|
| date_key | Calendar date |
| city | City |
| rain_mm | Rainfall in millimetres |
| is_festival | Festival indicator |
| festival_name | Festival name, when available |

## 5. Data Quality Notes

- Original orders: 813,135.
- Exact duplicate rows removed: 1,195.
- Clean orders: 811,935.
- Quarantined records: 0.
- Missing customer IDs after reconciliation: 397.
- Standardised cities: 9.
- Warehouse tables: 9.
- Automated data quality tests passed: 39/39.

Missing customer IDs are retained as NULL.
No artificial customer identifiers are generated.

## 6. Important Analytical Considerations

- Order attempts must not automatically be treated as completed sales.
- Delivered orders are used for the primary GMV calculation.
- Clicks, impressions and orders must be aggregated independently
  before joining to avoid join fanout.
- Customer-level ad attribution requires a documented
  click-to-order matching rule.
- Correlation between advertising and sales does not establish
  incremental advertising impact.
