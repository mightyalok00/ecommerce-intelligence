# Capstone live demo

Allow three to four minutes. Start the [local dashboard](../README.md#run-the-dashboard-locally) or sign in to the [hosted dashboard](https://eecommerce-intelligence.streamlit.app/). Have the [business presentation](../docs/submission/Ecommerce%20Intelligence%20_%20Business%20Capstone.pptx) open before starting.

## 1. Explain the monthly SQL query

Open **SQL analytics**, select **Net sales** under **Revenue measure**, and show **Monthly net sales** and **Monthly purchase orders**. Use **Sales filters** in the sidebar to search for a product or narrow the result to a country. Select **Reset filters** before presenting the full-dataset totals. Open [exercise 1](../sql/analytics_queries.sql) for the query.

> One purchase can have several invoice lines, so the query counts each purchase invoice once. Returns reduce net sales in the month recorded. The December 2011 point covers just nine days.

## 2. Run the Random Forest prediction

Open **Demand forecasting**, expand **Filter forecast products**, and enter **23166** in **Find a stock code**. Select the matching product, set **Forecast weeks** to **1**, and choose **Random Forest**. Point out where the historical series ends and the forecast begins.

> The model forecasts the next week's recorded unit sales from recent sales and calendar features. A buyer could review that number alongside current stock and supplier lead times before deciding what to reorder.

## 3. Run the LSTM forecast and explain the comparison

Keep the same product and one-week horizon. Select **LSTM**, show the forecast, and scroll to **Historical error at one week**. Use this explanation on the forecast slide or while the scores are visible.

> We tested all three methods on the same eight weeks, covering 30,171 product-weeks. Using last week's sales as the forecast gave a mean absolute error of 29.44 units. Random Forest scored 28.95, and LSTM scored 26.02, about 12% lower than the baseline. Those are historical test results. The dataset records sales and cannot tell us how much demand went unmet during a stockout.

Show the **stock-planning case** slide after the live forecast. The slide is a saved one-week holdout example for 28 November 2011. Treat the live dashboard forecast and the saved historical evaluation as separate forecast dates.

> Product 23166 had just sold 422 units. The next week it sold 119. LSTM forecast about 136 units and the four-week average forecast 144. A buyer could use those estimates to start a stock review, check available inventory and supplier lead time, and then decide how much to order. In a pilot, we would track stockout days and excess stock.

Open **Model monitoring** and show the model version, training date, and latest prediction time for both models. The timestamp is shown in UTC.

## If time allows

On **Executive overview**, choose **Last 30 dataset days** and **Previous period** to demonstrate the net sales comparison. Use the sidebar's **Country** filter to select France. Then look up customer **17850** in **Customer segmentation** and show their recommended products on **Recommendations**. Select **New customer** to demonstrate the popularity fallback.

Open **Compare forecast models** on Demand forecasting to show the recorded sales and four forecasts together. The four-week moving average is an experimental comparison. Its historical results and release limitations are documented in the [forecast benchmark](multiobjective.md).

Open **RetailGPT** and choose **Compare forecast models**. Point out the plain-language answer, its source, and the saved metrics. With AI summaries turned off, the demo still runs on local evidence.

## Screenshot backup

Use the [8 December local captures](demo/README.md#updated-dashboard-on-main--8-december-2026) to demonstrate the current filters. The older walkthrough below was captured on 6 December. Its forecast used local FastAPI and its RetailGPT answer used local evidence.

- [Sales overview filtered to France](https://github.com/mightyalok00/ecommerce-intelligence/blob/ba166a447555e3c301a89a297f684abe1306c3b4/reports/demo/demo_01_overview_france.jpg)
- [Monthly SQL trends](https://github.com/mightyalok00/ecommerce-intelligence/blob/ba166a447555e3c301a89a297f684abe1306c3b4/reports/demo/demo_02_sql_monthly_trends.jpg)
- [Customer segment profile](https://github.com/mightyalok00/ecommerce-intelligence/blob/ba166a447555e3c301a89a297f684abe1306c3b4/reports/demo/demo_03_customer_segmentation.jpg)
- [Product recommendations](https://github.com/mightyalok00/ecommerce-intelligence/blob/ba166a447555e3c301a89a297f684abe1306c3b4/reports/demo/demo_04_customer_recommendations.jpg)
- [LSTM demand forecast](https://github.com/mightyalok00/ecommerce-intelligence/blob/ba166a447555e3c301a89a297f684abe1306c3b4/reports/demo/demo_05_demand_forecast.jpg)
- [Model monitoring](https://github.com/mightyalok00/ecommerce-intelligence/blob/ba166a447555e3c301a89a297f684abe1306c3b4/reports/demo/demo_06_model_monitoring.jpg)
- [Four-model forecast comparison](https://github.com/mightyalok00/ecommerce-intelligence/blob/ba166a447555e3c301a89a297f684abe1306c3b4/reports/demo/demo_07_forecast_comparison.jpg)
- [RetailGPT forecast answer](https://github.com/mightyalok00/ecommerce-intelligence/blob/ba166a447555e3c301a89a297f684abe1306c3b4/reports/demo/demo_08_retailgpt.jpg)

Use the [local setup](../README.md#run-the-dashboard-locally) if the hosted app requires sign-in.

## Historical dashboard evidence

For the captures recorded on 6 December 2026, including the public snapshot-backed dashboard, CI history and locally rendered Swagger, see the [screenshot index](demo/README.md). The [capstone submission audit](capstone_submission_audit.md) and [release verification](final_release_verification.md) document the scope and limitations of these checks. Hosted MySQL connectivity, external LLM answer accuracy and a public standalone API are not established by the captures.

## Optional research appendix

After the live demo, show the high-volume forecast challenger and its **80/100 pilot-readiness assessment**. Its one-week MAE was 21.38 units across 86,597 matched historical product-weeks. Explain that the production LSTM stays in service while forecast promotion remains **HOLD** pending independent outcomes. [Forecast challenger](high_volume_forecast_challenger.md) · [Earlier model experiments](model_optimization_closeout.md)

## Interview questions and concise answers

| Question | Evidence-based answer |
| --- | --- |
| Why chronological splitting? | Future sales must not influence training or validation for a historical forecast. |
| Why compare against persistence? | Last-week sales provide a meaningful simple benchmark; complexity alone does not establish value. |
| Which model is best? | The released LSTM leads one-week MAE; the preferred model depends on horizon and evaluation cohort. |
| Why use RFM? | Recency, distinct invoice frequency and net monetary value summarize customer purchase behaviour for segmentation. |
| How are new customers handled? | The recommender uses a popularity fallback when purchase history is unavailable. |
| What are the limitations? | Historical recorded sales are not unconstrained demand; inventory availability and independently observed future outcomes are missing. |
| How is RetailGPT grounded? | Demonstrate the local evidence answer and its source; do not imply external LLM accuracy has been verified. |
| Is it production-ready? | The capstone has automated smoke, database, deployment and optimization evidence; independent forecast promotion remains HOLD. |

Close by showing the latest successful smoke run and explaining that documentation-only changes preserved model scores and artifacts. Keep the live presentation within the original three-to-four-minute target; use these questions for the discussion afterward.
