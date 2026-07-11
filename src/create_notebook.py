"""Generate the reviewer-facing Jupyter notebook from the validated outputs."""

from pathlib import Path

import nbformat as nbf


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "analysis" / "customer_insights_case_study.ipynb"


def md(text: str):
    return nbf.v4.new_markdown_cell(text.strip())


def code(text: str):
    return nbf.v4.new_code_cell(text.strip())


nb = nbf.v4.new_notebook()
nb["metadata"] = {
    "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
    "language_info": {"name": "python", "version": "3"},
}
nb["cells"] = [
    md(
        """
# Customer Insights from Two Years of Transactions

**Objective:** identify customer-behavior insights that can improve retention, customer value, merchandising, and commercial planning.

This notebook is the reviewer-facing analytical narrative. The complete, executable source-data transformation is in `src/build_analysis.py`; it converts the two Excel worksheets into validated Parquet tables used consistently by this notebook, the Streamlit dashboard, and the presentation.
"""
    ),
    md(
        """
## 1. Methodology

1. Combine the `Year 2009-2010` and `Year 2010-2011` worksheets.
2. Standardize the eight source fields and preserve invoice and stock codes as identifiers.
3. Remove exact duplicate rows.
4. Define a valid sale as a non-cancelled invoice with positive quantity, positive unit price, and a valid date.
5. Retain anonymous transactions in overall sales KPIs but exclude them from customer-level metrics.
6. Build order, customer, monthly, country, product, cohort, cancellation, and basket-pair tables.
7. Segment customers using recency, frequency, and monetary quintiles.

**Important:** cancelled invoices and negative quantities are analyzed separately. This prevents returns and accounting reversals from inflating or distorting ordinary sales behavior.
"""
    ),
    code(
        """
from pathlib import Path
import json
import pandas as pd
import plotly.express as px

ROOT = Path.cwd().parent if Path.cwd().name == "analysis" else Path.cwd()
DATA = ROOT / "data" / "processed"

def load(name):
    return pd.read_parquet(DATA / f"{name}.parquet")

metrics = json.loads((DATA / "metrics.json").read_text())
monthly = load("monthly")
customers = load("customers")
segments = load("segments")
countries = load("countries")
products = load("products")
cohorts = load("cohorts")
concentration = load("concentration")
cancel_products = load("cancel_products")

metrics
"""
    ),
    md("## 2. Data-quality audit"),
    code(
        """
quality = pd.Series(metrics["data_quality"], name="value").to_frame()
quality
"""
    ),
    md(
        """
The source has **1,067,371 rows**. We remove exact duplicates before analysis. Approximately **23% of deduplicated rows have no Customer ID**, so customer metrics describe identifiable customers only. Overall sales trends retain anonymous valid transactions.

Missing customer identifiers are the most material analytical limitation because they can bias retention and concentration estimates if anonymous purchasing behavior differs from identified behavior.
"""
    ),
    md("## 3. Commercial overview"),
    code(
        """
k = metrics["kpis"]
pd.Series({
    "Valid sales revenue": f"£{k['net_sales_revenue']:,.0f}",
    "Distinct valid invoices": f"{k['orders']:,}",
    "Identified customers": f"{k['identified_customers']:,}",
    "Average order value": f"£{k['average_order_value']:,.0f}",
    "Repeat-customer rate": f"{k['repeat_customer_rate']:.1%}",
    "Cancelled value": f"£{k['cancelled_value']:,.0f}",
})
"""
    ),
    code(
        """
fig = px.line(monthly, x="month", y="revenue", markers=True,
              title="Monthly revenue accelerates into the holiday period")
fig.update_yaxes(tickprefix="£", tickformat="~s")
fig.show()
"""
    ),
    md(
        """
### Insight 1 — seasonality is commercially significant

Revenue rises sharply in September–November in both complete trading years. Inventory, campaign capacity, and retention messaging should be prepared before the autumn acceleration rather than during it. December 2011 is a partial month and should not be compared with a complete December.
"""
    ),
    md("## 4. Customer value is concentrated"),
    code(
        """
c = metrics["concentration"]
pd.Series({
    "Top 1%": c["top_1pct_revenue_share"],
    "Top 5%": c["top_5pct_revenue_share"],
    "Top 10%": c["top_10pct_revenue_share"],
    "Top 20%": c["top_20pct_revenue_share"],
}).map(lambda x: f"{x:.1%}")
"""
    ),
    code(
        """
plot = concentration.assign(
    customer_share=concentration.customer_percentile * 100,
    revenue_share=concentration.cumulative_revenue_share * 100,
)
fig = px.line(plot, x="customer_share", y="revenue_share",
              title="Cumulative customer share versus cumulative revenue share")
fig.add_vline(x=20, line_dash="dash")
fig.show()
"""
    ),
    md(
        """
### Insight 2 — retention investment should be value-tiered

The top 20% of identified customers generate **77.3%** of identified-customer revenue. Broad, undifferentiated retention treatment would ignore this imbalance. High-value customers merit proactive service and early-warning controls, while lower-value groups should use scalable automated journeys.
"""
    ),
    md("## 5. RFM segmentation converts concentration into action"),
    code(
        """
segments.sort_values("revenue", ascending=False).style.format({
    "revenue": "£{:,.0f}",
    "revenue_per_customer": "£{:,.0f}",
    "revenue_share": "{:.1%}",
})
"""
    ),
    code(
        """
fig = px.bar(segments.sort_values("revenue"), x="revenue", y="segment", orientation="h",
             title="Revenue by customer segment")
fig.update_xaxes(tickprefix="£", tickformat="~s")
fig.show()
"""
    ),
    md(
        """
### Insight 3 — Champions are the core commercial franchise

Champions represent about one-quarter of identified customers but contribute roughly **69% of identified revenue**. Loyal customers add another meaningful value pool. The immediate priority is protecting Champions, then moving Potential Loyalists into higher-frequency behavior.
"""
    ),
    md("## 6. Retention falls quickly after acquisition"),
    code(
        """
heat = cohorts[cohorts.cohort_index <= 12].pivot(
    index="cohort_month", columns="cohort_index", values="retention_rate"
)
heat.index = pd.to_datetime(heat.index).strftime("%b %Y")
fig = px.imshow(heat, color_continuous_scale="Blues", zmin=0, zmax=.6,
                text_auto=".0%", title="Customer cohort retention")
fig.update_coloraxes(colorbar_tickformat=".0%")
fig.show()
"""
    ),
    md(
        """
### Insight 4 — the first 60 days are the primary retention window

Weighted month-one retention is **23.1%**, and the median repeat customer takes **55 days** to place a second order. This supports a structured 0–60 day second-purchase journey rather than waiting for customers to lapse.
"""
    ),
    md("## 7. Market and product opportunities"),
    code(
        """
countries.head(12).style.format({"revenue": "£{:,.0f}", "aov": "£{:,.0f}"})
"""
    ),
    code(
        """
products.head(15).style.format({"revenue": "£{:,.0f}"})
"""
    ),
    md(
        """
### Insight 5 — UK scale and international basket value imply different playbooks

The United Kingdom dominates absolute revenue. Several smaller markets, including the Netherlands and Australia, show much higher average order values but smaller customer bases. UK actions should emphasize retention at scale; selected export markets merit targeted acquisition and localized basket-building tests.

### Insight 6 — product rankings require commercial-code hygiene

The raw top-product list contains non-merchandise codes such as Manual, Postage, and Amazon Fee. Executive product reporting should explicitly separate merchandise from operational/accounting codes before range decisions are made.
"""
    ),
    md("## 8. Cancellations reveal concentrated value leakage"),
    code(
        """
cancel_products.head(15).style.format({"cancelled_value": "£{:,.0f}"})
"""
    ),
    md(
        """
### Insight 7 — cancellation monitoring should distinguish returns from adjustments

Cancelled value totals approximately **£1.52m**, or **6.8%** of valid sales plus cancelled value. The largest contributors include Manual and Amazon Fee codes, along with isolated high-value reversals. A useful operational dashboard needs cancellation-reason categories before product-quality conclusions are drawn.
"""
    ),
    md(
        """
## 9. Recommendations and KPIs

| Priority | Action | Audience | KPI |
|---|---|---|---|
| 1 | Launch a 0–60 day second-purchase journey with replenishment/cross-sell prompts | New and Potential Loyalist customers | Month-one retention; median days to second order |
| 2 | Introduce proactive recognition and service recovery for high-value customers | Champions and Loyal customers | Segment retention; revenue at risk; segment migration |
| 3 | Use high-frequency product pairs to create bundles and personalized recommendations | Active repeat customers | Attach rate; basket size; incremental AOV |
| 4 | Prepare stock and campaign capacity before September | Merchandising and trading teams | In-stock rate; seasonal conversion; revenue versus plan |
| 5 | Separate merchandise returns from accounting adjustments and add reason codes | Operations and finance | Product cancellation rate; preventable cancelled value |

### Measurement design

Run customer-level holdout tests for lifecycle and cross-sell interventions. Report incremental repeat rate and revenue, not only campaign opens or clicks. Review RFM migration monthly and protect against short-term discounting that reduces margin.
"""
    ),
    md(
        """
## 10. Limitations and next steps

- No product category, margin, channel, promotion, acquisition cost, or cancellation-reason fields are available.
- Customer IDs are missing on a material share of rows.
- The analysis observes association, not causation.
- December 2011 is incomplete.
- Large or unusual manual transactions should be validated with finance before operational action.

The next data enhancement should connect category, margin, promotion, and cancellation reasons. That would turn revenue-led behavioral insights into profitability-led decisions.
"""
    ),
]

OUT.parent.mkdir(parents=True, exist_ok=True)
nbf.write(nb, OUT)
print(OUT)

