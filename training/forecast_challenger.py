"""Experimental forecasting candidates; never writes production artifacts."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor

from training.backtest import rolling_windows, split_fold
from training.random_forest import TARGET, errors

KEYS = ["StockCode", "week_start"]
LAGS = (1, 2, 3, 4, 8, 12)


def candidate_features(frame):
    """Use only prior observations; unavailable long histories stay missing."""
    result = frame.sort_values(KEYS).copy()
    groups = result.groupby("StockCode", sort=False)
    for lag in LAGS:
        elapsed = result["week_start"] - groups["week_start"].shift(lag)
        result[f"history_{lag}"] = groups[TARGET].shift(lag).where(
            elapsed.eq(pd.Timedelta(weeks=lag))
        )
    for window in (4, 8, 12):
        columns = []
        for lag in range(1, window + 1):
            elapsed = result["week_start"] - groups["week_start"].shift(lag)
            columns.append(groups[TARGET].shift(lag).where(
                elapsed.eq(pd.Timedelta(weeks=lag))
            ))
        history = pd.concat(columns, axis=1)
        complete = history.notna().all(axis=1)
        result[f"mean_{window}"] = history.mean(axis=1).where(complete)
        result[f"std_{window}"] = history.std(axis=1).where(complete)
        result[f"zero_{window}"] = history.eq(0).mean(axis=1).where(complete)
    result["trend"] = result["history_1"] - result["history_4"]
    return result


FEATURES = [
    *(f"history_{lag}" for lag in LAGS),
    *(f"{stat}_{window}" for window in (4, 8, 12)
      for stat in ("mean", "std", "zero")),
    "trend", "month", "iso_week",
]


def candidates():
    for depth in (8, 14):
        yield f"forest_{depth}", RandomForestRegressor(
            n_estimators=100, max_depth=depth, min_samples_leaf=8,
            n_jobs=2, random_state=42,
        )
    for leaves in (15, 31):
        yield f"hist_gradient_{leaves}", HistGradientBoostingRegressor(
            max_leaf_nodes=leaves, max_iter=150, learning_rate=0.05,
            early_stopping=False, random_state=42,
        )


def evaluate_fold(prefix):
    enriched = candidate_features(prefix)
    train, validation, test = split_fold(enriched)
    baseline = validation["previous_4_mean"].to_numpy()
    best = (errors(validation[TARGET], baseline)["mae"], "moving_average", 0.0, None)
    trials = []
    for name, model in candidates():
        model.fit(train[FEATURES], train[TARGET])
        predicted = model.predict(validation[FEATURES]).clip(min=0)
        for weight in (0.25, 0.5, 0.75, 1.0):
            mixed = weight * predicted + (1 - weight) * baseline
            metrics = errors(validation[TARGET], mixed)
            trials.append({"model": name, "weight": weight, **metrics})
            if metrics["mae"] < best[0]:
                best = (metrics["mae"], name, weight, model)
    _, name, weight, model = best
    result = test[KEYS + [TARGET]].copy()
    result["moving_average"] = test["previous_4_mean"]
    result["candidate"] = result["moving_average"]
    if model is not None:
        training = pd.concat([train, validation])
        model.fit(training[FEATURES], training[TARGET])
        estimates = model.predict(test[FEATURES]).clip(min=0)
        result["candidate"] = weight * estimates + (1 - weight) * result["moving_average"]
    if not np.isfinite(result[["candidate", "moving_average"]]).all().all():
        raise ValueError("Non-finite forecasts")
    return result, pd.DataFrame(trials), {"model": name, "weight": weight}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--folds", type=int, default=3)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    predictions, trials, choices = [], [], []
    for fold, _, prefix in rolling_windows(args.source, args.folds):
        rows, search, selected = evaluate_fold(prefix)
        predictions.append(rows.assign(fold=fold))
        trials.append(search.assign(fold=fold))
        choices.append({"fold": fold, **selected})
    joined = pd.concat(predictions, ignore_index=True)
    joined.to_csv(args.output / "predictions.csv", index=False)
    pd.concat(trials).to_csv(args.output / "validation.csv", index=False)
    pd.DataFrame(choices).to_csv(args.output / "choices.csv", index=False)
    summary = pd.DataFrame([
        {"model": name, "rows": len(joined), **errors(joined[TARGET], joined[name])}
        for name in ("moving_average", "candidate")
    ])
    summary.to_csv(args.output / "summary.csv", index=False)
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
