"""Read-only shadow previews using the published artifacts."""

from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import load

from app.forecasting import forecast, weekly_demand
from app.adaptive_engine import (
    METHODS, COLUMNS, bounds, cluster_reliability, evaluate_one_week,
    route_predictions, rerank_candidates, recommendation_gate,
)

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
ARTIFACTS = ROOT / "artifacts"
FEATURES = ["recency_days", "frequency", "monetary"]


@lru_cache(maxsize=1)
def historical_policy():
    predictions = pd.read_csv(REPORTS / "lstm_test_predictions.csv", dtype={"StockCode": str})
    predictions["week_start"] = pd.to_datetime(predictions["week_start"])
    weekly = weekly_demand().sort_values(["StockCode", "week_start"])
    volume = weekly.groupby("StockCode")["units_sold"].transform(
        lambda series: series.shift(1).rolling(4).mean())
    features = weekly[["StockCode", "week_start"]].assign(volume=volume)
    paired = predictions.merge(features, on=["StockCode", "week_start"], validate="one_to_one")
    if len(paired) != len(predictions) or paired["volume"].isna().any():
        raise ValueError("Incomplete historical forecast features.")
    return evaluate_one_week(paired)


def forecast_preview(history, weeks):
    if not 1 <= weeks <= 8:
        raise ValueError("Expected one to eight weeks.")
    policy = historical_policy()
    # A one-week calibration must not be reused for multi-step intervals.
    values = [forecast(history, name, weeks) for name in METHODS]
    frame = values[0][["week_start"]].copy()
    x = np.column_stack([value["units_sold"] for value in values])
    frame["published_lstm"] = x[:, 2]
    frame["historical_horizon_candidate"] = np.where(np.arange(1, weeks+1) <= 5, x[:, 2], x[:, 0])
    volume = float(history["units_sold"].tail(4).mean())
    frame["adaptive_one_week"] = np.nan
    frame["ensemble_one_week"] = np.nan
    frame["ensemble_lower_90"] = np.nan
    frame["ensemble_upper_90"] = np.nan
    frame.loc[0, "adaptive_one_week"] = route_predictions(x[:1], [volume], policy["router"])[0]
    point = float(x[0] @ np.asarray(policy["weights"]))
    lower, upper = bounds([point], policy["metrics"]["ensemble"]["radius"])
    frame.loc[0, ["ensemble_one_week", "ensemble_lower_90", "ensemble_upper_90"]] = [point, lower[0], upper[0]]
    return frame


@lru_cache(maxsize=1)
def segment_snapshot():
    customers = pd.read_csv(REPORTS / "customer_segments.csv", dtype={"CustomerID": str})
    model = load(ARTIFACTS / "customer_kmeans_v1.joblib")
    distances = model.transform(customers[FEATURES])
    labels = distances.argmin(axis=1)
    if not np.array_equal(labels, customers["segment"].to_numpy()):
        raise ValueError("Frozen model disagrees with published assignments.")
    radii = [np.quantile(distances[labels == c, c], 0.95) for c in range(distances.shape[1])]
    result = cluster_reliability(distances, radii)
    result["CustomerID"] = customers["CustomerID"].to_numpy()
    return result


def recommendation_audit():
    table = pd.read_csv(REPORTS / "recommender_coverage_summary.csv")
    rows = table.query("group == 'returning' and k == 10").set_index("method")
    return {
        "recency_vs_published": bool(recommendation_gate(rows.loc["recency_co_purchase"], rows.loc["co_purchase"])),
        "diversity_vs_recency": bool(recommendation_gate(rows.loc["diversified_recency"], rows.loc["recency_co_purchase"])),
        "status": "shadow_only",
        "reason": "Previously inspected rolling holdouts; new ranking requires fresh testing.",
    }


@lru_cache(maxsize=1)
def frozen_recommender():
    return load(ARTIFACTS / "product_recommender_v1.joblib")


def recommendation_preview(customer):
    # Reuse the exact existing frozen ranking implementation, without fitting.
    from training.recommender import recommend
    model = frozen_recommender()
    pool = recommend(model, str(customer), 30)
    owned = set(model["history"].get(str(customer), ()))
    if not owned:
        return pool[:10]
    return rerank_candidates(pool, model["popular"], owned)


def shared_basket_counts(pairs):
    """Recover integer training counts from the frozen cosine similarities and supports."""
    model = frozen_recommender()
    index, support, similarity = (model[name] for name in ("product_index", "support", "similarity"))
    return [
        round(float(similarity[index[source], index[product]]) * np.sqrt(support[source] * support[product]))
        if source in index and product in index else 0
        for source, product in pairs
    ]
