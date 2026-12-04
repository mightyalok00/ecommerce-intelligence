-- MySQL 8.0.16+ enforces the CHECK constraints used below.
CREATE DATABASE IF NOT EXISTS ecommerce_intelligence CHARACTER SET utf8mb4;
USE ecommerce_intelligence;

CREATE TABLE IF NOT EXISTS customers (
    customer_id VARCHAR(32) COLLATE utf8mb4_bin PRIMARY KEY,
    country VARCHAR(100) NULL COMMENT 'Latest known country. Use orders.country for transaction geography.',
    first_seen_date DATE NOT NULL,
    last_seen_date DATE NOT NULL,
    CONSTRAINT chk_customer_dates CHECK (first_seen_date <= last_seen_date)
) ENGINE = InnoDB;

CREATE TABLE IF NOT EXISTS products (
    stock_code VARCHAR(32) COLLATE utf8mb4_bin PRIMARY KEY,
    description TEXT NULL,
    is_merchandise BOOLEAN NOT NULL COMMENT 'Set during cleaning using the documented stock-code rule.',
    CONSTRAINT chk_product_merchandise CHECK (is_merchandise IN (0, 1))
) ENGINE = InnoDB;

-- Each invoice number identifies one order, including cancellation invoices.
-- The loader should flag conflicting invoice headers before inserting an order.
CREATE TABLE IF NOT EXISTS orders (
    invoice_no VARCHAR(32) COLLATE utf8mb4_bin PRIMARY KEY,
    invoice_datetime DATETIME NOT NULL,
    customer_id VARCHAR(32) COLLATE utf8mb4_bin NULL COMMENT 'NULL when the source has no customer ID.',
    country VARCHAR(100) NOT NULL,
    is_cancellation BOOLEAN NOT NULL,
    CONSTRAINT chk_order_cancellation CHECK (is_cancellation IN (0, 1)),
    CONSTRAINT fk_order_customer FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
    INDEX idx_order_datetime (invoice_datetime),
    INDEX idx_order_customer_datetime (customer_id, invoice_datetime)
) ENGINE = InnoDB;

-- Link each normalized line to the staging row so a load can safely recognize
-- a line it already inserted. Separate staging rows can have identical values.
CREATE TABLE IF NOT EXISTS order_items (
    order_item_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    source_staging_id BIGINT UNSIGNED NOT NULL,
    invoice_no VARCHAR(32) COLLATE utf8mb4_bin NOT NULL,
    stock_code VARCHAR(32) COLLATE utf8mb4_bin NOT NULL,
    quantity INT NOT NULL COMMENT 'Signed quantity preserves adjustments and returns.',
    unit_price DECIMAL(18, 6) NOT NULL,
    UNIQUE KEY uq_item_source (source_staging_id),
    CONSTRAINT fk_item_order FOREIGN KEY (invoice_no) REFERENCES orders(invoice_no),
    CONSTRAINT fk_item_product FOREIGN KEY (stock_code) REFERENCES products(stock_code),
    INDEX idx_item_invoice_stock (invoice_no, stock_code),
    INDEX idx_item_stock (stock_code)
) ENGINE = InnoDB;

CREATE TABLE IF NOT EXISTS model_predictions (
    prediction_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    customer_id VARCHAR(32) COLLATE utf8mb4_bin NULL,
    stock_code VARCHAR(32) COLLATE utf8mb4_bin NULL,
    model_name VARCHAR(100) NOT NULL,
    model_version VARCHAR(50) NOT NULL,
    prediction JSON NOT NULL COMMENT 'Stores a forecast value, segment label, or recommendation payload.',
    score DECIMAL(18, 6) NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_prediction_subject CHECK (customer_id IS NOT NULL OR stock_code IS NOT NULL),
    CONSTRAINT fk_prediction_customer FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
    CONSTRAINT fk_prediction_product FOREIGN KEY (stock_code) REFERENCES products(stock_code),
    INDEX idx_prediction_customer_date (customer_id, created_at),
    INDEX idx_prediction_stock_date (stock_code, created_at)
) ENGINE = InnoDB;
