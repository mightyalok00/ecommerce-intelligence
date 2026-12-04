# Retail Intelligence app

From the project folder, run:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app\app.py
```

The sales pages default to the saved transaction snapshot. To use the live MySQL analytics view, start Streamlit with MYSQL_PASSWORD already available in the local process environment. Optional settings are MYSQL_HOST, MYSQL_PORT, and MYSQL_USER. The default database is ecommerce_intelligence. Do not put the password in the source files.

The forecast page runs saved models. The customer and recommendation pages read the results saved by the notebooks.

Data: Daqing Chen, Online Retail, UCI Machine Learning Repository, CC BY 4.0. https://doi.org/10.24432/C5BW33

## Forecast API

From the project folder, start FastAPI in a second PowerShell window:

```powershell
.\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/docs for the interactive contract. GET /health checks the service. POST /predict takes stock_code, model (LSTM, Random Forest, or Last week), and weeks (1 to 8), and returns dated forecasts, a model version, and a UTC prediction timestamp.

The Streamlit forecast page calls this API by default. Set RETAIL_FORECAST_API_URL to use another host. If the service is unreachable, Streamlit can run the same saved model locally and labels the fallback.

## MySQL MCP reports

With MCP enabled, FastAPI serves two read-only reports. Both return a JSON object with a source label and rows.

| Route | Result |
| --- | --- |
| GET /reports/monthly-sales | Up to 24 months of net sales, in chronological order |
| GET /reports/top-products | Up to 10 products ranked by net sales |

Set RETAIL_MCP_ENABLED to 1 in both FastAPI and Streamlit. The API returns HTTP 503 when reports are disabled or unavailable. See the [local MCP setup and verification guide](../mcp_server/README.md).
