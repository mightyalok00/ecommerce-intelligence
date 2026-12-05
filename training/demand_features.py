"""Build four-week demand features from sales available before the target week."""

import numpy as np
import pandas as pd

HISTORY_WEEKS = 4


def weekly_features(weekly, *, require_contiguous_history=False):
    features = weekly.sort_values(["StockCode", "week_start"])
    products = features.groupby("StockCode", sort=False)
    sales = products["units_sold"]
    first = sales.shift(1)
    fourth = sales.shift(HISTORY_WEEKS)

    average = first.to_numpy(dtype=float, na_value=np.nan, copy=True) / HISTORY_WEEKS
    for lag in (sales.shift(2), sales.shift(3), fourth):
        average += lag.to_numpy(dtype=float, na_value=np.nan) / HISTORY_WEEKS

    features["lag_1"] = first
    features["lag_4"] = fourth
    features["previous_4_mean"] = average
    if require_contiguous_history:
        elapsed = features["week_start"] - products["week_start"].shift(HISTORY_WEEKS)
        complete = elapsed.eq(pd.Timedelta(weeks=HISTORY_WEEKS))
        names = ["lag_1", "lag_4", "previous_4_mean"]
        features[names] = features[names].where(complete)

    features["month"] = features["week_start"].dt.month
    features["iso_week"] = features["week_start"].dt.isocalendar().week
    return features
