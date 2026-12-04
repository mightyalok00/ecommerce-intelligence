# Public deployment

The repository can stay local. The Docker image starts Streamlit and FastAPI together. The host exposes the Streamlit port through PORT. FastAPI listens on the container loopback address, and Streamlit sends forecasts to it internally.

## Deploy from the local project

Use an authenticated hosting workspace that can build a Dockerfile from local source. On Railway, link the project to an empty service, upload this folder with railway up, and generate a public domain. The Railway ignore file limits the upload to the files needed for the app.

The hosted demo defaults to the saved historical transaction snapshot. To use live SQL on a public host, configure a separate hosted MySQL instance, load the schema and data there, and set the MySQL connection variables through the host's secret settings. Do not expose the local MySQL server publicly.

After deployment, confirm the app opens over HTTPS. Check that the sales filters work, run a forecast and confirm the page says FastAPI, then verify that Model monitoring shows its prediction timestamp. Open a known customer and the new-customer recommendations. Local startup remains documented in the project README.
