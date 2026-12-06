# Ecommerce Intelligence v1.0.0 — release candidate notes

**Validated application revision:** `f08ca0d72ce3638775b68916d58a76bbfb459116`

**Release status:** Prepared, not published. A GitHub tag/release and repository protection settings require an administrator with the corresponding GitHub capabilities.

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

LSTM reduces MAE by 11.62% relative to last week. Recommendation Precision@10 is 4.72%, Recall@10 is 3.93%. K-Means silhouette is 0.4439. See [forecast metrics](reports/lstm_test_metrics.csv), [recommendation metrics](reports/recommender_test_metrics.csv), and [release manifest](reports/forecast_release.json). Experimental models have not replaced the published artifacts.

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

See the [6 December verification snapshot](reports/verification_snapshot.md) for the current benchmark results and open limitations.

## Current dashboard evidence

[Live executive overview capture, 6 December 2026](reports/demo/2026-12-06-executive-overview.png). The executive overview was captured from the public Streamlit application on 6 December 2026 (1600 × 1000 requested viewport). Other demo images are archived captures, not current screenshots. Interactive navigation could not be verified in the capture session. See the [verification snapshot](reports/verification_snapshot.md) for benchmark provenance and outstanding checks.
