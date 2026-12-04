-- Base views shared by every analysis.
-- Rules applied once here: analysis window 2017-01-01..2018-08-31,
-- customers identified by customer_unique_id, English category names.

CREATE OR REPLACE VIEW orders_base AS
SELECT
    o.order_id,
    c.customer_unique_id,
    c.customer_state,
    o.order_status,
    CAST(o.order_purchase_timestamp AS TIMESTAMP)               AS purchase_ts,
    strftime(CAST(o.order_purchase_timestamp AS TIMESTAMP), '%Y') AS year,
    CAST(date_trunc('month', CAST(o.order_purchase_timestamp AS TIMESTAMP)) AS DATE) AS month,
    CAST(o.order_delivered_customer_date AS TIMESTAMP)          AS delivered_ts,
    CAST(o.order_estimated_delivery_date AS TIMESTAMP)          AS estimated_ts
FROM orders o
JOIN customers c USING (customer_id)
WHERE CAST(o.order_purchase_timestamp AS TIMESTAMP) >= TIMESTAMP '2017-01-01'
  AND CAST(o.order_purchase_timestamp AS TIMESTAMP) <  TIMESTAMP '2018-09-01';

-- Revenue lines: delivered orders only, price excludes freight.
CREATE OR REPLACE VIEW items_base AS
SELECT
    ob.order_id,
    ob.customer_unique_id,
    ob.customer_state,
    ob.year,
    ob.month,
    ob.purchase_ts,
    COALESCE(t.product_category_name_english, 'unknown') AS category,
    CAST(i.price AS DOUBLE)         AS price,
    CAST(i.freight_value AS DOUBLE) AS freight
FROM order_items i
JOIN orders_base ob USING (order_id)
LEFT JOIN products p USING (product_id)
LEFT JOIN product_category_name_translation t
       ON t.product_category_name = p.product_category_name
WHERE ob.order_status = 'delivered';
