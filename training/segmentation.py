import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PowerTransformer
from threadpoolctl import threadpool_limits

FEATURES = ["recency_days", "frequency", "monetary"]


def score_clusters(features):
    """Score candidates on Yeo–Johnson transformed RFM features."""
    transformer = PowerTransformer(method="yeo-johnson")
    scaled = transformer.fit_transform(features)
    rows = []
    with threadpool_limits(limits=2):
        for k in range(2, 9):
            kmeans = KMeans(n_clusters=k, n_init=20, random_state=42)
            labels = kmeans.fit_predict(scaled)
            rows.append((k, kmeans.inertia_, silhouette_score(scaled, labels)))
    scores = pd.DataFrame(rows, columns=["clusters", "inertia", "silhouette"])
    return scaled, scores


def fit_segments(rfm, scores):
    """Fit the silhouette winner and return assignments and profiles."""
    rfm = rfm.copy()
    best_k = int(scores.loc[scores["silhouette"].idxmax(), "clusters"])
    model = make_pipeline(
        PowerTransformer(method="yeo-johnson"),
        KMeans(n_clusters=best_k, n_init=20, random_state=42),
    )
    with threadpool_limits(limits=2):
        rfm["segment"] = model.fit_predict(rfm[FEATURES])

    profile = rfm.groupby("segment").agg(
        customers=("CustomerID", "size"),
        median_days=("recency_days", "median"),
        median_orders=("frequency", "median"),
        median_net_spend=("monetary", "median"),
    )
    return model, rfm, profile, best_k
