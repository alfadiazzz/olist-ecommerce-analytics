-- Question: Which customer states generate the most revenue?
WITH scoped AS (
    SELECT year, * EXCLUDE (year) FROM items_base
    UNION ALL
    SELECT 'All' AS year, * EXCLUDE (year) FROM items_base
)
SELECT
    year,
    customer_state,
    COUNT(DISTINCT order_id) AS orders,
    SUM(price)               AS revenue
FROM scoped
GROUP BY year, customer_state
ORDER BY year, revenue DESC;
