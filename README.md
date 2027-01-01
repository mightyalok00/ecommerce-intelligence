# Ecommerce Intelligence

[Model registry, batch inference, drift checks and rollback guide](docs/lifecycle.md)

[MLflow experiment tracking and weekly forecast monitoring](docs/forecast-quality.md) | Three methods compared across 30,171 historical product-weeks.

[**Retail forecasting demo**](https://mightyalok00.github.io/alok--ai--portfolio/retail.html) · [Full Streamlit dashboard](https://eecommerce-intelligence.streamlit.app/)

Compare three forecasting methods across 30,171 held-out product weeks. The browser demo runs locally without signing in. If Streamlit is asleep, choose the browser demo or use the wake button on Streamlit.

See where sales come from, decide which products to review for replenishment, and find customers and products for targeted campaigns. The project turns **541,909 UCI Online Retail invoice lines** into a Streamlit dashboard, MySQL reports, weekly forecasts, customer segments, and basket recommendations.

## Start here

| To review | Open |
| --- | --- |
| See the project in action | [![Launch dashboard](https://img.shields.io/badge/Launch%20dashboard-147D64?style=for-the-badge&logo=streamlit&logoColor=white)](https://eecommerce-intelligence.streamlit.app/) · [![Watch 49-second demo](https://img.shields.io/badge/Watch%2049--second%20demo-2463A6?style=for-the-badge&logo=fastapi&logoColor=white)](reports/demo/ecommerce-fastapi-demo.mp4) · [Dashboard screenshots](reports/demo/README.md#hosted-dashboard-and-ci-evidence) |
| Review the submission | [![PowerPoint](https://img.shields.io/badge/PowerPoint-A63E2D?style=for-the-badge)](docs/submission/Ecommerce%20Intelligence%20_%20Business%20Capstone.pptx) · [![Walkthrough PDF](https://img.shields.io/badge/Walkthrough%20PDF-9C3E3E?style=for-the-badge)](reports/capstone_walkthrough.pdf) · [![Business impact PDF](https://img.shields.io/badge/Business%20impact%20PDF-167068?style=for-the-badge)](reports/business_impact_and_roi.pdf) · [![Submission checklist](https://img.shields.io/badge/Submission%20checklist-415A77?style=for-the-badge)](reports/submission_checklist.md) |
| Check the methods and results | [Technical report](reports/capstone_report.md) · [![Jupyter notebooks](https://img.shields.io/badge/Jupyter%20notebooks-B44D17?style=for-the-badge&logo=jupyter&logoColor=white)](notebooks/README.md) · [Evaluation reports](reports/README.md) |
| Reproduce the demo | [Run the dashboard locally](#run-the-dashboard-locally) · [Live demo outline](reports/demo_outline.md) · [Start FastAPI](docs/ENGINEERING_GUIDE.md#run-fastapi-locally) · [Set up MySQL](mcp_server/README.md) |
| Check engineering evidence | [Passing acceptance CI (11/11)](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48951347163) · [Passing security and document CI (6/6)](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48951347142) · [Release v1.1.0](https://github.com/mightyalok00/ecommerce-intelligence/releases/tag/v1.1.0) |

## What the project found

| Area | Result | Evidence |
| --- | --- | --- |
| Sales analytics | **£9.77M net sales**, 19,960 purchase orders, and 4,338 identified buyers from 541,909 source lines | [Technical report](reports/capstone_report.md#results) |
| Released forecast | One-week LSTM MAE of **26.02 units**, an **11.62%** reduction versus last-week sales across 30,171 held-out product-weeks | [Published holdout](reports/lstm_test_metrics.csv) |
| Customer segmentation | Three RFM-based groups with a silhouette score of **0.4439** | [Segment profiles](reports/customer_segment_profiles.csv) |
| Recommendations | Co-purchase Precision@10 of **4.72%** and Recall@10 of **3.93%** across 1,523 historical buyers | [Held-out results](reports/recommender_test_metrics.csv) |
| RetailGPT | The released lexical ranker retrieved the expected source in its top five results on **87 of 100** author-labelled questions | [Retrieval audit](reports/final_release_verification.md#100-question-document-retrieval) |

On the same one-week holdout, average absolute error was **26.02 units for LSTM**, **28.95 for Random Forest**, and **29.44 for using last week's sales**. [Forecast comparison](reports/lstm_test_metrics.csv)

A replenishment example puts the forecast errors in context. Product 23166 sold **422 units** one week and **119** the next. The released LSTM forecast **136 units** for the second week, compared with **144** from the four-week average. [Worked example](reports/capstone_walkthrough.pdf#page=6)

## Try the demo

[![Hosted executive overview](reports/demo/2026-12-11-overview.jpg)](reports/demo/README.md#hosted-dashboard-and-ci-evidence)

The hosted dashboard uses the historical snapshot and may ask you to sign in to Streamlit. Start with **Executive overview** for sales and orders, then open **Demand forecasting** to choose a product and model. For the local evaluation, run a monthly MySQL sales query and call FastAPI for one-week Random Forest and LSTM forecasts. [Local demo outline](reports/demo_outline.md) · [FastAPI setup](docs/ENGINEERING_GUIDE.md#run-fastapi-locally) · [Dashboard and CI screenshots](reports/demo/README.md#hosted-dashboard-and-ci-evidence)

## Business impact and ROI

The table maps each feature to a retail decision. The time and ROI estimates below use an illustrative staffing scenario.

| Business function | Platform capability | Potential business value |
| --- | --- | --- |
| Sales and finance | Dashboard and SQL reporting | Faster recurring reports and consistent KPI definitions |
| Inventory and buying | Random Forest and LSTM forecasts | Prioritize replenishment reviews and reduce manual forecast preparation |
| CRM and marketing | RFM customer segmentation | Target campaigns using observed purchasing behaviour |
| Merchandising | Co-purchase recommendations | Identify candidate bundles and cross-sell opportunities |
| Analyst support | RetailGPT evidence retrieval | Find relevant documented information faster |
| IT and operations | FastAPI, versioned artifacts and CI | Repeatable service checks and integration with internal tools |

### Illustrative productivity scenario

| Recurring task | Manual hours/week | Assisted hours/week | Hours saved/week |
| --- | ---: | ---: | ---: |
| Sales reporting | 4 | 1 | 3 |
| Forecast preparation | 5 | 1.5 | 3.5 |
| Customer analysis | 3 | 1 | 2 |
| Product and basket review | 2 | 0.5 | 1.5 |
| Routine evidence lookup | 3 | 1 | 2 |
| **Total** | **17** | **5** | **12** |

At 52 operating weeks, this scenario represents **624 hours saved annually**, a **70.6% reduction** in analytical workload, or the equivalent of **78 eight-hour working days**. Assisted hours include human review.

### Illustrative first-year economics

| Metric | Base case |
| --- | ---: |
| Annual staff-time value (624 hours × INR 500/hour) | INR 312,000 |
| Assumed one-time setup and integration | INR 60,000 |
| Assumed annual hosting, support and maintenance | INR 36,000 |
| Net first-year value | INR 216,000 |
| First-year ROI (net value / total cost) | 225% |

**Measured technical evidence:** the released one-week LSTM reduced historical MAE by 11.62% versus the persistence baseline. This is a forecasting result, not a measured reduction in inventory costs or stockouts.

**Business validation:** track actual analyst hours, forecast error, stockout days, excess inventory and recommendation conversion in a controlled pilot. All productivity and financial figures above are planning assumptions, not measured customer outcomes, guaranteed returns or guaranteed cash savings.

[Read the full Business Impact & ROI report — PDF](reports/business_impact_and_roi.pdf)

## Forecast experiments and release status

| Candidate | Historical result | Evidence |
| --- | --- | --- |
| High-volume rule | **21.38 MAE / 79.36 RMSE** at one week. MAE fell **8.94%** versus the fold-trained LSTM and **6.64%** versus the four-week average. | [Evaluation and serving checks](reports/high_volume_forecast_challenger.md) |
| Residual LSTM | **20.82 MAE / 79.63 RMSE** at one week. MAE fell **11.34%** versus the fold-trained LSTM. | [Evaluation and serving checks](reports/lstm_successor.md) |

Each study scored **86,597 matched historical product-weeks** at one week. Both candidates passed clean-container API, latency, and rollback checks. The qualitative pilot-readiness assessments are **80/100** for the high-volume rule and **75/100** for the residual LSTM. The published dashboard still uses the released LSTM. Candidate promotion remains **HOLD** pending accuracy validation on newly observed sales. [Promotion gates](reports/forecast_promotion.md) · [Prospective pilot workflow](reports/prospective_forecast_pilot.md)

## How it works

```mermaid
flowchart LR
    A[UCI workbook] --> B[Python ingestion]
    B --> C[MySQL reporting views]
    B --> D[Cleaned product histories]
    D --> E[Model training and evaluation]
    E --> F[Versioned artifacts]
    C --> G[Streamlit dashboard]
    F --> G
    F --> H[FastAPI forecast service]
```

The default dashboard uses the saved data snapshot. A configured MySQL connection supplies reporting views through the read-only MCP integration. Forecasting can run directly in Streamlit or through FastAPI. [MySQL setup](mcp_server/README.md) · [Deployment guide](deploy/README.md)

The dashboard on `main` adds date presets, previous-period or prior-year comparisons, and shared country and stock-code filters for Executive overview and SQL analytics. Open **Sales filters** in the sidebar and use **Reset filters** to return to the full dataset. SQL analytics also supports product-name search, buyer type, and a gross sales, returns, or net sales view.

The hosted overview captured on 11 December 2026 shows **£9,769,872.05** net sales, **19,960** purchase orders, and **4,338** identified buyers for the full historical dataset. The hosted forecast uses the saved model in Streamlit.

## Database EER diagram

```mermaid
erDiagram
    customers |o--o{ orders : places
    orders ||--o{ order_items : contains
    products ||--o{ order_items : identifies
    customers |o--o{ model_predictions : targets
    products |o--o{ model_predictions : targets

    customers {
        varchar customer_id PK
        varchar country
        date first_seen_date
        date last_seen_date
    }
    products {
        varchar stock_code PK
        text description
        boolean is_merchandise
    }
    orders {
        varchar invoice_no PK
        datetime invoice_datetime
        varchar customer_id FK
        varchar country
        boolean is_cancellation
    }
    order_items {
        bigint order_item_id PK
        bigint source_staging_id UK
        varchar invoice_no FK
        varchar stock_code FK
        int quantity
        decimal unit_price
    }
    model_predictions {
        bigint prediction_id PK
        varchar customer_id FK
        varchar stock_code FK
        varchar model_name
        varchar model_version
        json prediction
        decimal score
        timestamp created_at
    }
```

Orders can have an unknown customer. Each order item identifies a product and traces back to a unique staging row. A stored prediction can reference a customer, a product, or both.

[MySQL Workbench EER model](reports/ecommerce_intelligence.mwb) · [SQL schema](sql/schema.sql) · [Relationship notes](reports/database_er_diagram.md)

## Run the dashboard locally

From the repository root in PowerShell with Python 3.12:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app/app.py
```

Open [the dashboard](http://localhost:8501/). The snapshot and published models are included in the repository. The [engineering guide](docs/ENGINEERING_GUIDE.md) covers full-workbook reproduction, MySQL, API serving, training, and the unit suite.

| Explore | Where to start |
| --- | --- |
| Results and reproducibility | [Repository review notebook](notebooks/13_repository_review.ipynb), [analytical and source notebooks](notebooks/README.md) |
| Code and data | [Application](app/), [API](api/), [training](training/), [SQL](sql/), [release artifacts](artifacts/) |
| Engineering verification | [Release audit](reports/final_release_verification.md), [GitHub Actions](https://github.com/mightyalok00/ecommerce-intelligence/actions) |
| Project materials | [Walkthrough PDF](reports/capstone_walkthrough.pdf), [PowerPoint](docs/submission/Ecommerce%20Intelligence%20_%20Business%20Capstone.pptx), [submission checklist](reports/submission_checklist.md) |

## Evidence limits

The source covers **1 December 2010 to 9 December 2011**, including a partial final month. Recorded sales omit unmet demand and inventory availability. Recommendation metrics describe historical ranking, and RetailGPT's retrieval metric measures source selection. The release audit covers local service checks, and the public dashboard captures document snapshot-backed rendering.

Data source: Daqing Chen, *Online Retail*, UCI Machine Learning Repository, CC BY 4.0. [Dataset DOI](https://doi.org/10.24432/C5BW33).

## Engineering verification history

<details>
<summary>View earlier CI runs, deployment rehearsals, and load-test results</summary>

## Enterprise acceptance candidate

The enterprise branch adds a non-root multi-stage runtime, unified CI, encrypted fixture backup and private ingress rehearsal. See the [enterprise readiness guide](docs/ENTERPRISE_READINESS.md) and [release acceptance checklist](reports/enterprise_release_acceptance.md). These describe controlled pilot evidence, not a production deployment. The stable v1.0.0 release remains unchanged.

## Verified enterprise pilot evidence — 8 December 2026

Validated code revision [fbd4b6f](https://github.com/mightyalok00/ecommerce-intelligence/commit/fbd4b6f2b3fcf91e3f305336faee7fd388ba1b34). The unified CI passed 11/11 jobs and 148 unit tests; the dedicated endurance workflow passed both jobs. The separate validation-branch smoke run passed three jobs and skipped eight branch-specific jobs.

| Continuous workload | Valid requests | Success rate | Requests/s | P50 (ms) | P95 (ms) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 60 seconds | 5,640 | 100% | 93.85 | 98.49 | 124.62 |
| 300 seconds | 27,560 | 100% | 91.82 | 99.32 | 125.36 |
| 1,800 seconds | 193,280 | 100% | 107.37 | 85.93 | 104.67 |

Total: **226,480 successful requests**, no failed responses. Each run used ten concurrent workers and the same one-week LSTM product fixture on GitHub-hosted runners. These are independent runs, not evidence of improved model accuracy or capacity across every endpoint. The full benchmark passed the 99.5% success and 500 ms P95 thresholds.

[Unified CI](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48020853970) · [Continuous endurance](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48020858945) · [Validation-branch smoke](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48020858815)

The forecast runtime passed strict HIGH/CRITICAL Trivy checks. Private ingress authorization and port isolation, encrypted fixture backup and retention, deployment rollback, persistent metrics and simulated outage webhook delivery passed. The five tracked model artifact blob identifiers match v1.0.0; all 22 notebooks remain present. No real production deployment or prospective accuracy claim is made.

## Final enterprise CI evidence — 8 December 2026

Merged main revision [c47c7fd](https://github.com/mightyalok00/ecommerce-intelligence/commit/c47c7fd2d7d11db4c3f3701356c2dcfb79520a19) passed [Capstone CI](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48067861300) (11/11 jobs), [security closeout](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48067861308) (6/6), and [optimization experiments](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48067861319) (5/5). The 60-second and 300-second runs returned 4,340 and 37,700 valid forecasts at 100% success with P95 latency of 162.95 ms and 89.89 ms. The separate [30-minute run](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48020858945) on fbd4b6f returned 193,280 valid forecasts at 100% success and 104.67 ms P95. All runs used a controlled one-week LSTM request. The frozen artifacts are byte-identical to v1.0.0.

The corrected native PPTX opened and exported all 29 slides in PowerPoint 2024. Both PDF reports include an enterprise acceptance supplement with links to the tested revisions and runs.

## Verified main snapshot — 8 December 2026

Revision [ba166a4](https://github.com/mightyalok00/ecommerce-intelligence/commit/ba166a447555e3c301a89a297f684abe1306c3b4) passed [enterprise acceptance](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48105476544) (11/11 jobs) and [security and document closeout](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48105476804) (6/6 jobs). The smoke log records 148 passing unit tests in 25.402 seconds. The 60-second controlled forecast load test returned 4,440 valid requests (100% success; P95 166.95 ms); the 300-second test returned 28,100 valid requests (100% success; P95 123.44 ms). These are revision-specific CI fixture results, not hosted capacity. The earlier 30-minute benchmark remains a separate historical run. All five frozen model artifacts passed parity against v1.0.0. The repository contains 22 notebooks. CI rendered the 29-slide PPTX and validated the 10-page walkthrough and 8-page business impact PDF. Published model accuracy metrics remain unchanged; experimental results are not deployed-model scores. [v1.1.0](https://github.com/mightyalok00/ecommerce-intelligence/releases/tag/v1.1.0) is published at revision 870ac60; this subsequent main snapshot includes the dashboard and documentation refresh. [v1.0.0](https://github.com/mightyalok00/ecommerce-intelligence/releases/tag/v1.0.0) remains preserved. Hosted interactive functionality remains independently unverified.

## Post-merge acceptance — 9 December 2026

Revision [0154bdf](https://github.com/mightyalok00/ecommerce-intelligence/commit/0154bdfff44b1ebd5fa4712fccfd9fb399623cdc), following PR #6, passed [Capstone CI #195](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48241153330) (11/11 jobs) and [security closeout #21](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48241153287) (6/6 jobs), including model parity, document rendering and the 300-second fixture load test. Earlier request counts, latency and test counts remain attached to their original revisions; no new numerical measurements are asserted here. The tracked outputs of all 22 notebooks are cleared. The [source notebook audit](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48279062497/job/148221054343) executed the source generator and seven source exports. The other 14 notebooks passed in isolated checkouts on 11 December, including staging and normalization in a disposable MySQL 8.4 database. The audit extracted text from all 18 PDF pages. A hosted smoke test verified the France sales filter, local forecast generation, and a RetailGPT answer from saved sales evidence. The hosted MySQL page requires an MCP connection, and the forecast used Streamlit because FastAPI was unavailable. The 11 December captures were checked against the historical sales totals, segment profiles, recommendation fixture, and published forecast holdout. Slide 6 reports the two-week historical LSTM RMSE as 101.15, rounded from 101.152 in the multi-objective report. Published model artifacts and metrics are unchanged.


## Verified main snapshot — 11 December 2026

Revision [bdca409](https://github.com/mightyalok00/ecommerce-intelligence/commit/bdca409cfa508389b4c67848e2be8b7060fa7950) passed all **17 jobs** across [Capstone CI #216](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48776759448) (11/11) and [security and document closeout #31](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48776759380) (6/6). Both captures show the GitHub Actions results for that revision. The dashboard captures use saved historical data.

</details>


### HTTP request tracing

Pass a single X-Request-ID (1–64 letters, digits, dots, underscores or hyphens) or let the service generate one. Treat caller IDs as untrusted correlation labels. Server-Timing reports milliseconds to response headers, excluding streaming and transport. Unhandled errors outside the middleware are excluded. Run `python -m pytest tests/test_tracing.py` for isolated ASGI tests including 100 in-process requests with eight workers. This does not benchmark model inference.
