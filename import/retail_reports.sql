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

