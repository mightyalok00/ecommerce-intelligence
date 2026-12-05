# Ecommerce Intelligence v1.0.0 — release candidate notes

**Validated application revision:** `dcd9803cabf09805777307a9fd62d900233dcec5`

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

- [Smoke tests](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47534576720): 76 tests passed, raw-data reproduction and standalone API container checks passed.
- [MySQL integration](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47534576676): real disposable MySQL database, dashboard data path and both MCP reports passed.
- [Deployment rollback](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47534576731): candidate health, missing-model 503, known-good recovery and cleanup passed.
- All five model artifacts unchanged from the previously verified release baseline.

## Remaining release operations

- Verify the [hosted dashboard](https://eecommerce-intelligence.streamlit.app/) from a signed-out browser. The audit environment could not access either the dashboard or health URL. Hosted MySQL connectivity remains unverified.
- Delete the two fully merged branches after confirming zero unique commits again.
- Configure main branch protection/rulesets requiring pull requests and the three CI jobs, blocking force pushes and deletion.
- Publish tag and GitHub release `v1.0.0` targeting the validated revision above, or a later revision only after its CI passes.

The dataset is historical and forecasts estimate observed sales, not inventory-aware demand. Isolated integration and rollback success are not guarantees of hosted availability.
