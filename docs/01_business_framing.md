# Stage 1: Business Framing

> **Amended in Stage 2.** The original framing below was written before the data file had been inspected. Some assumptions were wrong. They are kept as written for transparency and corrected in [Amendment A](#amendment-a-stage-2-corrections-after-auditing-the-actual-file) at the end of this document.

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

## Amendment A (Stage 2): corrections after auditing the actual file

### What the data actually contains

| Original assumption | Finding in the file |
|---|---|
| US-only retailer | 9,994 US rows and 200 Canadian rows (10 provinces). The US portion covers 48 states plus DC; Alaska and Hawaii do not appear |
| Time span not specified | Order dates run from 2023-01-03 to 2026-12-30, with all 12 months present in each of the 4 years. As of the audit date (2026-11-29), 497 rows (247 orders) are dated in the future, so the timeline is synthetic |
| A single orders table | Three sheets: Orders (10,194 rows, 5,111 orders, 804 customers), Returns (296 returned orders, 5.8% of orders) and People (regional manager per region) |

### Scope additions (approved by the project owner)

- **Q7:** How do returns relate to sales and profitability, and are some categories or regions returned more often?
- **New KPI, Return Rate:** returned orders divided by total orders. The sales value of returned orders as a share of total sales is reported alongside it.
- **People sheet:** used for regional-manager views.
- **Canada:** kept in the analysis, with the country column used to separate it where needed.

### Additional limitations

- The timeline is synthetic, including dates later than the date of the audit.
- It is not documented whether `Sales` and `Profit` already account for returns. Return analysis therefore describes association only, and returned-order figures are not subtracted from totals.
- Some US postal codes lost their leading zero in the source, and Canadian postal codes are 3-character partial codes, so location analysis uses state or province rather than postal code.
- 32 Product IDs carry more than one product name, 17 product names carry more than one Product ID, and 2 Order IDs appear with more than one customer. See the decision log in `docs/02_data_cleaning_methodology.md`.
- 11 rows repeat an Order ID and Product ID combination; 2 rows are identical to another row apart from Row ID. They are flagged rather than removed.
