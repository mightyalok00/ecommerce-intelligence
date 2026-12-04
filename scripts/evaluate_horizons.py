"""Evaluate the saved inference code over the last eight complete test weeks."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.forecasting import MODEL_VERSIONS, ROOT, forecast_batch, weekly_demand


def evaluate():
    demand = weekly_demand()
    pivot = demand.pivot(index="StockCode", columns="week_start", values="units_sold").sort_index(axis=1)
    weeks = pivot.columns
    rows = []
    for start in range(len(weeks) - 8, len(weeks)):
        targets = pivot.iloc[:, start:].dropna()
        history = pivot.iloc[:, start - 4:start].dropna().loc[lambda frame: frame.index.isin(targets.index)]
        if history.empty:
            continue
        actual = targets.loc[history.index].to_numpy()
        volume = history.mean(axis=1).to_numpy()
        groups = np.where(volume > np.median(volume), "higher", "lower")
        for method in MODEL_VERSIONS:
            estimates = forecast_batch(history.to_numpy(), weeks[start - 1], method, actual.shape[1])
            for step in range(actual.shape[1]):
                error = estimates[:, step] - actual[:, step]
                rows.extend([
                    (method, step + 1, group, len(values), np.abs(values).sum(), np.square(values).sum())
                    for group, values in (
                        ("all", error), ("lower", error[groups == "lower"]), ("higher", error[groups == "higher"])
                    )
                ])
    totals = pd.DataFrame(rows, columns=["model", "horizon", "volume_group", "samples", "absolute_error", "squared_error"])
    totals = totals.groupby(["model", "horizon", "volume_group"], as_index=False).sum()
    totals["mae"] = totals.pop("absolute_error") / totals["samples"]
    totals["rmse"] = np.sqrt(totals.pop("squared_error") / totals["samples"])
    return totals


if __name__ == "__main__":
    result = evaluate()
    result.to_csv(ROOT / "reports/forecast_horizon_metrics.csv", index=False, float_format="%.6f")
    print(result.query("volume_group == 'all'").to_string(index=False))
