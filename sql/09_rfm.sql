-- Question: Which customers are most valuable, and which are slipping away (RFM)?
-- Scoring and segment rules live in the view defined in sql/00_rfm.sql.
SELECT * FROM customer_rfm ORDER BY customer_unique_id;
