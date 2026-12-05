# Capstone live demo

Allow three to four minutes. Start the [local dashboard](../README.md#run-the-dashboard-locally) or sign in to the [hosted dashboard](https://eecommerce-intelligence.streamlit.app/). Have the [business presentation](../Ecommerce%20Intelligence%20_%20Business%20Capstone.pptx) open before starting.

## 1. Explain the monthly SQL query

Open **SQL Analytics** and show Monthly net sales and Monthly purchase orders. Open [exercise 1](../sql/analytics_queries.sql) for the query.

> One purchase can have several invoice lines, so the query counts each purchase invoice once. Returns reduce net sales in the month recorded. The December 2011 point covers just nine days.

## 2. Run the Random Forest prediction

Open **Demand forecasting**, select stock code **23166**, set **Forecast weeks** to **1**, and choose **Random Forest**. Point out where the historical series ends and the forecast begins.

> The model forecasts the next week's recorded unit sales from recent sales and calendar features. A buyer could review that number alongside current stock and supplier lead times before deciding what to reorder.

## 3. Run the LSTM forecast and explain the comparison

Keep the same product and one-week horizon. Select **LSTM**, show the forecast, and scroll to **Historical error at one week**. Use this explanation on the forecast slide or while the scores are visible.

> We tested all three methods on the same eight weeks, covering 30,171 product-weeks. Using last week's sales as the forecast gave a mean absolute error of 29.44 units. Random Forest scored 28.95, and LSTM scored 26.02, about 12% lower than the baseline. Those are historical test results. The dataset records sales and cannot tell us how much demand went unmet during a stockout.

Open **Model monitoring** and show the model version, training date, and latest prediction time for both models. The timestamp is shown in UTC.

## If time allows

Use the France filter on **Executive Overview**, then look up customer **17850** in **Customer Segmentation** and show their recommended products on **Recommendations**. Select **New customer** to demonstrate the popularity fallback.

Use the [local setup](../README.md#run-the-dashboard-locally) or [demo screenshots](demo/) as backup.
