# Forecast quality and MLflow

[Cloud runs](https://github.com/mightyalok00/ecommerce-intelligence/actions/workflows/quality.yml) · [Local evaluation evidence](../reports/forecast_quality.json) · [Dashboard](https://eecommerce-intelligence.streamlit.app/)

The batch job runs on GitHub Actions when forecast data or evaluation code changes, or on manual dispatch. It replays saved predictions against observed sales. It does not retrain models or collect live user traffic.

| One-week forecast | MAE (units) | RMSE | Mean prediction minus actual |
|---|---:|---:|---:|
| Last week | 29.443 | 109.422 | +0.511 |
| Random Forest | 28.946 | 97.446 | +7.131 |
| LSTM | 26.021 | 95.851 | +0.991 |

The LSTM beat the last-week baseline in all eight weeks from 10 October to 28 November 2011. Overall errors weight each of the 30,171 product-weeks equally. A positive bias indicates overprediction.

## Inspect or reproduce

1. In a clean Python 3.12 environment, run `python -m pip install -r requirements/quality.txt` then `python -m scripts.track_quality` from the repository root.
2. Each invocation adds three MLflow runs to `quality-output/runs.db`. Each run records the source SHA-256, horizon, row count and errors. Weekly metric steps start at zero in chronological order. Match dates using `quality-output/summary.json`.
3. Download the forecast-quality artifact from a successful cloud run within 30 days. Each cloud job has an isolated SQLite database. To compare runs locally, install the matching full MLflow package in a separate environment and run `mlflow ui --backend-store-uri sqlite:///runs.db --host 127.0.0.1` from the extracted directory. Keep the database private.

## Respond to alerts

Open Model monitoring → Weekly forecast quality. A week marked Review means LSTM MAE exceeded last week's naive forecast error on the same rows. The cloud job posts a warning. Check product coverage, missing labels, high-volume outliers and changes in sales mix before deciding whether to retrain. No automatic promotion or rollback takes place.

Supply new labelled Monday product-weeks in the same CSV schema. Duplicate product-weeks, invalid numbers and empty inputs fail the job. The dashboard uses the checked-in snapshot. New dates require actual outcomes and aligned predictions from each method.
