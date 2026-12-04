# Forecast inference and release checks

## Results by horizon

The backtest uses eight rolling origins in the final eight complete test weeks. Each origin starts with the four observed weekly values before the first prediction. Later predictions reuse earlier estimates, as they do in the app. A product needs four prior observations and the actual values for the test window. Volume groups split at the median of the prior four-week mean at each origin. Fewer origins contribute to longer horizons.

The table reports mean absolute error in units. Compare models within the same horizon.

| Weeks ahead | Last week | Random Forest | LSTM | Lowest error |
| ---: | ---: | ---: | ---: | --- |
| 1 | 29.44 | 28.95 | 26.02 | LSTM |
| 2 | 30.83 | 32.72 | 27.87 | LSTM |
| 3 | 31.63 | 36.04 | 29.45 | LSTM |
| 4 | 32.79 | 39.40 | 30.79 | LSTM |
| 5 | 32.89 | 44.34 | 32.53 | LSTM |
| 6 | 33.51 | 49.45 | 35.34 | Last week |
| 7 | 33.22 | 55.50 | 37.62 | Last week |
| 8 | 36.27 | 60.76 | 41.66 | Last week |

See [all MAE and RMSE results, including volume groups](forecast_horizon_metrics.csv). The dashboard shows the scores and the lowest-error model for the selected horizon. Recorded sales can understate demand when stock runs out.

## Service checks

- `GET /health` checks that FastAPI responds.
- `GET /ready` runs a one-week forecast with each saved model and returns 503 if an artifact or its input cannot load.
- `GET /metrics` returns forecast request count, error rate, and mean and maximum latency by model version and HTTP status. Counters are process-local and reset at restart.

## Record a release

Run these commands in the Python environment after retraining.

```powershell
.\.venv\Scripts\python.exe scripts\evaluate_horizons.py
.\.venv\Scripts\python.exe scripts\check_forecast_release.py --write
```

The [release manifest](forecast_release.json) records model versions and fingerprints for the training data, notebooks, artifacts, and evaluation report. If a model changes, update its version in the inference code and registry. The release check requires the LSTM to reduce one-week MAE by at least 5% versus the last-week baseline. It records the lowest-MAE model for each horizon. GitHub Actions verifies the manifest and runs forecast endpoint checks.

See the [deployment guide](../deploy/README.md#deploy-the-forecast-api-separately) to connect the public Streamlit dashboard to a hosted API.
