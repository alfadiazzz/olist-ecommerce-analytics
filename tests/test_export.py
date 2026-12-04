from pathlib import Path

import pandas as pd
import pytest

from scripts.build_db import build_db
from scripts.export_marts import export_marts

FIXTURE_RAW = Path(__file__).parent / "fixtures" / "raw"
REAL = Path(__file__).resolve().parent.parent / "app" / "data"
EXPECTED = {
    "sales_monthly", "sales_by_category", "sales_by_state", "kpis", "retention_cohort",
    "repeat_summary", "delivery_vs_rating", "delivery_summary", "rfm", "rfm_segments",
}


def test_export_fixture(tmp_path):
    db = tmp_path / "t.duckdb"
    build_db(FIXTURE_RAW, db)
    paths = export_marts(db, tmp_path / "out")
    assert {p.stem for p in paths} == EXPECTED
    assert all(p.exists() for p in paths)
    assert pd.read_parquet(tmp_path / "out" / "kpis.parquet").set_index("year").loc["All", "revenue"] == 460


real = pytest.mark.skipif(not (REAL / "kpis.parquet").exists(), reason="real data not exported yet")


@real
def test_real_repeat_rate_plausible():
    k = pd.read_parquet(REAL / "kpis.parquet").set_index("year")
    assert 0 < k.loc["All", "repeat_rate"] < 0.10  # 0 means customer_id was used instead of customer_unique_id


@real
def test_real_months_in_window():
    m = pd.to_datetime(pd.read_parquet(REAL / "sales_monthly.parquet").month)
    assert m.min() >= pd.Timestamp("2017-01-01") and m.max() <= pd.Timestamp("2018-08-01")


@real
def test_real_revenue_positive():
    assert pd.read_parquet(REAL / "kpis.parquet").set_index("year").loc["All", "revenue"] > 0


@real
def test_real_categories_english():
    cats = pd.read_parquet(REAL / "sales_by_category.parquet").category
    portuguese = ("beleza", "informatica", "moveis", "esporte", "cama")
    assert not any(c.startswith(portuguese) for c in cats)
