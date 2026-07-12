# Decathlon Customer Insights Dashboard

[![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://decathloncasestudy-g84ewfjf6r7c72yi69girq.streamlit.app/)

**Live dashboard:** [decathloncasestudy-g84ewfjf6r7c72yi69girq.streamlit.app](https://decathloncasestudy-g84ewfjf6r7c72yi69girq.streamlit.app/)

An end-to-end customer analytics case study built from more than one million retail transaction rows. The project combines reproducible data preparation, customer segmentation, cohort retention, product and market analysis, an executable notebook, and an interactive Streamlit dashboard.

The central business question is:

> How can transactional behavior help improve customer retention, customer value, merchandising decisions, and commercial planning?

## Dashboard preview

The dashboard includes responsive light and dark modes. GitHub will display the preview matching your system theme.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./outputs/dashboard_preview_dark.png">
  <source media="(prefers-color-scheme: light)" srcset="./outputs/dashboard_preview_light.png">
  <img alt="Decathlon Customer Insights dashboard executive overview" src="./outputs/dashboard_preview_light.png">
</picture>

The sidebar provides transaction-date, country, and RFM-segment filters, dataset context, current-scope details, customer-profile downloads, and a light/dark appearance control.

## Key findings

| Finding | Result | Business implication |
|---|---:|---|
| Valid sales revenue | **£20.91m** | A substantial behavioral base is available for lifecycle decisions. |
| Valid invoices | **40,077** | Order-level analysis supports basket, frequency, and AOV measurement. |
| Identified customers | **5,878** | Customer-level insights use rows with a valid Customer ID. |
| Repeat-customer rate | **72.4%** | Repeat purchasing is common, but frequency and value vary considerably. |
| Top 20% revenue concentration | **77.3%** | Retention treatment should be tiered by customer value. |
| Weighted month-one retention | **23.1%** | The period immediately after acquisition is the largest retention opportunity. |
| Median time to second purchase | **55 days** | A structured 0–60 day second-purchase journey is recommended. |
| Cancellation exposure | **£1.52m** | Return reasons and accounting adjustments should be separated operationally. |

## Dashboard sections

1. **Executive overview** — revenue, invoices, customers, average order value, repeat rate, seasonality, and headline findings.
2. **Customers** — RFM segments, customer concentration, recency, frequency, and monetary value.
3. **Retention** — cohort heatmap, one-time versus repeat customers, and time to second purchase.
4. **Markets & products** — country performance, leading products, purchasing times, and frequently purchased product pairs.
5. **Cancellations** — cancelled value, monthly movement, and products or adjustment codes with the greatest exposure.
6. **Methodology** — analytical definitions, cleaning rules, data-quality results, limitations, and source scope.

## Analytical workflow

```mermaid
flowchart LR
    A[Two Excel worksheets] --> B[Validation and cleaning]
    B --> C[Transaction-level Parquet]
    C --> D[Order summaries]
    C --> E[Customer and RFM profiles]
    C --> F[Cohort, market, product and cancellation tables]
    D --> G[Streamlit dashboard]
    E --> G
    F --> G
    D --> H[Jupyter notebook]
    E --> H
    F --> H
```

The dashboard never rereads the Excel workbook. It queries compact, validated Parquet outputs using DuckDB, which keeps filters responsive and ensures the notebook and dashboard share the same analytical source of truth.

## Methodology

### Data preparation

- Combine the `Year 2009-2010` and `Year 2010-2011` worksheets.
- Standardize invoice, product, quantity, date, price, customer, and country fields.
- Preserve invoice and stock codes as identifiers because they contain mixed numeric and text values.
- Remove exact duplicate rows.
- Derive revenue, cancellation flags, calendar fields, order summaries, and customer summaries.

### Valid-sale definition

A row is treated as a valid sale when it has:

- a non-cancelled invoice;
- a positive quantity;
- a positive unit price; and
- a valid invoice date.

Cancelled invoices and negative quantities are retained for cancellation analysis but excluded from ordinary sales KPIs.

### Customer analysis

- Anonymous valid transactions remain in overall trading results.
- Transactions without a Customer ID are excluded from RFM, retention, and customer-concentration calculations.
- Recency is measured from the day after the latest transaction.
- Frequency is the number of distinct valid invoices.
- Monetary value is valid sales revenue.
- Quintile scores produce seven mutually exclusive customer segments.

### Cohort retention

A customer belongs to the calendar month of their first valid purchase. Retention in month `n` is the percentage of that cohort placing at least one valid order `n` calendar months later.

## Technology

| Layer | Tools |
|---|---|
| Data preparation | Python, Pandas, NumPy, OpenPyXL |
| Analytical storage | Parquet, PyArrow |
| Dashboard queries | DuckDB |
| Visualization | Streamlit, Plotly, Matplotlib |
| Customer analytics | RFM scoring, cohort retention, basket-pair analysis |
| Reproducibility | Jupyter Notebook, JSON metrics, shared processed tables |

## Repository structure

```text
.
├── .streamlit/
│   └── config.toml
├── analysis/
│   └── customer_insights_case_study.ipynb
├── data/
│   ├── raw/                         # local only; ignored by Git
│   │   └── customer_transactions_sample.xlsx
│   └── processed/
│       ├── transactions.parquet
│       ├── customers.parquet
│       ├── orders.parquet
│       └── ...
├── docs/
│   ├── case_study_brief.pdf
│   └── presentation_content.md
├── outputs/
│   ├── charts/
│   ├── dashboard_preview_light.png
│   └── dashboard_preview_dark.png
├── src/
│   ├── build_analysis.py
│   └── create_notebook.py
├── app.py
├── requirements.txt
├── requirements-dev.txt
└── README.md
```

## Run the dashboard locally

Python 3.12 is recommended to match the default Streamlit Community Cloud runtime.

```bash
git clone https://github.com/And3m/Decathlon_casestudy.git
cd Decathlon_casestudy
python -m venv .venv
```

Activate the environment:

```powershell
# Windows PowerShell
.venv\Scripts\Activate.ps1
```

```bash
# macOS or Linux
source .venv/bin/activate
```

Install dashboard dependencies and launch:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open `http://localhost:8501`.

## Rebuild the analysis

The hosted dashboard uses the committed files under `data/processed/`. Rebuilding them requires the source workbook, which is intentionally excluded from Git because it is large and may have separate distribution terms.

1. Place `customer_transactions_sample.xlsx` under `data/raw/`.
2. Install the full analytical toolchain:

```bash
python -m pip install -r requirements-dev.txt
```

3. Run the pipeline:

```bash
python src/build_analysis.py
```

4. Regenerate the notebook structure when necessary:

```bash
python src/create_notebook.py
```

The build script does not modify the original workbook.

## Deploy to Streamlit Community Cloud

The repository is structured for Streamlit Community Cloud:

- `app.py` is the root entrypoint.
- `requirements.txt` contains only hosted-dashboard dependencies.
- `.streamlit/config.toml` contains shared application configuration.
- all runtime Parquet files are stored under `data/processed/`.
- no secrets or external system packages are required.

Deployment steps:

1. Push the repository to GitHub.
2. Sign in at [share.streamlit.io](https://share.streamlit.io/).
3. Select **Create app** and choose the GitHub repository.
4. Select the branch, normally `main`.
5. Set the entrypoint to `app.py`.
6. In **Advanced settings**, select Python **3.12**.
7. Choose an optional subdomain and deploy.
8. Review the build logs if dependency installation or startup fails.

Community Cloud executes the application from the repository root, so local testing should also be run from the root. See the official [deployment guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy) and [file-organization guidance](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/file-organization).

The live application badge and URL are included at the top of this README.

## Deployment checklist

- [x] Root `app.py` entrypoint
- [x] Root `requirements.txt`
- [x] Root `.streamlit/config.toml`
- [x] Runtime Parquet files included
- [x] Light and dark themes tested
- [x] Six dashboard pages tested
- [x] Dashboard screenshots included
- [x] No application secrets required
- [x] GitHub repository configured: `And3m/Decathlon_casestudy`
- [x] Deployed Streamlit URL added
- [x] Hosted application smoke-tested

## Verification

The implementation has been checked for:

- successful Python compilation;
- notebook execution from start to finish;
- KPI reconciliation across overall, country, and customer-segment outputs;
- six functioning dashboard pages;
- fourteen rendered Plotly charts;
- working date, country, and segment filters;
- light and dark appearance modes;
- consistent Streamlit header and application colors; and
- zero Streamlit application exceptions in the regression suite.

## Limitations

- Customer IDs are missing for a material share of transaction rows.
- Product category, margin, promotion, channel, acquisition cost, and cancellation reason are unavailable.
- December 2011 is a partial month.
- Operational codes such as `Manual`, `Postage`, and fees must be separated from merchandise for product-range decisions.
- The analysis identifies behavioral associations and does not establish causal impact.

## Recommended next steps

1. Add product category and margin to prioritize profitable customer behavior.
2. Capture structured cancellation reasons.
3. Test the proposed 0–60 day second-purchase journey with customer-level holdouts.
4. Monitor RFM migration monthly.
5. Measure incremental repeat rate, revenue, AOV, and preventable cancelled value.

## License and data note

No project license has been selected. Add a license before inviting broad reuse or external contributions. The source workbook is not committed; confirm its original terms before redistributing it.
