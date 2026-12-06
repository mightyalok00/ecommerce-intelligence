"""Constrained frozen-model optimization. No base-model fitting or promotion."""
import numpy as np
import pandas as pd
from scipy.optimize import minimize

from app.adaptive_engine import checked, scores, conformal_radius, bounds, promotion_gate

MIN_GROUP = 200


def optimize(actual, estimates):
    """Minimize MAE subject to the best individual validation RMSE."""
    y, x = checked(actual, estimates)
    cap = min(scores(y, x[:, i])["rmse"] for i in range(3))
    scale = max(cap, 1.0)
    def objective(w):
        return np.abs(x @ w - y).mean() / scale
    def constraint(w):
        return (cap**2 - np.mean((x @ w - y)**2)) / scale**2
    feasible = [w for w in np.eye(3) if constraint(w) >= -1e-10]
    start = min(feasible, key=objective)
    result = minimize(objective, start, method="SLSQP", bounds=[(0, 1)]*3,
                      constraints=[{"type": "eq", "fun": lambda w: w.sum()-1},
                                   {"type": "ineq", "fun": constraint}],
                      options={"maxiter": 80, "ftol": 1e-9})
    if result.success and np.isfinite(result.x).all():
        w = np.maximum(result.x, 0)
        if w.sum() > 0:
            w /= w.sum()
            if constraint(w) >= -1e-10 and objective(w) <= objective(start):
                return w
    return start


def learn_policy(selection):
    y, x = checked(selection["actual"], selection[["baseline", "forest", "lstm"]])
    volume = selection["volume"].to_numpy()
    threshold = float(np.median(volume))
    pooled = optimize(y, x)
    groups = {}
    for name, mask in (("lower", volume <= threshold), ("higher", volume > threshold)):
        weights = optimize(y[mask], x[mask]) if mask.sum() >= MIN_GROUP else pooled
        groups[name] = {"weights": weights.tolist(), "rows": int(mask.sum())}
    return {"threshold": threshold, "pooled": pooled.tolist(), "groups": groups}


def predict(frame, policy):
    x = frame[["baseline", "forest", "lstm"]].to_numpy(dtype=float)
    result = np.empty(len(frame))
    low = frame["volume"].to_numpy() <= policy["threshold"]
    for name, mask in (("lower", low), ("higher", ~low)):
        result[mask] = x[mask] @ np.asarray(policy["groups"][name]["weights"])
    return result


def correction(actual, predicted):
    """Median bias correction accepted only on a separate selection check."""
    return float(np.median(np.asarray(actual) - np.asarray(predicted)))


def sparse_sales_forecast(history):
    """Estimate occurrence and size separately from four pre-origin sales weeks."""
    recent = np.asarray(history, dtype=float)
    if recent.ndim != 2 or recent.shape[1] != 4 or not np.isfinite(recent).all() or (recent < 0).any():
        raise ValueError("Expected four finite, nonnegative sales values per product.")
    positive = recent > 0
    selling_weeks = positive.sum(axis=1)
    recency_weights = np.arange(1, 5)
    occurrence = positive @ recency_weights / recency_weights.sum()
    units = recent.sum(axis=1)
    size = np.divide(units, selling_weeks, out=np.zeros_like(units), where=selling_weeks > 0)
    return np.where(selling_weeks <= 2, occurrence * size, units / 4)


def historical_forecast_gate(candidate, comparators):
    return all(
        promotion_gate(candidate, comparators["lstm"], comparators[name])
        for name in ("baseline", "moving_average")
    )


def assessment_breakdown(test, predictions, threshold):
    """Score identical assessment rows using only pre-origin sales for groups."""
    groups = {
        "volume": {
            "lower": test.volume <= threshold,
            "higher": test.volume > threshold,
        },
        "zero_sales_weeks": {
            "none": test.zero_weeks == 0,
            "one_to_three": test.zero_weeks.between(1, 3),
            "all_four": test.zero_weeks == 4,
        },
    }
    return {
        dimension: {
            group: {
                "rows": int(mask.sum()),
                "metrics": {
                    name: scores(test.actual[mask], values[mask])
                    for name, values in predictions.items()
                } if mask.any() else {},
            }
            for group, mask in masks.items()
        }
        for dimension, masks in groups.items()
    }


def evaluate_horizon(frame, horizon):
    """Use disjoint target dates, not random row splits.

    For horizon h, selection/calibration/assessment origins must occur after
    the previous phase's final target. Sparse horizons are explicitly skipped.
    """
    frame = frame.sort_values("target").copy()
    dates = sorted(frame.target.unique())
    if len(dates) < 4:
        return {"status": "insufficient_dates", "target_dates": len(dates)}
    # Choose the earliest selection dates; leave enough time for h-step origins.
    cut = dates[max(0, len(dates)//3-1)]
    sel = frame[frame.target <= cut]
    rest = frame[frame.origin >= cut]
    remaining = sorted(rest.target.unique())
    if len(remaining) < 2:
        return {"status": "insufficient_disjoint_origins", "target_dates": len(dates)}
    cal_end = remaining[max(0, len(remaining)//2-1)]
    cal = rest[rest.target <= cal_end]
    test = rest[rest.origin >= cal_end]
    if min(len(sel), len(cal), len(test)) < MIN_GROUP:
        return {"status": "insufficient_rows", "rows": [len(sel), len(cal), len(test)]}
    policy = learn_policy(sel)
    # Correction is fitted on selection only; raw and corrected are evaluated
    # separately on later rows, never selected using assessment outcomes.
    bias = correction(sel.actual, predict(sel, policy))
    outputs = {}
    predictions = {
        name: test[name].to_numpy()
        for name in ("baseline", "forest", "lstm", "moving_average")
    }
    comparators = {name: scores(test.actual, values) for name, values in predictions.items()}
    predictions["sparse_sales"] = test["sparse_sales"].to_numpy()
    sparse_scores = scores(test.actual, predictions["sparse_sales"])
    outputs["sparse_sales"] = {
        **sparse_scores,
        "assessment_sparse_rows": int(test.zero_weeks.ge(2).sum()),
        "historical_gate": historical_forecast_gate(sparse_scores, comparators),
    }
    # The cutoff comes from selection-period volumes. Assessment sales only score the route.
    lower_volume = test.volume.to_numpy() <= policy["threshold"]
    routed = np.where(lower_volume, predictions["lstm"], predictions["moving_average"])
    predictions["volume_baseline_router"] = routed
    route_scores = scores(test.actual, routed)
    outputs["volume_baseline_router"] = {
        **route_scores,
        "selection_median_units": policy["threshold"],
        "assessment_lstm_rows": int(lower_volume.sum()),
        "assessment_moving_average_rows": int((~lower_volume).sum()),
        "historical_gate": historical_forecast_gate(route_scores, comparators),
    }
    for name, offset in (("dynamic", 0.0), ("corrected", bias)):
        cp = np.maximum(0, predict(cal, policy)+offset)
        tp = np.maximum(0, predict(test, policy)+offset)
        radius = conformal_radius(cal.actual, cp)
        lo, hi = bounds(tp, radius)
        metric = scores(test.actual, tp)
        metric.update(coverage=float(np.mean((test.actual >= lo)&(test.actual <= hi))),
                      mean_width=float(np.mean(hi-lo)), radius=radius)
        predictions[name] = tp
        metric["historical_gate"] = historical_forecast_gate(metric, comparators)
        outputs[name] = metric
    return {"status": "shadow_only", "horizon": horizon, "rows": [len(sel),len(cal),len(test)],
            "selection_end": str(pd.Timestamp(cut).date()),
            "calibration_end": str(pd.Timestamp(cal_end).date()),
            "assessment_start": str(test.target.min().date()),
            "policy": policy, "bias": bias, "metrics": outputs,
            **comparators,
            "breakdown": assessment_breakdown(test, predictions, policy["threshold"])}


def independent_gate(result, *, fresh_data_verified=False):
    # No automatic promotion based on a caller-provided boolean alone.
    return {"promote": False, "historical_gate": bool(result.get("historical_gate", False)),
            "reason": "Independent artifact-bound evaluation and manual release approval required",
            "fresh_data_verified": bool(fresh_data_verified)}
