-- Question: How did revenue and order volume develop month by month?
SELECT
    month,
    COUNT(DISTINCT order_id) AS orders,
    SUM(price)               AS revenue
FROM items_base
GROUP BY month
ORDER BY month;
