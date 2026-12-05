"""Compare small LSTM candidates on common rolling forecast targets."""

import pandas as pd

from . import lstm
from .backtest import WEEK, rolling_windows, split_fold, summarize
from .baselines import MOVING_AVERAGE, verify_forecast_run
from .inputs import WEEKLY_KEYS, TrainingInputError, read_forecast_table
from .lstm_candidate import fit_candidate
from .random_forest import TARGET, errors

CANDIDATES = ((4, 12), (8, 12), (8, 24))
HISTORY_LENGTHS = sorted({weeks for weeks, _ in CANDIDATES})
ROBUST_CANDIDATES = (
    (4, 24, "huber", "adamw", 0.1),
    (8, 24, "huber", "adamw", 0.1),
    (8, 24, "mse", "adamw", 0.1),
)
LEGACY_CANDIDATES = tuple(
    (weeks, units, "mse", "adam", 0.0) for weeks, units in CANDIDATES
)
EXPERIMENTAL = "experimental_lstm"
MODELS = ("lstm", MOVING_AVERAGE, EXPERIMENTAL)


def history_columns(weeks):
    return [f"lag_{lag}" for lag in range(weeks, 0, -1)]


def history_splits(prefix):
    """Derive sequences from prior sales and exclude rows with gaps."""
    weekly = prefix.copy()
    products = weekly.groupby("StockCode", sort=False)
    sales = products[TARGET]
    for lag in range(1, max(HISTORY_LENGTHS) + 1):
        weekly[f"lag_{lag}"] = sales.shift(lag)
    train, validation, test = split_fold(prefix)

    splits = {}
    for weeks in HISTORY_LENGTHS:
        elapsed = weekly["week_start"] - products["week_start"].shift(weeks)
        complete = elapsed.eq(weeks * WEEK)
        frames = tuple(weekly.loc[split.index[complete.loc[split.index]]] for split in (train, validation, test))
        if any(frame.empty for frame in frames):
            raise TrainingInputError(f"each period needs product-weeks with {weeks} weeks of consecutive history")
        splits[weeks] = frames
    return splits


def evaluate_fold(prefix, baseline, *, robust=False):
    splits = history_splits(prefix)
    reference_test = splits[min(HISTORY_LENGTHS)][2]
    matched = baseline.merge(
        reference_test[[*WEEKLY_KEYS, TARGET]], on=WEEKLY_KEYS, how="outer",
        validate="one_to_one", suffixes=("", "_reference"), indicator=True,
    )
    if not (matched["_merge"].eq("both").all() and matched[TARGET].eq(matched[f"{TARGET}_reference"]).all()):
        raise TrainingInputError("baseline run and rolling fold must have identical test keys and actuals")

    _, common_validation, common_test = splits[max(HISTORY_LENGTHS)]
    trials = []
    best = None
    configurations = LEGACY_CANDIDATES + (ROBUST_CANDIDATES if robust else ())
    for weeks, units, loss, optimizer, dropout in configurations:
        train, eligible_validation, eligible_test = splits[weeks]
        columns = history_columns(weeks)
        print(f"  Candidate: {weeks} weeks, {units} units", flush=True)
        options = {"history_columns": columns, "units": units}
        if (loss, optimizer, dropout) == ("mse", "adam", 0.0):
            model, scaler, history = lstm.fit_lstm(train, common_validation, **options)
        else:
            model, scaler, history = fit_candidate(
                train, common_validation, loss=loss, optimizer=optimizer,
                dropout=dropout, **options,
            )
        validation_estimate = lstm.predict_lstm(model, scaler, common_validation, columns)
        validation_metrics = errors(common_validation[TARGET], validation_estimate)
        trial = {
            "history_weeks": weeks,
            "units": units,
            "loss": loss,
            "optimizer": optimizer,
            "dropout": dropout,
            "train_rows": len(train),
            "eligible_validation_rows": len(eligible_validation),
            "eligible_test_rows": len(eligible_test),
            "scored_validation_rows": len(common_validation),
            "scored_test_rows": len(common_test),
            "validation_mae": validation_metrics["mae"],
            "validation_rmse": validation_metrics["rmse"],
            "epochs_run": len(history),
        }
        trials.append(trial)
        if best is None or (
            trial["validation_mae"], trial["validation_rmse"]
        ) < (best["validation_mae"], best["validation_rmse"]):
            best = trial
            selected_model, selected_scaler = model, scaler

    prediction = common_test[WEEKLY_KEYS].copy()
    prediction[EXPERIMENTAL] = lstm.predict_lstm(
        selected_model, selected_scaler, common_test, history_columns(best["history_weeks"]),
    )
    prediction = baseline.merge(prediction, on=WEEKLY_KEYS, validate="one_to_one")
    search = pd.DataFrame([dict(trial, selected=trial is best) for trial in trials])
    window = {
        "validation_start": common_validation["week_start"].min().date().isoformat(),
        "validation_end": common_validation["week_start"].max().date().isoformat(),
        "test_start": common_test["week_start"].min().date().isoformat(),
        "test_end": common_test["week_start"].max().date().isoformat(),
        "reference_test_rows": len(reference_test),
        **best,
    }
    return prediction, search, window


def run_lstm_experiment(source, output, baseline_file, baseline_manifest):
    verify_forecast_run(source, baseline_file, baseline_manifest, "baselines")
    baseline = read_forecast_table(baseline_file, (TARGET, "fold", "lstm", MOVING_AVERAGE))
    folds = sorted(baseline["fold"].unique())
    if folds != list(range(1, len(folds) + 1)):
        raise TrainingInputError(f"{baseline_file}: expected consecutive fold numbers starting at one")

    outputs, trials, fold_scores, windows = [], [], [], []
    for fold, cutoff, prefix in rolling_windows(source, len(folds)):
        print(f"LSTM experiment fold {fold}/{len(folds)} through {cutoff.date()}", flush=True)
        comparisons = baseline.loc[baseline["fold"].eq(fold), [*WEEKLY_KEYS, TARGET, "lstm", MOVING_AVERAGE]]
        try:
            predictions, search, window = evaluate_fold(prefix, comparisons, robust=True)
        except TrainingInputError as error:
            raise TrainingInputError(f"{source}: fold {fold}: {error}") from error
        outputs.append(predictions.assign(fold=fold))
        trials.append(search.assign(fold=fold))
        fold_scores.append(summarize(predictions, MODELS).assign(fold=fold))
        windows.append({"fold": fold, **window})

    joined = pd.concat(outputs, ignore_index=True)
    joined.to_csv(output / "lstm_experiment_predictions.csv", index=False)
    pd.concat(trials, ignore_index=True).to_csv(output / "lstm_experiment_search.csv", index=False)
    pd.concat(fold_scores, ignore_index=True).to_csv(output / "lstm_experiment_fold_metrics.csv", index=False)
    pd.DataFrame(windows).to_csv(output / "lstm_experiment_windows.csv", index=False)
    summarize(joined, MODELS).to_csv(output / "lstm_experiment_summary.csv", index=False)
    return {
        "horizon_weeks": 1,
        "folds": len(folds),
        "seed": lstm.SEED,
        "validation_selection_metric": "mae",
        "scoring_history_weeks": max(HISTORY_LENGTHS),
        "candidates": LEGACY_CANDIDATES + ROBUST_CANDIDATES,
        "candidate_fields": ["history_weeks", "units", "loss", "optimizer", "dropout"],
        "fit": lstm.FIT_OPTIONS,
        "early_stopping": lstm.EARLY_STOPPING_OPTIONS,
        "windows": windows,
    }
