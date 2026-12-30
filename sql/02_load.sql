-- 02_load.sql: load the nine CSVs.
-- \copy reads from psql's current folder, so psql must be started in the
-- folder holding the CSVs (scripts/run_stage1.ps1 does this).

SET client_encoding = 'UTF8';

\copy raw.customers            FROM 'olist_customers_dataset.csv'           WITH (FORMAT csv, HEADER true)
\copy raw.geolocation          FROM 'olist_geolocation_dataset.csv'         WITH (FORMAT csv, HEADER true)
\copy raw.order_items          FROM 'olist_order_items_dataset.csv'         WITH (FORMAT csv, HEADER true)
\copy raw.order_payments       FROM 'olist_order_payments_dataset.csv'      WITH (FORMAT csv, HEADER true)
\copy raw.order_reviews        FROM 'olist_order_reviews_dataset.csv'       WITH (FORMAT csv, HEADER true)
\copy raw.orders               FROM 'olist_orders_dataset.csv'              WITH (FORMAT csv, HEADER true)
\copy raw.products             FROM 'olist_products_dataset.csv'            WITH (FORMAT csv, HEADER true)
\copy raw.sellers              FROM 'olist_sellers_dataset.csv'             WITH (FORMAT csv, HEADER true)
\copy raw.category_translation FROM 'product_category_name_translation.csv' WITH (FORMAT csv, HEADER true)

CREATE INDEX ON raw.orders (order_id);
CREATE INDEX ON raw.order_items (order_id);
CREATE INDEX ON raw.order_reviews (order_id);
CREATE INDEX ON raw.customers (customer_id);
ANALYZE;
