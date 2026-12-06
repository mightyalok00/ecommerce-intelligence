# Verification snapshot — 6 December 2026

Application and model revision: [`f08ca0d`](https://github.com/mightyalok00/ecommerce-intelligence/commit/f08ca0d72ce3638775b68916d58a76bbfb459116). Results below refer to that revision, not an untested later commit.

## Application and data

The public Streamlit executive overview rendered successfully on 6 December. The data source was the saved transaction snapshot (1 December 2010–9 December 2011; final month incomplete).

| Metric | Value |
| --- | ---: |
| Net sales | £9,769,872.05 |
| Purchase orders | 19,960 |
| Identified buyers shown in dashboard | 4,338 |
| Average order value shown in dashboard | £534.40 |
| Original invoice lines | 541,909 |

The dashboard's average order value is its displayed measure; do not derive it by dividing net sales by purchase orders without checking the measure definition. The original check did not exercise hosted MySQL or authenticated chat; subsequent navigation captured all seven dashboard pages. See the [live executive overview capture](demo/2026-12-06-executive-overview.png).

## Model results

Published one-week chronological holdout (30,171 product-weeks, eight target weeks):

| Method | MAE | RMSE |
| --- | ---: | ---: |
| Last week | 29.44 | 109.42 |
| Random Forest | 28.95 | 97.45 |
| LSTM | 26.02 | 95.85 |

LSTM lowered MAE by 11.62% relative to last week. K-Means grouped 4,338 buyers (silhouette 0.4439). Published co-purchase Precision@10 was 4.72%, Recall@10 3.93%; popularity Precision@10 was 3.05%, Recall@10 1.92%. See the [forecast](lstm_test_metrics.csv), [cluster](customer_cluster_scores.csv) and [recommendation](recommender_test_metrics.csv) reports.

Separate retrospective candidate results, with different chronological assessment cohorts, are in [multiobjective.md](multiobjective.md). The sparse-demand rule scored 24.263 MAE / 73.313 RMSE on 11,506 one-week rows and 23.573 / 72.911 on 3,834 two-week rows. Neither this rule nor the recency-weighted recommendation experiment has been promoted. No fresh real-world outcomes were supplied.

## Robustness and integration

| Check | Measured result |
| --- | --- |
| Unit and integration suite | 139 tests passed in 17.944 s |
| Synthetic forecast outputs | 168/168 finite and nonnegative; sparse rule 7/7 |
| Concurrent forecast calls | 6/6 matched serial results |
| Invalid CSV scenarios | 5/5 rejected |
| Warm batch median, seven histories × eight horizons | LSTM 6.688 ms; Random Forest 19.422 ms; baseline 0.0042 ms |
| Segmentation perturbation | 21 of 4,338 assignments changed after +25% monetary value (0.484%) |
| Recommendation integrity | 210 valid recommendations across 20 known and one unknown customer |
| Historical drift | 3,787 matched products; sales +15.36%; zero-sales share −2.85 percentage points; neither configured alert triggered |
| Lexical RAG benchmark | Eight questions; Hit@2 87.5%; MRR@2 0.875; mean 0.399 ms |
| Published artifacts | Five unchanged; pre/post SHA-256 hashes matched |

Evidence: [smoke and robustness logs](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47622762022), [MySQL integration](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47622762053), [isolated rollback](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47622762116). All three passed.

The robustness scenarios are not independent predictive accuracy. The timings are warm CPU batch measurements in CI, not hosted API latency. Hosted LLM answer accuracy, independent RAG questions, production load, security scanning, and fresh retail forecast accuracy remain open.

## Reproduce without changing the published artifacts

```bash
python -m pip install -r requirements/test.txt
python scripts/check_forecast_release.py
python -m scripts.validate_independent --output validation-results.json
python -m unittest discover -s tests -v
```

The existing small reproduction test fits a temporary model in an isolated directory; it does not replace the published model files.

The documentation revision [`1a7e071`](https://github.com/mightyalok00/ecommerce-intelligence/commit/1a7e0712886acadda6448112aae615420e8f3d80) also passed [smoke](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47630693691), [MySQL integration](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47630693595) and [rollback](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47630693620). The application revision and its benchmark provenance above are unchanged.


## Dashboard capture update — 6 December 2026

On 6 December 2026, the public dashboard rendered all seven navigation pages, including MySQL reports, plus the eight-week forecast and RetailGPT dialog. Captures show the snapshot-backed UI; they do not establish a live database connection or external LLM answer accuracy. No provider request was sent. GitHub Actions and locally rendered Swagger captures are also available. No public standalone API URL is verified.

[Current screenshot index](demo/README.md). The previous revision `fc0401a` passed all three CI workflows: [smoke](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47631664888), [MySQL](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47631664881), [rollback](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47631664887).


GitHub Actions workflow history was captured on 6 December: [CI screenshot](demo/2026-12-06-actions.png). It records the prior successful revision and the next running revision, not a later CI result.


## FastAPI documentation capture

Swagger was rendered from the exact API source at `0def90a` in an isolated local service with the repository-pinned FastAPI, Uvicorn, MCP and httpx versions. `/health` returned `{"status":"ok"}`; OpenAPI exposed `/chat`, `/health`, `/ready`, `/metrics`, `/predict` and `/reports/{report}`. This documentation-only run did not load trained artifacts or execute prediction, chat or database requests. It is not a hosted API availability check.

[Swagger screenshot](demo/2026-12-06-swagger.png). All eleven planned screenshots now have current captures.
