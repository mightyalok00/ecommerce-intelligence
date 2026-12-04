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
