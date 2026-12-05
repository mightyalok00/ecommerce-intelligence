"""Describe forecast error across historical demand and forecast horizons."""

import numpy as np
import pandas as pd

from .backtest import HISTORY_WEEKS, MODELS, build_features, summarize
from .baselines import MOVING_AVERAGE, SEASONAL, verify_forecast_run
from .inputs import (
    WEEKLY_KEYS, TrainingInputError, read_csv, read_forecast_table, read_weekly,
    require_columns, require_numeric, require_unique_keys,
)
from .tuning import TUNED

ONE_WEEK_MODELS = (*MODELS, MOVING_AVERAGE)
HORIZON_MODELS = {"Last week", "Random Forest", "LSTM"}
HORIZON_VOLUME_GROUPS = {"all", "higher", "lower"}


def classify_history(weekly, predictions):
    """Use the four weeks before the target to assign both demand cohorts."""
    features = build_features(weekly)
    zero_sales = features["units_sold"].eq(0)
    products = features["StockCode"]
    features["prior_zero_weeks"] = zero_sales.groupby(products).transform(
        lambda values: values.shift(1).rolling(HISTORY_WEEKS).sum(),
    )
    matched = predictions.merge(
        features[[*WEEKLY_KEYS, "units_sold", "previous_4_mean", "prior_zero_weeks"]],
        on=WEEKLY_KEYS, how="left", validate="one_to_one", suffixes=("", "_source"),
    )
    if not (matched["units_sold"].eq(matched["units_sold_source"]).all()
            and np.isclose(matched[MOVING_AVERAGE], matched["previous_4_mean"], rtol=1e-12, atol=1e-12).all()
            and matched["prior_zero_weeks"].notna().all()):
        raise TrainingInputError("backtest rows or their four-week history differ from the weekly dataset")

    median = matched.groupby("week_start")["previous_4_mean"].transform("median")
    matched["sales_volume"] = np.where(matched["previous_4_mean"].gt(median), "higher", "lower")
    matched["zero_sales_frequency"] = np.select(
        [matched["prior_zero_weeks"].eq(0), matched["prior_zero_weeks"].eq(HISTORY_WEEKS)],
        ["never", "always"], default="sometimes",
    )
    return matched


def attach_tuned(baselines, tuned):
    keys = [*WEEKLY_KEYS, "fold"]
    paired = baselines.merge(
        tuned[[*keys, "units_sold", TUNED]], on=keys, how="outer", validate="one_to_one",
        suffixes=("", "_tuned"), indicator=True,
    )
    if not (paired["_merge"].eq("both").all()
            and paired["units_sold"].eq(paired["units_sold_tuned"]).all()):
        raise TrainingInputError("tuning and baseline runs must have identical fold keys and actuals")
    return paired.drop(columns=["_merge", "units_sold_tuned"])


def one_week_scores(predictions, models):
    comparisons = [("all_test_rows", predictions, models)]
    seasonal = predictions.dropna(subset=[SEASONAL])
    if not seasonal.empty:
        comparisons.append(("seasonal_overlap", seasonal, (*models, SEASONAL)))

    rows = []
    for scope, frame, candidates in comparisons:
        rows.append(summarize(frame, candidates).assign(scope=scope, dimension="overall", group="all"))
        for dimension in ("sales_volume", "zero_sales_frequency"):
            for label, group in frame.groupby(dimension):
                rows.append(summarize(group, candidates).assign(scope=scope, dimension=dimension, group=label))
    scores = pd.concat(rows, ignore_index=True)
    minimum = scores.groupby(["scope", "dimension", "group"])["mae"].transform("min")
    return scores.assign(is_lowest_mae=scores["mae"].eq(minimum))


def read_horizons(source):
    frame = read_csv(source)
    keys = ["model", "horizon", "volume_group"]
    require_columns(frame, (*keys, "samples", "mae", "rmse"), source)
    require_numeric(frame, ("horizon", "samples", "mae", "rmse"), source)
    require_unique_keys(frame, keys, source)
    frame = frame.loc[frame["horizon"].ne(1)].copy()
    expected = pd.MultiIndex.from_product(
        [HORIZON_MODELS, range(2, 9), HORIZON_VOLUME_GROUPS], names=keys,
    )
    actual = pd.MultiIndex.from_frame(frame[keys])
    if len(actual) != len(expected) or len(actual.intersection(expected)) != len(expected):
        raise TrainingInputError(f"{source}: expected all model and volume groups for horizons 2–8")
    samples = frame["samples"]
    cohort_sizes = frame.groupby(["horizon", "volume_group"])["samples"]
    if (not (samples.gt(0) & samples.mod(1).eq(0)).all()
            or not frame[["mae", "rmse"]].ge(0).all().all()
            or cohort_sizes.nunique().ne(1).any()):
        raise TrainingInputError(f"{source}: horizon metrics require finite errors and common positive row counts")
    counts = frame.pivot(index=["horizon", "model"], columns="volume_group", values="samples")
    if not counts["all"].eq(counts["higher"] + counts["lower"]).all():
        raise TrainingInputError(f"{source}: volume cohort counts must add up to the full horizon counts")
    minimum = frame.groupby(["horizon", "volume_group"])["mae"].transform("min")
    return frame.assign(is_lowest_mae=frame["mae"].eq(minimum)).sort_values(
        ["horizon", "volume_group", "mae", "model"],
    )


def run_diagnostics(source, output, baseline_file, baseline_manifest, horizon_file,
                    tuning_file=None, tuning_manifest=None):
    verify_forecast_run(source, baseline_file, baseline_manifest, "baselines")
    predictions = read_forecast_table(
        baseline_file, ("units_sold", "fold", *ONE_WEEK_MODELS), (SEASONAL,),
    )
    weekly = read_weekly(source, features=())
    try:
        predictions = classify_history(weekly, predictions)
    except TrainingInputError as error:
        raise TrainingInputError(f"{baseline_file}: {error}") from error

    models = ONE_WEEK_MODELS
    if tuning_file is not None:
        verify_forecast_run(source, tuning_file, tuning_manifest, "tune-forest")
        tuned = read_forecast_table(tuning_file, ("units_sold", "fold", TUNED))
        try:
            predictions = attach_tuned(predictions, tuned)
        except TrainingInputError as error:
            raise TrainingInputError(f"{tuning_file}: {error}") from error
        models = (*models, TUNED)

    one_week = one_week_scores(predictions, models)
    horizons = read_horizons(horizon_file)
    one_week.to_csv(output / "forecast_diagnostic_one_week.csv", index=False)
    horizons.to_csv(output / "forecast_diagnostic_horizons.csv", index=False)
    return {
        "one_week_test_rows": len(predictions),
        "seasonal_overlap_rows": int(predictions[SEASONAL].notna().sum()),
        "history_weeks": HISTORY_WEEKS,
        "sales_volume_split": "median prior-four-week average within each target week",
        "zero_sales_frequency": {"never": [0], "sometimes": [1, 2, 3], "always": [4]},
        "published_horizons": list(range(2, 9)),
    }
