# Model optimization closeout — 2026-12-07

Released baseline: e0f4c9f28b8cda9fb7ea2ef2a8d97bb2f165e1f8.
Experimental evaluation: 38e906f57b017df42e8a0a5b8f0d810e928b22d7.
Evidence: [optimization run 3](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47780899813), [initial experiments](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47777899441), [forecast challenger run](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47776317085).
The four workflows on the evaluated revision passed. This is a retrospective experiment report, not a new serving release.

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

| Metric | Co-purchase | Recency | Hybrid SVD |
|---|---:|---:|---:|
| Precision | 5.36% | 5.88% | 7.26% |
| Recall | 3.92% | 4.31% | 5.19% |
| Hit rate | 35.26% | 37.63% | 43.37% |
| NDCG | 0.0640 | 0.0729 | 0.0889 |
| Catalog coverage | 35.83% | 40.15% | 29.67% |

Hybrid improves relevance but reduces coverage. Cold-start performance is unchanged. Decision: HOLD until accuracy/coverage tradeoff and fixed artifact compatibility are validated.

## Segmentation

Retain published K-Means (silhouette 0.4438577). Experimental three-cluster K-Means scored 0.443276; three-component GMM scored 0.357487 with mean subsample ARI 0.991938 and minimum cluster size 270. These alternative characteristics merit study but do not establish business superiority. No production change.

## RetailGPT

The lexical source-ranking challenger achieved Hit@5 99/100 versus 87/100, MRR@5 0.935833 versus 0.831167. This compares distinct-source candidate retrieval against the original chunk ranking on previously examined author-labelled questions; it is not factual answer accuracy or a fresh independent benchmark. Decision: HOLD serving changes pending fresh labels, factual evaluation and compatibility.

## Release decision

Retain original release. Retrospective experimentation and decision review are complete; genuinely independent generalization, fixed candidate packaging, multi-horizon accuracy, latency and API validation are not demonstrated. Do not imply deployment of candidates. Original academic screenshots and presentation describe the released application and remain applicable. For presentation, use this report as a separate experimental-results appendix, not as a claim that the displayed application has changed.
