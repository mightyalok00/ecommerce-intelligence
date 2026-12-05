"""Tune one-week Random Forest forecasts on rolling validation windows."""

from itertools import product

import pandas as pd

from . import random_forest as forest
from .backtest import rolling_windows, split_fold, summarize
from .baselines import MOVING_AVERAGE
from .inputs import TrainingInputError

DEPTHS = (8, 14)
LEAF_SIZES = (8, 4)
FEATURE_FRACTIONS = (1.0, 0.6)
TUNED = "tuned_random_forest"
MODELS = ("last_week", MOVING_AVERAGE, TUNED)


def select_candidate(train, validation):
    """Fit eight candidates and select the lowest validation MAE."""
    train_x, train_y = train[forest.FEATURES], train[forest.TARGET]
    validation_x, validation_y = validation[forest.FEATURES], validation[forest.TARGET]
    candidates = []
    for depth, leaf_size, max_features in product(DEPTHS, LEAF_SIZES, FEATURE_FRACTIONS):
        estimator = forest.make_forest(depth, min_samples_leaf=leaf_size, max_features=max_features)
        estimator.fit(train_x, train_y)
        metrics = forest.errors(validation_y, estimator.predict(validation_x))
        candidates.append({
            "max_depth": depth,
            "min_samples_leaf": leaf_size,
            "max_features": max_features,
            "validation_mae": metrics["mae"],
            "validation_rmse": metrics["rmse"],
        })
    selected = min(candidates, key=lambda row: row["validation_mae"])
    return selected, pd.DataFrame([dict(row, selected=row is selected) for row in candidates])


def evaluate_fold(prefix):
    train, validation, test = split_fold(prefix)
    selected, search = select_candidate(train, validation)
    _, predictions, _ = forest.fit_and_score(
        train, validation, test, selected["max_depth"],
        min_samples_leaf=selected["min_samples_leaf"], max_features=selected["max_features"],
    )
    predictions = predictions.rename(columns={"random_forest": TUNED})
    predictions[MOVING_AVERAGE] = test["previous_4_mean"]
    window = {
        "train_end": train["week_start"].max().date().isoformat(),
        "validation_start": validation["week_start"].min().date().isoformat(),
        "validation_end": validation["week_start"].max().date().isoformat(),
        "test_start": test["week_start"].min().date().isoformat(),
        "test_end": test["week_start"].max().date().isoformat(),
        "test_rows": len(test),
        **selected,
    }
    return predictions, search, window


def run_forest_tuning(source, output, folds):
    predictions, search_rows, fold_rows, windows = [], [], [], []
    for fold, cutoff, prefix in rolling_windows(source, folds):
        print(f"Tuning fold {fold}/{folds} through {cutoff.date()}", flush=True)
        try:
            estimates, search, window = evaluate_fold(prefix)
        except TrainingInputError as error:
            raise TrainingInputError(f"{source}: fold {fold}: {error}") from error
        predictions.append(estimates.assign(fold=fold))
        search_rows.append(search.assign(fold=fold))
        fold_rows.append(summarize(estimates, MODELS).assign(fold=fold))
        windows.append({"fold": fold, **window})

    joined = pd.concat(predictions, ignore_index=True)
    joined.to_csv(output / "forest_tuning_predictions.csv", index=False)
    pd.concat(search_rows, ignore_index=True).to_csv(output / "forest_tuning_search.csv", index=False)
    pd.concat(fold_rows, ignore_index=True).to_csv(output / "forest_tuning_fold_metrics.csv", index=False)
    pd.DataFrame(windows).to_csv(output / "forest_tuning_windows.csv", index=False)
    summarize(joined, MODELS).to_csv(output / "forest_tuning_summary.csv", index=False)
    return {
        "folds": folds,
        "horizon_weeks": 1,
        "selection_metric": "validation_mae",
        "n_estimators": forest.FOREST_TREES,
        "seed": forest.FOREST_SEED,
        "max_depth_grid": DEPTHS,
        "min_samples_leaf_grid": LEAF_SIZES,
        "max_features_grid": FEATURE_FRACTIONS,
        "windows": windows,
    }
