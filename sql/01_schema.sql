-- =====================================================================
-- Retail Sales and Profitability Analysis: relational schema (SQLite)
-- =====================================================================
-- Design rules
--   * One fact per table; every key and relationship below is SUPPORTED BY THE DATA
--     (verified in src/build_database.py: primary keys reject duplicates and foreign
--     keys reject orphans when the data is loaded).
--   * Original Product IDs and Product Names are preserved unchanged. Because some
--     Product IDs are shared by different products, the product primary key is the
--     composite text product_key (product_id, " | ", product_name).
--   * Customer, ship-to city and postal code are stored on the ORDER LINE, not on the
--     order, because the data does not allow more:
--       - 2 orders carry 4 different customer IDs
--       - 2 orders ship to 2 different cities
--   * Dates are ISO-8601 TEXT (SQLite has no DATE type).
--   * Money columns are REAL (floating point). SQL Server would use DECIMAL(12,4).
--   * Flags are 0/1 INTEGER (SQLite has no BOOLEAN). SQL Server would use BIT.
-- Run with:  PRAGMA foreign_keys = ON;   (SQLite does not enforce FKs unless asked)
-- =====================================================================

PRAGMA foreign_keys = ON;

DROP VIEW  IF EXISTS v_sales;
DROP TABLE IF EXISTS order_returns;
DROP TABLE IF EXISTS order_lines;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS customers;
DROP TABLE IF EXISTS states;
DROP TABLE IF EXISTS regions;

-- Regions and their managers (source: People sheet) ------------------------------
CREATE TABLE regions (
    region            TEXT PRIMARY KEY,
    regional_manager  TEXT NOT NULL UNIQUE
);

-- States and provinces. A state belongs to exactly one region and one country.
-- Regions are shared by the US and Canada, so country is not derived from region.
CREATE TABLE states (
    country         TEXT NOT NULL CHECK (country IN ('United States', 'Canada')),
    state_province  TEXT NOT NULL,
    region          TEXT NOT NULL REFERENCES regions (region),
    PRIMARY KEY (country, state_province)
);

CREATE TABLE customers (
    customer_id    TEXT PRIMARY KEY,
    customer_name  TEXT NOT NULL,
    segment        TEXT NOT NULL CHECK (segment IN ('Consumer', 'Corporate', 'Home Office'))
);

-- Products. product_id alone is NOT unique per product; the pair (id, name) is.
CREATE TABLE products (
    product_key              TEXT PRIMARY KEY,
    product_id               TEXT NOT NULL,
    product_name             TEXT NOT NULL,
    category                 TEXT NOT NULL CHECK (category IN ('Furniture', 'Office Supplies', 'Technology')),
    sub_category             TEXT NOT NULL,
    is_ambiguous_product_id  INTEGER NOT NULL CHECK (is_ambiguous_product_id IN (0, 1)),
    UNIQUE (product_id, product_name),
    CHECK (product_key = product_id || ' | ' || product_name)
);

-- One row per order (attributes that are unique per order in the data).
CREATE TABLE orders (
    order_id                 TEXT PRIMARY KEY,
    order_date               TEXT NOT NULL CHECK (date(order_date) = order_date),
    ship_date                TEXT NOT NULL CHECK (date(ship_date) = ship_date),
    ship_mode                TEXT NOT NULL CHECK (ship_mode IN ('Standard Class', 'Second Class', 'First Class', 'Same Day')),
    country                  TEXT NOT NULL,
    state_province           TEXT NOT NULL,
    is_future_dated_order    INTEGER NOT NULL CHECK (is_future_dated_order IN (0, 1)),
    is_future_dated_ship     INTEGER NOT NULL CHECK (is_future_dated_ship IN (0, 1)),
    is_customer_id_conflict  INTEGER NOT NULL CHECK (is_customer_id_conflict IN (0, 1)),
    CHECK (ship_date >= order_date),
    FOREIGN KEY (country, state_province) REFERENCES states (country, state_province)
);

-- Returned orders (source: Returns sheet). 1 row per returned order.
CREATE TABLE order_returns (
    order_id  TEXT PRIMARY KEY REFERENCES orders (order_id),
    returned  TEXT NOT NULL CHECK (returned = 'Yes')
);

-- One row per order line (the transaction grain of the source).
CREATE TABLE order_lines (
    row_id                     INTEGER PRIMARY KEY,
    order_id                   TEXT NOT NULL REFERENCES orders (order_id),
    customer_id                TEXT NOT NULL REFERENCES customers (customer_id),
    product_key                TEXT NOT NULL REFERENCES products (product_key),
    city                       TEXT NOT NULL,
    postal_code                TEXT NOT NULL,
    sales                      REAL NOT NULL CHECK (sales > 0),
    quantity                   INTEGER NOT NULL CHECK (quantity >= 1),
    discount                   REAL NOT NULL CHECK (discount >= 0 AND discount < 1),
    profit                     REAL NOT NULL,
    sales_before_discount      REAL NOT NULL,   -- inferred: sales / (1 - discount)
    discount_amount            REAL NOT NULL,   -- inferred: sales_before_discount - sales
    is_repeated_order_product  INTEGER NOT NULL CHECK (is_repeated_order_product IN (0, 1)),
    line_repeat_type           TEXT NOT NULL,
    is_exact_duplicate_line    INTEGER NOT NULL CHECK (is_exact_duplicate_line IN (0, 1))
);

-- Indexes on the columns used for joins and filters --------------------------------
CREATE INDEX ix_lines_order     ON order_lines (order_id);
CREATE INDEX ix_lines_customer  ON order_lines (customer_id);
CREATE INDEX ix_lines_product   ON order_lines (product_key);
CREATE INDEX ix_orders_date     ON orders (order_date);
CREATE INDEX ix_orders_state    ON orders (country, state_province);
CREATE INDEX ix_products_cat    ON products (category, sub_category);

-- Convenience view: the fully joined, denormalised fact table --------------------
-- Used by the advanced queries to keep them readable. The beginner and intermediate
-- queries write the joins out by hand so the JOINs are visible.
CREATE VIEW v_sales AS
SELECT
    ol.row_id,
    ol.order_id,
    o.order_date,
    o.ship_date,
    o.ship_mode,
    CAST(strftime('%Y', o.order_date) AS INTEGER)                  AS order_year,
    CAST(strftime('%m', o.order_date) AS INTEGER)                  AS order_month,
    strftime('%Y-%m', o.order_date)                                AS order_year_month,
    CAST(julianday(o.ship_date) - julianday(o.order_date) AS INTEGER) AS ship_lag_days,
    ol.customer_id,
    c.customer_name,
    c.segment,
    o.country,
    o.state_province,
    ol.city,
    ol.postal_code,
    s.region,
    r.regional_manager,
    ol.product_key,
    p.product_id,
    p.product_name,
    p.category,
    p.sub_category,
    p.is_ambiguous_product_id,
    ol.sales,
    ol.quantity,
    ol.discount,
    ol.profit,
    ol.sales_before_discount,
    ol.discount_amount,
    CASE WHEN ol.profit < 0 THEN 1 ELSE 0 END                      AS is_loss_making,
    CASE WHEN rt.order_id IS NULL THEN 0 ELSE 1 END                AS is_returned,
    o.is_future_dated_order,
    o.is_customer_id_conflict,
    ol.is_repeated_order_product,
    ol.is_exact_duplicate_line
FROM order_lines ol
JOIN orders    o ON o.order_id = ol.order_id
JOIN customers c ON c.customer_id = ol.customer_id
JOIN products  p ON p.product_key = ol.product_key
JOIN states    s ON s.country = o.country AND s.state_province = o.state_province
JOIN regions   r ON r.region = s.region
LEFT JOIN order_returns rt ON rt.order_id = ol.order_id;
