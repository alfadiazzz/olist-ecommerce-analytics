from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from scripts.build_db import build_db
from scripts.export_marts import export_marts

APP = str(Path(__file__).resolve().parent.parent / "app" / "streamlit_app.py")
FIXTURE_RAW = Path(__file__).parent / "fixtures" / "raw"


@pytest.fixture
def app(tmp_path, monkeypatch):
    build_db(FIXTURE_RAW, tmp_path / "t.duckdb")
    export_marts(tmp_path / "t.duckdb", tmp_path / "d")
    monkeypatch.setenv("OLIST_DATA_DIR", str(tmp_path / "d"))
    return AppTest.from_file(APP, default_timeout=30).run()


def test_app_renders(app):
    assert not app.exception
    assert len(app.tabs) == 4
    assert [m.label for m in app.metric[:5]] == ["Revenue", "Orders", "AOV", "Repeat rate", "Avg rating"]


def test_year_filter(app):
    assert "460" in app.metric[0].value
    app.selectbox[0].select("2017").run()
    assert not app.exception and "250" in app.metric[0].value


def test_app_missing_data(tmp_path, monkeypatch):
    monkeypatch.setenv("OLIST_DATA_DIR", str(tmp_path / "none"))
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception and "Data not found" in at.error[0].value


def test_sales_tab_shows_monthly_orders(app):
    titles = [str(c.proto) for c in app.tabs[0].get("plotly_chart")]
    assert any("Monthly revenue" in t for t in titles)  # sanity: titles are readable
    assert any("Monthly orders" in t for t in titles)
