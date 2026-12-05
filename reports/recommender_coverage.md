# Recommendation coverage and ranking audit

The reranker keeps the first five recency-weighted results. In positions 6–10 it can replace the lowest-ranked product in the most popular catalog decile with the highest-ranked related product outside that decile from positions 11–30. Popularity is determined by training basket counts, with stock codes breaking ties. The swap requires an eligible co-purchase link. New buyers receive the same popularity fallback.

The audit uses the three Step 16 holdouts. It checks every scored list for duplicate products, previously purchased products, and products missing from the training catalog. All lists filled the requested slots. Popular-product exposure is the fraction of filled slots occupied by products in the top catalog decile, using the catalog from each training window. Catalog coverage pools distinct recommended products and catalog sizes across windows.

| Returning buyers, top 10 | Recency-weighted | Reranked |
|---|---:|---:|
| Recall | 4.65% | 4.35% |
| nDCG | 0.0726 | 0.0699 |
| Recommendation catalog coverage | 40.14% | 41.46% |
| Top-decile share of recommendation slots | 43.24% | 35.12% |

The reranker reached more products and reduced popular-product exposure. It lowered both Recall@10 and nDCG@10 relative to the Step 17 candidate. Top-five and cold-start metrics matched exactly. The audit keeps the reranker as an experiment and retains the Step 17 candidate as the stronger accuracy reference. The published recommender continues to serve requests.

```text
python -m training.cli recommendation-coverage --output-dir runs/recommender-coverage
```

[Pooled metrics](recommender_coverage_summary.csv) · [Per-window metrics](recommender_coverage_folds.csv) · [Holdout windows](recommender_coverage_windows.csv)
