# Recommender evaluation

The rolling evaluation uses the final three non-overlapping 30-day purchase windows ending 9 December 2011. For each window it fits the existing co-purchase method and basket-count popularity baseline on all earlier purchases. Returning customers have an identified purchase before the cutoff. Cold-start customers have an ID in the holdout and no eligible earlier purchase with that ID. Anonymous earlier baskets contribute to product counts. Anonymous holdout lines cannot be assigned to a customer.

The target for each buyer is the set of merchandise bought in the holdout that they had never bought before the cutoff. Buyers with only repeat purchases are counted separately in the window report. Products first seen in the holdout still count against recall and ranking scores. Precision, recall, hit rate and nDCG are averages over customer-window observations, so one customer can contribute in more than one window. nDCG rewards relevant items appearing higher in the ranked list. Target catalog coverage is the fraction of target items available in the training catalog. Recommendation catalog coverage divides the number of distinct recommended products in each window by the catalog size, pooling the numerator and denominator across windows.

| Cohort | Customer-windows | Co-purchase Recall@10 | Popularity Recall@10 | Co-purchase nDCG@10 | Popularity nDCG@10 |
|---|---:|---:|---:|---:|---:|
| Returning | 3,214 | 4.14% | 1.78% | 0.0611 | 0.0346 |
| Cold start | 966 | 3.18% | 3.18% | 0.0738 | 0.0738 |

The cold-start tie is expected because co-purchase uses popularity when a buyer has no prior items. The last window reproduces the published Precision@10, Recall@10 and target catalog coverage. These are offline novel-item metrics on observed purchases. The published recommender continues to use the same artifact and ranking routine.

```text
python -m training.cli evaluate-recommender --output-dir runs/recommender-evaluation
```

[Pooled metrics](recommender_evaluation_summary.csv) · [Per-window metrics](recommender_evaluation_folds.csv) · [Window dates and exclusions](recommender_evaluation_windows.csv)
