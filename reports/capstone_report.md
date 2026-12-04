# Ecommerce Intelligence capstone report

## Objective

Explain historical retail sales, identify customer segments, forecast weekly sales, and recommend relevant products from purchase baskets.

## Method

Preserve raw invoice lines in staging. Use normalized MySQL tables for reporting and Jupyter notebooks for data quality, feature engineering, and model evaluation. The Streamlit app displays database analytics and saved model outputs.

The dataset has 541,909 lines, 25,900 invoices, 135,080 missing customer IDs, and 5,268 exact repeats. All 13 monthly net sales totals agreed between the EDA notebook and MySQL.

## Results

| Area | Finding |
|---|---|
| Sales | Net sales totalled 9,769,872.05 pounds. November 2011 led complete months with 2,769 orders and 1,461,756.25 pounds in net sales. |
| Segmentation | K-Means grouped 4,338 buyers into three groups with silhouette 0.4439. The frequent high-spend group had 34 buyers. |
| Forecast | LSTM MAE/RMSE was 26.02/95.85 on 30,171 held-out product-weeks. Random Forest scored 28.95/97.45 and last week scored 29.44/109.42. |
| Recommendations | Co-purchase achieved 4.72% Precision@10 and 3.93% Recall@10 on 1,523 buyers. Popularity achieved 3.05% and 1.92%. |

## Limitations

December 2011 is partial. Observed sales do not show inventory availability or unmet demand. Forecast metrics apply to one-week-ahead forecasts. Cluster labels are descriptive, and recommendation recall is low.

See data_dictionary.md, database_er_diagram.md, and the training notebooks for detailed definitions and results.
