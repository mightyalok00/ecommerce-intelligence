# Model optimization closeout — 2026-12-07

Released baseline: e0f4c9f28b8cda9fb7ea2ef2a8d97bb2f165e1f8.
Experimental evaluation: 38e906f57b017df42e8a0a5b8f0d810e928b22d7; diversified ranking and factual contract verification: 84cb637649ea8db2ff2151e6407be7680f4ae61d.
Evidence: [optimization run 3](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47780899813), [initial experiments](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47777899441), [forecast challenger run](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47776317085).
The four workflows on the evaluated revision passed, including [final optimization run 9](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47783489315). This is a retrospective experiment report, not a new serving release.

## Verification on main

The consolidation merge [`031cd7d`](https://github.com/mightyalok00/ecommerce-intelligence/commit/031cd7de7d9473144964d758628cf8e884a35fd4) passed all four workflows on 7 December 2026. All five tracked production model artifacts matched the pre-merge baseline byte for byte. The forecast release manifest check passed and production promotion remained **HOLD**.

| Workflow | Result |
| --- | --- |
| Capstone smoke tests | [Passed](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47788560529) |
| MySQL integration rehearsal | [Passed](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47788560542) |
| Deployment rollback rehearsal | [Passed](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47788560502) |
| Model optimization experiments | [Passed](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47788560471) |

[GitHub Actions capture](demo/2026-12-07-main-actions.png) · [PowerPoint experimental appendix](../docs/submission/Ecommerce%20Intelligence%20_%20Business%20Capstone.pptx)

## Forecasting: three rolling folds, 86,597 common product-weeks

| Approach | MAE | RMSE |
|---|---:|---:|
| Published forest backtest | 24.3797 | 82.6084 |
| Published LSTM backtest | 23.4792 | 82.3553 |
| Four-week moving average | 22.9020 | 80.6150 |
| ML challenger | 23.2050 | 79.8626 |
| Recurrent challenger | 21.7325 | 82.5252 |
| Equal ML/DL blend | 22.2318 | 80.3614 |

The audit verified common keys, actuals, moving-average values and finite nonnegative forecasts for both challengers. The blend improves baseline MAE by 2.93% and RMSE by 0.31%, not the proposed 5% baseline-relative stretch goals. Fold-specific winners are not a fixed deployable bundle. Decision: HOLD all forecasting changes. Existing serving artifacts remain unchanged.

## Recommendations: same 4,180 customer-windows, k=10

| Metric | Co-purchase | Recency | Hybrid SVD | Diversified hybrid |
|---|---:|---:|---:|---:|
| Precision | 5.36% | 5.88% | 7.26% | 6.58% |
| Recall | 3.92% | 4.31% | 5.19% | 4.79% |
| Hit rate | 35.26% | 37.63% | 43.37% | 41.15% |
| NDCG | 0.0640 | 0.0729 | 0.0889 | 0.0839 |
| Catalog coverage | 35.83% | 40.15% | 29.67% | 37.54% |
| Fill rate | 100% | 100% | 100% | 100% |
| Top-decile exposure | 53.21% | 56.35% | 79.84% | 65.03% |

The diversified hybrid improves all five quality measures over original co-purchase, but reduces relevance versus pure hybrid SVD and has lower coverage than recency-only. Top-decile exposure is higher than the original. Cold-start fallback remains unchanged. Decision: HOLD production changes pending fixed artifact, compatibility and independent validation.

## Segmentation

Retain published K-Means (silhouette 0.4438577). Experimental three-cluster K-Means scored 0.443276; three-component GMM scored 0.357487 with mean subsample ARI 0.991938 and minimum cluster size 270. These alternative characteristics merit study but do not establish business superiority. No production change.

## RetailGPT

The lexical source-ranking challenger achieved Hit@5 99/100 versus 87/100, MRR@5 0.935833 versus 0.831167. This compares distinct-source candidate retrieval against the original chunk ranking on previously examined author-labelled questions; it is not factual answer accuracy or a fresh independent benchmark. Eight deterministic offline factual response contracts passed (8/8) in run 9, testing the existing local answer route, not the experimental retrieval challenger. These are not an independent factual accuracy benchmark. Decision: HOLD serving changes pending fresh labels, candidate end-to-end factual evaluation and compatibility.

## Release decision

Retain original release. Retrospective experimentation and decision review are complete; genuinely independent generalization, fixed candidate packaging, multi-horizon accuracy, latency and API validation are not demonstrated. Do not imply deployment of candidates. The PowerPoint uses the original dashboard captures to illustrate the released application and includes the offline experiments in slides 24–26. Independent forecast validation is pending an observed sales export with product-level weekly totals and sufficient history for the [fresh forecast evaluator](../scripts/evaluate_fresh_forecast.py).
