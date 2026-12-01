# Stage 2.3: Cleaning Decisions in Plain Language

This document explains every cleaning decision: what was found, what was done, and why it matters to the business. Technical detail is in [`reports/cleaning_log.md`](../reports/cleaning_log.md), the checks are in [`reports/cleaning_verification.md`](../reports/cleaning_verification.md), and column meanings are in [`data_dictionary.md`](data_dictionary.md).

## Ground rules

1. **No row was deleted.** 10,194 rows went in and 10,194 came out.
2. **No original value was changed**, except US postal codes (a repair of a lost leading zero).
3. **Anything suspicious was flagged with a 0/1 column, not removed.** Each later analysis can include or exclude flagged rows and show whether it makes a difference.
4. **Totals are unchanged.** Sales, Profit, Quantity and Discount sum to exactly the same values before and after cleaning.

## Summary

| # | Decision | Rows | Why it matters to the business |
|---|---|---|---|
| 1 | Renamed columns to snake_case | all | Prevents errors and lets SQL, Python and Power BI agree on names |
| 2 | Set proper data types | all | Dates must sort as dates and numbers must add as numbers, or every trend and total is wrong |
| 3 | Restored leading zeros in US ZIP codes | 438 | Keeps New England and New Jersey customers on geographic maps |
| 4 | Added date fields | all | Enables trend, seasonality and delivery-speed analysis |
| 5 | Flagged future-dated orders | 497 | Stops conclusions resting on dates that have not happened |
| 6 | Flagged repeated order and product lines | 22 | Avoids double counting without deleting real sales |
| 7 | Added a product key instead of renaming products | 343 | Keeps different products from being merged in product rankings |
| 8 | Flagged a customer with four IDs | 8 | Protects customer-level metrics |
| 9 | Added return flag and regional manager | 800 | Enables return-rate and manager views |
| 10 | Added discount and margin measures | all | Shows how much discounting costs and where money is lost |

## The decisions in detail

### 1. Renamed columns to snake_case (21 columns)

**What we did.** `Order Date` became `order_date`, `Sub-Category` became `sub_category`, and so on.

**Why it matters.** Names with spaces and slashes need special quoting in SQL and cause avoidable errors. Consistent names mean the same query or measure works in every tool. There is no effect on any number.

### 2. Set proper data types (all rows)

**What we did.** Dates became real dates, quantities became whole numbers, and sales, discount and profit became decimals.

**Why it matters.** If dates are stored as text, a date like 1/10 sorts before 1/2 and a monthly trend comes out in the wrong order. If numbers are text, they cannot be summed. Every total and trend in the project depends on this.

### 3. Restored leading zeros in US ZIP codes (438 rows, 4.3%)

**What we found.** 438 US rows had 4-digit ZIP codes. Every one is in Connecticut, Maine, Massachusetts, New Hampshire, New Jersey or Rhode Island, which are the states where ZIP codes begin with 0. Another 11 rows in those states kept their zero because the source stored them as text. Together this shows that the zero was lost, not that the codes were wrong.

**What we did.** Added the zero back, so every US ZIP has 5 digits.

**Why it matters.** ZIP codes place customers on maps and join to outside data such as demographics. A 4-digit code fails to match or lands in the wrong place, so New England and New Jersey customers would drop out of any geographic dashboard.

**What we did not do.** Canadian codes were left alone. They are only 3-character prefixes (the first part of a Canadian postal code), so they are incomplete and cannot be repaired. Location analysis should use state or province.

### 4. Added date fields (all rows)

**What we did.** Added year, quarter, month, a year-month label (for example `2024-03`), and the number of days between order and shipment.

**Why it matters.** These support the business questions on trends over time and on whether shipping speed relates to sales or profit.

### 5. Flagged future-dated orders (497 rows, 247 orders)

**What we found.** Order dates run to 2026-12-30, but the audit date was 2026-11-29. 497 rows (247 orders) are dated after it, and 550 rows have a ship date after it.

**What we did.** Kept every row and added `is_future_dated_order` and `is_future_dated_ship`.

**Why it matters.** A real company cannot have orders dated in the future, so this is evidence that the dataset is synthetic. Any statement such as sales are growing strongly in 2026 would partly rest on dates that have not happened. 2026 holds the most sales in the raw yearly totals, so how these rows are treated can change trend conclusions. The flag lets us show results both with and without them.

### 6. Flagged repeated order and product lines (22 rows)

**What we found.** 11 pairs of rows share both an Order ID and a Product ID. Classified by what the rows look like:

| Type | Pairs | Rows | Meaning |
|---|---|---|---|
| Same unit price | 7 | 14 | One product split over two lines. Looks legitimate |
| Different unit price, same name | 2 | 4 | Not a clean split; unexplained |
| Identical in every column except row_id | 2 | 4 | Possible accidental duplicates |

**What we did.** Flagged all of them. For the 2 identical pairs, the later row is also flagged `is_exact_duplicate_line`. Nothing was deleted.

**Why it matters.** If the 2 later copies were data-entry mistakes, sales are overstated by $380.49 (0.016% of total sales) and profit by $23.36. That is negligible for headline figures. We still do not delete because deletion cannot be undone and nothing proves they are mistakes. A sensitivity check in the analysis stage will confirm the result does not change.

### 7. Added a product key instead of renaming products (343 rows, 32 Product IDs)

**This changes a decision approved earlier, so it is explained in full.**

**What we found.** 32 Product IDs appear with more than one product name. The earlier plan assumed these were spelling variants and proposed using the most frequent name. The evidence shows otherwise: for every one of the 32, the names sharing an ID have clearly different prices (typically about three times apart, and more than 10% apart in all 32 cases). Examples: one ID covers both a DMI Eclipse Executive Suite bookcase and a Sauder Forest Hills library. They are different products that share an ID.

**What we did.** Left every product name exactly as in the source. Added `product_key` (the ID plus the name) and `is_ambiguous_product_id`. There are 1,894 distinct ID and name combinations, against 1,862 IDs and 1,849 names.

**Why it matters.** The affected rows are 3.4% of rows and 4.2% of sales. Ranking products by Product ID would merge distinct items, which leads to wrong decisions about which products to reprice or drop. Renaming them to the most common name would have attached the wrong name to real products. Product-level analysis should use `product_key`.

**Left as is.** 17 product names appear under more than one ID (for example, one paper product name under 8 IDs). These are plausibly different variants, so they were not merged.

### 8. Flagged a customer with four IDs (8 rows, 2 orders)

**What we found.** Orders `CA-2025-121465` and `CA-2026-130494` each have four lines under four different Customer IDs (HO-15231 to HO-15234), all with the name Harry Olson. These IDs appear nowhere else. The two orders also contain the same four products at identical amounts, placed about nine months apart, which looks like copied data.

**What we did.** Flagged with `is_customer_id_conflict`. IDs were not merged, because nothing proves they are the same person.

**Why it matters.** If it is one person, customer counts and repeat-purchase analysis would count him as four. The effect is tiny (4 of 804 customer IDs, 8 of 10,194 rows), and the flag lets us confirm that.

### 9. Added return flag and regional manager (800 rows, 296 orders)

**What we did.** Marked every line of a returned order with `is_returned`, and added the regional manager from the People sheet. Every returned order was found in Orders, and every region has a manager.

**Why it matters.** The return rate (296 of 5,111 orders, 5.8%) is a measure of service quality and a hidden cost.

**Limits.** The source does not say whether Sales and Profit already account for returns, so we did **not** subtract returned orders. Return analysis can show association only. Canadian rows share the four regions with US rows, so regional comparisons mix countries unless `country` is used to separate them.

### 10. Added discount and margin measures (all rows)

**What we did.** Added `sales_before_discount`, `discount_amount`, `row_profit_margin` and `is_loss_making`.

**Evidence behind the inference.** The source does not say whether Sales is before or after discount. We tested it. If Sales is after discount, then Sales divided by Quantity times (1 minus Discount) should give the same unit price every time a product is sold. That holds for 96.6% of the 1,575 products sold in at least 3 rows. Ignoring discount, it holds for only 8.6%. So Sales is very probably after discount.

**Why it matters.** `discount_amount` measures the revenue given away through discounts, which directly answers the question of whether discounting costs more than it earns. `is_loss_making` marks 1,901 rows (18.6%) that lose money.

**Cautions.** The pre-discount figures are inferred, not provided. Row-level margin is for exploring individual rows only: averaging it to get an overall margin would overweight small sales. Overall margin must be total profit divided by total sales.

## What cleaning did not need to fix

- **No missing values** in any column.
- **No spelling variants** in shipping mode, segment, country, region, category or sub-category. Each has only the expected values.
- **Consistent hierarchies:** each sub-category sits in one category, each state or province in one region and one country.
- **No stray spaces** in any text value, and no ship date earlier than its order date.

## Not resolved (carried forward as limitations)

- The timeline is synthetic.
- It is unknown whether Sales and Profit already account for returns.
- Product IDs shared by different products can only be handled with `product_key`.
- Canadian postal codes are partial, and Alaska and Hawaii are absent.
- This is a sample dataset, so findings demonstrate method, not facts about a real company.

## Verification

The cleaned files were re-checked through a different route (an in-memory SQL database), 26 of 26 checks passed. They confirm that row counts and totals are unchanged, that only postal codes differ from the converted source, and that every derived column and flag matches an independent SQL calculation. See [`reports/cleaning_verification.md`](../reports/cleaning_verification.md).
