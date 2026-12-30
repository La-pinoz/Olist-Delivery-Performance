-- 01_schema.sql: one raw table per Olist CSV.
-- No primary keys here on purpose: 03_data_checks.sql tests uniqueness and
-- reports problems, instead of the load failing on the first bad row.
-- Re-running rebuilds the two project schemas from scratch.

SET client_min_messages = warning;

DROP SCHEMA IF EXISTS analysis CASCADE;
DROP SCHEMA IF EXISTS raw CASCADE;
CREATE SCHEMA raw;       -- data exactly as published
CREATE SCHEMA analysis;  -- checks, definitions, metrics

CREATE TABLE raw.customers (
    customer_id              text,   -- one per ORDER in this dataset
    customer_unique_id       text,   -- one per person
    customer_zip_code_prefix text,   -- text keeps leading zeros
    customer_city            text,
    customer_state           text
);

CREATE TABLE raw.geolocation (
    geolocation_zip_code_prefix text,
    geolocation_lat             double precision,
    geolocation_lng             double precision,
    geolocation_city            text,
    geolocation_state           text
);

CREATE TABLE raw.order_items (
    order_id            text,
    order_item_id       integer,
    product_id          text,
    seller_id           text,
    shipping_limit_date timestamp,   -- seller's deadline to hand over to carrier
    price               numeric(10,2),
    freight_value       numeric(10,2)
);

CREATE TABLE raw.order_payments (
    order_id             text,
    payment_sequential   integer,
    payment_type         text,
    payment_installments integer,
    payment_value        numeric(10,2)
);

CREATE TABLE raw.order_reviews (
    review_id               text,
    order_id                text,
    review_score            integer,
    review_comment_title    text,
    review_comment_message  text,
    review_creation_date    timestamp,   -- when the survey was sent
    review_answer_timestamp timestamp    -- when the customer answered
);

CREATE TABLE raw.orders (
    order_id                      text,
    customer_id                   text,
    order_status                  text,
    order_purchase_timestamp      timestamp,
    order_approved_at             timestamp,
    order_delivered_carrier_date  timestamp,   -- carrier pickup
    order_delivered_customer_date timestamp,
    order_estimated_delivery_date timestamp    -- promised date, stored as midnight
);

-- "lenght" is misspelled in the source file; kept so names match the CSV.
CREATE TABLE raw.products (
    product_id                 text,
    product_category_name      text,
    product_name_lenght        integer,
    product_description_lenght integer,
    product_photos_qty         integer,
    product_weight_g           integer,
    product_length_cm          integer,
    product_height_cm          integer,
    product_width_cm           integer
);

CREATE TABLE raw.sellers (
    seller_id              text,
    seller_zip_code_prefix text,
    seller_city            text,
    seller_state           text
);

CREATE TABLE raw.category_translation (
    product_category_name         text,
    product_category_name_english text
);
