# Capstone submission checklist

| Requirement from the brief | Evidence |
| --- | --- |
| Source code and setup | [README](../README.md), [requirements](../requirements.txt), [dashboard](../app/app.py), [forecast API](../api/main.py) |
| Dataset, data dictionary, and repeatable ETL | [Dataset source](https://doi.org/10.24432/C5BW33), [data dictionary and cleaning rules](data_dictionary.md), [ingestion notebook](../notebooks/10_prepare_transactions.ipynb), [MySQL loader](../notebooks/load_data.ipynb), [empty-database verification](fresh_database_validation.txt) |
| Database design and analytical SQL | [ER diagram](database_er_diagram.md), [schema](../sql/schema.sql), [eight SQL exercises](../sql/analytics_queries.sql) |
| EDA and business findings | [EDA notebook](../notebooks/03_sales_eda.ipynb), [sales charts](sales_eda.png), [capstone results](capstone_report.md#results) |
| Trained models and evaluation | [Model artifacts](../artifacts/), [customer profiles](customer_segment_profiles.csv), [forecast comparison](lstm_test_metrics.csv), [recommendation scores](recommender_test_metrics.csv) |
| Hosted app, backup screenshots, and local run option | The [Streamlit app](https://eecommerce-intelligence.streamlit.app/) redirected to sign-in on 5 December 2026. Use the [local instructions](../README.md#run-the-dashboard-locally) and [demo screenshots](demo/) for review. |
| Optional MySQL MCP extension | [Setup and verification](../mcp_server/README.md), [MCP tools](../mcp_server/mysql_server.py), [FastAPI connection](../api/mysql_reports.py) |
| Final report | [Capstone walkthrough (PDF)](capstone_walkthrough.pdf) covers the brief, all eight SQL questions, model results, and the live demo. [Detailed report](capstone_report.md) covers methods, architecture, limitations, and privacy. |
| Short live demonstration | Presentation pending. [Demo outline](demo_outline.md) and [PowerPoint](../docs/submission/Ecommerce%20Intelligence%20_%20Business%20Capstone.pptx). Present one SQL query, one Random Forest prediction, and one LSTM forecast live. |

## Current dashboard evidence

[Live executive overview capture, 6 December 2026](demo/2026-12-06-executive-overview.png). The executive overview was captured from the public Streamlit application on 6 December 2026 (1600 × 1000 requested viewport). The remaining dashboard views were subsequently captured; see the current capture index. See the [verification snapshot](verification_snapshot.md) for benchmark provenance and outstanding checks.


## Dashboard capture update — 6 December 2026

On 6 December 2026, the public dashboard rendered all seven navigation pages, including MySQL reports, plus the eight-week forecast and RetailGPT dialog. Captures show the snapshot-backed UI; they do not establish a live database connection or external LLM answer accuracy. No provider request was sent. GitHub Actions and locally rendered Swagger captures are also available. No public standalone API URL is verified.

[Current screenshot index](demo/README.md). The previous revision `fc0401a` passed all three CI workflows: [smoke](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47631664888), [MySQL](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47631664881), [rollback](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47631664887).


GitHub Actions workflow history was captured on 6 December: [CI screenshot](demo/2026-12-06-actions.png). It records the prior successful revision and the next running revision, not a later CI result.


## FastAPI documentation capture

Swagger was rendered from the exact API source at `0def90a` in an isolated local service with the repository-pinned FastAPI, Uvicorn, MCP and httpx versions. `/health` returned `{"status":"ok"}`; OpenAPI exposed `/chat`, `/health`, `/ready`, `/metrics`, `/predict` and `/reports/{report}`. This documentation-only run did not load trained artifacts or execute prediction, chat or database requests. It is not a hosted API availability check.

[Swagger screenshot](demo/2026-12-06-swagger.png). All eleven planned screenshots now have current captures.


## Verified audit update — 6 December 2026

[Final release verification](final_release_verification.md) documents 139 passing tests, three successful workflows, 540/540 frozen API requests, and 100-question document retrieval (Hit@5 87%, MRR@5 0.831167). The 23-slide presentation includes all eleven captures and the product 23166 stock-planning case. Setuptools 84.1.0 passed CI compatibility. All five published model hashes remain unchanged. Results are from revision b54454c; hosted capacity, answer-level accuracy and full transitive security are not established.
