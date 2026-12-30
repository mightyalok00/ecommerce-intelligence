# Labelled weekly batches

Add public or synthetic CSVs only. The public workflow reads all CSV files here. Keep private business data out of GitHub. Each row needs StockCode,week_start,units_sold,last_week,random_forest,lstm in the same units as the frozen reference. Supply the saved forecasts from before the outcome was known.

Use ISO Monday dates after the reference period. Keep one row per product and week across all files. Numeric fields must be finite and nonnegative. The job warns when the newest batch is more than 21 days old. Without files it explicitly reports historical replay only. See quality-output/release.json for weekly metrics and drift flags.
