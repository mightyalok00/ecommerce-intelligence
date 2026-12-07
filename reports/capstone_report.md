# Ecommerce Intelligence capstone report

## Executive summary

This capstone integrates historical transaction analysis, relational SQL, customer segmentation, weekly sales forecasting and product recommendations in a reproducible retail decision-support application. It uses the UCI Online Retail workbook and serves results through Streamlit and optional FastAPI/MySQL integration.

The published one-week forecast comparison favors LSTM on its common holdout, while separate rolling benchmarks show that a four-week moving average can outperform it. Recommendations improve on a popularity baseline but have low absolute recall. These results support an analytical prototype, not a demonstrated commercial uplift.

## Objective

Explain historical retail sales, identify customer segments, forecast weekly sales, and recommend relevant products from purchase baskets.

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

## Experimental forecast challenger

The high-volume challenger earned a qualitative **80/100 for pilot readiness**. On 86,597 matched historical product-weeks, its one-week MAE was 21.38 units, an 8.94% reduction versus the fold-trained LSTM and a 6.64% reduction versus the four-week average. The candidate passed clean-container API, latency and rollback checks. The released LSTM stays in service and forecast promotion remains **HOLD** pending independent accuracy validation. [Challenger report](high_volume_forecast_challenger.md)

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

## Future improvements

1. **Validate longer forecast horizons.** Backtest each horizon offered by the dashboard over several rolling cutoffs. Compare MAE and RMSE with the last-week baseline and check where errors concentrate by product and season.
2. **Add inventory context.** Join stock availability, replenishment lead times, and promotions when those data become available. Use them to distinguish low observed sales from possible stockouts and test whether forecasts improve replenishment decisions.
3. **Measure recommendation impact.** Compare basket-based suggestions with the popularity baseline in a controlled pilot. Measure conversion and gross margin per order. Keep the popularity fallback for buyers with limited history.
4. **Monitor incoming data and model performance.** Check for missing customer IDs, shifts in weekly sales, and growing forecast error after actuals arrive. Record model versions and prediction timestamps so results can be traced across sessions.

See the [data dictionary](data_dictionary.md), [ER diagram](database_er_diagram.md), and [engineering guide](../docs/ENGINEERING_GUIDE.md) for detailed definitions and reproduction steps.

## Deployment and release evidence

On 6 December 2026, the public dashboard rendered seven navigation pages, an eight-week forecast view and the RetailGPT dialog using the saved transaction snapshot. The [screenshot index](demo/README.md) records all eleven captures, including CI and locally rendered Swagger. Hosted MySQL, external LLM answers and a public standalone API were not established by these captures.

The [release audit](final_release_verification.md) records 139 passing tests, 540/540 successful local API benchmark requests and unchanged hashes for all five released artifacts. The three latest workflows checked at revision `87f8bc5` passed: [smoke](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47660475392), [MySQL](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47660475526), [rollback](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47660475466). These are dated evidence, not a guarantee of current hosted availability or full security.

The presentation includes dashboard evidence; its exact slide count is not asserted here because existing records disagree. Visual slide rendering was not part of the release audit. The [submission checklist](submission_checklist.md) and [demo outline](demo_outline.md) are the reviewer handoff.
