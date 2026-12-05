"""Compare refitted customer segments with the published assignments."""

import numpy as np
import pandas as pd
from joblib import load
from scipy.optimize import linear_sum_assignment
from sklearn.base import clone
from sklearn.metrics import adjusted_rand_score, confusion_matrix
from threadpoolctl import threadpool_limits

from .inputs import TrainingInputError, read_csv, read_rfm, require_columns, require_unique_keys
from .segmentation import FEATURES

SEEDS = tuple(range(10))
SAMPLE_FRACTION = 0.8
MIN_JACCARD = 0.9


def align_segments(reference, candidate, labels):
    """Find the one-to-one label mapping that preserves the most customers."""
    counts = confusion_matrix(reference, candidate, labels=labels)
    published_rows, candidate_columns = linear_sum_assignment(counts, maximize=True)
    mapping = {labels[column]: labels[row] for row, column in zip(published_rows, candidate_columns)}
    return np.array([mapping[label] for label in candidate])


def segment_scores(reference, aligned, labels):
    rows = []
    for label in labels:
        published = reference == label
        trial = aligned == label
        common = int(np.count_nonzero(published & trial))
        rows.append({
            "segment": int(label),
            "published_customers": int(published.sum()),
            "trial_customers": int(trial.sum()),
            "retained_customers": common,
            "retention": common / int(published.sum()),
            "jaccard": common / int(np.count_nonzero(published | trial)),
        })
    return rows


def compare_refits(features, published, reference, labels):
    sample_size = int(len(features) * SAMPLE_FRACTION)
    if features.drop_duplicates().shape[0] < len(labels) or sample_size < len(labels):
        raise TrainingInputError("the snapshot is too small to refit the published cluster count")
    rows, segments = [], []
    with threadpool_limits(limits=2):
        for experiment in ("seed", "subsample"):
            for seed in SEEDS:
                model = clone(published)
                fit_rows = features
                omitted_agreement = None
                if experiment == "seed":
                    model.set_params(kmeans__random_state=seed)
                else:
                    fit_rows = features.sample(n=sample_size, random_state=seed).sort_index()
                model.fit(fit_rows)
                candidate = model.predict(features)
                aligned = align_segments(reference, candidate, labels)
                if experiment == "subsample":
                    omitted = ~features.index.isin(fit_rows.index)
                    omitted_agreement = float(np.mean(reference[omitted] == aligned[omitted]))
                run = {"experiment": experiment, "trial_seed": seed}
                rows.append({
                    **run, "fit_customers": len(fit_rows),
                    "adjusted_rand_index": adjusted_rand_score(reference, candidate),
                    "aligned_agreement": float(np.mean(reference == aligned)),
                    "omitted_agreement": omitted_agreement,
                })
                segments.extend({**run, **result} for result in segment_scores(reference, aligned, labels))
    return pd.DataFrame(rows), pd.DataFrame(segments)


def run_segment_stability(source, output, model_file, assignments_file):
    rfm = read_rfm(source)
    assignments = read_csv(assignments_file)
    require_columns(assignments, ("CustomerID", "segment"), assignments_file)
    require_unique_keys(assignments, ["CustomerID"], assignments_file)
    customers = rfm.merge(assignments[["CustomerID", "segment"]], on="CustomerID", how="outer",
                          indicator=True, validate="one_to_one")
    if not customers["_merge"].eq("both").all():
        raise TrainingInputError("RFM data and published segmentation must contain the same customer IDs")

    model = load(model_file)
    clusters = model.named_steps["kmeans"].n_clusters
    labels = np.arange(clusters)
    reference = customers["segment"].to_numpy()
    features = customers[FEATURES]
    with threadpool_limits(limits=2):
        actual = model.predict(features)
    if not np.array_equal(np.unique(actual), labels) or not np.array_equal(actual, reference):
        raise TrainingInputError("the saved segmentation model does not reproduce the published assignments")

    runs, details = compare_refits(features, model, reference, labels)
    summary = details.groupby(["experiment", "segment"], as_index=False).agg(
        trials=("jaccard", "size"),
        published_customers=("published_customers", "first"),
        min_trial_size=("trial_customers", "min"),
        max_trial_size=("trial_customers", "max"),
        min_retention=("retention", "min"),
        median_jaccard=("jaccard", "median"),
        min_jaccard=("jaccard", "min"),
        trials_below_threshold=("jaccard", lambda scores: int(scores.lt(MIN_JACCARD).sum())),
    )
    runs.to_csv(output / "segment_stability_runs.csv", index=False)
    details.to_csv(output / "segment_stability_details.csv", index=False)
    summary.to_csv(output / "segment_stability_summary.csv", index=False)
    return {
        "customers": len(customers), "clusters": clusters, "trial_seeds": SEEDS,
        "sample_fraction": SAMPLE_FRACTION, "jaccard_flag_below": MIN_JACCARD,
        "published_artifact_reproduces_assignments": True,
    }
