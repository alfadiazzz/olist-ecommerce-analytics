from scripts.export_marts import run_mart as q

SEGMENTS = {"Champions", "Loyal", "New High-Value", "Promising", "At Risk", "Lost", "Others"}


def test_rfm_values(con):
    df = q(con, "rfm").set_index("customer_unique_id")
    assert df.loc["u1", "frequency"] == 2 and df.loc["u1", "monetary"] == 250
    assert df.loc["u1", "f_score"] == 2 and df.loc["u2", "f_score"] == 1
    assert df.loc["u5", "recency_days"] == 1  # snapshot 2018-04-02
    assert df.loc["u1", "recency_days"] == 393  # last order 2017-03-05
    assert set(df.segment) <= SEGMENTS


def test_segments_share(con):
    s = q(con, "rfm_segments")
    assert abs(s.revenue_share.sum() - 1) < 1e-9 and s.customers.sum() == 3


def test_tied_customers_get_equal_scores():
    """Customers with identical recency or spend must land in the same quintile (NTILE splits ties)."""
    import duckdb
    from pathlib import Path

    c = duckdb.connect()
    # 10 customers: c0..c5 bought on the same day for the same price, c6..c9 differ.
    c.execute("CREATE TABLE items_base (order_id VARCHAR, customer_unique_id VARCHAR, purchase_ts TIMESTAMP, price DOUBLE)")
    rows = [(f"o{i}", f"c{i}", "2018-01-01" if i < 6 else f"2018-0{i - 4}-01", 50.0 if i < 6 else 10.0 * i) for i in range(10)]
    c.executemany("INSERT INTO items_base VALUES (?, ?, ?, ?)", rows)
    c.execute((Path(__file__).resolve().parent.parent / "sql" / "00_rfm.sql").read_text())
    tied = c.execute("SELECT DISTINCT r_score, m_score FROM customer_rfm WHERE customer_unique_id IN ('c0','c1','c2','c3','c4','c5')").fetchall()
    assert len(tied) == 1
