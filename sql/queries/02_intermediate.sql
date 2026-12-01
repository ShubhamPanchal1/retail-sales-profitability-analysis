-- =====================================================================
-- INTERMEDIATE QUERIES (Q09-Q19)
-- Core skills: HAVING, CASE bucketing, conditional aggregation (pivot), LEFT JOIN,
-- CTEs, subqueries, date functions, two-level aggregation.
-- =====================================================================

-- @query Q09 | Intermediate | Yearly sales, profit and margin
-- Purpose: Show the annual trend and how much of each year is dated after the audit date.
-- Business question: Is the business growing, and growing profitably?
-- Techniques: strftime date part, GROUP BY on an alias, conditional SUM of a flag.
SELECT
    CAST(strftime('%Y', o.order_date) AS INTEGER)        AS order_year,
    COUNT(DISTINCT o.order_id)                           AS orders,
    COUNT(*)                                             AS order_lines,
    ROUND(SUM(ol.sales), 2)                              AS sales,
    ROUND(SUM(ol.profit), 2)                             AS profit,
    ROUND(100.0 * SUM(ol.profit) / SUM(ol.sales), 2)     AS profit_margin_pct,
    SUM(o.is_future_dated_order)                         AS future_dated_lines
FROM order_lines ol
JOIN orders o ON o.order_id = ol.order_id
GROUP BY order_year
ORDER BY order_year;

-- @query Q10 | Intermediate | Sub-categories that lose money
-- Purpose: List only the sub-categories whose total profit is negative.
-- Business question: Which parts of the range destroy value overall?
-- Techniques: JOIN, GROUP BY two columns, HAVING (filter on an aggregate), AVG.
SELECT
    p.category,
    p.sub_category,
    COUNT(*)                                             AS order_lines,
    ROUND(SUM(ol.sales), 2)                              AS sales,
    ROUND(SUM(ol.profit), 2)                             AS profit,
    ROUND(100.0 * SUM(ol.profit) / SUM(ol.sales), 2)     AS profit_margin_pct,
    ROUND(100.0 * AVG(ol.discount), 2)                   AS avg_discount_pct
FROM order_lines ol
JOIN products p ON p.product_key = ol.product_key
GROUP BY p.category, p.sub_category
HAVING SUM(ol.profit) < 0
ORDER BY SUM(ol.profit);

-- @query Q11 | Intermediate | Profitability by discount band
-- Purpose: Test hypothesis H1 (higher discounts go with lower margins) with a banded view.
-- Business question: At what discount level do we start losing money?
-- Techniques: CASE WHEN bucketing, GROUP BY a derived label, conditional COUNT.
SELECT
    CASE WHEN discount = 0    THEN '1. No discount'
         WHEN discount <= 0.2 THEN '2. Up to 20%'
         WHEN discount <= 0.4 THEN '3. 21% to 40%'
         ELSE                      '4. Over 40%' END                              AS discount_band,
    COUNT(*)                                                                      AS order_lines,
    ROUND(SUM(sales), 2)                                                          AS sales,
    ROUND(SUM(profit), 2)                                                         AS profit,
    ROUND(100.0 * SUM(profit) / SUM(sales), 2)                                    AS profit_margin_pct,
    ROUND(100.0 * SUM(CASE WHEN profit < 0 THEN 1 ELSE 0 END) / COUNT(*), 2)      AS loss_making_lines_pct
FROM order_lines
GROUP BY discount_band
ORDER BY discount_band;

-- @query Q12 | Intermediate | Profit by region and category (pivot)
-- Purpose: Build a region x category matrix of profit in one query.
-- Business question: Where does each category make or lose money geographically?
-- Techniques: Conditional aggregation (SUM(CASE ...)) as a pivot, multi-table JOIN.
SELECT
    s.region,
    ROUND(SUM(CASE WHEN p.category = 'Furniture'       THEN ol.profit ELSE 0 END), 2) AS furniture_profit,
    ROUND(SUM(CASE WHEN p.category = 'Office Supplies' THEN ol.profit ELSE 0 END), 2) AS office_supplies_profit,
    ROUND(SUM(CASE WHEN p.category = 'Technology'      THEN ol.profit ELSE 0 END), 2) AS technology_profit,
    ROUND(SUM(ol.profit), 2)                                                          AS total_profit
FROM order_lines ol
JOIN orders   o ON o.order_id = ol.order_id
JOIN states   s ON s.country = o.country AND s.state_province = o.state_province
JOIN products p ON p.product_key = ol.product_key
GROUP BY s.region
ORDER BY s.region;

-- @query Q13 | Intermediate | Return rate by category
-- Purpose: Measure how often orders containing each category are returned.
-- Business question: Are some categories returned more often than others?
-- Techniques: LEFT JOIN (keep non-returned orders), COUNT DISTINCT ignoring NULLs.
-- Note: returns are recorded per ORDER, so an order with several categories counts in each.
SELECT
    p.category,
    COUNT(DISTINCT ol.order_id)                                                       AS orders_with_category,
    COUNT(DISTINCT rt.order_id)                                                       AS returned_orders,
    ROUND(100.0 * COUNT(DISTINCT rt.order_id) / COUNT(DISTINCT ol.order_id), 2)       AS return_rate_pct
FROM order_lines ol
JOIN products p ON p.product_key = ol.product_key
LEFT JOIN order_returns rt ON rt.order_id = ol.order_id
GROUP BY p.category
ORDER BY return_rate_pct DESC, p.category;

-- @query Q14 | Intermediate | Average order value by segment
-- Purpose: Aggregate lines into orders first, then average the orders.
-- Business question: Which segment places the largest orders?
-- Techniques: CTE, two-level aggregation (lines -> orders -> segment).
-- Why two levels: AVG(sales) over lines would give the average LINE, not the average ORDER.
WITH order_totals AS (
    SELECT
        ol.order_id,
        c.segment,
        COUNT(*)           AS lines,
        SUM(ol.quantity)   AS units,
        SUM(ol.sales)      AS order_sales,
        SUM(ol.profit)     AS order_profit
    FROM order_lines ol
    JOIN customers c ON c.customer_id = ol.customer_id
    GROUP BY ol.order_id, c.segment
)
SELECT
    segment,
    COUNT(*)                          AS orders,
    ROUND(AVG(order_sales), 2)        AS avg_order_value,
    ROUND(AVG(order_profit), 2)       AS avg_order_profit,
    ROUND(AVG(lines), 2)              AS avg_lines_per_order,
    ROUND(AVG(units), 2)              AS avg_units_per_order
FROM order_totals
GROUP BY segment
ORDER BY AVG(order_sales) DESC;

-- @query Q15 | Intermediate | Customers who buy more than the average customer
-- Purpose: Size the group of above-average customers and the share of sales they bring.
-- Business question: How concentrated is revenue in our above-average customers?
-- Techniques: CTE, scalar subqueries in WHERE and SELECT.
WITH customer_sales AS (
    SELECT customer_id, SUM(sales) AS total_sales
    FROM order_lines
    GROUP BY customer_id
)
SELECT
    COUNT(*)                                                                          AS customers_above_average,
    (SELECT COUNT(*) FROM customer_sales)                                             AS total_customers,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM customer_sales), 2)                AS pct_of_customers,
    ROUND(100.0 * SUM(total_sales) / (SELECT SUM(total_sales) FROM customer_sales), 2) AS pct_of_sales,
    ROUND((SELECT AVG(total_sales) FROM customer_sales), 2)                           AS average_customer_sales
FROM customer_sales
WHERE total_sales > (SELECT AVG(total_sales) FROM customer_sales);

-- @query Q16 | Intermediate | States and provinces with negative total profit
-- Purpose: Find the geographies that lose money.
-- Business question: Where should we investigate pricing, discounting or logistics?
-- Techniques: Multi-table JOIN, HAVING on an aggregate.
SELECT
    o.country,
    o.state_province,
    s.region,
    COUNT(DISTINCT o.order_id)                           AS orders,
    ROUND(SUM(ol.sales), 2)                              AS sales,
    ROUND(SUM(ol.profit), 2)                             AS profit,
    ROUND(100.0 * SUM(ol.profit) / SUM(ol.sales), 2)     AS profit_margin_pct
FROM order_lines ol
JOIN orders o ON o.order_id = ol.order_id
JOIN states s ON s.country = o.country AND s.state_province = o.state_province
GROUP BY o.country, o.state_province, s.region
HAVING SUM(ol.profit) < 0
ORDER BY SUM(ol.profit), o.state_province;

-- @query Q17 | Intermediate | Profitability by days from order to shipment
-- Purpose: See whether slower shipping relates to sales or profit.
-- Business question: Does processing speed matter for profitability?
-- Techniques: Derived table (subquery in FROM), CASE bucketing, date arithmetic.
SELECT
    CASE WHEN lag_days <= 2 THEN '1. 0-2 days'
         WHEN lag_days <= 4 THEN '2. 3-4 days'
         WHEN lag_days <= 6 THEN '3. 5-6 days'
         ELSE                    '4. 7+ days' END                                   AS ship_lag_band,
    COUNT(*)                                                                        AS order_lines,
    COUNT(DISTINCT order_id)                                                        AS orders,
    ROUND(SUM(sales), 2)                                                            AS sales,
    ROUND(SUM(profit), 2)                                                           AS profit,
    ROUND(100.0 * SUM(profit) / SUM(sales), 2)                                      AS profit_margin_pct
FROM (
    SELECT ol.order_id, ol.sales, ol.profit,
           CAST(julianday(o.ship_date) - julianday(o.order_date) AS INTEGER) AS lag_days
    FROM order_lines ol
    JOIN orders o ON o.order_id = ol.order_id
) AS lines_with_lag
GROUP BY ship_lag_band
ORDER BY ship_lag_band;

-- @query Q18 | Intermediate | How much of the business sits on shared Product IDs?
-- Purpose: Quantify the data-quality issue behind the product_key design.
-- Business question: Would analysing by Product ID alone have misled us, and by how much?
-- Techniques: JOIN, CASE label, COUNT DISTINCT at two grains, scalar subquery.
SELECT
    CASE WHEN p.is_ambiguous_product_id = 1 THEN 'Product ID shared by several products'
         ELSE 'Product ID is unique to one product' END                                AS product_id_type,
    COUNT(DISTINCT p.product_id)                                                       AS product_ids,
    COUNT(DISTINCT p.product_key)                                                      AS product_keys,
    COUNT(*)                                                                           AS order_lines,
    ROUND(SUM(ol.sales), 2)                                                            AS sales,
    ROUND(100.0 * SUM(ol.sales) / (SELECT SUM(sales) FROM order_lines), 2)             AS share_of_sales_pct
FROM order_lines ol
JOIN products p ON p.product_key = ol.product_key
GROUP BY p.is_ambiguous_product_id
ORDER BY p.is_ambiguous_product_id DESC;

-- @query Q19 | Intermediate | Returned versus non-returned orders
-- Purpose: Compare the value and profitability of returned and kept orders.
-- Business question: Are returned orders bigger or less profitable than the rest?
-- Techniques: CTE, LEFT JOIN, CASE label, AVG at order grain.
-- Caution: the source does not say whether Sales and Profit already net out returns.
WITH order_totals AS (
    SELECT
        ol.order_id,
        SUM(ol.sales)    AS order_sales,
        SUM(ol.profit)   AS order_profit
    FROM order_lines ol
    GROUP BY ol.order_id
)
SELECT
    CASE WHEN rt.order_id IS NULL THEN 'Kept' ELSE 'Returned' END                    AS order_status,
    COUNT(*)                                                                         AS orders,
    ROUND(AVG(ot.order_sales), 2)                                                    AS avg_order_value,
    ROUND(AVG(ot.order_profit), 2)                                                   AS avg_order_profit,
    ROUND(SUM(ot.order_sales), 2)                                                    AS sales,
    ROUND(SUM(ot.order_profit), 2)                                                   AS profit,
    ROUND(100.0 * SUM(ot.order_profit) / SUM(ot.order_sales), 2)                     AS profit_margin_pct
FROM order_totals ot
LEFT JOIN order_returns rt ON rt.order_id = ot.order_id
GROUP BY order_status
ORDER BY order_status;
