"""Retrospective recurrent, hybrid ranking and clustering experiments."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.mixture import GaussianMixture
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.preprocessing import PowerTransformer
from sklearn.decomposition import TruncatedSVD
from scipy.sparse import csr_matrix
from threadpoolctl import threadpool_limits

from training.backtest import rolling_windows, split_fold
from training.forecast_challenger import candidate_features
from training.lstm_candidate import fit_candidate
from training.lstm import predict_lstm
from training.random_forest import errors
from training.inputs import read_rfm
from training.segmentation import FEATURES
from training.recommender import recommend
from training.recommender_candidates import recency_rankers
from training.recommender_evaluation import run_recommender_evaluation


def recurrent(source, output):
    from tensorflow import keras

    results = []
    for fold, _, prefix in rolling_windows(source, 3):
        frame = candidate_features(prefix)
        train, validation, test = split_fold(frame)
        best = (float("inf"), None, None, None)
        for architecture in ("lstm", "gru", "cnn_lstm"):
            columns = ["history_4", "history_3", "history_2", "history_1"]
            keras.backend.clear_session()
            model, scaler, _ = fit_candidate(
                train, validation, history_columns=columns, units=24,
                loss="huber", optimizer="adamw", dropout=0.1,
                epochs=12, architecture=architecture,
            )
            val = predict_lstm(model, scaler, validation, columns)
            for weight in (0.25, 0.5, 0.75, 1.0):
                blended = weight * val + (1 - weight) * validation["previous_4_mean"]
                score = errors(validation["units_sold"], blended)["mae"]
                if score < best[0]:
                    prediction = predict_lstm(model, scaler, test, columns)
                    best = (score, architecture, weight, prediction)
        baseline = test["previous_4_mean"].to_numpy()
        score, architecture, weight, prediction = best
        if score >= errors(validation["units_sold"], validation["previous_4_mean"])["mae"]:
            architecture, weight, prediction = "moving_average", 0.0, baseline
        rows = test[["StockCode", "week_start", "units_sold"]].copy()
        rows["candidate"] = weight * prediction + (1 - weight) * baseline
        rows["moving_average"] = baseline
        rows["fold"], rows["architecture"], rows["weight"] = fold, architecture, weight
        results.append(rows)
    joined = pd.concat(results, ignore_index=True)
    joined.to_csv(output / "recurrent_predictions.csv", index=False)
    summary = pd.DataFrame([
        {"model": name, "rows": len(joined), **errors(joined["units_sold"], joined[name])}
        for name in ("moving_average", "candidate")
    ])
    summary.to_csv(output / "recurrent_summary.csv", index=False)
    print(summary.to_string(index=False), flush=True)


def hybrid_rankers(model, train, cutoff):
    rankers = recency_rankers(model, train, cutoff)
    lines = train.dropna(subset=["CustomerID"])[["CustomerID", "StockCode"]].drop_duplicates()
    users, customers = pd.factorize(lines["CustomerID"].astype(str), sort=True)
    products = lines["StockCode"].map(model["product_index"]).to_numpy()
    matrix = csr_matrix((np.ones(len(lines)), (users, products)),
                        shape=(len(customers), len(model["products"])))
    components = min(32, min(matrix.shape) - 1)
    if components < 1:
        return rankers
    svd = TruncatedSVD(n_components=components, random_state=42)
    with threadpool_limits(limits=2):
        vectors = svd.fit_transform(matrix)
    customer_index = {customer: i for i, customer in enumerate(customers)}

    def rank(customer, k):
        key = str(customer)
        base = rankers["recency_co_purchase"](customer, max(50, k))
        if key not in customer_index:
            return base[:k]
        owned = model["history"].get(key, [])
        scores = vectors[customer_index[key]] @ svd.components_
        scores[[model["product_index"][code] for code in owned]] = -np.inf
        order = np.argsort(-scores, kind="stable")[:100]
        fused = {}
        for pos, item in enumerate(base, 1):
            fused[item["stock_code"]] = 1 / (20 + pos)
        for pos, index in enumerate(order, 1):
            if np.isfinite(scores[index]):
                code = model["products"][index]
                fused[code] = fused.get(code, 0) + 1 / (20 + pos)
        return [{"stock_code": code} for code in sorted(fused, key=lambda x: (-fused[x], x))[:k]]

    def diversified(customer, k):
        # Preserve the strongest ranks; use recency candidates for the tail.
        if str(customer) not in customer_index:
            return rank(customer, k)
        protected = min(5, k)
        selected = rank(customer, protected)
        seen = {item["stock_code"] for item in selected}
        for item in rankers["recency_co_purchase"](customer, max(50, k)):
            if len(selected) >= k:
                break
            if item["stock_code"] not in seen:
                selected.append(item)
                seen.add(item["stock_code"])
        return selected

    return {**rankers, "hybrid_svd": rank, "hybrid_diversified": diversified}


def segmentation(source, output):
    features = read_rfm(source)[FEATURES]
    rows = []
    with threadpool_limits(limits=2):
        for kind in ("kmeans", "gmm"):
            for k in (2, 3, 4, 5):
                def fit(data, seed):
                    transform = PowerTransformer().fit(data)
                    scaled = transform.transform(data)
                    model = (KMeans(n_clusters=k, n_init=10, random_state=seed)
                             if kind == "kmeans" else GaussianMixture(n_components=k, random_state=seed))
                    model.fit(scaled)
                    return transform, model
                transform, model = fit(features, 42)
                scaled = transform.transform(features)
                labels = model.predict(scaled)
                if len(np.unique(labels)) < 2:
                    continue
                stability = []
                for seed in range(5):
                    t, m = fit(features.sample(frac=0.8, random_state=seed), seed)
                    stability.append(adjusted_rand_score(labels, m.predict(t.transform(features))))
                rows.append({"model": kind, "clusters": k,
                             "silhouette": silhouette_score(scaled, labels),
                             "min_cluster": int(np.bincount(labels, minlength=k).min()),
                             "min_ari": min(stability), "mean_ari": np.mean(stability)})
    result = pd.DataFrame(rows)
    result.to_csv(output / "segmentation_summary.csv", index=False)
    print(result.to_string(index=False), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("experiment", choices=["recurrent", "recommendation", "segmentation"])
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    if args.experiment == "recurrent":
        recurrent(args.source, args.output)
    elif args.experiment == "segmentation":
        segmentation(args.source, args.output)
    else:
        run_recommender_evaluation(args.source, args.output,
                                   candidate_factory=hybrid_rankers,
                                   report_prefix="hybrid", audit_exposure=True)
        print(pd.read_csv(args.output / "hybrid_summary.csv").to_string(index=False))


if __name__ == "__main__":
    main()
