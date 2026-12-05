"""Evaluate one-week prediction intervals using earlier rolling forecast errors."""

from math import ceil

import numpy as np
import pandas as pd

from .baselines import verify_forecast_run
from .inputs import WEEKLY_KEYS, TrainingInputError, read_forecast_table
from .lstm_experiment import MODELS
from .random_forest import TARGET

LEVELS = (0.80, 0.90)


def residual_radius(absolute_errors, level):
    """Return the finite-sample order statistic for an absolute-error interval."""
    rank = ceil((len(absolute_errors) + 1) * level)
    if rank > len(absolute_errors):
        raise TrainingInputError(f"insufficient prior errors for a {level:.0%} interval")
    return float(np.partition(absolute_errors, rank - 1)[rank - 1])


def evaluate_intervals(predictions):
    windows = list(predictions.groupby("fold", sort=True))
    if [fold for fold, _ in windows] != list(range(1, len(windows) + 1)) or len(windows) < 2:
        raise TrainingInputError("interval evaluation needs at least two consecutive folds starting at one")
    if predictions[TARGET].lt(0).any():
        raise TrainingInputError("nonnegative interval bounds require nonnegative observed demand")

    results = []
    for fold, test in windows[1:]:
        history = predictions.loc[predictions["fold"].lt(fold)]
        calibration_end = history["week_start"].max()
        if calibration_end >= test["week_start"].min():
            raise TrainingInputError(f"fold {fold} overlaps its earlier calibration weeks")
        for model in MODELS:
            errors = (history[model] - history[TARGET]).abs().to_numpy()
            point = test[model]
            for level in LEVELS:
                radius = residual_radius(errors, level)
                lower = (point - radius).clip(lower=0)
                upper = (point + radius).clip(lower=0)
                results.append(test[[*WEEKLY_KEYS, "fold", TARGET]].assign(
                    model=model, nominal_coverage=level, point_forecast=point,
                    lower=lower, upper=upper, width=upper - lower,
                    below=test[TARGET].lt(lower), above=test[TARGET].gt(upper),
                    calibration_rows=len(history), calibration_end=calibration_end,
                    radius=radius,
                ))
    intervals = pd.concat(results, ignore_index=True)
    return intervals.assign(covered=~(intervals["below"] | intervals["above"]))


def interval_scores(intervals, groups):
    scores = intervals.groupby(groups, as_index=False).agg(
        test_rows=(TARGET, "size"),
        empirical_coverage=("covered", "mean"),
        mean_width=("width", "mean"),
        below_interval=("below", "mean"),
        above_interval=("above", "mean"),
    )
    return scores.assign(coverage_gap=scores["empirical_coverage"] - scores["nominal_coverage"])


def run_intervals(source, output, prediction_file, manifest_file):
    verify_forecast_run(source, prediction_file, manifest_file, "lstm-experiment")
    predictions = read_forecast_table(prediction_file, (TARGET, "fold", *MODELS))
    try:
        intervals = evaluate_intervals(predictions)
    except TrainingInputError as error:
        raise TrainingInputError(f"{prediction_file}: {error}") from error

    groups = ["model", "nominal_coverage"]
    folds = interval_scores(intervals, ["fold", *groups, "calibration_rows", "calibration_end", "radius"])
    intervals.to_csv(output / "forecast_interval_predictions.csv", index=False)
    folds.to_csv(output / "forecast_interval_fold_metrics.csv", index=False)
    interval_scores(intervals, groups).to_csv(output / "forecast_interval_summary.csv", index=False)
    return {
        "horizon_weeks": 1,
        "coverage_levels": LEVELS,
        "method": "absolute residual order statistic on earlier folds, clipped at zero",
        "first_fold": "calibration only",
        "test_rows_per_model_and_level": int(folds.groupby(groups)["test_rows"].sum().iloc[0]),
    }
