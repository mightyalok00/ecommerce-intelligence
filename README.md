# Ecommerce Intelligence

An end-to-end retail analytics and machine-learning capstone for three business decisions: understanding sales and returns, planning replenishment, and recommending relevant products. The platform integrates Python ETL, MySQL analytics, customer segmentation, demand forecasting, recommendation systems, FastAPI and Streamlit using historical UCI Online Retail transactions.

[Live dashboard](https://eecommerce-intelligence.streamlit.app/) · [PowerPoint](docs/submission/Ecommerce%20Intelligence%20_%20Business%20Capstone.pptx) · [Capstone PDF](reports/capstone_walkthrough.pdf) · [Reports index](reports/README.md) · [Notebook guide](notebooks/README.md)

**Forecast challenger assessment — 80/100 for pilot readiness.** On 86,597 matched historical product-weeks, the high-volume challenger cut one-week MAE by **8.94%** versus the fold-trained LSTM and **6.64%** versus the four-week average. It passed API, latency and rollback checks in a clean container. The score is a qualitative assessment. The released LSTM stays in service and promotion remains **HOLD** pending independent validation. [Challenger report](reports/high_volume_forecast_challenger.md) · [Residual LSTM study](reports/lstm_successor.md)

## Architecture and capabilities

```mermaid
flowchart LR
    A[UCI workbook] --> B[Python ETL]
    B --> C[MySQL staging and normalized tables]
    B --> D[Cleaned transaction data]
    C --> E[SQL views and exports]
    D --> F[Feature engineering and training]
    E --> F
    F --> G[Versioned artifacts and reports]
    E --> H[Streamlit dashboard]
    G --> H
    G --> I[FastAPI inference]
    H --> I
```

| Layer | Implementation |
| --- | --- |
| Data engineering | Python 3.12, Pandas, MySQL, repeatable ingestion and validation |
| Analytics | Eight SQL exercises, RFM features, EDA and business dashboards |
| Machine learning | K-Means, Random Forest and baseline forecasts |
| Deep learning | LSTM sequence forecasting |
| Recommendations | Co-purchase ranking with popularity fallback |
| Serving | Streamlit, FastAPI, optional read-only MySQL MCP and RetailGPT |
| Engineering | Versioned artifacts, automated tests, Docker and GitHub Actions |

## Results at a glance

| Business metric | Value |
| --- | ---: |
| Invoice lines in the source workbook | 541,909 |
| Net sales | £9,769,872.05 |
| Purchase orders | 19,960 |
| Identified buyers | 4,338 |
| Average order value (dashboard) | £534.40 |

| Published model | Evaluation |
| --- | --- |
| LSTM | MAE 26.02; RMSE 95.85; 11.62% lower MAE than last-week baseline |
| Random Forest | MAE 28.95; RMSE 97.45 |
| Last-week baseline | MAE 29.44; RMSE 109.42 |
| K-Means | Three segments; silhouette 0.4439 |
| Co-purchase recommender | Precision@10 4.72%; Recall@10 3.93% |

Forecast scores use the same 30,171 product-weeks on the published one-week holdout. The source covers December 2010 to December 2011; the final month is partial. The dashboard estimates recorded sales rather than inventory-aware demand.

## Stock-planning case · Product 23166

Product **23166** sold **422 units** in the week starting 21 November 2011. To plan the following week, a buyer could compare the forecasts below with stock on hand and supplier lead time. The week starting **28 November** ended with **119 units sold**.

| One-week forecast | Forecast units | Absolute error |
| --- | ---: | ---: |
| LSTM | 135.77 | 16.77 |
| Four-week average | 144.00 | 25.00 |
| Random Forest | 295.13 | 176.13 |
| Last-week sales | 422.00 | 303.00 |

LSTM came closest in this example. The four-week average also responded less strongly to the spike than last-week sales. In a pilot, compare stockout days and excess stock against the current planning process. The dataset records sales and omits the inventory data needed to measure either outcome.

[Worked example in the capstone PDF, page 6](reports/capstone_walkthrough.pdf) · [Published holdout predictions](reports/lstm_test_predictions.csv)

## Engineering evidence

GitHub Actions runs smoke tests, MySQL integration, deployment rollback and model optimization. The challenger report records historical evaluation and clean-container serving checks. The release audit and the Actions page provide the underlying verification. [Release audit](reports/final_release_verification.md) · [GitHub Actions](https://github.com/mightyalok00/ecommerce-intelligence/actions)

## Walk through the application

The public [Streamlit dashboard](https://eecommerce-intelligence.streamlit.app/) rendered its executive overview successfully on 6 December 2026. It uses the saved transaction snapshot. Hosted MySQL and authenticated chat were not tested in this check.

1. Open **Executive overview** and choose France; compare monthly revenue and returns in **SQL analytics**.
2. Open **Customer segmentation** to compare RFM profiles and **Recommendations** to inspect purchase-basket suggestions.
3. Choose product `23166` in **Demand forecasting**, compare LSTM and Random Forest, then review forecast monitoring.
4. Open **RetailGPT** to ask about historical sales or model results; inspect the cited source.

### Dashboard preview

![Executive overview](reports/demo/2026-12-06-executive-overview.png)

[View the complete dashboard, API and CI screenshot gallery](reports/demo/README.md). The captures document snapshot-backed rendering on 6 December 2026, not hosted MySQL connectivity or external LLM accuracy.

## Repository map

| Directory | Responsibility |
| --- | --- |
| [`app/`](app/) and [`api/`](api/) | Dashboard, inference and service endpoints |
| [`training/`](training/) and [`notebooks/`](notebooks/) | Training, features, EDA and experiments |
| [`sql/`](sql/) and [`import/`](import/) | Database schema, analytics and legacy import assets |
| [`data/`](data/) and [`artifacts/`](artifacts/) | Datasets and published models |
| [`reports/`](reports/) and [`docs/`](docs/) | Evaluation evidence, guides and presentation |
| [`scripts/`](scripts/) and [`tests/`](tests/) | Reproduction, benchmarks and automated checks |
| [`deploy/`](deploy/) and [`mcp_server/`](mcp_server/) | Deployment and optional database integration |
| [`.github/workflows/`](.github/workflows/) | CI, MySQL and rollback checks |

## Run the dashboard locally

Install Python 3.12, then run these commands in PowerShell from the project folder.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app\app.py
```

Open [the local dashboard](http://localhost:8501/). The repository includes the transaction snapshot, reports, and model files needed for this path.

## Reproduce and extend

Start with the [repository review notebook](notebooks/13_repository_review.ipynb) for saved results and optional verification. The [notebook guide](notebooks/README.md) links to the original analytical notebooks and the documented source exports.

[Engineering guide](docs/ENGINEERING_GUIDE.md) · [SQL exercises](sql/analytics_queries.sql) · [Deployment guide](deploy/README.md) · [Submission checklist](reports/submission_checklist.md)

## Limitations and responsible use

- The dataset spans 1 December 2010 to 9 December 2011; the last month is partial. Sales do not measure unmet demand or inventory availability.
- Forecast comparisons refer to specific historical holdouts. Simpler methods outperform LSTM on some separate historical cohorts; experimental candidates are not promoted automatically.
- RFM segments are descriptive, not verified customer types. Recommendation recall is low; offline metrics do not demonstrate conversion uplift.
- Public screenshots establish snapshot-backed rendering, not hosted MySQL or external LLM accuracy. Local API benchmarks do not establish production capacity. Credentials belong in environment variables or secret settings.
- The original release evidence reports historical results. Check [current workflows](https://github.com/mightyalok00/ecommerce-intelligence/actions) for the latest revision.

Data source: Daqing Chen (2015), Online Retail, UCI Machine Learning Repository, CC BY 4.0. [Dataset DOI](https://doi.org/10.24432/C5BW33).
