"""Rebuild the capstone in an isolated MySQL schema and temporary workspace."""

import csv
import getpass
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from uuid import uuid4

import mysql.connector
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TABLE_COUNTS = {
    "online_retail_staging": 541909,
    "customers": 4372,
    "products": 4070,
    "orders": 25900,
    "order_items": 541909,
}

NOTEBOOK_RUNNER = """
import getpass
import json
import os
import sys
from pathlib import Path
from IPython.display import display

path = Path(sys.argv[1])
getpass.getpass = lambda prompt: os.environ["MYSQL_PASSWORD"]
scope = {"__name__": "__main__", "display": display}
for number, cell in enumerate(json.loads(path.read_text(encoding="utf-8"))["cells"], 1):
    if cell["cell_type"] == "code":
        source = "".join(cell["source"])
        if path.name.startswith("10_"):
            source = source.replace("load_staging = False", "load_staging = True")
        exec(compile(source, f"{path}:cell{number}", "exec"), scope)
"""


def run_notebook(workspace, filename, env, suffix=""):
    log_path = workspace / f"{Path(filename).stem}{suffix}.log"
    print(f"Running {filename}{suffix}", flush=True)
    with log_path.open("w", encoding="utf-8") as log:
        result = subprocess.run(
            [sys.executable, "-c", NOTEBOOK_RUNNER, f"notebooks/{filename}"],
            cwd=workspace, env=env, stdout=log, stderr=subprocess.STDOUT,
        )
    if result.returncode:
        raise RuntimeError(f"{filename} failed. See {log_path}")


def create_schema(cursor, schema):
    for name in ("create_online_retail_staging.sql", "schema.sql"):
        sql = (ROOT / "sql" / name).read_text(encoding="utf-8")
        cursor.execute(sql.replace("ecommerce_intelligence", schema))
        while True:
            if cursor.with_rows:
                cursor.fetchall()
            if not cursor.nextset():
                break


def table_counts(cursor):
    counts = {}
    for table in TABLE_COUNTS:
        cursor.execute(f"SELECT COUNT(*) FROM `{table}`")
        counts[table] = cursor.fetchone()[0]
    return counts


def export_sql(cursor, reports):
    for name in ("analytics_queries.sql", "retail_dashboard.sql"):
        sql = (ROOT / "sql" / name).read_text(encoding="utf-8")
        # Reuse the view definitions without executing unrelated analytics exercises.
        for view in re.findall(r"^CREATE OR REPLACE VIEW\b[^;]+;", sql, re.M):
            cursor.execute(view)

    cursor.execute("""
        SELECT DISTINCT invoice_no, stock_code
        FROM analytics_order_lines
        WHERE line_type = 'sale' AND is_merchandise = 1
        ORDER BY invoice_no, stock_code
    """)
    with (reports / "basket_products.tsv").open("w", encoding="utf-8", newline="") as output:
        csv.writer(output, delimiter="\t", lineterminator="\n").writerows(cursor)

    cursor.execute("""
        SELECT sales_month AS month, net_sales AS mysql_net_sales
        FROM monthly_sales_dashboard ORDER BY sales_month
    """)
    with (reports / "mysql_monthly_net_sales.csv").open("w", encoding="utf-8", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(cursor.column_names)
        writer.writerows(cursor)

    actual = pd.read_csv(reports / "mysql_monthly_net_sales.csv")
    expected = pd.read_csv(ROOT / "reports/mysql_monthly_net_sales.csv")
    pd.testing.assert_frame_equal(actual, expected)


def verify_models(reports):
    forecasts = pd.read_csv(reports / "lstm_test_predictions.csv")
    if len(forecasts) != 30171 or forecasts["week_start"].nunique() != 8:
        raise ValueError("The forecast holdout does not match the published evaluation.")
    for name in ("customer_segment_profiles.csv", "recommender_test_metrics.csv", "lstm_test_metrics.csv"):
        actual = pd.read_csv(reports / name)
        expected = pd.read_csv(ROOT / "reports" / name)
        # TensorFlow can produce small CPU-dependent differences.
        tolerance = 0.05 if name == "lstm_test_metrics.csv" else 1e-8
        pd.testing.assert_frame_equal(actual, expected, rtol=0, atol=tolerance)
    return forecasts


def main():
    password = os.getenv("MYSQL_PASSWORD") or getpass.getpass("MySQL password: ")
    schema = f"ecommerce_repro_{uuid4().hex[:12]}"
    workspace = Path(tempfile.mkdtemp(prefix="ecommerce-repro-"))
    print(f"Verification workspace: {workspace}\nIsolated MySQL schema: {schema}", flush=True)
    shutil.copytree(ROOT / "notebooks", workspace / "notebooks", ignore=shutil.ignore_patterns(".ipynb_checkpoints"))
    shutil.copytree(ROOT / "training", workspace / "training", ignore=shutil.ignore_patterns("__pycache__"))
    (workspace / "data").mkdir()
    shutil.copy2(ROOT / "data/Online Retail.xlsx", workspace / "data")
    reports = workspace / "reports"
    reports.mkdir()

    env = os.environ.copy()
    env.update(MYSQL_DATABASE=schema, MYSQL_PASSWORD=password, MPLBACKEND="Agg", PYTHONIOENCODING="utf-8")
    settings = {
        "host": env.get("MYSQL_HOST", "127.0.0.1"),
        "port": int(env.get("MYSQL_PORT", "3306")),
        "user": env.get("MYSQL_USER", "root"),
        "password": password,
        "connection_timeout": 10,
        "autocommit": True,
    }
    with mysql.connector.connect(**settings) as connection, connection.cursor() as cursor:
        create_schema(cursor, schema)
        for suffix in ("", " (rerun)"):
            run_notebook(workspace, "10_prepare_transactions.ipynb", env, suffix)
            run_notebook(workspace, "load_data.ipynb", env, suffix)
            counts = table_counts(cursor)
            if counts != TABLE_COUNTS:
                raise ValueError(f"Unexpected database counts: {counts}")
        export_sql(cursor, reports)
        print(f"Verified initial load and rerun: {counts}", flush=True)
        print("Regenerated the basket and monthly sales exports from MySQL.", flush=True)

    for number in range(1, 10):
        notebook = next((workspace / "notebooks").glob(f"{number:02d}_*.ipynb"))
        run_notebook(workspace, notebook.name, env)
    forecasts = verify_models(reports)
    print(f"PASS: all model comparisons reproduced for {len(forecasts):,} forecast holdout rows.", flush=True)
    print(f"Reports and logs: {workspace}", flush=True)


if __name__ == "__main__":
    main()
