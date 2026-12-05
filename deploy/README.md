# Deployment

The [hosted Streamlit app](https://eecommerce-intelligence.streamlit.app/) uses the saved transaction snapshot and runs forecasts in Streamlit. For deployments that also run FastAPI, the Docker image starts both services. The host exposes Streamlit through `PORT`, and FastAPI listens on the container loopback address.

## Deploy from the local project

Use an authenticated hosting workspace that can build a Dockerfile from local source. On Railway, link the project to an empty service, upload this folder with railway up, and generate a public domain. The Railway ignore file limits the upload to the files needed for the app.

The hosted demo defaults to the saved historical transaction snapshot. To use live SQL on a public host, configure a separate hosted MySQL instance, load the schema and data there, and set the MySQL connection variables through the host's secret settings. Do not expose the local MySQL server publicly.

For the optional **MySQL reports** page, set `RETAIL_MCP_ENABLED=1` in the environment of both services. Use the read-only account and `RETAIL_MCP_MYSQL_*` settings from the [MCP setup guide](../mcp_server/README.md). The report routes are for private dashboard access.

After deployment, confirm the app opens over HTTPS. Check that the sales filters work, run a forecast and confirm the page says FastAPI, then verify that Model monitoring shows its prediction timestamp. Open a known customer and the new-customer recommendations. Local startup remains documented in the project README.

## Deploy the forecast API separately

Build the forecast-only Docker target and deploy it to a host that can run a Docker image. The container listens on the platform's PORT, or 8000 when PORT is unset.

```sh
docker build --target forecast-api -t retail-forecast .
docker run --rm -p 8000:8000 retail-forecast
```

Verify /ready on the API's HTTPS address and submit a forecast to /predict. In the Streamlit Cloud app's settings, add this top-level secret using your API's real address.

```toml
RETAIL_FORECAST_API_URL = "https://your-forecast-api.example"
```

Open Demand Forecasting on the public app and check that the forecast source says FastAPI. Check /metrics after running a forecast. The report endpoints are disabled unless enabled explicitly.
## Rehearse a deployment and rollback

The [deployment workflow](../.github/workflows/deployment.yml) tests on an isolated GitHub runner. It builds the combined dashboard and API image from the candidate commit and a separate image from verified commit `797e04b`. That earlier release predates the additional monitoring report and has a known-good dashboard and API. The workflow checks HTTP health, API readiness, an eight-week forecast, and the Model monitoring page.

It then starts the candidate with an empty read-only model directory. API liveness must still respond and readiness must return 503. It replaces that container with the pinned release, verifies the image revision, and repeats the healthy-release checks. Services stay on the isolated container and runner.

To repeat this from a clean Git checkout on a Linux Docker host:

```sh
bash deploy/rehearse_rollback.sh 797e04b54a531f5d587a513274f8cd09e1a488e6
```

For a hosted release, record the current image digest or source revision before deploying. If readiness fails, use the host's deployment controls to restore that revision with its original configuration. Confirm Streamlit health, API readiness, and a forecast before reopening traffic. Keep the optional MySQL report settings separate from the rollback. Hosted checks require access to the deployment workspace or an authenticated app session. See the [release verification checklist](../reports/finalization_audit.md). A successful isolated Docker or MySQL CI rehearsal does not prove hosted availability.
