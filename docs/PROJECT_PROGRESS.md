# Ecommerce Intelligence project progress

All 24 repository steps are documented below. See the [final handoff](../reports/capstone_submission_audit.md#final-handoff) for verification and remaining presentation and hosting checks.

## Historical checkpoint — 3 December 2026

- Python 3.12.10 is verified in .venv.
- The workbook is saved under data. MySQL staging contains 541,909 verified lines and 25,900 distinct invoices.
- The staging audit and dashboard SQL are saved under sql. The monthly and product dashboard views were verified in MySQL.
- sql/schema.sql and sql/analytics_queries.sql ran successfully. The five normalized tables exist and are empty. The query pack covers all eight PDF exercises.
- The import folder preserves the original one-time import files. The SQL references a temporary MySQL path and should not be rerun against populated staging.

## Plan recorded on 3 December 2026

Build load_data.py and load_normalized.sql. Load customers and products before orders and order_items. Read MySQL credentials locally. Preserve blank customer IDs as NULL, preserve all staging lines, and use the earliest invoice timestamp for the 43 invoices with multiple timestamps. Their timestamps fall on the same day and their customer IDs and countries are consistent.

Verify 25,900 orders and 541,909 order items, then run the loader again and verify zero new rows. Run all eight analytics exercises on the loaded data and compare monthly net sales against the staging reports. The ER diagram is still pending.

## 4 December update

The loader is now in notebooks/load_data.ipynb, with SQL in notebook cells. Python syntax was checked. The database load and rerun verification are pending.

## Data quality notebook

Installed notebook dependencies and saved requirements.txt. Ran notebooks/01_data_quality.ipynb on all 541,909 source rows and verified reports/online_retail_profile.html. The normalized MySQL load still needs an authenticated notebook run.

## Normalized database loaded

Ran the notebook SQL through authenticated MySQL Workbench in batches and committed 4,372 customers, 4,070 product codes, 25,900 orders, and 541,909 order items. Every order item matched its staging row. A second pass added zero rows. The Python notebook itself still needs a credentialed run. Next: run the eight analytics exercises on the populated tables and reconcile monthly net sales.

## Capstone brief and remaining milestones

Source: AI-Powered E-Commerce Intelligence & Recommendation Platform, student project brief, 10 pages. Pages 3–4 specify the SQL exercises; page 9 lists milestones and final deliverables.

1. Data audit: profiling report generated. Finish the problem statement, data dictionary, cleaning rules, cleaned output, and a reproducible source-to-database workflow. Verify the Python loader with a local MySQL sign-in.
2. SQL foundation: normalized data is loaded and the Workbench rerun added zero rows. Next, execute all eight exercises in sql/analytics_queries.sql on the populated tables, reconcile all 13 monthly net sales totals against staging, and save the ER diagram.
3. EDA and features: use notebooks for exploration, RFM customer features, and time-series demand features.
4. ML: train and evaluate customer segmentation and supervised demand prediction.
5. Deep learning: compare LSTM forecasting with the baseline and supervised model on the same holdout.
6. Recommendations: build and evaluate a product co-occurrence baseline.
7. Application: connect the data and models to Streamlit.
8. Delivery: test the complete workflow and prepare the setup guide, report, demo, and deployment. GitHub remains deferred until the user requests it.

## SQL milestone verification

Ran exercises 1–5 and 7–8 on the populated MySQL tables. All 13 monthly net sales totals matched staging exactly. MySQL used range access with idx_order_datetime and idx_order_customer_datetime. The inactivity check returned 2,633 prior buyers for November 2011.

Exercise 6: Workbench timed out on the full SQL self-join. MySQL exported 517,256 distinct invoice/product rows, and notebooks/02_product_pairs.ipynb calculated the top 25 pairs. The top pair was 22386 and 85099B in 825 baskets. Results are in reports/top_product_pairs.csv. The ER diagram is in reports/database_er_diagram.md.

The standalone Python loader still needs a credentialed run. Next project stage: EDA, RFM, and weekly demand notebooks.

## EDA and features

Ran notebooks/03_sales_eda.ipynb, 04_customer_rfm.ipynb, and 05_weekly_demand.ipynb with the project Python environment. All 13 EDA monthly net sales totals matched the MySQL dashboard export. Sales charts and summaries are in reports. Data through 9 December 2011 makes the final month partial.

Data/processed contains 4,338 RFM customers using 10 December 2011 as the reference date, and 175,154 merchandise product-weeks across 52 complete weeks. Weekly lags and rolling means use earlier weeks only. Next: fit customer segmentation and a chronological demand baseline.

## Machine learning

Ran notebooks/06_customer_segmentation.ipynb and 07_demand_forecast.ipynb. Saved load-tested models in artifacts. K-Means grouped 4,338 customers into three segments (silhouette 0.4439). The Random Forest beat last week on the eight held-out weeks (MAE 28.946 vs 29.443, RMSE 97.446 vs 109.422). Next: use reports/weekly_demand_test_predictions.csv to compare the LSTM on the same product-week keys.

## Deep learning forecast

Ran notebooks/08_lstm_forecast.ipynb with TensorFlow 2.22.0 and Keras 3.16.0. The LSTM used four prior weeks per prediction, a training-only scaler, and validation-based early stopping. Compared the same 30,171 product-weeks across the same eight test weeks. LSTM MAE/RMSE: 26.021/95.851. Random Forest: 28.946/97.446. Last week: 29.443/109.422. Saved model and scaler in artifacts and training history, comparison chart, and predictions in reports. Next: build and evaluate recommendations using a chronological holdout.

## Product recommendations

Ran notebooks/09_product_recommender.ipynb. Held out 10 November to 9 December 2011. Across 1,523 buyers, co-purchase with popularity fallback scored 4.72% Precision@10 and 3.93% Recall@10, versus 3.05% and 1.92% for popularity. Refit on all valid merchandise purchases and saved the model in artifacts/product_recommender_v1.joblib, rankings for 4,334 buyers in reports/customer_recommendations.csv, and the cold-start list in reports/popular_products.csv. Next: build the six-page Streamlit app.

## Streamlit application

Built app/app.py and app/data_sources.py with six pages. Tested the dashboard filters, LSTM and Random Forest forecasts, customer lookup, personalized and cold-start recommendations, and monitoring. The default saved snapshot matched the MySQL net sales export. Live MySQL is configurable through the process environment. Local run instructions are in app/README.md. Deployment and submission checks are pending.

## End-to-end checks and submission files

Verified the Streamlit overview with the live MySQL analytics view, including 9,769,872.05 pounds in net sales and 19,960 purchase orders. France returned 197,403.90 pounds and 392 purchase orders. The customer lookup, LSTM forecast, and recommendation pages passed.

The authenticated normalized loader reconciled 4,372 customers, 4,070 products, 25,900 orders, and 541,909 order items. Both runs added zero rows against the populated database. Notebook 10 exported 539,392 cleaned lines and verified that raw staging did not append to the existing 541,909 lines. The new raw loader's empty-table insertion path was not exercised.

Saved README.md, reports/data_dictionary.md, reports/capstone_report.md, and reports/demo_outline.md. Public deployment, a demo recording or final live presentation, and GitHub submission are pending.

## FastAPI forecast backend

Added api/main.py and shared app/forecasting.py. FastAPI serves GET /health and POST /predict on localhost:8000. The request validates merchandise stock codes, model names and horizons of 1 to 8 weeks. The response includes model version, a UTC prediction timestamp, and dated weekly predictions.

Verified that the HTTP forecasts match the direct forecast for Last week, Random Forest, and LSTM. Invalid requests returned 422 and unknown products returned 404. Streamlit used the running API in the integration check and retains a labeled local fallback if the service is unreachable.

## Dashboard updates and fresh database verification

SQL Analytics now shows monthly net sales and orders for the active filters. Model Monitoring shows recorded training dates and the actual prediction timestamp after a forecast. Both were verified with Streamlit and the local FastAPI service.

The raw workbook loader inserted 541,909 rows into an empty test database. The normalized loader filled all four retail tables. Both loaders added zero rows on rerun. Results are saved in reports/fresh_database_validation.txt. Dashboard screenshots are saved in reports.

The combined Streamlit and FastAPI launcher passed local checks. Public deployment still requires a hosting account sign-in. GitHub submission is deferred.

## Step 1/24 — Reusable model training

Notebooks 06–09 call the Python modules in training/ for K-Means, Random Forest, LSTM, and co-purchase recommendations. The notebooks still generate the original reports and model files. The reproduction script includes the training modules when it copies the notebooks to an isolated workspace.

The extraction preserves silhouette-based cluster selection, the chronological forecast split, the training-only LSTM scaler and shared forecast holdout, and the recommender's basket scoring and popularity fallback. The published model files, evaluation results, and serving code are unchanged. The forecast release check now fingerprints the extracted training source alongside the notebook entry points. Focused tests exercise the training paths on small fixtures alongside the existing smoke tests.

## Step 2/24 — Command-line model training

Run `python -m training.cli --help` to train K-Means, Random Forest, LSTM, or the co-purchase recommender individually with the reusable Step 1 modules. Each run writes model files and evaluation CSVs to a new directory. The LSTM accepts a matching Random Forest holdout CSV from the published reports or a separate run. The README gives examples for all four models.

## Step 3/24 — Training input validation

The training command and notebooks 06–09 use shared readers that check required columns, dates, numeric fields, and unique customer or product-week keys before fitting. The readers accept missing lag history so the existing split can exclude rows with incomplete histories. The workbook reader preserves anonymous purchases and repeated basket lines for the recommender. Input errors identify the file and affected fields.

## Step 4/24 — Training run manifests

Each command publishes a `run_manifest.json` with its model and evaluation files. The manifest records the dataset hash and the LSTM comparison hash, selected training settings, random seeds where used, dependency versions, and output hashes. The command checks the inputs again before publishing the run directory.

## Step 5/24 — Rolling forecast backtests

The backtest command refits the Random Forest and LSTM across three expanding windows by default and compares both with last-week sales on identical one-week-ahead targets. It recalculates forecast features from earlier sales, reserves validation weeks for model selection, and exports split dates, predictions, fold metrics, pooled metrics, and a manifest to a new run directory.

The published weekly dataset backtest scored each method on 86,597 product-weeks from 20 June to 28 November 2011. Pooled one-week MAE was 26.52 units for last-week sales, 24.38 for Random Forest, and 23.48 for LSTM. See [window dates](../reports/backtest_windows.csv), [fold metrics](../reports/backtest_fold_metrics.csv), and [pooled metrics](../reports/backtest_summary.csv).

## Step 6/24 — Moving-average and seasonal forecast baselines

The baselines command reuses the Step 5 predictions and verifies their hashes against the backtest manifest. It compares a trailing four-week average and a seasonal naïve forecast using sales from exactly 13 weeks earlier as a quarterly proxy. On all 86,597 product-weeks, the moving average had a pooled MAE of 22.90 units and RMSE of 80.62. On the 81,953 rows with 13-week history, its MAE was 22.20 units, followed by LSTM at 22.68, Random Forest at 23.62, last-week sales at 25.70, and seasonal naïve at 30.39. A 52-week lag had zero matches. See [pooled metrics](../reports/baseline_summary.csv), [fold metrics](../reports/baseline_fold_metrics.csv), and [coverage](../reports/baseline_coverage.csv).

## Step 7/24 — Random Forest tuning

The `tune-forest` command evaluates eight combinations of tree depth, minimum leaf size, and feature fraction on each rolling validation window. It refits the selected candidate before scoring the reserved test weeks. On the same 86,597 product-weeks as Steps 5 and 6, pooled MAE was 24.59 units for the tuned forest, compared with 24.38 for the original forest and 22.90 for the four-week moving average. The final fold selected the original settings and reproduced the original predictions. The published model remains in service. See the [search scores](../reports/forest_tuning_search.csv), [selected settings](../reports/forest_tuning_windows.csv), and [pooled results](../reports/forest_tuning_summary.csv).

## Step 8/24 — Forecast error diagnostics

The `diagnose` command reuses the verified baseline and tuning runs to compare one-week MAE, RMSE, and bias by recent product volume and zero-sales frequency. Cohort labels use only the four weeks before each target. Across 86,597 paired product-weeks, the four-week average led the higher-volume group at 44.05 units MAE. LSTM led the lower-volume group at 2.08 and the group with one to three prior zero-sales weeks at 11.36. LSTM, last-week sales, and the four-week average tied at 0.64 when all four prior weeks had zero sales.

In the separate recursive serving evaluation, LSTM led overall at weeks 2–5 and last-week sales led at weeks 6–8. LSTM led the lower-volume group at every evaluated horizon. The longer-horizon report provides volume groups and sample counts, while the zero-sales groups come from the one-week rolling predictions. See [one-week cohorts](../reports/forecast_diagnostic_one_week.csv) and [weeks 2–8](../reports/forecast_diagnostic_horizons.csv).

## Step 9/24 — LSTM history and size experiment

The experiment tested four weeks with 12 units, eight weeks with 12 units, and eight weeks with 24 units. Each candidate fit its scaler on training rows and used the common eight-week-history validation cohort for early stopping and MAE selection. Eight weeks with 12 units won the first fold. Eight weeks with 24 units won the other two.

On the same 84,551 held-out product-weeks, the experimental LSTM scored 21.73 MAE and 81.53 RMSE. The current LSTM setup scored 23.03 MAE and 81.95 RMSE, and the four-week moving average scored 22.51 MAE and 80.22 RMSE. Requiring eight weeks of history excludes 2,046 of the original 86,597 test rows. The published LSTM remains in service. See the [validation trials](../reports/lstm_experiment_search.csv), [fold coverage](../reports/lstm_experiment_windows.csv), and [pooled metrics](../reports/lstm_experiment_summary.csv).

## Step 10/24 — Forecast uncertainty

The `intervals` command reuses the LSTM experiment predictions to evaluate 80% and 90% one-week prediction intervals. Each fold uses absolute errors from strictly earlier folds to set its radius. Fold 1 supplies calibration data. Folds 2 and 3 contribute 57,668 shared test rows per model and level.

At the 90% nominal level, actual coverage was 88.47% for experimental LSTM, 88.30% for the current LSTM setup, and 87.99% for the four-week moving average. Their mean interval widths were 62.06, 68.45, and 63.39 units respectively. All models fell below both nominal coverage targets. See [pooled metrics](../reports/forecast_interval_summary.csv) and [fold metrics](../reports/forecast_interval_fold_metrics.csv).

## Step 11/24 — Forecast model promotion criteria

The [promotion policy](../reports/forecast_promotion.md) defines paired accuracy, coverage, multi-horizon, runtime, and artifact and API gates. The experimental LSTM passed both MAE checks. Its RMSE exceeded the moving average and its eight-week history requirement left 2,046 incumbent rows uncovered. A fixed candidate bundle and longer-horizon, latency, fallback, and API evidence are still pending. The [decision](../reports/forecast_promotion_decision.json) is hold. The published model remains in service.

## Step 12/24 — Forecast benchmarks

The [benchmark script](../scripts/benchmark_forecasting.py) recorded the host, dependency versions, fixture hash, median and p95 latency, and sampled process memory. The 175,154-row feature workload took 1,258.57 ms median with 218.31 MiB sampled peak RSS. On the 128-product training sample, median Random Forest time was 361.75 ms and median LSTM time was 5.16 s. The published models were measured on warm one- and eight-week forecasts for one and 1,000 products. For an eight-week batch, p95 was 405.73 ms for LSTM and 491.38 ms for Random Forest. The measurements cover the Python forecast path. See the [benchmark baseline](../reports/forecast_benchmark_baseline.json).

## Step 13/24 — Faster weekly demand features

Notebook 05 and the rolling backtest share a vectorized lag calculation. The four-week average sums four prior observations within each product. The backtest still excludes rows with gaps in the required history. Exact feature checks passed on all 175,154 published rows, and Notebook 05 regenerated the published CSV byte-for-byte after line-ending normalization.

On the same fixture and host, median feature generation fell from 1,258.57 ms to 65.52 ms (19.2×). Sampled peak process RSS rose from 218.31 to 220.69 MiB. The measurement covers feature generation with the input already loaded. See the [before-and-after benchmark](../reports/demand_feature_benchmark.json).

## Step 14/24 — Faster batch forecasts

The serving path reuses a TensorFlow graph for LSTM, evaluates Random Forest trees serially to reduce dispatch overhead, and repeats the clipped latest value directly for persistence. Published model artifacts were reused. Before-and-after predictions were compared for single products and 1,000-product batches, including a year boundary. The largest LSTM difference was 0.000122 units, and the 72 published horizon metric rows matched within 0.001 units.

On the Step 12 benchmark fixture and host, eight-week p95 batch latency for 1,000 products fell from 405.73 ms to 44.40 ms for LSTM. Random Forest median batch time fell from 414.04 ms to 282.70 ms, and its p95 rose from 491.38 ms to 516.76 ms. These measurements cover the local forecast function. See the [full comparison](../reports/batch_forecast_benchmark.json).

## Step 15/24 — Customer segment stability

The saved K-Means pipeline reproduced all 4,338 published assignments. Across 10 random starts and 10 customer subsamples, both large segments stayed above the 90% overlap threshold. The 34-customer frequent-high-spender segment kept its members in all random-start trials, but fell below the threshold in three subsample trials and shrank to 19 customers in the least stable trial. The published assignments remain in service. See the [segment profiles and stability audit](../reports/customer_segment_stability.md).

## Step 16/24 — Rolling recommender evaluation

The evaluation fits co-purchase and popularity on purchases before each of three 30-day holdouts. It reports ranking and catalog coverage metrics at five and ten recommendations for returning and cold-start buyers. Returning-buyer Recall@10 was 4.14% for co-purchase and 1.78% for popularity across 3,214 customer-windows. Both scored 3.18% on 966 cold-start customer-windows. The final window reproduced the published metrics for both methods. See the [recommender evaluation](../reports/recommender_evaluation.md).

## Step 17/24 — Alternative recommender comparison

A co-purchase candidate with a 30-day recency half-life increased returning-customer Recall@10 from 4.14% to 4.65% and nDCG@10 from 0.0611 to 0.0726 on the same three holdouts. Recommendation catalog coverage rose from 35.82% to 40.14%. All methods shared the same cold-start fallback. The published model remains in service. See the [candidate comparison](../reports/recommender_candidates.md).

## Step 18/24 — Recommendation coverage and ranking audit

A one-slot reranker widened returning-buyer catalog coverage from 40.14% to 41.46% and reduced top-decile exposure from 43.24% to 35.12% on the matched holdouts. Recall@10 fell from 4.65% to 4.35% and nDCG@10 from 0.0726 to 0.0699, so the reranker remains an experiment. Every scored list filled its slots without duplicates or previously purchased products. Top-five and cold-start metrics matched the recency candidate exactly. The published recommender remains in use. See the [coverage and ranking audit](../reports/recommender_coverage.md).

## Step 19/24 — Dashboard forecast and recommendation explanations

Demand forecasting explains the selected model's inputs, how longer forecasts use earlier estimates, and how its historical errors were measured at the selected horizon. Recommendations distinguish items linked to a prior purchase from the popularity fallback and show the supporting stock code where available. Dashboard tests verify the explanation after model and horizon changes and confirm that the recommendation order still matches the published data.

## Step 20/24 — Model monitoring

The dashboard reports the age of the latest complete sales week, the published training dates, and missing model files. Weekly data is flagged after 14 days and model training dates after 180 days. The shift check compares matching products across four weeks ending at the final LSTM training cutoff and the latest four complete weeks. The published snapshot flagged the 45.2% rise in mean sales across 3,554 products. The 7.0 percentage-point decline in zero-sales share stayed within tolerance.

Session forecasts are matched to recorded sales by product and target week. The dashboard reports missing actuals as pending and shows MAE and bias once actuals arrive. Forecast tracking is limited to the current browser session and runs when Model monitoring is opened. The historical evaluation remains available alongside these checks.

## Step 21/24 — API failure handling

The forecast API validates its weekly input and the model's returned dates and unit values. Readiness uses a product with enough history and returns 503 if data or any required model is unavailable. Liveness still responds during data and model failures. Forecasts return 422 for invalid input or insufficient product history, 404 for unknown products, and 503 for unavailable data or invalid model output. Report deadlines and reported forecast timeouts return 504. API responses omit internal failure details, while server logs retain diagnostics.

Tests cover malformed data, missing artifacts after a successful load, startup recovery, invalid model output, and report cancellation at the deadline. Successful forecast and MySQL report response formats are unchanged.

## Step 22/24 — Clean-checkout reproduction check

GitHub Actions now runs a miniature raw-workbook-to-forecast reproduction. Notebook 05 prepares 128 product-weeks from a generated 32-week workbook. The CLI trains a fresh Random Forest in a temporary directory and records its input and output hashes. The check starts FastAPI on loopback and matches an HTTP prediction against the newly trained artifact. Readiness loads the published LSTM alongside the fresh forest. The existing smoke checks still cover the dashboard, the published forecasts, and the standalone container.

## Step 23/24 — Deployment and rollback rehearsal

The deployment workflow builds separate dashboard/API images for the candidate and a pinned known-good release. It checks both services, the Model monitoring page, API readiness, and an eight-week forecast. It simulates missing model files, verifies readiness returns 503 while liveness stays up, and repeats the checks after restoring the earlier image. Docker and Railway packaging now include the monitoring baseline report. The hosted Streamlit URL redirects to sign-in. The rehearsal uses isolated containers and does not change the hosted deployment.

## Step 24/24 — Final audit and handoff

The [final handoff](../reports/capstone_submission_audit.md#final-handoff) maps the recorded work to the release evidence, the submission checklist, the deployment guide, and the demo. The audit confirmed that the published model files match the pre-roadmap commit `d30d60d`. The submission and demo instructions now reflect the hosted dashboard's sign-in requirement and the current dashboard labels. All 24 repository steps are recorded. Hosted access for reviewers and delivery of the presentation remain open.


## Model optimization Step 1/12 — Experimental LSTM (in progress)

Added a separate retrospective promotion evaluation that routes missing candidate
product-weeks to the incumbent LSTM. It verifies shared keys and forecasts, rejects
invalid values and duplicate keys, and recomputes promotion gates over the entire
reference population. The original standalone decision is retained.

The promotion CLI now additionally exports `forecast_promotion_with_fallback.json`,
`forecast_routed_predictions.csv`, and `forecast_routed_summary.csv`. The fallback
report is an offline evaluation, not a change to live inference. Focused unit tests
cover complete routing, RMSE failure, invalid values and duplicate keys.

Pending: rerun on verified experiment inputs, compare new loss/optimizer settings
on validation windows, train a fixed candidate, verify all served horizons and
runtime/API compatibility. Existing published model artifacts remain unchanged.
No new model metrics or production promotion are claimed.


### Step 1 continuation

The LSTM trainer now accepts explicit loss, optimizer, dropout and epoch-limit
settings while preserving the original defaults. Rolling experiments include
Huber/AdamW and regularized MSE/AdamW candidates, selected on common validation
rows with RMSE as a tie-breaker. A bounded CI test trains three candidates on
64 real retail products selected by pre-validation sales volume, and emits
validation metrics and matched held-out scores for the incumbent configuration
and the validation-selected candidate. This sample check is not a production
promotion benchmark. Full-history reruns and operational gates remain open.

## Release finalization (5 December 2026)

Added targeted Python dependency compatibility constraints and a separate test dependency file, a fixture-based MySQL 8 integration workflow, a credential-free environment template, and corrected release documentation. Existing published model files and their training modules are untouched. See [finalization audit](../reports/finalization_audit.md) for the evidence and remaining hosted/administrative checks. New CI results must be checked before treating this change as validated.

## RetailGPT Step 1/8

Implemented the isolated OpenRouter free-only text client and mocked contract tests. No published model artifacts or existing endpoints changed. See [client setup](../reports/retailgpt.md). Live inference and subsequent chatbot integration remain outstanding; verify CI for this revision.

## RetailGPT Steps 2–8 implementation

Added shared bounded analytics engine, TF-IDF retrieval, optional read-only MCP, existing-model forecast and report tools, authenticated optional chat endpoint, floating Streamlit dialog and offline tests. No trained artifacts changed. CI, live OpenRouter inference and browser/hosted acceptance checks remain separate.

## RetailGPT free model routing

Added catalog-driven zero-price text model selection for analytics, reasoning and conversation, with bounded cached discovery and fallback to openrouter/free. Added offline routing tests and an opt-in safe live verification command. Live credential configuration and inference are not verified by mocked CI.

## RetailGPT four-step NLP upgrade

Added normalized input, secret-safe history, bounded cached hybrid retrieval with opt-in offline pretrained MiniLM, conservative evidence-ID JSON decoding, and regression/evaluation tests. The default cloud installation remains lightweight and uses lexical retrieval. No fitted retail model or scaler changed. Real pretrained encoder and hosted inference verification are separate from mocked tests.

## Adaptive hybrid intelligence shadow engine

Added frozen-model volume routing, one-week convex ensemble, residual calibration, recommendation rank blend, segment distance flags and chronological retrospective evaluation. Candidates remain shadow-only pending fresh independent outcomes. Production API, RetailGPT and artifacts unchanged.

## Multi-objective optimization

Frozen inference only. SLSQP minimizes selection MAE subject to best individual selection RMSE, with feasible single-model fallback. Per-horizon volume groups use pooled weights below 200 rows. Median residual correction is a separate shadow candidate. Calibration and assessment origins cannot precede previous phase final targets. Final eight historical target weeks are already inspected; longer horizons may lack enough disjoint origins and are explicitly skipped, not assigned invented intervals. Recommendation evaluation accepts only purchases after the frozen artifact cutoff; no such new outcomes are supplied. The existing recommendation reports remain retrospective. No automatic promotion. Run `python -m scripts.evaluate_multiobjective` for measured historical metrics. No new paid dependencies, no base-model training.

## 6 December — frozen-model validation and documentation

The robustness audit ran on `f08ca0d`: 139 tests and three CI workflows passed. All five model artifacts were unchanged. The public executive overview rendered from the saved snapshot. The [verification snapshot](../reports/verification_snapshot.md) consolidates measured results and distinguishes historical accuracy, synthetic robustness and unverified hosted behavior. Existing demo captures are retained until new images can be verified and stored.

## 6 December — portfolio capture

Captured the public executive overview and stored the PNG in `reports/demo/`. The README gallery links the new capture separately from archived views. The previous documentation revision passed all three CI workflows. No application or model files changed.


## Dashboard capture update — 6 December 2026

On 6 December 2026, the public dashboard rendered all seven navigation pages, including MySQL reports, plus the eight-week forecast and RetailGPT dialog. Captures show the snapshot-backed UI; they do not establish a live database connection or external LLM answer accuracy. No provider request was sent. GitHub Actions and locally rendered Swagger captures are also available. No public standalone API URL is verified.

[Current screenshot index](../reports/demo/README.md). The previous revision `fc0401a` passed all three CI workflows: [smoke](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47631664888), [MySQL](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47631664881), [rollback](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47631664887).


GitHub Actions workflow history was captured on 6 December: [CI screenshot](../reports/demo/2026-12-06-actions.png). It records the prior successful revision and the next running revision, not a later CI result.


## FastAPI documentation capture

Swagger was rendered from the exact API source at `0def90a` in an isolated local service with the repository-pinned FastAPI, Uvicorn, MCP and httpx versions. `/health` returned `{"status":"ok"}`; OpenAPI exposed `/chat`, `/health`, `/ready`, `/metrics`, `/predict` and `/reports/{report}`. This documentation-only run did not load trained artifacts or execute prediction, chat or database requests. It is not a hosted API availability check.

[Swagger screenshot](../reports/demo/2026-12-06-swagger.png). All eleven planned screenshots now have current captures.


## Verified audit update — 6 December 2026

[Final release verification](../reports/final_release_verification.md) documents 139 passing tests, three successful workflows, 540/540 frozen API requests, and 100-question document retrieval (Hit@5 87%, MRR@5 0.831167). The 22-slide presentation now contains all eleven genuine captures. Setuptools 84.1.0 passed CI compatibility. All five published model hashes remain unchanged. Results are from revision b54454c; hosted capacity, answer-level accuracy and full transitive security are not established.
