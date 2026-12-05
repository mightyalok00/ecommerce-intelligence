"""Read and validate the files used by offline model training."""

import numpy as np
import pandas as pd

from .random_forest import FEATURES as FOREST_FEATURES
from .segmentation import FEATURES as RFM_FEATURES

WEEKLY_KEYS = ["StockCode", "week_start"]
LSTM_INPUT_FEATURES = ("lag_4", "lag_1")
COMPARISON_VALUES = ("units_sold", "last_week", "random_forest")


class TrainingInputError(ValueError):
    """An input file needs correction before training can proceed."""


def require_columns(frame, columns, source):
    missing = [column for column in columns if column not in frame.columns]
    if missing:
        raise TrainingInputError(f"{source}: missing required columns: {', '.join(missing)}")
    if frame.empty:
        raise TrainingInputError(f"{source}: file contains no data rows")


def reject_rows(invalid, source, message):
    if invalid.any():
        # Data rows exclude the header, as in a pandas DataFrame.
        first = int(np.flatnonzero(invalid.to_numpy())[0]) + 1
        raise TrainingInputError(f"{source}: {message} (first affected data row: {first})")


def require_unique_keys(frame, keys, source):
    for key in keys:
        values = frame[key].astype("string").str.strip()
        reject_rows(values.isna() | values.eq("").fillna(False), source, f"blank {key}")
    reject_rows(frame.duplicated(keys), source, f"duplicate key ({', '.join(keys)})")


def parse_dates(frame, column, source):
    dates = pd.to_datetime(frame[column].astype("string"), format="mixed", errors="coerce")
    reject_rows(dates.isna(), source, f"invalid or missing date in {column}")
    if not pd.api.types.is_datetime64_any_dtype(dates) or dates.dt.tz is not None:
        raise TrainingInputError(f"{source}: {column} must contain dates without time zones")
    frame[column] = dates


def require_numeric(frame, columns, source, *, allow_missing=False):
    for column in columns:
        values = pd.to_numeric(frame[column], errors="coerce")
        invalid = ~np.isfinite(values.to_numpy(dtype=float, na_value=np.nan))
        if allow_missing:
            invalid &= frame[column].notna().to_numpy()
        reject_rows(pd.Series(invalid, index=frame.index), source,
                    f"expected a finite number in {column}")
        frame[column] = values


def read_csv(source, **options):
    try:
        return pd.read_csv(source, **options)
    except ValueError as error:
        raise TrainingInputError(f"{source}: could not read CSV: {error}") from error


def read_rfm(source):
    frame = read_csv(source)
    require_columns(frame, ("CustomerID", *RFM_FEATURES), source)
    require_unique_keys(frame, ["CustomerID"], source)
    require_numeric(frame, RFM_FEATURES, source)
    return frame


def read_forecast_table(source, required_numbers, optional_numbers=()):
    frame = read_csv(source, dtype={"StockCode": str})
    require_columns(frame, (*WEEKLY_KEYS, *required_numbers, *optional_numbers), source)
    parse_dates(frame, "week_start", source)
    require_unique_keys(frame, WEEKLY_KEYS, source)
    require_numeric(frame, required_numbers, source)
    require_numeric(frame, optional_numbers, source, allow_missing=True)
    return frame


def read_weekly(source, *, features=FOREST_FEATURES):
    """Load product-week data, keeping missing lag history for the existing split."""
    lag_features = [name for name in features if name.startswith(("lag_", "previous_"))]
    calendar_features = [name for name in features if name not in lag_features]
    return read_forecast_table(source, ("units_sold", *calendar_features), lag_features)


def read_comparison(source):
    return read_forecast_table(source, COMPARISON_VALUES)


def read_retail(source):
    """Read basket lines without dropping repeated items or anonymous purchases."""
    try:
        frame = pd.read_excel(
            source, dtype={"InvoiceNo": "string", "StockCode": "string", "CustomerID": "Int64"},
        )
    except ValueError as error:
        raise TrainingInputError(f"{source}: could not read workbook: {error}") from error
    require_columns(
        frame, ("InvoiceNo", "StockCode", "CustomerID", "InvoiceDate",
                "Description", "Quantity", "UnitPrice"), source,
    )
    parse_dates(frame, "InvoiceDate", source)
    require_numeric(frame, ("Quantity", "UnitPrice"), source, allow_missing=True)
    return frame
