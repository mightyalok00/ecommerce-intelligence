"""Evaluate one-week forecasts with expanding training windows."""

import pandas as pd

from . import lstm, random_forest
from .inputs import TrainingInputError, read_weekly

HISTORY_WEEKS = len(lstm.HISTORY_COLUMNS)
MODELS = ("last_week", "random_forest", "lstm")
WEEK = pd.Timedelta(weeks=1)


def rolling_cutoffs(weeks, folds):
    """Return the inclusive end of each non-overlapping test window."""
    block = random_forest.HOLDOUT_WEEKS
    minimum = HISTORY_WEEKS + 1 + (folds + 1) * block
    if folds < 1:
        raise TrainingInputError("backtest requires at least one fold")
    if len(weeks) < minimum:
        raise TrainingInputError(
            f"{folds} folds require at least {minimum} weeks for history, training, "
            f"validation, and testing. Found {len(weeks)}."
        )
    if not (weeks[1:] - weeks[:-1] == WEEK).all():
        raise TrainingInputError("week_start must contain consecutive calendar weeks")
    return weeks[len(weeks) - 1 - (folds - 1) * block::block]


def build_features(weekly):
    """Derive each row's features using only recorded sales before its week."""
    weekly = weekly.sort_values(["StockCode", "week_start"]).copy()
    products = weekly.groupby("StockCode", sort=False)
    units = products["units_sold"]
    elapsed = weekly["week_start"] - products["week_start"].shift(HISTORY_WEEKS)
    complete_history = elapsed.eq(HISTORY_WEEKS * WEEK)
    weekly["lag_1"] = units.shift(1).where(complete_history)
    weekly["lag_4"] = units.shift(HISTORY_WEEKS).where(complete_history)
    weekly["previous_4_mean"] = units.transform(
        lambda values: values.shift(1).rolling(HISTORY_WEEKS).mean(),
    ).where(complete_history)
    weekly["month"] = weekly["week_start"].dt.month
    weekly["iso_week"] = weekly["week_start"].dt.isocalendar().week
    return weekly


def split_fold(weekly):
    try:
        return random_forest.split_weeks(weekly)
    except AssertionError as error:
        raise TrainingInputError(
            "training, validation, and test each need product-weeks with four weeks of history"
        ) from error


def evaluate_fold(weekly):
    train, validation, test = split_fold(weekly)
    depth, _ = random_forest.select_depth(train, validation)
    _, forest_predictions, _ = random_forest.fit_and_score(train, validation, test, depth)
    lstm_train, lstm_validation, lstm_test = lstm.prepare_holdout(weekly, forest_predictions)
    model, scaler, history = lstm.fit_lstm(lstm_train, lstm_validation)
    predictions, metrics = lstm.score_lstm(model, scaler, lstm_test, forest_predictions)
    window = {
        "train_start": train["week_start"].min().date().isoformat(),
        "train_end": train["week_start"].max().date().isoformat(),
        "validation_start": validation["week_start"].min().date().isoformat(),
        "validation_end": validation["week_start"].max().date().isoformat(),
        "test_start": test["week_start"].min().date().isoformat(),
        "test_end": test["week_start"].max().date().isoformat(),
        "test_rows": len(predictions),
        "forest_depth": depth,
        "lstm_epochs": len(history),
    }
    return predictions, metrics.reset_index(), window


def summarize(predictions, models=MODELS):
    """Pool prediction errors across folds, weighting every product-week equally."""
    actual = predictions["units_sold"]
    return pd.DataFrame([
        {
            "model": name,
            "test_rows": len(actual),
            **random_forest.errors(actual, predictions[name]),
            "mean_error": (predictions[name] - actual).mean(),
        }
        for name in models
    ])


def rolling_windows(source, folds):
    weekly = read_weekly(source, features=())
    weeks = pd.DatetimeIndex(weekly["week_start"].unique()).sort_values()
    try:
        cutoffs = rolling_cutoffs(weeks, folds)
    except TrainingInputError as error:
        raise TrainingInputError(f"{source}: {error}") from error
    weekly = build_features(weekly)
    for fold, cutoff in enumerate(cutoffs, start=1):
        yield fold, cutoff, weekly.loc[weekly["week_start"].le(cutoff)]


def run_backtest(source, output, folds):
    predictions, metrics, windows = [], [], []
    for fold, cutoff, prefix in rolling_windows(source, folds):
        print(f"Backtest fold {fold}/{folds} through {cutoff.date()}", flush=True)
        try:
            estimates, scores, window = evaluate_fold(prefix)
        except TrainingInputError as error:
            raise TrainingInputError(f"{source}: fold {fold}: {error}") from error
        predictions.append(estimates.assign(fold=fold))
        metrics.append(scores.assign(fold=fold, test_rows=len(estimates)))
        windows.append({"fold": fold, **window})

    joined = pd.concat(predictions, ignore_index=True)
    joined.to_csv(output / "backtest_predictions.csv", index=False)
    pd.concat(metrics, ignore_index=True).to_csv(output / "backtest_fold_metrics.csv", index=False)
    pd.DataFrame(windows).to_csv(output / "backtest_windows.csv", index=False)
    summarize(joined).to_csv(output / "backtest_summary.csv", index=False)
    return {
        "folds": folds,
        "horizon_weeks": 1,
        "history_weeks": HISTORY_WEEKS,
        "validation_weeks": random_forest.HOLDOUT_WEEKS,
        "test_weeks": random_forest.HOLDOUT_WEEKS,
        "models": MODELS,
        "lstm_seed": lstm.SEED,
        "windows": windows,
    }
