-- 10_flag_rule.sql: Stage 4. The chosen rule as working SQL, replayed on past orders,
-- plus the acceptance tests and pilot-size figures quoted in the BRD.

SET client_min_messages = warning;
DROP VIEW IF EXISTS analysis.pilot_figures, analysis.flag_log CASCADE;
DROP FUNCTION IF EXISTS analysis.flag_orders(date);

-- One row per flagged order. run_date = the day whose close triggers the check:
-- two days before the promised date. The message goes out the next day.
-- Replay limit: the data holds each order's FINAL status only, so orders that
-- ended up cancelled are left out here. A live run would use the status that day.
CREATE VIEW analysis.flag_log AS
SELECT o.order_id,
       o.order_estimated_delivery_date::date - 2 AS run_date,
       o.order_estimated_delivery_date::date     AS promised_date,
       o.order_purchase_timestamp                AS purchased_at,
       o.order_status,
       o.order_delivered_customer_date           AS delivered_at,
       -- Pilot group: fixed by the order ID, so nobody can choose it.
       CASE WHEN get_byte(decode(md5(o.order_id), 'hex'), 15) % 2 = 0
            THEN 'contact' ELSE 'no contact' END AS pilot_group
FROM raw.orders o
WHERE o.order_status NOT IN ('canceled', 'unavailable')
  AND o.order_purchase_timestamp::date <= o.order_estimated_delivery_date::date - 2
  AND (o.order_delivered_customer_date IS NULL
       OR o.order_delivered_customer_date::date > o.order_estimated_delivery_date::date - 2)
  AND NOT (o.order_status = 'delivered' AND o.order_delivered_customer_date IS NULL);

-- What the daily job would return. Example: SELECT * FROM analysis.flag_orders('2018-03-05');
CREATE FUNCTION analysis.flag_orders(day date) RETURNS SETOF analysis.flag_log
LANGUAGE sql STABLE AS 'SELECT * FROM analysis.flag_log WHERE run_date = day';

CREATE VIEW analysis.pilot_figures AS
WITH f AS (      -- flags for orders purchased in the Stage 3 test period
    SELECT * FROM analysis.flag_log WHERE purchased_at >= '2018-01-01' AND purchased_at < '2018-09-01'
),
r AS (           -- flagged orders that were delivered and reviewed
    SELECT f.pilot_group, (o.review_score <= 2)::int AS low
    FROM f JOIN analysis.option_orders o ON o.order_id = f.order_id WHERE o.review_score IS NOT NULL
),
daily AS (SELECT run_date, count(*) AS n FROM f GROUP BY run_date),
o AS (SELECT figure_id, value FROM analysis.option_figures),
target AS (      -- cut in low ratings needed to match option 2 (2 days, Base: half the gap closes)
    SELECT (SELECT avg(low) FROM r) AS p1,
           (SELECT value FROM o WHERE figure_id = 'O10')
         * ((SELECT value FROM o WHERE figure_id = 'O05') - (SELECT value FROM o WHERE figure_id = 'O06')) / 100
         * 0.5 / (SELECT value FROM o WHERE figure_id = 'O14') AS cut
),
size AS (        -- standard two-proportion sample size: 5% significance, 80% power
    SELECT ceil(power(1.96 + 0.8416, 2) * (p1 * (1 - p1) + (p1 - cut) * (1 - p1 + cut)) / power(cut, 2)) AS per_group FROM target
)
SELECT 'P01' AS figure_id, 'Test: flagged and later delivered (must equal O14)' AS figure, count(*)::numeric AS value FROM f WHERE delivered_at IS NOT NULL
UNION ALL SELECT 'P02', 'Test: orders flagged more than once (must be 0)', count(*) - count(DISTINCT order_id) FROM f
UNION ALL SELECT 'P03', 'Test: flagged although already delivered (must be 0)', count(*) FROM f WHERE delivered_at::date <= run_date
UNION ALL SELECT 'P04', 'Test: late orders not flagged (must be 0)', count(*) FROM analysis.option_orders x
    WHERE is_late AND NOT EXISTS (SELECT 1 FROM f WHERE f.order_id = x.order_id)
UNION ALL SELECT 'P05', 'Flagged orders with no delivery recorded', count(*) FROM f WHERE delivered_at IS NULL
UNION ALL SELECT 'P06', 'Median flags per run day with any flags', percentile_cont(0.5) WITHIN GROUP (ORDER BY n)::numeric FROM daily
UNION ALL SELECT 'P07', 'Most flags in one day', max(n) FROM daily
UNION ALL SELECT 'P08', 'Runs with flags that fall on a Saturday or Sunday %', round(100 * avg((extract(isodow FROM run_date) >= 6)::int), 1) FROM daily
UNION ALL SELECT 'P09', 'Contact group: share of flagged orders %', round(100 * avg((pilot_group = 'contact')::int), 1) FROM f
UNION ALL SELECT 'P10', 'Trial split, no messages sent: rated 1-2 stars %, contact group', round(100 * avg(low), 1) FROM r WHERE pilot_group = 'contact'
UNION ALL SELECT 'P11', 'Trial split, no messages sent: rated 1-2 stars %, no-contact group', round(100 * avg(low), 1) FROM r WHERE pilot_group = 'no contact'
UNION ALL SELECT 'P12', 'Flagged and reviewed: rated 1-2 stars %', round(100 * avg(low), 1) FROM r
UNION ALL SELECT 'P13', 'Late orders surveyed before delivery: survey sent after the promised date %',
    round(100.0 * sum(surveys) FILTER (WHERE days_after_promise > 0) / sum(surveys), 1) FROM analysis.survey_timing WHERE is_late AND sent_before_delivery
UNION ALL SELECT 'P14', 'Pilot target: cut in low ratings, percentage points', round(100 * cut, 1) FROM target
UNION ALL SELECT 'P15', 'Reviewed orders needed per group', per_group FROM size
UNION ALL SELECT 'P16', 'Months needed at Jan to Aug 2018 volume', round((2 * per_group / ((SELECT count(*) FROM r) / 8.0))::numeric, 1) FROM size;
