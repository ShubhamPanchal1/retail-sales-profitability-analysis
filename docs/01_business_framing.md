# Stage 1: Business Framing

## Scenario

Superstore is a fictional US retailer selling Furniture, Office Supplies, and Technology across multiple regions and customer segments. The analyst is asked: **"Where are we making and losing money, and what should we change?"**

> Note: the dataset description above is based on general knowledge of Sample Superstore. Column names, row counts, and date ranges will be verified against the actual file in Stage 2 and this document corrected if anything differs.

## Business questions

| # | Question | Why it matters |
|---|---|---|
| Q1 | How are sales and profit trending over time? | Is the business growing, and growing profitably? |
| Q2 | Which categories, sub-categories, regions, and segments drive or drag profit? | Where to invest and where to fix |
| Q3 | Is there a relationship between discounting and profit? | Discounts may be buying revenue at a loss |
| Q4 | Which products or sub-categories are consistently loss-making? | Candidates for repricing or removal |
| Q5 | How concentrated are sales and profit in top products and customers? | Dependence on a few items is a risk |
| Q6 | Does shipping mode or delivery time relate to profit or sales? | Operational efficiency |

## KPI definitions

| KPI | Definition | Pitfall |
|---|---|---|
| Total Sales | Sum of sales | Revenue is not profit |
| Total Profit | Sum of profit | Can be negative per row |
| Profit Margin | Total Profit / Total Sales | Compute from totals, not by averaging row-level margins |
| Average Order Value | Total Sales / distinct orders | Count orders, not rows |
| Average Discount | Mean discount rate | Compare simple vs. sales-weighted average |
| Loss-making share | % of rows or orders with profit < 0 | Report alongside the dollar loss |
| YoY Growth | (This year - last year) / last year | Requires complete years |

## Hypotheses (to be tested, not assumed)

- **H1:** Higher discounts are associated with lower profit margins.
- **H2:** A minority of products or sub-categories account for most of the loss.
- **H3:** Profitability differs meaningfully across regions.

These are starting guesses. If the data disagrees, the finding will be reported as it is. H1 and H3 will be examined with statistical tests (correlation, group comparisons) rather than charts alone.

## Assumptions and limitations

- Sample dataset: findings demonstrate method, not facts about a real company.
- Profit is a single provided field; cost components cannot be separated.
- Discount and profit relationships are associations, not causation.
- Conclusions are limited to the dataset's time span.
- Currency and cost inclusions are not documented in the source, so absolute dollar values will not be over-interpreted.

## Scope

**In scope:** descriptive and diagnostic analysis, SQL, EDA, statistical tests, KPIs, dashboard, recommendations.

**Out of scope:** forecasting (covered in a separate project), predictive modeling, causal claims.
