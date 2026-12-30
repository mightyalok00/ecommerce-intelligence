"""Run from the repository root with python -m scripts.track_quality."""
import csv
import hashlib
import json
import os
from pathlib import Path

from app.forecast_quality import MODELS, evaluate


def main():
    import mlflow
    source = Path("reports/lstm_test_predictions.csv")
    out = Path("quality-output")
    out.mkdir(exist_ok=True)
    with source.open(encoding="utf-8-sig", newline="") as stream:
        report = evaluate(csv.DictReader(stream))
    report["sha256"] = hashlib.sha256(source.read_bytes()).hexdigest()
    report["runs"] = {}
    mlflow.set_tracking_uri("sqlite:///quality-output/runs.db")
    mlflow.set_experiment("retail-weekly-holdout")
    for model in MODELS:
        with mlflow.start_run(run_name=model) as run:
            mlflow.log_params(dict(model=model, horizon_weeks=1, rows=report["count"],
                                   source_sha256=report["sha256"], dataset=source.name))
            mlflow.set_tag("evaluation", "historical replay")
            mlflow.log_metrics(report["overall"][model])
            for step, row in enumerate(report["weekly"].values()):
                mlflow.log_metrics({"weekly_" + k: v for k, v in row["metrics"][model].items()}, step=step)
            report["runs"][model] = run.info.run_id
        saved = mlflow.get_run(run.info.run_id)
        if saved.info.status != "FINISHED" or saved.data.metrics["mae"] != report["overall"][model]["mae"]:
            raise RuntimeError("Tracking verification failed")
    (out / "summary.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    lines = ["# Forecast monitoring | historical replay", "", f"{report['count']:,} labelled product-weeks", "",
             "| Method | MAE | RMSE | Signed bias |", "|---|---:|---:|---:|"]
    for name, score in report["overall"].items():
        lines.append(f"| {name} | {score['mae']:.3f} | {score['rmse']:.3f} | {score['bias']:.3f} |")
    lines.extend(["", "## Weekly checks", ""])
    for week, row in report["weekly"].items():
        status = "Review" if row["review"] else "OK"
        lines.append(f"- {week} · {status} · LSTM MAE {row['metrics']['lstm']['mae']:.2f} vs last week {row['metrics']['last_week']['mae']:.2f}")
        if row["review"] and os.getenv("GITHUB_ACTIONS"):
            print(f"::warning::LSTM MAE exceeded baseline for {week}")
    summary = "\n".join(lines) + "\n"
    print(summary)
    if os.getenv("GITHUB_STEP_SUMMARY"):
        Path(os.environ["GITHUB_STEP_SUMMARY"]).write_text(summary, encoding="utf-8")


if __name__ == "__main__":
    main()
