"""Retrospective frozen-artifact multi-horizon benchmark; never fits base models."""
import json
import time

import numpy as np
import pandas as pd

from app.forecasting import weekly_demand, forecast_batch
from app.multiobjective import evaluate_horizon, sparse_sales_forecast
from app.adaptive_serving import recommendation_audit

METHODS = ("Last week", "Random Forest", "LSTM")


def prediction_frames():
    pivot = weekly_demand().pivot(index="StockCode", columns="week_start", values="units_sold").sort_index(axis=1)
    weeks = pivot.columns
    rows = {h: [] for h in range(1, 9)}
    # Frozen models were fitted/selected before the final eight target weeks.
    # Longer horizons have insufficient disjoint origins in this snapshot.
    for start in range(len(weeks)-8, len(weeks)):
        history = pivot.iloc[:, start-4:start].dropna()
        if history.empty:
            continue
        targets = pivot.loc[history.index].iloc[:, start:]
        recent = history.to_numpy()
        volume = recent.mean(axis=1)
        zero_weeks = (recent == 0).sum(axis=1)
        sparse_forecast = sparse_sales_forecast(recent)
        estimates = [forecast_batch(recent, weeks[start-1], m, targets.shape[1]) for m in METHODS]
        for h in range(1, targets.shape[1]+1):
            valid = targets.iloc[:, h-1].notna().to_numpy()
            if not valid.any():
                continue
            rows[h].append(pd.DataFrame({
                "origin": weeks[start-1], "target": weeks[start+h-1],
                "actual": targets.iloc[:, h-1].to_numpy()[valid],
                "volume": volume[valid],
                "moving_average": volume[valid],
                "sparse_sales": sparse_forecast[valid],
                "zero_weeks": zero_weeks[valid],
                **{name: values[valid,h-1] for name,values in zip(("baseline","forest","lstm"),estimates)},
            }))
    return {h: pd.concat(parts,ignore_index=True) for h,parts in rows.items() if parts}


def main():
    start = time.perf_counter()
    frames = prediction_frames()
    results = {str(h): evaluate_horizon(f,h) for h,f in frames.items()}
    print(json.dumps({"forecast": results, "recommendation": recommendation_audit(),
                      "production_promotion": False,
                      "benchmark_seconds": time.perf_counter()-start}, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
