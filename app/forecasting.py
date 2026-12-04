from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import load

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / "artifacts"
MODEL_VERSIONS = {"LSTM": "weekly_lstm_v1", "Random Forest": "weekly_random_forest_v1",
                  "Last week": "last_week_v1"}

@lru_cache(maxsize=1)
def weekly_demand():
    return pd.read_csv(ROOT / "data" / "processed" / "weekly_product_demand.csv",
                       dtype={"StockCode": str}, parse_dates=["week_start"])
@lru_cache(maxsize=2)
def forecast_model(method):
    if method == "Random Forest":
        return load(ARTIFACTS / "weekly_random_forest_v1.joblib")
    from tensorflow import keras
    return (
        keras.models.load_model(ARTIFACTS / "weekly_lstm_v1.keras", compile=False),
        load(ARTIFACTS / "weekly_lstm_scaler_v1.joblib"),
    )

def forecast(history, method, weeks):
    if len(history) < 4:
        raise ValueError("At least four recorded weeks are needed.")
    fitted = forecast_model(method) if method != "Last week" else None
    recent = history["units_sold"].tail(4).astype(float).tolist()
    last_week = history["week_start"].max()
    rows = []
    for step in range(1, weeks + 1):
        week = last_week + pd.Timedelta(weeks=step)
        if method == "Random Forest":
            inputs = pd.DataFrame([{
                "lag_1": recent[-1], "lag_4": recent[0], "previous_4_mean": np.mean(recent),
                "month": week.month, "iso_week": week.isocalendar().week,
            }])
            value = fitted.predict(inputs)[0]
        elif method == "LSTM":
            model, scaler = fitted
            x = scaler.transform(np.asarray(recent).reshape(-1, 1))
            prediction = model(x.reshape(1, 4, 1).astype("float32"), training=False).numpy()
            value = scaler.inverse_transform(prediction)[0, 0]
        else:
            value = recent[-1]
        value = max(0., float(value))
        rows.append({"week_start": week, "units_sold": value})
        recent = recent[1:] + [value]
    return pd.DataFrame(rows)

