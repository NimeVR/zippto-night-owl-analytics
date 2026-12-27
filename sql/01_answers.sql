-- Q1 delivered orders after cleaning (all 16 weeks)
SELECT count(*) AS q1_delivered_orders FROM orders_clean;
-- Q2 net GMV by city since launch, ranked (GMV - refunds)
SELECT o.city_clean AS city, round(sum(o.gmv) - coalesce(sum(r.refund_amt),0),2) AS net_gmv,
       rank() OVER (ORDER BY sum(o.gmv)-coalesce(sum(r.refund_amt),0) DESC) AS rnk
FROM orders_clean o LEFT JOIN refunds_clean r USING(order_id) WHERE o.post GROUP BY 1 ORDER BY 2 DESC;
-- Q3 night share of orders since launch
SELECT round(100*avg(is_night::INT),2) AS q3_night_share_pct FROM orders_clean WHERE post;
-- Q4 AOV night vs day
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS band, round(avg(gmv),2) AS aov FROM orders_clean WHERE post GROUP BY 1;
-- Q5 on-time %
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS band, round(100*avg(on_time::INT),2) AS on_time_pct FROM orders_clean WHERE post GROUP BY 1;
-- Q6 contribution margin / order (store cost = Rs2300 x night-enabled stores x nights, incl. empty store-nights)
WITH p AS (SELECT (SELECT count(*) FROM stores WHERE night_enabled)*2300.0*(DATE '2026-11-22'-DATE '2026-09-28'+1) AS store_cost),
o AS (SELECT o.is_night, 0.22*(gmv-discount)+delivery_fee-rc.rider_cost_per_order-7.0 AS cm_pre
      FROM orders_clean o JOIN rider_cost rc ON rc.hour=o.hr WHERE o.post)
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS band,
       round((sum(cm_pre) - CASE WHEN is_night THEN (SELECT store_cost FROM p) ELSE 0 END)/count(*),2) AS cm_per_order
FROM o GROUP BY is_night;
-- Q7 night margin per order by city (4 night stores per city)
WITH nights AS (SELECT (DATE '2026-11-22'-DATE '2026-09-28'+1) AS n)
SELECT o.city_clean AS city,
  round((sum(0.22*(gmv-discount)+delivery_fee-rc.rider_cost_per_order-7.0)
   - 2300.0*(SELECT count(*) FROM stores s WHERE s.city=o.city_clean AND night_enabled)*(SELECT n FROM nights))/count(*),2) AS night_cm_per_order
FROM orders_clean o JOIN rider_cost rc ON rc.hour=o.hr WHERE o.post AND o.is_night GROUP BY 1 ORDER BY 2;
-- Q8 night repeat rate
WITH c AS (SELECT customer_id, count(*) k FROM orders_clean WHERE post AND is_night GROUP BY 1)
SELECT count(*) AS night_customers, count(*) FILTER (k>=2) AS repeaters, round(100.0*count(*) FILTER (k>=2)/count(*),2) AS q8_repeat_pct FROM c;
-- Q9 refund rate (refunded GMV / GMV)
SELECT CASE WHEN o.is_night THEN 'night' ELSE 'day' END AS band,
       round(100*coalesce(sum(r.refund_amt),0)/sum(o.gmv),2) AS refund_rate_pct
FROM orders_clean o LEFT JOIN refunds_clean r USING(order_id) WHERE o.post GROUP BY o.is_night;
-- Q10 duplicate rows removed
SELECT (SELECT count(*) FROM norm)-(SELECT count(*) FROM dedup) AS q10_duplicate_rows;
-- Q11 raw rows stamped in UTC
SELECT count(*) AS q11_utc_rows FROM norm WHERE is_utc;
-- Q12 experiment: night orders per assigned user since launch
WITH e AS (SELECT * FROM read_csv_auto('data/experiment_assignment.csv')),
n AS (SELECT customer_id, count(*) k FROM orders_clean WHERE post AND is_night GROUP BY 1)
SELECT experiment_group, count(*) AS users, round(sum(coalesce(k,0))*1.0/count(*),4) AS night_orders_per_user
FROM e LEFT JOIN n USING(customer_id) GROUP BY 1;
