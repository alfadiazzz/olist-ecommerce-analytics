"""Olist E-Commerce Analytics dashboard. Reads only the exported marts in app/data/."""
import os
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

REPO_URL = "https://github.com/alfadiazzz/olist-ecommerce-analytics"
DATA_DIR = Path(os.environ.get("OLIST_DATA_DIR", Path(__file__).resolve().parent / "data"))
MARTS = [
    "kpis", "sales_monthly", "sales_by_category", "sales_by_state", "retention_cohort",
    "repeat_summary", "delivery_vs_rating", "delivery_summary", "rfm_segments",
]
YEARS = {"All": "All", "2017": "2017", "2018 (Jan–Aug)": "2018"}

# (insight, recommendation) per tab — written from the "All" numbers after the real data run.
INSIGHTS: dict[str, tuple[str, str]] = {
    "sales": ("TBD after data run", "TBD after data run"),
    "retention": ("TBD after data run", "TBD after data run"),
    "delivery": ("TBD after data run", "TBD after data run"),
    "rfm": ("TBD after data run", "TBD after data run"),
}

st.set_page_config(page_title="Olist E-Commerce Analytics", page_icon="📦", layout="wide")


@st.cache_data
def load(name: str, data_dir: str) -> pd.DataFrame:
    return pd.read_parquet(Path(data_dir) / f"{name}.parquet")


def money(v: float) -> str:
    if v >= 1e6:
        return f"R$ {v / 1e6:.2f}M"
    if v >= 1e3:
        return f"R$ {v / 1e3:.1f}K"
    return f"R$ {v:,.0f}"


def insight(key: str) -> None:
    text, rec = INSIGHTS[key]
    st.info(f"**Insight:** {text}\n\n**Recommendation:** {rec}")


st.title("Olist E-Commerce Analytics")
st.caption("Brazilian marketplace orders, Jan 2017 – Aug 2018 · delivered orders · revenue = item price excl. freight")

missing = [m for m in MARTS if not (DATA_DIR / f"{m}.parquet").exists()]
if missing:
    st.error("Data not found. Run: python -m scripts.build_db && python -m scripts.export_marts")
    st.stop()

d = {m: load(m, str(DATA_DIR)) for m in MARTS}
year = YEARS[st.sidebar.selectbox("Year", list(YEARS))]
st.sidebar.caption("The year filter applies to the KPI row, Sales, and Delivery & Reviews.")

k = d["kpis"].set_index("year").loc[year]
cols = st.columns(5)
cols[0].metric("Revenue", money(k.revenue))
cols[1].metric("Orders", f"{k.orders:,.0f}")
cols[2].metric("AOV", money(k.aov))
cols[3].metric("Repeat rate", f"{k.repeat_rate:.1%}")
cols[4].metric("Avg rating", f"{k.avg_rating:.2f} ★")

sales, retention, delivery, rfm = st.tabs(["Sales", "Customers & Retention", "Delivery & Reviews", "RFM Segments"])

with sales:
    monthly = d["sales_monthly"].copy()
    monthly["month"] = pd.to_datetime(monthly.month)
    if year != "All":
        monthly = monthly[monthly.month.dt.year == int(year)]
    st.plotly_chart(px.line(monthly, x="month", y="revenue", markers=True, title="Monthly revenue (R$)"),
                    width="stretch")
    st.plotly_chart(px.bar(monthly, x="month", y="orders", title="Monthly orders"), width="stretch")
    left, right = st.columns(2)
    cat = d["sales_by_category"].query("year == @year").nlargest(10, "revenue").sort_values("revenue")
    left.plotly_chart(px.bar(cat, x="revenue", y="category", orientation="h", title="Top 10 categories by revenue"),
                      width="stretch")
    state = d["sales_by_state"].query("year == @year").nlargest(10, "revenue")
    right.plotly_chart(px.bar(state, x="customer_state", y="revenue", title="Top 10 states by revenue"),
                       width="stretch")
    insight("sales")

with retention:
    st.caption("Full period Jan 2017–Aug 2018: cohorts span years and RFM uses one snapshot date.")
    rep = d["repeat_summary"].iloc[0]
    a, b = st.columns(2)
    a.metric("Customers who bought again", f"{rep.repeat_rate:.1%}", help=f"{rep.repeat_customers:,.0f} of {rep.customers:,.0f}")
    b.metric("Median days to 2nd order", "–" if pd.isna(rep.median_days_to_second) else f"{rep.median_days_to_second:.0f}")
    cohort = d["retention_cohort"].query("months_since_first > 0").copy()
    cohort["cohort_month"] = pd.to_datetime(cohort.cohort_month).dt.strftime("%Y-%m")
    grid = cohort.pivot(index="cohort_month", columns="months_since_first", values="retention_pct")
    if not grid.empty:
        fig = px.imshow(grid, text_auto=".1%", aspect="auto", color_continuous_scale="Blues",
                        labels={"x": "Months since first order", "y": "First-order month", "color": "Retained"},
                        title="Cohort retention (customers who ordered again)")
        fig.update_xaxes(type="category").update_yaxes(type="category")  # keep "2017-01" from being parsed as a date
        st.plotly_chart(fig, width="stretch")
    insight("retention")

with delivery:
    s = d["delivery_summary"].set_index("year").loc[year]
    a, b = st.columns(2)
    a.metric("Late deliveries", f"{s.late_rate:.1%}")
    b.metric("Avg delivery time", f"{s.avg_delivery_days:.1f} days")
    late = d["delivery_vs_rating"].query("year == @year").sort_values("bucket_order")
    st.plotly_chart(px.bar(late, x="late_bucket", y="avg_rating", text_auto=".2f", hover_data=["orders"],
                           title="Average review score by delivery delay", range_y=[0, 5]),
                    width="stretch")
    insight("delivery")

with rfm:
    st.caption("Full period Jan 2017–Aug 2018: cohorts span years and RFM uses one snapshot date.")
    seg = d["rfm_segments"]
    left, right = st.columns(2)
    left.plotly_chart(px.bar(seg, x="segment", y="customers", title="Customers per segment"), width="stretch")
    right.plotly_chart(px.bar(seg, x="segment", y="revenue_share", text_auto=".1%", title="Share of revenue"),
                       width="stretch")
    insight("rfm")

st.divider()
st.caption(f"Data: [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), "
           f"CC BY-NC-SA 4.0. · Code: [GitHub]({REPO_URL})")
