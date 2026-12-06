"""Read-only robustness audit. Synthetic inputs are not accuracy evidence."""
import argparse
import hashlib
import json
import platform
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import load

from app.adaptive_engine import bounds
from app.adaptive_serving import frozen_recommender, segment_snapshot, FEATURES
from app.forecasting import ARTIFACTS, ROOT, forecast_batch, weekly_demand
from app.monitoring import input_shift
from app.multiobjective import sparse_sales_forecast
from scripts.evaluate_fresh_forecast import read_sales
from scripts.evaluate_retailgpt_rag import evaluate
from app.retailgpt import REPORTS, KNOWLEDGE
from app.retailgpt_rag import get_index
from training.recommender import recommend


def hashes():
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(ARTIFACTS.iterdir()) if p.suffix in {".keras", ".joblib"}}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def forecast_stress():
    histories = np.array([[0, 0, 0, 0], [0, 0, 0, 10], [10, 0, 10, 0],
                          [1, 2, 4, 8], [100, 100, 100, 100],
                          [0, 0, 0, 10000], [10000, 1, 0, 1]], dtype=float)
    origin = pd.Timestamp("2020-01-06")
    output = {}
    for method in ("Last week", "Random Forest", "LSTM"):
        def run():
            return forecast_batch(histories.copy(), origin, method, 8)
        reference = run()
        require(reference.shape == (len(histories), 8), "Wrong forecast shape")
        require(np.isfinite(reference).all() and (reference >= 0).all(), "Invalid forecasts")
        timings = []
        for _ in range(5):
            start = time.perf_counter()
            result = run()
            timings.append((time.perf_counter()-start)*1000)
            require(np.allclose(result, reference), "Nonrepeatable prediction")
        with ThreadPoolExecutor(max_workers=2) as pool:
            concurrent = list(pool.map(lambda _: run(), range(2)))
        require(all(np.allclose(x, reference) for x in concurrent), "Concurrent result mismatch")
        output[method] = {"histories": len(histories), "horizons": 8,
                          "finite_predictions": int(reference.size),
                          "maximum_prediction": float(reference.max()),
                          "zero_history_prediction": reference[0].tolist(),
                          "warm_batch_median_ms": float(np.median(timings)),
                          "concurrent_calls_passed": len(concurrent)}
    candidate = np.asarray(sparse_sales_forecast(histories))
    require(candidate.shape == (len(histories),) and np.isfinite(candidate).all()
            and (candidate >= 0).all(), "Invalid sparse candidate")
    lo, hi = bounds(candidate, 5)
    require(np.all(lo <= candidate) and np.all(candidate <= hi), "Invalid interval arithmetic")
    output["sparse_candidate"] = {"finite_predictions": int(candidate.size),
                                  "interval_arithmetic_passed": True,
                                  "coverage_measured": False}
    return output


def input_checks():
    header = "StockCode,week_start,units_sold\n"
    cases = ["A,2020-01-07,1\n", "A,2020-01-06,-1\n", "A,2020-01-06,inf\n",
             "A,2020-01-06,\n", "A,2020-01-06,1\nA,2020-01-06,2\n"]
    rejected = 0
    for case in cases:
        try:
            read_sales((header+case).encode())
        except ValueError:
            rejected += 1
    require(rejected == len(cases), "Invalid CSV accepted")
    return {"invalid_inputs_rejected": rejected, "cases": len(cases)}


def segment_stress():
    original = segment_snapshot()
    customers = pd.read_csv(REPORTS / "customer_segments.csv")
    model = load(ARTIFACTS / "customer_kmeans_v1.joblib")
    features = customers[FEATURES].copy()
    labels = model.predict(features)
    shifted = features.copy()
    shifted["monetary"] *= 1.25
    changed = model.predict(shifted)
    require(len(labels) == len(original), "Missing segmentation rows")
    return {"historical_customers": len(labels),
            "historical_outliers": int(original.outlier.sum()),
            "historical_ambiguous": int(original.ambiguous.sum()),
            "synthetic_monetary_increase": 0.25,
            "assignment_change_fraction": float(np.mean(labels != changed))}


def recommendation_stress():
    model = frozen_recommender()
    known = sorted(model["history"], key=str)[:20]
    unknown = "__validation_unknown_customer__"
    require(unknown not in model["history"], "Unknown ID collision")
    catalog = set(model["products"])
    count = 0
    for customer in [*known, unknown]:
        ranked = recommend(model, str(customer), 10)
        codes = [r["stock_code"] for r in ranked]
        require(0 < len(codes) <= 10 and len(codes) == len(set(codes))
                and set(codes) <= catalog
                and not set(codes) & set(model["history"].get(str(customer), ())),
                "Invalid recommendation output")
        count += len(codes)
    return {"known_customers": len(known), "unknown_customers": 1,
            "valid_recommendations": count, "future_accuracy_measured": False}


def drift_check():
    weekly = weekly_demand()
    baseline = weekly.week_start.max()-pd.Timedelta(weeks=4)
    result = input_shift(weekly, baseline)
    require(result is not None, "No matched historical drift cohort")
    return {k: str(v.date()) if isinstance(v, pd.Timestamp) else v for k, v in result.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    before = hashes()
    require(len(before) == 5, "Unexpected artifact count")
    report = {"evidence_type": "synthetic robustness and retrospective diagnostics",
              "independent_accuracy": "not measured; new outcomes required",
              "python": platform.python_version(),
              "forecast": forecast_stress(), "input_validation": input_checks(),
              "segmentation": segment_stress(), "recommendations": recommendation_stress(),
              "historical_drift": drift_check(),
              "rag_existing_benchmark": evaluate(get_index(REPORTS, KNOWLEDGE), False),
              "hosted_llm_accuracy": "not measured; no provider calls",
              "artifact_sha256": before, "production_promotion": False}
    require(before == hashes(), "Artifact changed during validation")
    payload = json.dumps(report, indent=2, allow_nan=False)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload+"\n", encoding="utf-8")
    print(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
