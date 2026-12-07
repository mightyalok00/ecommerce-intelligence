"""Score frozen forecast models against a supplied weekly sales export."""

import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import pandas as pd

from app.adaptive_engine import scores
from app.forecasting import ARTIFACTS, MODEL_VERSIONS, ROOT, forecast_batch
from app.multiobjective import sparse_sales_forecast

FIRST_UNSEEN_WEEK = pd.Timestamp("2011-12-12")
HORIZONS = range(1, 9)
MIN_ASSESSMENT_ORIGINS = 2
COLUMNS = ["StockCode", "week_start", "units_sold"]
HIGH_VOLUME_CUTOFF = 64.75


def high_volume_forecast(recent):
    """Apply the frozen high-volume challenger documented in the forecast report."""
    average = recent.mean(axis=1)
    return np.where(average > HIGH_VOLUME_CUTOFF, np.median(recent, axis=1), average)


CANDIDATES = {
    "sparse-sales": sparse_sales_forecast,
    "volume-median-v1": high_volume_forecast,
}


def read_sales(contents):
    weekly = pd.read_csv(io.BytesIO(contents), dtype={"StockCode": "string"})
    if weekly.empty or not set(COLUMNS).issubset(weekly.columns):
        raise ValueError("Provide a CSV with StockCode, week_start and units_sold.")
    weekly = weekly[COLUMNS].copy()
    weekly["StockCode"] = weekly["StockCode"].str.strip()
    weekly["week_start"] = pd.to_datetime(weekly["week_start"], format="%Y-%m-%d", errors="coerce")
    weekly["units_sold"] = pd.to_numeric(weekly["units_sold"], errors="coerce")
    if (
        weekly["StockCode"].fillna("").eq("").any()
        or not weekly["week_start"].dt.dayofweek.eq(0).all()
        or not np.isfinite(weekly["units_sold"]).all()
        or weekly["units_sold"].lt(0).any()
        or weekly.duplicated(["StockCode", "week_start"]).any()
    ):
        raise ValueError("Use unique product-week rows, Monday dates and finite nonnegative units.")
    return weekly


def evaluate(weekly, first_target, candidate_name="sparse-sales"):
    predict_candidate = CANDIDATES[candidate_name]
    if pd.isna(first_target) or first_target.dayofweek != 0 or first_target < FIRST_UNSEEN_WEEK:
        raise ValueError("Choose a Monday assessment start on or after 2011-12-12.")
    pivot = weekly.pivot(index="StockCode", columns="week_start", values="units_sold")
    weeks = pd.date_range(weekly.week_start.min(), weekly.week_start.max(), freq="7D")
    pivot = pivot.reindex(columns=weeks)
    eligible_rows = dict.fromkeys(HORIZONS, 0)
    paired = {h: [] for h in HORIZONS}

    for start in range(4, len(weeks)):
        if weeks[start] < first_target:
            continue
        targets = pivot.iloc[:, start:start + len(HORIZONS)]
        history = pivot.iloc[:, start - 4:start].dropna()
        for h, observed in enumerate(targets.notna().sum(axis=0), start=1):
            eligible_rows[h] += int(observed)
        if history.empty:
            continue
        recent = history.to_numpy()
        incumbent = forecast_batch(recent, weeks[start - 1], "LSTM", targets.shape[1])
        candidate = predict_candidate(recent)
        moving_average = recent.mean(axis=1)
        for h, target in enumerate(targets.columns, start=1):
            actual = targets.loc[history.index, target].dropna()
            if actual.empty:
                continue
            idx = history.index.get_indexer(actual.index)
            paired[h].append(pd.DataFrame({
                "origin": weeks[start - 1], "target": target, "actual": actual.to_numpy(),
                "lstm": incumbent[idx, h - 1], "candidate": candidate[idx],
                "moving_average": moving_average[idx], "last_week": recent[idx, -1],
            }))

    frames = [part.assign(horizon=h) for h, parts in paired.items() for part in parts]
    matched = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=["horizon"])
    return summarize_matched_forecasts(matched, eligible_rows)


def summarize_matched_forecasts(matched, observed_rows):
    """Apply the same accuracy gates to retrospective or logged forecasts."""
    results = {}
    for h in HORIZONS:
        frame = matched.loc[matched["horizon"].eq(h)]
        if frame.empty:
            results[str(h)] = {
                "status": "insufficient_data", "paired_rows": 0,
                "observed_rows": int(observed_rows[h]),
            }
            continue
        metrics = {name: scores(frame.actual, frame[name])
                   for name in ("candidate", "lstm", "moving_average", "last_week")}
        candidate, lstm, average = (metrics[name] for name in ("candidate", "lstm", "moving_average"))
        passes = candidate["mae"] <= lstm["mae"] and candidate["rmse"] <= lstm["rmse"]
        if h == 1:
            passes = (
                candidate["mae"] <= 0.95 * lstm["mae"] and candidate["rmse"] <= lstm["rmse"]
                and candidate["mae"] < average["mae"] and candidate["rmse"] <= average["rmse"]
            )
        origins = int(frame.origin.nunique())
        results[str(h)] = {
            "status": "scored" if origins >= MIN_ASSESSMENT_ORIGINS else "insufficient_origins",
            "origins": origins, "paired_rows": len(frame), "observed_rows": int(observed_rows[h]),
            "excluded_missing_history": int(observed_rows[h]) - len(frame),
            "first_target": str(frame.target.min().date()),
            "last_target": str(frame.target.max().date()),
            "matched_incumbent_coverage": 1.0,
            "accuracy_gate": bool(passes) if origins >= MIN_ASSESSMENT_ORIGINS else None,
            "metrics": metrics,
        }
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("weekly_sales", type=Path)
    parser.add_argument("--first-target", required=True, help="First assessment Monday (YYYY-MM-DD)")
    parser.add_argument(
        "--candidate", choices=CANDIDATES, default="sparse-sales",
        help="Frozen candidate to compare against the released LSTM and four-week mean.",
    )
    args = parser.parse_args()
    try:
        contents = args.weekly_sales.read_bytes()
        first_target = pd.to_datetime(args.first_target, format="%Y-%m-%d")
        results = evaluate(read_sales(contents), first_target, args.candidate)
    except (OSError, ValueError) as error:
        parser.exit(2, f"{error}\n")

    provenance_files = [
        Path(__file__), ROOT / "app" / "multiobjective.py", ROOT / "app" / "forecasting.py",
        ARTIFACTS / "weekly_lstm_v1.keras", ARTIFACTS / "weekly_lstm_scaler_v1.joblib",
    ]
    print(json.dumps({
        "input_sha256": hashlib.sha256(contents).hexdigest(),
        "first_requested_target": args.first_target,
        "candidate_version": args.candidate,
        "incumbent_version": MODEL_VERSIONS["LSTM"],
        "file_sha256": {path.resolve().relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
                        for path in provenance_files},
        "forecast": results,
        "all_accuracy_gates_pass": all(item.get("accuracy_gate") is True for item in results.values()),
        "production_promotion": False,
    }, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
