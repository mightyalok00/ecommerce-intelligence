# Capstone submission checklist

| Requirement from the brief | Evidence |
| --- | --- |
| Source code and setup | [README](../README.md), [requirements](../requirements.txt), [dashboard](../app/app.py), [forecast API](../api/main.py) |
| Dataset, data dictionary, and repeatable ETL | [Dataset source](https://doi.org/10.24432/C5BW33), [data dictionary and cleaning rules](data_dictionary.md), [ingestion notebook](../notebooks/10_prepare_transactions.ipynb), [MySQL loader](../notebooks/load_data.ipynb), [empty-database verification](fresh_database_validation.txt) |
| Database design and analytical SQL | [ER diagram](database_er_diagram.md), [schema](../sql/schema.sql), [eight SQL exercises](../sql/analytics_queries.sql) |
| EDA and business findings | [EDA notebook](../notebooks/03_sales_eda.ipynb), [sales charts](sales_eda.png), [capstone results](capstone_report.md#results) |
| Trained models and evaluation | [Model artifacts](../artifacts/), [customer profiles](customer_segment_profiles.csv), [forecast comparison](lstm_test_metrics.csv), [recommendation scores](recommender_test_metrics.csv) |
| Hosted app, backup screenshots, and local run option | The [hosted Streamlit app](https://eecommerce-intelligence.streamlit.app/) serves the saved transaction snapshot and runs forecasts in Streamlit. See the [11 December hosted screenshots](demo/README.md#hosted-dashboard-and-ci-evidence) and [local setup](../README.md#run-the-dashboard-locally) for a backup. |
| Optional MySQL MCP extension | [Setup and verification](../mcp_server/README.md), [MCP tools](../mcp_server/mysql_server.py), [FastAPI connection](../api/mysql_reports.py) |
| Final report | [Capstone walkthrough (PDF)](capstone_walkthrough.pdf) covers the eight SQL questions, model results, and demo. [Page 10](capstone_walkthrough.pdf#page=10) shows the hosted overview and passing CI. The [detailed report](capstone_report.md) covers methods, architecture, limitations, and privacy. |
| Supplementary commercial impact evidence | [Business impact and ROI (PDF)](business_impact_and_roi.pdf); scenario-based estimates, with a [dashboard pilot example on page 8](business_impact_and_roi.pdf#page=8). The report records planning assumptions. |
| Short live demonstration | Presentation pending. [Demo outline](demo_outline.md) and [PowerPoint](../docs/submission/Ecommerce%20Intelligence%20_%20Business%20Capstone.pptx). Present one SQL query, one Random Forest prediction, and one LSTM forecast live. Optional backup: [FastAPI and MySQL walkthrough](demo/ecommerce-fastapi-demo.mp4) (49-second captioned video using verified local results). |

## Verification and final handoff

| Evidence | Status and scope |
| --- | --- |
| Full-workbook reproduction | [Documented audit](capstone_submission_audit.md); fresh database and notebook replay were recorded on 4 December. |
| Automated CI | Main revision [28299e9](https://github.com/mightyalok00/ecommerce-intelligence/commit/28299e9d44ab9455b95a9965afb273136bbf1ff5) passed [acceptance CI](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48790203941) (11/11 jobs) and [security and document checks](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48790203891) (6/6 jobs). |
| Experimental forecast | [High-volume challenger](high_volume_forecast_challenger.md) earned a qualitative 80/100 pilot-readiness assessment. Production promotion remains HOLD. |
| Release benchmarks | [Release audit](final_release_verification.md): 139 tests, 540/540 local forecast requests, five unchanged artifact hashes, 87% Hit@5 on 100 author-labelled retrieval questions. |
| Application evidence | The [11 December screenshot gallery](demo/README.md#hosted-dashboard-and-ci-evidence) contains seven hosted dashboard views and two passing CI captures. The CI screenshots show revision [bdca409](https://github.com/mightyalok00/ecommerce-intelligence/commit/bdca409cfa508389b4c67848e2be8b7060fa7950). |
| Presentation | [PowerPoint](../docs/submission/Ecommerce%20Intelligence%20_%20Business%20Capstone.pptx); includes the experimental forecast assessment. |

Before assessment, verify access from the reviewer's session, keep the local dashboard and screenshots available, present the required SQL query and model forecasts, and submit through the course channel. No additional model is required by the brief. See the [reports index](README.md) for supporting evidence.

## Final submission freeze

- Stable model and evaluation reference: [`3e10d9a`](https://github.com/mightyalok00/ecommerce-intelligence/commit/3e10d9a6f551800b039305337da03c4a64b56480), with all four workflows successful.
- All 22 notebooks received documentation updates without changing their original executable cells or outputs. The source notebook generator was subsequently updated to retain setup and verification notes; regeneration passed on the [verified generator revision](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47827664495). The [stable v1.0.0 release](https://github.com/mightyalok00/ecommerce-intelligence/releases/tag/v1.0.0) remains unchanged; the business report is supplementary documentation on main.
- Do not retrain or promote experimental models solely for submission. The released one-week LSTM MAE is 26.020545 versus 29.442677 for persistence (11.62% lower).
- Keep the final presentation, walkthrough PDF, reports and demo screenshots available offline. Actual submission and live presentation remain the student's responsibility.

## Final enterprise CI evidence — 8 December 2026

Merged main revision [c47c7fd](https://github.com/mightyalok00/ecommerce-intelligence/commit/c47c7fd2d7d11db4c3f3701356c2dcfb79520a19) passed [Capstone CI](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48067861300) (11/11 jobs), [security closeout](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48067861308) (6/6), and [optimization experiments](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48067861319) (5/5). The 60-second and 300-second runs returned 4,340 and 37,700 valid forecasts at 100% success with P95 latency of 162.95 ms and 89.89 ms. The separate [30-minute run](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48020858945) on fbd4b6f returned 193,280 valid forecasts at 100% success and 104.67 ms P95. All runs used a controlled one-week LSTM request. The frozen artifacts are byte-identical to v1.0.0.

The corrected native PPTX opened and exported all 29 slides in PowerPoint 2024. Both PDF reports include an enterprise acceptance supplement with links to the tested revisions and runs.

## Latest verified main snapshot — 8 December 2026

Revision [ba166a4](https://github.com/mightyalok00/ecommerce-intelligence/commit/ba166a447555e3c301a89a297f684abe1306c3b4) passed [enterprise acceptance](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48105476544) (11/11 jobs) and [security and document closeout](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48105476804) (6/6 jobs). The smoke log records 148 passing unit tests in 25.402 seconds. The 60-second controlled forecast load test returned 4,440 valid requests (100% success; P95 166.95 ms); the 300-second test returned 28,100 valid requests (100% success; P95 123.44 ms). These are revision-specific CI fixture results, not hosted capacity. The earlier 30-minute benchmark remains a separate historical run. All five frozen model artifacts passed parity against v1.0.0. The repository contains 22 notebooks. CI rendered the 29-slide PPTX and validated the 10-page walkthrough and 8-page business impact PDF. Published model accuracy metrics remain unchanged; experimental results are not deployed-model scores. [v1.1.0](https://github.com/mightyalok00/ecommerce-intelligence/releases/tag/v1.1.0) is published at revision 870ac60; this subsequent main snapshot includes the dashboard and documentation refresh. [v1.0.0](https://github.com/mightyalok00/ecommerce-intelligence/releases/tag/v1.0.0) remains preserved. Hosted interactive functionality remains independently unverified.
