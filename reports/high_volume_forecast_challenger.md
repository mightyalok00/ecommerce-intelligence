# High-volume forecast challenger

**Pilot-readiness assessment: 80/100.** The median-based rule lowered one-week MAE by **8.94%** versus the fold-trained LSTM and **6.64%** versus the four-week mean across three rolling windows. The frozen candidate passed clean-container serving checks. Promotion remains **HOLD** pending validation on newly observed sales.

The source is the existing Online Retail weekly snapshot. Three non-overlapping eight-week assessment windows ended on 8 August, 3 October, and 28 November 2011. Each LSTM and scaler was fitted within its fold. The project had previously examined the test windows.

## Error audit and rule

The high-volume group accounted for 57.5%, 58.0%, and 68.9% of absolute error and 78.6%, 70.9%, and 86.2% of squared error for the four-week mean in the three test windows. The group was defined using the 90th percentile of the four-week mean in the training window. The cutoffs were 63.00, 64.00, and 64.75 units.

For the high-volume group, validation selected a blend of the four-week mean and median. The candidate minimized validation MAE across median weights of 0, 0.25, 0.50, 0.75, and 1.00, subject to validation RMSE at or below the mean. All three folds chose the full median. Below or at the cutoff, the candidate used the four-week mean. Those estimates were held constant through the requested horizon. The LSTM rolled its own predictions forward recursively.

## Matched historical results

MAE and RMSE are in units. Both competitors and the challenger used the same product-weeks within each horizon.

| Horizon | Rows | Origins | Fold-trained LSTM MAE / RMSE | Four-week mean MAE / RMSE | Challenger MAE / RMSE |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 86,597 | 24 | 23.479 / 82.355 | 22.902 / 80.615 | 21.381 / 79.364 |
| 2 | 75,550 | 21 | 25.437 / 87.777 | 23.647 / 84.180 | 22.217 / 83.696 |
| 3 | 64,578 | 18 | 27.032 / 92.730 | 24.350 / 88.260 | 23.006 / 88.573 |
| 4 | 53,660 | 15 | 28.490 / 92.810 | 25.255 / 88.839 | 23.897 / 88.851 |
| 5 | 42,789 | 12 | 30.934 / 97.872 | 26.363 / 93.003 | 24.922 / 93.152 |
| 6 | 31,971 | 9 | 34.158 / 105.792 | 27.281 / 98.497 | 25.636 / 97.138 |
| 7 | 21,240 | 6 | 36.294 / 106.429 | 26.345 / 92.641 | 24.449 / 91.039 |
| 8 | 10,587 | 3 | 39.887 / 115.604 | 27.633 / 99.141 | 25.747 / 98.392 |

One-week MAE fell 8.94% versus the fold-trained LSTM and 6.64% versus the four-week mean. The challenger beat both on MAE in all three windows. Its one-week RMSE exceeded the LSTM's in the second window (77.630 versus 77.259). At horizons 3–5, its pooled RMSE exceeded the four-week mean's. The paired 95% bootstrap intervals for one-week MAE differences were -2.572 to -1.612 units versus the LSTM and -1.788 to -1.258 versus the mean. The bootstrap resampled the 24 forecast weeks as groups and gives an exploratory interval because it treats weeks as independent.

[Machine-readable metrics and dataset hash](high_volume_forecast_metrics.json).

## Decision

The challenger passes the pooled historical accuracy thresholds on the matched rows. The frozen candidate uses the last fold's threshold of **64.75 units** and full median weight. The earlier folds evaluate the selection procedure, and the last fold evaluates those exact settings on previously inspected dates. The production decision remains **HOLD** pending independent outcomes. See the [forecast promotion gates](forecast_promotion.md).

## Frozen candidate and local serving check

The frozen Python implementation replayed all 30,171 one-week rows in the last window. An isolated API check exercised readiness, eight horizons for products above and below the cutoff, invalid horizons, unknown products, short-history errors, and restoration of the original LSTM route. Single and batch predictions agreed. For products with four observations, the candidate always returns a finite nonnegative forecast. Requests with fewer than four observations retain the existing HTTP 422 behavior.

Local warm prediction p95 met the 1.2× incumbent budget in all four cases. With 10 warmups and 50 timed calls per case, candidate p95 was below 0.35 ms, compared with 2.02–45.43 ms for the incumbent. This measurement covers the prediction function and the candidate's internal fallback. It excludes HTTP transport and hosted service latency.

## Clean-container verification

The same checks passed inside a clean build of the repository's Python 3.12 forecast API image. The test harness mounted the frozen candidate and temporarily substituted it for LSTM inside the test process. Removing the substitution restored the exact original response values and model version. No production route was altered.

| Products × horizon | Challenger p95 (ms) | LSTM p95 (ms) |
| --- | ---: | ---: |
| 1 × 1 week | 0.043 | 1.428 |
| 1 × 8 weeks | 0.029 | 9.438 |
| 1,000 × 1 week | 0.136 | 3.127 |
| 1,000 × 8 weeks | 0.230 | 25.077 |

The timing used 10 warmups and 50 repetitions per case in one process. It measures warm prediction calls without network transport. The candidate met the 1.2× budget in every case. Candidate hashes and detailed measurements are recorded in the machine-readable results.

## Follow-up improvement tests

Two retrospective variants were scored across the same 86,597 one-week product-weeks. Selection used only each fold's validation window. The LSTM blend selected from challenger weights of 0, 0.25, 0.5, 0.75 and 1. The retuned challenger selected a high-volume cutoff from the training distribution and a quantile from 0.35, 0.50 and 0.65, with the original rule also eligible. Both selections minimized validation MAE subject to RMSE no higher than their respective baseline.

| Variant | One-week MAE | One-week RMSE |
| --- | ---: | ---: |
| Fold-trained LSTM | 23.479 | 82.355 |
| Validation-selected LSTM blend | 21.635 | 80.047 |
| Existing high-volume rule by fold | 21.381 | 79.364 |
| Validation-selected cutoff and quantile | 21.361 | 79.733 |

The blend improved on the fold-trained LSTM but had higher pooled MAE and RMSE than the existing high-volume rule at one week. Two folds selected a challenger weight of 1, and the third selected 0.5. The retuned rule saved 0.020 units of MAE and raised RMSE by 0.370 units. It also had higher pooled MAE and RMSE than the existing rule at every horizon from 2 through 8. Keep the frozen 64.75-unit rule and retain the released LSTM until independent validation.

To score both on newly observed weekly sales, select the frozen candidate explicitly:

```powershell
python -m scripts.evaluate_fresh_forecast weekly_sales.csv --first-target YYYY-MM-DD --candidate volume-median-v1
```

The evaluator reports matched forecasts at horizons 1–8, the candidate version, the data hash and the accuracy gates. The input needs four prior Mondays and at least nine assessment weeks to score the eight-week horizon from two origins. The existing sparse-sales evaluator remains available.
