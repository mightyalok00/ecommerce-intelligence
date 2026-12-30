"""Retail lifecycle commands. Run from the repository root."""
import argparse
import csv
import hashlib
import json
import math
import os
from datetime import date, timedelta
from pathlib import Path

from app.forecast_quality import evaluate, monitor

NAME = "retail-weekly-demand"
FILES = ["weekly_lstm_v1.keras", "weekly_lstm_scaler_v1.joblib"]
OUT = Path("quality-output")
POLICY = json.loads(Path("reports/forecast_release.json").read_text())
REFERENCE = Path("reports/lstm_test_predictions.csv")


def verify(folder):
    for name in FILES:
        expected = next(v["artifacts/" + name] for v in POLICY.values()
                        if isinstance(v, dict) and "artifacts/" + name in v)
        if hashlib.sha256((folder / name).read_bytes()).hexdigest() != expected:
            raise ValueError("Release checksum mismatch: " + name)


def records(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        required = {"StockCode", "week_start", "units_sold", "last_week", "random_forest", "lstm"}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError("Missing forecast columns")
        rows = list(reader)
    for row in rows:
        week = date.fromisoformat(row["week_start"])
        if week.isoformat() != row["week_start"] or week.weekday() or not row["StockCode"].strip():
            raise ValueError("Expected a product and ISO Monday")
        for field in required - {"StockCode", "week_start"}:
            value = float(row[field])
            if value < 0 or not math.isfinite(value):
                raise ValueError("Invalid " + field)
    evaluate(rows)
    return rows


def gate(score):
    metrics = score["overall"]
    base = metrics["last_week"]["mae"]
    return (base > 0 and 100 * (1 - metrics["lstm"]["mae"] / base)
            >= POLICY["minimum_improvement_percent"]
            and not any(x["review"] or x["drift"] for x in score["weekly"].values()))


def history(values):
    if not isinstance(values, list) or len(values) != 4 or any(
            type(x) not in (int, float) or not 0 <= x <= 1000000 for x in values):
        raise ValueError("Provide four weekly unit counts from 0 to 1000000")
    return values


def load(folder):
    verify(folder)
    import joblib
    import tensorflow as tf
    import numpy as np
    model = tf.keras.models.load_model(folder / FILES[0], compile=False)
    scaler = joblib.load(folder / FILES[1])

    def predict(values):
        x = scaler.transform(np.asarray(values, dtype=float).reshape(-1, 1))
        y = model(x.reshape(-1, 4, 1).astype("float32"), training=False).numpy()
        result = scaler.inverse_transform(y).ravel().clip(min=0)
        if not np.isfinite(result).all():
            raise ValueError("Non-finite forecast")
        return result
    return predict


def replay(rows, predict):
    import pandas as pd
    series = pd.read_csv("data/processed/weekly_product_demand.csv", dtype={"StockCode": str})
    series["week_start"] = pd.to_datetime(series.week_start)
    lookup = series.set_index(["StockCode", "week_start"]).units_sold
    if not lookup.index.is_unique:
        raise ValueError("Duplicate sales")
    frame = pd.DataFrame(rows)
    dates = pd.to_datetime(frame.week_start)
    def lag(n):
        return lookup.reindex(pd.MultiIndex.from_arrays(
            [frame.StockCode, dates - pd.Timedelta(weeks=n)])).to_numpy()
    import numpy as np
    x = np.column_stack([lag(i) for i in (4, 3, 2, 1)])
    if (not np.isfinite(x).all() or not np.array_equal(lag(0), frame.units_sold.astype(float))
            or not np.array_equal(x[:, -1], frame.last_week.astype(float))):
        raise ValueError("Sales history mismatch")
    result = np.concatenate([predict(x[i:i+1024]) for i in range(0, len(x), 1024)])
    if not np.allclose(result, frame.lstm.astype(float), rtol=0.0001, atol=0.005):
        raise ValueError("Predictions differ from release")
    return float(np.abs(result - lag(0)).mean())


def tracker():
    import mlflow
    OUT.mkdir(exist_ok=True)
    mlflow.set_tracking_uri(os.getenv("RETAIL_TRACKING_URI", "sqlite:///quality-output/runs.db"))
    mlflow.set_experiment("retail-release")
    return mlflow, mlflow.MlflowClient()


def register(rows, score):
    mlflow, client = tracker()
    artifact = Path("artifacts")
    mae = replay(rows, load(artifact))
    with mlflow.start_run(run_name="release-validation") as run:
        mlflow.log_param("revision", os.getenv("GITHUB_SHA", "local"))
        mlflow.log_metric("replayed_mae", mae)
        for file in FILES:
            mlflow.log_artifact(str(artifact / file), artifact_path="bundle")
        mlflow.log_dict(score, "evaluation.json")
        source = mlflow.get_artifact_uri("bundle")
        rid = run.info.run_id
    if not any(m.name == NAME for m in client.search_registered_models(filter_string=f"name = '{NAME}'")):
        client.create_registered_model(NAME)
    version = client.create_model_version(NAME, source, run_id=rid)
    client.set_model_version_tag(NAME, version.version, "eligible", str(gate(score)))
    client.set_registered_model_alias(NAME, "candidate", version.version)
    return version.version, mae


def resolve(client, alias):
    v = client.get_model_version_by_alias(NAME, alias)
    if v.tags.get("eligible") != "True":
        raise ValueError("Quality gate blocked this version")
    folder = Path(client.download_artifacts(v.run_id, "bundle"))
    verify(folder)
    return v, folder


def switch(alias, expected):
    _, client = tracker()
    v, folder = resolve(client, alias)
    if str(v.version) != str(expected):
        raise ValueError("Alias changed. Review the version again.")
    load(folder)([[1, 2, 3, 4]])
    previous = client.get_registered_model(NAME).aliases.get("champion")
    if previous and str(previous) != str(v.version):
        client.set_registered_model_alias(NAME, "previous", previous)
    client.set_registered_model_alias(NAME, "champion", v.version)
    return v.version


def drill():
    OUT.mkdir(exist_ok=True)
    original = os.environ.get("RETAIL_TRACKING_URI")
    try:
        os.environ["RETAIL_TRACKING_URI"] = "sqlite:///" + (OUT / "drill.db").resolve().as_posix()
        rows = records(REFERENCE)
        score = monitor(rows, rows)
        first, _ = register(rows, score)
        switch("candidate", first)
        second, _ = register(rows, score)
        switch("candidate", second)
        switch("previous", first)
        _, client = tracker()
        if resolve(client, "champion")[0].version != first:
            raise RuntimeError("Rollback failed")
        print("Rollback verified", first, second, first)
    finally:
        if original is None:
            os.environ.pop("RETAIL_TRACKING_URI", None)
        else:
            os.environ["RETAIL_TRACKING_URI"] = original


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["check", "promote", "rollback", "drill", "predict"])
    parser.add_argument("--version", type=int)
    args = parser.parse_args()
    if args.action == "drill":
        return drill()
    if args.action in ("promote", "rollback"):
        print(switch("candidate" if args.action == "promote" else "previous", args.version))
        return
    units = history(json.loads(os.getenv("SALES_HISTORY", "[12,18,14,20]")))
    if args.action == "predict":
        _, client = tracker()
        v, path = resolve(client, "champion")
        print(json.dumps(dict(version=v.version, forecast=float(load(path)([units])[0]))))
        return
    rows = records(REFERENCE)
    historical = monitor(rows, rows)
    version, mae = register(rows, historical)
    _, client = tracker()
    v, folder = resolve(client, "candidate")
    if v.version != version:
        raise RuntimeError("Concurrent candidate change")
    value = float(load(folder)([units])[0])
    summary = dict(version=version, replay_mae=mae, forecast=value, history=units,
                   count=len(rows), eligible=gate(historical), weekly=historical["weekly"])
    lines = [f"Historical replay of {len(rows)} rows · MAE {mae:.4f}",
             f"Registry candidate {version} · next-week forecast {value:.3f} units for {units}"]
    paths = sorted(Path("monitoring/outcomes").glob("*.csv"))
    if paths:
        new = [r for path in paths for r in records(path)]
        if min(r["week_start"] for r in new) <= max(historical["weekly"]):
            raise ValueError("Outcomes overlap release holdout")
        summary["outcomes"] = monitor(new, rows)
        for week, item in summary["outcomes"]["weekly"].items():
            lines.append(f"{week} · MAE {item['metrics']['lstm']['mae']:.3f} · drift {item['drift']}")
            if item["review"] or item["drift"]:
                print(f"::warning::Review demand and forecast performance for {week}")
        if date.fromisoformat(max(summary["outcomes"]["weekly"])) < date.today() - timedelta(days=21):
            print("::warning::Latest labelled sales are stale")
    else:
        lines.append("No new labelled outcomes. Historical evidence only.")
    (OUT / "release.json").write_text(json.dumps(summary, indent=2), encoding="utf8")
    print(*lines, sep="\n")
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf8") as page:
            page.write("\n\n".join(lines))


if __name__ == "__main__":
    main()

