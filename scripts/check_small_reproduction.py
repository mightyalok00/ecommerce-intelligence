"""Reproduce a forecast from small raw data through the live local API."""

import json
import os
import socket
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from shutil import copy2
from tempfile import TemporaryDirectory
from threading import Thread
from time import monotonic, sleep
from unittest.mock import patch
from urllib.request import Request, urlopen

import numpy as np
import pandas as pd
import uvicorn
from joblib import load

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from api.main import app
from app import forecasting
from scripts.reproduce import run_notebook
from training.manifest import sha256

NOTEBOOK = "05_weekly_demand.ipynb"
PRODUCTS = ("00001", "00002", "00003", "00004")
WEEKS = pd.date_range("2024-01-01", periods=32, freq="W-MON")
MODEL_FILE = "weekly_random_forest_v1.joblib"


def prepare_weekly_data(workspace):
    (workspace / "notebooks").mkdir()
    copy2(ROOT / "notebooks" / NOTEBOOK, workspace / "notebooks")
    (workspace / "data").mkdir()
    rows = [
        (str(index * len(PRODUCTS) + product), code, product, week, 1, 20 + index % 7 + product)
        for index, week in enumerate(WEEKS)
        for product, code in enumerate(PRODUCTS)
        if (index, product) != (8, 0)
    ]
    # A Sunday return completes the final calendar week without adding sales.
    rows.append(("C99999", PRODUCTS[0], 0, WEEKS[-1] + pd.Timedelta(days=6), 1, -1))
    pd.DataFrame(rows, columns=[
        "InvoiceNo", "StockCode", "CustomerID", "InvoiceDate", "UnitPrice", "Quantity",
    ]).to_excel(workspace / "data/Online Retail.xlsx", index=False)

    inherited = os.getenv("PYTHONPATH", "")
    env = dict(os.environ, PYTHONPATH=os.pathsep.join(filter(None, (str(ROOT), inherited))))
    try:
        run_notebook(workspace, NOTEBOOK, env)
    except RuntimeError:
        print((workspace / Path(NOTEBOOK).with_suffix(".log").name).read_text(encoding="utf-8"),
              file=sys.stderr)
        raise
    path = workspace / "data/processed/weekly_product_demand.csv"
    weekly = pd.read_csv(path, dtype={"StockCode": str}, parse_dates=["week_start"])
    assert len(weekly) == len(PRODUCTS) * len(WEEKS)
    assert weekly["StockCode"].unique().tolist() == list(PRODUCTS)
    missing_sale = weekly["StockCode"].eq(PRODUCTS[0]) & weekly["week_start"].eq(WEEKS[8])
    assert weekly.loc[missing_sale, "units_sold"].item() == 0
    assert weekly.loc[weekly["week_start"].eq(WEEKS[-1]), "units_sold"].tolist() == [23, 24, 25, 26]
    return path, weekly


@contextmanager
def live_api():
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{listener.getsockname()[1]}"
        server = uvicorn.Server(uvicorn.Config(app, log_level="warning"))
        worker = Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
        worker.start()
        try:
            deadline = monotonic() + 15
            while not server.started and worker.is_alive() and monotonic() < deadline:
                sleep(0.05)
            if not server.started:
                raise RuntimeError("Reproduction API did not start.")
            yield url
        finally:
            server.should_exit = True
            worker.join(timeout=10)
            if worker.is_alive():
                raise RuntimeError("Reproduction API did not stop.")


def verify_forecast(workspace, model_dir, weekly):
    artifact_dir = workspace / "artifacts"
    artifact_dir.mkdir()
    fresh_forest = copy2(model_dir / MODEL_FILE, artifact_dir)
    for name in ("weekly_lstm_v1.keras", "weekly_lstm_scaler_v1.joblib"):
        copy2(ROOT / "artifacts" / name, artifact_dir)

    expected_date = WEEKS[-1] + pd.Timedelta(weeks=1)
    recent = weekly.loc[weekly["StockCode"].eq(PRODUCTS[0]), "units_sold"].tail(4)
    inputs = pd.DataFrame({
        "lag_1": [recent.iloc[-1]], "lag_4": [recent.iloc[0]], "previous_4_mean": [recent.mean()],
        "month": [expected_date.month], "iso_week": [expected_date.isocalendar().week],
    })
    expected_units = load(fresh_forest).predict(inputs)[0]

    with patch.object(forecasting, "ROOT", workspace), patch.object(forecasting, "ARTIFACTS", artifact_dir):
        with live_api() as url:
            with urlopen(f"{url}/ready", timeout=90) as response:
                assert json.load(response)["status"] == "ready"
            request = Request(
                f"{url}/predict",
                data=json.dumps({"stock_code": PRODUCTS[0], "weeks": 1, "model": "Random Forest"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )
            with urlopen(request, timeout=30) as response:
                result = json.load(response)
    assert result["last_observed_week"] == WEEKS[-1].date().isoformat()
    assert result["stock_code"] == PRODUCTS[0] and result["model_version"] == "weekly_random_forest_v1"
    assert len(result["predictions"]) == 1
    prediction = result["predictions"][0]
    assert prediction["week_start"] == expected_date.date().isoformat()
    np.testing.assert_allclose(prediction["units_sold"], expected_units, rtol=1e-12)


def main():
    with TemporaryDirectory(prefix="retail-reproduction-") as directory:
        workspace = Path(directory)
        path, weekly = prepare_weekly_data(workspace)
        output = workspace / "training-run"
        subprocess.run([
            sys.executable, "-m", "training.cli", "random-forest",
            "--input", str(path), "--output-dir", str(output),
        ], cwd=ROOT, check=True)
        manifest = json.loads((output / "run_manifest.json").read_text(encoding="utf-8"))
        assert manifest["inputs"]["dataset"]["sha256"] == sha256(path)
        assert manifest["outputs"][MODEL_FILE]["sha256"] == sha256(output / MODEL_FILE)
        holdout = pd.read_csv(output / "weekly_demand_test_predictions.csv", dtype={"StockCode": str})
        assert len(holdout) == len(PRODUCTS) * 8
        verify_forecast(workspace, output, weekly)
        print("Reproduced the weekly snapshot, trained a Random Forest, and verified its HTTP forecast.", flush=True)


if __name__ == "__main__":
    main()
