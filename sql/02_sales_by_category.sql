-- Question: Which product categories drive revenue?
WITH scoped AS (
    SELECT year, * EXCLUDE (year) FROM items_base
    UNION ALL
    SELECT 'All' AS year, * EXCLUDE (year) FROM items_base
)
SELECT
    year,
    category,
    COUNT(DISTINCT order_id) AS orders,
    SUM(price)               AS revenue
FROM scoped
GROUP BY year, category
ORDER BY year, revenue DESC;
