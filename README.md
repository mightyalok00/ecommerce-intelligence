# Ecommerce Intelligence

An end-to-end retail analytics and machine-learning capstone for three business decisions: understanding sales and returns, planning replenishment, and recommending relevant products. The platform integrates Python ETL, MySQL analytics, customer segmentation, demand forecasting, recommendation systems, FastAPI and Streamlit using historical UCI Online Retail transactions.

[![Live dashboard](https://img.shields.io/badge/Live_Dashboard-087D73?style=for-the-badge&logo=streamlit&logoColor=white)](https://eecommerce-intelligence.streamlit.app/)
[![PowerPoint](https://img.shields.io/badge/PowerPoint-B04730?style=for-the-badge)](docs/submission/Ecommerce%20Intelligence%20_%20Business%20Capstone.pptx)
[![Capstone PDF](https://img.shields.io/badge/Capstone_PDF-315D73?style=for-the-badge)](reports/capstone_walkthrough.pdf)
[![SQL queries](https://img.shields.io/badge/SQL_Queries-1E6286?style=for-the-badge&logo=mysql&logoColor=white)](sql/analytics_queries.sql)
[![Local setup](https://img.shields.io/badge/Local_Setup-675397?style=for-the-badge)](#run-the-dashboard-locally)
[![Test results](https://img.shields.io/badge/Test_Results-34495E?style=for-the-badge&logo=githubactions&logoColor=white)](https://github.com/mightyalok00/ecommerce-intelligence/actions/workflows/smoke.yml)

**Forecast result.** The released LSTM reduced one-week mean absolute error by **11.6%**, from 29.44 to 26.02 units, versus using the previous week's sales on 30,171 historical product-weeks. See the [published holdout metrics](reports/lstm_test_metrics.csv) and the [experimental model report and verified main workflows](reports/model_optimization_closeout.md).

[Capstone walkthrough (PDF)](reports/capstone_walkthrough.pdf) · [Capstone report](reports/capstone_report.md) · [Submission checklist](reports/submission_checklist.md) · [Final verification and handoff](reports/capstone_submission_audit.md#final-handoff) · [MySQL MCP setup](mcp_server/README.md) · [Project progress](docs/PROJECT_PROGRESS.md) · [Release notes](docs/RELEASE_NOTES.md)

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

| Check | Verified 6 Dec 2026 |
| --- | --- |
| Automated tests | 139 passed |
| CI workflows | Smoke, MySQL integration and deployment rollback passed |
| Frozen model integrity | All five artifacts unchanged |
| Forecast stress scenarios | 175 valid outputs, including seven sparse-rule estimates |
| Recommendation integrity | 210 valid outputs; no duplicates or previously purchased items |
| Lexical RAG | Hit@2 87.5% on eight existing questions |

[Verification snapshot](reports/verification_snapshot.md) · [Robustness methodology](reports/independent_validation.md) · [Forecast promotion decision](reports/forecast_promotion.md)

Experimental forecast and recommendation candidates remain offline. New retail outcomes are needed for independent accuracy validation. The eight-question retrieval result is a smoke benchmark. A separate 100-question author-labelled document-retrieval benchmark reported Hit@5 of 87% and MRR@5 of 0.831167. Neither measures hosted LLM answer correctness. The [release audit](reports/final_release_verification.md) also records 540/540 successful local API requests. These are historical measured results, not hosted capacity guarantees.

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

The [engineering guide](docs/ENGINEERING_GUIDE.md) contains the complete commands for training, chronological backtesting, baseline comparison, forecast experiments, raw-workbook reproduction, MySQL setup, local FastAPI, smoke tests and experimental inference. Start with the dashboard above; use the guide for deeper engineering review.

| Resource | Purpose |
| --- | --- |
| [Reports index](reports/README.md) | Navigate the evidence and evaluation reports |
| [Engineering guide](docs/ENGINEERING_GUIDE.md) | Training, testing, deployment and reproducibility |
| [SQL exercises](sql/analytics_queries.sql) | All eight required analytical exercises |
| [Live demo outline](reports/demo_outline.md) | Presentation walkthrough |
| [Release audit](reports/final_release_verification.md) | Benchmark methodology and measured results |
| [Deployment guide](deploy/README.md) | Local and combined service configuration |

## Limitations and responsible use

- The dataset spans 1 December 2010 to 9 December 2011; the last month is partial. Sales do not measure unmet demand or inventory availability.
- Forecast comparisons refer to specific historical holdouts. Simpler methods outperform LSTM on some separate historical cohorts; experimental candidates are not promoted automatically.
- RFM segments are descriptive, not verified customer types. Recommendation recall is low; offline metrics do not demonstrate conversion uplift.
- Public screenshots establish snapshot-backed rendering, not hosted MySQL or external LLM accuracy. Local API benchmarks do not establish production capacity. Credentials belong in environment variables or secret settings.
- The original release evidence reports historical results. Check [current workflows](https://github.com/mightyalok00/ecommerce-intelligence/actions) for the latest revision.

Data source: Daqing Chen (2015), Online Retail, UCI Machine Learning Repository, CC BY 4.0. [Dataset DOI](https://doi.org/10.24432/C5BW33).
