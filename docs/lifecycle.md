# Retail forecast release and monitoring

[Run the cloud job](https://github.com/mightyalok00/ecommerce-intelligence/actions/workflows/lifecycle.yml) · [Public dashboard](https://eecommerce-intelligence.streamlit.app/)

Choose **Run workflow** and enter four weekly sales counts from oldest to newest, e.g. [12,18,14,20]. Use public or synthetic numbers only. Results appear in the job summary and the retail-lifecycle artifact (30 days). Each public GitHub-hosted Linux job starts with a fresh database. It runs on relevant pushes, manual requests and Mondays at 05:23 UTC. The FastAPI test endpoint exists only for the duration of a run.

## Local persistent registry

Use Python 3.12 from the repository root. Keep this environment separate from the dashboard environment.

```sh
python -m pip install -r requirements/lifecycle.txt mlflow==3.19.0
python -m scripts.lifecycle check
python -m mlflow server --backend-store-uri sqlite:///quality-output/runs.db --host 127.0.0.1 --port 5050 --workers 1 --no-serve-artifacts
```

Use the MLflow UI at http://127.0.0.1:5050. Local commands share the same SQLite file and local artifact store. Keep the server on loopback. Back up quality-output and mlruns together with services stopped. Cloud SQLite exports contain runner-specific artifact paths. Recreate the registry locally with check before serving. Never load untrusted models or databases.

The check verifies model and scaler SHA-256 against the release manifest, reconstructs four weekly lags per product, reconciles labels, and runs the Keras model again. It requires agreement within 0.005 units plus 0.01% relative tolerance. Each MLflow model version points to a native Keras and scaler bundle loaded by the dedicated adapter. This is not an MLflow pyfunc model.

Inspect the candidate version, run and metrics in MLflow. In a second terminal, with the same environment and working directory, substitute the reviewed version for 1.

```sh
python -m scripts.lifecycle promote --version 1
python -m scripts.lifecycle predict
python -m uvicorn scripts.registry_api:app --host 127.0.0.1 --port 8765
```

GET /ready resolves the champion. POST /forecast accepts {"units":[12,18,14,20]}. A missing or invalid champion returns HTTP 503. Serialise promotions through one operator. Both the CLI and the API check the artifact hashes. The API reads the current champion for every request. The existing Streamlit and main FastAPI services keep their own release configuration.

## Promotion and rollback

An eligible candidate must improve overall MAE by at least 5% over repeating the last week, avoid weekly MAE regressions and stay below the PSI review threshold. The workflow tests promotion inside an isolated runner. Local promotions require an explicit version. A registered version is eligible only under its trusted release manifest. Restrict changes to reviewed artifacts.

Run `python -m scripts.lifecycle drill` for an isolated alias rehearsal using two registrations of the same release. To roll back a local promotion, inspect the previous alias and use `python -m scripts.lifecycle rollback --version 1` with its actual version. Different model binaries also require restoring the matching reviewed release manifest and restarting the service. No automatic rollback occurs on drift.

## Data and alerts

[Outcome format](../monitoring/outcomes/README.md). The Streamlit Model monitoring view compares historical weeks against the pooled historical holdout. In new batches the same fixed reference is used for prior-week demand and model predictions. PSI uses bins ending at 0, 1, 5, 20, 50, 100 and infinity with 0.5 smoothing. At PSI ≥ 0.20 or weekly LSTM MAE above baseline, review product mix, coverage and errors. A warning is a review signal, not evidence of a causal change. The scheduled check cannot infer live drift without new labelled sales.

## Grafana and Prometheus

Set RETAIL_GRAFANA_PASSWORD to a unique local password outside source control. In deploy/monitoring run:

```sh
docker compose -f compose.yml -f dashboard.compose.yml up -d --build
```

Open http://127.0.0.1:3000 and select Retail forecast API. The persisted dashboard tracks availability, request rate, p95 latency and server error rate for the existing Prometheus-instrumented API. Traffic-dependent panels need requests. The cloud provisioning check verifies four panels and the data source configuration. It does not collect production traffic. Stop with the same compose files and down without -v to retain volumes.
