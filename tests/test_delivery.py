from scripts.export_marts import run_mart as q


def test_buckets(con):
    df = q(con, "delivery_vs_rating").query("year=='All'").set_index("late_bucket")
    assert df.loc["on time", "orders"] == 1 and df.loc["on time", "avg_rating"] == 5
    assert df.loc["8-14 days late", "avg_rating"] == 2
    assert df.loc["1-3 days late", "orders"] == 1
    assert df.loc["1-3 days late", "avg_rating"] == 4  # duplicate review counted once
    assert df.loc["on time", "bucket_order"] == 1


def test_summary_excludes_null_delivery(con):
    s = q(con, "delivery_summary").set_index("year").loc["All"]
    assert s.delivered_orders == 3 and abs(s.late_rate - 2 / 3) < 1e-9


def test_summary_by_year(con):
    s = q(con, "delivery_summary").set_index("year")
    assert s.loc["2017", "delivered_orders"] == 2 and s.loc["2018", "delivered_orders"] == 1
