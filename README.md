# Olist E-Commerce Analytics

**What drives revenue, why customers don't come back, and how late deliveries hurt ratings: a SQL + Python analysis of 96K real marketplace orders.**

**Live dashboard:** [olist-ecommerce-analytics.streamlit.app](https://olist-ecommerce-analytics-dw9lqbcdzqsap7tthyiftx.streamlit.app/) · **Notebook:** [notebooks/analysis.ipynb](notebooks/analysis.ipynb) · **SQL:** [sql/](sql/)

![Dashboard](docs/dashboard.png)

## Key findings

Scope: delivered orders from Jan 2017 to Aug 2018 on Olist, a Brazilian marketplace.

1. **Growth has plateaued.** Revenue was R$ 13.2M from 96.2K orders, with an average order value of about R$ 137. Monthly revenue grew about 8× during 2017 and peaked at Black Friday (R$ 988K in Nov 2017). Through 2018 it stayed flat at R$ 0.83–0.98M a month. The top 5 categories bring 40% of revenue, and São Paulo state alone brings 38%.
2. **Almost nobody buys twice.** Only 3.0% of 93.1K customers placed a second order. If two orders on the same day count as one visit, the figure drops to 2.2%. On average, only 0.5% of a monthly cohort orders again in the following month.
3. **Late delivery destroys ratings.** 6.8% of orders arrived after the promised date. The average review score is 4.29 for on-time orders, 3.29 at 1–3 days late, and about 1.7 at 8+ days late. Late orders make up 33% of 1–2 star reviews but only 2% of 4–5 star reviews.
4. **Revenue is spread across one-time buyers.** "At Risk" customers (high spend, long inactive) are 15% of customers and bring 29% of revenue. Customers with two or more orders are only 3% of customers and bring 5% of revenue.

## Recommendations

| Priority | Action | Why |
|---|---|---|
| 1 | Start a post-purchase journey within the first 30 days: a review request, then a voucher for a relevant category | Repeat rate is 3%, and the median second order comes 29 days after the first |
| 2 | Flag orders likely to miss their delivery estimate, then notify the customer early and offer a small voucher | Late orders lose 1–2.6 rating points |
| 3 | Run a win-back campaign for "At Risk" customers and a second-purchase offer for "New High-Value" customers | Together they are 30% of customers and 58% of revenue |
| 4 | Treat Black Friday as a playbook (campaign calendar, stock, logistics) and apply it to other seasonal peaks | The only month that broke the 2018 plateau |

## Business questions → SQL

| Question | SQL |
|---|---|
| How did revenue and orders develop month by month? | [01_sales_monthly.sql](sql/01_sales_monthly.sql) |
| Which categories and states drive revenue? | [02_sales_by_category.sql](sql/02_sales_by_category.sql), [03_sales_by_state.sql](sql/03_sales_by_state.sql) |
| What are the headline KPIs per year? | [04_kpis.sql](sql/04_kpis.sql) |
| Do customers come back, and when? | [05_retention_cohort.sql](sql/05_retention_cohort.sql), [06_repeat_summary.sql](sql/06_repeat_summary.sql) |
| Do late deliveries lead to worse reviews? | [07_delivery_vs_rating.sql](sql/07_delivery_vs_rating.sql), [08_delivery_summary.sql](sql/08_delivery_summary.sql) |
| Who are the valuable customers, and who is slipping away? | [00_rfm.sql](sql/00_rfm.sql) (scoring), [09_rfm.sql](sql/09_rfm.sql), [10_rfm_segments.sql](sql/10_rfm_segments.sql) |

Shared rules live in one place, [00_base.sql](sql/00_base.sql). Every analysis reads from its views. The SQL uses CTEs, window functions (`ROW_NUMBER`, `PERCENT_RANK`) and cohort logic.

## Data and definitions

- **Source:** [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce): about 100K orders in 9 tables, licensed CC BY-NC-SA 4.0. The raw data is not included in this repo.
- **Window:** orders purchased from 2017-01-01 to 2018-08-31, for every number. Order volume before and after that range is too sparse to compare, so 2018 covers Jan–Aug only.
- **Revenue:** the sum of item `price` for orders with status `delivered`. Freight is excluded.
- **Customer:** identified by `customer_unique_id`. Olist issues a new `customer_id` for every order, so counting by that column would show 0% repeat buyers.
- **Repeat customer:** a customer with 2 or more delivered orders in the window. About 30% of second orders were placed on the same day as the first.
- **Late:** delivered on a later calendar day than the estimated date. **Delivery days** are counted in calendar days.
- **Rating:** the average review score per order. Orders with two reviews count once, and orders without a review are left out.
- **RFM:** Recency and Monetary are scored 1–5 by percentile, and customers with equal values get equal scores. Most customers order only once, so Frequency uses fixed scores instead of quintiles: 1, 2, or 3+ orders.
- **Categories:** translated to English. Products with no category, and 2 categories missing from Olist's translation table, appear as `unknown` (1.4% of items).

## Run with Docker (Jalankan dengan Docker)

The image contains only the dashboard and its exported data. It needs no database, dataset download or `.env` file, and runs on `linux/amd64` and `linux/arm64`.

```bash
docker pull ghcr.io/alfadiazzz/olist-ecommerce-analytics:latest
docker run --rm -p 8501:8501 ghcr.io/alfadiazzz/olist-ecommerce-analytics:latest
```

Then open <http://localhost:8501>. The container listens on port **8501**. If that port is taken on your machine, change the first number, for example `-p 8080:8501`.

| Environment variable | Required | Default | Purpose |
|---|---|---|---|
| `OLIST_DATA_DIR` | No | `/srv/app/data` | Folder with the exported Parquet files, if you mount your own |

The data in the image is derived from the [Olist dataset on Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) and stays under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/): credit Olist, non-commercial use only, share adaptations under the same license.

## Run it locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
# Download the dataset from Kaggle and put the 9 CSV files in data/raw/
python -m scripts.build_db        # CSVs → olist.duckdb
python -m scripts.export_marts    # SQL results → app/data/*.parquet
pytest                            # 25 tests, including sanity checks on the real numbers
streamlit run app/streamlit_app.py
```

The dashboard reads only the small Parquet files in `app/data/`, which are committed. You can run it without downloading the dataset.

## Deploy (Streamlit Community Cloud)

1. Sign in at [share.streamlit.io](https://share.streamlit.io) with GitHub.
2. Click **Create app**, then choose this repository, the `main` branch, and the main file `app/streamlit_app.py`.
3. Click **Deploy**. The app installs only `requirements.txt`.

## Tech stack and structure

DuckDB (SQL) · Python (pandas) · Streamlit + Plotly · Jupyter + matplotlib · pytest

```
sql/                 analysis queries (00_ = shared views, 01–10 = one question each)
scripts/             build_db.py (load CSVs), export_marts.py (run SQL → Parquet)
app/                 Streamlit dashboard + exported data
notebooks/           analysis narrative with charts
tests/               pytest on a handwritten fixture dataset + real-data sanity checks
```
