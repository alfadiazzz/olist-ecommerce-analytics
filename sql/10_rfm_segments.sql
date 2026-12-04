-- Question: How big is each RFM segment and how much revenue does it bring?
SELECT
    segment,
    COUNT(*)                          AS customers,
    SUM(monetary)                     AS revenue,
    SUM(monetary) / SUM(SUM(monetary)) OVER () AS revenue_share
FROM customer_rfm
GROUP BY segment
ORDER BY revenue DESC;
