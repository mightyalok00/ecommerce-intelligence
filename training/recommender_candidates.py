"""Compare a recency-weighted co-purchase candidate on rolling holdouts."""

import numpy as np

from .recommender import recommend
from .recommender_evaluation import run_recommender_evaluation

HALF_LIFE_DAYS = 30
METHOD = "recency_co_purchase"


def recency_rankers(model, train, cutoff):
    """Weight each customer's source items by their last eligible purchase."""
    latest = train.dropna(subset=["CustomerID"]).groupby(["CustomerID", "StockCode"])["InvoiceDate"].max()
    elapsed_days = (cutoff - latest).dt.total_seconds() / 86400
    weights = np.exp2(-elapsed_days / HALF_LIFE_DAYS)
    histories = {
        str(customer): values.droplevel("CustomerID").to_dict()
        for customer, values in weights.groupby(level="CustomerID")
    }

    def rank(customer, k):
        return recommend(model, customer, k, history_weights=histories.get(str(customer)))

    return {METHOD: rank}


def run_candidate_evaluation(source, output):
    settings = run_recommender_evaluation(
        source, output, candidate_factory=recency_rankers, report_prefix="recommender_candidate",
    )
    return {**settings, "recency_half_life_days": HALF_LIFE_DAYS}
