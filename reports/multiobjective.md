## Multi-objective optimization

Frozen inference only. SLSQP minimizes selection MAE subject to best individual selection RMSE, with feasible single-model fallback. Per-horizon volume groups use pooled weights below 200 rows. Median residual correction is a separate shadow candidate. Calibration and assessment origins cannot precede previous phase final targets. Final eight historical target weeks are already inspected; longer horizons may lack enough disjoint origins and are explicitly skipped, not assigned invented intervals. Recommendation evaluation accepts only purchases after the frozen artifact cutoff; no such new outcomes are supplied. The existing recommendation reports remain retrospective. No automatic promotion. Run `python -m scripts.evaluate_multiobjective` for measured historical metrics. No new paid dependencies, no base-model training.

### Fixed candidate for fresh-data evaluation

The benchmark at commit `1234dd9` used the final eight historical target weeks ending 28 November 2011. The matched moving-average forecast holds the mean of the four observed weeks before the forecast origin constant across the requested horizon. Both shadow variants failed the historical accuracy gate at both scored horizons. Horizons 3–8 had insufficient disjoint assessment data.

| Horizon | Assessment rows | Corrected blend MAE / RMSE | LSTM MAE / RMSE | Last week MAE / RMSE | Four-week average MAE / RMSE |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 11,506 | 25.623 / 89.723 | 25.584 / 89.733 | 27.395 / 85.334 | 24.356 / 73.421 |
| 2 | 3,834 | 27.793 / 101.157 | 27.716 / 101.152 | 28.259 / 83.549 | 23.713 / 73.151 |

The initial registration for fresh-data testing was the corrected one-week blend. Its historical results are retained for comparison. The one-week candidate mixes the published last-week, Random Forest, and LSTM forecasts in that order:

- Mean sales over the previous four weeks at or below 3.875 units use weights 0.27699193576062653, 0.3583568189741186, and 0.364651245265255.
- Higher-volume products use weights 0, 0, and 1.
- Subtract 0.15429894082404627 units from the blend and clip at zero. Use the incumbent route wherever the blend cannot run and at horizons 2–8. Record fallback use and score the combined route on all incumbent rows.

### Error by sales history

Cohorts use the four weeks through the forecast origin. The volume split is the selection median for each horizon (3.875 units here). The lowest-MAE forecast in each assessment cohort was:

| Cohort | One week | Two weeks |
| --- | --- | --- |
| Lower volume | LSTM (1.62 on 5,414 rows) | LSTM (1.99 on 1,804 rows) |
| Higher volume | Four-week average (44.56 on 6,092 rows) | Four-week average (43.02 on 2,030 rows) |
| No zero-sales weeks | Four-week average (47.08 on 5,214 rows) | Four-week average (44.96 on 1,724 rows) |
| One to three zero-sales weeks | Last week (9.33 on 3,344 rows) | LSTM (9.15 on 1,131 rows) |
| Four zero-sales weeks | Last week (0.28 on 2,948 rows) | Last week (1.30 on 979 rows) |

### Independent evaluation and release

The completed comparison favors the four-week average as the first strategy to test on fresh data. Freeze its four-week window before seeing new outcomes. Use the incumbent for any request without the necessary history and report each fallback. Compare the full route with the incumbent and last-week forecast on common product-weeks at horizons 1 through 8. Keep the corrected blend as a historical shadow comparison. Any future blended candidate should also pass the existing moving-average comparison.

The repo's outcome data ends on 28 November 2011. Independent validation needs newly supplied weekly sales with product codes, week start dates, and units sold, plus enough preceding history and forecast origins to observe all eight horizons. Before considering release, report MAE, RMSE, coverage and fallback use by horizon. Apply the incumbent accuracy and coverage requirements, clean-container API compatibility and rollback checks, and matched p95 latency budget from the [release gates](forecast_promotion.md). The production route and artifacts stay in service while fresh validation is pending.

### Volume-based forecast candidate

On each horizon, the candidate uses LSTM when mean sales over the four weeks through the forecast origin are at or below the selection-period median (3.875 units in this snapshot). Above that cutoff, it uses the four-week moving average. The cutoff is estimated before scoring the assessment rows. This design was motivated by previously inspected cohort results.

| Horizon | Paired rows | Router MAE / RMSE | Four-week average MAE / RMSE |
| --- | ---: | ---: | ---: |
| 1 week | 11,506 | 24.354 / 73.421 | 24.356 / 73.421 |
| 2 weeks | 3,834 | 23.712 / 73.151 | 23.713 / 73.151 |

The router lowered MAE by under 0.002 units at each horizon. Its unrounded RMSE was slightly higher than the moving average at both horizons, so it failed the historical gate. The moving average remains the simpler candidate for independent evaluation. This comparison does not change the serving route or model artifacts.

### Recency-weighted candidate for sparse sales

This fixed historical candidate uses only the four observations through each forecast origin. With at least two zero-sales weeks, it multiplies the recency-weighted share of selling weeks by the average units on selling weeks. The oldest to newest occurrence weights are 1, 2, 3 and 4. An all-zero history produces zero. With fewer than two zero-sales weeks it uses the four-week moving average. The point estimate is held constant across forecast horizons. No weights were fitted to assessment outcomes.

| Horizon | Matched rows | Rows with at least two zero weeks | Candidate MAE / RMSE | Four-week average MAE / RMSE | LSTM MAE / RMSE |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 week | 11,506 | 5,083 | 24.263 / 73.313 | 24.356 / 73.421 | 25.584 / 89.733 |
| 2 weeks | 3,834 | 1,683 | 23.573 / 72.911 | 23.713 / 73.151 | 27.716 / 101.152 |

The candidate improved one-week MAE by 5.16% against LSTM and 0.38% against the moving average. Two-week MAE improved by 14.95% and 0.59%, respectively. It passed the retrospective accuracy gate at both scored horizons. In the cohort with one to three zero weeks, it improved MAE versus the moving average from 10.16 to 9.84 at one week and from 10.73 to 10.25 at two weeks. In that cohort, LSTM still had lower RMSE at both horizons and lower MAE at two weeks.

Freeze the rule above for a fresh-data comparison. The archived snapshot cannot establish independent accuracy or coverage at horizons 3–8. The candidate remains offline until fresh matched outcomes and the [release checks](forecast_promotion.md) are available.

### Run the fresh-data check

Use a CSV with `StockCode`, `week_start` and `units_sold`. Dates must be Mondays. Record zero only when the product was observed and sold no units, and omit unknown product-weeks. Choose the assessment start before inspecting forecast errors.

```powershell
python -m scripts.evaluate_fresh_forecast 'C:\path\weekly_sales.csv' --first-target 2026-08-03 > fresh_forecast_results.json
```

The first assessment target must be on or after 12 December 2011. Include four consecutive observed history weeks before the first target and at least nine weeks of outcomes so that the eight-week horizon can have two distinct forecast origins. Use more origins for a stronger evaluation. The evaluator uses only four recorded weeks through each origin and scores each method on identical observed product-weeks. It reports missing-history exclusions, MAE and RMSE by horizon, and hashes of the input, evaluation code and published LSTM files. A passing accuracy result still requires confirming data provenance, API compatibility, rollback and latency before release.
