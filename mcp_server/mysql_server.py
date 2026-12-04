import json
import os
from pathlib import Path

import mysql.connector
from mcp.server.fastmcp import FastMCP


server = FastMCP("Retail MySQL")
LOCAL_CREDENTIALS = Path(__file__).with_name("credentials.local.json")


def connection_settings():
    # Use either a local ignored file or the host's environment variables.
    local = json.loads(LOCAL_CREDENTIALS.read_text(encoding="utf-8")) if LOCAL_CREDENTIALS.exists() else {}
    password = os.getenv("RETAIL_MCP_MYSQL_PASSWORD") or local.get("password")
    if not password:
        raise RuntimeError("Configure the read-only MySQL account before running a report.")
    return {
        "host": os.getenv("RETAIL_MCP_MYSQL_HOST", "127.0.0.1"),
        "port": int(os.getenv("RETAIL_MCP_MYSQL_PORT", "3306")),
        "user": os.getenv("RETAIL_MCP_MYSQL_USER", "retail_mcp"),
        "password": password,
        "database": "ecommerce_intelligence",
        "connection_timeout": 5,
        "read_timeout": 10,
        "write_timeout": 5,
    }


def fetch_rows(sql, params=()):
    with mysql.connector.connect(**connection_settings()) as connection:
        with connection.cursor(dictionary=True) as cursor:
            cursor.execute(sql, params)
            return cursor.fetchall()


@server.tool()
def monthly_sales() -> list[dict[str, str | float]]:
    """Return the latest 24 months of net sales from the retail reporting view."""
    rows = fetch_rows("""
        SELECT sales_month, net_sales
        FROM monthly_sales_dashboard
        ORDER BY sales_month DESC
        LIMIT 24
    """)
    return [{"month": row["sales_month"], "net_sales": float(row["net_sales"])} for row in reversed(rows)]


@server.tool()
def top_products(limit: int = 10) -> list[dict[str, str | int | float]]:
    """Return up to 20 products ranked by net sales."""
    if not 1 <= limit <= 20:
        raise ValueError("Limit must be between 1 and 20.")
    rows = fetch_rows("""
        SELECT stock_code, units_sold, net_sales
        FROM product_sales_dashboard
        ORDER BY net_sales DESC, stock_code
        LIMIT %s
    """, (limit,))
    return [
        {"stock_code": row["stock_code"], "units_sold": int(row["units_sold"]), "net_sales": float(row["net_sales"])}
        for row in rows
    ]


if __name__ == "__main__":
    server.run(transport="stdio")
