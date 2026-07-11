"""Interactive customer-insights dashboard for the Decathlon case study."""

from __future__ import annotations

import json
import math
from pathlib import Path

import duckdb
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "processed"
BLUE = "#0061D5"
NAVY = "#102A43"
TEAL = "#00A6A6"
ORANGE = "#F59E0B"
PALETTE = [BLUE, TEAL, "#6C63FF", ORANGE, "#EF476F", "#627D98", "#8AC926"]

st.set_page_config(page_title="Customer Insights | Decathlon Case Study", page_icon="📊", layout="wide")

st.sidebar.markdown(
    """
    <div class="brand-lockup">
        <div class="brand-wordmark">DECATHLON</div>
        <div class="brand-product">Customer Intelligence</div>
    </div>
    """,
    unsafe_allow_html=True,
)
st.sidebar.markdown("## Dashboard controls")
theme_mode = st.sidebar.radio("Appearance", ["Light", "Dark"], horizontal=True)
is_dark = theme_mode == "Dark"
BG = "#0E1621" if is_dark else "#F6F9FC"
SURFACE = "#172536" if is_dark else "#FFFFFF"
TEXT = "#F3F7FB" if is_dark else NAVY
MUTED = "#A9BCD0" if is_dark else "#627D98"
BORDER = "#30465C" if is_dark else "#D9E2EC"
INSIGHT = "#142B46" if is_dark else "#EAF4FF"
SIDEBAR_BG = "#111C29" if is_dark else "#FFFFFF"

st.markdown(
    """
    <style>
    .stApp {{background: {BG}; color: {TEXT};}}
    [data-testid="stAppViewContainer"],
    [data-testid="stMain"],
    [data-testid="stMainBlockContainer"] {{background: {BG} !important;}}
    [data-testid="stHeader"] {{
        background: {BG} !important;
        color: {TEXT} !important;
        border-bottom: 1px solid {BORDER};
    }}
    [data-testid="stToolbar"],
    [data-testid="stToolbarActions"],
    [data-testid="stStatusWidget"],
    [data-testid="stDecoration"] {{
        background: transparent !important;
        color: {TEXT} !important;
    }}
    [data-testid="stHeader"] button,
    [data-testid="stHeader"] svg {{color: {TEXT} !important; fill: currentColor !important;}}
    .brand-lockup {{
        display: flex;
        align-items: center;
        gap: 11px;
        margin: 4px 0 24px 0;
    }}
    .brand-wordmark {{
        display: inline-flex;
        align-items: center;
        min-height: 34px;
        padding: 0 12px;
        background: #0061D5;
        border-radius: 5px;
        color: #FFFFFF !important;
        font-size: 15px;
        font-weight: 800;
        letter-spacing: 0.055em;
        transform: skew(-5deg);
        box-shadow: 0 4px 12px rgba(0, 97, 213, 0.22);
    }}
    .brand-product {{
        max-width: 92px;
        color: {MUTED} !important;
        font-size: 11px;
        font-weight: 700;
        line-height: 1.2;
        letter-spacing: 0.04em;
        text-transform: uppercase;
    }}
    .title-meta {{display: flex; align-items: center; justify-content: space-between; gap: 16px; margin: 2px 0 2px 0;}}
    .page-eyebrow {{color: #0061D5; font-size: 12px; font-weight: 800; letter-spacing: 0.12em; text-transform: uppercase;}}
    .data-status {{
        display: inline-flex;
        align-items: center;
        gap: 7px;
        padding: 6px 10px;
        background: {SURFACE};
        border: 1px solid {BORDER};
        border-radius: 999px;
        color: {MUTED};
        font-size: 12px;
        font-weight: 600;
        white-space: nowrap;
    }}
    .status-dot {{width: 8px; height: 8px; background: #19A974; border-radius: 50%; box-shadow: 0 0 0 3px rgba(25, 169, 116, 0.14);}}
    .dashboard-footer {{
        display: flex;
        justify-content: space-between;
        gap: 16px;
        margin-top: 34px;
        padding: 18px 2px 8px;
        border-top: 1px solid {BORDER};
        color: {MUTED};
        font-size: 12px;
    }}
    [data-testid="stSidebar"] {{background: {SIDEBAR_BG};}}
    [data-testid="stSidebar"] * {{color: {TEXT};}}
    [data-testid="stSidebar"] [data-baseweb="input"],
    [data-testid="stSidebar"] [data-baseweb="select"] > div,
    [data-testid="stSidebar"] button {{background-color: {SURFACE} !important; color: {TEXT} !important; border-color: {BORDER} !important;}}
    [data-testid="stSidebar"] input {{background-color: {SURFACE} !important; color: {TEXT} !important;}}
    [data-testid="stMetric"] {{background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 12px; padding: 14px;}}
    [data-testid="stMetricLabel"] {{color: {MUTED};}}
    .stApp h1, .stApp h2, .stApp h3 {{color: {TEXT} !important;}}
    .stApp p, .stApp label {{color: {TEXT};}}
    [data-testid="stMetricValue"] {{color: {TEXT} !important;}}
    [data-testid="stMetricDelta"] {{color: #0061D5 !important;}}
    .insight {{background: {INSIGHT}; border-left: 5px solid #0061D5; padding: 14px 18px; border-radius: 6px; margin: 8px 0 18px; color:{TEXT};}}
    .method {{background: {SURFACE}; border: 1px solid {BORDER}; padding: 14px 18px; border-radius: 10px; color:{TEXT};}}
    .table-shell {{
        max-height: 430px;
        overflow: auto;
        background: {SURFACE};
        border: 1px solid {BORDER};
        border-radius: 10px;
    }}
    .theme-table {{width: 100%; border-collapse: collapse; font-size: 14px; color: {TEXT};}}
    .theme-table th {{
        position: sticky;
        top: 0;
        z-index: 1;
        padding: 11px 14px;
        background: {INSIGHT};
        color: {TEXT};
        text-align: left;
        font-weight: 700;
        border-bottom: 1px solid {BORDER};
    }}
    .theme-table td {{padding: 10px 14px; border-bottom: 1px solid {BORDER}; color: {TEXT};}}
    .theme-table tbody tr:last-child td {{border-bottom: 0;}}
    .theme-table tbody tr:hover {{background: {INSIGHT};}}
    div[data-baseweb="tab-list"] {{
        display: flex;
        align-items: center;
        gap: 6px;
        width: fit-content;
        max-width: 100%;
        padding: 6px;
        margin: 10px 0 16px 0;
        background: {SURFACE};
        border: 1px solid {BORDER};
        border-radius: 14px;
        box-shadow: 0 4px 14px rgba(15, 42, 67, 0.06);
        overflow-x: auto;
    }}
    button[data-baseweb="tab"] {{
        min-height: 40px;
        padding: 0 15px;
        border-radius: 9px;
        color: {MUTED};
        font-size: 14px;
        font-weight: 600;
        line-height: 1;
        letter-spacing: 0.01em;
        white-space: nowrap;
        transition: background-color 160ms ease, color 160ms ease, box-shadow 160ms ease;
    }}
    button[data-baseweb="tab"] p {{
        margin: 0;
        color: inherit;
        font-size: inherit;
        font-weight: inherit;
        line-height: 1;
    }}
    button[data-baseweb="tab"]:hover {{
        background: {INSIGHT};
        color: {TEXT};
    }}
    button[data-baseweb="tab"][aria-selected="true"] {{
        background: #0061D5;
        color: #FFFFFF;
        box-shadow: 0 3px 9px rgba(0, 97, 213, 0.24);
    }}
    div[data-baseweb="tab-highlight"] {{display: none;}}
    div[data-baseweb="tab-border"] {{display: none;}}
    @media (max-width: 900px) {{
        div[data-baseweb="tab-list"] {{width: 100%;}}
        button[data-baseweb="tab"] {{padding: 0 12px; font-size: 13px;}}
    }}
    </style>
    """.format(BG=BG, SURFACE=SURFACE, TEXT=TEXT, MUTED=MUTED, BORDER=BORDER, INSIGHT=INSIGHT, SIDEBAR_BG=SIDEBAR_BG),
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner=False)
def load_table(name: str) -> pd.DataFrame:
    return duckdb.sql(f"SELECT * FROM read_parquet('{(DATA / f'{name}.parquet').as_posix()}')").df()


@st.cache_data(show_spinner=False)
def load_metrics() -> dict:
    return json.loads((DATA / "metrics.json").read_text(encoding="utf-8"))


@st.cache_data(show_spinner=False)
def load_scope(start_date: str, end_date: str, selected_countries: tuple[str, ...]) -> dict:
    source = (DATA / "transactions.parquet").as_posix()
    country_sql = ""
    params: list = [start_date, end_date]
    if selected_countries:
        placeholders = ",".join(["?"] * len(selected_countries))
        country_sql = f" AND country IN ({placeholders})"
        params.extend(selected_countries)
    valid_where = (
        "is_valid_sale = true AND invoice_date >= ?::TIMESTAMP "
        "AND invoice_date < (?::DATE + INTERVAL 1 DAY)" + country_sql
    )
    all_where = (
        "invoice_date >= ?::TIMESTAMP AND invoice_date < (?::DATE + INTERVAL 1 DAY)" + country_sql
    )
    con = duckdb.connect()

    def query(sql: str, query_params: list | None = None) -> pd.DataFrame:
        return con.execute(sql, query_params if query_params is not None else params).df()

    monthly_scope = query(f"""
        SELECT date_trunc('month', invoice_date) AS month,
               sum(sales_revenue) AS revenue, count(DISTINCT invoice_no) AS orders,
               count(DISTINCT customer_id) AS customers, sum(quantity) AS units
        FROM read_parquet('{source}') WHERE {valid_where}
        GROUP BY 1 ORDER BY 1
    """)
    if not monthly_scope.empty:
        monthly_scope["aov"] = monthly_scope["revenue"] / monthly_scope["orders"]

    scope_kpis = query(f"""
        WITH customer_orders AS (
            SELECT customer_id, count(DISTINCT invoice_no) AS orders
            FROM read_parquet('{source}') WHERE {valid_where} AND customer_id IS NOT NULL
            GROUP BY customer_id
        )
        SELECT sum(sales_revenue) AS revenue, count(DISTINCT invoice_no) AS orders,
               count(DISTINCT customer_id) AS customers, sum(quantity) AS units,
               (SELECT avg(CASE WHEN orders > 1 THEN 1.0 ELSE 0.0 END) FROM customer_orders) AS repeat_rate
        FROM read_parquet('{source}') WHERE {valid_where}
    """, params + params)

    country_scope = query(f"""
        SELECT country, sum(sales_revenue) AS revenue, count(DISTINCT invoice_no) AS orders,
               count(DISTINCT customer_id) AS customers, sum(quantity) AS units,
               sum(sales_revenue)/count(DISTINCT invoice_no) AS aov
        FROM read_parquet('{source}') WHERE {valid_where}
        GROUP BY country ORDER BY revenue DESC
    """)
    product_scope = query(f"""
        SELECT stock_code, description, sum(sales_revenue) AS revenue, sum(quantity) AS units,
               count(DISTINCT invoice_no) AS orders, count(DISTINCT customer_id) AS customers
        FROM read_parquet('{source}') WHERE {valid_where}
        GROUP BY stock_code, description ORDER BY revenue DESC
    """)
    weekday_scope = query(f"""
        SELECT dayname(invoice_date) AS weekday, sum(sales_revenue) AS revenue,
               count(DISTINCT invoice_no) AS orders
        FROM read_parquet('{source}') WHERE {valid_where}
        GROUP BY 1
    """)
    weekday_scope["weekday"] = pd.Categorical(
        weekday_scope["weekday"],
        ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
        ordered=True,
    )
    weekday_scope = weekday_scope.sort_values("weekday")
    hourly_scope = query(f"""
        SELECT hour(invoice_date) AS hour, sum(sales_revenue) AS revenue,
               count(DISTINCT invoice_no) AS orders
        FROM read_parquet('{source}') WHERE {valid_where}
        GROUP BY 1 ORDER BY 1
    """)
    cancel_scope = query(f"""
        SELECT date_trunc('month', invoice_date) AS month, sum(cancelled_value) AS cancelled_value,
               sum(CASE WHEN is_cancelled THEN 1 ELSE 0 END) AS cancelled_lines
        FROM read_parquet('{source}') WHERE {all_where}
        GROUP BY 1 ORDER BY 1
    """)
    cancel_products_scope = query(f"""
        SELECT stock_code, description, sum(cancelled_value) AS cancelled_value,
               count(*) AS cancelled_lines
        FROM read_parquet('{source}') WHERE {all_where} AND cancelled_value > 0
        GROUP BY stock_code, description ORDER BY cancelled_value DESC
    """)
    con.close()
    return {
        "monthly": monthly_scope,
        "kpis": scope_kpis.iloc[0].to_dict(),
        "countries": country_scope,
        "products": product_scope,
        "weekday": weekday_scope,
        "hourly": hourly_scope,
        "cancellations": cancel_scope,
        "cancel_products": cancel_products_scope,
    }


def currency(value: float) -> str:
    if abs(value) >= 1_000_000:
        return f"£{value / 1_000_000:.2f}m"
    if abs(value) >= 1_000:
        return f"£{value / 1_000:.1f}k"
    return f"£{value:,.0f}"


def pct(value: float) -> str:
    return f"{value:.1%}"


def render_table(frame: pd.DataFrame) -> None:
    html = frame.to_html(index=False, classes="theme-table", border=0, escape=True)
    st.markdown(f'<div class="table-shell">{html}</div>', unsafe_allow_html=True)


def polish(fig: go.Figure, height: int = 410) -> go.Figure:
    fig.update_layout(
        height=height,
        margin=dict(l=10, r=10, t=55, b=20),
        plot_bgcolor=SURFACE,
        paper_bgcolor=SURFACE,
        font=dict(family="Arial", color=TEXT),
        title_font=dict(size=18, color=TEXT),
        legend_title_text="",
        hoverlabel=dict(bgcolor=SURFACE, font_color=TEXT),
    )
    fig.update_xaxes(showgrid=False, linecolor=BORDER)
    fig.update_yaxes(gridcolor=BORDER, zeroline=False)
    return fig


metrics = load_metrics()
all_monthly = load_table("monthly")
all_monthly["month"] = pd.to_datetime(all_monthly["month"])
customers = load_table("customers")
cohorts = load_table("cohorts")
pairs = load_table("product_pairs")

with st.sidebar:
    st.divider()
    st.markdown("### Analysis slicers")
    min_date = pd.Timestamp(metrics["data_quality"]["date_min"]).date()
    max_date = pd.Timestamp(metrics["data_quality"]["date_max"]).date()
    date_selection = st.date_input(
        "Transaction date",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
        help="Applies to sales, market, product, timing, and cancellation views.",
    )
    if isinstance(date_selection, (tuple, list)) and len(date_selection) == 2:
        start_date, end_date = date_selection
    else:
        start_date, end_date = min_date, max_date
    country_options = sorted(customers["country"].dropna().unique().tolist())
    selected_countries = st.multiselect(
        "Countries",
        country_options,
        placeholder="All countries",
        help="Leave empty to include every country.",
    )
    segment_options = sorted(customers["segment"].dropna().unique().tolist())
    selected_segments = st.multiselect(
        "Customer segments",
        segment_options,
        placeholder="All RFM segments",
        help="Applies to customer-profile visuals. RFM scores use the complete analysis period.",
    )
    st.caption("Blank country or segment selections mean ‘All’. Customer RFM and cohort definitions remain full-period measures.")

scope = load_scope(str(start_date), str(end_date), tuple(selected_countries))
monthly = scope["monthly"]
monthly["month"] = pd.to_datetime(monthly["month"])
countries = scope["countries"]
products = scope["products"]
weekday = scope["weekday"]
hourly = scope["hourly"]
cancel_monthly = scope["cancellations"]
cancel_products = scope["cancel_products"]
kpi = scope["kpis"]
kpi["average_order_value"] = kpi["revenue"] / kpi["orders"] if kpi["orders"] else 0
cancelled_value = float(cancel_monthly["cancelled_value"].sum()) if not cancel_monthly.empty else 0.0
cancellation_rate = cancelled_value / (float(kpi["revenue"]) + cancelled_value) if kpi["revenue"] else 0.0

customer_view = customers.copy()
if selected_countries:
    customer_view = customer_view[customer_view["country"].isin(selected_countries)]
if selected_segments:
    customer_view = customer_view[customer_view["segment"].isin(selected_segments)]
segments = (
    customer_view.groupby("segment")
    .agg(customers=("customer_id", "nunique"), revenue=("revenue", "sum"), orders=("orders", "sum"))
    .reset_index()
)
segments["revenue_per_customer"] = segments["revenue"] / segments["customers"]
segments["revenue_share"] = segments["revenue"] / segments["revenue"].sum()
ranked_customers = customer_view.sort_values("revenue", ascending=False).reset_index(drop=True)
ranked_customers["customer_percentile"] = (ranked_customers.index + 1) / max(len(ranked_customers), 1)
ranked_customers["cumulative_revenue_share"] = ranked_customers["revenue"].cumsum() / ranked_customers["revenue"].sum()
concentration = ranked_customers[["customer_percentile", "cumulative_revenue_share"]]

def concentration_at(share: float) -> float:
    if concentration.empty:
        return 0.0
    index = max(0, min(len(concentration) - 1, math.ceil(len(concentration) * share) - 1))
    return float(concentration.iloc[index]["cumulative_revenue_share"])

st.markdown(
    """
    <div class="title-meta">
        <div class="page-eyebrow">Decathlon Analytics</div>
        <div class="data-status"><span class="status-dot"></span>Validated dataset</div>
    </div>
    """,
    unsafe_allow_html=True,
)
st.title("Customer Insights Dashboard")
st.caption("Two years of transaction behavior | December 2009–December 2011 | Valid sales shown unless stated otherwise")

with st.sidebar:
    st.divider()
    st.markdown("### Current scope")
    st.write(f"**Period:** {start_date:%d %b %Y} – {end_date:%d %b %Y}")
    st.write(f"**Markets:** {', '.join(selected_countries) if selected_countries else 'All countries'}")
    st.write(f"**Profiles:** {', '.join(selected_segments) if selected_segments else 'All RFM segments'}")
    with st.expander("Dataset details"):
        st.write(f"Source rows: **{metrics['data_quality']['source_rows']:,}**")
        st.write(f"Rows after deduplication: **{metrics['data_quality']['rows_after_exact_deduplication']:,}**")
        st.write(f"Exact duplicates removed: **{metrics['data_quality']['exact_duplicate_rows_removed']:,}**")
        st.write(f"Missing customer IDs: **{metrics['data_quality']['missing_customer_share']:.1%}**")
    st.info("The Excel source is transformed into validated Parquet tables, keeping dashboard interactions responsive.")
    st.download_button(
        "Download filtered customer profiles",
        customer_view.to_csv(index=False).encode("utf-8"),
        file_name="customer_segments.csv",
        mime="text/csv",
    )

tabs = st.tabs(["Executive overview", "Customers", "Retention", "Markets & products", "Cancellations", "Methodology"])

with tabs[0]:
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Valid sales", currency(kpi["revenue"]))
    c2.metric("Invoices", f"{int(kpi['orders']):,}")
    c3.metric("Customers", f"{int(kpi['customers']):,}")
    c4.metric("Average order value", currency(kpi["average_order_value"]))
    c5.metric("Repeat customers", pct(kpi["repeat_rate"] or 0))
    st.markdown(
        f"<div class='insight'><b>Executive takeaway:</b> customer loyalty is commercially decisive. "
        f"The top 20% of customers in the selected profile scope generate {pct(concentration_at(.20))} "
        f"of its identified revenue. Full-period weighted month-one retention is {pct(metrics['kpis']['weighted_month_1_retention'])}.</div>",
        unsafe_allow_html=True,
    )

    left, right = st.columns([1.65, 1])
    with left:
        fig = px.line(monthly, x="month", y="revenue", markers=True, title="Revenue accelerates into the holiday period")
        fig.update_traces(line_color=BLUE, fill="tozeroy", fillcolor="rgba(0,97,213,0.10)")
        fig.update_yaxes(tickprefix="£", tickformat="~s")
        st.plotly_chart(polish(fig), width="stretch")
    with right:
        fig = px.bar(
            segments.sort_values("revenue"), x="revenue", y="segment", orientation="h",
            color="segment", color_discrete_sequence=PALETTE, title="Revenue by RFM segment"
        )
        fig.update_xaxes(tickprefix="£", tickformat="~s")
        fig.update_layout(showlegend=False)
        st.plotly_chart(polish(fig), width="stretch")

    col1, col2, col3 = st.columns(3)
    col1.metric("Top 1% revenue share", pct(concentration_at(.01)))
    col2.metric("Cancellation exposure", currency(cancelled_value))
    col3.metric("Median time to second order", f"{metrics['kpis']['median_days_to_second_purchase']:.0f} days")

with tabs[1]:
    st.subheader("Customer value and segmentation")
    st.caption("Customer profiles reflect the full analysis period; use the sidebar to filter countries and RFM segments.")
    view = customer_view
    a, b = st.columns([1.25, 1])
    with a:
        fig = px.scatter(
            view, x="recency_days", y="revenue", size="orders", color="segment",
            hover_data=["customer_id", "orders", "aov", "country"],
            log_y=True, color_discrete_sequence=PALETTE,
            title="Recent, frequent customers dominate value"
        )
        fig.update_yaxes(tickprefix="£", tickformat="~s")
        st.plotly_chart(polish(fig, 480), width="stretch")
    with b:
        fig = px.treemap(segments, path=["segment"], values="revenue", color="revenue_per_customer", color_continuous_scale="Blues", title="Segment value pool")
        fig.update_coloraxes(colorbar_tickprefix="£", colorbar_tickformat="~s")
        st.plotly_chart(polish(fig, 480), width="stretch")

    conc = concentration.copy()
    conc["customer_share"] = conc["customer_percentile"] * 100
    conc["revenue_share"] = conc["cumulative_revenue_share"] * 100
    fig = px.line(conc, x="customer_share", y="revenue_share", title="A small customer group carries disproportionate commercial value")
    fig.update_traces(line_color=BLUE, line_width=3)
    fig.add_vline(x=20, line_dash="dash", line_color=ORANGE)
    fig.add_annotation(x=20, y=concentration_at(.20) * 100, text=f"Top 20% → {concentration_at(.20):.1%} of revenue", showarrow=True)
    fig.update_xaxes(title="Cumulative customers (%)")
    fig.update_yaxes(title="Cumulative revenue (%)")
    st.plotly_chart(polish(fig, 420), width="stretch")

with tabs[2]:
    st.subheader("Retention and repeat purchasing")
    heat = cohorts[cohorts["cohort_index"].le(12)].pivot(index="cohort_month", columns="cohort_index", values="retention_rate")
    heat.index = pd.to_datetime(heat.index).strftime("%b %Y")
    fig = px.imshow(
        heat, color_continuous_scale="Blues", zmin=0, zmax=0.6, text_auto=".0%",
        labels=dict(x="Months since first order", y="Acquisition cohort", color="Retention"),
        title="Cohort retention drops sharply after acquisition"
    )
    fig.update_coloraxes(colorbar_tickformat=".0%")
    st.plotly_chart(polish(fig, 650), width="stretch")

    repeat = customers.assign(customer_type=customers["orders"].gt(1).map({True: "Repeat", False: "One-time"}))
    left, right = st.columns(2)
    with left:
        summary = repeat.groupby("customer_type").agg(customers=("customer_id", "nunique"), revenue=("revenue", "sum")).reset_index()
        fig = px.bar(summary, x="customer_type", y="revenue", color="customer_type", color_discrete_map={"Repeat": BLUE, "One-time": ORANGE}, title="Repeat customers generate most identified revenue")
        fig.update_yaxes(tickprefix="£", tickformat="~s")
        fig.update_layout(showlegend=False)
        st.plotly_chart(polish(fig), width="stretch")
    with right:
        days = customers["days_to_second_purchase"].dropna().clip(upper=365)
        fig = px.histogram(days, nbins=30, title="Time to second purchase is actionable", labels={"value": "Days to second purchase"})
        fig.update_traces(marker_color=TEAL)
        fig.add_vline(x=metrics["kpis"]["median_days_to_second_purchase"], line_dash="dash", line_color=ORANGE, annotation_text="Median: 55 days")
        fig.update_layout(showlegend=False)
        st.plotly_chart(polish(fig), width="stretch")

with tabs[3]:
    st.subheader("Markets, products and cross-sell")
    left, right = st.columns(2)
    with left:
        top_country = countries.head(12).sort_values("revenue")
        fig = px.bar(top_country, x="revenue", y="country", orientation="h", color="aov", color_continuous_scale="Blues", title="UK scale dominates; selected export markets have higher AOV")
        fig.update_xaxes(tickprefix="£", tickformat="~s")
        st.plotly_chart(polish(fig, 500), width="stretch")
    with right:
        top_prod = products.head(15).sort_values("revenue")
        fig = px.bar(top_prod, x="revenue", y="description", orientation="h", color_discrete_sequence=[BLUE], title="Top products by valid sales revenue")
        fig.update_xaxes(tickprefix="£", tickformat="~s")
        fig.update_yaxes(title=None)
        st.plotly_chart(polish(fig, 500), width="stretch")

    st.markdown("#### Frequently purchased together")
    pair_view = pairs.head(20).copy()
    pair_view["Product pair"] = pair_view["product_a"].str.title() + "  +  " + pair_view["product_b"].str.title()
    render_table(pair_view[["Product pair", "orders_together"]].rename(columns={"orders_together": "Orders together"}))

    left, right = st.columns(2)
    with left:
        fig = px.bar(weekday, x="weekday", y="revenue", color_discrete_sequence=[BLUE], title="Revenue by weekday")
        fig.update_yaxes(tickprefix="£", tickformat="~s")
        st.plotly_chart(polish(fig), width="stretch")
    with right:
        fig = px.line(hourly, x="hour", y="orders", markers=True, title="Order activity by hour")
        fig.update_traces(line_color=TEAL)
        st.plotly_chart(polish(fig), width="stretch")

with tabs[4]:
    st.subheader("Cancellations and value leakage")
    c1, c2, c3 = st.columns(3)
    c1.metric("Cancelled value", currency(cancelled_value))
    c2.metric("Cancellation value rate", pct(cancellation_rate))
    c3.metric("Cancelled invoice lines", f"{int(cancel_monthly['cancelled_lines'].sum()):,}")
    st.warning("Cancellation value includes commercial reversals and non-product codes such as Manual and Amazon Fee. Operational investigation should separate genuine product returns from accounting adjustments.")
    left, right = st.columns([1.35, 1])
    with left:
        cv = cancel_monthly.copy()
        fig = px.bar(cv, x="month", y="cancelled_value", color_discrete_sequence=[ORANGE], title="Cancellation exposure varies materially by month")
        fig.update_yaxes(tickprefix="£", tickformat="~s")
        st.plotly_chart(polish(fig), width="stretch")
    with right:
        cp = cancel_products.head(12).sort_values("cancelled_value")
        fig = px.bar(cp, x="cancelled_value", y="description", orientation="h", color_discrete_sequence=[ORANGE], title="Largest cancellation-value contributors")
        fig.update_xaxes(tickprefix="£", tickformat="~s")
        fig.update_yaxes(title=None)
        st.plotly_chart(polish(fig), width="stretch")

with tabs[5]:
    st.subheader("Methodology and definitions")
    quality = metrics["data_quality"]
    st.markdown(
        f"""
        <div class='method'>
        <b>Scope.</b> {quality['source_rows']:,} source rows across two annual worksheets, covering
        {quality['date_min'][:10]} to {quality['date_max'][:10]}.<br><br>
        <b>Cleaning.</b> Removed {quality['exact_duplicate_rows_removed']:,} exact duplicate rows. A valid sale requires
        a non-cancelled invoice, positive quantity, positive price, and valid invoice date.<br><br>
        <b>Customer analysis.</b> Uses rows with a Customer ID. Anonymous sales remain in overall trading KPIs;
        {quality['missing_customer_share']:.1%} of deduplicated rows lack a Customer ID.<br><br>
        <b>RFM.</b> Recency is measured from the day after the latest transaction. Frequency is distinct valid invoices;
        monetary value is valid sales revenue. Quintile scores create seven mutually exclusive action segments.<br><br>
        <b>Retention.</b> A customer is retained in month n when they place at least one valid order n calendar months after
        their first valid purchase month.<br><br>
        <b>Limitations.</b> Transaction data does not include product category, margin, channel, promotion, acquisition cost,
        or cancellation reason. Findings are behavioral associations, not causal effects.
        </div>
        """,
        unsafe_allow_html=True,
    )
    quality_table = pd.DataFrame([quality]).T.reset_index()
    quality_table.columns = ["Metric", "Value"]
    render_table(quality_table.astype(str))

st.markdown(
    """
    <div class="dashboard-footer">
        <span>DECATHLON · Customer Intelligence</span>
        <span>Behavioral analytics · 2009–2011</span>
    </div>
    """,
    unsafe_allow_html=True,
)
