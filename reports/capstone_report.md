# Ecommerce Intelligence technical report

## Executive summary

Ecommerce Intelligence turns 541,909 historical invoice lines into sales reports, weekly product forecasts, customer segments, and recommendations. The cleaned records account for **£9.77 million in net sales**, **19,960 purchase orders**, and **4,338 identified buyers**. All 13 monthly net sales totals agreed between the exploratory notebook and MySQL export. [Data dictionary](data_dictionary.md)

The released LSTM reduced one-week MAE by **11.62%** versus last-week sales on its historical holdout. Subsequent rolling studies found that a high-volume median rule and a residual LSTM can reduce forecast errors further. Both passed clean-container serving checks. Production promotion remains **HOLD** until one of the frozen candidates passes an independent backtest on newly observed sales. [Forecast promotion gates](forecast_promotion.md)

## Method

Preserve raw invoice lines in staging. Use normalized MySQL tables for reporting and Jupyter notebooks for data quality, feature engineering, and model evaluation. The Streamlit app displays database analytics and saved model outputs.

The dataset has 541,909 lines, 25,900 invoices, 135,080 missing customer IDs, and 5,268 exact repeats. All 13 monthly net sales totals agreed between the EDA notebook and MySQL.

## System architecture

```mermaid
flowchart LR
    A[UCI Online Retail workbook] --> B[Python ingestion and validation]
    B --> C[Raw staging and normalized MySQL tables]
    B --> D[Cleaned transaction data]
    C --> E[SQL analytics views and exports]
    D --> F[Jupyter feature and training pipelines]
    E --> F
    F --> G[Versioned models and evaluation reports]
    E --> H[Streamlit dashboard]
    G --> H
    G --> I[FastAPI forecast endpoint]
    H -->|Forecast request when configured| I
    H -->|Local MySQL report| J[FastAPI report routes]
    J --> K[Read-only MySQL MCP server]
    L[Codex] --> K
    K -->|Reads two reporting views| E
```

The ingestion notebooks preserve the workbook and produce a cleaned transaction file. MySQL stores normalized customers, products, orders, and order items. Its views define sales and returns for reporting. The training notebooks build RFM features, weekly product histories, and purchase baskets, then save fitted models and evaluation results.

Streamlit reads saved customer segments and recommendations. Sales analytics use the saved transaction snapshot by default and can read the MySQL analytics view when configured. Forecasts use the shared Python inference module, either directly in Streamlit or through FastAPI. The public Streamlit deployment uses the snapshot and runs forecasts in-process. Model Monitoring displays the latest successful forecast timestamp from the current browser session.

The optional **MySQL reports** page calls FastAPI for monthly net sales and top products. FastAPI starts a local MCP process that reads two MySQL reporting views with a dedicated account. Codex can use those same tools directly. The [MCP guide](../mcp_server/README.md) describes the local setup and verification.

## Results

| Area | Finding |
|---|---|
| Sales | Net sales totalled 9,769,872.05 pounds. November 2011 led complete months with 2,769 orders and 1,461,756.25 pounds in net sales. |
| Segmentation | K-Means grouped 4,338 buyers into three groups with silhouette 0.4439. The frequent high-spend group had 34 buyers. |
| Forecast | LSTM MAE/RMSE was 26.02/95.85 on 30,171 held-out product-weeks. Random Forest scored 28.95/97.45 and last week scored 29.44/109.42. |
| Recommendations | Co-purchase achieved 4.72% Precision@10 and 3.93% Recall@10 on 1,523 buyers. Popularity achieved 3.05% and 1.92%. |

In a separate [historical benchmark](multiobjective.md), the four-week moving average beat the published LSTM on both MAE and RMSE at one week (24.36 and 73.42 versus 25.58 and 89.73) and two weeks (23.71 and 73.15 versus 27.72 and 101.15). LSTM had lower MAE on the lower-volume cohort at both horizons. The published LSTM remains in service while the moving-average strategy awaits independent validation on fresh sales across all eight horizons.

## Experimental forecasts and release decision

| Experimental candidate | One-week MAE | One-week RMSE | Pilot readiness |
| --- | ---: | ---: | ---: |
| [High-volume median rule](high_volume_forecast_challenger.md) | 21.381 | 79.364 | 80/100 |
| [Residual LSTM](lstm_successor.md) | 20.817 | 79.626 | 75/100 |

Each study used 86,597 matched historical product-weeks at one week. The high-volume rule reduced MAE by 8.94% versus the fold-trained LSTM and 6.64% versus the four-week mean. The residual LSTM achieved the lower MAE, while the simpler high-volume rule had lower RMSE in the residual study. Pilot-readiness scores are qualitative assessments that include the trade-off between average error and larger misses, serving checks, and the remaining validation gap.

The accuracy results are retrospective. Both candidates passed clean-container API and rollback checks and met the measured latency budgets. The released LSTM stays in service pending independent validation. [Promotion criteria](forecast_promotion.md)

## Verification after release

On 6 December 2026, all 139 automated tests and three CI workflows passed. The public executive dashboard displayed £9,769,872.05 net sales, 19,960 purchase orders, 4,338 identified buyers and £534.40 average order value. Seven synthetic histories produced valid eight-horizon outputs for each forecasting method. Five invalid input cases were rejected; all five released model artifacts were unchanged. The [verification snapshot](verification_snapshot.md) includes measured timings, segmentation sensitivity, recommendation integrity and historical drift.

The sparse-demand shadow candidate achieved 24.263 MAE / 73.313 RMSE at one week and 23.573 / 72.911 at two weeks on the previously inspected assessment cohorts. It remains offline; the published LSTM is unchanged.

## Evaluation methodology and interpretation

| Task | Evaluation | Interpretation |
| --- | --- | --- |
| Segmentation | Silhouette score and RFM cluster profiles | Measures separation, not classification accuracy. |
| Weekly forecasting | MAE and RMSE on the same 30,171 held-out product-weeks | Compares historical recorded sales, not stock-adjusted demand. |
| Recommendation | Precision@10 and Recall@10 against popularity on 1,523 buyers | Offline ranking evidence, not conversion uplift. |
| RetailGPT | 100 author-labelled document retrieval questions; Hit@5 87% | Source retrieval, not factual answer correctness. |

See the [reports index](README.md) for detailed evaluation tables and the [reproduction audit](capstone_submission_audit.md) for full-workbook reproduction evidence.

## Limitations

December 2011 is partial. Observed sales do not show inventory availability or unmet demand. Forecast metrics apply to one-week-ahead forecasts. Cluster labels are descriptive, and recommendation recall is low.

## Privacy and responsible use

The UCI workbook contains customer identifiers and purchase histories. The project uses those identifiers for historical analysis and customer lookup. For a deployment with current customer data, restrict access to individual histories, use aggregate views for public reporting, and keep credentials in environment variables or the host's secret settings. The source dataset is credited under CC BY 4.0 in the README.

## Validation priorities

1. **Assess forecasts on newly observed sales.** Compare frozen candidates, the incumbent LSTM, and the four-week mean on the same product-weeks through horizon eight.
2. **Measure replenishment outcomes when inventory data is available.** Join stock availability and supplier lead times to distinguish observed sales from demand constrained by stockouts.
3. **Evaluate recommendations in a controlled rollout.** Compare the basket-based model with the popularity fallback using conversion and margin per order.
4. **Track operational quality.** Record prediction dates, model versions, and subsequent actuals to detect drift and rising errors.


## Deployment and release evidence

The public dashboard rendered its snapshot-backed views on 6 December 2026. The screenshot gallery also includes local Swagger and dated CI evidence. The captured views document the released application. [Screenshot gallery](demo/README.md)

The release audit records 139 passing tests, 540 successful local API benchmark requests, and unchanged hashes for five production artifacts at the audited revision. Use the Actions page for revision-specific CI. [Release audit](final_release_verification.md) · [GitHub Actions](https://github.com/mightyalok00/ecommerce-intelligence/actions)

[Submission checklist](submission_checklist.md) · [PowerPoint](../docs/submission/Ecommerce%20Intelligence%20_%20Business%20Capstone.pptx) · [Repository review notebook](../notebooks/13_repository_review.ipynb)

## Enterprise engineering extension

The controlled enterprise candidate adds operational safeguards and passed the 30-minute forecast fixture benchmark with 193,280 valid responses, 100% success and P95 latency of 104.67 ms. See [enterprise release acceptance](enterprise_release_acceptance.md) for reproducible links, scope and outstanding gates. These engineering results do not modify the academic model evaluation or establish prospective accuracy.

## Verified main snapshot — 8 December 2026

Revision [ba166a4](https://github.com/mightyalok00/ecommerce-intelligence/commit/ba166a447555e3c301a89a297f684abe1306c3b4) passed [enterprise acceptance](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48105476544) (11/11 jobs) and [security and document closeout](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48105476804) (6/6 jobs). The smoke log records 148 passing unit tests in 25.402 seconds. The 60-second controlled forecast load test returned 4,440 valid requests (100% success; P95 166.95 ms); the 300-second test returned 28,100 valid requests (100% success; P95 123.44 ms). These are revision-specific CI fixture results, not hosted capacity. The earlier 30-minute benchmark remains a separate historical run. All five frozen model artifacts passed parity against v1.0.0. The repository contains 22 notebooks. CI rendered the 29-slide PPTX and validated the 10-page walkthrough and 8-page business impact PDF. Published model accuracy metrics remain unchanged; experimental results are not deployed-model scores. [v1.1.0](https://github.com/mightyalok00/ecommerce-intelligence/releases/tag/v1.1.0) is published at revision 870ac60; this subsequent main snapshot includes the dashboard and documentation refresh. [v1.0.0](https://github.com/mightyalok00/ecommerce-intelligence/releases/tag/v1.0.0) remains preserved. Hosted interactive functionality remains independently unverified.

## Post-merge acceptance — 9 December 2026

Revision [0154bdf](https://github.com/mightyalok00/ecommerce-intelligence/commit/0154bdfff44b1ebd5fa4712fccfd9fb399623cdc), following PR #6, passed [Capstone CI #195](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48241153330) (11/11 jobs) and [security closeout #21](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48241153287) (6/6 jobs), including model parity, document rendering and the 300-second fixture load test. Earlier request counts, latency and test counts remain attached to their original revisions; no new numerical measurements are asserted here. The tracked outputs of all 22 notebooks are cleared. The [source notebook audit](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48279062497/job/148221054343) executed the source generator and seven source exports. Full runtime verification of the other 14 notebooks remains open. The audit extracted text from all 18 PDF pages. A hosted smoke test verified the France sales filter, local forecast generation, and a RetailGPT answer from saved sales evidence. The hosted MySQL page requires an MCP connection, and the forecast used Streamlit because FastAPI was unavailable. Full numerical verification of embedded screenshots remains open. Slide 6 reports the two-week historical LSTM RMSE as 101.15, rounded from 101.152 in the multi-objective report. Published model artifacts and metrics are unchanged.
