"""Reproducible document-level retrieval smoke evaluation; no API calls."""

import argparse
import json
import time
from app.retailgpt import REPORTS, KNOWLEDGE
from app.retailgpt_rag import get_index

CASES = (
    ("lowest error weeks ahead", "forecast_engineering.md"),
    ("model promotion gate coverage candidate", "forecast_promotion.md"),
    ("cold start basket popularity recall", "recommender_evaluation.md"),
    ("Jaccard overlap sample trials", "customer_segment_stability.md"),
    ("FastAPI readiness endpoint", "forecast_engineering.md"),
    ("fold specific winners moving average", "forecast_promotion.md"),
    ("novel item customer windows nDCG", "recommender_evaluation.md"),
    ("random starts aligned membership agreement", "customer_segment_stability.md"),
)


def evaluate(index, semantic):
    hits, reciprocal, times = [], [], []
    for question, expected in CASES:
        start = time.perf_counter()
        chunks = index.rank(question, k=2, semantic=semantic)
        times.append((time.perf_counter() - start) * 1000)
        rank = next((i for i, chunk in enumerate(chunks, 1) if chunk.source == expected), None)
        hits.append(int(rank is not None))
        reciprocal.append(1 / rank if rank else 0)
    return {"queries": len(CASES), "hit_rate_at_2": sum(hits) / len(hits),
            "mrr_at_2": sum(reciprocal) / len(reciprocal),
            "mean_query_ms": sum(times) / len(times)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--require-semantic", action="store_true")
    args = parser.parse_args()
    index = get_index(REPORTS, KNOWLEDGE)
    lexical = evaluate(index, False)
    result = {"chunks": len(index.chunks), "lexical": lexical,
              "semantic_active": index.encoder is not None,
              "hybrid": evaluate(index, True) if index.encoder is not None else None}
    print(json.dumps(result, indent=2))
    if args.require_semantic and index.encoder is None:
        return 1
    return int(lexical["hit_rate_at_2"] < 0.75)


if __name__ == "__main__":
    raise SystemExit(main())
