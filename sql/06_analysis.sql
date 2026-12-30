-- 06_analysis.sql: Stage 2. Where, when and why orders are late, and the link to ratings.
-- Reads analysis.order_delivery, so the Stage 1 definitions apply throughout.

SET client_min_messages = warning;
DROP VIEW IF EXISTS analysis.stage2_figures, analysis.late_by_month, analysis.late_by_state,
    analysis.late_by_step, analysis.late_by_promise, analysis.late_by_route,
    analysis.short_promises, analysis.missed_by_seller, analysis.rating_by_lateness, analysis.survey_timing,
    analysis.order_detail CASCADE;

-- Stage 1 view plus the extra columns Stage 2 needs.
-- Peak months (Nov 2017, Feb and Mar 2018) were picked AFTER seeing the monthly
-- table, so they describe the past. They are not a forecast.
CREATE VIEW analysis.order_detail AS
WITH seller AS (
    SELECT i.order_id,
           count(DISTINCT i.seller_id)    AS sellers,
           min(i.seller_id)               AS seller_id,
           count(DISTINCT s.seller_state) AS seller_states,
           min(s.seller_state)            AS seller_state
    FROM raw.order_items i JOIN raw.sellers s ON s.seller_id = i.seller_id
    GROUP BY i.order_id
)
SELECT d.*,
    CASE WHEN s.sellers = 1 THEN s.seller_id END AS seller_id,   -- NULL if several sellers
    CASE WHEN s.seller_states > 1 THEN 'several seller states'
         WHEN s.seller_state = d.customer_state THEN 'same state'
         ELSE 'different state' END AS route,
    date_trunc('month', d.purchased_at)::date AS purchase_month,
    date_trunc('month', d.purchased_at)::date IN ('2017-11-01', '2018-02-01', '2018-03-01') AS is_peak,
    extract(epoch FROM d.carrier_pickup_at - d.purchased_at) / 86400 AS days_to_pickup,
    extract(epoch FROM d.delivered_at - d.carrier_pickup_at) / 86400 AS days_in_transit
FROM analysis.order_delivery d
JOIN seller s ON s.order_id = d.order_id;

-- WHEN
CREATE VIEW analysis.late_by_month AS
SELECT purchase_month, count(*) AS orders, sum(is_late::int) AS late_orders,
       round(100 * avg(is_late::int), 1) AS late_pct,
       round(avg(promise_days), 1) AS avg_promise_days,
       round(100 * avg(missed_handover::int), 1) AS missed_handover_pct,
       round(avg(days_to_pickup), 1) AS avg_days_to_pickup,
       round(avg(days_in_transit), 1) AS avg_days_in_transit
FROM analysis.order_detail
WHERE purchase_month BETWEEN '2017-01-01' AND '2018-08-01'   -- other months are too thin
GROUP BY purchase_month;

-- WHERE
CREATE VIEW analysis.late_by_state AS
SELECT customer_state, count(*) AS orders, sum(is_late::int) AS late_orders,
       round(100 * avg(is_late::int), 1) AS late_pct,
       round(100 * avg(is_late::int) FILTER (WHERE is_peak), 1) AS late_pct_peak,
       round(100 * avg(is_late::int) FILTER (WHERE NOT is_peak), 1) AS late_pct_other_months,
       round(100.0 * sum(is_late::int) / sum(sum(is_late::int)) OVER (), 1) AS share_of_late_pct,
       round(100 * avg(missed_handover::int), 1) AS missed_handover_pct,
       round(avg(days_in_transit), 1) AS avg_days_in_transit
FROM analysis.order_detail GROUP BY customer_state;

CREATE VIEW analysis.late_by_route AS
SELECT route, count(*) AS orders, sum(is_late::int) AS late_orders,
       round(100 * avg(is_late::int), 1) AS late_pct
FROM analysis.order_detail GROUP BY route;

-- WHY: which step took longer?
CREATE VIEW analysis.late_by_step AS
SELECT is_late, missed_handover, count(*) AS orders,
       round(avg(promise_days), 1) AS avg_promise_days,
       round(avg(days_to_pickup), 1) AS avg_days_to_pickup,
       round(avg(days_in_transit), 1) AS avg_days_in_transit
FROM analysis.order_detail WHERE missed_handover IS NOT NULL
GROUP BY is_late, missed_handover;

CREATE VIEW analysis.late_by_promise AS
SELECT CASE WHEN promise_days <= 7 THEN '1) up to 7' WHEN promise_days <= 14 THEN '2) 8-14'
            WHEN promise_days <= 21 THEN '3) 15-21'  WHEN promise_days <= 28 THEN '4) 22-28'
            WHEN promise_days <= 35 THEN '5) 29-35'  ELSE '6) 36 or more' END AS promise_length,
       count(*) AS orders, round(100 * avg(is_late::int), 1) AS late_pct,
       round(100 * avg(is_late::int) FILTER (WHERE is_peak), 1) AS late_pct_peak,
       round(100 * avg(is_late::int) FILTER (WHERE NOT is_peak), 1) AS late_pct_other_months
FROM analysis.order_detail GROUP BY 1;

-- Promises of up to 7 days are nearly all Sao Paulo state, August 2018, so
-- compare them with longer promises in the same state and month.
CREATE VIEW analysis.short_promises AS
SELECT purchase_month, customer_state, promise_days <= 7 AS short_promise,
       count(*) AS orders, round(100 * avg(is_late::int), 1) AS late_pct,
       round(avg(days_in_transit), 1) AS avg_days_in_transit
FROM analysis.order_detail GROUP BY 1, 2, 3;

-- Single-seller orders only, so a missed handover belongs to one seller.
CREATE VIEW analysis.missed_by_seller AS
SELECT seller_id, count(*) AS orders, sum(missed_handover::int) AS missed_handovers,
       sum(is_late::int) AS late_orders,
       row_number() OVER (ORDER BY sum(missed_handover::int) DESC NULLS LAST, seller_id) AS missed_rank
FROM analysis.order_detail WHERE seller_id IS NOT NULL
GROUP BY seller_id;

-- RATINGS
CREATE VIEW analysis.rating_by_lateness AS
SELECT CASE WHEN days_vs_promise <= -15 THEN '1) 15+ days early' WHEN days_vs_promise < 0 THEN '2) 1-14 days early'
            WHEN days_vs_promise = 0 THEN '3) on the day'        WHEN days_vs_promise <= 3 THEN '4) 1-3 days late'
            WHEN days_vs_promise <= 7 THEN '5) 4-7 days late'    ELSE '6) 8+ days late' END AS arrival,
       count(*) AS reviewed_orders, round(avg(review_score), 2) AS avg_rating,
       count(*) FILTER (WHERE reviewed_before_delivery) AS n_before_delivery,
       round(avg(review_score) FILTER (WHERE reviewed_before_delivery), 2) AS rating_before_delivery,
       count(*) FILTER (WHERE NOT reviewed_before_delivery) AS n_after_delivery,
       round(avg(review_score) FILTER (WHERE NOT reviewed_before_delivery), 2) AS rating_after_delivery
FROM analysis.order_detail WHERE review_score IS NOT NULL GROUP BY 1;

-- When was the review survey sent? All reviews, counted by send date.
CREATE VIEW analysis.survey_timing AS
SELECT d.is_late,
       r.review_creation_date::date < d.delivered_at::date AS sent_before_delivery,
       r.review_creation_date::date - d.promised_date      AS days_after_promise,
       r.review_creation_date::date - d.delivered_at::date AS days_after_delivery,
       count(*) AS surveys
FROM analysis.order_delivery d JOIN raw.order_reviews r ON r.order_id = d.order_id
GROUP BY 1, 2, 3, 4;

-- Every figure quoted in docs/findings.md, with an ID.
CREATE VIEW analysis.stage2_figures AS
WITH d AS (SELECT * FROM analysis.order_detail),
m AS (SELECT * FROM analysis.missed_by_seller),
sv AS (SELECT * FROM analysis.survey_timing)
SELECT 'S01' AS figure_id, 'Peak months: share of all orders %' AS figure, round(100 * avg(is_peak::int), 1) AS value FROM d
UNION ALL SELECT 'S02', 'Peak months: share of late orders %', round(100 * avg(is_peak::int), 1) FROM d WHERE is_late
UNION ALL SELECT 'S03', 'Late rate %, peak months', round(100 * avg(is_late::int), 1) FROM d WHERE is_peak
UNION ALL SELECT 'S04', 'Late rate %, all other months', round(100 * avg(is_late::int), 1) FROM d WHERE NOT is_peak
UNION ALL SELECT 'S05', 'Average days in transit, peak months', round(avg(days_in_transit), 1) FROM d WHERE is_peak
UNION ALL SELECT 'S06', 'Average days in transit, all other months', round(avg(days_in_transit), 1) FROM d WHERE NOT is_peak
UNION ALL SELECT 'S07', 'Rio de Janeiro: share of all orders %', round(100 * avg((customer_state = 'RJ')::int), 1) FROM d
UNION ALL SELECT 'S08', 'Rio de Janeiro: share of late orders %', round(100 * avg((customer_state = 'RJ')::int), 1) FROM d WHERE is_late
UNION ALL SELECT 'S09', 'Rio de Janeiro late rate %, peak months', round(100 * avg(is_late::int), 1) FROM d WHERE customer_state = 'RJ' AND is_peak
UNION ALL SELECT 'S10', 'Rio de Janeiro late rate %, other months', round(100 * avg(is_late::int), 1) FROM d WHERE customer_state = 'RJ' AND NOT is_peak
UNION ALL SELECT 'S11', 'Sao Paulo late rate %, peak months', round(100 * avg(is_late::int), 1) FROM d WHERE customer_state = 'SP' AND is_peak
UNION ALL SELECT 'S12', 'Sao Paulo late rate %, other months', round(100 * avg(is_late::int), 1) FROM d WHERE customer_state = 'SP' AND NOT is_peak
UNION ALL SELECT 'S13', 'Late rate %, seller and customer in same state', round(100 * avg(is_late::int), 1) FROM d WHERE route = 'same state'
UNION ALL SELECT 'S14', 'Late rate %, seller and customer in different states', round(100 * avg(is_late::int), 1) FROM d WHERE route = 'different state'
UNION ALL SELECT 'S15', 'Late orders where the seller met the handover %', round(100 * avg((NOT missed_handover)::int), 1) FROM d WHERE is_late
UNION ALL SELECT 'S16', 'Average days in transit, on-time orders, handover met', round(avg(days_in_transit), 1) FROM d WHERE NOT is_late AND NOT missed_handover
UNION ALL SELECT 'S17', 'Average days in transit, late orders, handover met', round(avg(days_in_transit), 1) FROM d WHERE is_late AND NOT missed_handover
UNION ALL SELECT 'S18', 'Late orders with a missed handover', count(*) FROM d WHERE is_late AND missed_handover
-- Take the seller's overrun off the delivery time: would the order have been on time?
UNION ALL SELECT 'S19', 'Of those, on time if the overrun is removed', count(*) FROM d
    WHERE is_late AND missed_handover AND (delivered_at - (carrier_pickup_at - handover_deadline))::date <= promised_date
UNION ALL SELECT 'S20', 'S19 as % of all late orders', round(100.0 * count(*) FILTER (WHERE missed_handover
    AND (delivered_at - (carrier_pickup_at - handover_deadline))::date <= promised_date) / count(*), 1) FROM d WHERE is_late
UNION ALL SELECT 'S21', 'Sellers with single-seller delivered orders', count(*) FROM m
UNION ALL SELECT 'S22', 'Top 100 sellers: share of missed handovers %', round(100.0 * sum(missed_handovers) FILTER (WHERE missed_rank <= 100) / sum(missed_handovers), 1) FROM m
UNION ALL SELECT 'S23', 'Top 100 sellers: share of single-seller orders %', round(100.0 * sum(orders) FILTER (WHERE missed_rank <= 100) / sum(orders), 1) FROM m
UNION ALL SELECT 'S24', 'On-time orders: surveys sent 0-1 days after delivery %', round(100.0 * sum(surveys) FILTER (WHERE days_after_delivery IN (0, 1)) / sum(surveys), 1) FROM sv WHERE NOT is_late
UNION ALL SELECT 'S25', 'Late orders: surveys sent before delivery %', round(100.0 * sum(surveys) FILTER (WHERE sent_before_delivery) / sum(surveys), 1) FROM sv WHERE is_late
UNION ALL SELECT 'S26', 'Of those, sent 1-3 days after the promised date %', round(100.0 * sum(surveys) FILTER (WHERE days_after_promise BETWEEN 1 AND 3) / sum(surveys), 1) FROM sv WHERE is_late AND sent_before_delivery
UNION ALL SELECT 'S27', 'Rating, 4-7 days late, reviewed before delivery', round(avg(review_score), 2) FROM d WHERE days_vs_promise BETWEEN 4 AND 7 AND reviewed_before_delivery
UNION ALL SELECT 'S28', 'Rating, 4-7 days late, reviewed after delivery', round(avg(review_score), 2) FROM d WHERE days_vs_promise BETWEEN 4 AND 7 AND NOT reviewed_before_delivery
UNION ALL SELECT 'S29', 'Rating, 1-3 days late, reviewed before delivery', round(avg(review_score), 2) FROM d WHERE days_vs_promise BETWEEN 1 AND 3 AND reviewed_before_delivery
UNION ALL SELECT 'S30', 'Rating, 1-3 days late, reviewed after delivery', round(avg(review_score), 2) FROM d WHERE days_vs_promise BETWEEN 1 AND 3 AND NOT reviewed_before_delivery;
