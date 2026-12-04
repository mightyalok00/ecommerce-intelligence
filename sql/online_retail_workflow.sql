-- Run after the Online Retail workbook has been imported into staging.
-- Keep the workbook rows as received so the import can be reconciled.
CREATE DATABASE IF NOT EXISTS ecommerce_intelligence
  CHARACTER SET utf8mb4;

USE ecommerce_intelligence;

CREATE TABLE IF NOT EXISTS online_retail_staging (
    -- An invoice can contain several lines, including exact repeats.
    staging_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY
        COMMENT 'Generated key for each imported row.',
    invoice_no VARCHAR(32) NOT NULL
        COMMENT 'Source InvoiceNo stored as text to preserve prefixes such as C.',
    stock_code VARCHAR(32) NOT NULL
        COMMENT 'Source StockCode stored as text because codes can include letters.',
    description TEXT NULL
        COMMENT 'Source product description. Blank cells are stored as NULL.',
    quantity INT NOT NULL
        COMMENT 'Signed source quantity, including negative adjustments.',
    invoice_date DATETIME NOT NULL
        COMMENT 'Invoice timestamp as recorded in the workbook.',
    unit_price DECIMAL(18, 6) NOT NULL
        COMMENT 'Source unit price, including zero and negative values.',
    customer_id VARCHAR(32) NULL
        COMMENT 'Source customer identifier. Blank cells are stored as NULL.',
    country VARCHAR(100) NOT NULL
        COMMENT 'Country as recorded in the workbook.'
) ENGINE = InnoDB
  COMMENT = 'Raw Online Retail workbook lines before cleaning and deduplication.';

-- Verify the live table definition and its comments.
SHOW CREATE TABLE online_retail_staging;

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


-- Check negative-quantity rows before treating them as returns.
SELECT CASE WHEN UPPER(LEFT(invoice_no, 1)) = 'C' THEN 'C prefix'
            ELSE 'No C prefix' END AS invoice_group,
       CASE WHEN unit_price > 0 THEN 'Positive price'
            WHEN unit_price = 0 THEN 'Zero price'
            ELSE 'Negative price' END AS price_group,
       COUNT(*) AS row_count
FROM ecommerce_intelligence.online_retail_staging
WHERE quantity < 0
GROUP BY invoice_group, price_group
ORDER BY invoice_group, price_group;

-- Calculate monthly net sales using each line's recorded invoice month.
-- Sales are positive quantities at positive prices on non-C invoices.
-- Returns are negative quantities at positive prices on C invoices.
-- Keep exact repeats pending review and include rows with blank customer IDs.
-- Other quantity/price combinations are excluded from the monetary totals.
WITH monthly_amounts AS (
    SELECT DATE_FORMAT(invoice_date, '%Y-%m') AS sales_month,
           SUM(CASE WHEN UPPER(LEFT(invoice_no, 1)) <> 'C'
                          AND quantity > 0 AND unit_price > 0
                    THEN quantity * unit_price ELSE 0 END) AS gross_sales,
           SUM(CASE WHEN UPPER(LEFT(invoice_no, 1)) = 'C'
                          AND quantity < 0 AND unit_price > 0
                    THEN -quantity * unit_price ELSE 0 END) AS returns_value
    FROM ecommerce_intelligence.online_retail_staging
    GROUP BY sales_month
)
SELECT sales_month,
       ROUND(gross_sales, 2) AS gross_sales,
       ROUND(returns_value, 2) AS returns_value,
       ROUND(gross_sales - returns_value, 2) AS net_sales
FROM monthly_amounts
ORDER BY sales_month;


-- Compare monthly net sales with and without exact repeats.
-- Group the original eight fields and use byte comparisons for text.
-- This sensitivity check leaves every staging row in place.
WITH exact_groups AS (
    SELECT MIN(invoice_no) AS invoice_no, invoice_date, quantity, unit_price,
           COUNT(*) AS copies
    FROM ecommerce_intelligence.online_retail_staging
    GROUP BY CAST(invoice_no AS BINARY), CAST(stock_code AS BINARY),
             CAST(description AS BINARY), quantity, invoice_date, unit_price,
             CAST(customer_id AS BINARY), CAST(country AS BINARY)
), priced_groups AS (
    SELECT DATE_FORMAT(invoice_date, '%Y-%m') AS sales_month, copies,
           CASE
               WHEN unit_price > 0 AND (
                   (quantity > 0 AND UPPER(LEFT(invoice_no, 1)) <> 'C')
                   OR (quantity < 0 AND UPPER(LEFT(invoice_no, 1)) = 'C')
               ) THEN quantity * unit_price
               ELSE 0
           END AS net_line
    FROM exact_groups
)
SELECT sales_month,
       SUM(copies - 1) AS exact_repeat_rows,
       ROUND(SUM(net_line * copies), 2) AS net_sales_all_rows,
       ROUND(SUM(net_line), 2) AS net_sales_one_per_match,
       ROUND(SUM(net_line * (copies - 1)), 2) AS repeat_impact
FROM priced_groups
GROUP BY sales_month
ORDER BY sales_month;
