import csv
import os
from pathlib import Path

import mysql.connector
import numpy as np
import pandas as pd
import streamlit as st


ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
ARTIFACTS = ROOT / "artifacts"

@st.cache_data
def saved_report(name, **options):
    return pd.read_csv(REPORTS / name, **options)

@st.cache_data
def saved_transactions():
    names = ["invoice_no", "stock_code", "description", "quantity", "invoice_datetime",
             "unit_price", "customer_id", "country"]
    lines = pd.read_csv(
        ROOT / "import" / "online_retail.tsv", sep="\t", names=names,
        dtype={"invoice_no": str, "stock_code": str, "customer_id": "string"},
        quoting=csv.QUOTE_NONE, keep_default_na=False, na_values={"customer_id": [r"\N"]},
        parse_dates=["invoice_datetime"],
    )
    cancelled = lines["invoice_no"].str.upper().str.startswith("C")
    positive_price = lines["unit_price"].gt(0)
    sales = ~cancelled & positive_price & lines["quantity"].gt(0)
    returns = cancelled & positive_price & lines["quantity"].lt(0)
    lines = lines.loc[sales | returns].copy()
    lines["line_type"] = np.where(sales.loc[lines.index], "sale", "return")
    lines["signed_amount"] = lines["quantity"] * lines["unit_price"]
    lines["is_merchandise"] = lines["stock_code"].str.fullmatch(r"[0-9]{5}[A-Za-z]*")
    return lines.drop(columns="unit_price")

@st.cache_data(ttl=300, show_spinner=False)
def mysql_transactions(host, port, user, password):
    sql = """
        SELECT a.invoice_no, a.stock_code, p.description, a.quantity, a.invoice_datetime, a.customer_id,
               a.country, a.line_type, a.signed_amount, a.is_merchandise
        FROM analytics_order_lines AS a
        JOIN products AS p ON p.stock_code = a.stock_code
        WHERE a.line_type IN ('sale', 'return')
    """
    with mysql.connector.connect(
        host=host, port=port, user=user, password=password,
        database="ecommerce_intelligence", connection_timeout=5,
    ) as connection:
        with connection.cursor() as cursor:
            cursor.execute(sql)
            lines = pd.DataFrame.from_records(cursor.fetchall(), columns=cursor.column_names)
    if lines.empty:
        raise ValueError("The MySQL analytics view returned no rows.")
    lines["invoice_datetime"] = pd.to_datetime(lines["invoice_datetime"])
    lines["signed_amount"] = lines["signed_amount"].astype(float)
    lines["is_merchandise"] = lines["is_merchandise"].astype(bool)
    return lines

def transactions():
    password = os.getenv("MYSQL_PASSWORD")
    if password:
        try:
            lines = mysql_transactions(
                os.getenv("MYSQL_HOST", "127.0.0.1"), int(os.getenv("MYSQL_PORT", "3306")),
                os.getenv("MYSQL_USER", "root"), password,
            )
            return lines, "MySQL"
        except (mysql.connector.Error, ValueError):
            st.warning("MySQL could not supply data. Showing the saved transaction snapshot.")
    return saved_transactions(), "Saved transaction snapshot"


