# Online Retail data dictionary

One row is an invoice line. The workbook contains 541,909 lines from 1 December 2010 through 9 December 2011.

| Field | Use |
|---|---|
| InvoiceNo | Text invoice identifier. A C prefix marks a cancellation invoice. |
| StockCode | Text product or charge code. The merchandise rule is five digits with an optional letter suffix. |
| Description | Recorded product description. Missing values stay NULL in MySQL. |
| Quantity | Signed units. Keep negative quantities for audit and returns. |
| InvoiceDate | Recorded timestamp. An order header uses the earliest timestamp when its lines disagree. |
| UnitPrice | Unit price in pounds sterling, stored as a decimal in MySQL. |
| CustomerID | Customer identifier. Blank IDs stay NULL and are excluded from customer-level analysis. |
| Country | Country on the recorded transaction. Use it for geography filters. |

## Cleaning rules

- Sales have a positive quantity and price on non-C invoices. Returns have a negative quantity and positive price on C invoices. Net sales equals sales less returns. Other combinations stay in staging for review.
- Line amount is quantity multiplied by price. Returns affect the month on their own invoice.
- Exact repeats remain in reported totals. The duplicate-impact SQL shows the alternative if each exact match is counted once.
- RFM uses 10 December 2011 as the recency reference date. Frequency counts distinct purchase invoices. Monetary value includes returns.
- Weekly demand uses complete Monday to Sunday weeks. Zero-filled weeks indicate no recorded sale after first purchase. The source has no inventory or promotions data.
