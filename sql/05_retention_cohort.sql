-- Question: Of the customers who first bought in a given month, how many came back in later months?
WITH orders AS (
    SELECT DISTINCT order_id, customer_unique_id, month FROM items_base
),
first_month AS (
    SELECT customer_unique_id, MIN(month) AS cohort_month
    FROM orders GROUP BY customer_unique_id
),
activity AS (
    SELECT DISTINCT
        f.cohort_month,
        CAST(date_diff('month', f.cohort_month, o.month) AS INTEGER) AS months_since_first,
        o.customer_unique_id
    FROM orders o JOIN first_month f USING (customer_unique_id)
),
counts AS (
    SELECT cohort_month, months_since_first, COUNT(*) AS customers
    FROM activity GROUP BY cohort_month, months_since_first
)
SELECT
    c.cohort_month,
    c.months_since_first,
    c.customers,
    c.customers / s.customers AS retention_pct
FROM counts c
JOIN counts s ON s.cohort_month = c.cohort_month AND s.months_since_first = 0
ORDER BY c.cohort_month, c.months_since_first;
