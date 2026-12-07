"""Log frozen forecasts before outcomes arrive and score them on matched actuals."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import tempfile

import numpy as np
import pandas as pd

from app.forecasting import ARTIFACTS, MODEL_VERSIONS, ROOT, forecast_batch
from scripts import evaluate_fresh_forecast as fresh

CANDIDATE_VERSION = "volume-median-v1"
MODELS = ("lstm", "candidate", "moving_average", "last_week")
KEYS = ["StockCode", "origin", "target"]
WEEK = pd.Timedelta(weeks=1)


def capture(weekly, origin, recorded_at):
    """Capture one origin from four consecutive observations per eligible product."""
    first_target = origin + WEEK
    if origin.dayofweek != 0 or first_target < fresh.FIRST_UNSEEN_WEEK:
        raise ValueError("The origin must be a Monday with a prospective target on or after 2011-12-12.")
    if weekly.week_start.max() > origin:
        raise ValueError("History includes weeks after the forecast origin.")
    if recorded_at.tzinfo is None or recorded_at.astimezone(timezone.utc).date() != first_target.date():
        raise ValueError("Capture on the first target Monday (UTC) after the origin week closes.")
    weeks = pd.date_range(origin - 3 * WEEK, origin, freq="7D")
    history = weekly.pivot(index="StockCode", columns="week_start", values="units_sold")
    history = history.reindex(columns=weeks).dropna()
    if history.empty:
        raise ValueError("No product has four consecutive observed weeks through the origin.")
    recent = history.to_numpy()
    incumbent = forecast_batch(recent, origin, "LSTM", len(fresh.HORIZONS))
    candidate = fresh.high_volume_forecast(recent)
    average = recent.mean(axis=1)
    frames = [
        pd.DataFrame({
            "StockCode": history.index, "origin": origin, "target": origin + h * WEEK,
            "horizon": h, "lstm": incumbent[:, h - 1], "candidate": candidate,
            "moving_average": average, "last_week": recent[:, -1],
        })
        for h in fresh.HORIZONS
    ]
    recorded = pd.concat(frames, ignore_index=True)
    if not np.isfinite(recorded[list(MODELS)]).all().all() or recorded[list(MODELS)].lt(0).any().any():
        raise ValueError("A model returned non-finite or negative units.")
    return recorded


def write_snapshot(destination, forecasts, raw_history, recorded_at):
    """Publish a complete snapshot without replacing an existing file."""
    source_files = (
        Path(__file__), Path(fresh.__file__), ROOT / "app/forecasting.py",
        ARTIFACTS / "weekly_lstm_v1.keras", ARTIFACTS / "weekly_lstm_scaler_v1.joblib",
    )
    payload = {
        "schema_version": 1,
        "recorded_at": recorded_at.isoformat(),
        "history_sha256": hashlib.sha256(raw_history).hexdigest(),
        "incumbent_version": MODEL_VERSIONS["LSTM"],
        "candidate_version": CANDIDATE_VERSION,
        "file_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in source_files},
        "forecasts": json.loads(forecasts.to_json(orient="records", date_format="iso")),
    }
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        staged = Path(tmp) / "snapshot.json"
        staged.write_text(json.dumps(payload, allow_nan=False), encoding="utf-8")
        os.link(staged, destination)


def read_snapshot(path):
    payload = json.loads(path.read_text(encoding="utf-8"))
    identity = (payload["schema_version"], payload["candidate_version"], payload["incumbent_version"])
    if identity != (1, CANDIDATE_VERSION, MODEL_VERSIONS["LSTM"]):
        raise ValueError(f"Incompatible forecast snapshot: {path}")
    timestamp = datetime.fromisoformat(payload["recorded_at"])
    if timestamp.tzinfo is None:
        raise ValueError(f"Forecast snapshot timestamp must include a time zone: {path}")
    timestamp = timestamp.astimezone(timezone.utc)
    frame = pd.DataFrame(payload["forecasts"])
    for field in ("origin", "target"):
        frame[field] = pd.to_datetime(frame[field])
    if (frame.empty or frame["origin"].nunique() != 1
            or not frame["origin"].dt.dayofweek.eq(0).all()
            or not frame["target"].ge(fresh.FIRST_UNSEEN_WEEK).all()
            or not frame["horizon"].isin(fresh.HORIZONS).all()
            or not frame["target"].eq(frame["origin"] + pd.to_timedelta(frame["horizon"] * 7, unit="D")).all()
            or timestamp.date() != frame["target"].min().date()
            or not np.isfinite(frame[list(MODELS)]).all().all()
            or frame[list(MODELS)].lt(0).any().any()):
        raise ValueError(f"Invalid logged forecasts: {path}")
    return frame, payload["file_sha256"]


def score_snapshots(paths, actuals):
    """Join original predictions to actuals, keeping missing sales unscored."""
    frames, manifests = zip(*(read_snapshot(path) for path in paths), strict=True)
    if any(manifest != manifests[0] for manifest in manifests[1:]):
        raise ValueError("Forecast snapshots use different model or code hashes.")
    forecasts = pd.concat(frames, ignore_index=True)
    if forecasts.duplicated(KEYS).any():
        raise ValueError("Forecast snapshots contain overlapping product, origin and target keys.")
    matches = forecasts.merge(
        actuals.rename(columns={"week_start": "target", "units_sold": "actual"}),
        on=["StockCode", "target"], how="inner", validate="many_to_one",
    )
    counts = matches.groupby("horizon").size().reindex(fresh.HORIZONS, fill_value=0)
    logged = forecasts.groupby("horizon").size().reindex(fresh.HORIZONS, fill_value=0)
    results = fresh.summarize_matched_forecasts(matches, counts)
    for h, record in results.items():
        record["logged_forecasts"] = int(logged[int(h)])
        record["awaiting_actuals"] = int(logged[int(h)] - counts[int(h)])
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    log = commands.add_parser("log", help="Create a new forecast snapshot")
    log.add_argument("history", type=Path)
    log.add_argument("--origin", required=True, type=pd.Timestamp)
    log.add_argument("--output", required=True, type=Path)
    score = commands.add_parser("score", help="Score saved snapshots against observed sales")
    score.add_argument("actuals", type=Path)
    score.add_argument("snapshots", nargs="+", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "log":
            raw_history = args.history.read_bytes()
            recorded_at = datetime.now(timezone.utc)
            forecasts = capture(fresh.read_sales(raw_history), args.origin, recorded_at)
            write_snapshot(args.output, forecasts, raw_history, recorded_at)
            print(f"Saved {len(forecasts)} forecasts to {args.output}")
        else:
            actual_bytes = args.actuals.read_bytes()
            results = score_snapshots(args.snapshots, fresh.read_sales(actual_bytes))
            print(json.dumps({
                "candidate_version": CANDIDATE_VERSION,
                "incumbent_version": MODEL_VERSIONS["LSTM"],
                "actuals_sha256": hashlib.sha256(actual_bytes).hexdigest(),
                "forecast": results,
                "all_accuracy_gates_pass": all(row.get("accuracy_gate") is True for row in results.values()),
                "production_promotion": False,
            }, indent=2, allow_nan=False))
    except (OSError, TypeError, ValueError, KeyError) as error:
        parser.exit(2, f"{error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
