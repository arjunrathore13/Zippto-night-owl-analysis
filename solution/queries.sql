-- Zippto Night Owl — SQL versions (DuckDB dialect, run from dataset root:
--   duckdb < solution/queries.sql   -- paths below are relative to dataset root)
-- Same definitions/judgment calls as solve_zippto.py.

-- ---------- Cleaning ----------
CREATE OR REPLACE VIEW raw AS SELECT * FROM read_csv_auto('orders.csv');

-- Q11: raw UTC rows (before cleaning; includes dup/test/refund/cancelled)
SELECT COUNT(*) AS q11_raw_utc_rows FROM raw WHERE source_system = 'legacy_pos';
-- (equivalently: WHERE created_at LIKE '%Z')

CREATE OR REPLACE VIEW cleaned AS
WITH stamped AS (
  SELECT *,
    -- legacy_pos = UTC ('Z') -> IST (+5:30); app = already IST
    CAST(REPLACE(created_at, 'Z', '') AS TIMESTAMP)
      + CASE WHEN source_system = 'legacy_pos'
             THEN INTERVAL 5 HOUR 30 MINUTE ELSE INTERVAL 0 MINUTE END
      AS placed_ist,
    CASE LOWER(TRIM(city))
      WHEN 'bombay'    THEN 'Mumbai'    WHEN 'mumbai'    THEN 'Mumbai'
      WHEN 'bangalore' THEN 'Bengaluru' WHEN 'bengaluru' THEN 'Bengaluru'
      WHEN 'blr'       THEN 'Bengaluru'
      WHEN 'gurgaon'   THEN 'Gurugram'  WHEN 'gurugram'  THEN 'Gurugram'
      WHEN 'hyd'       THEN 'Hyderabad' WHEN 'hyderabad' THEN 'Hyderabad'
    END AS city_clean
  FROM raw
),
deduped AS (  -- duplicate = same order_id (UTC copy + IST copy); keep one
  SELECT * FROM stamped
  QUALIFY ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY placed_ist) = 1
)
SELECT *,
       EXTRACT(HOUR FROM placed_ist) < 4            AS is_night,
       placed_ist >= TIMESTAMP '2026-09-28 00:00'   AS since_launch
FROM deduped
WHERE NOT is_test;

CREATE OR REPLACE VIEW delivered AS
SELECT * FROM cleaned WHERE status = 'DELIVERED';

-- Refunds linked to original order (order_id = '<orig>-R'),
-- attributed to the original order's city/date/night-day
CREATE OR REPLACE VIEW refunds_linked AS
SELECT r.*, -r.gmv AS refund_amount,
       d.city_clean AS orig_city, d.is_night AS orig_is_night,
       d.since_launch AS orig_since_launch
FROM cleaned r
JOIN delivered d ON d.order_id = REPLACE(r.order_id, '-R', '')
WHERE r.status = 'REFUNDED';

CREATE OR REPLACE VIEW sl AS  -- since-launch delivered orders
SELECT * FROM delivered WHERE since_launch;

-- Q10: duplicate rows removed
SELECT (SELECT COUNT(*) FROM raw)
     - (SELECT COUNT(DISTINCT order_id) FROM raw) AS q10_duplicates_removed;

-- Q1: delivered orders after cleaning
SELECT COUNT(*) AS q1_delivered_clean FROM delivered;

-- Q2: net GMV by city since launch, ranked
SELECT s.city_clean,
       SUM(s.gmv) AS gmv,
       COALESCE(r.refunds, 0) AS refunds,
       SUM(s.gmv) - COALESCE(r.refunds, 0) AS net_gmv,
       COUNT(*) AS orders
FROM sl s
LEFT JOIN (SELECT orig_city, SUM(refund_amount) AS refunds
           FROM refunds_linked WHERE orig_since_launch
           GROUP BY orig_city) r ON r.orig_city = s.city_clean
GROUP BY s.city_clean, r.refunds
ORDER BY net_gmv DESC;

-- Q3: night share since launch
SELECT 100.0 * AVG(CASE WHEN is_night THEN 1 ELSE 0 END) AS q3_night_share_pct,
       SUM(CASE WHEN is_night THEN 1 ELSE 0 END) AS night_orders,
       COUNT(*) AS total_orders
FROM sl;

-- Q4: AOV night vs day
SELECT is_night, AVG(gmv) AS aov FROM sl GROUP BY is_night;

-- Q5: on-time % night vs day
SELECT is_night,
       100.0 * AVG(CASE WHEN delivered_minutes <= promised_minutes
                        THEN 1 ELSE 0 END) AS ontime_pct
FROM sl GROUP BY is_night;

-- Q6/Q7: contribution margin.
-- Night store cost = 2300 * 16 night-enabled stores * 56 nights
-- (28 Sep-22 Nov 2026) = 2,060,800; per city 2300*4*56 = 515,200.
CREATE OR REPLACE VIEW rider AS SELECT * FROM read_csv_auto('cost_rider_by_hour.csv');

SELECT s.is_night,
       COUNT(*) AS orders,
       (SUM(0.22 * (s.gmv - s.discount) + s.delivery_fee)
        - SUM(rc.rider_cost_per_order) - 7 * COUNT(*)
        - CASE WHEN s.is_night THEN 2060800 ELSE 0 END) / COUNT(*)
         AS contribution_per_order
FROM sl s JOIN rider rc ON rc.hour = EXTRACT(HOUR FROM s.placed_ist)
GROUP BY s.is_night;

SELECT s.city_clean, COUNT(*) AS night_orders,
       (SUM(0.22 * (s.gmv - s.discount) + s.delivery_fee)
        - SUM(rc.rider_cost_per_order) - 7 * COUNT(*) - 515200) / COUNT(*)
         AS night_contribution_per_order
FROM sl s JOIN rider rc ON rc.hour = EXTRACT(HOUR FROM s.placed_ist)
WHERE s.is_night
GROUP BY s.city_clean
ORDER BY night_contribution_per_order;   -- Q7: first row = most negative

-- Q8: night repeat rate
SELECT 100.0 * AVG(CASE WHEN n >= 2 THEN 1 ELSE 0 END) AS q8_repeat_rate_pct,
       COUNT(*) AS customers_with_night_order,
       SUM(CASE WHEN n >= 2 THEN 1 ELSE 0 END) AS customers_2plus
FROM (SELECT customer_id, COUNT(*) AS n FROM sl WHERE is_night
      GROUP BY customer_id);

-- Q9: refund rate night vs day (refund -> original order's bucket)
SELECT g.is_night,
       100.0 * COALESCE(r.refunded_gmv, 0) / g.gmv AS refund_rate_pct,
       g.gmv, COALESCE(r.refunded_gmv, 0) AS refunded_gmv
FROM (SELECT is_night, SUM(gmv) AS gmv FROM sl GROUP BY is_night) g
LEFT JOIN (SELECT orig_is_night, SUM(refund_amount) AS refunded_gmv
           FROM refunds_linked WHERE orig_since_launch
           GROUP BY orig_is_night) r ON r.orig_is_night = g.is_night;

-- Q12: experiment, night orders per ASSIGNED user
SELECT e.experiment_group,
       COUNT(DISTINCT e.customer_id) AS assigned_users,
       COUNT(s.order_id) AS night_orders,
       COUNT(s.order_id) * 1.0 / COUNT(DISTINCT e.customer_id)
         AS per_assigned_user
FROM read_csv_auto('experiment_assignment.csv') e
LEFT JOIN sl s ON s.customer_id = e.customer_id AND s.is_night
GROUP BY e.experiment_group;
-- lift = 100 * (per_user_free_delivery / per_user_control - 1)
