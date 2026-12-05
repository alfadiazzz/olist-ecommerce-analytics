-- View customer_rfm: RFM scores and segment per customer (used by 09_rfm.sql and 10_rfm_segments.sql).
-- Most Olist customers order only once, so frequency gets fixed scores
-- (1, 2, 3+ orders) instead of quintiles; R and M use quintiles (1-5).
CREATE OR REPLACE VIEW customer_rfm AS
WITH snapshot AS (
    SELECT CAST(MAX(purchase_ts) AS DATE) + 1 AS snapshot_date FROM items_base
),
customers AS (
    SELECT
        customer_unique_id,
        date_diff('day', CAST(MAX(purchase_ts) AS DATE), (SELECT snapshot_date FROM snapshot)) AS recency_days,
        COUNT(DISTINCT order_id) AS frequency,
        SUM(price)               AS monetary
    FROM items_base
    GROUP BY customer_unique_id
),
scored AS (
    SELECT
        *,
        -- PERCENT_RANK gives tied values the same rank, so equal customers get equal scores (NTILE would split them).
        6 - GREATEST(1, CEIL(5 * PERCENT_RANK() OVER (ORDER BY recency_days))) AS r_score,
        CASE WHEN frequency >= 3 THEN 3 ELSE frequency END AS f_score,
        GREATEST(1, CEIL(5 * PERCENT_RANK() OVER (ORDER BY monetary))) AS m_score
    FROM customers
)
SELECT
    *,
    CASE
        WHEN r_score >= 4 AND f_score >= 2 THEN 'Champions'
        WHEN f_score >= 2                  THEN 'Loyal'
        WHEN r_score >= 4 AND m_score >= 4 THEN 'New High-Value'
        WHEN r_score >= 4                  THEN 'Promising'
        WHEN r_score <= 2 AND m_score >= 4 THEN 'At Risk'
        WHEN r_score <= 2                  THEN 'Lost'
        ELSE 'Others'
    END AS segment
FROM scored;
