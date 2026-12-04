# Olist E-Commerce Analytics — Portfolio Repo Design

Date: 2026-12-05 · Status: draft for approval

## Intent and why

A public GitHub repository that gets the owner hired as a **Data Analyst at an
e-commerce company**. Two readers:

1. **Recruiter / HR**: spends 1–2 minutes. Must see what was found, a live
   dashboard link, and that SQL and Python were used, without scrolling far.
2. **Hiring analyst / lead**: reads the SQL, checks the reasoning, and asks
   about it in the interview.

The owner is comfortable with **SQL and Python** and wants those to show. Everything
in the repo must be something the owner can explain line by line in an interview.

## Goals

- Answer four real e-commerce business questions with SQL against a realistic
  multi-table dataset.
- Show the answers in a deployed Streamlit dashboard with a public link.
- README reads like a short report for a manager: findings and recommendations
  first, technical detail below.

## Non-goals

- Machine learning or forecasting models.
- Real-time data, a scheduled pipeline, or cloud data warehouses.
- Making the dashboard a general BI tool. It shows the four analyses only.

## Anti-goals (fails even if it works)

- Charts with no business takeaway. Every section ends in an insight and a
  recommendation stated in business terms.
- Code the owner can't defend. Prefer plain, readable SQL (CTEs, JOINs, window
  functions) over clever tricks. No heavy frameworks such as dbt or Airflow.
- Wrong numbers from a classic data trap (see Constraints): a recruiter-analyst
  who knows Olist will spot them.
- A repo that only runs on the owner's machine.

## Constraints

- **Dataset:** Brazilian E-Commerce Public Dataset by Olist (Kaggle), about 100k orders,
  2016–2018, 9 CSV files (orders, order_items, payments, reviews, customers,
  products, sellers, geolocation, category name translation). License CC BY-NC-SA 4.0:
  credit Olist in the README, non-commercial use only. Raw CSVs are **not committed**.
  The README explains how to download them from Kaggle into `data/raw/`.
- **Data traps the analysis must handle:**
  - Customers are identified by `customer_unique_id`, not `customer_id`
    (`customer_id` changes with each order). Retention or repeat analysis on
    `customer_id` gives 0% repeat.
  - Order volume is very sparse before 2017-01 and after 2018-08. **The analysis
    window is 2017-01-01..2018-08-31 for every number** (KPIs, totals, cohorts,
    RFM, delivery), applied once in a shared base view so all SQL uses it. 2018
    is labelled "Jan–Aug" wherever it appears. State this in the README.
    *(Builder-check call: one window everywhere keeps every headline number consistent.)*
  - Revenue: use `order_items.price` (+ `freight_value` where stated), only
    `order_status = 'delivered'`, unless a query says otherwise. State the
    definition once in the README.
  - Product categories are in Portuguese. Join the translation table and show English names.
- **Deploy:** Streamlit Community Cloud (free). The app reads only small
  pre-computed files committed in the repo, never the raw CSVs or the DuckDB file.
- **Language:** README, dashboard, and code comments in English.

## Approaches considered

| | Approach | Trade-off |
|---|---|---|
| A | SQL in DuckDB for analysis, Python notebook for charts + RFM | Shows SQL clearly; no interactive demo |
| B | Everything in a pandas notebook | Fastest, but hides SQL, which is the skill most tested for e-commerce DA roles |
| **C** | **A + deployed Streamlit dashboard** | **Chosen by the owner.** Adds a clickable live link for recruiters; roughly twice the work of A |

C was picked so recruiters get a link they can click, while SQL stays the core of the work.

## The design (decided)

### Data flow

```
data/raw/*.csv ──build_db.py──▶ olist.duckdb ──sql/*.sql──▶ export_marts.py ──▶ app/data/*.parquet ──▶ Streamlit app
                                       └──────────────▶ notebooks/analysis.ipynb (charts, RFM, narrative)
```

1. `build_db.py` loads the 9 CSVs into a local DuckDB file (gitignored).
2. Each business question is one or more `.sql` files in `sql/`, numbered and
   commented with the question it answers.
3. `export_marts.py` runs the SQL files and writes small Parquet results to
   `app/data/` (committed, a few MB total).
4. The notebook runs the same SQL files, makes the charts, and holds the
   written narrative.
5. The Streamlit app reads only `app/data/*.parquet`.

### The four analyses (= four dashboard tabs)

1. **Sales**: monthly revenue and orders, AOV, top categories by revenue, and
   revenue by state.
2. **Customers & Retention**: repeat-purchase rate, monthly cohort retention
   table (by `customer_unique_id`), and time between first and second order.
3. **Delivery & Reviews**: actual vs estimated delivery, late-delivery rate, and
   average review score by days late (bucketed), to show whether lateness drives bad reviews.
4. **RFM Segmentation**: Recency/Frequency/Monetary scores per customer, named
   segments (e.g. Champions, At Risk, Lost), and segment size and revenue share.
   Because most customers buy only once, the README must address how this
   affects F and how the segments were adapted.

Each tab and each README section ends with: **Insight** (one or two sentences, with numbers)
and **Recommendation** (what the business should do).

### Dashboard layout

- Header with KPI tiles: Revenue, Orders, AOV, Repeat rate, Avg rating.
- Year filter (All / 2017 / 2018 Jan–Aug) on the **Sales** and **Delivery &
  Reviews** tabs and the KPI tiles. **Retention** and **RFM** always show the
  full window with a one-line note explaining why: cohorts span years, and RFM
  uses one snapshot date. Sales and Delivery marts are exported per year plus an
  "All" row. Insight boxes and README findings quote the **All** numbers and say so.
  *(Builder-check call: filtering retention by order year would cut off repeat
  orders and understate retention.)*
- Four tabs as above, each with 2–3 charts and an insight box.
- Footer: data source and license credit, and a link to the GitHub repo.

### README structure (top to bottom)

1. Title, one-line pitch, **live dashboard link**, dashboard screenshot.
2. Key findings (3–5 bullets with numbers) and recommendations.
3. Business questions → link to each SQL file.
4. Data: source, license, definitions (revenue, repeat customer), exclusions.
5. How to run locally (download data, install, build, run app).
6. Tech stack and repo structure.

### Repo structure

```
README.md
requirements.txt
.gitignore              # data/raw/, *.duckdb, .ipynb_checkpoints
data/raw/               # user downloads CSVs here (gitignored)
scripts/build_db.py
scripts/export_marts.py
sql/01_sales_*.sql …    # numbered by analysis
notebooks/analysis.ipynb
app/streamlit_app.py
app/data/*.parquet      # committed, small
tests/test_marts.py     # sanity checks on exported results
docs/superpowers/specs/ # this document
```

### Checks

`tests/test_marts.py` asserts things that catch the data traps: repeat rate is
above 0 and below 10%, there are no months outside 2017-01..2018-08 in the
trend marts, revenue is positive, and category names are in English. These are
small pytest checks run against the exported Parquet files.

## Handoff and order of work

- **Data:** the owner downloads the Kaggle zip into `data/raw/` (it needs their
  Kaggle login). Code is written first. Exported Parquet files, Insight and
  Recommendation text, README findings and the screenshot are filled in once the data is there.
- **GitHub:** the builder creates the public repo on the owner's GitHub account
  with `gh` (already logged in) and pushes, after the owner confirms at that moment.
- **Streamlit Cloud:** the owner deploys through the web UI using the README's
  steps. The builder then puts the live link into the README.

## Left to the builder

- Exact chart library inside Streamlit (built-in charts or Plotly).
- Exact SQL file split and names within each analysis.
- RFM scoring method (quantiles vs fixed thresholds) and segment names, as long as the
  single-purchase issue is handled and explained.
- Python version (any current 3.x supported by Streamlit Cloud) and pinning style.
- Visual styling of the dashboard, kept clean and readable.
