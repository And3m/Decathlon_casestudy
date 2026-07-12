"""Build the single source of truth for the Decathlon customer case study.

Reads the supplied two-sheet Excel workbook, applies documented cleaning rules,
and writes compact Parquet/JSON outputs consumed by the dashboard and slides.
"""

from __future__ import annotations

import json
from itertools import combinations
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data" / "raw" / "customer_transactions_sample.xlsx"
DATA_DIR = ROOT / "data" / "processed"
CHART_DIR = ROOT / "outputs" / "charts"

BLUE = "#0061D5"
NAVY = "#102A43"
TEAL = "#00A6A6"
ORANGE = "#F59E0B"
GREY = "#627D98"
LIGHT = "#EAF2F8"


def money(value: float) -> str:
    if abs(value) >= 1_000_000:
        return f"£{value / 1_000_000:.2f}m"
    if abs(value) >= 1_000:
        return f"£{value / 1_000:.1f}k"
    return f"£{value:,.0f}"


def save_chart(fig: plt.Figure, name: str) -> None:
    fig.savefig(CHART_DIR / name, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def style_axis(ax: plt.Axes) -> None:
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.grid(axis="y", color="#D9E2EC", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(colors=GREY, labelsize=9)


def load_and_clean() -> tuple[pd.DataFrame, dict]:
    sheets = pd.read_excel(SOURCE, sheet_name=None, engine="openpyxl")
    frames = []
    for source_period, frame in sheets.items():
        frame = frame.rename(
            columns={
                "Invoice": "invoice_no",
                "StockCode": "stock_code",
                "Description": "description",
                "Quantity": "quantity",
                "InvoiceDate": "invoice_date",
                "Price": "unit_price",
                "Customer ID": "customer_id",
                "Country": "country",
            }
        )
        frame["source_period"] = source_period
        frames.append(frame)

    raw = pd.concat(frames, ignore_index=True)
    raw_rows = len(raw)
    duplicate_rows = int(raw.duplicated().sum())
    df = raw.drop_duplicates().copy()

    for col in ["invoice_no", "stock_code", "description", "country"]:
        df[col] = df[col].astype("string").str.strip()
    df["customer_id"] = pd.to_numeric(df["customer_id"], errors="coerce").astype("Int64")
    df["invoice_date"] = pd.to_datetime(df["invoice_date"], errors="coerce")
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce")
    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce")
    df["is_cancelled"] = df["invoice_no"].str.upper().str.startswith("C", na=False)
    df["line_value"] = df["quantity"] * df["unit_price"]
    df["is_valid_sale"] = (
        ~df["is_cancelled"]
        & df["invoice_date"].notna()
        & df["quantity"].gt(0)
        & df["unit_price"].gt(0)
    )
    df["sales_revenue"] = np.where(df["is_valid_sale"], df["line_value"], 0.0)
    df["cancelled_value"] = np.where(
        df["is_cancelled"] | df["quantity"].lt(0), df["line_value"].abs(), 0.0
    )
    df["month"] = df["invoice_date"].dt.to_period("M").dt.to_timestamp()
    df["weekday"] = df["invoice_date"].dt.day_name()
    df["hour"] = df["invoice_date"].dt.hour

    quality = {
        "source_rows": raw_rows,
        "rows_after_exact_deduplication": len(df),
        "exact_duplicate_rows_removed": duplicate_rows,
        "missing_customer_rows": int(df["customer_id"].isna().sum()),
        "missing_customer_share": float(df["customer_id"].isna().mean()),
        "missing_description_rows": int(df["description"].isna().sum()),
        "cancelled_rows": int(df["is_cancelled"].sum()),
        "nonpositive_quantity_rows": int(df["quantity"].le(0).sum()),
        "nonpositive_price_rows": int(df["unit_price"].le(0).sum()),
        "valid_sales_rows": int(df["is_valid_sale"].sum()),
        "date_min": df["invoice_date"].min().isoformat(),
        "date_max": df["invoice_date"].max().isoformat(),
    }
    return df, quality


def create_tables(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    sales = df[df["is_valid_sale"]].copy()
    identified = sales[sales["customer_id"].notna()].copy()
    analysis_date = sales["invoice_date"].max().normalize() + pd.Timedelta(days=1)

    orders = (
        sales.groupby(["invoice_no", "customer_id", "invoice_date", "country"], dropna=False)
        .agg(
            revenue=("sales_revenue", "sum"),
            units=("quantity", "sum"),
            line_items=("stock_code", "size"),
            distinct_products=("stock_code", "nunique"),
        )
        .reset_index()
    )

    customer_base = (
        identified.groupby("customer_id")
        .agg(
            first_purchase=("invoice_date", "min"),
            last_purchase=("invoice_date", "max"),
            orders=("invoice_no", "nunique"),
            revenue=("sales_revenue", "sum"),
            units=("quantity", "sum"),
            products=("stock_code", "nunique"),
            country=("country", lambda s: s.mode().iloc[0] if not s.mode().empty else s.iloc[0]),
        )
        .reset_index()
    )
    customer_base["recency_days"] = (analysis_date - customer_base["last_purchase"].dt.normalize()).dt.days
    customer_base["aov"] = customer_base["revenue"] / customer_base["orders"]
    customer_base["tenure_days"] = (
        customer_base["last_purchase"] - customer_base["first_purchase"]
    ).dt.days

    customer_base["r_score"] = pd.qcut(
        customer_base["recency_days"].rank(method="first"), 5, labels=[5, 4, 3, 2, 1]
    ).astype(int)
    customer_base["f_score"] = pd.qcut(
        customer_base["orders"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]
    ).astype(int)
    customer_base["m_score"] = pd.qcut(
        customer_base["revenue"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]
    ).astype(int)

    r, f = customer_base["r_score"], customer_base["f_score"]
    customer_base["segment"] = np.select(
        [
            (r >= 4) & (f >= 4),
            (f >= 4),
            (r >= 4) & (f >= 2),
            (r >= 4) & (f == 1),
            (r <= 2) & (f >= 3),
            (r <= 2) & (f <= 2),
        ],
        ["Champions", "Loyal", "Potential loyalists", "New customers", "At risk", "Hibernating"],
        default="Needs attention",
    )

    customer_orders = orders[orders["customer_id"].notna()].sort_values(
        ["customer_id", "invoice_date"]
    )
    order_dates = customer_orders.groupby("customer_id")["invoice_date"].agg(list)
    second_purchase = order_dates.apply(
        lambda dates: (dates[1] - dates[0]).days if len(dates) > 1 else np.nan
    ).rename("days_to_second_purchase")
    customer_base = customer_base.merge(second_purchase, on="customer_id", how="left")

    monthly_sales = (
        sales.groupby("month")
        .agg(
            revenue=("sales_revenue", "sum"),
            orders=("invoice_no", "nunique"),
            customers=("customer_id", "nunique"),
            units=("quantity", "sum"),
        )
        .reset_index()
    )
    monthly_sales["aov"] = monthly_sales["revenue"] / monthly_sales["orders"]
    monthly_cancel = (
        df.groupby("month", dropna=True)
        .agg(cancelled_value=("cancelled_value", "sum"), cancelled_lines=("is_cancelled", "sum"))
        .reset_index()
    )
    monthly = monthly_sales.merge(monthly_cancel, on="month", how="left")

    segment_summary = (
        customer_base.groupby("segment")
        .agg(customers=("customer_id", "nunique"), revenue=("revenue", "sum"), orders=("orders", "sum"))
        .reset_index()
    )
    segment_summary["revenue_per_customer"] = segment_summary["revenue"] / segment_summary["customers"]
    segment_summary["revenue_share"] = segment_summary["revenue"] / segment_summary["revenue"].sum()

    country = (
        sales.groupby("country")
        .agg(
            revenue=("sales_revenue", "sum"),
            orders=("invoice_no", "nunique"),
            customers=("customer_id", "nunique"),
            units=("quantity", "sum"),
        )
        .reset_index()
        .sort_values("revenue", ascending=False)
    )
    country["aov"] = country["revenue"] / country["orders"]

    products = (
        sales.groupby(["stock_code", "description"], dropna=False)
        .agg(
            revenue=("sales_revenue", "sum"),
            units=("quantity", "sum"),
            orders=("invoice_no", "nunique"),
            customers=("customer_id", "nunique"),
        )
        .reset_index()
        .sort_values("revenue", ascending=False)
    )

    cancel_products = (
        df[df["cancelled_value"].gt(0)]
        .groupby(["stock_code", "description"], dropna=False)
        .agg(cancelled_value=("cancelled_value", "sum"), cancelled_lines=("invoice_no", "size"))
        .reset_index()
        .sort_values("cancelled_value", ascending=False)
    )

    first_month = identified.groupby("customer_id")["month"].min().rename("cohort_month")
    cohort_source = identified[["customer_id", "month"]].drop_duplicates().merge(
        first_month, on="customer_id"
    )
    cohort_source["cohort_index"] = (
        (cohort_source["month"].dt.year - cohort_source["cohort_month"].dt.year) * 12
        + cohort_source["month"].dt.month
        - cohort_source["cohort_month"].dt.month
    )
    cohort_counts = (
        cohort_source.groupby(["cohort_month", "cohort_index"])["customer_id"]
        .nunique()
        .rename("customers")
        .reset_index()
    )
    cohort_sizes = cohort_counts[cohort_counts["cohort_index"].eq(0)][
        ["cohort_month", "customers"]
    ].rename(columns={"customers": "cohort_size"})
    cohorts = cohort_counts.merge(cohort_sizes, on="cohort_month")
    cohorts["retention_rate"] = cohorts["customers"] / cohorts["cohort_size"]

    ranked = customer_base.sort_values("revenue", ascending=False).reset_index(drop=True)
    ranked["customer_percentile"] = (ranked.index + 1) / len(ranked)
    ranked["cumulative_revenue_share"] = ranked["revenue"].cumsum() / ranked["revenue"].sum()
    concentration = ranked[["customer_percentile", "cumulative_revenue_share"]]

    top_codes = set(products.head(100)["stock_code"].astype(str))
    basket_source = identified[identified["stock_code"].astype(str).isin(top_codes)]
    baskets = basket_source.groupby("invoice_no")["stock_code"].agg(
        lambda x: sorted(set(x.astype(str)))
    )
    pair_counts: dict[tuple[str, str], int] = {}
    for basket in baskets:
        for pair in combinations(basket, 2):
            pair_counts[pair] = pair_counts.get(pair, 0) + 1
    product_name = (
        sales.dropna(subset=["description"])
        .drop_duplicates("stock_code")
        .set_index("stock_code")["description"]
        .astype(str)
        .to_dict()
    )
    pairs = pd.DataFrame(
        [
            {
                "stock_code_a": a,
                "product_a": product_name.get(a, a),
                "stock_code_b": b,
                "product_b": product_name.get(b, b),
                "orders_together": count,
            }
            for (a, b), count in pair_counts.items()
        ]
    ).sort_values("orders_together", ascending=False)

    weekday = (
        sales.groupby("weekday")
        .agg(revenue=("sales_revenue", "sum"), orders=("invoice_no", "nunique"))
        .reindex(["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"])
        .reset_index()
    )
    hourly = sales.groupby("hour").agg(revenue=("sales_revenue", "sum"), orders=("invoice_no", "nunique")).reset_index()

    return {
        "transactions": df,
        "orders": orders,
        "customers": customer_base,
        "monthly": monthly,
        "segments": segment_summary,
        "countries": country,
        "products": products,
        "cancel_products": cancel_products,
        "cohorts": cohorts,
        "concentration": concentration,
        "product_pairs": pairs,
        "weekday": weekday,
        "hourly": hourly,
    }


def create_metrics(tables: dict[str, pd.DataFrame], quality: dict) -> dict:
    tx = tables["transactions"]
    sales = tx[tx["is_valid_sale"]]
    customers = tables["customers"]
    orders = tables["orders"]
    concentration = tables["concentration"]

    def share_at(pct: float) -> float:
        idx = max(0, min(len(concentration) - 1, int(np.ceil(len(concentration) * pct)) - 1))
        return float(concentration.iloc[idx]["cumulative_revenue_share"])

    repeat_customers = customers["orders"].gt(1)
    retained_second_month = tables["cohorts"].query("cohort_index == 1")
    weighted_m1 = float(
        np.average(retained_second_month["retention_rate"], weights=retained_second_month["cohort_size"])
    )

    metrics = {
        "data_quality": quality,
        "kpis": {
            "net_sales_revenue": float(sales["sales_revenue"].sum()),
            "orders": int(sales["invoice_no"].nunique()),
            "identified_customers": int(customers["customer_id"].nunique()),
            "average_order_value": float(orders["revenue"].sum() / orders["invoice_no"].nunique()),
            "units": float(sales["quantity"].sum()),
            "identified_revenue_share": float(sales.loc[sales["customer_id"].notna(), "sales_revenue"].sum() / sales["sales_revenue"].sum()),
            "repeat_customer_rate": float(repeat_customers.mean()),
            "cancelled_value": float(tx["cancelled_value"].sum()),
            "cancellation_value_rate": float(tx["cancelled_value"].sum() / (sales["sales_revenue"].sum() + tx["cancelled_value"].sum())),
            "weighted_month_1_retention": weighted_m1,
            "median_days_to_second_purchase": float(customers["days_to_second_purchase"].median()),
        },
        "concentration": {
            "top_1pct_revenue_share": share_at(0.01),
            "top_5pct_revenue_share": share_at(0.05),
            "top_10pct_revenue_share": share_at(0.10),
            "top_20pct_revenue_share": share_at(0.20),
        },
    }
    return metrics


def create_charts(tables: dict[str, pd.DataFrame], metrics: dict) -> None:
    plt.rcParams.update({"font.family": "DejaVu Sans", "axes.titleweight": "bold"})

    monthly = tables["monthly"].copy()
    fig, ax = plt.subplots(figsize=(10, 4.6))
    ax.plot(monthly["month"], monthly["revenue"] / 1e6, color=BLUE, linewidth=2.5)
    ax.fill_between(monthly["month"], monthly["revenue"] / 1e6, color=BLUE, alpha=0.10)
    ax.set_title("Monthly revenue peaks sharply in the holiday trading period", loc="left", fontsize=15, color=NAVY)
    ax.set_ylabel("Revenue (£m)", color=GREY)
    style_axis(ax)
    save_chart(fig, "01_monthly_revenue.png")

    seg = tables["segments"].sort_values("revenue", ascending=True)
    fig, ax = plt.subplots(figsize=(9, 5))
    colors = [TEAL if x == "Champions" else BLUE for x in seg["segment"]]
    ax.barh(seg["segment"], seg["revenue"] / 1e6, color=colors)
    ax.set_title("Champions account for the largest pool of identified-customer value", loc="left", fontsize=14, color=NAVY)
    ax.set_xlabel("Revenue (£m)", color=GREY)
    style_axis(ax)
    save_chart(fig, "02_segment_revenue.png")

    conc = tables["concentration"]
    fig, ax = plt.subplots(figsize=(8.5, 5))
    ax.plot(conc["customer_percentile"] * 100, conc["cumulative_revenue_share"] * 100, color=BLUE, linewidth=2.7)
    ax.axvline(20, color=ORANGE, linestyle="--", linewidth=1.5)
    top20 = metrics["concentration"]["top_20pct_revenue_share"] * 100
    ax.scatter([20], [top20], color=ORANGE, s=55, zorder=3)
    ax.annotate(f"Top 20% generate {top20:.0f}%", (20, top20), xytext=(28, top20 - 12), arrowprops={"arrowstyle": "->", "color": GREY}, color=NAVY)
    ax.set_title("Customer value is highly concentrated", loc="left", fontsize=15, color=NAVY)
    ax.set_xlabel("Cumulative share of customers (%)", color=GREY)
    ax.set_ylabel("Cumulative share of revenue (%)", color=GREY)
    ax.set_xlim(0, 100); ax.set_ylim(0, 100)
    style_axis(ax)
    save_chart(fig, "03_customer_concentration.png")

    cohorts = tables["cohorts"]
    recent_cohorts = sorted(cohorts["cohort_month"].unique())[-12:]
    heat = cohorts[cohorts["cohort_month"].isin(recent_cohorts) & cohorts["cohort_index"].le(11)].pivot(
        index="cohort_month", columns="cohort_index", values="retention_rate"
    )
    fig, ax = plt.subplots(figsize=(10, 5.2))
    im = ax.imshow(heat.values * 100, cmap="Blues", aspect="auto", vmin=0, vmax=max(40, np.nanmax(heat.values * 100)))
    ax.set_yticks(range(len(heat.index)), [pd.Timestamp(x).strftime("%b %Y") for x in heat.index], fontsize=8)
    ax.set_xticks(range(len(heat.columns)), heat.columns)
    ax.set_xlabel("Months since first purchase", color=GREY)
    ax.set_title("Most cohorts lose the majority of customers after month zero", loc="left", fontsize=14, color=NAVY)
    fig.colorbar(im, ax=ax, label="Retention (%)", fraction=0.03, pad=0.02)
    save_chart(fig, "04_cohort_retention.png")

    country = tables["countries"].head(10).sort_values("revenue")
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh(country["country"], country["revenue"] / 1e6, color=[BLUE if x == "United Kingdom" else TEAL for x in country["country"]])
    ax.set_title("The United Kingdom dominates revenue", loc="left", fontsize=15, color=NAVY)
    ax.set_xlabel("Revenue (£m)", color=GREY)
    style_axis(ax)
    save_chart(fig, "05_country_revenue.png")

    prod = tables["products"].head(10).sort_values("revenue")
    labels = prod["description"].fillna(prod["stock_code"]).str.slice(0, 36)
    fig, ax = plt.subplots(figsize=(9, 5.6))
    ax.barh(labels, prod["revenue"] / 1e3, color=BLUE)
    ax.set_title("A small set of products leads revenue", loc="left", fontsize=15, color=NAVY)
    ax.set_xlabel("Revenue (£000)", color=GREY)
    style_axis(ax)
    save_chart(fig, "06_top_products.png")

    cancels = tables["cancel_products"].head(10).sort_values("cancelled_value")
    labels = cancels["description"].fillna(cancels["stock_code"]).str.slice(0, 36)
    fig, ax = plt.subplots(figsize=(9, 5.6))
    ax.barh(labels, cancels["cancelled_value"] / 1e3, color=ORANGE)
    ax.set_title("Cancellation exposure is concentrated in a few products", loc="left", fontsize=14, color=NAVY)
    ax.set_xlabel("Cancelled value (£000)", color=GREY)
    style_axis(ax)
    save_chart(fig, "07_cancelled_products.png")


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    CHART_DIR.mkdir(parents=True, exist_ok=True)
    print("Loading and cleaning source workbook...")
    df, quality = load_and_clean()
    print("Building analytical tables...")
    tables = create_tables(df)
    metrics = create_metrics(tables, quality)

    for name, table in tables.items():
        path = DATA_DIR / f"{name}.parquet"
        table.to_parquet(path, index=False)
        print(f"wrote {path.name}: {len(table):,} rows")

    (DATA_DIR / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    create_charts(tables, metrics)

    print("\nKey KPIs")
    for key, value in metrics["kpis"].items():
        if "revenue" in key or "value" in key or key == "average_order_value":
            print(f"  {key}: {money(value) if value > 1 else value:.3f}" if value <= 1 else f"  {key}: {money(value)}")
        else:
            print(f"  {key}: {value}")


if __name__ == "__main__":
    main()
