# Public deployment

The [public Streamlit app](https://eecommerce-intelligence.streamlit.app/) uses the saved transaction snapshot and runs forecasts in Streamlit. For deployments that also run FastAPI, the Docker image starts both services. The host exposes Streamlit through `PORT`, and FastAPI listens on the container loopback address.

## Deploy from the local project

Use an authenticated hosting workspace that can build a Dockerfile from local source. On Railway, link the project to an empty service, upload this folder with railway up, and generate a public domain. The Railway ignore file limits the upload to the files needed for the app.

The hosted demo defaults to the saved historical transaction snapshot. To use live SQL on a public host, configure a separate hosted MySQL instance, load the schema and data there, and set the MySQL connection variables through the host's secret settings. Do not expose the local MySQL server publicly.

For the optional **MySQL reports** page, set `RETAIL_MCP_ENABLED=1` in the environment of both services. Use the read-only account and `RETAIL_MCP_MYSQL_*` settings from the [MCP setup guide](../mcp_server/README.md). The report routes are for private dashboard access.

After deployment, confirm the app opens over HTTPS. Check that the sales filters work, run a forecast and confirm the page says FastAPI, then verify that Model monitoring shows its prediction timestamp. Open a known customer and the new-customer recommendations. Local startup remains documented in the project README.
