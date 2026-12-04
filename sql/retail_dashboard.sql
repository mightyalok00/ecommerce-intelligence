USE ecommerce_intelligence;

-- Keep exact repeats in the published totals until source records confirm them.
-- Apply the same sales and returns rules to both dashboard views.
CREATE OR REPLACE VIEW online_retail_reporting_lines AS
SELECT invoice_date, stock_code, quantity,
       CASE
           WHEN UPPER(LEFT(invoice_no, 1)) <> 'C' AND quantity > 0 AND unit_price > 0 THEN 'sale'
           WHEN UPPER(LEFT(invoice_no, 1)) = 'C' AND quantity < 0 AND unit_price > 0 THEN 'return'
           WHEN UPPER(LEFT(invoice_no, 1)) <> 'C' AND quantity < 0 THEN 'review_negative_quantity'
           ELSE 'other'
       END AS line_type,
       CASE
           -- Product codes use five digits and can have a letter suffix.
           -- Codes outside this pattern, including DOT, stay out of the product ranking.
           WHEN REGEXP_LIKE(stock_code, '^[0-9]{5}[A-Za-z]*$', 'c') THEN 'product'
           ELSE 'non_product_or_unclassified'
       END AS stock_type,
       quantity * unit_price AS line_amount
FROM online_retail_staging;

-- Company-wide totals include service and unclassified codes.
-- Returns are assigned to the month shown on their own invoice.
CREATE OR REPLACE VIEW monthly_sales_dashboard AS
SELECT DATE_FORMAT(invoice_date, '%Y-%m') AS sales_month,
       ROUND(SUM(CASE WHEN line_type = 'sale' THEN line_amount ELSE 0 END), 2) AS gross_sales,
       ROUND(SUM(CASE WHEN line_type = 'return' THEN -line_amount ELSE 0 END), 2) AS returns_value,
       ROUND(SUM(CASE WHEN line_type IN ('sale', 'return') THEN line_amount ELSE 0 END), 2) AS net_sales,
       SUM(line_type = 'review_negative_quantity') AS negative_rows_for_review
FROM online_retail_reporting_lines
GROUP BY sales_month;

-- Rank product-shaped codes by net sales after returns.
CREATE OR REPLACE VIEW product_sales_dashboard AS
SELECT stock_code,
       SUM(CASE WHEN line_type = 'sale' THEN quantity ELSE 0 END) AS units_sold,
       SUM(CASE WHEN line_type = 'return' THEN -quantity ELSE 0 END) AS units_returned,
       ROUND(SUM(line_amount), 2) AS net_sales
FROM online_retail_reporting_lines
WHERE stock_type = 'product' AND line_type IN ('sale', 'return')
GROUP BY stock_code;

-- Show the excluded codes and their sales impact for review.
SELECT stock_code, COUNT(*) AS line_count, ROUND(SUM(line_amount), 2) AS net_sales
FROM online_retail_reporting_lines
WHERE stock_type = 'non_product_or_unclassified' AND line_type IN ('sale', 'return')
GROUP BY stock_code
ORDER BY ABS(SUM(line_amount)) DESC, stock_code;

-- Compare the published monthly totals with a sensitivity case that keeps
-- one copy of each exact row. Binary comparisons preserve case and spacing.
WITH exact_groups AS (
    SELECT invoice_date, quantity, unit_price, COUNT(*) AS copies
    FROM online_retail_staging
    WHERE unit_price > 0
      AND ((quantity > 0 AND UPPER(LEFT(invoice_no, 1)) <> 'C')
        OR (quantity < 0 AND UPPER(LEFT(invoice_no, 1)) = 'C'))
    GROUP BY invoice_date, quantity, unit_price, CAST(invoice_no AS BINARY),
             CAST(stock_code AS BINARY), CAST(description AS BINARY),
             CAST(customer_id AS BINARY), CAST(country AS BINARY)
), monthly_impact AS (
    SELECT DATE_FORMAT(invoice_date, '%Y-%m') AS sales_month,
           SUM(copies - 1) AS eligible_repeat_rows,
           SUM((copies - 1) * quantity * unit_price) AS repeat_amount
    FROM exact_groups
    GROUP BY sales_month
)
SELECT d.sales_month, COALESCE(i.eligible_repeat_rows, 0) AS eligible_repeat_rows,
       d.net_sales AS published_net_sales,
       ROUND(d.net_sales - COALESCE(i.repeat_amount, 0), 2) AS net_sales_one_copy,
       ROUND(-COALESCE(i.repeat_amount, 0), 2) AS change_if_removed
FROM monthly_sales_dashboard AS d
LEFT JOIN monthly_impact AS i USING (sales_month)
ORDER BY d.sales_month;

-- Verify the dashboard outputs and review the top ten product codes.
SELECT * FROM monthly_sales_dashboard ORDER BY sales_month;
SELECT * FROM product_sales_dashboard ORDER BY net_sales DESC, stock_code LIMIT 10;
