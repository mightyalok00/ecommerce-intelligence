"""Compare causal demand baselines against the saved rolling backtest."""

import json

import numpy as np
import pandas as pd

from .backtest import HISTORY_WEEKS, MODELS, WEEK, build_features, summarize
from .inputs import WEEKLY_KEYS, TrainingInputError, read_forecast_table, read_weekly
from .manifest import sha256

MOVING_AVERAGE = "moving_average_4w"
SEASONAL = "seasonal_naive"


def verify_forecast_run(source, predictions, manifest, expected_model):
    try:
        record = json.loads(manifest.read_text(encoding="utf-8"))
        schema = record["schema_version"]
        model = record["model"]
        horizon = record["training_settings"]["horizon_weeks"]
        input_hash = record["inputs"]["dataset"]["sha256"]
        prediction_hash = record["outputs"][predictions.name]["sha256"]
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise TrainingInputError(f"{manifest}: invalid forecast run manifest") from error
    if (schema, model, horizon) != (1, expected_model, 1):
        raise TrainingInputError(f"{manifest}: expected a one-week {expected_model} run")
    if sha256(source) != input_hash:
        raise TrainingInputError(f"{source}: dataset hash differs from the recorded run")
    if sha256(predictions) != prediction_hash:
        raise TrainingInputError(f"{predictions}: prediction hash differs from the recorded run")


def add_baselines(weekly, predictions, seasonal_lag):
    """Join forecasts by product and exact calendar week."""
    features = build_features(weekly)
    match = predictions.merge(
        features[[*WEEKLY_KEYS, "units_sold", "lag_1", "previous_4_mean"]],
        on=WEEKLY_KEYS, how="left", validate="one_to_one", suffixes=("", "_source"),
    )
    if not (match["units_sold"].eq(match["units_sold_source"]).all()
            and match["last_week"].eq(match["lag_1"]).all()
            and match["previous_4_mean"].notna().all()):
        raise TrainingInputError(
            "backtest targets, actuals, or last-week predictions differ from the weekly dataset"
        )

    result = match.drop(columns=["units_sold_source", "lag_1"]).rename(
        columns={"previous_4_mean": MOVING_AVERAGE},
    )
    first_week = weekly["week_start"].min()
    last_week = weekly["week_start"].max()
    if seasonal_lag > (last_week - first_week) // WEEK:
        return result.assign(**{SEASONAL: np.nan})
    seasonal = weekly[[*WEEKLY_KEYS, "units_sold"]].rename(columns={"units_sold": SEASONAL})
    seasonal["week_start"] += seasonal_lag * WEEK
    return result.merge(seasonal, on=WEEKLY_KEYS, how="left", validate="one_to_one")


def comparison_scores(predictions):
    """Score all models in each comparison on the exact same rows."""
    models = (*MODELS, MOVING_AVERAGE)
    scores = [summarize(predictions, models).assign(scope="all_test_rows")]
    seasonal = predictions.dropna(subset=[SEASONAL])
    if not seasonal.empty:
        scores.append(summarize(seasonal, (*models, SEASONAL)).assign(scope="seasonal_overlap"))
    return pd.concat(scores, ignore_index=True)


def run_baselines(source, output, predictions_path, manifest_path, seasonal_lag):
    verify_forecast_run(source, predictions_path, manifest_path, "backtest")
    weekly = read_weekly(source, features=())
    predictions = read_forecast_table(predictions_path, ("units_sold", *MODELS, "fold"))
    try:
        predictions = add_baselines(weekly, predictions, seasonal_lag)
    except TrainingInputError as error:
        raise TrainingInputError(f"{predictions_path}: {error}") from error

    summary = comparison_scores(predictions)
    fold_scores = []
    coverage = []
    for fold, group in predictions.groupby("fold"):
        fold_scores.append(comparison_scores(group).assign(fold=fold))
        seasonal_rows = int(group[SEASONAL].notna().sum())
        coverage.append({"fold": int(fold), "test_rows": len(group), "seasonal_rows": seasonal_rows})

    predictions.to_csv(output / "baseline_predictions.csv", index=False)
    summary.to_csv(output / "baseline_summary.csv", index=False)
    pd.concat(fold_scores, ignore_index=True).to_csv(output / "baseline_fold_metrics.csv", index=False)
    pd.DataFrame(coverage).to_csv(output / "baseline_coverage.csv", index=False)
    return {
        "horizon_weeks": 1,
        "moving_average_weeks": HISTORY_WEEKS,
        "seasonal_lag_weeks": seasonal_lag,
        "test_rows": len(predictions),
        "seasonal_rows": int(predictions[SEASONAL].notna().sum()),
    }
