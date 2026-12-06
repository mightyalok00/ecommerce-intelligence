"""Evaluate frozen recommendation rankings on outcomes strictly after artifact cutoff."""
import numpy as np
import pandas as pd
from app.adaptive_engine import rerank_candidates, recommendation_gate
from training.recommender import recommend


def evaluate_frozen(model, outcomes):
    required = {"CustomerID","StockCode","InvoiceDate"}
    if not required <= set(outcomes) or outcomes.empty:
        raise ValueError("Missing future purchase outcomes.")
    dates = pd.to_datetime(outcomes.InvoiceDate, errors="raise")
    if dates.isna().any() or (dates <= pd.Timestamp(model["through"])).any():
        raise ValueError("Outcomes must be strictly after the frozen artifact cutoff.")
    from training.recommender_evaluation import ranking_metrics
    rows = []
    catalog = set(model["products"])
    for customer, items in outcomes.dropna(subset=["CustomerID","StockCode"]).groupby("CustomerID"):
        owned = set(model["history"].get(str(customer), ()))
        relevant = set(items.StockCode.astype(str))-owned
        if not relevant:
            continue
        pool = recommend(model,str(customer),30)
        for name, ranked in (("published",pool[:10]),
                             ("hybrid",rerank_candidates(pool,model["popular"],owned) if owned else pool[:10])):
            codes = [r["stock_code"] for r in ranked]
            if len(codes)!=len(set(codes)) or set(codes)&owned or not set(codes)<=catalog:
                raise ValueError("Invalid recommendation list.")
            rows.append({"method":name,**ranking_metrics(codes,relevant,10)})
    if not rows:
        raise ValueError("No novel-item outcomes.")
    metrics = pd.DataFrame(rows).groupby("method").mean().to_dict("index")
    return {"metrics":metrics,"customer_windows":len(rows)//2,
            "metric_gate":bool(recommendation_gate(metrics["hybrid"],metrics["published"])),
            "promote":False}
