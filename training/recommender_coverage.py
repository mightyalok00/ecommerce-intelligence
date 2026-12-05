"""Evaluate a conservative recommendation coverage reranker."""

from math import ceil

from .recommender_candidates import HALF_LIFE_DAYS, METHOD, recency_rankers
from .recommender_evaluation import run_recommender_evaluation

PROTECTED_RANKS = 5
POOL_SIZE = 30
DIVERSIFIED = "diversified_recency"


def rerank_for_coverage(pool, k, head):
    """Swap the lowest-ranked eligible head product for a related tail product."""
    selected = pool[:k]
    for position in reversed(range(PROTECTED_RANKS, len(selected))):
        if selected[position]["stock_code"] in head:
            replacement = next((
                item for item in pool[k:]
                if item["method"] == "co_purchase" and item["stock_code"] not in head
            ), None)
            if replacement is not None:
                selected[position] = replacement
            break
    return selected


def coverage_rankers(model, train, cutoff):
    rankers = recency_rankers(model, train, cutoff)
    recency = rankers[METHOD]
    head = set(model["popular"][:ceil(len(model["products"]) / 10)])

    def rank(customer, k):
        if str(customer) not in model["history"] or k <= PROTECTED_RANKS:
            return recency(customer, k)
        return rerank_for_coverage(recency(customer, max(POOL_SIZE, k)), k, head)

    return {**rankers, DIVERSIFIED: rank}


def run_coverage_evaluation(source, output):
    settings = run_recommender_evaluation(
        source, output, candidate_factory=coverage_rankers,
        report_prefix="recommender_coverage", audit_exposure=True,
    )
    return {
        **settings, "recency_half_life_days": HALF_LIFE_DAYS,
        "protected_ranks": PROTECTED_RANKS, "pool_size": POOL_SIZE,
        "max_swaps": 1, "popularity_head_fraction": 0.1,
    }
