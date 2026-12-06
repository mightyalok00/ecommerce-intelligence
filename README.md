# Ecommerce Intelligence

An end-to-end retail analytics and machine-learning capstone for three business decisions: understanding sales and returns, planning replenishment, and recommending relevant products. The platform integrates Python ETL, MySQL analytics, customer segmentation, demand forecasting, recommendation systems, FastAPI and Streamlit using historical UCI Online Retail transactions.

[![Live dashboard](https://img.shields.io/badge/Live_Dashboard-087D73?style=for-the-badge&logo=streamlit&logoColor=white)](https://eecommerce-intelligence.streamlit.app/)
[![PowerPoint](https://img.shields.io/badge/PowerPoint-B04730?style=for-the-badge)](docs/submission/Ecommerce%20Intelligence%20_%20Business%20Capstone.pptx)
[![Capstone PDF](https://img.shields.io/badge/Capstone_PDF-315D73?style=for-the-badge)](reports/capstone_walkthrough.pdf)
[![SQL queries](https://img.shields.io/badge/SQL_Queries-1E6286?style=for-the-badge&logo=mysql&logoColor=white)](sql/analytics_queries.sql)
[![Local setup](https://img.shields.io/badge/Local_Setup-675397?style=for-the-badge)](#run-the-dashboard-locally)
[![Test results](https://img.shields.io/badge/Test_Results-34495E?style=for-the-badge&logo=githubactions&logoColor=white)](https://github.com/mightyalok00/ecommerce-intelligence/actions/workflows/smoke.yml)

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

### Dashboard gallery

On 6 December 2026, the public dashboard rendered all seven navigation pages, including MySQL reports, plus the eight-week forecast and RetailGPT dialog. Captures show the snapshot-backed UI; they do not establish a live database connection or external LLM answer accuracy. No provider request was sent. GitHub Actions and locally rendered Swagger captures are also available. No public standalone API URL is verified.

| **Executive overview** | **Customer segmentation** |
| --- | --- |
| ![Executive overview](reports/demo/2026-12-06-executive-overview.png) | ![Customer segmentation](reports/demo/2026-12-06-segments.png) |

| **SQL analytics** | **Product recommendations** |
| --- | --- |
| ![SQL analytics](reports/demo/2026-12-06-sql.png) | ![Product recommendations](reports/demo/2026-12-06-recommendations.png) |

| **Demand forecasting** | **Model monitoring** |
| --- | --- |
| ![Demand forecasting](reports/demo/2026-12-06-forecast.png) | ![Model monitoring](reports/demo/2026-12-06-monitoring.png) |

| **MySQL reports** | **Eight-week forecast comparison** |
| --- | --- |
| ![MySQL reports](reports/demo/2026-12-06-mysql.png) | ![Eight-week forecast comparison](reports/demo/2026-12-06-comparison.png) |

| **RetailGPT interface** |  |
| --- | --- |
| ![RetailGPT interface](reports/demo/2026-12-06-retailgpt.png) |  |

### Continuous integration

![GitHub Actions workflow history captured 6 December 2026](reports/demo/2026-12-06-actions.png)

The capture shows three successful workflows for `fc0401a` and the next revision running at capture time. [Live workflow status](https://github.com/mightyalok00/ecommerce-intelligence/actions).

### FastAPI documentation

![Swagger UI generated by the repository's FastAPI application](reports/demo/2026-12-06-swagger.png)

Swagger was rendered from the exact API source at `0def90a` in an isolated local service with the repository-pinned FastAPI, Uvicorn, MCP and httpx versions. `/health` returned `{"status":"ok"}`; OpenAPI exposed `/chat`, `/health`, `/ready`, `/metrics`, `/predict` and `/reports/{report}`. This documentation-only run did not load trained artifacts or execute prediction, chat or database requests. It is not a hosted API availability check.

[Capture index](reports/demo/README.md)

## Project map

| Area | Start here |
| --- | --- |
| Data preparation and SQL | [Load the workbook](notebooks/10_prepare_transactions.ipynb) · [MySQL schema](sql/schema.sql) · [Eight SQL exercises](sql/analytics_queries.sql) |
| Model training and evaluation | [Customer segmentation](notebooks/06_customer_segmentation.ipynb) · [Random Forest](notebooks/07_demand_forecast.ipynb) · [LSTM](notebooks/08_lstm_forecast.ipynb) · [Recommendations](notebooks/09_product_recommender.ipynb) |
| Application and API | [Streamlit](app/app.py) · [FastAPI](api/main.py) · [MySQL MCP](mcp_server/README.md) |
| Architecture and verification | [Architecture diagram](reports/capstone_report.md#system-architecture) · [Fresh-clone results](reports/capstone_submission_audit.md) · [Demo notes](reports/demo_outline.md) |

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
