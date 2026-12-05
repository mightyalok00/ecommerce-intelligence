"""Record and verify the input data, artifacts, and score of a forecast release."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.forecasting import MODEL_VERSIONS, ROOT


FILES = (
    "data/Online Retail.xlsx",
    "data/processed/weekly_product_demand.csv",
    "notebooks/05_weekly_demand.ipynb",
    "training/demand_features.py",
    "notebooks/07_demand_forecast.ipynb",
    "notebooks/08_lstm_forecast.ipynb",
    "training/random_forest.py",
    "training/lstm.py",
    "training/inputs.py",
    "artifacts/weekly_random_forest_v1.joblib",
    "artifacts/weekly_lstm_v1.keras",
    "artifacts/weekly_lstm_scaler_v1.joblib",
    "reports/forecast_horizon_metrics.csv",
)
MANIFEST = ROOT / "reports/forecast_release.json"


def file_hash(name):
    path = ROOT / name
    content = path.read_bytes()
    if path.suffix in {".csv", ".ipynb", ".py"}:
        content = content.replace(b"\r\n", b"\n")
    return hashlib.sha256(content).hexdigest()


def release_record():
    metrics = pd.read_csv(ROOT / FILES[-1]).query("volume_group == 'all'")
    scores = metrics.pivot(index="horizon", columns="model", values="mae")
    if list(scores.index) != list(range(1, 9)) or set(scores.columns) != set(MODEL_VERSIONS):
        raise SystemExit("Expected three models and eight forecast horizons.")
    if pd.isna(scores).any().any() or not scores.gt(0).all().all():
        raise SystemExit("Invalid forecast scores.")
    lstm_mae = scores.at[1, "LSTM"]
    baseline_mae = scores.at[1, "Last week"]
    # The primary one-week model must beat persistence by at least 5%.
    if lstm_mae > baseline_mae * 0.95:
        raise SystemExit("The LSTM missed the one-week release threshold.")
    recommendations = scores.idxmin(axis=1)
    return {
        "model_versions": MODEL_VERSIONS,
        "primary_metric": "one-week MAE",
        "minimum_improvement_percent": 5,
        "lstm_one_week_mae": float(lstm_mae),
        "baseline_one_week_mae": float(baseline_mae),
        "lowest_mae_by_horizon": {str(week): name for week, name in recommendations.items()},
        "sha256": {name: file_hash(name) for name in FILES},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Record a new verified release.")
    args = parser.parse_args()
    record = release_record()
    if args.write:
        MANIFEST.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    elif json.loads(MANIFEST.read_text(encoding="utf-8")) != record:
        raise SystemExit("Release files changed. Rerun evaluation and record a new verified release.")
    print("Forecast release passed the one-week MAE threshold and file checks.")
