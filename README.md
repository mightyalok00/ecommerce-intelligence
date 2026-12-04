# Ecommerce Intelligence

Explore sales, customer segments, weekly product forecasts, and purchase-based recommendations for the UCI Online Retail dataset.

[![Live dashboard](https://img.shields.io/badge/Live_Dashboard-087D73?style=for-the-badge&logo=streamlit&logoColor=white)](https://eecommerce-intelligence.streamlit.app/)
[![PowerPoint](https://img.shields.io/badge/PowerPoint-B04730?style=for-the-badge)](Ecommerce%20Intelligence%20_%20Business%20Capstone.pptx)
[![SQL queries](https://img.shields.io/badge/SQL_Queries-1E6286?style=for-the-badge&logo=mysql&logoColor=white)](sql/analytics_queries.sql)
[![Local setup](https://img.shields.io/badge/Local_Setup-675397?style=for-the-badge)](#run-the-dashboard-locally)
[![Test results](https://img.shields.io/badge/Test_Results-34495E?style=for-the-badge&logo=githubactions&logoColor=white)](https://github.com/mightyalok00/ecommerce-intelligence/actions/workflows/smoke.yml)

[Capstone report](reports/capstone_report.md) · [Submission checklist](reports/submission_checklist.md) · [MySQL MCP setup](mcp_server/README.md)

![Streamlit Executive Overview](reports/streamlit_dashboard.jpg)

- **£9.77M net sales** across **19,960 purchase orders** from December 2010 to December 2011.
- **4,338 identified buyers** grouped into three customer segments.
- **26.02 units MAE** for the one-week LSTM forecast versus **29.44** for the last-week baseline on the same eight-week holdout.

Explore the [SQL exercises](sql/analytics_queries.sql), [LSTM evaluation](notebooks/08_lstm_forecast.ipynb), [recommendation evaluation](notebooks/09_product_recommender.ipynb), or the [business presentation](Ecommerce%20Intelligence%20_%20Business%20Capstone.pptx).

## Run the dashboard locally

Install Python 3.12, then run these commands in PowerShell from the project folder.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app\app.py
```

Open [the local dashboard](http://localhost:8501/). The repository includes the transaction snapshot, reports, and model files needed for this path.

## Rebuild MySQL and rerun the notebooks

1. In MySQL Workbench, run [create_online_retail_staging.sql](sql/create_online_retail_staging.sql) and [schema.sql](sql/schema.sql). Both target the `ecommerce_intelligence` database.
2. Set `MYSQL_PASSWORD` in the environment that launches your Jupyter kernel. Set `MYSQL_USER`, `MYSQL_HOST`, and `MYSQL_PORT` if needed. Use the Python 3.12 environment from the local setup. See the [connection notes](app/README.md).
3. Run [10_prepare_transactions.ipynb](notebooks/10_prepare_transactions.ipynb) with `load_staging = True` in its last cell, then run [load_data.ipynb](notebooks/load_data.ipynb). Expect **541,909** staging rows and **541,909** normalized order items on the first load into an empty database. Reruns add zero rows for this workbook.
4. Run [analytics_queries.sql](sql/analytics_queries.sql) and [retail_dashboard.sql](sql/retail_dashboard.sql). The checkout already includes the two SQL exports used by notebooks 02 and 03. To regenerate them, export the query in the first Markdown cell of [notebook 02](notebooks/02_product_pairs.ipynb) as tab-separated text without headers to `reports/basket_products.tsv`. For notebook 03, export the result below as CSV with headers to `reports/mysql_monthly_net_sales.csv`. Expect **13 monthly rows**.
5. Run notebooks 01 through 09 in numerical order. Notebooks 06–09 write the segmentation, forecast, and recommendation outputs. Compare the forecast metrics with [lstm_test_metrics.csv](reports/lstm_test_metrics.csv).

```sql
SELECT sales_month AS month, net_sales AS mysql_net_sales
FROM ecommerce_intelligence.monthly_sales_dashboard
ORDER BY sales_month;
```

Data source: Daqing Chen (2015), Online Retail, UCI Machine Learning Repository, CC BY 4.0. [Dataset DOI](https://doi.org/10.24432/C5BW33)

## Run FastAPI locally

Start the service in a second terminal from the project folder.

```powershell
.\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Open the [interactive API docs](http://127.0.0.1:8000/docs). The hosted Streamlit app can run forecasts directly. See the [deployment guide](deploy/README.md) for the combined Streamlit and FastAPI setup.

## Optional MySQL MCP reports

The **MySQL reports** page can show monthly net sales and top products from live MySQL. Locally, Streamlit calls FastAPI, which runs a fixed report through the read-only MCP server. Codex can call the same MCP tools directly. The public demo uses the saved dataset.

[Set up or verify MySQL MCP](mcp_server/README.md) · [FastAPI routes](app/README.md#mysql-mcp-reports)

## Verification evidence

See the [fresh-clone audit and reproduced model scores](reports/capstone_submission_audit.md).

## Run the smoke tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The tests open the dashboard from the saved snapshot, call the forecast endpoint for all three models, check invalid inputs, and recalculate MAE and RMSE from saved holdout predictions. GitHub Actions runs the same checks without MySQL credentials.
