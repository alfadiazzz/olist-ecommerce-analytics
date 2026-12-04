-- Question: What are the headline numbers (revenue, orders, AOV, repeat rate, rating)?
WITH scoped AS (
    SELECT year, * EXCLUDE (year) FROM items_base
    UNION ALL
    SELECT 'All' AS year, * EXCLUDE (year) FROM items_base
),
order_rating AS (       -- one rating per order, even if it was reviewed twice
    SELECT order_id, AVG(review_score) AS rating
    FROM order_reviews
    GROUP BY order_id
),
orders_scoped AS (
    SELECT DISTINCT year, order_id, customer_unique_id FROM scoped
),
customer_orders AS (
    SELECT year, customer_unique_id, COUNT(*) AS n_orders
    FROM orders_scoped
    GROUP BY year, customer_unique_id
),
sales AS (
    SELECT year, SUM(price) AS revenue, COUNT(DISTINCT order_id) AS orders
    FROM scoped GROUP BY year
),
repeat AS (
    SELECT year, AVG(CASE WHEN n_orders >= 2 THEN 1.0 ELSE 0.0 END) AS repeat_rate
    FROM customer_orders GROUP BY year
),
rating AS (
    SELECT os.year, AVG(r.rating) AS avg_rating   -- orders without a review are ignored, not 0
    FROM orders_scoped os LEFT JOIN order_rating r USING (order_id)
    GROUP BY os.year
)
SELECT
    s.year,
    s.revenue,
    s.orders,
    s.revenue / s.orders AS aov,
    r.repeat_rate,
    rt.avg_rating
FROM sales s
JOIN repeat r USING (year)
JOIN rating rt USING (year)
ORDER BY s.year;
