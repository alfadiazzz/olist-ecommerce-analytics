# Olist E-Commerce Analytics Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A public portfolio repo that answers four e-commerce business questions with SQL against the Olist dataset and shows them in a deployed Streamlit dashboard.

**Architecture:** Raw Olist CSVs are loaded into a local DuckDB file. Two base views apply every shared rule: the time window, delivered-only revenue, English category names, and `customer_unique_id`. Each mart is one numbered `.sql` file holding a single SELECT. An export script runs them all and writes small Parquet files to `app/data/`. The Streamlit app and the notebook read those results. All SQL logic is tested against a tiny handwritten fixture dataset, so the work can proceed before the real data arrives.

**Tech Stack:** Python 3.11+, DuckDB, pandas, pyarrow, Streamlit, Plotly, pytest, Jupyter.

**Spec:** `docs/superpowers/specs/2026-12-05-olist-ecommerce-analytics-design.md`

## Global Constraints

- Analysis window: purchases from `2017-01-01` through `2018-08-31` inclusive, for **every** number. 2018 is labelled `2018 (Jan–Aug)` in the UI.
- Customer identity is `customer_unique_id` everywhere, never `customer_id`.
- Revenue is `SUM(order_items.price)` over `order_status = 'delivered'` orders. Freight is excluded unless a column is explicitly named `freight`.
- Category names are in English, taken from `product_category_name_translation`. A missing translation becomes `'unknown'`.
- Raw CSVs (`data/raw/`) and `*.duckdb` are never committed. `app/data/*.parquet` is committed.
- The app reads only `app/data/*.parquet`.
- README, UI and comments are in English. Credit to Olist and the license CC BY-NC-SA 4.0 appear in both the README and the app footer.
- Year filter values: `All`, `2017`, `2018`. Year-scoped marts carry a `year` VARCHAR column with exactly those values.
- No dbt, Airflow, ML, or extra dependencies beyond the Tech Stack.

## Review Focus

1. **The real translation CSV starts with a UTF-8 BOM.** The first column may load as `﻿product_category_name`. Expected: the join still works. Pinned in Task 1 (fixture file written with a BOM).
2. **Products with an empty or untranslated category.** Expected: they show as `'unknown'` and are not dropped from revenue. Pinned in Task 2.
3. **Delivered orders with a NULL delivered date** (these exist in the real data). Expected: they are excluded from delivery stats but still count in sales. Pinned in Task 4.
4. **Orders with more than one review row, or none.** Expected: the average rating is computed per order, each order is counted once, and orders without a review are left out of the rating rather than counted as 0. Pinned in Task 2 (KPI) and Task 4.
5. **The app starts before `app/data/` exists.** Expected: a clear `st.error` telling the user to run the export, not a traceback. Pinned in Task 7.

---

## File Structure

```
.gitignore  requirements.txt  pytest.ini  README.md
scripts/__init__.py
scripts/build_db.py        # CSVs → DuckDB tables + base views
scripts/export_marts.py    # run sql/NN_*.sql → app/data/<name>.parquet
sql/00_base.sql            # views: orders_base, items_base
sql/01_sales_monthly.sql … sql/10_rfm_segments.sql
tests/fixtures/raw/*.csv   # tiny handwritten Olist-shaped data
tests/conftest.py          # fixture `con` = DuckDB built from fixtures
tests/test_build_db.py  tests/test_sales.py  tests/test_retention.py
tests/test_delivery.py  tests/test_rfm.py  tests/test_export.py  tests/test_app.py
notebooks/analysis.ipynb
app/streamlit_app.py
app/data/*.parquet
```

### Fixture dataset (used by every test; real Olist column names and file names)

| order | customer_id → unique_id (state) | status | purchase | delivered | estimated | items (product, price, freight) | review |
|---|---|---|---|---|---|---|---|
| o1 | c1 → u1 (SP) | delivered | 2017-01-10 | 2017-01-15 | 2017-01-20 | p1 100 10 | 5 |
| o2 | c2 → u1 (SP) | delivered | 2017-03-05 | 2017-03-20 | 2017-03-10 | p2 50 5; p1 100 10 | 2 |
| o3 | c3 → u2 (RJ) | delivered | 2018-02-01 | 2018-02-05 | 2018-02-03 | p2 200 20 | 4, and a duplicate review row 4 |
| o4 | c4 → u3 (MG) | canceled | 2018-03-01 | – | 2018-03-10 | p1 30 3 | – |
| o5 | c5 → u4 (SP) | delivered | 2016-12-01 | 2016-12-05 | 2016-12-10 | p1 999 0 | 1 |
| o6 | c6 → u3 (MG) | delivered | 2018-09-02 | 2018-09-06 | 2018-09-10 | p2 999 0 | 5 |
| o7 | c7 → u5 (RJ) | delivered | 2018-04-01 | (empty) | 2018-04-10 | p3 10 1 | – |

Products: p1 `beleza_saude`, p2 `informatica_acessorios`, p3 empty category. Translation: `beleza_saude,health_beauty` and `informatica_acessorios,computers_accessories`. The translation file is written **with a UTF-8 BOM**. Payments: one row per order, `payment_value` = items + freight. Sellers: one seller `s1` used by every item. Geolocation: one row.

Expected values in the window (delivered: o1, o2, o3, o7):
- All: revenue 460, orders 4, AOV 115, customers 3 (u1, u2, u5), repeat rate 1/3, avg rating (5+2+4)/3 = 3.667.
- 2017: revenue 250, orders 2. 2018: revenue 210, orders 2.
- Categories (All): computers_accessories 250, health_beauty 200, unknown 10.

---

### Task 1: Repo scaffold, fixture data, `build_db` and base views

**Files:**
- Create: `.gitignore`, `requirements.txt`, `pytest.ini` (`pythonpath = .`, `testpaths = tests`), `scripts/__init__.py`, `scripts/build_db.py`, `sql/00_base.sql`, `tests/fixtures/raw/*.csv` (9 files, see Fixture dataset), `tests/conftest.py`
- Test: `tests/test_build_db.py`

**Interfaces:**
- Produces: `build_db(raw_dir: Path, db_path: Path) -> None`. It creates one table per CSV, named by the file stem with the `olist_` prefix and `_dataset` suffix removed (`orders`, `order_items`, `order_payments`, `order_reviews`, `customers`, `products`, `sellers`, `geolocation`, `product_category_name_translation`). It then executes `sql/00_base.sql`. It overwrites an existing db file. CLI: `python -m scripts.build_db` uses `data/raw` → `olist.duckdb`.
- Produces: view `orders_base(order_id, customer_unique_id, customer_state, order_status, purchase_ts TIMESTAMP, year VARCHAR, month DATE, delivered_ts TIMESTAMP, estimated_ts TIMESTAMP)`. It contains all statuses, but only orders inside the window.
- Produces: view `items_base(order_id, customer_unique_id, customer_state, year, month, purchase_ts, category VARCHAR, price DOUBLE, freight DOUBLE)`. It contains delivered, in-window orders only.
- Produces: pytest fixture `con` in `conftest.py`, a `duckdb.DuckDBPyConnection` built from `tests/fixtures/raw` into `tmp_path`.

- [ ] **Step 1:** `git init`. Write `.gitignore` (`data/raw/`, `*.duckdb`, `.ipynb_checkpoints/`, `__pycache__/`, `.venv/`) and `requirements.txt` (`duckdb`, `pandas`, `pyarrow`, `streamlit`, `plotly`, `pytest`, `jupyter`, `nbconvert`). Create the venv and `pip install -r requirements.txt`.
- [ ] **Step 2:** Write the fixture CSVs exactly as in the table, with real Olist headers. The translation file must start with a BOM (`﻿`).
- [ ] **Step 3: Write the failing tests** in `tests/test_build_db.py`:

```python
def test_tables_loaded(con):
    names = {r[0] for r in con.sql("SHOW TABLES").fetchall()}
    assert {"orders","order_items","customers","products","product_category_name_translation"} <= names

def test_orders_base_window(con):
    ids = {r[0] for r in con.sql("SELECT order_id FROM orders_base").fetchall()}
    assert ids == {"o1","o2","o3","o4","o7"}   # o5 (2016-12) and o6 (2018-09) excluded

def test_items_base_delivered_english(con):
    rows = con.sql("SELECT category, SUM(price) FROM items_base GROUP BY 1 ORDER BY 1").fetchall()
    assert rows == [("computers_accessories",250.0),("health_beauty",200.0),("unknown",10.0)]

def test_unique_customer_used(con):
    assert con.sql("SELECT customer_unique_id FROM orders_base WHERE order_id='o2'").fetchone()[0] == "u1"
```

- [ ] **Step 4:** Run `pytest tests/test_build_db.py -v`. Expected: FAIL (`build_db` is missing).
- [ ] **Step 5:** Implement `build_db` and `00_base.sql`. Load the CSVs with `read_csv_auto(path, header=true)`. Strip the BOM by renaming the first column of the translation table to `product_category_name` after loading. Map missing translations with `COALESCE(t.product_category_name_english, 'unknown')`. Set `year = strftime(purchase_ts, '%Y')` and `month = date_trunc('month', purchase_ts)`.
- [ ] **Step 6:** Run `pytest -v`. Expected: 4 passed.
- [ ] **Step 7:** Commit. Message: `feat: load Olist CSVs into DuckDB with base views`. Include the spec and the plan in this first commit.

### Task 2: Sales and KPI marts

**Files:**
- Create: `sql/01_sales_monthly.sql`, `sql/02_sales_by_category.sql`, `sql/03_sales_by_state.sql`, `sql/04_kpis.sql`. Each starts with a `-- Question:` comment line.
- Create: `scripts/export_marts.py` (only `run_sql` in this task)
- Test: `tests/test_sales.py`

**Interfaces:**
- Consumes: `con`, `items_base`, `orders_base`.
- Produces: `run_sql(con, path: Path) -> pandas.DataFrame`, which executes one file's SELECT, and `run_mart(con, name: str) -> pandas.DataFrame`, which finds `sql/NN_<name>.sql` and calls `run_sql`. Every test file imports `run_mart as q`.
- Produces the marts (columns in this order):
  - `sales_monthly(month DATE, orders BIGINT, revenue DOUBLE)`
  - `sales_by_category(year, category, orders, revenue)`, with rows for `All`, `2017` and `2018`
  - `sales_by_state(year, customer_state, orders, revenue)`
  - `kpis(year, revenue, orders, aov, repeat_rate, avg_rating)`. `repeat_rate` = customers with ≥2 delivered orders in scope / customers with ≥1. `avg_rating` = mean over in-scope delivered orders of each order's mean review score.

- [ ] **Step 1: Write the failing tests:**

```python
from scripts.export_marts import run_mart as q

def test_monthly(con):
    df = q(con, "sales_monthly")
    assert [str(m)[:7] for m in df.month] == ["2017-01","2017-03","2018-02","2018-04"]
    assert df.revenue.tolist() == [100.0,150.0,200.0,10.0]

def test_category_all(con):
    df = q(con, "sales_by_category").query("year=='All'").sort_values("category")
    assert df.revenue.tolist() == [250.0,200.0,10.0]

def test_kpis(con):
    k = q(con, "kpis").set_index("year")
    assert k.loc["All","revenue"] == 460 and k.loc["All","orders"] == 4
    assert k.loc["All","aov"] == 115
    assert abs(k.loc["All","repeat_rate"] - 1/3) < 1e-9
    assert abs(k.loc["All","avg_rating"] - 11/3) < 1e-9   # duplicate o3 review counted once
    assert k.loc["2017","revenue"] == 250 and k.loc["2018","revenue"] == 210
```

- [ ] **Step 2:** Run `pytest tests/test_sales.py -v`. Expected: FAIL.
- [ ] **Step 3:** Implement the four SQL files, `run_sql` and `run_mart`. Build the `All` rows with `UNION ALL` (or `GROUPING SETS`) and set `year = 'All'`.
- [ ] **Step 4:** Run `pytest -v`. Expected: all pass.
- [ ] **Step 5:** Commit. Message: `feat: sales and KPI marts`.

### Task 3: Retention marts

**Files:** Create `sql/05_retention_cohort.sql` and `sql/06_repeat_summary.sql`. Test: `tests/test_retention.py`.

**Interfaces:**
- `retention_cohort(cohort_month DATE, months_since_first INTEGER, customers BIGINT, retention_pct DOUBLE)`. The cohort is the month of the customer's first delivered in-window order. `retention_pct` = customers / the cohort size at month 0.
- `repeat_summary(customers BIGINT, repeat_customers BIGINT, repeat_rate DOUBLE, median_days_to_second DOUBLE)`. This mart covers the full window only.

- [ ] **Step 1: Failing tests:**

```python
def test_cohort(con):
    df = q(con, "retention_cohort")
    jan = df[df.cohort_month.astype(str).str.startswith("2017-01")].set_index("months_since_first")
    assert jan.loc[0,"customers"] == 1 and jan.loc[2,"retention_pct"] == 1.0

def test_repeat_summary(con):
    r = q(con, "repeat_summary").iloc[0]
    assert r.customers == 3 and r.repeat_customers == 1
    assert r.median_days_to_second == 54
```

- [ ] **Step 2:** Run the tests. Expected: FAIL.
- [ ] **Step 3:** Implement. Use `ROW_NUMBER() OVER (PARTITION BY customer_unique_id ORDER BY purchase_ts)` to find each customer's first and second orders. Compute `months_since_first` with `date_diff('month', cohort_month, month)`.
- [ ] **Step 4:** Run `pytest -v`. Expected: all pass.
- [ ] **Step 5:** Commit. Message: `feat: cohort retention and repeat-purchase marts`.

### Task 4: Delivery and reviews marts

**Files:** Create `sql/07_delivery_vs_rating.sql` and `sql/08_delivery_summary.sql`. Test: `tests/test_delivery.py`.

**Interfaces:**
- `delivery_vs_rating(year, late_bucket VARCHAR, orders BIGINT, avg_rating DOUBLE)`. `days_late = date_diff('day', estimated_ts::DATE, delivered_ts::DATE)`. Buckets, in this exact order and with these labels: `on time` (≤0), `1-3 days late`, `4-7 days late`, `8-14 days late`, `15+ days late`. Add a `bucket_order INTEGER` column (1–5) for sorting.
- `delivery_summary(year, delivered_orders, late_rate, avg_delivery_days)`. `avg_delivery_days` = mean of `date_diff('day', purchase_ts, delivered_ts)`.
- Both marts only include delivered, in-window orders with a non-NULL `delivered_ts` (this drops o7). A missing review leaves `avg_rating` NULL for that order rather than 0.

- [ ] **Step 1: Failing tests:**

```python
def test_buckets(con):
    df = q(con, "delivery_vs_rating").query("year=='All'").set_index("late_bucket")
    assert df.loc["on time","orders"] == 1 and df.loc["on time","avg_rating"] == 5
    assert df.loc["8-14 days late","avg_rating"] == 2
    assert df.loc["1-3 days late","orders"] == 1

def test_summary_excludes_null_delivery(con):
    s = q(con, "delivery_summary").set_index("year").loc["All"]
    assert s.delivered_orders == 3 and abs(s.late_rate - 2/3) < 1e-9
```

- [ ] **Step 2:** Run the tests. Expected: FAIL.
- [ ] **Step 3:** Implement. Average the reviews per order before joining.
- [ ] **Step 4:** Run `pytest -v`. Expected: all pass.
- [ ] **Step 5:** Commit. Message: `feat: delivery vs rating marts`.

### Task 5: RFM marts

**Files:** Create `sql/09_rfm.sql` and `sql/10_rfm_segments.sql`. Test: `tests/test_rfm.py`.

**Interfaces:**
- `rfm(customer_unique_id, recency_days, frequency, monetary, r_score, f_score, m_score, segment)`. The snapshot date is `MAX(purchase_ts)::DATE + 1` over `items_base`. `r_score` uses `6 - NTILE(5) OVER (ORDER BY recency_days)`, so lower recency gives a higher score. `m_score` uses `NTILE(5) OVER (ORDER BY monetary)`. `f_score` is fixed: 1 order → 1, 2 orders → 2, 3 or more → 3. Quintiles don't work on frequency because most customers order only once; this is the spec's single-purchase issue.
- Segments, first match wins:
  1. `Champions`: r≥4 and f≥2
  2. `Loyal`: f≥2
  3. `New High-Value`: r≥4 and m≥4
  4. `Promising`: r≥4
  5. `At Risk`: r≤2 and m≥4
  6. `Lost`: r≤2
  7. `Others`: everything else
- `rfm_segments(segment, customers, revenue, revenue_share)`. `revenue_share` sums to 1.

- [ ] **Step 1: Failing tests:**

```python
def test_rfm_values(con):
    df = q(con, "rfm").set_index("customer_unique_id")
    assert df.loc["u1","frequency"] == 2 and df.loc["u1","monetary"] == 250
    assert df.loc["u1","f_score"] == 2 and df.loc["u2","f_score"] == 1
    assert df.loc["u5","recency_days"] == 1   # snapshot 2018-04-02

def test_segments_share(con):
    s = q(con, "rfm_segments")
    assert abs(s.revenue_share.sum() - 1) < 1e-9 and s.customers.sum() == 3
```

- [ ] **Step 2:** Run the tests. Expected: FAIL.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** Run `pytest -v`. Expected: all pass.
- [ ] **Step 5:** Commit. Message: `feat: RFM segmentation marts`.

### Task 6: Export marts to Parquet + sanity checks

**Files:** Modify `scripts/export_marts.py`. Test: `tests/test_export.py`.

**Interfaces:**
- Produces: `export_marts(db_path: Path, out_dir: Path) -> list[Path]`. It runs every `sql/[0-9][0-9]_*.sql` except `00_base.sql`, and writes each result to `out_dir/<name>.parquet`, where `<name>` is the file stem without its `NN_` prefix. It creates `out_dir` if needed. CLI: `python -m scripts.export_marts` uses `olist.duckdb` → `app/data`.

- [ ] **Step 1: Failing tests.** Two kinds:
  - `test_export_fixture(tmp_path)`: build the fixture db, export it, and assert that 10 files exist, including `kpis.parquet` and `rfm_segments.parquet`.
  - Real-data sanity checks on `app/data`, skipped with `pytest.mark.skipif(not Path("app/data/kpis.parquet").exists(), ...)`:
    - `0 < kpis[All].repeat_rate < 0.10`
    - every `sales_monthly.month` falls in `2017-01..2018-08`
    - `kpis[All].revenue > 0`
    - no `sales_by_category.category` value contains `_` together with a Portuguese word in `{"beleza","informatica","moveis","esporte","cama"}`
- [ ] **Step 2:** Run the tests. Expected: the fixture test FAILS and the real-data tests are SKIPPED.
- [ ] **Step 3:** Implement `export_marts`.
- [ ] **Step 4:** Run `pytest -v`. Expected: the fixture test passes and the real-data tests are skipped.
- [ ] **Step 5:** Commit. Message: `feat: export marts to parquet`.

### Task 7: Streamlit dashboard

**Files:** Create `app/streamlit_app.py`. Test: `tests/test_app.py`.

**Interfaces:**
- Consumes: `app/data/<name>.parquet` from Task 6. The data dir comes from env var `OLIST_DATA_DIR`, defaulting to `app/data` resolved relative to the app file.
- Layout, as in the spec:
  - Title `Olist E-Commerce Analytics`.
  - Sidebar `st.selectbox("Year", ["All","2017","2018 (Jan–Aug)"])`, where the last option maps to `"2018"`.
  - KPI row: Revenue (R$), Orders, AOV (R$), Repeat rate (%), Avg rating.
  - `st.tabs(["Sales","Customers & Retention","Delivery & Reviews","RFM Segments"])`.
  - Retention and RFM ignore the filter and show `st.caption("Full period Jan 2017–Aug 2018: cohorts span years and RFM uses one snapshot date.")`.
  - Each tab ends with `st.info` holding the Insight and Recommendation. Their text lives in a dict `INSIGHTS: dict[str, tuple[str, str]]` at the top of the file, filled with placeholder `"TBD after data run"` until Task 9.
  - Footer credits Olist (CC BY-NC-SA 4.0) and links the GitHub repo URL as constant `REPO_URL`.
- If any required parquet is missing: `st.error("Data not found. Run: python -m scripts.build_db && python -m scripts.export_marts")` then `st.stop()`.

- [ ] **Step 1: Failing tests** using `streamlit.testing.v1.AppTest`:

```python
def test_app_renders(tmp_path, monkeypatch):
    build_db(Path("tests/fixtures/raw"), tmp_path/"t.duckdb"); export_marts(tmp_path/"t.duckdb", tmp_path/"d")
    monkeypatch.setenv("OLIST_DATA_DIR", str(tmp_path/"d"))
    at = AppTest.from_file("app/streamlit_app.py").run()
    assert not at.exception and len(at.tabs) == 4 and len(at.metric) == 5

def test_app_missing_data(tmp_path, monkeypatch):
    monkeypatch.setenv("OLIST_DATA_DIR", str(tmp_path/"none"))
    at = AppTest.from_file("app/streamlit_app.py").run()
    assert not at.exception and "Data not found" in at.error[0].value

def test_year_filter(tmp_path, monkeypatch):  # same setup as the first test
    at.selectbox[0].select("2017").run()
    assert "250" in at.metric[0].value
```

- [ ] **Step 2:** Run the tests. Expected: FAIL.
- [ ] **Step 3:** Implement the app with Plotly charts:
  - Sales: monthly revenue line, top-10 categories bar, revenue by state bar.
  - Retention: cohort heatmap, repeat-rate metric.
  - Delivery: avg rating by `late_bucket` bar (sorted by `bucket_order`), late-rate metric.
  - RFM: segment customers bar and revenue share bar.
- [ ] **Step 4:** Run `pytest -v`. Expected: all pass. Then run `streamlit run app/streamlit_app.py` against fixture data (with `OLIST_DATA_DIR` set) and check by eye that all four tabs render.
- [ ] **Step 5:** Commit. Message: `feat: Streamlit dashboard`.

### Task 8: Analysis notebook

**Files:** Create `notebooks/analysis.ipynb`.

**Interfaces:** Consumes `run_sql` and the DuckDB file at `olist.duckdb`. The notebook must run the `.sql` files, not copies of their queries.

- [ ] **Step 1:** Write the notebook with one section per analysis, in the spec's order. Each section has: the question, the SQL file name, the result table, one chart, and a markdown cell with **Insight** and **Recommendation** (placeholder until Task 9). Add an opening section "Data definitions & exclusions" covering the window, the revenue definition, `customer_unique_id`, and the RFM frequency adaptation.
- [ ] **Step 2:** Verify with `jupyter nbconvert --to notebook --execute notebooks/analysis.ipynb --output /tmp/check.ipynb` against a db built from the fixtures (copy it to `olist.duckdb` temporarily). Expected: it runs with no errors. Delete the temporary db afterwards.
- [ ] **Step 3:** Commit the notebook with outputs cleared. Message: `feat: analysis notebook`.

### Task 9: Real data run, findings, README, publish (needs the owner)

**Files:** Modify `app/streamlit_app.py` (`INSIGHTS`, `REPO_URL`) and `notebooks/analysis.ipynb`. Create `README.md`, `app/data/*.parquet`, and `docs/dashboard.png`.

- [ ] **Step 1: Owner gate.** Confirm that `data/raw/` holds the 9 Olist CSVs. If it doesn't, stop and ask the owner to download them from Kaggle.
- [ ] **Step 2:** Run `python -m scripts.build_db && python -m scripts.export_marts && pytest -v`. Expected: all pass, and the real-data sanity checks now run instead of being skipped. If a sanity check fails, fix the SQL first.
- [ ] **Step 3:** Run the notebook end to end. Write the real Insight and Recommendation text, with numbers from the **All** rows, into both the notebook and `INSIGHTS`. Save the notebook with outputs.
- [ ] **Step 4:** Write `README.md` in the spec's order:
  1. Title, pitch, live link placeholder `LIVE_DASHBOARD_URL`, and screenshot `docs/dashboard.png`.
  2. 3–5 key findings with numbers, plus recommendations.
  3. Business questions → links to each `sql/` file.
  4. Data: source, license credit, definitions, the window, and the RFM frequency note.
  5. Run locally: Kaggle download → `data/raw/`, `pip install -r requirements.txt`, build, export, `streamlit run app/streamlit_app.py`.
  6. Deploy to Streamlit Community Cloud, step by step (main file `app/streamlit_app.py`).
  7. Tech stack and repo structure.
- [ ] **Step 5:** Take the screenshot of the running app. Commit. Message: `docs: findings, README and exported data`.
- [ ] **Step 6: Owner gate.** Ask the owner to confirm the repo name and public visibility. Then run `gh repo create <name> --public --source . --push`. Set `REPO_URL`, commit and push.
- [ ] **Step 7: Owner gate.** The owner deploys on Streamlit Community Cloud. Put the URL they give into the README in place of `LIVE_DASHBOARD_URL`, then commit and push.
