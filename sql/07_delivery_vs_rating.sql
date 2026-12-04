-- Question: Do late deliveries lead to worse reviews?
WITH delivered AS (
    SELECT
        year, order_id,
        date_diff('day', CAST(estimated_ts AS DATE), CAST(delivered_ts AS DATE)) AS days_late
    FROM orders_base
    WHERE order_status = 'delivered' AND delivered_ts IS NOT NULL
),
scoped AS (
    SELECT * FROM delivered
    UNION ALL
    SELECT 'All' AS year, order_id, days_late FROM delivered
),
order_rating AS (       -- one rating per order, even if it was reviewed twice
    SELECT order_id, AVG(review_score) AS rating FROM order_reviews GROUP BY order_id
),
bucketed AS (
    SELECT
        s.year, s.order_id, r.rating,
        CASE WHEN days_late <= 0  THEN 1
             WHEN days_late <= 3  THEN 2
             WHEN days_late <= 7  THEN 3
             WHEN days_late <= 14 THEN 4
             ELSE 5 END AS bucket_order
    FROM scoped s LEFT JOIN order_rating r USING (order_id)
)
SELECT
    year,
    CASE bucket_order WHEN 1 THEN 'on time'
                      WHEN 2 THEN '1-3 days late'
                      WHEN 3 THEN '4-7 days late'
                      WHEN 4 THEN '8-14 days late'
                      ELSE '15+ days late' END AS late_bucket,
    bucket_order,
    COUNT(*)    AS orders,
    AVG(rating) AS avg_rating
FROM bucketed
GROUP BY year, bucket_order
ORDER BY year, bucket_order;
