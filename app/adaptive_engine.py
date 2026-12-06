"""Frozen-model candidate selection, calibration and reliability; no training."""

from itertools import product
from math import ceil

import numpy as np
import pandas as pd

METHODS = ("Last week", "Random Forest", "LSTM")
COLUMNS = ("last_week", "random_forest", "lstm")


def checked(actual, estimates):
    y = np.asarray(actual, dtype=float)
    x = np.asarray(estimates, dtype=float)
    if (y.ndim != 1 or x.shape != (len(y), 3) or not len(y)
            or not np.isfinite(y).all() or not np.isfinite(x).all()
            or (y < 0).any() or (x < 0).any()):
        raise ValueError("Expected finite nonnegative paired forecasts.")
    return y, x


def scores(actual, predicted):
    y, p = np.asarray(actual, dtype=float), np.asarray(predicted, dtype=float)
    if y.shape != p.shape or not y.size or not np.isfinite(y).all() or not np.isfinite(p).all():
        raise ValueError("Invalid paired scores.")
    error = p - y
    return {"mae": float(np.abs(error).mean()), "rmse": float(np.sqrt(np.square(error).mean()))}


def fit_weights(actual, estimates):
    """Choose a convex combination on selection rows only, not model weights."""
    y, x = checked(actual, estimates)
    grid = np.array([(a, b, 10-a-b) for a, b in product(range(11), repeat=2)
                     if a+b <= 10], dtype=float) / 10
    # Avoid allocating an N x grid array on large snapshots.
    best = min(grid, key=lambda w: (scores(y, x @ w)["mae"],
                                    scores(y, x @ w)["rmse"]))
    return best


def fit_router(actual, estimates, volume):
    y, x = checked(actual, estimates)
    volume = np.asarray(volume, dtype=float)
    if volume.shape != y.shape or not np.isfinite(volume).all():
        raise ValueError("Invalid historical volume.")
    threshold = float(np.median(volume))
    fallback = int(np.argmin(np.abs(x-y[:, None]).mean(axis=0)))
    picks = []
    for mask in (volume <= threshold, volume > threshold):
        picks.append(int(np.argmin(np.abs(x[mask]-y[mask, None]).mean(axis=0)))
                     if mask.sum() >= 30 else fallback)
    return {"threshold": threshold, "lower": picks[0], "higher": picks[1]}


def route_predictions(estimates, volume, router):
    x, volume = np.asarray(estimates, dtype=float), np.asarray(volume, dtype=float)
    if x.ndim != 2 or x.shape != (len(volume), 3) or not np.isfinite(x).all() or not np.isfinite(volume).all():
        raise ValueError("Invalid routing input.")
    indices = np.where(volume <= router["threshold"], router["lower"], router["higher"])
    return x[np.arange(len(x)), indices]


def conformal_radius(actual, predicted, level=0.90):
    y, p = np.asarray(actual, dtype=float), np.asarray(predicted, dtype=float)
    if y.ndim != 1 or y.shape != p.shape or not 0 < level < 1 or not np.isfinite(y).all() or not np.isfinite(p).all():
        raise ValueError("Invalid calibration input.")
    rank = ceil((len(y) + 1) * level)
    if rank > len(y) or not len(y):
        raise ValueError("Insufficient calibration observations.")
    return float(np.partition(np.abs(y-p), rank-1)[rank-1])


def bounds(predicted, radius):
    p = np.asarray(predicted, dtype=float)
    if not np.isfinite(p).all() or (p < 0).any() or not np.isfinite(radius) or radius < 0:
        raise ValueError("Invalid forecast interval.")
    return np.maximum(0, p-radius), p+radius


def promotion_gate(candidate, incumbent, baseline):
    """Require both metrics to improve or tie; require strict MAE improvement."""
    return (candidate["mae"] < min(incumbent["mae"], baseline["mae"])
            and candidate["rmse"] <= min(incumbent["rmse"], baseline["rmse"]))


def evaluate_one_week(frame):
    """Disjoint target weeks: early selection, middle calibration, late assessment.

    Historical assessment dates were previously inspected; not fresh holdout evidence.
    """
    data = frame.copy()
    data["week_start"] = pd.to_datetime(data["week_start"], errors="raise")
    if data["week_start"].isna().any() or data["StockCode"].isna().any() or data.duplicated(["StockCode", "week_start"]).any():
        raise ValueError("Missing or duplicate prediction keys.")
    weeks = sorted(data["week_start"].unique())
    if len(weeks) < 8:
        raise ValueError("Eight distinct target weeks required.")
    selection = data[data["week_start"].isin(weeks[:-5])]
    calibration = data[data["week_start"].isin(weeks[-5:-3])]
    assessment = data[data["week_start"].isin(weeks[-3:])]
    def arrays(part):
        return (*checked(part["units_sold"], part[list(COLUMNS)]), part["volume"].to_numpy())
    sy, sx, sv = arrays(selection)
    cy, cx, cv = arrays(calibration)
    ty, tx, tv = arrays(assessment)
    weights = fit_weights(sy, sx)
    router = fit_router(sy, sx, sv)
    candidates = {
        "LSTM": (cx[:, 2], tx[:, 2]),
        "Last week": (cx[:, 0], tx[:, 0]),
        "Random Forest": (cx[:, 1], tx[:, 1]),
        "ensemble": (cx @ weights, tx @ weights),
        "adaptive": (route_predictions(cx, cv, router), route_predictions(tx, tv, router)),
    }
    metrics = {}
    for name, (cal, test) in candidates.items():
        radius = conformal_radius(cy, cal)
        lower, upper = bounds(test, radius)
        metrics[name] = {**scores(ty, test), "radius": radius,
                         "coverage": float(((ty >= lower) & (ty <= upper)).mean()),
                         "mean_width": float((upper-lower).mean())}
    for name in ("ensemble", "adaptive"):
        metrics[name]["retrospective_gate"] = bool(promotion_gate(
            metrics[name], metrics["LSTM"], metrics["Last week"]))
    return {"status": "shadow_only", "reason": "Previously inspected historical holdout; fresh evidence required",
            "selection_end": str(selection.week_start.max().date()),
            "calibration_end": str(calibration.week_start.max().date()),
            "assessment_start": str(assessment.week_start.min().date()),
            "assessment_end": str(assessment.week_start.max().date()),
            "rows": [len(selection), len(calibration), len(assessment)],
            "weights": weights.tolist(), "router": router, "metrics": metrics}


def cluster_reliability(distances, radius_by_cluster):
    """Distance and margin flags, not calibrated membership probabilities."""
    x = np.asarray(distances, dtype=float)
    radii = np.asarray(radius_by_cluster, dtype=float)
    if (x.ndim != 2 or x.shape[1] < 2 or radii.shape != (x.shape[1],)
            or not np.isfinite(x).all() or not np.isfinite(radii).all()
            or (x < 0).any() or (radii < 0).any()):
        raise ValueError("Invalid cluster distances.")
    nearest = x.argmin(axis=1)
    ordered = np.sort(x, axis=1)
    margin = (ordered[:, 1]-ordered[:, 0]) / np.maximum(ordered[:, 1], 1e-12)
    return pd.DataFrame({"segment": nearest, "distance": ordered[:, 0],
                         "relative_margin": margin,
                         "outlier": ordered[:, 0] > radii[nearest],
                         "ambiguous": margin < 0.10})


def recommendation_gate(candidate, reference):
    metrics = ("recall", "ndcg", "precision")
    return all(np.isfinite(candidate[m]) and np.isfinite(reference[m])
               and candidate[m] >= reference[m] for m in metrics) and candidate["recall"] > reference["recall"]


def rerank_candidates(pool, popular, owned, k=10, popularity_weight=0.10):
    """Candidate-only reciprocal rank blend; no seen items or duplicates.

    Pool order represents co-purchase/recency relevance. Popularity is a separate
    rank, not an incomparable raw count. No claim of improvement before testing.
    """
    if not 1 <= k <= 30 or not 0 <= popularity_weight <= 1:
        raise ValueError("Invalid reranking settings.")
    ranks = {code: i+1 for i, code in enumerate(dict.fromkeys(popular))}
    selected = {}
    for rank, item in enumerate(pool, 1):
        code = item["stock_code"]
        if code in owned or code in selected or code not in ranks:
            continue
        score = (1-popularity_weight)/(60+rank) + popularity_weight/(60+ranks[code])
        selected[code] = (score, item)
    return [item for _, item in sorted(selected.values(),
            key=lambda pair: (-pair[0], pair[1]["stock_code"]))[:k]]
