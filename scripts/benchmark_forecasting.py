"""Benchmark forecast workloads in a fresh Python process per invocation."""

import argparse
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import sys
from threading import Event, Thread
from time import perf_counter

import numpy as np
import pandas as pd
import psutil

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.forecasting import MODEL_VERSIONS, forecast, forecast_batch
from training import backtest, lstm, random_forest
from training.inputs import read_weekly

DATASET = ROOT / "data/processed/weekly_product_demand.csv"
REPETITIONS = {"features": 20, "train-forest": 3, "train-lstm": 3, "inference": 50}
WARMUPS = {"features": 3, "train-forest": 0, "train-lstm": 0, "inference": 10}
SEED = 42


def measure(operation, repetitions, warmups):
    """Time completed calls and sample process resident memory while they run."""
    process = psutil.Process()
    timings = []
    stop = Event()
    rss_before = process.memory_info().rss
    peak_rss = rss_before

    def sample_memory():
        nonlocal peak_rss
        while not stop.wait(0.005):
            peak_rss = max(peak_rss, process.memory_info().rss)

    sampler = Thread(target=sample_memory, daemon=True)
    sampler.start()
    try:
        for _ in range(warmups):
            operation()
        for _ in range(repetitions):
            start = perf_counter()
            operation()
            timings.append((perf_counter() - start) * 1_000)
    finally:
        stop.set()
        sampler.join()
    return {
        "repetitions": repetitions,
        "warmups": warmups,
        "median_ms": float(np.median(timings)),
        "p95_ms": float(np.quantile(timings, 0.95)),
        "rss_before_mib": rss_before / 2**20,
        "sampled_peak_rss_mib": max(peak_rss, process.memory_info().rss) / 2**20,
    }


def sample_codes(codes, count):
    available = sorted(codes)
    if len(available) < count:
        raise ValueError(f"benchmark needs {count} products, found {len(available)}")
    return sorted(np.random.default_rng(SEED).choice(available, count, replace=False))


def training_case(weekly, workload, product_count, repetitions, warmups):
    codes = sample_codes(weekly["StockCode"].unique(), product_count)
    features = backtest.build_features(weekly.loc[weekly["StockCode"].isin(codes)])
    train, validation, test = backtest.split_fold(features)
    if workload == "train-forest":
        def operation():
            depth, _ = random_forest.select_depth(train, validation)
            random_forest.fit_and_score(train, validation, test, depth)
    else:
        train, validation, test = lstm.prepare_holdout(features, test[lstm.KEYS + ["units_sold"]])

        def operation():
            from tensorflow import keras

            keras.backend.clear_session()
            lstm.fit_lstm(train, validation)

    return {
        "products": product_count, "train_rows": len(train), "validation_rows": len(validation),
        "test_rows": len(test), **measure(operation, repetitions, warmups),
    }


def inference_cases(weekly, batch_size, repetitions, warmups):
    weeks = pd.DatetimeIndex(weekly["week_start"].unique()).sort_values()[-4:]
    matrix = (weekly.loc[weekly["week_start"].isin(weeks)]
              .pivot(index="StockCode", columns="week_start", values="units_sold")
              .reindex(columns=weeks).dropna())
    chosen = sample_codes(matrix.index, batch_size)
    batch = matrix.loc[chosen].to_numpy()
    single = pd.DataFrame({"week_start": weeks, "units_sold": batch[0]})
    cases = []
    for method in MODEL_VERSIONS:
        for horizon in (1, 8):
            for products in (1, batch_size):
                if products == 1:
                    def operation():
                        forecast(single, method, horizon)
                else:
                    def operation():
                        forecast_batch(batch, weeks[-1], method, horizon)
                cases.append({
                    "model": method, "model_version": MODEL_VERSIONS[method],
                    "horizon_weeks": horizon, "products": products,
                    **measure(operation, repetitions, warmups),
                })
    return cases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workload", choices=REPETITIONS)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--products", type=int, help="training sample size or inference batch size")
    parser.add_argument("--repetitions", type=int, help="override the default measured repetitions")
    args = parser.parse_args()
    workload = args.workload
    repetitions = REPETITIONS[workload] if args.repetitions is None else args.repetitions
    products = (1000 if workload == "inference" else 128) if args.products is None else args.products
    if repetitions < 1 or products < 2:
        parser.error("repetitions must be positive and products must be at least two")
    if args.output.exists():
        parser.error("choose a new output file")
    weekly = read_weekly(DATASET, features=())
    warmups = WARMUPS[workload]
    if workload == "features":
        cases = [measure(lambda: backtest.build_features(weekly), repetitions, warmups)]
    elif workload == "inference":
        cases = inference_cases(weekly, products, repetitions, warmups)
    else:
        cases = [training_case(weekly, workload, products, repetitions, warmups)]

    with DATASET.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    record = {
        "workload": workload,
        "host": {
            "os": platform.platform(), "processor": platform.processor(),
            "logical_cores": psutil.cpu_count(), "physical_cores": psutil.cpu_count(logical=False),
            "ram_mib": round(psutil.virtual_memory().total / 2**20),
        },
        "environment": {
            "python": platform.python_version(),
            "dependencies": {name: version(name) for name in ("numpy", "pandas", "scikit-learn", "tensorflow", "keras", "psutil")},
            "tensorflow_threads": {
                name: os.getenv(name) for name in ("TF_NUM_INTRAOP_THREADS", "TF_NUM_INTEROP_THREADS")
            },
        },
        "fixture": {"rows": len(weekly), "products": weekly["StockCode"].nunique(),
                    "sha256": digest, "sampling_seed": SEED},
        "cases": cases,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(record, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(args.output)


if __name__ == "__main__":
    main()
