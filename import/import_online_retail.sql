-- Load raw workbook rows and inspect the counts before committing.
START TRANSACTION;
SELECT COUNT(*) AS existing_rows FROM ecommerce_intelligence.online_retail_staging;
LOAD DATA INFILE 'C:/ProgramData/MySQL/MySQL Server 8.0/Uploads/online_retail_01a23b92.tsv'
INTO TABLE ecommerce_intelligence.online_retail_staging
CHARACTER SET utf8mb4
FIELDS TERMINATED BY '\t' ESCAPED BY '\\'
LINES TERMINATED BY '\n'
(invoice_no, stock_code, description, quantity, invoice_date, unit_price, customer_id, country);
SELECT COUNT(*) AS imported_rows, SUM(customer_id IS NULL) AS missing_customers,
       SUM(description IS NULL) AS missing_descriptions, SUM(quantity < 0) AS negative_quantities
FROM ecommerce_intelligence.online_retail_staging;
