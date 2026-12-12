# CSV report notes

Use these notes to choose a report, identify what one row represents, and compare results on the same basis. The [reports index](README.md) links the methods and release decisions behind the tables.

## Sales and basket analysis

Sales amounts are in GBP. Gross sales exclude returns. Net sales deduct the positive `returns_value` from gross sales. The dataset ends on 9 December 2011, so the last month is partial.

| Report | What a row means |
| --- | --- |
| [sales_eda_monthly.csv](sales_eda_monthly.csv) | One month with gross sales, returns, net sales, and distinct purchase orders. |
| [sales_eda_country.csv](sales_eda_country.csv) | One country with its net sales over the snapshot. |
| [mysql_monthly_net_sales.csv](mysql_monthly_net_sales.csv) | One month's net sales from the MySQL reporting view. Use `month` to reconcile it with the EDA totals. |
| [top_product_pairs.csv](top_product_pairs.csv) | One pair of stock codes. `baskets_together` counts purchase invoices containing both products. |

## Released forecasts

Forecast errors are measured in units unless the column describes training loss or coverage. MAE is the average absolute error. RMSE gives larger misses more weight. Signed error is forecast minus recorded sales, so a positive `mean_error` indicates overforecasting on average. A product-week is one stock code in one target week.

| Report | What a row means |
| --- | --- |
| [weekly_demand_validation_metrics.csv](weekly_demand_validation_metrics.csv) | One model or forest depth on validation weeks. The persistence baseline has a blank `depth`. |
| [weekly_demand_test_metrics.csv](weekly_demand_test_metrics.csv) | One model's MAE and RMSE on the final one-week holdout before adding LSTM predictions. |
| [weekly_demand_test_predictions.csv](weekly_demand_test_predictions.csv) | One held-out stock code and week, with recorded units and forecasts from last week's sales and Random Forest. |
| [lstm_test_metrics.csv](lstm_test_metrics.csv) | One model on the matched one-week release holdout, including LSTM, Random Forest, and last-week sales. |
| [lstm_test_predictions.csv](lstm_test_predictions.csv) | One matched product-week, with recorded units and all three forecasts. `lstm_error` is LSTM units minus recorded units. |
| [lstm_training_history.csv](lstm_training_history.csv) | One training epoch. `loss` and `val_loss` are scaled mean squared errors. Use the holdout metrics for error in units. |
| [lstm_weekly_errors.csv](lstm_weekly_errors.csv) | One test week, with the sum of signed LSTM errors and their mean per product-week. |
| [forecast_horizon_metrics.csv](forecast_horizon_metrics.csv) | One model, lead time in weeks, and demand-volume group. Compare models at the same horizon and group, and check `samples`. |
| [model_training_dates.csv](model_training_dates.csv) | One artifact's model name, version, and recorded training date. The dates identify the artifacts used in monitoring. |

## Forecast experiments

A fold is a chronological train, validation, and test split. Validation selects settings and the later test period measures them. Compare scores within the same fold and evaluation population. Rolling scores and release holdout scores use different windows.

| Report | What a row means |
| --- | --- |
| [backtest_windows.csv](backtest_windows.csv) | One rolling fold with the dates of its three splits, test row count, forest depth, and LSTM epoch count. |
| [backtest_fold_metrics.csv](backtest_fold_metrics.csv) | One model's errors in one rolling fold. `test_rows` gives the number of scored product-weeks. |
| [backtest_summary.csv](backtest_summary.csv) | One model across the pooled backtest rows. Its RMSE is computed across predictions, so it can differ from the average of fold RMSEs. |
| [baseline_coverage.csv](baseline_coverage.csv) | One fold, with total test rows and the subset that has the lag needed for a seasonal baseline. |
| [baseline_fold_metrics.csv](baseline_fold_metrics.csv) | One baseline, fold, and scoring scope. Compare seasonal and nonseasonal forecasts on matched rows using `scope`. |
| [baseline_summary.csv](baseline_summary.csv) | One pooled baseline per scoring scope. Check coverage before comparing errors across scopes. |
| [forecast_diagnostic_one_week.csv](forecast_diagnostic_one_week.csv) | One model within an overall or subgroup slice. `dimension` and `group` identify the slice used to assign `is_lowest_mae`. |
| [forecast_diagnostic_horizons.csv](forecast_diagnostic_horizons.csv) | One model in a horizon and volume group. `is_lowest_mae` flags a winner within that comparison. |
| [forecast_interval_fold_metrics.csv](forecast_interval_fold_metrics.csv) | One fold, model, and interval coverage target. Calibration rows precede the test rows. `radius` and `mean_width` are in units. |
| [forecast_interval_summary.csv](forecast_interval_summary.csv) | One model and interval coverage target across test rows. Compare the target with empirical coverage. `coverage_gap` is empirical minus nominal coverage. |
| [forest_tuning_search.csv](forest_tuning_search.csv) | One forest setting in one fold, with its validation errors and a `selected` flag. |
| [forest_tuning_windows.csv](forest_tuning_windows.csv) | One fold's dates and selected settings, with the corresponding validation scores and test row count. |
| [forest_tuning_fold_metrics.csv](forest_tuning_fold_metrics.csv) | One fitted model or baseline scored on the fold's held-out weeks. |
| [forest_tuning_summary.csv](forest_tuning_summary.csv) | One model's errors across the tuning experiment's pooled test rows. |
| [lstm_experiment_search.csv](lstm_experiment_search.csv) | One sequence length and layer size per fold. Eligible row counts reflect usable history. Scored row counts show the comparison sample. |
| [lstm_experiment_windows.csv](lstm_experiment_windows.csv) | One fold's chosen sequence length, layer size, validation dates, test dates, and sample sizes. |
| [lstm_experiment_fold_metrics.csv](lstm_experiment_fold_metrics.csv) | One model's errors per experiment fold on comparable target rows. |
| [lstm_experiment_summary.csv](lstm_experiment_summary.csv) | One model across matched experiment rows. Its test count differs from the full rolling backtest because sequences need prior history. |

## Customers and segments

RFM stands for recency, frequency, and monetary value. Recency is days since the latest purchase relative to the reference date. Segment IDs identify groups in the published fit.

| Report | What a row means |
| --- | --- |
| [customer_segments.csv](customer_segments.csv) | One identified customer, with recency, distinct purchase invoice count, net spend in GBP, and assigned segment. |
| [customer_segment_profiles.csv](customer_segment_profiles.csv) | One segment, with its buyer count and median days, orders, and net spend in GBP. |
| [customer_cluster_scores.csv](customer_cluster_scores.csv) | One candidate cluster count. Inertia measures within-cluster spread. Silhouette measures cohesion and separation. |
| [segment_stability_runs.csv](segment_stability_runs.csv) | One refit or resampling trial. The adjusted Rand index compares partitions. Agreement compares labels after alignment. |
| [segment_stability_details.csv](segment_stability_details.csv) | One published segment in one trial. Retention is the share of published members kept in the aligned group. Jaccard divides overlap by the union. |
| [segment_stability_summary.csv](segment_stability_summary.csv) | One experiment and published segment, with group sizes, overlap statistics, and the number of trials below the study threshold. |

## Recommendations

Compare methods at the same list length `k`, within the same cohort and time window. Precision is the share of the requested positions that retrieve relevant items. Recall is the share of held-out target items retrieved. Hit rate is the share of evaluated cases with at least one hit. NDCG weighs hits near the top more heavily. Target catalog coverage describes targets available to recommend. Recommendation catalog coverage divides recommended product counts by catalog product counts. Across folds, it uses the sums of the two counts, so a product may count in more than one fold. These rate columns use fractions, so 0.0472 means 4.72%.

| Report | What a row means |
| --- | --- |
| [customer_recommendations.csv](customer_recommendations.csv) | One ranked product for an identified customer. The method, score, and reason describe the ranking signal and its explanation. |
| [popular_products.csv](popular_products.csv) | One fallback item. The popularity score counts earlier purchase baskets containing the item. |
| [recommender_test_metrics.csv](recommender_test_metrics.csv) | One cohort and ranking method on the published holdout at `k=10`. Compare the row counts alongside the metrics. |
| [recommender_evaluation_windows.csv](recommender_evaluation_windows.csv) | One rolling reference window, with the train cutoff, exclusive holdout end, and inclusion or exclusion counts. |
| [recommender_evaluation_folds.csv](recommender_evaluation_folds.csv) | One reference method, fold, cohort, and list length, with ranking results and catalog counts. |
| [recommender_evaluation_summary.csv](recommender_evaluation_summary.csv) | One reference method, cohort, and list length aggregated over customer-windows. A returning customer can contribute to more than one window. |
| [recommender_candidate_windows.csv](recommender_candidate_windows.csv) | One window used to compare the alternative ranking method with the reference methods. |
| [recommender_candidate_folds.csv](recommender_candidate_folds.csv) | One candidate or reference method on a fold and cohort at the specified list length. |
| [recommender_candidate_summary.csv](recommender_candidate_summary.csv) | One candidate or reference method aggregated over matching customer-windows, per cohort and list length. |
| [recommender_coverage_windows.csv](recommender_coverage_windows.csv) | One fold used to test the coverage reranker with the historical purchase cutoff and holdout exclusions. |
| [recommender_coverage_folds.csv](recommender_coverage_folds.csv) | One method, fold, cohort, and list length. `fill_rate` divides listed by requested slots. `top_decile_share` measures the share of listed slots given to the most popular tenth of the catalog. |
| [recommender_coverage_summary.csv](recommender_coverage_summary.csv) | One method aggregated across windows per cohort and list length. Read coverage and popularity exposure alongside precision, recall, and fill rate. |
