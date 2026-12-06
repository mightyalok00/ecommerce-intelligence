# Capstone live demo

Allow three to four minutes. Start the [local dashboard](../README.md#run-the-dashboard-locally) or sign in to the [hosted dashboard](https://eecommerce-intelligence.streamlit.app/). Have the [business presentation](../docs/submission/Ecommerce%20Intelligence%20_%20Business%20Capstone.pptx) open before starting.

## 1. Explain the monthly SQL query

Open **SQL Analytics** and show Monthly net sales and Monthly purchase orders. Open [exercise 1](../sql/analytics_queries.sql) for the query.

> One purchase can have several invoice lines, so the query counts each purchase invoice once. Returns reduce net sales in the month recorded. The December 2011 point covers just nine days.

## 2. Run the Random Forest prediction

Open **Demand forecasting**, select stock code **23166**, set **Forecast weeks** to **1**, and choose **Random Forest**. Point out where the historical series ends and the forecast begins.

> The model forecasts the next week's recorded unit sales from recent sales and calendar features. A buyer could review that number alongside current stock and supplier lead times before deciding what to reorder.

## 3. Run the LSTM forecast and explain the comparison

Keep the same product and one-week horizon. Select **LSTM**, show the forecast, and scroll to **Historical error at one week**. Use this explanation on the forecast slide or while the scores are visible.

> We tested all three methods on the same eight weeks, covering 30,171 product-weeks. Using last week's sales as the forecast gave a mean absolute error of 29.44 units. Random Forest scored 28.95, and LSTM scored 26.02, about 12% lower than the baseline. Those are historical test results. The dataset records sales and cannot tell us how much demand went unmet during a stockout.

Show the **stock-planning case** slide after the live forecast. The slide is a saved one-week holdout example for 28 November 2011. Treat the live dashboard forecast and the saved historical evaluation as separate forecast dates.

> Product 23166 had just sold 422 units. The next week it sold 119. LSTM forecast about 136 units and the four-week average forecast 144. A buyer could use those estimates to start a stock review, check available inventory and supplier lead time, and then decide how much to order. In a pilot, we would track stockout days and excess stock.

Open **Model monitoring** and show the model version, training date, and latest prediction time for both models. The timestamp is shown in UTC.

## If time allows

Use the France filter on **Executive Overview**, then look up customer **17850** in **Customer Segmentation** and show their recommended products on **Recommendations**. Select **New customer** to demonstrate the popularity fallback.

Open **Compare forecast models** on Demand forecasting to show the recorded sales and four forecasts together. The four-week moving average is an experimental comparison. Its historical results and release limitations are documented in the [forecast benchmark](multiobjective.md).

Open **RetailGPT** and choose **Compare forecast models**. Point out the plain-language answer, its source, and the saved metrics. With AI summaries turned off, the demo still runs on local evidence.

## Screenshot backup

Captured from the updated local dashboard on 6 December 2026. The forecast used the local FastAPI service, and the RetailGPT capture used local evidence.

- [Sales overview filtered to France](demo/demo_01_overview_france.jpg)
- [Monthly SQL trends](demo/demo_02_sql_monthly_trends.jpg)
- [Customer segment profile](demo/demo_03_customer_segmentation.jpg)
- [Product recommendations](demo/demo_04_customer_recommendations.jpg)
- [LSTM demand forecast](demo/demo_05_demand_forecast.jpg)
- [Model monitoring](demo/demo_06_model_monitoring.jpg)
- [Four-model forecast comparison](demo/demo_07_forecast_comparison.jpg)
- [RetailGPT forecast answer](demo/demo_08_retailgpt.jpg)

Use the [local setup](../README.md#run-the-dashboard-locally) if the hosted app requires sign-in.

## Current dashboard evidence

[Live executive overview capture, 6 December 2026](demo/2026-12-06-executive-overview.png). The executive overview was captured from the public Streamlit application on 6 December 2026 (1600 × 1000 requested viewport). The remaining dashboard views were subsequently captured; see the current capture index. See the [verification snapshot](verification_snapshot.md) for benchmark provenance and outstanding checks.


## Dashboard capture update — 6 December 2026

On 6 December 2026, the public dashboard rendered all seven navigation pages, including MySQL reports, plus the eight-week forecast and RetailGPT dialog. Captures show the snapshot-backed UI; they do not establish a live database connection or external LLM answer accuracy. No provider request was sent. GitHub Actions and locally rendered Swagger captures are also available. No public standalone API URL is verified.

[Current screenshot index](demo/README.md). The previous revision `fc0401a` passed all three CI workflows: [smoke](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47631664888), [MySQL](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47631664881), [rollback](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47631664887).


GitHub Actions workflow history was captured on 6 December: [CI screenshot](demo/2026-12-06-actions.png). It records the prior successful revision and the next running revision, not a later CI result.


## FastAPI documentation capture

Swagger was rendered from the exact API source at `0def90a` in an isolated local service with the repository-pinned FastAPI, Uvicorn, MCP and httpx versions. `/health` returned `{"status":"ok"}`; OpenAPI exposed `/chat`, `/health`, `/ready`, `/metrics`, `/predict` and `/reports/{report}`. This documentation-only run did not load trained artifacts or execute prediction, chat or database requests. It is not a hosted API availability check.

[Swagger screenshot](demo/2026-12-06-swagger.png). All eleven planned screenshots now have current captures.
