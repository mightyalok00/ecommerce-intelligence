from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import load

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / "artifacts"
MODEL_VERSIONS = {"LSTM": "weekly_lstm_v1", "Random Forest": "weekly_random_forest_v1",
                  "Last week": "last_week_v1"}

def weekly_demand():
    path = ROOT / "data" / "processed" / "weekly_product_demand.csv"
    stat = path.stat()
    return read_weekly_snapshot(path, stat.st_mtime_ns, stat.st_size)


@lru_cache(maxsize=1)
def read_weekly_snapshot(path, _modified_ns, _size):
    weekly = pd.read_csv(path, dtype={"StockCode": str})
    required = {"StockCode", "week_start", "units_sold"}
    if weekly.empty or not required.issubset(weekly.columns):
        raise ValueError("Weekly forecast data is empty or missing required columns.")
    weekly["week_start"] = pd.to_datetime(weekly["week_start"], format="%Y-%m-%d", errors="coerce")
    weekly["units_sold"] = pd.to_numeric(weekly["units_sold"], errors="coerce")
    if (weekly["StockCode"].isna().any() or weekly["week_start"].isna().any()
            or not np.isfinite(weekly["units_sold"]).all()
            or weekly.duplicated(["StockCode", "week_start"]).any()):
        raise ValueError("Weekly forecast data contains invalid rows.")
    return weekly


def forecast_model(method):
    paths = ((ARTIFACTS / "weekly_random_forest_v1.joblib",)
             if method == "Random Forest"
             else (ARTIFACTS / "weekly_lstm_v1.keras", ARTIFACTS / "weekly_lstm_scaler_v1.joblib"))
    revisions = tuple((stat.st_mtime_ns, stat.st_size) for stat in (path.stat() for path in paths))
    return read_forecast_model(method, paths, revisions)


@lru_cache(maxsize=2)
def read_forecast_model(method, paths, _revisions):
    if method == "Random Forest":
        forest = load(paths[0])
        # Forecasts call predict once per horizon. Serial tree evaluation avoids
        # dispatching a new set of parallel jobs for each of these small batches.
        forest.n_jobs = 1
        return forest
    import tensorflow as tf

    model = tf.keras.models.load_model(paths[0], compile=False)

    @tf.function(input_signature=[tf.TensorSpec((None, 4, 1), tf.float32)])
    def predict(inputs):
        return model(inputs, training=False)

    return predict, load(paths[1])

def forecast_batch(recent, last_week, method, weeks):
    """Return one column per forecast week for products with four observed weeks."""
    recent = np.asarray(recent, dtype=float)
    if weeks < 1:
        raise ValueError("At least one forecast week is needed.")
    if method == "Last week":
        return np.repeat(np.maximum(0, recent[:, -1:]), weeks, axis=1)

    fitted = forecast_model(method)
    predictions = []
    for step in range(1, weeks + 1):
        if method == "Random Forest":
            week = last_week + pd.Timedelta(weeks=step)
            features = pd.DataFrame({
                "lag_1": recent[:, -1],
                "lag_4": recent[:, 0],
                "previous_4_mean": recent.mean(axis=1),
                "month": week.month,
                "iso_week": week.isocalendar().week,
            })
            values = fitted.predict(features)
        elif method == "LSTM":
            predict, scaler = fitted
            scaled = scaler.transform(recent.reshape(-1, 1))
            inputs = scaled.reshape(len(recent), 4, 1).astype("float32")
            values = scaler.inverse_transform(predict(inputs).numpy())[:, 0]
        else:
            values = recent[:, -1]
        values = np.maximum(0, values)
        predictions.append(values)
        if step < weeks:
            recent = np.column_stack((recent[:, 1:], values))
    return np.column_stack(predictions)


def forecast(history, method, weeks):
    if len(history) < 4:
        raise ValueError("At least four recorded weeks are needed.")
    recent = history["units_sold"].tail(4).to_numpy()
    last_week = history["week_start"].max()
    return pd.DataFrame({
        "week_start": pd.date_range(last_week + pd.Timedelta(weeks=1), periods=weeks, freq="7D"),
        "units_sold": forecast_batch([recent], last_week, method, weeks)[0],
    })
