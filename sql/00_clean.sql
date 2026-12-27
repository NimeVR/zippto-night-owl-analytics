-- DuckDB. Builds clean views straight from the raw CSVs. Run: duckdb -c ".read sql/00_clean.sql"
CREATE OR REPLACE TABLE raw AS SELECT * FROM read_csv_auto('data/orders.csv', types={'created_at':'VARCHAR'});

-- 1. normalise: tz (legacy_pos = UTC -> IST +5:30), city spelling, refund flag, test flag
CREATE OR REPLACE TABLE norm AS
SELECT *,
  (source_system='legacy_pos' AND created_at LIKE '%Z') AS is_utc,
  CASE WHEN source_system='legacy_pos' AND created_at LIKE '%Z'
       THEN CAST(replace(replace(created_at,'T',' '),'Z','') AS TIMESTAMP) + INTERVAL 330 MINUTE
       ELSE CAST(created_at AS TIMESTAMP) END AS ts_ist,
  CASE lower(trim(city))
    WHEN 'bengaluru' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru'
    WHEN 'mumbai' THEN 'Mumbai' WHEN 'bombay' THEN 'Mumbai'
    WHEN 'gurugram' THEN 'Gurugram' WHEN 'gurgaon' THEN 'Gurugram'
    WHEN 'hyderabad' THEN 'Hyderabad' WHEN 'hyd' THEN 'Hyderabad' END AS city_clean,
  order_id LIKE '%-R' AS is_refund
FROM raw;

-- 2. dedupe (one row per order_id, prefer the app row), drop test orders
CREATE OR REPLACE TABLE dedup AS
SELECT * EXCLUDE rn FROM (
  SELECT *, row_number() OVER (PARTITION BY order_id ORDER BY is_utc) rn FROM norm) WHERE rn=1;
CREATE OR REPLACE TABLE nontest AS
SELECT * FROM dedup WHERE NOT is_test AND customer_id NOT LIKE 'C_TEST%';

-- 3. delivered orders (original rows) and refunds (negative rows linked by order_id)
CREATE OR REPLACE TABLE orders_clean AS
SELECT *, hour(ts_ist) AS hr, hour(ts_ist)<4 AS is_night, ts_ist>=TIMESTAMP '2026-09-28' AS post,
       delivered_minutes<=promised_minutes AS on_time
FROM nontest WHERE NOT is_refund AND status='DELIVERED';
CREATE OR REPLACE TABLE refunds_clean AS
SELECT replace(order_id,'-R','') AS order_id, -gmv AS refund_amt FROM nontest WHERE is_refund;
-- NOTE: a refund row is stamped +6h after the order, so city/night/day always come from the ORIGINAL order.

CREATE OR REPLACE TABLE rider_cost AS SELECT * FROM read_csv_auto('data/cost_rider_by_hour.csv');
CREATE OR REPLACE TABLE stores AS SELECT * FROM read_csv_auto('data/stores.csv');
