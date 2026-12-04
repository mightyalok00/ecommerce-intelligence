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
