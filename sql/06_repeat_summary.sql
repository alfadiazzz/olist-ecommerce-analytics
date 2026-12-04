-- Question: How many customers buy more than once, and how long until their second order?
WITH orders AS (
    SELECT order_id, customer_unique_id, MIN(purchase_ts) AS purchase_ts
    FROM items_base GROUP BY order_id, customer_unique_id
),
ranked AS (
    SELECT
        customer_unique_id,
        purchase_ts,
        ROW_NUMBER() OVER (PARTITION BY customer_unique_id ORDER BY purchase_ts) AS n
    FROM orders
),
second AS (
    SELECT
        f.customer_unique_id,
        date_diff('day', f.purchase_ts, s.purchase_ts) AS days_to_second
    FROM ranked f JOIN ranked s
      ON s.customer_unique_id = f.customer_unique_id AND f.n = 1 AND s.n = 2
)
SELECT
    (SELECT COUNT(DISTINCT customer_unique_id) FROM orders)          AS customers,
    (SELECT COUNT(*) FROM second)                                    AS repeat_customers,
    (SELECT COUNT(*) FROM second) / (SELECT COUNT(DISTINCT customer_unique_id) FROM orders) AS repeat_rate,
    (SELECT CAST(MEDIAN(days_to_second) AS DOUBLE) FROM second)      AS median_days_to_second;
