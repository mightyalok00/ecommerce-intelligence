# Ecommerce Intelligence — historical v1.0.0 release candidate notes

**Validated application revision:** `f08ca0d72ce3638775b68916d58a76bbfb459116`

**Historical candidate status:** Prepared, not published at the time of this original audit. Both v1.0.0 and v1.1.0 have since been published; see the latest verified snapshot below.

## Features

- K-Means customer segmentation, Random Forest and LSTM demand forecasting, co-purchase recommendations.
- MySQL analytics and read-only MCP reporting, Streamlit dashboard and FastAPI prediction service.
- Docker deployment, monitoring, model integrity checks and recovery rehearsal.

## Published model evaluation

Original matched one-week forecast holdout (30,171 product-weeks):

| Model | MAE | RMSE |
|---|---:|---:|
| Last week | 29.44 | 109.42 |
| Random Forest | 28.95 | 97.45 |
| LSTM | 26.02 | 95.85 |

LSTM reduces MAE by 11.62% relative to last week. Recommendation Precision@10 is 4.72%, Recall@10 is 3.93%. K-Means silhouette is 0.4439. See [forecast metrics](../reports/lstm_test_metrics.csv), [recommendation metrics](../reports/recommender_test_metrics.csv), and [release manifest](../reports/forecast_release.json). Experimental models have not replaced the published artifacts.

## CI evidence

- [Smoke tests](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47622762022): 139 tests passed, raw-data reproduction and standalone API container checks passed.
- [MySQL integration](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47622762053): real disposable MySQL database, dashboard data path and both MCP reports passed.
- [Deployment rollback](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47622762116): candidate health, missing-model 503, known-good recovery and cleanup passed.
- All five model artifacts unchanged from the previously verified release baseline.

## Remaining release operations

- The [hosted dashboard](https://eecommerce-intelligence.streamlit.app/) executive overview rendered on 6 December. Remaining interactive pages, hosted MySQL and authenticated chat require separate checks.
- Configure main branch protection/rulesets requiring pull requests and the three CI jobs, blocking force pushes and deletion.
- Publish tag and GitHub release `v1.0.0` targeting the validated revision above, or a later revision only after its CI passes.

The dataset is historical and forecasts estimate observed sales, not inventory-aware demand. Isolated integration and rollback success are not guarantees of hosted availability.

See the [6 December verification snapshot](../reports/verification_snapshot.md) for the current benchmark results and open limitations.

## Current dashboard evidence

[Live executive overview capture, 6 December 2026](../reports/demo/2026-12-06-executive-overview.png). The executive overview was captured from the public Streamlit application on 6 December 2026 (1600 × 1000 requested viewport). The remaining dashboard views were subsequently captured; see the current capture index. See the [verification snapshot](../reports/verification_snapshot.md) for benchmark provenance and outstanding checks.


## Dashboard capture update — 6 December 2026

On 6 December 2026, the public dashboard rendered all seven navigation pages, including MySQL reports, plus the eight-week forecast and RetailGPT dialog. Captures show the snapshot-backed UI; they do not establish a live database connection or external LLM answer accuracy. No provider request was sent. GitHub Actions and locally rendered Swagger captures are also available. No public standalone API URL is verified.

[Current screenshot index](../reports/demo/README.md). The previous revision `fc0401a` passed all three CI workflows: [smoke](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47631664888), [MySQL](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47631664881), [rollback](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47631664887).


GitHub Actions workflow history was captured on 6 December: [CI screenshot](../reports/demo/2026-12-06-actions.png). It records the prior successful revision and the next running revision, not a later CI result.


## FastAPI documentation capture

Swagger was rendered from the exact API source at `0def90a` in an isolated local service with the repository-pinned FastAPI, Uvicorn, MCP and httpx versions. `/health` returned `{"status":"ok"}`; OpenAPI exposed `/chat`, `/health`, `/ready`, `/metrics`, `/predict` and `/reports/{report}`. This documentation-only run did not load trained artifacts or execute prediction, chat or database requests. It is not a hosted API availability check.

[Swagger screenshot](../reports/demo/2026-12-06-swagger.png). All eleven planned screenshots now have current captures.


## Verified audit update — 6 December 2026

[Final release verification](../reports/final_release_verification.md) documents 139 passing tests, three successful workflows, 540/540 frozen API requests, and 100-question document retrieval (Hit@5 87%, MRR@5 0.831167). The 22-slide presentation now contains all eleven genuine captures. Setuptools 84.1.0 passed CI compatibility. All five published model hashes remain unchanged. Results are from revision b54454c; hosted capacity, answer-level accuracy and full transitive security are not established.

## Latest verified main snapshot — 8 December 2026

Revision [ba166a4](https://github.com/mightyalok00/ecommerce-intelligence/commit/ba166a447555e3c301a89a297f684abe1306c3b4) passed [enterprise acceptance](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48105476544) (11/11 jobs) and [security and document closeout](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48105476804) (6/6 jobs). The smoke log records 148 passing unit tests in 25.402 seconds. The 60-second controlled forecast load test returned 4,440 valid requests (100% success; P95 166.95 ms); the 300-second test returned 28,100 valid requests (100% success; P95 123.44 ms). These are revision-specific CI fixture results, not hosted capacity. The earlier 30-minute benchmark remains a separate historical run. All five frozen model artifacts passed parity against v1.0.0. The repository contains 22 notebooks. CI rendered the 29-slide PPTX and validated the 10-page walkthrough and 8-page business impact PDF. Published model accuracy metrics remain unchanged; experimental results are not deployed-model scores. [v1.1.0](https://github.com/mightyalok00/ecommerce-intelligence/releases/tag/v1.1.0) is published at revision 870ac60; this subsequent main snapshot includes the dashboard and documentation refresh. [v1.0.0](https://github.com/mightyalok00/ecommerce-intelligence/releases/tag/v1.0.0) remains preserved. Hosted interactive functionality remains independently unverified.
