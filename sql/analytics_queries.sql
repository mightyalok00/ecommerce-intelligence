USE ecommerce_intelligence;

-- Run schema.sql first, then load the normalized tables.
-- Centralize the sales and returns rules. Keep known customer IDs optional.
CREATE OR REPLACE VIEW analytics_order_lines AS
SELECT o.invoice_no, o.invoice_datetime, o.customer_id, o.country,
       i.stock_code, p.is_merchandise, i.quantity,
       i.quantity * i.unit_price AS signed_amount,
       CASE
           WHEN o.is_cancellation = 0 AND i.quantity > 0 AND i.unit_price > 0 THEN 'sale'
           WHEN o.is_cancellation = 1 AND i.quantity < 0 AND i.unit_price > 0 THEN 'return'
           ELSE 'excluded'
       END AS line_type,
       p.description
FROM orders AS o
JOIN order_items AS i ON i.invoice_no = o.invoice_no
JOIN products AS p ON p.stock_code = i.stock_code;

-- 1. Monthly revenue and order volume. One invoice may contain many lines.
-- Returns reduce revenue in their recorded month and do not increase order volume.
SELECT DATE_FORMAT(invoice_datetime, '%Y-%m') AS sales_month,
       COUNT(DISTINCT CASE WHEN line_type = 'sale' THEN invoice_no END) AS orders_placed,
       ROUND(SUM(signed_amount), 2) AS net_revenue
FROM analytics_order_lines
WHERE line_type IN ('sale', 'return')
GROUP BY sales_month
ORDER BY sales_month;

-- 2. Top 10 merchandise codes by net revenue and by gross units sold.
WITH product_totals AS (
    SELECT stock_code, SUM(signed_amount) AS net_revenue,
           SUM(CASE WHEN line_type = 'sale' THEN quantity ELSE 0 END) AS units_sold
    FROM analytics_order_lines
    WHERE is_merchandise = 1 AND line_type IN ('sale', 'return')
    GROUP BY stock_code
    HAVING units_sold > 0
), ranked_products AS (
    SELECT stock_code, net_revenue, units_sold,
           ROW_NUMBER() OVER (ORDER BY net_revenue DESC, stock_code) AS revenue_rank,
           ROW_NUMBER() OVER (ORDER BY units_sold DESC, stock_code) AS quantity_rank
    FROM product_totals
)
SELECT 'net_revenue' AS ranking, revenue_rank AS position, stock_code,
       ROUND(net_revenue, 2) AS net_revenue, units_sold
FROM ranked_products WHERE revenue_rank <= 10
UNION ALL
SELECT 'units_sold', quantity_rank, stock_code, ROUND(net_revenue, 2), units_sold
FROM ranked_products WHERE quantity_rank <= 10
ORDER BY ranking, position;

-- 3. Top 10 identified customers by net spend and by distinct purchase invoices.
WITH customer_totals AS (
    SELECT customer_id, SUM(signed_amount) AS net_spend,
           COUNT(DISTINCT CASE WHEN line_type = 'sale' THEN invoice_no END) AS purchase_orders
    FROM analytics_order_lines
    WHERE customer_id IS NOT NULL AND line_type IN ('sale', 'return')
    GROUP BY customer_id
    HAVING purchase_orders > 0
), ranked_customers AS (
    SELECT customer_id, net_spend, purchase_orders,
           ROW_NUMBER() OVER (ORDER BY net_spend DESC, customer_id) AS spend_rank,
           ROW_NUMBER() OVER (ORDER BY purchase_orders DESC, customer_id) AS frequency_rank
    FROM customer_totals
)
SELECT 'net_spend' AS ranking, spend_rank AS position, customer_id,
       ROUND(net_spend, 2) AS net_spend, purchase_orders
FROM ranked_customers WHERE spend_rank <= 10
UNION ALL
SELECT 'purchase_orders', frequency_rank, customer_id, ROUND(net_spend, 2), purchase_orders
FROM ranked_customers WHERE frequency_rank <= 10
ORDER BY ranking, position;

-- 4. Repeat-purchase rate among identified buyers, followed by their frequencies.
CREATE OR REPLACE VIEW analytics_customer_frequency AS
SELECT customer_id, COUNT(DISTINCT invoice_no) AS purchase_orders
FROM analytics_order_lines
WHERE customer_id IS NOT NULL AND line_type = 'sale'
GROUP BY customer_id;

SELECT COUNT(*) AS identified_buyers,
       COUNT(CASE WHEN purchase_orders > 1 THEN 1 END) AS repeat_buyers,
       ROUND(100.0 * COUNT(CASE WHEN purchase_orders > 1 THEN 1 END)
             / NULLIF(COUNT(*), 0), 2) AS repeat_purchase_pct
FROM analytics_customer_frequency;

SELECT customer_id, purchase_orders
FROM analytics_customer_frequency
ORDER BY purchase_orders DESC, customer_id;

-- 5. Country revenue uses the invoice country. Buyer counts omit unknown IDs.
SELECT country, ROUND(SUM(signed_amount), 2) AS net_revenue,
       COUNT(DISTINCT CASE WHEN line_type = 'sale' THEN customer_id END) AS identified_buyers
FROM analytics_order_lines
WHERE line_type IN ('sale', 'return')
GROUP BY country
ORDER BY net_revenue DESC, country;

-- 6. Find merchandise pairs bought on the same invoice.
-- Deduplicate invoice/product combinations before pairing. Add each pair once.
WITH basket_products AS (
    SELECT DISTINCT invoice_no, stock_code
    FROM analytics_order_lines
    WHERE line_type = 'sale' AND is_merchandise = 1
)
SELECT a.stock_code AS product_a, b.stock_code AS product_b,
       COUNT(*) AS baskets_together
FROM basket_products AS a
JOIN basket_products AS b
  ON b.invoice_no = a.invoice_no AND b.stock_code > a.stock_code
GROUP BY a.stock_code, b.stock_code
HAVING COUNT(*) >= 2
ORDER BY baskets_together DESC, product_a, product_b
LIMIT 25;

-- 7. Prior buyers with no valid purchase in the selected window.
-- Use a half-open interval. The default uses a complete month in the source.
SET @window_start = '2011-11-01';
SET @window_end = '2011-12-01';

SELECT c.customer_id
FROM customers AS c
WHERE @window_start < @window_end
  AND EXISTS (
      SELECT 1 FROM analytics_order_lines AS prior_sale
      WHERE prior_sale.customer_id = c.customer_id
        AND prior_sale.line_type = 'sale'
        AND prior_sale.invoice_datetime < @window_start
  )
  AND NOT EXISTS (
      SELECT 1 FROM analytics_order_lines AS window_sale
      WHERE window_sale.customer_id = c.customer_id
        AND window_sale.line_type = 'sale'
        AND window_sale.invoice_datetime >= @window_start
        AND window_sale.invoice_datetime < @window_end
  )
ORDER BY c.customer_id;

-- 8. Inspect the access plan for two index choices.
-- Raw datetime bounds can use the order datetime index without wrapping the column.
EXPLAIN
SELECT invoice_no FROM orders
WHERE invoice_datetime >= @window_start AND invoice_datetime < @window_end;

-- Customer equality followed by a datetime range fits the composite index order.
-- The optimizer may choose a scan on small tables. Check again after loading data.
EXPLAIN
SELECT invoice_no FROM orders
WHERE customer_id = '17850'
  AND invoice_datetime >= @window_start AND invoice_datetime < @window_end;
