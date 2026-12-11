# Dashboard and verification captures

## Hosted dashboard and CI evidence

Captured on 11 December 2026. Dashboard screenshots show the public Streamlit app with the saved UCI Online Retail snapshot. The forecasting screen uses the model in Streamlit. The RetailGPT example uses saved evidence with external summaries disabled.

| View | Screenshot | Check |
|---|---|---|
| Executive overview | [Overview](2026-12-11-overview.jpg) | £9,769,872.05 net sales, 19,960 orders, and 4,338 identified buyers. |
| SQL analytics | [Monthly sales and orders](2026-12-11-sql.jpg) | The view uses the historical transaction snapshot. December 2011 is partial. |
| Customer segmentation | [RFM profiles](2026-12-11-segments.jpg) | Less recent buyers have a median recency of 132 days and median net spend of £329.25. |
| Demand forecasting | [Saved-model forecast](2026-12-11-forecast.jpg) | The published one-week LSTM holdout reports 26.02 MAE across 30,171 product-weeks. |
| Product recommendations | [Ranked suggestions](2026-12-11-recommendations.jpg) | The five displayed stock codes match the top five rows in [the popularity report](../popular_products.csv). |
| Model monitoring | [Freshness and versions](2026-12-11-monitoring.jpg) | The view reports the age of the historical snapshot and model information. |
| RetailGPT | [Monthly sales answer](2026-12-11-retailgpt.jpg) | The local answer uses [the saved monthly sales report](../mysql_monthly_net_sales.csv). |
| Capstone CI | [Passing acceptance checks](2026-12-11-acceptance.jpg) | [11/11 jobs passed on bdca409](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48776759448). |
| Release security closeout | [Passing security and document checks](2026-12-11-security.jpg) | [6/6 jobs passed on bdca409](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48776759380). |

## Updated dashboard on main · 8 December 2026

Historical captures are retained at the pinned pre-cleanup revision rather than duplicated in the current tree. Captured locally in Chrome from [`65b5564`](https://github.com/mightyalok00/ecommerce-intelligence/commit/65b5564ab7687c8c57d6a5170088386ac4115308), after v1.1.0. The dashboard used the saved transaction snapshot, frozen local forecasting models, and RetailGPT's local evidence.

| View | What to look for |
| --- | --- |
| [Executive overview](https://github.com/mightyalok00/ecommerce-intelligence/blob/28299e9d44ab9455b95a9965afb273136bbf1ff5/reports/demo/2026-12-08-local-overview.jpg) | Sidebar date preset and filters, plus a previous-period comparison on net sales |
| [SQL analytics](https://github.com/mightyalok00/ecommerce-intelligence/blob/28299e9d44ab9455b95a9965afb273136bbf1ff5/reports/demo/2026-12-08-local-sql.jpg) | Product description search and the gross sales trend |
| [Customer segmentation](https://github.com/mightyalok00/ecommerce-intelligence/blob/28299e9d44ab9455b95a9965afb273136bbf1ff5/reports/demo/2026-12-08-local-segments.jpg) | RFM segment, recency, frequency and spend filters |
| [Demand forecasting](https://github.com/mightyalok00/ecommerce-intelligence/blob/28299e9d44ab9455b95a9965afb273136bbf1ff5/reports/demo/2026-12-08-local-forecast.jpg) | Product 23166, searched by stock code, and weekly sales volume bands |
| [Recommendations](https://github.com/mightyalok00/ecommerce-intelligence/blob/28299e9d44ab9455b95a9965afb273136bbf1ff5/reports/demo/2026-12-08-local-recommendations.jpg) | Customer segment, suggested product and minimum shared baskets |
| [Model monitoring](https://github.com/mightyalok00/ecommerce-intelligence/blob/28299e9d44ab9455b95a9965afb273136bbf1ff5/reports/demo/2026-12-08-local-monitoring.jpg) | Model version, training freshness, input shift and evaluation horizon |
| [RetailGPT](https://github.com/mightyalok00/ecommerce-intelligence/blob/28299e9d44ab9455b95a9965afb273136bbf1ff5/reports/demo/2026-12-08-local-retailgpt.jpg) | Local forecast comparison answer and source |

## Historical captures · 6–7 December 2026

On 6 December 2026, the public dashboard rendered all seven navigation pages, including MySQL reports, plus the eight-week forecast and RetailGPT dialog. Captures show the snapshot-backed UI; they do not establish a live database connection or external LLM answer accuracy. No provider request was sent. GitHub Actions and locally rendered Swagger captures are also available. No public standalone API URL is verified.

| View | Capture |
| --- | --- |
| Executive overview | [PNG](2026-12-06-executive-overview.png) |
| Customer segmentation | [PNG](2026-12-06-segments.png) |
| SQL analytics | [PNG](2026-12-06-sql.png) |
| Product recommendations | [PNG](2026-12-06-recommendations.png) |
| Demand forecasting | [PNG](2026-12-06-forecast.png) |
| Model monitoring | [PNG](2026-12-06-monitoring.png) |
| MySQL reports | [PNG](2026-12-06-mysql.png) |
| Eight-week forecast comparison | [PNG](2026-12-06-comparison.png) |
| RetailGPT interface | [PNG](2026-12-06-retailgpt.png) |
| GitHub Actions on main, `031cd7d` | [PNG](2026-12-07-main-actions.png) |
| GitHub Actions workflow history, 6 December | [PNG](2026-12-06-actions.png) |
| FastAPI Swagger UI | [PNG](2026-12-06-swagger.png) |

The eight earlier walkthrough JPEGs are available in the [archived screenshot directory](https://github.com/mightyalok00/ecommerce-intelligence/tree/ba166a447555e3c301a89a297f684abe1306c3b4/reports/demo) as historical evidence; current captures remain in this directory. Nine PNG files were captured from the public Streamlit UI; the Actions PNG was captured from the public GitHub workflow history. The Swagger PNG was captured from the running API in an isolated environment. No image was reconstructed.

The [7 December Actions capture](2026-12-07-main-actions.png) shows the four passing workflow runs for `031cd7d` on `main`. The 6 December Actions capture shows the successful `fc0401a` workflows and the `d4ccf87` workflows in progress at capture time. The standalone FastAPI Swagger page is documented at `http://127.0.0.1:8000/docs` in local setup; no public standalone endpoint has been verified.

Swagger was rendered from the exact API source at `0def90a` in an isolated local service with the repository-pinned FastAPI, Uvicorn, MCP and httpx versions. `/health` returned `{"status":"ok"}`; OpenAPI exposed `/chat`, `/health`, `/ready`, `/metrics`, `/predict` and `/reports/{report}`. This documentation-only run did not load trained artifacts or execute prediction, chat or database requests. It is not a hosted API availability check.
