-- 08_options.sql: Stage 3. Test each option on later orders than those used to set it.
--   Setting period: orders delivered before 1 Jan 2018 (all that was known by then).
--   Test period:    orders purchased Jan to Aug 2018.
-- These are replays of past orders. They cannot show how customers would react.

SET client_min_messages = warning;
DROP VIEW IF EXISTS analysis.option_figures, analysis.option_by_month, analysis.option2_days,
    analysis.option3_warning, analysis.option_orders CASCADE;

CREATE VIEW analysis.option_orders AS
WITH setting AS (
    SELECT * FROM analysis.order_detail WHERE delivered_at < '2018-01-01'
),
seller_rank AS (          -- option 1: who missed most handovers before 2018?
    SELECT seller_id, row_number() OVER (ORDER BY sum(missed_handover::int) DESC NULLS LAST, seller_id) AS rnk
    FROM setting WHERE seller_id IS NOT NULL GROUP BY seller_id
),
late_state AS (           -- option 2: which states were later than average before 2018?
    SELECT customer_state FROM setting GROUP BY customer_state
    HAVING avg(is_late::int) > (SELECT avg(is_late::int) FROM setting)
)
SELECT o.*,
       coalesce(r.rnk <= 100, false)      AS top100_seller,
       ls.customer_state IS NOT NULL      AS late_state,
       -- on time if the seller's overrun were removed (same rule as S19)
       coalesce(o.is_late AND o.missed_handover
           AND (o.delivered_at - (o.carrier_pickup_at - o.handover_deadline))::date <= o.promised_date, false) AS handover_fixable
FROM analysis.order_detail o
LEFT JOIN seller_rank r ON r.seller_id = o.seller_id
LEFT JOIN late_state ls ON ls.customer_state = o.customer_state
WHERE o.purchased_at >= '2018-01-01' AND o.purchased_at < '2018-09-01';

-- Option 2: add n days to every promise, or only to promises for late_state states.
CREATE VIEW analysis.option2_days AS
SELECT n AS days_added,
       sum((days_vs_promise > n)::int) AS late_if_all,
       sum(is_late::int) - sum((days_vs_promise > n)::int) AS avoided_all,
       round(100 * avg((days_vs_promise > n)::int), 2) AS late_pct_if_all,
       sum((is_late AND late_state AND days_vs_promise <= n)::int) AS avoided_late_states,
       count(*) AS orders_changed_all,
       sum(late_state::int) AS orders_changed_late_states
FROM generate_series(0, 7) n CROSS JOIN analysis.option_orders GROUP BY n;

-- Option 3: k days before the promised date, flag every order not yet delivered.
-- (Not delivered by the end of day "promise minus k".) Every late order is
-- flagged by design; the question is how many false alarms come with them.
CREATE VIEW analysis.option3_warning AS
SELECT k AS days_before_promise,
       count(*) FILTER (WHERE test AND days_vs_promise > -k) AS flagged,
       count(*) FILTER (WHERE test AND is_late) AS late,
       round(100.0 * count(*) FILTER (WHERE test AND is_late) / count(*) FILTER (WHERE test AND days_vs_promise > -k), 1) AS precision_pct,
       round(100.0 * count(*) FILTER (WHERE NOT test AND is_late) / count(*) FILTER (WHERE NOT test AND days_vs_promise > -k), 1) AS precision_pct_before_2018
FROM generate_series(0, 7) k
CROSS JOIN (SELECT days_vs_promise, is_late, true AS test FROM analysis.option_orders
            UNION ALL
            SELECT days_vs_promise, is_late, false FROM analysis.order_detail WHERE delivered_at < '2018-01-01') x
GROUP BY k;

-- Does the picture hold month by month?
CREATE VIEW analysis.option_by_month AS
SELECT purchase_month, count(*) AS orders, sum(is_late::int) AS late,
       sum(handover_fixable::int) AS opt1_avoidable,
       sum((is_late AND days_vs_promise <= 2)::int) AS opt2_avoided_2_days,
       sum((days_vs_promise > -2)::int) AS opt3_flagged,
       round(100.0 * sum(is_late::int) / sum((days_vs_promise > -2)::int), 1) AS opt3_precision_pct
FROM analysis.option_orders GROUP BY purchase_month;

-- Every Stage 3 figure used in the workbook or documents, with an ID.
CREATE VIEW analysis.option_figures AS
WITH t AS (SELECT * FROM analysis.option_orders)
SELECT 'O01' AS figure_id, 'Test orders' AS figure, count(*)::numeric AS value FROM t
UNION ALL SELECT 'O02', 'Late orders in test period', count(*) FROM t WHERE is_late
UNION ALL SELECT 'O03', 'Reviewed orders', count(review_score) FROM t
UNION ALL SELECT 'O04', 'Orders rated 1-2 stars', count(*) FROM t WHERE review_score <= 2
UNION ALL SELECT 'O05', 'Rated 1-2 stars %, late', round(100 * avg((review_score <= 2)::int), 1) FROM t WHERE is_late
UNION ALL SELECT 'O06', 'Rated 1-2 stars %, on time', round(100 * avg((review_score <= 2)::int), 1) FROM t WHERE NOT is_late
UNION ALL SELECT 'O07', 'Option 1: late orders avoidable, all sellers comply', count(*) FROM t WHERE handover_fixable
UNION ALL SELECT 'O08', 'Option 1: avoidable at the 100 sellers with most misses before 2018', count(*) FROM t WHERE handover_fixable AND top100_seller
UNION ALL SELECT 'O09', 'Option 1: missed handovers in test period', count(*) FROM t WHERE missed_handover
UNION ALL SELECT 'O10', 'Option 2: late orders avoided, 2 days added to every promise', count(*) FROM t WHERE is_late AND days_vs_promise <= 2
UNION ALL SELECT 'O11', 'Option 2: late orders avoided, 4 days added to every promise', count(*) FROM t WHERE is_late AND days_vs_promise <= 4
UNION ALL SELECT 'O12', 'Option 2: late orders avoided, 4 days added in late states only', count(*) FROM t WHERE is_late AND days_vs_promise <= 4 AND late_state
UNION ALL SELECT 'O13', 'Option 2: orders in late states', count(*) FROM t WHERE late_state
UNION ALL SELECT 'O14', 'Option 3: orders flagged 2 days before the promised date', count(*) FROM t WHERE days_vs_promise > -2
UNION ALL SELECT 'O15', 'Option 3: late orders reviewed before delivery', count(review_score) FROM t WHERE is_late AND reviewed_before_delivery
UNION ALL SELECT 'O16', 'Rated 1-2 stars %, late, reviewed before delivery', round(100 * avg((review_score <= 2)::int), 1) FROM t WHERE is_late AND reviewed_before_delivery
UNION ALL SELECT 'O17', 'Rated 1-2 stars %, late, reviewed after delivery', round(100 * avg((review_score <= 2)::int), 1) FROM t WHERE is_late AND NOT reviewed_before_delivery
UNION ALL SELECT 'O18', 'Orders from 2018 with no final status (not in the test)', count(*) FROM raw.orders
    WHERE order_purchase_timestamp >= '2018-01-01' AND order_purchase_timestamp < '2018-09-01'
      AND order_status NOT IN ('delivered', 'canceled', 'unavailable');
