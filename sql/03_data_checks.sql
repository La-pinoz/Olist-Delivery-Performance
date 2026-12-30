-- 03_data_checks.sql: data-quality checks, saved in analysis.data_checks.
-- rows_found = rows that break the check. 0 = clean.
-- What we do about each non-zero result is in docs/data_quality.md.

DROP TABLE IF EXISTS analysis.data_checks;

CREATE TABLE analysis.data_checks AS

-- A. Did every row load? Expected counts were taken from the CSV files.
SELECT 'A1' AS check_id, 'Tables whose row count differs from the CSV' AS check_name, count(*) AS rows_found
FROM (VALUES
    ('customers',      99441, (SELECT count(*) FROM raw.customers)),
    ('geolocation',  1000163, (SELECT count(*) FROM raw.geolocation)),
    ('order_items',   112650, (SELECT count(*) FROM raw.order_items)),
    ('order_payments',103886, (SELECT count(*) FROM raw.order_payments)),
    ('order_reviews',  99224, (SELECT count(*) FROM raw.order_reviews)),
    ('orders',         99441, (SELECT count(*) FROM raw.orders)),
    ('products',       32951, (SELECT count(*) FROM raw.products)),
    ('sellers',         3095, (SELECT count(*) FROM raw.sellers)),
    ('translation',       71, (SELECT count(*) FROM raw.category_translation))
) t(table_name, expected, loaded)
WHERE expected <> loaded

-- B. Are the keys unique?
UNION ALL SELECT 'B1', 'Duplicate order_id in orders', count(*) - count(DISTINCT order_id) FROM raw.orders
UNION ALL SELECT 'B2', 'Duplicate customer_id in customers', count(*) - count(DISTINCT customer_id) FROM raw.customers
UNION ALL SELECT 'B3', 'Duplicate order_id + order_item_id in items', count(*) - count(DISTINCT (order_id, order_item_id)) FROM raw.order_items
UNION ALL SELECT 'B4', 'Duplicate seller_id in sellers', count(*) - count(DISTINCT seller_id) FROM raw.sellers
UNION ALL SELECT 'B5', 'Duplicate product_id in products', count(*) - count(DISTINCT product_id) FROM raw.products
UNION ALL SELECT 'B6', 'Repeated review_id in reviews', count(*) - count(DISTINCT review_id) FROM raw.order_reviews
UNION ALL SELECT 'B7', 'Orders with more than one review', count(*)
    FROM (SELECT order_id FROM raw.order_reviews GROUP BY order_id HAVING count(*) > 1) x

-- C. Do the tables join?
UNION ALL SELECT 'C1', 'Orders with no matching customer', count(*)
    FROM raw.orders o WHERE NOT EXISTS (SELECT 1 FROM raw.customers c WHERE c.customer_id = o.customer_id)
UNION ALL SELECT 'C2', 'Items with no matching order', count(*)
    FROM raw.order_items i WHERE NOT EXISTS (SELECT 1 FROM raw.orders o WHERE o.order_id = i.order_id)
UNION ALL SELECT 'C3', 'Items with no matching seller', count(*)
    FROM raw.order_items i WHERE NOT EXISTS (SELECT 1 FROM raw.sellers s WHERE s.seller_id = i.seller_id)
UNION ALL SELECT 'C4', 'Reviews with no matching order', count(*)
    FROM raw.order_reviews r WHERE NOT EXISTS (SELECT 1 FROM raw.orders o WHERE o.order_id = r.order_id)
UNION ALL SELECT 'C5', 'Orders with no items (any status)', count(*)
    FROM raw.orders o WHERE NOT EXISTS (SELECT 1 FROM raw.order_items i WHERE i.order_id = o.order_id)
UNION ALL SELECT 'C6', 'Delivered orders with no items', count(*)
    FROM raw.orders o WHERE order_status = 'delivered'
     AND NOT EXISTS (SELECT 1 FROM raw.order_items i WHERE i.order_id = o.order_id)
UNION ALL SELECT 'C7', 'Delivered orders with no review', count(*)
    FROM raw.orders o WHERE order_status = 'delivered'
     AND NOT EXISTS (SELECT 1 FROM raw.order_reviews r WHERE r.order_id = o.order_id)

-- D. Are the dates complete and in a sensible order?
UNION ALL SELECT 'D1', 'Status delivered but no delivery date', count(*) FROM raw.orders
    WHERE order_status = 'delivered' AND order_delivered_customer_date IS NULL
UNION ALL SELECT 'D2', 'Has a delivery date but status is not delivered', count(*) FROM raw.orders
    WHERE order_status <> 'delivered' AND order_delivered_customer_date IS NOT NULL
UNION ALL SELECT 'D3', 'Has a delivery date and status delivered, but no carrier pickup date', count(*) FROM raw.orders
    WHERE order_status = 'delivered' AND order_delivered_customer_date IS NOT NULL AND order_delivered_carrier_date IS NULL
UNION ALL SELECT 'D4', 'Orders with no promised date', count(*) FROM raw.orders WHERE order_estimated_delivery_date IS NULL
UNION ALL SELECT 'D5', 'Promised date has a time of day (not midnight)', count(*) FROM raw.orders
    WHERE order_estimated_delivery_date::time <> '00:00'
UNION ALL SELECT 'D6', 'Delivered before purchase', count(*) FROM raw.orders
    WHERE order_delivered_customer_date < order_purchase_timestamp
UNION ALL SELECT 'D7', 'Carrier pickup before purchase', count(*) FROM raw.orders
    WHERE order_delivered_carrier_date < order_purchase_timestamp
UNION ALL SELECT 'D8', 'Carrier pickup before payment approval', count(*) FROM raw.orders
    WHERE order_delivered_carrier_date < order_approved_at
UNION ALL SELECT 'D9', 'Delivered before carrier pickup', count(*) FROM raw.orders
    WHERE order_delivered_customer_date < order_delivered_carrier_date
UNION ALL SELECT 'D10', 'Item handover deadline after the promised delivery date', count(*)
    FROM raw.order_items i JOIN raw.orders o USING (order_id)
    WHERE i.shipping_limit_date::date > o.order_estimated_delivery_date::date
UNION ALL SELECT 'D11', 'Purchased outside Jan 2017 to Aug 2018 (thin months)', count(*) FROM raw.orders
    WHERE order_purchase_timestamp < '2017-01-01' OR order_purchase_timestamp >= '2018-09-01'

-- E. Do the values make sense?
UNION ALL SELECT 'E1', 'Review score missing or outside 1-5', count(*) FROM raw.order_reviews
    WHERE review_score IS NULL OR review_score NOT BETWEEN 1 AND 5
UNION ALL SELECT 'E2', 'Item price zero, negative or missing', count(*) FROM raw.order_items WHERE price IS NULL OR price <= 0
UNION ALL SELECT 'E3', 'Customer state is not a 2-letter code', count(*) FROM raw.customers
    WHERE customer_state IS NULL OR customer_state !~ '^[A-Z]{2}$'
UNION ALL SELECT 'E4', 'Orders with more than one seller', count(*)
    FROM (SELECT order_id FROM raw.order_items GROUP BY order_id HAVING count(DISTINCT seller_id) > 1) x;
