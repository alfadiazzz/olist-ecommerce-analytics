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
