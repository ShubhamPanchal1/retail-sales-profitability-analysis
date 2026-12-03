# Stage 6a: Business KPI definitions and results

This document defines every KPI used by the dashboard, shows the value for the whole dataset, and states what each number can and cannot support. All values come from `src/build_kpis.py` (files in `reports/kpis/`) and were re-checked by independent routes in `reports/kpi_validation.md` (156 of 156 checks).

**Read these four caveats first. They apply to every KPI below.**

1. **Synthetic timeline.** Order dates run from 2023-01-03 to 2026-12-30, and 497 lines (247 orders) are dated after the 2026-11-29 audit date. Real transactions cannot be dated in the future, so the dates are synthetic. Growth and retention describe this dataset, not a real business.
2. **Sales is assumed net of discount.** The check `sales = list price x (1 - discount)` holds on every line (maximum difference 0.00003).
3. **Returns are not netted.** Returns are recorded per order. The source does not say whether sales and profit already exclude them, so they are left as recorded.
4. **Margin is a ratio of totals.** Profit margin is total profit divided by total sales, never the average of row margins.

## 1. KPI catalogue

| # | KPI | Definition | Whole-dataset value | Grain and caveat |
|---|---|---|---|---|
| 1 | Revenue (sales) | `SUM(sales)` | 2,326,534.35 | Net of discount (assumed) |
| 2 | Profit | `SUM(profit)` | 292,296.81 | Cost is not observed, only implied as sales minus profit |
| 3 | Profit margin | `SUM(profit) / SUM(sales)` | 12.56% | Ratio of totals |
| 4 | Orders | distinct `order_id` | 5,111 | An order has about 2 lines (1.99) |
| 5 | Customers | distinct `customer_id` | 804 | 2 orders carry conflicting customer IDs and are kept as recorded |
| 6 | Average order value (AOV) | `SUM(sales) / orders` | 455.20 | Per order, not per line |
| 7 | Year-over-year (YoY) growth | `(this year - last year) / last year` | see section 2 | First year (2023) has no comparison; 2026 contains the future-dated lines |
| 8 | Repeat purchase rate | customers with 2 or more orders / customers | 98.51% (792 of 804) | Almost everyone repeats here (6.4 orders per customer over four years), so it separates customers poorly |
| 9 | Customer retention (year) | customers active in year Y-1 who are also active in Y / customers active in Y-1 | 73.7%, 79.5%, 87.7% (2024 to 2026) | Year-level only |
| 10 | Return rate | returned orders / orders | 5.79% (296 of 5,111) | Order level; value share of returned orders is 7.76% |
| 11 | Discount performance | margin, loss-making share and discount dollars by discount band | see section 5 | Association, not cause |
| 12 | Product profitability | profit and margin by category, sub-category, product | see section 6 | Products with at least 5 lines for rankings |
| 13 | Regional performance | sales, profit, margin, return rate by region and state | see section 7 | Regions are shared by the US and Canada |

## 2. Revenue, profit and growth

| Year | Sales | Profit | Margin | Orders | Customers | AOV | Sales YoY | Profit YoY |
|---|---|---|---|---|---|---|---|---|
| 2023 | 494,040 | 51,684 | 10.46% | 995 | 605 | 496.52 | n/a | n/a |
| 2024 | 472,993 | 62,021 | 13.11% | 1,053 | 577 | 449.19 | -4.26% | +20.00% |
| 2025 | 613,934 | 82,665 | 13.46% | 1,340 | 653 | 458.16 | +29.80% | +33.29% |
| 2026 | 745,568 | 95,926 | 12.87% | 1,723 | 704 | 432.71 | +21.44% | +16.04% |

What the numbers show: sales and profit grew from 2024 onward, and margin rose from 10.5% to about 13% and then held. Order count grew faster than sales in 2026 (+28.6% against +21.4%), so average order value fell 5.6%. These are descriptive. The data cannot say why, and 2026 includes the future-dated lines.

## 3. Customers: repeat purchase and retention

| Year | Active customers | New | Returning | Retained from prior year | Retention | Returning customers' share of sales |
|---|---|---|---|---|---|---|
| 2023 | 605 | 605 | 0 | n/a | n/a | 0.0% |
| 2024 | 577 | 131 | 446 | 446 | 73.7% | 78.3% |
| 2025 | 653 | 57 | 596 | 459 | 79.5% | 91.0% |
| 2026 | 704 | 11 | 693 | 573 | 87.7% | 99.0% |

- **New customers collapse after 2023 partly by construction.** Every 2023 customer is "new" because the data begins then, and the customer base is a fixed pool of 804 people, so few new ones remain to appear. This is a feature of the dataset, not evidence about acquisition.
- **Returning vs retained.** A returning customer bought in an earlier year (not necessarily the previous one). A retained customer bought in both Y-1 and Y. In 2025 there are 596 returning but 459 retained customers, because 137 returned after skipping a year.
- **Repeat purchase rate is not informative here.** 98.5% of customers placed 2 or more orders. Use year-to-year retention instead.

## 4. Returns

| Measure | Value |
|---|---|
| Returned orders | 296 of 5,111 (5.79%) |
| Sales in returned orders | 180,504 (7.76% of sales) |
| Return rate by year | 5.3% (2023), 5.8% (2024), 5.7% (2025), 6.1% (2026) |
| By category (orders containing the category) | Technology 7.9%, Furniture 7.5%, Office Supplies 6.1% |
| **By region** | **West 11.6%, Central 3.3%, East 3.0%, South 2.9%** |

The West's order-level return rate is about four times the other regions' (189 of 1,635 orders against 24 to 44 per region elsewhere). This is an observation to investigate, and the data cannot explain it. Categories overlap within an order, so category return rates are not independent of one another.

## 5. Discount performance

| Discount band | Sales | Share of sales | Profit | Margin | Lines that lose money | Discount given |
|---|---|---|---|---|---|---|
| No discount | 1,105,324 | 47.5% | 326,719 | 29.56% | 0.0% | 0 |
| 1-20% | 856,450 | 36.8% | 101,599 | 11.86% | 13.8% | 204,454 |
| 21-40% | 235,465 | 10.1% | -35,991 | -15.29% | 90.3% | 129,260 |
| Over 40% | 129,295 | 5.6% | -100,030 | -77.37% | 100.0% | 237,198 |

- Value-weighted average discount: **19.70%** of list price (570,912 given on 2,897,447 of list-price sales). The simple mean of the discount column is lower (15.54%) because small lines carry deeper discounts.
- Lines discounted by 30% or more account for 139,160 of the 157,039 lost on loss-making lines (88.6%).
- **Interpretation limit.** Stage 5 showed that most of the discount-margin relationship is arithmetic (cost stays a near-fixed share of list price, so each discount point comes out of margin). These numbers size where money is lost; they do not show what a discount cap would change, and units per line do not measure demand.

## 6. Product profitability

| Category | Sales | Profit | Margin | Share of profit |
|---|---|---|---|---|
| Technology | 839,893 | 146,543 | 17.45% | 50.1% |
| Office Supplies | 731,893 | 126,023 | 17.22% | 43.1% |
| Furniture | 754,748 | 19,730 | 2.61% | 6.8% |

- Three of 17 sub-categories lose money overall: Tables (-17,753), Bookcases (-3,632) and Supplies (-1,171).
- 427 of 1,894 products (22.5%) produce 80% of sales.
- Product rankings use `product_key` (product ID plus name) because 32 product IDs are shared by different products.

## 7. Regional performance

| Region | Sales | Profit | Margin | Average discount | Return rate |
|---|---|---|---|---|---|
| West | 739,814 | 110,799 | 14.98% | 10.9% | 11.6% |
| East | 691,828 | 94,883 | 13.71% | 14.3% | 3.0% |
| South | 391,722 | 46,749 | 11.93% | 14.7% | 2.9% |
| Central | 503,171 | 39,865 | 7.92% | 24.1% | 3.3% |

Central has the lowest margin and the heaviest discounting. Stage 5 found that no regional margin gap is statistically distinguishable from zero after multiple-comparison adjustment, so treat these as observations to watch, not established differences. Twelve states or provinces lose money overall (Texas -25,729, Ohio -16,971, Pennsylvania -15,560 are the largest).

## 8. How these numbers are checked

`src/validate_kpis.py` recomputes the KPIs through five independent routes: the KPI files, plain SQL on the base tables, pandas on the cleaned CSV, the saved Stage 3 SQL results, and the Power BI model tables with the DAX logic re-implemented in pandas. All 156 checks pass. The DAX formulas themselves have not been run in Power BI Desktop in this project; `reports/kpi_validation.md` lists the values each measure must return so you can confirm them when you build the dashboard.
