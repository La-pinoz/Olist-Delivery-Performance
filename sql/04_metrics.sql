-- 04_metrics.sql: the project's definitions, written once.
-- Later analysis, Excel and Power BI should read these views, not raw tables.

DROP VIEW IF EXISTS analysis.headline_metrics;
DROP VIEW IF EXISTS analysis.order_delivery;

-- One row per delivered order that has a delivery date.
CREATE VIEW analysis.order_delivery AS
WITH deadline AS (            -- latest seller deadline on the order
    SELECT order_id, max(shipping_limit_date) AS handover_deadline
    FROM raw.order_items
    GROUP BY order_id
),
latest_review AS (            -- one review per order: the last one answered
    SELECT DISTINCT ON (order_id) order_id, review_score, review_answer_timestamp
    FROM raw.order_reviews
    ORDER BY order_id, review_answer_timestamp DESC
)
SELECT
    o.order_id,
    c.customer_state,
    o.order_purchase_timestamp                AS purchased_at,
    o.order_delivered_carrier_date            AS carrier_pickup_at,
    o.order_delivered_customer_date           AS delivered_at,
    o.order_estimated_delivery_date::date     AS promised_date,
    d.handover_deadline,
    -- date minus date gives whole days; negative = early
    o.order_delivered_customer_date::date - o.order_estimated_delivery_date::date AS days_vs_promise,
    o.order_estimated_delivery_date::date - o.order_purchase_timestamp::date      AS promise_days,
    o.order_delivered_customer_date::date > o.order_estimated_delivery_date::date AS is_late,
    -- NULL when the pickup date is missing: unknown, not "on time"
    o.order_delivered_carrier_date > d.handover_deadline                          AS missed_handover,
    r.review_score,
    r.review_answer_timestamp < o.order_delivered_customer_date                   AS reviewed_before_delivery
FROM raw.orders o
JOIN raw.customers c      ON c.customer_id = o.customer_id
LEFT JOIN deadline d      ON d.order_id = o.order_id
LEFT JOIN latest_review r ON r.order_id = o.order_id
WHERE o.order_status = 'delivered'
  AND o.order_delivered_customer_date IS NOT NULL;

-- avg(CASE ... 100/0) = percentage of rows meeting the condition.
CREATE VIEW analysis.headline_metrics AS
WITH d AS (SELECT * FROM analysis.order_delivery)
SELECT 'M01' AS metric_id, 'Delivered orders (population)' AS metric, count(*)::numeric AS value FROM d
UNION ALL SELECT 'M02', 'Late orders', count(*) FROM d WHERE is_late
UNION ALL SELECT 'M03', 'Late rate %, calendar date (our definition)', round(avg(CASE WHEN is_late THEN 100.0 ELSE 0 END), 2) FROM d
UNION ALL SELECT 'M04', 'Late rate %, timestamp (for comparison only)', round(avg(CASE WHEN delivered_at > promised_date THEN 100.0 ELSE 0 END), 2) FROM d
UNION ALL SELECT 'M05', 'Median days versus promise (negative = early)', percentile_cont(0.5) WITHIN GROUP (ORDER BY days_vs_promise)::numeric FROM d
UNION ALL SELECT 'M06', 'Average rating, on time', round(avg(review_score), 2) FROM d WHERE NOT is_late
UNION ALL SELECT 'M07', 'Average rating, late', round(avg(review_score), 2) FROM d WHERE is_late
UNION ALL SELECT 'M08', 'Rated 1-2 stars %, on time', round(avg(CASE WHEN review_score <= 2 THEN 100.0 ELSE 0 END), 1) FROM d WHERE NOT is_late AND review_score IS NOT NULL
UNION ALL SELECT 'M09', 'Rated 1-2 stars %, late', round(avg(CASE WHEN review_score <= 2 THEN 100.0 ELSE 0 END), 1) FROM d WHERE is_late AND review_score IS NOT NULL
UNION ALL SELECT 'M10', 'Late orders with a missed handover %', round(avg(CASE WHEN missed_handover THEN 100.0 ELSE 0 END), 1) FROM d WHERE is_late AND missed_handover IS NOT NULL
UNION ALL SELECT 'M11', 'Late rate % when handover missed', round(avg(CASE WHEN is_late THEN 100.0 ELSE 0 END), 1) FROM d WHERE missed_handover
UNION ALL SELECT 'M12', 'Late rate % when handover met', round(avg(CASE WHEN is_late THEN 100.0 ELSE 0 END), 1) FROM d WHERE NOT missed_handover
UNION ALL SELECT 'M13', 'Late, reviewed orders: review answered before delivery %', round(avg(CASE WHEN reviewed_before_delivery THEN 100.0 ELSE 0 END), 1) FROM d WHERE is_late AND review_score IS NOT NULL
UNION ALL SELECT 'M14', 'Average rating, late, answered before delivery', round(avg(review_score), 2) FROM d WHERE is_late AND reviewed_before_delivery
UNION ALL SELECT 'M15', 'Average rating, late, answered after delivery', round(avg(review_score), 2) FROM d WHERE is_late AND NOT reviewed_before_delivery;
