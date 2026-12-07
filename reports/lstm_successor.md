# Residual LSTM successor

**Pilot-readiness assessment: 75/100.** The residual model lowered one-week MAE by **11.34%** and RMSE by **3.31%** versus the fold-trained released LSTM recipe. The simpler high-volume rule retained the lower RMSE. The residual model passed clean-container serving checks and remains offline pending independent validation.

The experimental successor applies a bounded LSTM correction to the frozen 64.75-unit high-volume forecast. The four observations enter a 24-unit LSTM as log-transformed sales and deviations from the anchor. The training objective is Huber loss on residuals scaled by the greater of five units and the anchor. The original LSTM recipe, successor weights and correction amount were fitted or selected within each fold before its eight-week test window. The correction weights were 0.50, 0.25, and 0.25. The saved experimental model uses the final fold's weights and 0.25 correction factor.

## Retrospective accuracy

| One-week forecast on 86,597 matched product-weeks | MAE | RMSE |
| --- | ---: | ---: |
| Fold-trained released LSTM recipe | 23.479 | 82.355 |
| Four-week average | 22.902 | 80.615 |
| Frozen high-volume challenger | 21.387 | 79.366 |
| Residual LSTM successor | 20.817 | 79.626 |

The successor reduced pooled one-week MAE by **11.34%** and RMSE by **3.31%** versus the released LSTM recipe. It had lower pooled MAE and RMSE than that recipe at every horizon through week eight. It also had lower MAE than the simpler high-volume challenger at every horizon, with higher RMSE at every horizon. Their one-week MAE difference was 0.570 units. The last horizon had three forecast origins. The dataset and test windows had previously been examined.

## Serving checks

The exact saved model passed readiness, valid requests at all eight horizons, invalid and short-history request handling, single/batch forecast consistency, and rollback restoration in a clean Python 3.12 forecast API container. The compiled forecast rollout matched the reference on 3,867 products at all eight horizons to within the numerical tolerance.

| Products × horizon | Successor p95 (ms) | Released LSTM p95 (ms) |
| --- | ---: | ---: |
| 1 × 1 week | 0.953 | 1.350 |
| 1 × 8 weeks | 2.487 | 9.961 |
| 1,000 × 1 week | 3.071 | 3.217 |
| 1,000 × 8 weeks | 16.773 | 23.950 |

Each timing used 10 warmups and 50 repetitions in a single process. It measured predictions without HTTP transport. The uncompiled eight-week batch implementation initially exceeded the latency budget. The compiled rollout met the 1.2× budget in all four cases on the repeat check.

## Decision

The released artifact remains in service. The residual LSTM is an offline successor with better historical accuracy than the released recipe and a trade-off against the simpler challenger. Promotion remains **HOLD** pending independent validation on newly observed sales. [Forecast promotion gates](forecast_promotion.md) · [High-volume challenger](high_volume_forecast_challenger.md)
