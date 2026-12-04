from scripts.export_marts import run_mart as q


def test_monthly(con):
    df = q(con, "sales_monthly")
    assert [str(m)[:7] for m in df.month] == ["2017-01", "2017-03", "2018-02", "2018-04"]
    assert df.revenue.tolist() == [100.0, 150.0, 200.0, 10.0]


def test_category_all(con):
    df = q(con, "sales_by_category").query("year=='All'").sort_values("category")
    assert df.category.tolist() == ["computers_accessories", "health_beauty", "unknown"]
    assert df.revenue.tolist() == [250.0, 200.0, 10.0]


def test_state_by_year(con):
    df = q(con, "sales_by_state").set_index(["year", "customer_state"])
    assert df.loc[("All", "SP"), "revenue"] == 250
    assert df.loc[("2018", "RJ"), "revenue"] == 210


def test_kpis(con):
    k = q(con, "kpis").set_index("year")
    assert k.loc["All", "revenue"] == 460 and k.loc["All", "orders"] == 4
    assert k.loc["All", "aov"] == 115
    assert abs(k.loc["All", "repeat_rate"] - 1 / 3) < 1e-9
    assert abs(k.loc["All", "avg_rating"] - 11 / 3) < 1e-9  # duplicate o3 review counted once
    assert k.loc["2017", "revenue"] == 250 and k.loc["2018", "revenue"] == 210
