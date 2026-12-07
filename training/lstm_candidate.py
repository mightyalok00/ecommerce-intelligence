"""Experimental LSTM configurations, isolated from the published release."""

import pandas as pd
from sklearn.preprocessing import StandardScaler

from .lstm import (
    EARLY_STOPPING_OPTIONS,
    FIT_OPTIONS,
    HISTORY_COLUMNS,
    LEARNING_RATE,
    LSTM_UNITS,
    SEED,
    model_input,
    model_target,
)


def fit_candidate(
    train, validation, *, history_columns=HISTORY_COLUMNS, units=LSTM_UNITS,
    loss="mse", optimizer="adam", dropout=0.0, epochs=None, architecture="lstm",
):
    """Fit an experimental LSTM without changing the published training path."""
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

    if architecture not in ("lstm", "gru", "cnn_lstm"):
        raise ValueError("unsupported architecture")
    recurrent = keras.layers.GRU if architecture == "gru" else keras.layers.LSTM
    model = keras.Sequential([
        keras.Input(shape=(len(history_columns), 1)),
        *([keras.layers.Conv1D(16, 3, padding="causal", activation="relu")]
          if architecture == "cnn_lstm" else []),
        recurrent(units),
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
