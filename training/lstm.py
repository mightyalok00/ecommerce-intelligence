import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, root_mean_squared_error
from sklearn.preprocessing import StandardScaler

from .random_forest import split_weeks

HISTORY_COLUMNS = ["lag_4", "lag_3", "lag_2", "lag_1"]
KEYS = ["StockCode", "week_start"]
SEED = 42
LSTM_UNITS = 24
LEARNING_RATE = 0.002
FIT_OPTIONS = {"batch_size": 512, "epochs": 25, "shuffle": False}
EARLY_STOPPING_OPTIONS = {
    "monitor": "val_loss", "patience": 4, "min_delta": 0.0001, "restore_best_weights": True,
}


def prepare_holdout(weekly, comparison):
    """Build four-week histories and verify the forest test keys and actuals."""
    weekly = weekly.sort_values(["StockCode", "week_start"])
    assert not weekly.duplicated(KEYS).any()
    sales_by_product = weekly.groupby("StockCode")["units_sold"]
    for lag in (2, 3):
        weekly[f"lag_{lag}"] = sales_by_product.shift(lag)

    train, validation, test = split_weeks(weekly, HISTORY_COLUMNS)
    eligible = pd.concat([train, validation, test])
    week_four = weekly.groupby("StockCode")["week_start"].shift(4)
    assert (eligible["week_start"] - week_four.loc[eligible.index]).eq(pd.Timedelta(weeks=4)).all()

    matched = test[KEYS + ["units_sold"]].merge(
        comparison[KEYS + ["units_sold"]], on=KEYS, how="outer", validate="one_to_one",
        suffixes=("_lstm", "_saved"), indicator=True,
    )
    assert matched["_merge"].eq("both").all()
    assert matched["units_sold_lstm"].eq(matched["units_sold_saved"]).all()
    return train, validation, test


def model_input(frame, scaler, history_columns=HISTORY_COLUMNS):
    values = frame[history_columns].to_numpy().reshape(-1, 1)
    return scaler.transform(values).reshape(-1, len(history_columns), 1).astype("float32")

def model_target(frame, scaler):
    values = frame[["units_sold"]].to_numpy()
    return scaler.transform(values).astype("float32")


def fit_lstm(
    train, validation, *, history_columns=HISTORY_COLUMNS, units=LSTM_UNITS,
    loss="mse", optimizer="adam", dropout=0.0, epochs=None,
):
    """Fit a training-only scaler and the validation-stopped LSTM."""
    from tensorflow import keras

    if loss not in ("mse", "huber"):
        raise ValueError("unsupported loss")
    if optimizer not in ("adam", "adamw"):
        raise ValueError("unsupported optimizer")
    if not 0 <= dropout < 1 or (epochs is not None and epochs < 1):
        raise ValueError("invalid dropout or epoch count")
    keras.utils.set_random_seed(SEED)

    scaler = StandardScaler()
    scaler.fit(train[history_columns].to_numpy().reshape(-1, 1))

    model = keras.Sequential([
        keras.Input(shape=(len(history_columns), 1)),
        keras.layers.LSTM(units),
        *([keras.layers.Dropout(dropout)] if dropout else []),
        keras.layers.Dense(1),
    ])
    optimizer_class = (
        keras.optimizers.AdamW if optimizer == "adamw" else keras.optimizers.Adam
    )
    objective = keras.losses.Huber(delta=1.0) if loss == "huber" else "mse"
    model.compile(
        optimizer=optimizer_class(learning_rate=LEARNING_RATE), loss=objective,
    )
    fit_options = dict(FIT_OPTIONS)
    if epochs is not None:
        fit_options["epochs"] = epochs
    stop_early = keras.callbacks.EarlyStopping(**EARLY_STOPPING_OPTIONS)
    fit = model.fit(
        model_input(train, scaler, history_columns), model_target(train, scaler),
        validation_data=(model_input(validation, scaler, history_columns), model_target(validation, scaler)),
        callbacks=[stop_early], verbose=2, **fit_options,
    )
    training = pd.DataFrame(fit.history).rename_axis("epoch")
    training.index += 1
    return model, scaler, training


def predict_lstm(model, scaler, frame, history_columns=HISTORY_COLUMNS):
    scaled = model.predict(model_input(frame, scaler, history_columns),
                           batch_size=FIT_OPTIONS["batch_size"], verbose=0)
    return scaler.inverse_transform(scaled).ravel().clip(min=0)


def score_lstm(model, scaler, test, comparison):
    """Join LSTM predictions to the reference holdout and score all models."""
    forecast = test[KEYS].copy()
    forecast["lstm"] = predict_lstm(model, scaler, test)
    comparison = comparison.merge(forecast, on=KEYS, validate="one_to_one")
    assert len(comparison) == len(test) and np.isfinite(comparison["lstm"]).all()

    actual = comparison["units_sold"]
    metrics = pd.DataFrame([
        {"model": name,
         "mae": mean_absolute_error(actual, comparison[name]),
         "rmse": root_mean_squared_error(actual, comparison[name]),
         "mean_error": (comparison[name] - actual).mean()}
        for name in ("last_week", "random_forest", "lstm")
    ]).set_index("model")
    return comparison, metrics
