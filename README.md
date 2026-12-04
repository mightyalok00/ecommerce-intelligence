# Ecommerce Intelligence

Streamlit analytics for the UCI Online Retail dataset.

[Open the live Streamlit dashboard](https://eecommerce-intelligence.streamlit.app/)

## Run

From the project folder in PowerShell. Install Python 3.12 first. The repository includes the saved data and model files needed for the local demo.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app\app.py
```

Open http://localhost:8501. See app/README.md for the live MySQL connection settings.

## Reproduce the results

1. Run sql/create_online_retail_staging.sql and sql/schema.sql in MySQL. Set MYSQL_PASSWORD in the environment before starting the notebook kernel. See app/README.md for the other connection settings. 
2. Run notebooks/10_prepare_transactions.ipynb to write the cleaned CSV. To load raw staging from an empty schema, set load_staging to True in its last cell. Then run notebooks/load_data.ipynb, sql/analytics_queries.sql, and sql/retail_dashboard.sql.
3. Run notebooks 01 through 09. Notebook 02 uses a MySQL export of the basket query, described in that notebook. Notebook 03 uses the MySQL monthly totals saved in reports. Outputs are under data, reports, and artifacts.
4. Open the six Streamlit pages to review the outputs.

Dataset: Daqing Chen (2015), Online Retail, UCI Machine Learning Repository, CC BY 4.0. https://doi.org/10.24432/C5BW33


## FastAPI forecast service

Start the backend in a second terminal to use the HTTP forecast endpoint from Streamlit:

```powershell
.\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Interactive API docs: http://127.0.0.1:8000/docs. See app/README.md for the forecast request fields and local fallback behavior.

## Isolated database verification

To test against an empty database, create a separate MySQL schema. Use copies of the staging and normalized schema SQL that target the new schema, and set MYSQL_DATABASE to that name before starting the notebook kernel. Run notebook 10 with load_staging enabled, then run load_data.ipynb. Repeat both and check that the counts do not increase. The normal default schema is ecommerce_intelligence.

## Hosted demo

See deploy/README.md. The Dockerfile keeps FastAPI internal to the hosted dashboard. The local two-terminal startup above remains available.
