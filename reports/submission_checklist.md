# Capstone submission checklist

| Requirement from the brief | Evidence |
| --- | --- |
| Source code and setup | [README](../README.md), [requirements](../requirements.txt), [dashboard](../app/app.py), [forecast API](../api/main.py) |
| Dataset, data dictionary, and repeatable ETL | [Dataset source](https://doi.org/10.24432/C5BW33), [data dictionary and cleaning rules](data_dictionary.md), [ingestion notebook](../notebooks/10_prepare_transactions.ipynb), [MySQL loader](../notebooks/load_data.ipynb), [empty-database verification](fresh_database_validation.txt) |
| Database design and analytical SQL | [ER diagram](database_er_diagram.md), [schema](../sql/schema.sql), [eight SQL exercises](../sql/analytics_queries.sql) |
| EDA and business findings | [EDA notebook](../notebooks/03_sales_eda.ipynb), [sales charts](sales_eda.png), [capstone results](capstone_report.md#results) |
| Trained models and evaluation | [Model artifacts](../artifacts/), [customer profiles](customer_segment_profiles.csv), [forecast comparison](lstm_test_metrics.csv), [recommendation scores](recommender_test_metrics.csv) |
| Hosted app, backup screenshots, and local run option | The [Streamlit app](https://eecommerce-intelligence.streamlit.app/) rendered on 6 December 2026; it redirected to sign-in on 5 December. Use the [local instructions](../README.md#run-the-dashboard-locally) and [demo screenshots](demo/) if access is restricted. |
| Optional MySQL MCP extension | [Setup and verification](../mcp_server/README.md), [MCP tools](../mcp_server/mysql_server.py), [FastAPI connection](../api/mysql_reports.py) |
| Final report | [Capstone walkthrough (PDF)](capstone_walkthrough.pdf) covers the brief, all eight SQL questions, model results, and the live demo. [Detailed report](capstone_report.md) covers methods, architecture, limitations, and privacy. |
| Supplementary commercial impact evidence | [Business impact and ROI (PDF)](business_impact_and_roi.pdf); scenario-based estimates and a business pilot plan, not a required brief item or measured customer outcomes. |
| Short live demonstration | Presentation pending. [Demo outline](demo_outline.md) and [PowerPoint](../docs/submission/Ecommerce%20Intelligence%20_%20Business%20Capstone.pptx). Present one SQL query, one Random Forest prediction, and one LSTM forecast live. |

## Verification and final handoff

| Evidence | Status and scope |
| --- | --- |
| Full-workbook reproduction | [Documented audit](capstone_submission_audit.md); fresh database and notebook replay were recorded on 4 December. |
| Automated CI | All four workflows passed on the [documentation and forecast-release reconciliation revision](https://github.com/mightyalok00/ecommerce-intelligence/commit/3e10d9a6f551800b039305337da03c4a64b56480). See [current workflow history](https://github.com/mightyalok00/ecommerce-intelligence/actions). |
| Experimental forecast | [High-volume challenger](high_volume_forecast_challenger.md) earned a qualitative 80/100 pilot-readiness assessment. Production promotion remains HOLD. |
| Release benchmarks | [Release audit](final_release_verification.md): 139 tests, 540/540 local forecast requests, five unchanged artifact hashes, 87% Hit@5 on 100 author-labelled retrieval questions. |
| Application evidence | [Eleven captures](demo/README.md), including seven navigation pages, forecast comparison, RetailGPT, CI and local Swagger. Hosted MySQL and external LLM answers are not established. |
| Presentation | [PowerPoint](../docs/submission/Ecommerce%20Intelligence%20_%20Business%20Capstone.pptx); includes the experimental forecast assessment. |

Before assessment, verify access from the reviewer's session, keep the local dashboard and screenshots available, present the required SQL query and model forecasts, and submit through the course channel. No additional model is required by the brief. See the [reports index](README.md) for supporting evidence.

## Final submission freeze

- Stable model and evaluation reference: [`3e10d9a`](https://github.com/mightyalok00/ecommerce-intelligence/commit/3e10d9a6f551800b039305337da03c4a64b56480), with all four workflows successful.
- All 22 notebooks received documentation updates without changing their original executable cells or outputs. The source notebook generator was subsequently updated to retain setup and verification notes; regeneration passed on the [verified generator revision](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47827664495). The [stable v1.0.0 release](https://github.com/mightyalok00/ecommerce-intelligence/releases/tag/v1.0.0) remains unchanged; the business report is supplementary documentation on main.
- Do not retrain or promote experimental models solely for submission. The released one-week LSTM MAE is 26.020545 versus 29.442677 for persistence (11.62% lower).
- Keep the final presentation, walkthrough PDF, reports and demo screenshots available offline. Actual submission and live presentation remain the student's responsibility.

## Final enterprise CI evidence — 8 December 2026

Revision [8629f22](https://github.com/mightyalok00/ecommerce-intelligence/commit/8629f228e52798fe018e29c9736cc816c22ca121) passed [security closeout #5](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48043706643) (6/6 jobs) and [Capstone CI #170](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48043706529) (11/11 jobs). All four deployment image scans passed, including the patched Prometheus and Alertmanager builds. The monitored alert delivery rehearsal, short and intermediate load checks, model artifact integrity, regression suite and deployment rollback passed. The 29-slide presentation rendered successfully after temporary package normalization; a visual overview review identified a title/subtitle spacing issue on slide 24. The original PPTX and walkthrough PDF still require final compatibility/layout verification before submission. [Rendered presentation artifact](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48043706643/artifacts/16159808659). These results describe the tested revision and controlled CI fixtures, not production certification. No model retraining or promotion occurred. Earlier pending statements describe historical iterations, superseded where explicitly verified here.
