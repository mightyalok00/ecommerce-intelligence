# Alternative recommender comparison

The candidate uses the existing basket co-purchase similarities and discounts each product in a customer's purchase history with a 30-day half-life. It uses the last eligible purchase of that product before the cutoff. The strongest weighted link determines the rank. The candidate uses the same catalog, seen-item exclusions, stock-code tie breaks, and popularity fallback as the current recommender. The half-life is an experiment setting and was held fixed across all three holdouts.

| Returning buyers, pooled at 10 | Recall | nDCG | Recommendation catalog coverage |
|---|---:|---:|---:|
| Popularity | 1.78% | 0.0346 | 1.84% |
| Current co-purchase | 4.14% | 0.0611 | 35.82% |
| Recency-weighted co-purchase | 4.65% | 0.0726 | 40.14% |

The candidate improved returning-buyer Recall@10 in each of the three windows and by 0.51 percentage points across 3,214 customer-window observations. In the 966 cold-start observations, every method returned the same popularity fallback, with Recall@10 of 3.18%. The evaluation reproduces the Step 16 baseline results and window boundaries exactly. These results support taking the candidate into the next ranking and coverage checks. The published recommender remains in use.

```text
python -m training.cli compare-recommenders --output-dir runs/recommender-candidates
```

[Pooled metrics](recommender_candidate_summary.csv) · [Per-window metrics](recommender_candidate_folds.csv) · [Holdout windows](recommender_candidate_windows.csv)
