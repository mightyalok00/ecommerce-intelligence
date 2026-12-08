"""Exercise the database-backed dashboard and MCP API on disposable CI MySQL."""

import os
import re
from pathlib import Path

import mysql.connector
from fastapi.testclient import TestClient

from api.main import app
from app.data_sources import transactions

ROOT = Path(__file__).resolve().parents[1]


def execute_script(cursor, path):
    cursor.execute(path.read_text(encoding="utf-8"))
    while True:
        if cursor.with_rows:
            cursor.fetchall()
        if not cursor.nextset():
            break


def main():
    if os.environ.get("GITHUB_ACTIONS") != "true":
        raise RuntimeError("Run this fixture only on the isolated GitHub Actions runner.")
    password = os.environ["CI_MYSQL_ROOT_PASSWORD"]
    reader_password = os.environ["CI_MYSQL_READER_PASSWORD"]
    with mysql.connector.connect(
        host="127.0.0.1", port=3306, user="root", password=password,
        autocommit=True, connection_timeout=10,
    ) as connection, connection.cursor() as cursor:
        execute_script(cursor, ROOT / "sql/create_online_retail_staging.sql")
        execute_script(cursor, ROOT / "sql/schema.sql")
        cursor.execute("SELECT COUNT(*) FROM online_retail_staging")
        if cursor.fetchone()[0] != 0:
            raise RuntimeError("Expected an empty disposable fixture database.")
        cursor.execute(
            "INSERT INTO customers VALUES ('1','France','2011-11-01','2011-11-02')"
        )
        cursor.execute("INSERT INTO products VALUES ('23166','Fixture',1)")
        cursor.executemany(
            "INSERT INTO orders VALUES (%s,%s,'1','France',%s)",
            [("1", "2011-11-01", 0), ("C2", "2011-11-02", 1)],
        )
        cursor.executemany(
            "INSERT INTO order_items "
            "(source_staging_id,invoice_no,stock_code,quantity,unit_price) "
            "VALUES (%s,%s,'23166',%s,5)",
            [(1, "1", 3), (2, "C2", -1)],
        )
        cursor.executemany(
            "INSERT INTO online_retail_staging "
            "(invoice_no,stock_code,description,quantity,invoice_date,"
            "unit_price,customer_id,country) VALUES (%s,'23166','Fixture',%s,%s,5,'1','France')",
            [("1", 3, "2011-11-01"), ("C2", -1, "2011-11-02")],
        )
        for name in ("analytics_queries.sql", "retail_dashboard.sql"):
            sql = (ROOT / "sql" / name).read_text(encoding="utf-8")
            for view in re.findall(r"^CREATE OR REPLACE VIEW\b[^;]+;", sql, re.M):
                cursor.execute(view)
        cursor.execute("CREATE USER 'retail_ci'@'%' IDENTIFIED BY %s", (reader_password,))
        for view in ("analytics_order_lines", "monthly_sales_dashboard", "product_sales_dashboard"):
            cursor.execute(
                f"GRANT SELECT ON ecommerce_intelligence.{view} TO 'retail_ci'@'%'"
            )

    os.environ.update({
        "MYSQL_HOST": "127.0.0.1", "MYSQL_PORT": "3306",
        "MYSQL_USER": "retail_ci", "MYSQL_PASSWORD": reader_password,
        "RETAIL_MCP_ENABLED": "1", "RETAIL_MCP_MYSQL_HOST": "127.0.0.1",
        "RETAIL_MCP_MYSQL_PORT": "3306", "RETAIL_MCP_MYSQL_USER": "retail_ci",
        "RETAIL_MCP_MYSQL_PASSWORD": reader_password,
    })
    lines, source = transactions()
    if source != "MySQL" or len(lines) != 2 or lines["signed_amount"].sum() != 10:
        raise AssertionError("Database-backed dashboard did not return the fixture totals.")
    assert lines["description"].tolist() == ["Fixture", "Fixture"]
    with TestClient(app) as client:
        monthly = client.get("/reports/monthly-sales")
        products = client.get("/reports/top-products")
        monthly.raise_for_status()
        products.raise_for_status()
        assert monthly.json() == {
            "source": "MySQL MCP", "rows": [{"month": "2011-11", "net_sales": 10.0}]
        }
        assert products.json() == {
            "source": "MySQL MCP",
            "rows": [{"stock_code": "23166", "units_sold": 3, "net_sales": 10.0}],
        }
    print("MYSQL_INTEGRATION_OK: dashboard live source, sales/returns, both MCP API reports")


if __name__ == "__main__":
    main()
