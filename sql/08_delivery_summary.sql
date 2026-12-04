-- Question: How often are orders late, and how long does delivery take?
WITH delivered AS (
    SELECT
        year,
        date_diff('day', CAST(estimated_ts AS DATE), CAST(delivered_ts AS DATE)) AS days_late,
        date_diff('day', purchase_ts, delivered_ts) AS delivery_days
    FROM orders_base
    WHERE order_status = 'delivered' AND delivered_ts IS NOT NULL
),
scoped AS (
    SELECT * FROM delivered
    UNION ALL
    SELECT 'All' AS year, days_late, delivery_days FROM delivered
)
SELECT
    year,
    COUNT(*)                                          AS delivered_orders,
    AVG(CASE WHEN days_late > 0 THEN 1.0 ELSE 0.0 END) AS late_rate,
    AVG(delivery_days)                                AS avg_delivery_days
FROM scoped
GROUP BY year
ORDER BY year;
