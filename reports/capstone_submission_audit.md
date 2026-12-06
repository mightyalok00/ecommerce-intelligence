# Ecommerce Intelligence submission audit

The rubric self-assessment below was recorded on 4 December 2026. See the [6 December verification snapshot](verification_snapshot.md) for current verification. **Estimated score: 95/100.** This is a self-assessment.

| Rubric area | Score | Evidence and remaining checks |
| --- | ---: | --- |
| Problem understanding and data quality | 10/10 | Business questions, documented cleaning rules, and a regenerated profile of 541,909 invoice lines. |
| Python and reproducibility | 14/15 | A fresh GitHub clone reproduced the model results. A separate one-command verification rebuilt MySQL, regenerated both SQL exports, and reran the notebooks from the workbook on Windows. |
| SQL and database design | 15/15 | Normalized schema, ER diagram, constraints, indexes, and eight exercises. A separate empty-database test verified both loaders add zero rows on rerun. |
| Machine learning | 15/15 | Regenerated K-Means segment profiles and Random Forest holdout scores match the published results. |
| Deep learning | 15/15 | The LSTM retrained and reproduced the reported error on the same chronological holdout used by the other forecasts. |
| Application and deployment | 15/15 | The public Streamlit app served customer segments, recommendations, and forecasts. Local Streamlit and FastAPI startup remain documented. |
| Documentation and presentation | 8/10 | README, architecture, capstone report, submission checklist, screenshots, and PowerPoint are available. The short live presentation remains due. |
| Testing and responsible use | 3/5 | Local and GitHub Actions smoke tests passed. The report documents privacy and licensing. Automated tests currently focus on startup, forecast inputs, and reproducing saved metrics. |

## Fresh GitHub clone verification

Tested commit `8df347443f47e6b3d950d3d0d55bb2c6ba6eb5cd` with Python 3.12.10 and the project requirements. Ran the code cells of notebooks 01–10, including workbook ingestion, data profiling, sales reconciliation, feature building, and model training. The notebook replay used the committed basket and monthly MySQL exports. MySQL database loading and duplicate prevention were verified separately in the isolated database test.

- All 13 monthly sales totals matched the stored MySQL export.
- The three K-Means buyer profiles and the recommendation evaluation table matched the published tables. Co-purchase Precision@10 was 4.72%, compared with 3.05% for popularity.
- The forecast holdout contained 30,171 product-weeks across eight weeks. The regenerated comparison matched the committed report.

| Model | MAE (units) | RMSE (units) |
| --- | ---: | ---: |
| Last week | 29.44 | 109.42 |
| Random Forest | 28.95 | 97.45 |
| LSTM | 26.02 | 95.85 |

Four smoke tests also passed against the regenerated outputs. They verified the dashboard snapshot, all three forecast models, HTTP error handling, and the comparison recalculated from saved predictions.

## One-command verification

On 4 December 2026, [scripts/reproduce.py](../scripts/reproduce.py) created a fresh MySQL schema, loaded the original workbook, and verified that reruns added zero raw or normalized rows. The schema held 541,909 staging rows, 4,372 customers, 4,070 products, 25,900 orders, and 541,909 order items.

The script regenerated the basket and monthly revenue exports directly from that schema. All 13 monthly net sales totals matched. Notebooks 01 through 09 then reran from the workbook and those exports. Customer segment profiles, recommendation scores, and the forecast comparison matched the published results on the 30,171-row holdout.

## Submission evidence

- [Submission checklist](submission_checklist.md)
- [Empty-database verification](fresh_database_validation.txt)
- [GitHub Actions verification](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47337868957)
- [Live demonstration outline](demo_outline.md)

## Final handoff

Historical handoff reviewed on 5 December 2026. The [project log](../docs/PROJECT_PROGRESS.md) records all 24 repository steps. The released model files under `artifacts/` match pre-roadmap commit `d30d60d`. The experimental forecast and recommender results are documented in the [forecast promotion decision](forecast_promotion.md) and [recommendation coverage audit](recommender_coverage.md).

| Check | Evidence |
| --- | --- |
| Forecast release and automated tests | The [smoke suite](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47519268648) passed the artifact and metric checks, unit tests, a fresh Random Forest forecast from a generated raw workbook, and the standalone FastAPI container. |
| Combined dashboard and API | The [deployment rehearsal](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47519268655) passed an eight-week forecast and the Model monitoring page. It also verified that removing model files blocks readiness and that restoring the pinned earlier release brings forecasting back. |
| SQL and model reproduction | The full MySQL and notebook reproduction evidence is recorded [above](#one-command-verification). The current automated workbook check covers a small generated fixture. |
| Reviewer materials | Use the [submission checklist](submission_checklist.md) to find the report, SQL exercises, model evidence, screenshots, and presentation. The [demo outline](demo_outline.md) provides the walkthrough. |

### Open items

- The hosted executive overview rendered successfully on 6 December 2026. Verify access from the reviewer's own session and exercise the remaining interactive pages; the [local dashboard instructions](../README.md#run-the-dashboard-locally) and [existing captures](demo/) remain available.
- Present the walkthrough and submit the materials through the required course channel.

## 6 December verification

139 tests passed (17.944 seconds); all three CI workflows passed at `f08ca0d`. All five released artifact hashes were unchanged. See the [measured robustness, data drift and retrieval results](verification_snapshot.md). The earlier self-assessment and reproduction records above describe their original dates.

## Current dashboard evidence

[Live executive overview capture, 6 December 2026](demo/2026-12-06-executive-overview.png). The executive overview was captured from the public Streamlit application on 6 December 2026 (1600 × 1000 requested viewport). The remaining dashboard views were subsequently captured; see the current capture index. See the [verification snapshot](verification_snapshot.md) for benchmark provenance and outstanding checks.


## Dashboard capture update — 6 December 2026

On 6 December 2026, the public dashboard rendered all seven navigation pages, including MySQL reports, plus the eight-week forecast and RetailGPT dialog. Captures show the snapshot-backed UI; they do not establish a live database connection or external LLM answer accuracy. No provider request was sent. GitHub Actions and locally rendered Swagger captures are also available. No public standalone API URL is verified.

[Current screenshot index](demo/README.md). The previous revision `fc0401a` passed all three CI workflows: [smoke](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47631664888), [MySQL](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47631664881), [rollback](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47631664887).


GitHub Actions workflow history was captured on 6 December: [CI screenshot](demo/2026-12-06-actions.png). It records the prior successful revision and the next running revision, not a later CI result.


## FastAPI documentation capture

Swagger was rendered from the exact API source at `0def90a` in an isolated local service with the repository-pinned FastAPI, Uvicorn, MCP and httpx versions. `/health` returned `{"status":"ok"}`; OpenAPI exposed `/chat`, `/health`, `/ready`, `/metrics`, `/predict` and `/reports/{report}`. This documentation-only run did not load trained artifacts or execute prediction, chat or database requests. It is not a hosted API availability check.

[Swagger screenshot](demo/2026-12-06-swagger.png). All eleven planned screenshots now have current captures.
