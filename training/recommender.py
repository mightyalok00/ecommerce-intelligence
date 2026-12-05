import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix, diags

HOLDOUT_DAYS = 30
MIN_SHARED_BASKETS = 2
TOP_K = 10


def merchandise_purchases(retail):
    """Keep positive merchandise purchases, including anonymous baskets."""
    retail = retail.copy()
    retail["InvoiceDate"] = pd.to_datetime(retail["InvoiceDate"])
    sale = (
        ~retail["InvoiceNo"].str.upper().str.startswith("C", na=False)
        & retail["Quantity"].gt(0)
        & retail["UnitPrice"].gt(0)
        & retail["StockCode"].str.fullmatch(r"[0-9]{5}[A-Za-z]*", na=False)
    )
    return retail.loc[sale, ["InvoiceNo", "StockCode", "CustomerID", "InvoiceDate", "Description"]]


def purchase_holdout(retail):
    """Filter merchandise purchases and hold out the last 30 calendar days."""
    purchases = merchandise_purchases(retail)
    cutoff = purchases["InvoiceDate"].max().normalize() - pd.Timedelta(days=HOLDOUT_DAYS - 1)
    train = purchases.loc[purchases["InvoiceDate"] < cutoff]
    test = purchases.loc[purchases["InvoiceDate"] >= cutoff]
    assert train["InvoiceDate"].max() < test["InvoiceDate"].min()
    assert not set(train["InvoiceNo"]).intersection(test["InvoiceNo"])
    return purchases, train, test, cutoff


def fit_recommender(lines):
    """Fit basket-normalized co-purchase scores and retain the V1 artifact schema."""
    basket_lines = lines[["InvoiceNo", "StockCode"]].drop_duplicates()
    invoice_idx, invoices = pd.factorize(basket_lines["InvoiceNo"], sort=True)
    product_idx, products = pd.factorize(basket_lines["StockCode"], sort=True)
    baskets = csr_matrix(
        (np.ones(len(basket_lines), dtype=np.int32), (invoice_idx, product_idx)),
        shape=(len(invoices), len(products)),
    )

    support = np.asarray(baskets.sum(axis=0)).ravel()
    pairs = (baskets.T @ baskets).tocsr()
    pairs.setdiag(0)
    pairs.data[pairs.data < MIN_SHARED_BASKETS] = 0
    pairs.eliminate_zeros()
    weights = diags(1 / np.sqrt(support))
    similarity = (weights @ pairs @ weights).tocsr()

    known = lines.dropna(subset=["CustomerID"])
    histories = known.groupby("CustomerID")["StockCode"].agg(lambda values: set(values))
    descriptions = (
        lines.dropna(subset=["Description"]).sort_values("InvoiceDate", kind="stable")
        .drop_duplicates("StockCode", keep="last").set_index("StockCode")["Description"]
    )
    return {
        "products": products.tolist(),
        "product_index": {code: i for i, code in enumerate(products)},
        "similarity": similarity,
        "history": {str(customer): sorted(items) for customer, items in histories.items()},
        "popular": products[np.argsort(-support, kind="stable")].tolist(),
        "support": dict(zip(products, support.tolist())),
        "descriptions": descriptions.to_dict(),
        "through": lines["InvoiceDate"].max().isoformat(),
        "version": "cooccurrence_v1",
    }


def recommend(model, customer_id, k=TOP_K, popularity_only=False, *, history_weights=None):
    """Rank unseen items and fill remaining slots by basket popularity."""
    if k < 1:
        return []

    owned = set(model["history"].get(str(customer_id), ()))
    results = []
    if owned and not popularity_only:
        source_codes = sorted(owned)
        source_indices = [model["product_index"][code] for code in source_codes]
        links = model["similarity"][source_indices]
        if history_weights is not None:
            weights = np.array([history_weights[code] for code in source_codes])
            links = links.multiply(weights[:, None]).tocsr()
        scores = links.max(axis=0).toarray().ravel()
        scores[source_indices] = 0

        # Product indices follow stock-code order, which also breaks score ties.
        best = np.argsort(-scores, kind="stable")[:k]
        for index in best[scores[best] > 0]:
            code = model["products"][index]
            source = source_codes[int(links[:, int(index)].argmax())]
            results.append({
                "stock_code": code, "description": model["descriptions"].get(code, ""),
                "method": "co_purchase", "score": float(scores[index]),
                "reason": f"Often bought in the same basket as {source}",
            })

    used = owned | {item["stock_code"] for item in results}
    for code in model["popular"]:
        if len(results) == k:
            break
        if code not in used:
            results.append({
                "stock_code": code, "description": model["descriptions"].get(code, ""),
                "method": "popularity", "score": model["support"][code],
                "reason": "Popular in earlier purchase baskets",
            })
    return results


def evaluate_recommender(validation_model, test):
    """Compare co-purchase and popularity at ten on novel holdout items."""
    k = TOP_K
    test_items = test.dropna(subset=["CustomerID"]).groupby("CustomerID")["StockCode"].agg(set)
    test_rows = []
    for customer, items in test_items.items():
        history = set(validation_model["history"].get(str(customer), ()))
        relevant = items - history
        if not relevant:
            continue

        for method in ("co_purchase", "popularity"):
            recommended = recommend(validation_model, customer, k, popularity_only=method == "popularity")
            codes = {item["stock_code"] for item in recommended}
            assert len(codes) == len(recommended) and not (codes & history)
            hits = len(codes & relevant)
            test_rows.append({
                "customer_id": customer,
                "group": "returning" if history else "cold_start",
                "method": method,
                "precision_at_10": hits / k,
                "recall_at_10": hits / len(relevant),
                "novel_items": len(relevant),
                "novel_items_in_training": sum(code in validation_model["product_index"] for code in relevant),
            })

    details = pd.DataFrame(test_rows)
    all_buyers = details.assign(group="all")
    metrics = pd.concat([all_buyers, details]).groupby(["group", "method"]).agg(
        customers=("customer_id", "size"),
        precision_at_10=("precision_at_10", "mean"),
        recall_at_10=("recall_at_10", "mean"),
        novel_items=("novel_items", "sum"),
        novel_items_in_training=("novel_items_in_training", "sum"),
    )
    metrics["catalog_coverage"] = metrics.pop("novel_items_in_training") / metrics.pop("novel_items")
    return metrics
