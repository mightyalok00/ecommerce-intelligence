"""Evaluate novel-product recommendations on rolling purchase windows."""

from collections import defaultdict
from functools import partial
from math import ceil, log2

import pandas as pd

from .inputs import TrainingInputError, read_retail
from .recommender import HOLDOUT_DAYS, TOP_K, fit_recommender, merchandise_purchases, recommend

WINDOWS = 3
RANKS = (5, TOP_K)
METHODS = ("co_purchase", "popularity")
METRICS = ("precision", "recall", "hit_rate", "ndcg")


def purchase_windows(purchases, windows=WINDOWS):
    if purchases.empty:
        raise TrainingInputError("no eligible merchandise purchases")
    end = purchases["InvoiceDate"].max().normalize() + pd.Timedelta(days=1)
    span = pd.Timedelta(days=HOLDOUT_DAYS)
    dates = purchases["InvoiceDate"]
    for fold in range(1, windows + 1):
        start = end - span * (windows + 1 - fold)
        stop = start + span
        train = purchases.loc[dates.lt(start)]
        test = purchases.loc[dates.ge(start) & dates.lt(stop)]
        if train.empty or test.empty:
            raise TrainingInputError(f"fold {fold} needs purchases before and within its holdout")
        if set(train["InvoiceNo"]).intersection(test["InvoiceNo"]):
            raise TrainingInputError(f"fold {fold} splits an invoice across training and holdout")
        yield fold, start, stop, train, test


def ranking_metrics(codes, relevant, k):
    ranks = [rank for rank, code in enumerate(codes[:k], start=1) if code in relevant]
    dcg = sum(1 / log2(rank + 1) for rank in ranks)
    ideal = sum(1 / log2(rank + 1) for rank in range(1, min(k, len(relevant)) + 1))
    return {
        "precision": len(ranks) / k, "recall": len(ranks) / len(relevant),
        "hit_rate": float(bool(ranks)), "ndcg": dcg / ideal,
    }


def evaluate_window(model, test, extra_rankers=None, *, audit_exposure=False):
    rankers = {
        method: partial(recommend, model, popularity_only=method == "popularity")
        for method in METHODS
    }
    rankers.update(extra_rankers or {})
    items = test.dropna(subset=["CustomerID"]).groupby("CustomerID")["StockCode"].agg(set)
    rows = []
    exposure = defaultdict(set)
    excluded = 0
    catalog = set(model["products"])
    head = set(model["popular"][:ceil(len(catalog) / 10)]) if audit_exposure else set()
    for customer, purchases in items.items():
        history = set(model["history"].get(str(customer), ()))
        group = "returning" if history else "cold_start"
        relevant = purchases - history
        if not relevant:
            excluded += 1
            continue
        for method, rank in rankers.items():
            ranked = rank(customer, TOP_K)
            codes = [item["stock_code"] for item in ranked]
            unique = set(codes)
            if (len(codes) > TOP_K or len(unique) != len(codes)
                    or unique & history or not unique <= catalog):
                raise ValueError("recommendations must be unique, unseen products from the training catalog")
            for k in RANKS:
                chosen = codes[:k]
                audit = {
                    "listed_slots": len(chosen), "requested_slots": k,
                    "top_decile_slots": sum(code in head for code in chosen),
                } if audit_exposure else {}
                rows.append({
                    "group": group, "method": method, "k": k,
                    "targets": len(relevant), "targets_in_catalog": len(relevant & catalog),
                    **ranking_metrics(codes, relevant, k), **audit,
                })
                for cohort in ("all", group):
                    exposure[(cohort, method, k)].update(chosen)
    if not rows:
        raise TrainingInputError("holdout has no identified customers with novel-item targets")
    details = pd.DataFrame(rows)
    details = pd.concat([details, details.assign(group="all")], ignore_index=True)
    coverage = pd.DataFrame([
        {"group": group, "method": method, "k": k, "recommended_products": len(codes),
         "catalog_products": len(catalog)}
        for (group, method, k), codes in exposure.items()
    ])
    return details, coverage, excluded


def summarize(details, coverage, groups):
    audit_totals = {
        name: (name, "sum")
        for name in ("listed_slots", "requested_slots", "top_decile_slots") if name in details
    }
    scores = details.groupby(groups, as_index=False).agg(
        customer_windows=("targets", "size"), targets=("targets", "sum"),
        targets_in_catalog=("targets_in_catalog", "sum"),
        **{name: (name, "mean") for name in METRICS}, **audit_totals,
    )
    coverage = coverage.groupby(groups, as_index=False)[["recommended_products", "catalog_products"]].sum()
    scores = scores.merge(coverage, on=groups, validate="one_to_one")
    if audit_totals:
        scores["fill_rate"] = scores.listed_slots / scores.requested_slots
        scores["top_decile_share"] = scores.top_decile_slots / scores.listed_slots.where(scores.listed_slots.gt(0))
    return scores.assign(
        target_catalog_coverage=scores["targets_in_catalog"] / scores["targets"],
        recommendation_catalog_coverage=scores["recommended_products"] / scores["catalog_products"],
    )


def run_recommender_evaluation(source, output, *, candidate_factory=None,
                               report_prefix="recommender_evaluation", audit_exposure=False):
    purchases = merchandise_purchases(read_retail(source))
    details, coverage, windows = [], [], []
    methods = set(METHODS)
    for fold, start, stop, train, test in purchase_windows(purchases):
        model = fit_recommender(train)
        candidates = candidate_factory(model, train, start) if candidate_factory else {}
        methods.update(candidates)
        scores, catalogs, excluded = evaluate_window(model, test, candidates, audit_exposure=audit_exposure)
        details.append(scores.assign(fold=fold))
        coverage.append(catalogs.assign(fold=fold))
        windows.append({
            "fold": fold, "train_last_purchase": train["InvoiceDate"].max().isoformat(),
            "holdout_start": start.date().isoformat(),
            "holdout_end_exclusive": stop.date().isoformat(),
            "identified_buyers": test["CustomerID"].nunique(), "repeat_only_buyers_excluded": excluded,
            "anonymous_purchase_lines": int(test["CustomerID"].isna().sum()),
        })
    details = pd.concat(details, ignore_index=True)
    coverage = pd.concat(coverage, ignore_index=True)
    grouping = ["group", "method", "k"]
    summarize(details, coverage, ["fold", *grouping]).to_csv(output / f"{report_prefix}_folds.csv", index=False)
    summarize(details, coverage, grouping).to_csv(output / f"{report_prefix}_summary.csv", index=False)
    pd.DataFrame(windows).to_csv(output / f"{report_prefix}_windows.csv", index=False)
    return {"windows": windows, "holdout_days": HOLDOUT_DAYS, "ranks": RANKS, "methods": sorted(methods)}
