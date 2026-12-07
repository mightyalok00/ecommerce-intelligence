# Forecast model promotion

Promotion requires a versioned forecast bundle, a reproducible evaluation report, and evidence that every gate below passed. Apply the criteria to a fixed candidate before evaluating its reserved test windows. A rolling experiment can establish whether a training approach is worth pursuing. It does not supply a deployable model when each fold selected different settings.

| Gate | Required evidence |
|---|---|
| One-week accuracy | On identical held-out product-weeks, MAE is at least 5% below the incumbent and lower than the four-week moving average. RMSE is no higher than either comparator. The MAE margin uses the same 5% improvement threshold as the existing release check, applied here against the incumbent. |
| Coverage | The candidate serves every row served by the incumbent. If it needs longer histories, a documented fallback must cover the missing rows. Re-evaluate the combined route against the incumbent and moving average on the complete held-out test set. |
| Longer horizons | Score the complete route against the published route at each supported horizon from 2 through 8 weeks, with the same forecast origins and target product-weeks. Require MAE and RMSE to be no higher at any served horizon. |
| Runtime | On the same host and container configuration, use identical fixtures, one worker, 10 warmups and 50 timed repetitions per case. Require candidate p95 latency at most 1.20 times the incumbent for single-product requests and 1,000-product batches, at both one and eight weeks. Include preprocessing, prediction, and fallback routing in the measurement. Record the host and dependency versions. The 20% margin is the proposed latency budget until production measurements provide an absolute target. |
| Artifact and API compatibility | Record candidate artifact and scaler hashes, input feature order and history length, dependency versions, the release version, and the previous bundle for rollback. Load the candidate in a clean FastAPI container. Verify readiness and the existing request and response contract for horizons 1–8, including output dates, nonnegative forecasts, invalid requests, and the short-history fallback. Verify batch and single-product forecasts agree within numerical tolerance. |

The retrospective review command verifies the hashes of the two evaluation runs and recomputes the one-week metrics on paired rows.

```text
python -m training.cli promotion --baseline-dir runs/weekly-baselines --experiment-dir runs/lstm-experiment --output-dir runs/forecast-promotion
```

The command produces an offline decision and leaves operational checks pending. Those checks require evidence from the exact candidate bundle being considered. This command does not change the published forecast release.

## Step 9 decision

**Hold.** The experimental approach passed both MAE checks on 84,551 paired rows (21.73 units versus 23.03 for the incumbent and 22.51 for the moving average). Its RMSE was 81.53, above the moving average's 80.22. Its standalone coverage was 97.64% of 86,597 incumbent rows. The experiment exported predictions from fold-specific winners. Longer-horizon, runtime, fallback, and API compatibility evidence for a fixed bundle is pending. The published LSTM remains the serving model.

[Machine-readable decision](forecast_promotion_decision.json)

## High-volume challenger assessment

The frozen high-volume challenger earned a qualitative **80/100 for pilot readiness** after passing pooled historical accuracy thresholds and clean-container serving checks. The production decision remains **HOLD** pending an independent accuracy backtest. [Measured results and serving checks](high_volume_forecast_challenger.md). The [prospective pilot](prospective_forecast_pilot.md) records frozen forecasts before actuals arrive and scores them using the same accuracy gates.
