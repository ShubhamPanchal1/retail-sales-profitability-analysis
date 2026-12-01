-- =====================================================================
-- ADVANCED QUERIES (Q20-Q34)
-- Core skills: window functions (SUM/AVG OVER, LAG, RANK, DENSE_RANK, ROW_NUMBER, NTILE,
-- PERCENT_RANK), running totals, moving averages, year-over-year growth, Pareto/ABC analysis,
-- RFM scoring, statistical formulas in SQL, sensitivity analysis, chained CTEs.
-- Most queries read the view v_sales (see sql/01_schema.sql), which is the five-table join
-- already written out, so the logic of each query stays visible.
-- =====================================================================

-- @query Q20 | Advanced | Monthly sales with running total and 3-month moving average
-- Purpose: Turn 10,194 lines into a 48-month time series with cumulative and smoothed views.
-- Business question: What is the underlying sales trend once month-to-month noise is smoothed out?
-- Techniques: CTE, SUM() OVER with a ROWS frame (running total), AVG() OVER (moving average).
-- Note: the moving average is left NULL until three months are available, so it never mixes window sizes.
WITH monthly AS (
    SELECT order_year_month AS year_month,
           SUM(sales)       AS sales,
           SUM(profit)      AS profit
    FROM v_sales
    GROUP BY order_year_month
)
SELECT
    year_month,
    ROUND(sales, 2)                                                                       AS sales,
    ROUND(profit, 2)                                                                      AS profit,
    ROUND(SUM(sales) OVER (ORDER BY year_month
                           ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW), 2)          AS cumulative_sales,
    CASE WHEN COUNT(*) OVER (ORDER BY year_month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) = 3
         THEN ROUND(AVG(sales) OVER (ORDER BY year_month
                                     ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 2)
    END                                                                                   AS sales_3m_moving_avg
FROM monthly
ORDER BY year_month;

-- @query Q21 | Advanced | Year-over-year growth of sales and profit
-- Purpose: Compare each year with the previous year.
-- Business question: How fast are sales and profit growing, and is profit keeping pace?
-- Techniques: CTE, LAG() window function, growth formula (current - previous) / previous.
WITH yearly AS (
    SELECT order_year, SUM(sales) AS sales, SUM(profit) AS profit
    FROM v_sales
    GROUP BY order_year
)
SELECT
    order_year,
    ROUND(sales, 2)                                                                        AS sales,
    ROUND(profit, 2)                                                                       AS profit,
    ROUND(100.0 * profit / sales, 2)                                                       AS profit_margin_pct,
    ROUND(100.0 * (sales  - LAG(sales)  OVER (ORDER BY order_year))
                / LAG(sales)  OVER (ORDER BY order_year), 2)                               AS sales_yoy_pct,
    ROUND(100.0 * (profit - LAG(profit) OVER (ORDER BY order_year))
                / LAG(profit) OVER (ORDER BY order_year), 2)                               AS profit_yoy_pct
FROM yearly
ORDER BY order_year;

-- @query Q22 | Advanced | Year-over-year growth by category
-- Purpose: Repeat the growth calculation inside each category.
-- Business question: Which categories are driving growth, and which are lagging?
-- Techniques: LAG() with PARTITION BY, CTE.
WITH category_year AS (
    SELECT category, order_year, SUM(sales) AS sales, SUM(profit) AS profit
    FROM v_sales
    GROUP BY category, order_year
)
SELECT
    category,
    order_year,
    ROUND(sales, 2)                                                                        AS sales,
    ROUND(profit, 2)                                                                       AS profit,
    ROUND(100.0 * (sales - LAG(sales) OVER (PARTITION BY category ORDER BY order_year))
                / LAG(sales) OVER (PARTITION BY category ORDER BY order_year), 2)          AS sales_yoy_pct,
    ROUND(100.0 * (profit - LAG(profit) OVER (PARTITION BY category ORDER BY order_year))
                / LAG(profit) OVER (PARTITION BY category ORDER BY order_year), 2)         AS profit_yoy_pct
FROM category_year
ORDER BY category, order_year;

-- @query Q23 | Advanced | Each month versus the same month a year earlier
-- Purpose: Year-over-year growth at monthly grain, which removes seasonality from the comparison.
-- Business question: Is growth steady across the year or driven by a few months?
-- Techniques: LAG(value, 12), CTE.
-- Assumption: LAG(..., 12) means "12 rows back", which equals "12 months back" ONLY because every one of
-- the 48 months is present. That is checked in validation (no missing months).
WITH monthly AS (
    SELECT order_year_month AS year_month, SUM(sales) AS sales
    FROM v_sales
    GROUP BY order_year_month
)
SELECT
    year_month,
    ROUND(sales, 2)                                                                        AS sales,
    ROUND(LAG(sales, 12) OVER (ORDER BY year_month), 2)                                    AS sales_same_month_last_year,
    ROUND(100.0 * (sales - LAG(sales, 12) OVER (ORDER BY year_month))
                / LAG(sales, 12) OVER (ORDER BY year_month), 2)                            AS yoy_pct
FROM monthly
ORDER BY year_month;

-- @query Q24 | Advanced | Ranking sub-categories by profit, overall and within category
-- Purpose: Rank 17 sub-categories two ways and show each one's share of its category's profit.
-- Business question: Which sub-categories are the stars and which are the drags, in context?
-- Techniques: RANK() with and without PARTITION BY, SUM() OVER (PARTITION BY) for share of group.
WITH sub AS (
    SELECT category, sub_category, SUM(sales) AS sales, SUM(profit) AS profit
    FROM v_sales
    GROUP BY category, sub_category
)
SELECT
    category,
    sub_category,
    ROUND(sales, 2)                                                                        AS sales,
    ROUND(profit, 2)                                                                       AS profit,
    ROUND(100.0 * profit / sales, 2)                                                       AS profit_margin_pct,
    RANK() OVER (ORDER BY profit DESC)                                                     AS rank_overall,
    RANK() OVER (PARTITION BY category ORDER BY profit DESC)                               AS rank_in_category,
    ROUND(100.0 * profit / SUM(profit) OVER (PARTITION BY category), 2)                    AS pct_of_category_profit
FROM sub
ORDER BY category, rank_in_category;

-- @query Q25 | Advanced | Top 3 products by profit in each category
-- Purpose: Find the best performing individual products inside every category.
-- Business question: Which specific products deserve protection and promotion?
-- Techniques: ROW_NUMBER() OVER (PARTITION BY ...), CTE, filtering on a window result.
-- Products are identified by product_key because a Product ID alone can belong to several products.
WITH product_perf AS (
    SELECT category, product_key, product_name,
           COUNT(*) AS order_lines, SUM(sales) AS sales, SUM(profit) AS profit
    FROM v_sales
    GROUP BY category, product_key, product_name
),
ranked AS (
    SELECT *,
           ROW_NUMBER() OVER (PARTITION BY category ORDER BY profit DESC, product_key) AS rank_in_category
    FROM product_perf
)
SELECT
    category,
    rank_in_category,
    product_key,
    order_lines,
    ROUND(sales, 2)                          AS sales,
    ROUND(profit, 2)                         AS profit,
    ROUND(100.0 * profit / sales, 2)         AS profit_margin_pct
FROM ranked
WHERE rank_in_category <= 3
ORDER BY category, rank_in_category;

-- @query Q26 | Advanced | Pareto (ABC) analysis of products by sales
-- Purpose: Measure how concentrated sales are in a small set of products.
-- Business question: How many products generate most of our revenue?
-- Techniques: Chained CTEs, running SUM() OVER, ROW_NUMBER, CASE classification, grouped summary.
-- Classes: A = products needed to reach the first 80% of sales (the product that crosses 80% is included),
-- B = next 15% of sales, C = the remaining 5%.
WITH product_sales AS (
    SELECT product_key, SUM(sales) AS sales
    FROM order_lines
    GROUP BY product_key
),
running AS (
    SELECT
        product_key,
        sales,
        SUM(sales) OVER (ORDER BY sales DESC, product_key
                         ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS cumulative_sales,
        SUM(sales) OVER ()                                                  AS total_sales
    FROM product_sales
),
classed AS (
    SELECT
        product_key,
        sales,
        total_sales,
        CASE WHEN (cumulative_sales - sales) / total_sales < 0.80 THEN 'A'
             WHEN (cumulative_sales - sales) / total_sales < 0.95 THEN 'B'
             ELSE 'C' END AS abc_class
    FROM running
)
SELECT
    abc_class,
    COUNT(*)                                                         AS products,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM product_sales), 2) AS pct_of_products,
    ROUND(SUM(sales), 2)                                             AS sales,
    ROUND(100.0 * SUM(sales) / MAX(total_sales), 2)                  AS pct_of_sales
FROM classed
GROUP BY abc_class
ORDER BY abc_class;

-- @query Q27 | Advanced | Customer profit quintiles
-- Purpose: Split customers into five equal groups by total profit and compare them.
-- Business question: How much profit comes from the best customers, and do the worst ones lose money?
-- Techniques: NTILE(5) window function, CTEs, share of total with a scalar subquery.
-- Ties in profit are broken by customer_id so the split is reproducible.
WITH customer_profit AS (
    SELECT customer_id, SUM(sales) AS sales, SUM(profit) AS profit
    FROM order_lines
    GROUP BY customer_id
),
tiled AS (
    SELECT *, NTILE(5) OVER (ORDER BY profit DESC, customer_id) AS profit_quintile
    FROM customer_profit
)
SELECT
    profit_quintile,
    COUNT(*)                                                                      AS customers,
    ROUND(SUM(sales), 2)                                                          AS sales,
    ROUND(SUM(profit), 2)                                                         AS profit,
    ROUND(100.0 * SUM(profit) / (SELECT SUM(profit) FROM customer_profit), 2)     AS pct_of_total_profit,
    ROUND(MIN(profit), 2)                                                         AS lowest_customer_profit,
    ROUND(MAX(profit), 2)                                                         AS highest_customer_profit
FROM tiled
GROUP BY profit_quintile
ORDER BY profit_quintile;

-- @query Q28 | Advanced | RFM customer segmentation
-- Purpose: Segment customers by Recency (days since last order), Frequency (orders) and Monetary value (sales).
-- Business question: Which customers are our best, which are slipping away, and what is each group worth?
-- Techniques: Chained CTEs, PERCENT_RANK() (tie-aware scoring), CASE segmentation, date arithmetic.
-- Assumptions: "today" is the LAST order date in the data (the synthetic timeline runs past the audit date).
-- Scores run 1 (worst) to 4 (best) by percentile; PERCENT_RANK gives tied customers the same score.
WITH customer_orders AS (
    SELECT ol.customer_id, o.order_id, o.order_date, SUM(ol.sales) AS order_sales
    FROM order_lines ol
    JOIN orders o ON o.order_id = ol.order_id
    GROUP BY ol.customer_id, o.order_id, o.order_date
),
rfm AS (
    SELECT
        customer_id,
        CAST(julianday((SELECT MAX(order_date) FROM orders)) - julianday(MAX(order_date)) AS INTEGER) AS recency_days,
        COUNT(*)           AS frequency,
        SUM(order_sales)   AS monetary
    FROM customer_orders
    GROUP BY customer_id
),
pct AS (
    SELECT *,
           PERCENT_RANK() OVER (ORDER BY recency_days DESC) AS r_pct,
           PERCENT_RANK() OVER (ORDER BY frequency)         AS f_pct
    FROM rfm
),
scored AS (
    SELECT *,
           CASE WHEN r_pct >= 0.75 THEN 4 WHEN r_pct >= 0.50 THEN 3 WHEN r_pct >= 0.25 THEN 2 ELSE 1 END AS r_score,
           CASE WHEN f_pct >= 0.75 THEN 4 WHEN f_pct >= 0.50 THEN 3 WHEN f_pct >= 0.25 THEN 2 ELSE 1 END AS f_score
    FROM pct
)
SELECT
    CASE WHEN r_score >= 3 AND f_score >= 3 THEN '1. Champions (recent and frequent)'
         WHEN r_score <= 2 AND f_score >= 3 THEN '2. At risk (frequent but lapsing)'
         WHEN r_score >= 3 AND f_score <= 2 THEN '3. Recent but infrequent'
         ELSE                                    '4. Lapsed and infrequent' END           AS rfm_segment,
    COUNT(*)                                                                              AS customers,
    ROUND(AVG(recency_days), 1)                                                           AS avg_recency_days,
    ROUND(AVG(frequency), 2)                                                              AS avg_orders,
    ROUND(SUM(monetary), 2)                                                               AS sales,
    ROUND(100.0 * SUM(monetary) / (SELECT SUM(monetary) FROM rfm), 2)                     AS pct_of_sales
FROM scored
GROUP BY rfm_segment
ORDER BY rfm_segment;

-- @query Q29 | Advanced | Worst recurring loss-making products
-- Purpose: Find products that lose money repeatedly, not just once.
-- Business question: Which specific products should we reprice, renegotiate or drop?
-- Techniques: CTE with several aggregates, conditional counts, HAVING-style filter on a CTE, LIMIT.
-- Only products with at least 5 order lines are considered, to avoid judging a product on one sale.
WITH product_perf AS (
    SELECT
        p.product_key,
        p.sub_category,
        COUNT(*)                                          AS order_lines,
        SUM(CASE WHEN ol.profit < 0 THEN 1 ELSE 0 END)    AS loss_lines,
        AVG(ol.discount)                                  AS avg_discount,
        SUM(ol.sales)                                     AS sales,
        SUM(ol.profit)                                    AS profit
    FROM order_lines ol
    JOIN products p ON p.product_key = ol.product_key
    GROUP BY p.product_key, p.sub_category
)
SELECT
    product_key,
    sub_category,
    order_lines,
    loss_lines,
    ROUND(100.0 * loss_lines / order_lines, 2)   AS loss_lines_pct,
    ROUND(100.0 * avg_discount, 2)               AS avg_discount_pct,
    ROUND(sales, 2)                              AS sales,
    ROUND(profit, 2)                             AS profit
FROM product_perf
WHERE order_lines >= 5 AND profit < 0
ORDER BY profit, product_key
LIMIT 10;

-- @query Q30 | Advanced | Correlation between discount and profitability
-- Purpose: Quantify hypothesis H1 with a Pearson correlation computed from sums, by category and overall.
-- Business question: How strongly does a higher discount go with a lower margin and lower profit?
-- Techniques: Statistical formula in SQL (n*Sxy - Sx*Sy) / sqrt(...), UNION ALL, CTE.
-- Caution: correlation measures association, not cause. SQLite has no built-in CORR function.
WITH base AS (
    SELECT p.category,
           ol.discount                 AS x,
           ol.profit / ol.sales        AS margin,
           ol.profit                   AS profit
    FROM order_lines ol
    JOIN products p ON p.product_key = ol.product_key
),
sums AS (
    SELECT category, COUNT(*) AS n, SUM(x) AS sx, SUM(x * x) AS sxx,
           SUM(margin) AS sm, SUM(margin * margin) AS smm, SUM(x * margin) AS sxm,
           SUM(profit) AS sp, SUM(profit * profit) AS spp, SUM(x * profit) AS sxp
    FROM base GROUP BY category
    UNION ALL
    SELECT 'All categories', COUNT(*), SUM(x), SUM(x * x),
           SUM(margin), SUM(margin * margin), SUM(x * margin),
           SUM(profit), SUM(profit * profit), SUM(x * profit)
    FROM base
)
SELECT
    category,
    n AS order_lines,
    ROUND((n * sxm - sx * sm) / SQRT((n * sxx - sx * sx) * (n * smm - sm * sm)), 4)   AS corr_discount_vs_margin,
    ROUND((n * sxp - sx * sp) / SQRT((n * sxx - sx * sx) * (n * spp - sp * sp)), 4)   AS corr_discount_vs_profit
FROM sums
ORDER BY CASE WHEN category = 'All categories' THEN 1 ELSE 0 END, category;

-- @query Q31 | Advanced | New versus returning customers by year
-- Purpose: Split each year's active customers and sales into first-time and repeat buyers.
-- Business question: Is growth coming from new customers or from existing ones buying again?
-- Techniques: CTEs, MIN() to find each customer's first year, conditional COUNT DISTINCT and SUM.
-- Limitation: the data starts in 2023, so every 2023 customer is "new" by construction.
WITH first_year AS (
    SELECT customer_id, MIN(order_year) AS first_order_year
    FROM v_sales
    GROUP BY customer_id
)
SELECT
    v.order_year,
    COUNT(DISTINCT v.customer_id)                                                                        AS active_customers,
    COUNT(DISTINCT CASE WHEN v.order_year = f.first_order_year THEN v.customer_id END)                   AS new_customers,
    COUNT(DISTINCT CASE WHEN v.order_year > f.first_order_year THEN v.customer_id END)                   AS returning_customers,
    ROUND(SUM(CASE WHEN v.order_year = f.first_order_year THEN v.sales ELSE 0 END), 2)                   AS new_customer_sales,
    ROUND(SUM(CASE WHEN v.order_year > f.first_order_year THEN v.sales ELSE 0 END), 2)                   AS returning_customer_sales,
    ROUND(100.0 * SUM(CASE WHEN v.order_year > f.first_order_year THEN v.sales ELSE 0 END) / SUM(v.sales), 2) AS returning_sales_pct
FROM v_sales v
JOIN first_year f ON f.customer_id = v.customer_id
GROUP BY v.order_year
ORDER BY v.order_year;

-- @query Q32 | Advanced | Sensitivity analysis of the cleaning decisions
-- Purpose: Show how much the headline numbers move under each alternative treatment of flagged rows.
-- Business question: Do our data-quality decisions (keeping flagged rows) change the conclusions?
-- Techniques: UNION ALL of scenarios, flags from the cleaning stage, ratio of totals.
SELECT '1. All data (baseline)' AS scenario,
       COUNT(*) AS order_lines, ROUND(SUM(sales), 2) AS sales, ROUND(SUM(profit), 2) AS profit,
       ROUND(100.0 * SUM(profit) / SUM(sales), 2) AS profit_margin_pct
FROM v_sales
UNION ALL
SELECT '2. Excluding future-dated orders',
       COUNT(*), ROUND(SUM(sales), 2), ROUND(SUM(profit), 2), ROUND(100.0 * SUM(profit) / SUM(sales), 2)
FROM v_sales WHERE is_future_dated_order = 0
UNION ALL
SELECT '3. Excluding the exact duplicate lines',
       COUNT(*), ROUND(SUM(sales), 2), ROUND(SUM(profit), 2), ROUND(100.0 * SUM(profit) / SUM(sales), 2)
FROM v_sales WHERE is_exact_duplicate_line = 0
UNION ALL
SELECT '4. Excluding orders with a customer-ID conflict',
       COUNT(*), ROUND(SUM(sales), 2), ROUND(SUM(profit), 2), ROUND(100.0 * SUM(profit) / SUM(sales), 2)
FROM v_sales WHERE is_customer_id_conflict = 0
UNION ALL
SELECT '5. Excluding returned orders',
       COUNT(*), ROUND(SUM(sales), 2), ROUND(SUM(profit), 2), ROUND(100.0 * SUM(profit) / SUM(sales), 2)
FROM v_sales WHERE is_returned = 0
ORDER BY scenario;

-- @query Q33 | Advanced | Five most and five least profitable states or provinces
-- Purpose: Show both ends of the geographic profit ranking in one result.
-- Business question: Where do we make the most money and where do we lose the most?
-- Techniques: Two ROW_NUMBER() windows (descending and ascending), filtering on either, CTE.
WITH state_perf AS (
    SELECT country, state_province, region,
           SUM(sales) AS sales, SUM(profit) AS profit
    FROM v_sales
    GROUP BY country, state_province, region
),
ranked AS (
    SELECT *,
           ROW_NUMBER() OVER (ORDER BY profit DESC, state_province) AS rank_best,
           ROW_NUMBER() OVER (ORDER BY profit ASC,  state_province) AS rank_worst
    FROM state_perf
)
SELECT
    CASE WHEN rank_best <= 5 THEN 'Top 5' ELSE 'Bottom 5' END   AS group_label,
    CASE WHEN rank_best <= 5 THEN rank_best ELSE rank_worst END AS position,
    country,
    state_province,
    region,
    ROUND(sales, 2)                          AS sales,
    ROUND(profit, 2)                         AS profit,
    ROUND(100.0 * profit / sales, 2)         AS profit_margin_pct
FROM ranked
WHERE rank_best <= 5 OR rank_worst <= 5
ORDER BY group_label DESC, position;

-- @query Q34 | Advanced | How much of our losses come from heavy discounts?
-- Purpose: Split each sub-category's total losses into losses on discounts of 30% or more and the rest.
-- Business question: If we capped discounts at 30%, how much of today's losses would we be addressing?
-- Techniques: CTE, conditional aggregation, UNION ALL for a grand-total row, NULLIF to avoid division by zero.
-- Caution: this sizes where losses sit. It does not prove that capping discounts would remove them (association only).
WITH sub_loss AS (
    SELECT
        p.sub_category,
        SUM(CASE WHEN ol.profit < 0 THEN ol.profit ELSE 0 END)                           AS total_losses,
        SUM(CASE WHEN ol.profit < 0 AND ol.discount >= 0.3 THEN ol.profit ELSE 0 END)    AS losses_discount_30_plus,
        SUM(ol.profit)                                                                   AS net_profit
    FROM order_lines ol
    JOIN products p ON p.product_key = ol.product_key
    GROUP BY p.sub_category
),
with_total AS (
    SELECT sub_category, total_losses, losses_discount_30_plus, net_profit, 0 AS sort_group FROM sub_loss
    UNION ALL
    SELECT 'ALL SUB-CATEGORIES', SUM(total_losses), SUM(losses_discount_30_plus), SUM(net_profit), 1 FROM sub_loss
)
SELECT
    sub_category,
    ROUND(total_losses, 2)                                                           AS total_losses,
    ROUND(losses_discount_30_plus, 2)                                                AS losses_on_discounts_30pct_plus,
    ROUND(100.0 * losses_discount_30_plus / NULLIF(total_losses, 0), 2)              AS pct_of_losses_from_30pct_plus,
    ROUND(net_profit, 2)                                                             AS net_profit
FROM with_total
ORDER BY sort_group, total_losses, sub_category;
