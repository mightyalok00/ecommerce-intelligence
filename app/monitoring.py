"""Model monitoring calculations for the weekly sales snapshot."""

import numpy as np
import pandas as pd

DATA_MAX_AGE_DAYS = 14
MODEL_MAX_AGE_DAYS = 180
HISTORY_WEEKS = 4
VOLUME_ALERT = 0.25
ZERO_SHARE_ALERT = 0.10
MAX_SESSION_PREDICTIONS = 256


def freshness(date, today, max_age_days):
    age = (today - date).days if date is not None else None
    if age is None:
        return None, "Missing"
    if age < 0:
        return age, "Future date"
    return age, "Stale" if age > max_age_days else "Current"


def input_shift(weekly, baseline_end):
    """Compare complete four-week histories on the same products."""
    if weekly.empty or pd.isna(baseline_end):
        return None
    recent_end = weekly["week_start"].max()
    if recent_end < baseline_end + pd.Timedelta(weeks=HISTORY_WEEKS):
        return None
    baseline = pd.date_range(end=baseline_end, periods=HISTORY_WEEKS, freq="W-MON")
    recent = pd.date_range(end=recent_end, periods=HISTORY_WEEKS, freq="W-MON")
    weeks = baseline.append(recent)
    panel = (weekly.loc[weekly["week_start"].isin(weeks)]
             .pivot(index="StockCode", columns="week_start", values="units_sold")
             .reindex(columns=weeks).dropna())
    if panel.empty:
        return None
    before = panel[baseline].to_numpy()
    after = panel[recent].to_numpy()
    baseline_mean, recent_mean = float(before.mean()), float(after.mean())
    volume_change = (recent_mean - baseline_mean) / baseline_mean if baseline_mean else None
    baseline_zero = float(np.mean(before == 0))
    recent_zero = float(np.mean(after == 0))
    return {
        "baseline_end": baseline_end, "recent_end": recent_end, "products": len(panel),
        "baseline_mean": baseline_mean, "recent_mean": recent_mean, "volume_change": volume_change,
        "baseline_zero": baseline_zero, "recent_zero": recent_zero, "zero_change": recent_zero - baseline_zero,
        "volume_alert": abs(volume_change) >= VOLUME_ALERT if volume_change is not None else recent_mean != 0,
        "zero_alert": abs(recent_zero - baseline_zero) >= ZERO_SHARE_ALERT,
    }


def record_forecast(log, stock_code, model, origin, predictions):
    """Keep one forecast per product, model, origin and target week."""
    for row in predictions.itertuples(index=False):
        if row.week_start > origin and np.isfinite(row.units_sold):
            log.setdefault((stock_code, model, origin, row.week_start), float(row.units_sold))
    while len(log) > MAX_SESSION_PREDICTIONS:
        del log[next(iter(log))]


def score_forecasts(log, weekly):
    if not log or weekly.empty:
        return pd.DataFrame(), len(log)
    rows = [
        {"StockCode": stock, "Model": model, "week_start": target, "prediction": prediction}
        for (stock, model, _, target), prediction in log.items()
    ]
    forecasts = pd.DataFrame(rows)
    actuals = weekly[["StockCode", "week_start", "units_sold"]]
    matched = forecasts.merge(actuals, on=["StockCode", "week_start"], how="left", validate="many_to_one")
    scored = matched.loc[matched["units_sold"].notna()].copy()
    scored["error"] = scored["prediction"] - scored["units_sold"]
    scored["absolute_error"] = scored["error"].abs()
    metrics = scored.groupby("Model", as_index=False).agg(
        predictions=("error", "size"), mae=("absolute_error", "mean"), bias=("error", "mean"),
    )
    return metrics, len(matched) - len(scored)
