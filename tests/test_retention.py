from scripts.export_marts import run_mart as q


def test_cohort(con):
    df = q(con, "retention_cohort")
    jan = df[df.cohort_month.astype(str).str.startswith("2017-01")].set_index("months_since_first")
    assert jan.loc[0, "customers"] == 1 and jan.loc[2, "retention_pct"] == 1.0
    assert set(df.months_since_first[df.cohort_month.astype(str).str.startswith("2018-02")]) == {0}


def test_repeat_summary(con):
    r = q(con, "repeat_summary").iloc[0]
    assert r.customers == 3 and r.repeat_customers == 1
    assert r.median_days_to_second == 54
