-- =====================================================================
-- Load the normalised tables from the staging tables that
-- src/build_database.py fills from data/processed/*.csv.
-- INSERT ... SELECT DISTINCT is deliberate: if an attribute were NOT unique per key,
-- the PRIMARY KEY would reject the duplicate and the load would fail loudly.
-- =====================================================================

INSERT INTO regions (region, regional_manager)
SELECT region, regional_manager FROM stg_people;

INSERT INTO states (country, state_province, region)
SELECT DISTINCT country, state_province, region FROM stg_orders;

INSERT INTO customers (customer_id, customer_name, segment)
SELECT DISTINCT customer_id, customer_name, segment FROM stg_orders;

INSERT INTO products (product_key, product_id, product_name, category, sub_category, is_ambiguous_product_id)
SELECT DISTINCT product_key, product_id, product_name, category, sub_category, is_ambiguous_product_id FROM stg_orders;

INSERT INTO orders (order_id, order_date, ship_date, ship_mode, country, state_province,
                    is_future_dated_order, is_future_dated_ship, is_customer_id_conflict)
SELECT DISTINCT order_id, order_date, ship_date, ship_mode, country, state_province,
                is_future_dated_order, is_future_dated_ship, is_customer_id_conflict
FROM stg_orders;

INSERT INTO order_returns (order_id, returned)
SELECT order_id, returned FROM stg_returns;

INSERT INTO order_lines (row_id, order_id, customer_id, product_key, city, postal_code,
                         sales, quantity, discount, profit, sales_before_discount, discount_amount,
                         is_repeated_order_product, line_repeat_type, is_exact_duplicate_line)
SELECT row_id, order_id, customer_id, product_key, city, postal_code,
       sales, quantity, discount, profit, sales_before_discount, discount_amount,
       is_repeated_order_product, line_repeat_type, is_exact_duplicate_line
FROM stg_orders;
