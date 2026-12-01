# Stage 3.2: SQL Query Catalog

34 queries, in [`sql/queries/`](../sql/queries/): 8 beginner, 11 intermediate, 15 advanced. Every number below is the real output of the query on `data/processed/superstore.db`, and every query was independently recomputed in pandas and matched ([`reports/sql_validation.md`](../reports/sql_validation.md)). Full result tables: [`reports/sql_results.md`](../reports/sql_results.md) and `reports/query_results/Q##.csv`.

**How to read the "significance" lines.** They state what the numbers show in this dataset. They are observations, not causal explanations. The dataset is a synthetic sample, so they describe the file, not a real company. Recommendations come later (Stage 7).

**Conventions.** Margin = total profit / total sales (never an average of row margins). Money is rounded to 2 decimals. Orders are counted with `COUNT(DISTINCT order_id)` because the fact table is at order-line level.

## Technique coverage

| Technique | Queries |
|---|---|
| INNER JOIN / multi-table JOIN | Q01, Q02, Q03, Q04, Q06, Q07, Q09, Q10, Q12, Q14, Q16, Q17, Q18, Q28, Q29, Q30, Q31, Q34 |
| LEFT JOIN | Q13, Q19 |
| CTE (WITH) | Q14, Q15, Q19, Q20, Q21, Q22, Q23, Q24, Q25, Q26, Q27, Q28, Q29, Q30, Q31, Q33, Q34 |
| Subquery (scalar or derived table) | Q02, Q05, Q08, Q15, Q17, Q18, Q26, Q27, Q28 |
| CASE WHEN | Q08, Q11, Q12, Q17, Q18, Q19, Q20, Q26, Q28, Q29, Q30, Q31, Q33, Q34 |
| HAVING | Q10, Q16 |
| Window: RANK | Q24 |
| Window: ROW_NUMBER | Q25, Q33 |
| Window: NTILE | Q27 |
| Window: PERCENT_RANK | Q28 |
| Window: running SUM/AVG OVER | Q20, Q24, Q26 |
| Window: LAG | Q21, Q22, Q23 |
| UNION ALL | Q30, Q32, Q34 |
| SQRT / statistics | Q30 |

---

## Beginner

### Q01: Dataset overview and headline KPIs
- **Purpose:** confirm size, time span and headline totals.
- **Technique:** COUNT, COUNT DISTINCT, MIN/MAX, SUM, ratio of totals.
- **Result:** 10,194 order lines, 5,111 orders, 804 customers, 1,894 products, 38,654 units; dates 2023-01-03 to 2026-12-30; sales 2,326,534.35; profit 292,296.81; margin 12.56%.
- **Significance:** the baseline every other query must reconcile to. Totals also match the converted source file (checked in validation).

### Q02: Sales and profit by category
- **Technique:** JOIN, GROUP BY, scalar subquery for share of total.
- **Result:** Technology sales 839,893.28 / profit 146,543.38 / margin 17.45%; Office Supplies 731,893.31 / 126,023.44 / 17.22%; Furniture 754,747.76 / 19,730.00 / 2.61%.
- **Significance:** the three categories have similar sales (31% to 36% each), but Furniture earns about 7 percent of the total profit on 32% of sales. This is the first sign of a pricing or cost problem in one category.

### Q03: Sales and profit by region and manager
- **Result:** West (Sadie Pawthorne) 739,813.61 sales, 110,798.82 profit, 14.98%; East (Chuck Magee) 94,883.26, 13.71%; South (Fred Suzuki) 46,749.43, 11.93%; Central (Roxanne Rodriguez) 503,170.67 sales, 39,865.31 profit, 7.92%.
- **Significance:** Central is the weakest region by margin, about half the West margin. Ties each result to an accountable manager. Q12 and Q16 explore why.

### Q04: Performance by customer segment
- **Result:** Consumer 416 customers, 1,170,659.79 sales, 11.65%; Corporate 239, 715,806.13, 13.17%; Home Office 149, 440,068.43, 14.02%.
- **Significance:** Consumer is the largest segment but has the lowest margin; Home Office is the smallest and most profitable per dollar of sales.

### Q05: Shipping mode usage and speed
- **Technique:** date arithmetic with `julianday`.
- **Result:** Standard Class 3,068 orders (60.03%), average 4.99 days from order to ship date, range 3 to 11; Second Class 982 (19.21%), 3.23 days; First Class 795 (15.55%), 2.19 days; Same Day 266 (5.20%), 0.05 days, range 0 to 1.
- **Significance:** the modes behave as their names promise, which is a useful data-quality sign. Caveat: this measures order to ship date, not delivery.

### Q06: Top 10 customers by sales
- **Technique:** GROUP BY with a tie-breaker and LIMIT.
- **Result:** the largest is Sean Miller (SM-20320) with 25,043.05 sales but a profit of -1,980.74 (margin -7.91%). Tamara Chand has 19,052.22 sales and 8,981.32 profit (47.14%). Ken Lonsdale has 14,175.23 sales and only 806.85 profit (5.69%).
- **Significance:** the biggest customer by revenue loses money. Ranking customers by sales alone is misleading, which motivates Q27.

### Q07: United States versus Canada
- **Result:** United States 5,009 orders, 2,297,200.86 sales, 286,397.02 profit, 12.47%; Canada 102 orders, 29,333.49 sales, 5,899.79 profit, 20.11%.
- **Significance:** Canada is 1.3% of sales. Its higher margin rests on 102 orders, so it is not strong evidence of a better market.

### Q08: How many order lines lose money?
- **Technique:** CASE WHEN on profit sign.
- **Result:** Loss-making 1,901 lines (18.65%), sales 472,248.76, profit -157,038.93; Break-even 65 lines; Profitable 8,228 lines (80.71%), profit 449,335.74.
- **Significance:** about 1 line in 5.4 loses money, and those losses (157,038.93) wipe out about 35% of the profit earned on profitable lines. The business is making money in spite of a loss problem, not without one.

---

## Intermediate

### Q09: Yearly sales, profit and margin
- **Result:**

| Year | Orders | Sales | Profit | Margin | Future-dated lines |
|---|---|---|---|---|---|
| 2023 | 995 | 494,040.21 | 51,684.30 | 10.46% | 0 |
| 2024 | 1,053 | 472,993.03 | 62,020.97 | 13.11% | 0 |
| 2025 | 1,340 | 613,933.58 | 82,665.20 | 13.46% | 0 |
| 2026 | 1,723 | 745,567.53 | 95,926.35 | 12.87% | 497 |

- **Significance:** growth in orders and sales in 2025 and 2026, with margin broadly stable at about 13% after 2023. 497 lines in 2026 are dated after the audit date, so the 2026 figure is partly built on dates that cannot be real (see Q32).

### Q10: Sub-categories that lose money
- **Technique:** HAVING on an aggregate.
- **Result:** Tables -17,753.21 (margin -8.53%, average discount 25.81%); Bookcases -3,632.07 (-3.15%, 21.53%); Supplies -1,171.39 (-2.51%, 7.60%).
- **Significance:** three of 17 sub-categories lose money; Tables alone loses more than the other two combined. Tables and Bookcases carry high average discounts, Supplies does not, so discounting is not the only possible driver.

### Q11: Profitability by discount band
- **Technique:** CASE bucketing.
- **Result:**

| Band | Lines | Sales | Profit | Margin | Loss-making lines |
|---|---|---|---|---|---|
| No discount | 4,925 | 1,105,323.79 | 326,718.59 | 29.56% | 0.00% |
| Up to 20% | 3,854 | 856,450.41 | 101,598.91 | 11.86% | 13.78% |
| 21% to 40% | 464 | 235,465.28 | -35,990.96 | -15.29% | 90.30% |
| Over 40% | 951 | 129,294.87 | -100,029.73 | -77.37% | 100.00% |

- **Significance:** the strongest pattern in the project. Above a 20% discount, margin turns negative; every line discounted more than 40% lost money. This supports hypothesis H1. It shows association; the dataset does not record costs, so the mechanism (fixed cost against a reduced price) is an inference.

### Q12: Profit by region and category (pivot)
- **Technique:** conditional aggregation as a pivot.
- **Result:** Central Furniture profit is -2,802.21, the only negative region-category cell. Central Technology is 33,697.43 but Central Office Supplies only 8,970.08. West Office Supplies is 54,070.23.
- **Significance:** Central's low margin (Q03) is partly a Furniture loss and partly weak Office Supplies profit.

### Q13: Return rate by category
- **Technique:** LEFT JOIN so unreturned orders stay in the denominator.
- **Result:** Technology 123 of 1,560 orders (7.88%); Furniture 136 of 1,819 (7.48%); Office Supplies 234 of 3,812 (6.14%).
- **Significance:** return rates are similar, between 6% and 8%. Returns are recorded per order, so an order containing several categories counts in each; the rates are not product-level return rates.

### Q14: Average order value by segment
- **Technique:** CTE, two-level aggregation (lines to orders to segment).
- **Result:** Home Office 472.68 (profit 66.25 per order); Corporate 461.22 (60.73); Consumer 445.46 (51.89).
- **Significance:** differences between segments are small (about 6% between highest and lowest). Segment is not a strong driver of order size.

### Q15: Customers who buy more than the average customer
- **Technique:** scalar subqueries.
- **Result:** the average customer buys 2,893.70. 299 of 804 customers (37.19%) are above that and account for 69.25% of sales.
- **Significance:** moderate concentration: about 37% of customers bring about 69% of sales.

### Q16: States and provinces with negative total profit
- **Result:** 12 lose money. Largest losses: Texas -25,729.36 (margin -15.12%), Ohio -16,971.38 (-21.69%), Pennsylvania -15,559.96 (-13.35%), Illinois -12,607.89 (-15.73%), North Carolina -7,490.91, Colorado -6,527.86. Also Tennessee, Arizona, Florida, Oregon, and two Canadian provinces (New Brunswick -74.14, Nova Scotia -52.74).
- **Significance:** the losses are concentrated in a few large states; Texas, with 170,188.05 in sales, is both big and unprofitable. Q34 shows how much of this is discount-related.

### Q17: Profitability by days from order to shipment
- **Technique:** derived table, CASE bucketing.
- **Result:** margins by ship lag: 0 to 2 days 13.64%, 3 to 4 days 11.71%, 5 to 6 days 12.74%, 7+ days 12.42%.
- **Significance:** no meaningful relationship between processing time and margin. This is a useful negative result: shipping speed is not a profitability lever in this data.

### Q18: How much of the business sits on shared Product IDs?
- **Result:** 32 Product IDs map to 64 products, 343 lines and 97,934.61 of sales (4.21%). The other 1,830 IDs are unique to one product (9,851 lines, 2,228,599.74).
- **Significance:** justifies the `product_key` design. The share is small but not negligible, and ranking by Product ID would blend different products.

### Q19: Returned versus non-returned orders
- **Result:** Returned 296 orders, average value 609.81, average profit 78.49, margin 12.87%. Kept 4,815 orders, 445.70, 55.88, 12.54%.
- **Significance:** returned orders are about 37% larger on average. The source does not say whether Sales and Profit already net out returns, so these margins should not be read as the cost of returns.

---

## Advanced

### Q20: Monthly sales with running total and 3-month moving average
- **Technique:** `SUM() OVER (ORDER BY ... ROWS UNBOUNDED PRECEDING)`, `AVG() OVER (ROWS 2 PRECEDING)`; the average is NULL until three months exist.
- **Result:** cumulative sales finish at 2,326,534.35, matching Q01. Highest month: 2026-11 at 118,454.51; lowest: 2023-02 at 4,519.89.
- **Significance:** strong seasonality: September, November and December are repeatedly the biggest months, and January and February the smallest (compare 2023-09 at 82,670.43 and 2023-11 at 78,826.96 with 2023-02). The moving average smooths this and shows an upward drift over 2025 and 2026.

### Q21: Year-over-year growth of sales and profit
- **Technique:** `LAG()`.
- **Result:** sales growth: 2024 -4.26%, 2025 +29.80%, 2026 +21.44%. Profit growth: 2024 +20.00%, 2025 +33.29%, 2026 +16.04%.
- **Significance:** 2024 sales fell but profit rose, because margin improved from 10.46% to 13.11%. 2026 includes the future-dated lines, so its growth rate rests partly on dates that cannot be real; see Q32 for the sensitivity.

### Q22: Year-over-year growth by category
- **Technique:** `LAG() OVER (PARTITION BY category ORDER BY year)`.
- **Result:** Furniture profit swings widely: 5,884.57 (2023), 3,279.97, 7,216.22, 3,349.24 (2026). Technology profit rises every year: 22,310.40, 33,563.13, 39,835.76, 50,834.08. Office Supplies profit also rises every year.
- **Significance:** growth is carried by Technology and Office Supplies; Furniture profit has not grown in four years despite sales growing from 162,124.81 to 219,312.93.

### Q23: Each month versus the same month a year earlier
- **Technique:** `LAG(sales, 12)`; the validation confirms all 48 months exist, which this query needs.
- **Result:** 36 comparable months. Range from -29.78% (2024-03) to +164.42% (2024-02) and +135.04% (2026-01).
- **Significance:** monthly year-over-year growth is very volatile because single large orders move small months. Annual growth (Q21) is a more reliable basis for conclusions than any single month.

### Q24: Ranking sub-categories by profit
- **Technique:** `RANK() OVER` overall and within category.
- **Result:** top: Copiers 56,093.94 (37.21% margin), Phones 45,050.83, Accessories 41,936.64, Paper 34,511.51. Bottom: Tables -17,753.21 (rank 17), Bookcases -3,632.07, Supplies -1,171.39.
- **Significance:** the `pct_of_category_profit` column goes above 100% (Chairs 137.98%) and below 0 where a category contains loss-making members; that is arithmetic, not an error. Furniture's total profit (19,730.00) is Chairs and Furnishings minus Tables and Bookcases.

### Q25: Top 3 products by profit in each category
- **Technique:** `ROW_NUMBER() OVER (PARTITION BY category ORDER BY profit DESC)`.
- **Result:** the best product overall is Canon imageCLASS 2200 Advanced Copier: 5 lines, 61,599.82 sales, 25,199.93 profit (40.91%). Next best by category: Fellowes PB500 binding machine 7,753.04 (Office Supplies) and Global Deluxe High-Back Manager's Chair 1,970.39 (Furniture).
- **Significance:** profit at product level is very concentrated; one copier earns more than the top three Furniture products by a factor of more than four.

### Q26: Pareto (ABC) analysis of products
- **Technique:** running `SUM() OVER`, CASE classification.
- **Result:** Class A: 427 products (22.54%) deliver 80.03% of sales; B: 502 products (26.50%) 14.97%; C: 965 products (50.95%) 5.00%.
- **Significance:** about 23% of products produce 80% of sales, and half the range produces 5%. This identifies where range simplification could be tested, though sales alone says nothing about profit.

### Q27: Customer profit quintiles
- **Technique:** `NTILE(5)` on customer profit (161, 161, 161, 161, 160 customers).
- **Result:** the top quintile earns 238,072.36 profit (81.45% of the total). The bottom quintile, 160 customers with 392,815.01 sales, has a profit of -71,544.98 (-24.48% of total). Quintile 5 includes the customer with the lowest profit, -6,626.39.
- **Significance:** the most important customer finding. The top 20% of customers generate more than 80% of profit and the bottom 20% destroy about a quarter of it, while still buying 392,815.01 of goods. Customer value should be judged on profit, not sales (see Q06).

### Q28: RFM customer segmentation
- **Technique:** chained CTEs, `PERCENT_RANK()`. Reference date is the last order date in the data.
- **Result:**

| Segment | Customers | Avg recency (days) | Avg orders | Sales | Share of sales |
|---|---|---|---|---|---|
| Champions | 227 | 30.8 | 8.88 | 881,955.01 | 37.91% |
| At risk | 136 | 161.3 | 8.51 | 543,926.78 | 23.38% |
| Recent, infrequent | 174 | 33.4 | 4.64 | 394,654.56 | 16.96% |
| Lapsed, infrequent | 267 | 309.5 | 4.25 | 505,998.01 | 21.75% |

- **Significance:** 136 frequent customers have not ordered for about five months and represent 23% of sales, a natural target for win-back. Caution: recency depends on the synthetic timeline and the choice of reference date; segment cut-offs are a convention, not a statistical result.

### Q29: Worst recurring loss-making products
- **Technique:** CTE, then a WHERE filter on the aggregated columns (at least 5 lines and negative profit), ordered by profit with a tie-breaker.
- **Result:** worst: Chromcraft Bull-Nose Wood Oval Conference Tables & Bases, 5 lines, 4 loss-making, average discount 28.00%, profit -2,876.12; Bush Advantage Collection Racetrack Conference Table -1,934.40; GBC DocuBind P400 Electric Binding System -1,878.17. Six of the ten are Tables, Chairs or Bookcases.
- **Significance:** a shortlist for pricing review. Note the minimum of 5 lines: products with fewer sales are excluded so one bad order does not dominate.

### Q30: Correlation between discount and profitability
- **Technique:** Pearson correlation built from sums (SQLite has no CORR) with `SQRT`.
- **Result:** discount versus margin: Furniture -0.89, Office Supplies -0.88, Technology -0.76, all -0.86. Discount versus profit (in dollars): Furniture -0.48, Office Supplies -0.21, Technology -0.27, all -0.22.
- **Significance:** very strong negative association with margin, weaker with dollar profit (which also depends on order size). Correlation is not causation and these are linear coefficients on skewed data; Stage 4 tests the relationship formally.

### Q31: New versus returning customers by year
- **Result:** 2023: 605 active, all new. 2024: 577 active, 131 new, 446 returning (78.34% of sales). 2025: 653 active, 57 new, 596 returning (90.97%). 2026: 704 active, 11 new, 693 returning (98.99%).
- **Significance:** after 2023, almost no new customers appear (only 11 in 2026), and growth comes from existing customers buying more. This looks unlike a real retailer and is consistent with a fixed customer list (804 customers in total); treat it as a property of this file, not a business finding.

### Q32: Sensitivity analysis of the cleaning decisions
- **Result:** baseline margin 12.56%. Excluding future-dated lines: 9,697 lines, sales 2,234,714.04, profit 283,591.47, margin 12.69%. Excluding exact duplicates, customer-ID conflicts, or returned orders each leaves margin between 12.54% and 12.56%.
- **Significance:** headline margin is robust to all four cleaning choices. The future-dated exclusion removes 91,820.31 of sales (3.95%) and moves margin by 0.13 percentage points. Totals change; conclusions do not.

### Q33: Five most and five least profitable states
- **Result:** top: California 76,381.39, New York 74,038.55, Washington 33,402.65, Michigan 24,463.19, Virginia 18,597.95. Bottom: Texas -25,729.36, Ohio -16,971.38, Pennsylvania -15,559.96, Illinois -12,607.89, North Carolina -7,490.91.
- **Significance:** profit ranges from +76 thousand to -26 thousand across states. Michigan's margin is 32.07% versus Texas -15.12%.

### Q34: How much of our losses come from heavy discounts?
- **Technique:** conditional SUM with a grand-total row via UNION ALL.
- **Result:** total losses -157,038.93, of which -139,159.87 (88.61%) are on lines discounted 30% or more. Binders: -38,563.49 total, 100.00% from heavy discounts; Machines -30,118.67, 100.00%; Tables -32,503.66, 94.92%.
- **Significance:** nearly nine dollars in ten of losses come from heavily discounted lines. Binders and Machines are profitable overall (31,426.10 and 3,461.98) because of other lines, so the discount policy, not the product, appears to be the issue. Supplies and Accessories losses (-3,015.62, -930.63) do not come from discounts of 30% or more, so a discount fix alone will not solve every loss.

---

## Limitations common to all queries

- Dates are synthetic and extend beyond the audit date; time-trend results describe the file.
- Cost data is absent. "Profit" is as supplied; claims about why a line loses money are inferences.
- Returns are order level and are not netted against sales or profit.
- Results are associations in observational data, not experiments.
- Canada (102 orders) is too small for firm conclusions.
