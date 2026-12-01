-- =====================================================================
-- BEGINNER QUERIES (Q01-Q08)
-- Core skills: SELECT, WHERE, GROUP BY, ORDER BY, LIMIT, basic JOINs, CASE WHEN.
-- Conventions used in every query file:
--   * Money is rounded to 2 decimals, percentages are shown as 0-100 values with 2 decimals.
--   * Margin is ALWAYS total profit / total sales, never an average of row margins.
--   * ORDER BY always ends with a unique column so results are deterministic.
-- Each query starts with "-- @query" so src/run_queries.py can split and run it.
-- =====================================================================

-- @query Q01 | Beginner | Dataset overview and headline KPIs
-- Purpose: Confirm the size, time span and headline totals of the database.
-- Business question: How big is the business we are analysing and how profitable is it overall?
-- Techniques: COUNT, COUNT DISTINCT, MIN/MAX, SUM, JOIN, ratio of totals.
SELECT
    COUNT(*)                                              AS order_lines,
    COUNT(DISTINCT ol.order_id)                           AS orders,
    COUNT(DISTINCT ol.customer_id)                        AS customers,
    COUNT(DISTINCT ol.product_key)                        AS products,
    MIN(o.order_date)                                     AS first_order_date,
    MAX(o.order_date)                                     AS last_order_date,
    SUM(ol.quantity)                                      AS units_sold,
    ROUND(SUM(ol.sales), 2)                               AS total_sales,
    ROUND(SUM(ol.profit), 2)                              AS total_profit,
    ROUND(100.0 * SUM(ol.profit) / SUM(ol.sales), 2)      AS profit_margin_pct
FROM order_lines ol
JOIN orders o ON o.order_id = ol.order_id;

-- @query Q02 | Beginner | Sales and profit by category
-- Purpose: Compare the three product categories on size and profitability.
-- Business question: Which categories drive revenue and which drive profit?
-- Techniques: INNER JOIN, GROUP BY, scalar subquery for share of total.
SELECT
    p.category,
    COUNT(*)                                                              AS order_lines,
    ROUND(SUM(ol.sales), 2)                                               AS sales,
    ROUND(SUM(ol.profit), 2)                                              AS profit,
    ROUND(100.0 * SUM(ol.profit) / SUM(ol.sales), 2)                      AS profit_margin_pct,
    ROUND(100.0 * SUM(ol.sales) / (SELECT SUM(sales) FROM order_lines), 2) AS share_of_sales_pct
FROM order_lines ol
JOIN products p ON p.product_key = ol.product_key
GROUP BY p.category
ORDER BY SUM(ol.profit) DESC;

-- @query Q03 | Beginner | Sales and profit by region and regional manager
-- Purpose: Compare the four regions and show who is accountable for each.
-- Business question: Which regions make money, and which manager owns the result?
-- Techniques: Multi-table INNER JOIN (lines, orders, states, regions), COUNT DISTINCT.
SELECT
    s.region,
    r.regional_manager,
    COUNT(DISTINCT ol.order_id)                          AS orders,
    ROUND(SUM(ol.sales), 2)                              AS sales,
    ROUND(SUM(ol.profit), 2)                             AS profit,
    ROUND(100.0 * SUM(ol.profit) / SUM(ol.sales), 2)     AS profit_margin_pct
FROM order_lines ol
JOIN orders  o ON o.order_id = ol.order_id
JOIN states  s ON s.country = o.country AND s.state_province = o.state_province
JOIN regions r ON r.region = s.region
GROUP BY s.region, r.regional_manager
ORDER BY SUM(ol.profit) DESC;

-- @query Q04 | Beginner | Performance by customer segment
-- Purpose: Compare Consumer, Corporate and Home Office customers.
-- Business question: Which customer segments are the most valuable?
-- Techniques: INNER JOIN, GROUP BY, COUNT DISTINCT.
SELECT
    c.segment,
    COUNT(DISTINCT ol.customer_id)                       AS customers,
    COUNT(DISTINCT ol.order_id)                          AS orders,
    ROUND(SUM(ol.sales), 2)                              AS sales,
    ROUND(SUM(ol.profit), 2)                             AS profit,
    ROUND(100.0 * SUM(ol.profit) / SUM(ol.sales), 2)     AS profit_margin_pct
FROM order_lines ol
JOIN customers c ON c.customer_id = ol.customer_id
GROUP BY c.segment
ORDER BY SUM(ol.sales) DESC;

-- @query Q05 | Beginner | Shipping mode usage and speed
-- Purpose: Measure how often each ship mode is used and how long delivery takes to leave the warehouse.
-- Business question: Do the shipping modes behave the way their names promise?
-- Techniques: Date arithmetic (julianday), AVG/MIN/MAX, scalar subquery.
SELECT
    ship_mode,
    COUNT(*)                                                                         AS orders,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM orders), 2)                       AS share_of_orders_pct,
    ROUND(AVG(julianday(ship_date) - julianday(order_date)), 2)                      AS avg_ship_lag_days,
    CAST(MIN(julianday(ship_date) - julianday(order_date)) AS INTEGER)               AS min_ship_lag_days,
    CAST(MAX(julianday(ship_date) - julianday(order_date)) AS INTEGER)               AS max_ship_lag_days
FROM orders
GROUP BY ship_mode
ORDER BY AVG(julianday(ship_date) - julianday(order_date)), ship_mode;

-- @query Q06 | Beginner | Top 10 customers by sales
-- Purpose: Identify the largest customers and check whether they are also profitable.
-- Business question: Who are our biggest customers, and do they earn us money?
-- Techniques: JOIN, GROUP BY, ORDER BY with tie-breaker, LIMIT.
SELECT
    c.customer_id,
    c.customer_name,
    c.segment,
    COUNT(DISTINCT ol.order_id)                          AS orders,
    ROUND(SUM(ol.sales), 2)                              AS sales,
    ROUND(SUM(ol.profit), 2)                             AS profit,
    ROUND(100.0 * SUM(ol.profit) / SUM(ol.sales), 2)     AS profit_margin_pct
FROM order_lines ol
JOIN customers c ON c.customer_id = ol.customer_id
GROUP BY c.customer_id, c.customer_name, c.segment
ORDER BY SUM(ol.sales) DESC, c.customer_id
LIMIT 10;

-- @query Q07 | Beginner | United States versus Canada
-- Purpose: Split the business by country.
-- Business question: How important is the Canadian business and is it profitable?
-- Techniques: JOIN, GROUP BY, ratio of totals.
SELECT
    o.country,
    COUNT(DISTINCT ol.order_id)                          AS orders,
    COUNT(*)                                             AS order_lines,
    ROUND(SUM(ol.sales), 2)                              AS sales,
    ROUND(SUM(ol.profit), 2)                             AS profit,
    ROUND(100.0 * SUM(ol.profit) / SUM(ol.sales), 2)     AS profit_margin_pct
FROM order_lines ol
JOIN orders o ON o.order_id = ol.order_id
GROUP BY o.country
ORDER BY SUM(ol.sales) DESC;

-- @query Q08 | Beginner | How many order lines lose money?
-- Purpose: Classify every order line as loss-making, break-even or profitable.
-- Business question: What share of our transactions lose money, and how much do they cost us?
-- Techniques: CASE WHEN, GROUP BY on a derived label, scalar subquery.
SELECT
    CASE WHEN profit < 0 THEN 'Loss-making'
         WHEN profit = 0 THEN 'Break-even'
         ELSE 'Profitable' END                                                    AS line_result,
    COUNT(*)                                                                      AS order_lines,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM order_lines), 2)               AS share_of_lines_pct,
    ROUND(SUM(sales), 2)                                                          AS sales,
    ROUND(SUM(profit), 2)                                                         AS profit
FROM order_lines
GROUP BY line_result
ORDER BY line_result;
