USE ecommerce_intelligence;

-- Keep every staging row and flag issues for review.
CREATE OR REPLACE VIEW online_retail_clean AS
SELECT staging_id, invoice_no, stock_code, description, quantity,
       invoice_date, unit_price, customer_id, country,
       quantity * unit_price AS line_amount,
       UPPER(LEFT(invoice_no, 1)) = 'C' AS is_cancellation,
       quantity < 0 AS has_negative_quantity,
       unit_price = 0 AS has_zero_price,
       unit_price < 0 AS has_negative_price,
       ROW_NUMBER() OVER (
           PARTITION BY CAST(invoice_no AS BINARY), CAST(stock_code AS BINARY),
                        CAST(description AS BINARY), quantity, invoice_date, unit_price,
                        CAST(customer_id AS BINARY), CAST(country AS BINARY)
           ORDER BY staging_id
       ) > 1 AS is_exact_repeat
FROM online_retail_staging;

-- Reconcile row and flag counts with the original workbook.
SELECT COUNT(*) AS clean_rows,
       (SELECT COUNT(*) FROM online_retail_staging) AS staging_rows,
       SUM(is_exact_repeat) AS repeat_rows,
       SUM(is_cancellation) AS c_invoice_rows,
       SUM(has_negative_quantity) AS negative_quantity_rows,
       SUM(has_zero_price) AS zero_price_rows,
       SUM(has_negative_price) AS negative_price_rows
FROM online_retail_clean;

-- Read staging directly because these reports do not use the repeat flag.
-- Gross sales include positive quantities at positive prices on non-C invoices.
-- Keep flagged repeats in the totals until their treatment is agreed.
SELECT DATE_FORMAT(invoice_date, '%Y-%m') AS sales_month,
       SUM(quantity) AS units_sold, ROUND(SUM(quantity * unit_price), 2) AS gross_sales
FROM ecommerce_intelligence.online_retail_staging
WHERE UPPER(LEFT(invoice_no, 1)) <> 'C' AND quantity > 0 AND unit_price > 0
GROUP BY sales_month
ORDER BY sales_month;

-- Rank by gross sales under the same rule. Stock codes can include service charges.
SELECT stock_code, SUM(quantity) AS units_sold, ROUND(SUM(quantity * unit_price), 2) AS gross_sales
FROM ecommerce_intelligence.online_retail_staging
WHERE UPPER(LEFT(invoice_no, 1)) <> 'C' AND quantity > 0 AND unit_price > 0
GROUP BY stock_code
ORDER BY gross_sales DESC, stock_code
LIMIT 10;

