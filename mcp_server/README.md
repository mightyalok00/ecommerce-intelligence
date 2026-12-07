# MySQL MCP reports

Streamlit sends report requests to FastAPI. FastAPI starts the local MCP server, which runs a read-only query against one MySQL reporting view. Codex can also start the same server and call its tools directly.

| Report | MySQL view | FastAPI route | MCP tool |
| --- | --- | --- | --- |
| Latest 24 months of net sales | `monthly_sales_dashboard` | `GET /reports/monthly-sales` | `monthly_sales` |
| Ten products ranked by net sales | `product_sales_dashboard` | `GET /reports/top-products` | `top_products` |

## Prepare MySQL

Load the workbook using the [project setup](../docs/ENGINEERING_GUIDE.md#rebuild-mysql-and-rerun-the-notebooks), then run [retail_dashboard.sql](../sql/retail_dashboard.sql) to create the views. In MySQL Workbench, run these statements as an administrator. MySQL returns the generated password in a result row.

```sql
CREATE USER 'retail_mcp'@'localhost' IDENTIFIED BY RANDOM PASSWORD;
GRANT SELECT ON ecommerce_intelligence.monthly_sales_dashboard TO 'retail_mcp'@'localhost';
GRANT SELECT ON ecommerce_intelligence.product_sales_dashboard TO 'retail_mcp'@'localhost';
```

Save the generated password in `mcp_server/credentials.local.json`. The file is excluded from Git and the deployment build.

```json
{"password": "paste the generated password here"}
```

The server defaults to MySQL on `127.0.0.1:3306` with user `retail_mcp`. A host can set `RETAIL_MCP_MYSQL_HOST`, `RETAIL_MCP_MYSQL_PORT`, `RETAIL_MCP_MYSQL_USER`, and `RETAIL_MCP_MYSQL_PASSWORD` instead.

## Start FastAPI and Streamlit

From the project folder, install the requirements into the Python 3.12 environment. Start FastAPI in the first PowerShell window.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:RETAIL_MCP_ENABLED = '1'
.\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

In a second PowerShell window, start Streamlit.

```powershell
$env:RETAIL_MCP_ENABLED = '1'
.\.venv\Scripts\python.exe -m streamlit run app\app.py
```

In Streamlit, open **MySQL reports**, choose **Monthly net sales**, and click **Run report**. November 2011 should show **£1,461,756.25**. The same report is available at [the local FastAPI endpoint](http://127.0.0.1:8000/reports/monthly-sales).

## Register the server with Codex

```powershell
codex mcp add retail-mysql -- D:/ecommerce-intelligence/.venv/Scripts/python.exe D:/ecommerce-intelligence/mcp_server/mysql_server.py
codex mcp list
```

In a new Codex session, ask it to run `monthly_sales` through `retail-mysql`. Use absolute paths for your installation if the project is in a different folder.

## Public dashboard

The public Streamlit deployment uses the saved transaction snapshot. MySQL reports are disabled unless FastAPI and Streamlit both have `RETAIL_MCP_ENABLED=1`. To enable them on a hosted app, place FastAPI and a separate hosted MySQL instance on a private network and configure credentials in the hosting service. Keep the report API private to the dashboard or protect it with authentication.

## Verification

The local integration check returned 13 monthly sales rows in Streamlit, including **£1,461,756.25** for November 2011, and 10 ranked products through FastAPI. Six automated tests also passed locally. The report endpoint tests check that MCP must be enabled and that each route calls its assigned tool. The automated suite uses mock report results so it can run without MySQL credentials.
