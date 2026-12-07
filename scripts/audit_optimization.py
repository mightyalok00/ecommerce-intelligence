"""Audit paired retrospective predictions; never promote a serving artifact."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, root_mean_squared_error

KEYS = ["fold", "StockCode", "week_start"]
TARGET = "units_sold"


def load_predictions(path, name):
    frame = pd.read_csv(path, dtype={"StockCode": str})
    columns = KEYS + [TARGET, "moving_average", "candidate"]
    if frame.empty or not set(columns) <= set(frame):
        raise ValueError(f"{path}: missing required predictions")
    frame = frame[columns].copy()
    if frame[KEYS].isna().any().any() or frame.duplicated(KEYS).any():
        raise ValueError(f"{path}: missing or duplicate test keys")
    if not np.isfinite(frame[[TARGET, "moving_average", "candidate"]]).all().all():
        raise ValueError(f"{path}: nonfinite predictions")
    if (frame[["moving_average", "candidate"]] < 0).any().any():
        raise ValueError(f"{path}: negative forecast")
    return frame.rename(columns={"candidate": name})


def audit(ml, dl):
    paired = ml.merge(dl, on=KEYS, how="outer", validate="one_to_one",
                      suffixes=("", "_dl"), indicator=True)
    if not paired["_merge"].eq("both").all():
        raise ValueError("Forecast test keys differ")
    for column in (TARGET, "moving_average"):
        if not np.allclose(paired[column], paired[f"{column}_dl"], rtol=0, atol=1e-8):
            raise ValueError(f"Forecast reference differs: {column}")
    actual = paired[TARGET]
    def score(values):
        return {"mae": float(mean_absolute_error(actual, values)),
                "rmse": float(root_mean_squared_error(actual, values))}
    baseline = score(paired["moving_average"])
    results = []
    # Prespecified weights are descriptive only; no winner is selected on test.
    for name, values in (
        ("moving_average", paired["moving_average"]),
        ("ml", paired["ml"]),
        ("dl", paired["dl"]),
        ("equal_blend", 0.5 * paired["ml"] + 0.5 * paired["dl"]),
    ):
        metrics = score(values)
        results.append({"model": name, **metrics,
                        "mae_below_baseline": metrics["mae"] < baseline["mae"],
                        "rmse_no_worse": metrics["rmse"] <= baseline["rmse"],
                        "mae_target": metrics["mae"] <= 0.95 * baseline["mae"],
                        "rmse_target": metrics["rmse"] <= 0.95 * baseline["rmse"]})
    return {"rows": len(paired), "folds": int(paired["fold"].nunique()),
            "paired_coverage": 1.0, "results": results,
            "promotion": "hold",
            "reason": "Retrospective fold-specific estimates; no fixed deployable bundle, independent data or operational gates."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ml", type=Path, required=True)
    parser.add_argument("--dl", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = audit(load_predictions(args.ml, "ml"), load_predictions(args.dl, "dl"))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
