# Ecommerce Intelligence

A retail analytics app for three decisions: where sales changed, what to reorder, and which products to recommend. Built with MySQL, Python, Streamlit, and FastAPI using the UCI Online Retail dataset.

[![Live dashboard](https://img.shields.io/badge/Live_Dashboard-087D73?style=for-the-badge&logo=streamlit&logoColor=white)](https://eecommerce-intelligence.streamlit.app/)
[![PowerPoint](https://img.shields.io/badge/PowerPoint-B04730?style=for-the-badge)](docs/submission/Ecommerce%20Intelligence%20_%20Business%20Capstone.pptx)
[![Capstone PDF](https://img.shields.io/badge/Capstone_PDF-315D73?style=for-the-badge)](reports/capstone_walkthrough.pdf)
[![SQL queries](https://img.shields.io/badge/SQL_Queries-1E6286?style=for-the-badge&logo=mysql&logoColor=white)](sql/analytics_queries.sql)
[![Local setup](https://img.shields.io/badge/Local_Setup-675397?style=for-the-badge)](#run-the-dashboard-locally)
[![Test results](https://img.shields.io/badge/Test_Results-34495E?style=for-the-badge&logo=githubactions&logoColor=white)](https://github.com/mightyalok00/ecommerce-intelligence/actions/workflows/smoke.yml)

[Capstone walkthrough (PDF)](reports/capstone_walkthrough.pdf) · [Capstone report](reports/capstone_report.md) · [Submission checklist](reports/submission_checklist.md) · [Final verification and handoff](reports/capstone_submission_audit.md#final-handoff) · [MySQL MCP setup](mcp_server/README.md) · [Project progress](docs/PROJECT_PROGRESS.md) · [Release notes](docs/RELEASE_NOTES.md)

## Results at a glance

A retail analytics application that connects transaction preparation, SQL reporting, customer segmentation, product-level forecasts, purchase-basket recommendations and a source-grounded assistant.

| Business metric | Value |
| --- | ---: |
| Invoice lines in the source workbook | 541,909 |
| Net sales | £9,769,872.05 |
| Purchase orders | 19,960 |
| Identified buyers | 4,338 |
| Average order value (dashboard) | £534.40 |

| Published model | Evaluation |
| --- | --- |
| LSTM | MAE 26.02; RMSE 95.85; 11.62% lower MAE than last-week baseline |
| Random Forest | MAE 28.95; RMSE 97.45 |
| Last-week baseline | MAE 29.44; RMSE 109.42 |
| K-Means | Three segments; silhouette 0.4439 |
| Co-purchase recommender | Precision@10 4.72%; Recall@10 3.93% |

Forecast scores use the same 30,171 product-weeks on the published one-week holdout. The source covers December 2010 to December 2011; the final month is partial. The dashboard estimates recorded sales rather than inventory-aware demand.

## Stock-planning case · Product 23166

Product **23166** sold **422 units** in the week starting 21 November 2011. To plan the following week, a buyer could compare the forecasts below with stock on hand and supplier lead time. The week starting **28 November** ended with **119 units sold**.

| One-week forecast | Forecast units | Absolute error |
| --- | ---: | ---: |
| LSTM | 135.77 | 16.77 |
| Four-week average | 144.00 | 25.00 |
| Random Forest | 295.13 | 176.13 |
| Last-week sales | 422.00 | 303.00 |

LSTM came closest in this example. The four-week average also responded less strongly to the spike than last-week sales. In a pilot, compare stockout days and excess stock against the current planning process. The dataset records sales and omits the inventory data needed to measure either outcome.

[Worked example in the capstone PDF, page 6](reports/capstone_walkthrough.pdf) · [Published holdout predictions](reports/lstm_test_predictions.csv)

## Engineering evidence

| Check | Verified 6 Dec 2026 |
| --- | --- |
| Automated tests | 139 passed |
| CI workflows | Smoke, MySQL integration and deployment rollback passed |
| Frozen model integrity | All five artifacts unchanged |
| Forecast stress scenarios | 175 valid outputs, including seven sparse-rule estimates |
| Recommendation integrity | 210 valid outputs; no duplicates or previously purchased items |
| Lexical RAG | Hit@2 87.5% on eight existing questions |

[Verification snapshot](reports/verification_snapshot.md) · [Robustness methodology](reports/independent_validation.md) · [Forecast promotion decision](reports/forecast_promotion.md)

Experimental forecast and recommendation candidates remain offline. New retail outcomes are needed for independent accuracy validation. The eight-question retrieval result is a smoke benchmark, not a measure of hosted LLM answer accuracy.

## Walk through the application

The public [Streamlit dashboard](https://eecommerce-intelligence.streamlit.app/) rendered its executive overview successfully on 6 December 2026. It uses the saved transaction snapshot. Hosted MySQL and authenticated chat were not tested in this check.

1. Open **Executive overview** and choose France; compare monthly revenue and returns in **SQL analytics**.
2. Open **Customer segmentation** to compare RFM profiles and **Recommendations** to inspect purchase-basket suggestions.
3. Choose product `23166` in **Demand forecasting**, compare LSTM and Random Forest, then review forecast monitoring.
4. Open **RetailGPT** to ask about historical sales or model results; inspect the cited source.

### Dashboard gallery

On 6 December 2026, the public dashboard rendered all seven navigation pages, including MySQL reports, plus the eight-week forecast and RetailGPT dialog. Captures show the snapshot-backed UI; they do not establish a live database connection or external LLM answer accuracy. No provider request was sent. GitHub Actions and locally rendered Swagger captures are also available. No public standalone API URL is verified.

| **Executive overview** | **Customer segmentation** |
| --- | --- |
| ![Executive overview](reports/demo/2026-12-06-executive-overview.png) | ![Customer segmentation](reports/demo/2026-12-06-segments.png) |

| **SQL analytics** | **Product recommendations** |
| --- | --- |
| ![SQL analytics](reports/demo/2026-12-06-sql.png) | ![Product recommendations](reports/demo/2026-12-06-recommendations.png) |

| **Demand forecasting** | **Model monitoring** |
| --- | --- |
| ![Demand forecasting](reports/demo/2026-12-06-forecast.png) | ![Model monitoring](reports/demo/2026-12-06-monitoring.png) |

| **MySQL reports** | **Eight-week forecast comparison** |
| --- | --- |
| ![MySQL reports](reports/demo/2026-12-06-mysql.png) | ![Eight-week forecast comparison](reports/demo/2026-12-06-comparison.png) |

| **RetailGPT interface** |  |
| --- | --- |
| ![RetailGPT interface](reports/demo/2026-12-06-retailgpt.png) |  |

### Continuous integration

![GitHub Actions workflow history captured 6 December 2026](reports/demo/2026-12-06-actions.png)

The capture shows three successful workflows for `fc0401a` and the next revision running at capture time. [Live workflow status](https://github.com/mightyalok00/ecommerce-intelligence/actions).

### FastAPI documentation

![Swagger UI generated by the repository's FastAPI application](reports/demo/2026-12-06-swagger.png)

Swagger was rendered from the exact API source at `0def90a` in an isolated local service with the repository-pinned FastAPI, Uvicorn, MCP and httpx versions. `/health` returned `{"status":"ok"}`; OpenAPI exposed `/chat`, `/health`, `/ready`, `/metrics`, `/predict` and `/reports/{report}`. This documentation-only run did not load trained artifacts or execute prediction, chat or database requests. It is not a hosted API availability check.

[Capture index](reports/demo/README.md)

## Project map

| Area | Start here |
| --- | --- |
| Data preparation and SQL | [Load the workbook](notebooks/10_prepare_transactions.ipynb) · [MySQL schema](sql/schema.sql) · [Eight SQL exercises](sql/analytics_queries.sql) |
| Model training and evaluation | [Customer segmentation](notebooks/06_customer_segmentation.ipynb) · [Random Forest](notebooks/07_demand_forecast.ipynb) · [LSTM](notebooks/08_lstm_forecast.ipynb) · [Recommendations](notebooks/09_product_recommender.ipynb) |
| Application and API | [Streamlit](app/app.py) · [FastAPI](api/main.py) · [MySQL MCP](mcp_server/README.md) |
| Architecture and verification | [Architecture diagram](reports/capstone_report.md#system-architecture) · [Fresh-clone results](reports/capstone_submission_audit.md) · [Demo notes](reports/demo_outline.md) |

## Run the dashboard locally

Install Python 3.12, then run these commands in PowerShell from the project folder.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app\app.py
```

Open [the local dashboard](http://localhost:8501/). The repository includes the transaction snapshot, reports, and model files needed for this path.

## Train one model from the command line

From the repository root, with the Python 3.12 dependencies installed:

```text
python -m training.cli kmeans --output-dir runs/kmeans
python -m training.cli random-forest --output-dir runs/random-forest
python -m training.cli lstm --output-dir runs/lstm
python -m training.cli recommender --output-dir runs/recommender
```

Each command uses the repository dataset by default. Pass `--input PATH` to use another dataset with the same schema. The LSTM uses the published Random Forest test predictions by default. Set `--comparison PATH` to the matching `weekly_demand_test_predictions.csv` from a Random Forest run when forecasting on different weekly data.

Choose a new output directory for each run. The command publishes the directory after training and export finish. It contains the existing model filenames and evaluation CSVs. The `run_manifest.json` records resolved input paths and SHA-256 hashes, training settings and seeds where applicable, Python and dependency versions, and hashes for the exported model and evaluation files. For LSTM it also records the comparison CSV. The notebooks remain available for plots and narrative analysis.

## Backtest weekly forecasts

```text
python -m training.cli backtest --folds 3 --output-dir runs/weekly-backtest
```

The backtest refits Random Forest and LSTM for each expanding window. Each fold uses eight validation weeks before eight test weeks. The test windows do not overlap. All three methods use the same eligible product-weeks and predict one week ahead using the sales observed through the previous week. For a custom CSV, pass `--input PATH` with `StockCode`, `week_start`, and `units_sold`. Lag features are recalculated from earlier sales.

The output includes window dates, predictions, per-fold metrics, pooled metrics, and a run manifest. Pooled MAE and RMSE are calculated from the individual predictions, so every product-week counts equally. The command uses a new run directory and leaves the published release files in place.

### Compare simple forecast baselines

```text
python -m training.cli baselines --backtest-dir runs/weekly-backtest --output-dir runs/weekly-baselines
```

The command reuses the completed backtest predictions after verifying their hashes and the weekly dataset hash. The moving average uses the four preceding weeks. Seasonal naïve predicts the units sold exactly 13 calendar weeks earlier for the same product by default. Thirteen weeks is a quarterly proxy for this 52-week dataset. Use `--seasonal-lag` to choose a different interval.

The summary and per-fold files include an all-test-rows comparison and, when available, a seasonal-overlap comparison with all five models scored on the same rows. The coverage file counts the rows available for that seasonal comparison. On the published dataset, `--seasonal-lag 52` produces zero seasonal matches. See the [published comparison](reports/baseline_summary.csv) and [seasonal coverage](reports/baseline_coverage.csv).

### Tune Random Forest on rolling validation windows

```text
python -m training.cli tune-forest --folds 3 --output-dir runs/forest-tuning
```

Each fold evaluates eight combinations of tree depth (8 or 14), minimum samples per leaf (8 or 4), and feature fraction (1.0 or 0.6) with 50 trees and seed 42. It selects the lowest validation MAE, breaking ties by search order, and refits on the combined training and validation weeks. The selected candidate, last-week sales, and the four-week moving average are scored on the same reserved product-weeks. The command exports search scores, test predictions, paired metrics, and a run manifest. The deployed forecast continues to use the published model files.

### Diagnose forecast errors

```text
python -m training.cli diagnose --baseline-dir runs/weekly-baselines --tuning-dir runs/forest-tuning --output-dir runs/forecast-diagnostics
```

The one-week report uses saved rolling predictions. It splits product-weeks by whether their prior four-week average was above the median for that target week, and by whether zero sales were recorded in none, some, or all of those four prior weeks. Each cohort uses the same rows for every model. The seasonal comparison includes only rows with seasonal predictions. Omit `--tuning-dir` to compare the original forecasts and baselines.

The weeks 2–8 report uses the published recursive serving evaluation. It has its own forecast origins, volume groups, sample counts, and three model versions. It shows how errors change with horizon and volume. The one-week report contains the zero-sales breakdown because the saved longer-horizon report only retains volume groups. Neither report refits any model.

### Compare LSTM histories and sizes

```text
python -m training.cli lstm-experiment --baseline-dir runs/weekly-baselines --output-dir runs/lstm-experiment
```

The original reported experiment fit three candidates (four weeks with 12 units, eight weeks with 12 units, and eight weeks with 24 units). The current CLI also tries three isolated AdamW candidates with Huber/MSE and dropout. Every scaler fits only its candidate's training rows. Candidates share the same validation rows with eight consecutive weeks of history. Each fold selects by validation MAE after early stopping, then scores the winner once on the common test rows. The comparison uses saved rolling predictions from the current four-week, 24-unit LSTM and the four-week moving average.

The search and window CSVs report how many validation and test rows each history can cover. Pooled and fold metrics compare all three forecasts on the same test keys. The experiment exports metrics and predictions to its run directory. The serving model files remain in use.

### Measure one-week forecast uncertainty

```text
python -m training.cli intervals --experiment-dir runs/lstm-experiment --output-dir runs/forecast-intervals
```

For each model, the command uses absolute errors from completed earlier folds to set the radius for 80% and 90% intervals. The first fold supplies calibration errors. Later folds are scored on identical rows, and interval bounds are clipped at zero. The reports include empirical coverage, mean width, and the fraction of actuals below and above each interval. These are observed coverage rates on chronological holdouts.

### Review forecast model promotion

See the [promotion criteria and Step 9 decision](reports/forecast_promotion.md) for accuracy, coverage, runtime, and compatibility checks. The offline review command verifies paired metrics without changing the published release.

### Benchmark forecast workloads

Run each workload in a fresh process on the same host before comparing results.

```powershell
$env:TF_NUM_INTRAOP_THREADS = '4'
$env:TF_NUM_INTEROP_THREADS = '2'
python scripts/benchmark_forecasting.py features --output runs/benchmarks/features.json
python scripts/benchmark_forecasting.py train-forest --output runs/benchmarks/train-forest.json
python scripts/benchmark_forecasting.py train-lstm --output runs/benchmarks/train-lstm.json
python scripts/benchmark_forecasting.py inference --output runs/benchmarks/inference.json
```

The feature benchmark excludes CSV loading. The training benchmarks use a seeded 128-product sample and three timed fits. Forest timing includes depth selection, refitting and holdout prediction. LSTM timing includes scaler fitting and early-stopped training. The warm inference benchmark uses the published model files, 10 warmups and 50 timed calls per case for one product or a 1,000-product batch at one and eight weeks. It measures the Python forecast path with inputs already loaded. HTTP, database, and file-loading times are outside that measurement.

The JSON records the exact input hash, host and dependency versions, median and p95 wall time, and sampled peak process memory. Memory includes interpreter and model caches and is sampled every 5 ms. Use the same process setup and fixture to compare results across code revisions.

The [customer segment stability audit](reports/customer_segment_stability.md) describes the published segments and how membership changes across refits.

The [rolling recommender evaluation](reports/recommender_evaluation.md) reports results for returning and cold-start customers.

## Run evaluations in Jupyter

Open the notebooks with the project's Python environment selected as the kernel. [Model evaluation](notebooks/11_model_evaluation.ipynb) displays published metrics and runs the release, horizon, shadow-forecast, and document-retrieval checks. [Reproduction and service checks](notebooks/12_reproduction_and_service_checks.ipynb) starts with a small workbook-to-forecast verification and documents optional MySQL, benchmark, and OpenRouter workflows. Both notebooks call the same Python implementations used by the CLI and CI.

## Check a small reproduction

Run `python scripts/check_small_reproduction.py` from a checkout with the Python dependencies installed. It generates a small Excel workbook in a temporary directory, executes the weekly demand notebook, trains a fresh Random Forest, and verifies a forecast over HTTP against that exact artifact. Readiness also loads the published LSTM and scaler. The check uses loopback and does not require a database or a running service. GitHub Actions runs it alongside the published-model smoke checks.

## Reproduce from the raw workbook

With MySQL 8 running and the Python dependencies installed, run this from the project folder.

```powershell
.\.venv\Scripts\python.exe scripts\reproduce.py
```

The command prompts for your MySQL password if `MYSQL_PASSWORD` is unset. It uses `MYSQL_HOST`, `MYSQL_PORT`, and `MYSQL_USER` if set, with defaults of `127.0.0.1`, `3306`, and `root`. Use an account that can create a database, tables, and views and load data into that database.

The script creates a new `ecommerce_repro_*` schema, loads the workbook twice to check duplicates, regenerates both SQL exports, and reruns the data and model notebooks. It compares the outputs with the published results. The script leaves the verification schema and the temporary reports and logs available for inspection.

### Rebuild MySQL and rerun the notebooks

1. In MySQL Workbench, run [create_online_retail_staging.sql](sql/create_online_retail_staging.sql) and [schema.sql](sql/schema.sql). Both target the `ecommerce_intelligence` database.
2. Set `MYSQL_PASSWORD` in the environment that launches your Jupyter kernel. Set `MYSQL_USER`, `MYSQL_HOST`, and `MYSQL_PORT` if needed. Use the Python 3.12 environment from the local setup. See the [connection notes](app/README.md).
3. Run [10_prepare_transactions.ipynb](notebooks/10_prepare_transactions.ipynb) with `load_staging = True` in its last cell, then run [load_data.ipynb](notebooks/load_data.ipynb). Expect **541,909** staging rows and **541,909** normalized order items on the first load into an empty database. Reruns add zero rows for this workbook.
4. Run [analytics_queries.sql](sql/analytics_queries.sql) and [retail_dashboard.sql](sql/retail_dashboard.sql). The checkout already includes the two SQL exports used by notebooks 02 and 03. To regenerate them, export the query in the first Markdown cell of [notebook 02](notebooks/02_product_pairs.ipynb) as tab-separated text without headers to `reports/basket_products.tsv`. For notebook 03, export the result below as CSV with headers to `reports/mysql_monthly_net_sales.csv`. Expect **13 monthly rows**.
5. Run notebooks 01 through 09 in numerical order. Notebooks 06–09 write the segmentation, forecast, and recommendation outputs. Compare the forecast metrics with [lstm_test_metrics.csv](reports/lstm_test_metrics.csv).

```sql
SELECT sales_month AS month, net_sales AS mysql_net_sales
FROM ecommerce_intelligence.monthly_sales_dashboard
ORDER BY sales_month;
```

Data source: Daqing Chen (2015), Online Retail, UCI Machine Learning Repository, CC BY 4.0. [Dataset DOI](https://doi.org/10.24432/C5BW33)

## Run FastAPI locally

Start the service in a second terminal from the project folder.

```powershell
.\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Open the [interactive API docs](http://127.0.0.1:8000/docs). The hosted Streamlit app can run forecasts directly. See the [deployment guide](deploy/README.md) for the combined Streamlit and FastAPI setup.

## Forecast engineering

See the [one-to-eight-week backtest, API monitoring, and release checks](reports/forecast_engineering.md). The dashboard shows the holdout scores for the selected forecast horizon. See the [standalone FastAPI deployment guide](deploy/README.md#deploy-the-forecast-api-separately) to connect a hosted API.

## Optional MySQL MCP reports

The **MySQL reports** page can show monthly net sales and top products from live MySQL. Locally, Streamlit calls FastAPI, which runs a fixed report through the read-only MCP server. Codex can call the same MCP tools directly. The public demo uses the saved dataset.

[Set up or verify MySQL MCP](mcp_server/README.md) · [FastAPI routes](app/README.md#mysql-mcp-reports)

## Verification evidence

See the [fresh-clone audit and reproduced model scores](reports/capstone_submission_audit.md).

## Run the smoke tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The tests open the dashboard from the saved snapshot, call the forecast endpoint for all three models, check invalid inputs and MCP report routing, and recalculate MAE and RMSE from saved holdout predictions. GitHub Actions runs the same checks without MySQL credentials.

## Release verification and contribution

Install test dependencies with `python -m pip install -r requirements/test.txt`, then run `python -m pip check`, `python scripts/check_forecast_release.py`, and `python -m unittest discover -s tests -v`. For a MySQL integration rehearsal, see the [finalization audit](reports/finalization_audit.md). Use pull requests and require green smoke, deployment and database checks before merging; repository administrators must enable branch protection in GitHub settings. The published artifacts are intentionally frozen. Experimental reports are not production model scores.

## RetailGPT

Open the bottom-right chat launcher and choose a suggested question. RetailGPT answers from the project's historical reports and can use verified free OpenRouter models to select relevant evidence. The answer shows the source and provider alongside the report table or chart. For configuration, rate-limit behavior, and the optional authenticated chat API, see [RetailGPT setup](reports/retailgpt.md).

## Adaptive hybrid intelligence (experimental)

The dashboard includes opt-in shadow previews without retraining. See [evaluation and promotion limits](reports/adaptive_engine.md). Run `python -m scripts.evaluate_adaptive_engine` for retrospective results.

## Multi-objective optimization

Frozen inference only. SLSQP minimizes selection MAE subject to best individual selection RMSE, with feasible single-model fallback. Per-horizon volume groups use pooled weights below 200 rows. Median residual correction is a separate shadow candidate. Calibration and assessment origins cannot precede previous phase final targets. Final eight historical target weeks are already inspected; longer horizons may lack enough disjoint origins and are explicitly skipped, not assigned invented intervals. Recommendation evaluation accepts only purchases after the frozen artifact cutoff; no such new outcomes are supplied. The existing recommendation reports remain retrospective. No automatic promotion. Run `python -m scripts.evaluate_multiobjective` for measured historical metrics. No new paid dependencies, no base-model training.


## Verified audit update — 6 December 2026

[Final release verification](reports/final_release_verification.md) documents 139 passing tests, three successful workflows, 540/540 frozen API requests, and 100-question document retrieval (Hit@5 87%, MRR@5 0.831167). The 23-slide presentation includes all eleven captures and the product 23166 stock-planning case. Setuptools 84.1.0 passed CI compatibility. All five published model hashes remain unchanged. Results are from revision b54454c; hosted capacity, answer-level accuracy and full transitive security are not established.
