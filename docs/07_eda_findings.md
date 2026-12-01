# Stage 4: Exploratory Data Analysis

Python EDA on the 10,194 cleaned order lines. Three executed notebooks hold the code and outputs; this page summarises the validated findings. Every figure was recomputed in pandas and compared with the SQL results ([114 of 114 checks pass](../reports/eda_validation.md)).

| Notebook | Questions answered |
|---|---|
| [01 Distributions and outliers](../notebooks/01_distributions_and_outliers.ipynb) | How skewed are sales and profit? Are extreme lines errors? How is discount applied? |
| [02 Trends, customers, products, regions](../notebooks/02_trends_customers_products_regions.ipynb) | Growth, seasonality, category and region performance, concentration, repeat buying |
| [03 Discount, profitability, correlation](../notebooks/03_discount_profitability_correlation.ipynb) | Where does discounting stop paying? Does it lift volume? Is it product mix? |

**Reproduce:** `python src/clean_data.py`, then `python src/build_notebooks.py`, then `python src/validate_eda_vs_sql.py`. The notebooks also run in Jupyter. Raw and cleaned data are not in the repository (redistribution licence unverified); see [`data/README.md`](../data/README.md).

## Headline findings

1. **Discounts above 20% destroy profit, and deeper discounts do not come with larger lines.** Margin is 29.6% with no discount, 11.9% up to 20%, -15.3% at 21-40% and -77.4% above 40%. Units per line (basket depth on lines that exist, not overall demand) are flat across discount bands (Spearman -0.001). Much of the margin fall is arithmetic: cost stays a near-fixed share of list price, so a deeper discount lowers margin by construction (Stage 5, section 3b). Lines discounted 30% or more are 13.9% of lines and 15.7% of sales but hold 88.6% of all losses.
   ![Margin by discount level](../reports/figures/10_margin_by_discount.svg)
2. **Furniture is the structural weakness.** Margin is 2.6% against 17.2% (Office Supplies) and 17.5% (Technology). Tables (-8.5%), Bookcases (-3.1%) and Supplies (-2.5%) lose money overall.
   ![Profit by sub-category](../reports/figures/05_subcategory_profit.svg)
3. **The discount effect is not a product-mix artefact.** Margin falls at every step up in discount inside each category, and a sub-category fixed-effects regression gives about -20 margin points per +10 points of discount (95% line-level bootstrap CI -20.7 to -19.8; Stage 5 repeats this with order-clustered errors, -20.8 to -19.8).
   ![Category by discount band](../reports/figures/12_category_discount_margin.svg)
4. **Profit is far more concentrated than sales.** 22.5% of products give 80% of sales, but 49% of customers are needed for 80%. The best 20% of customers hold 81.4% of net profit; 159 customers (19.8%) lose 71,545 in total.
5. **Growth comes from existing customers.** Median customer orders 6 times; new customers per year fell 605, 131, 57, 11. Sales have a strong Sep/Nov/Dec peak (about 43% of an average year).
6. **Central's weakness is a Furniture problem**, not a regional one: Central Furniture margin is -1.7% while Central Technology earns 19.8%.
7. **Segments are not reliably different.** Order value does not differ by segment (Kruskal-Wallis p = 0.585) and the 95% intervals for segment margin overlap heavily.

## Method notes

- Margin is always total profit / total sales. Averages of row margins are not used.
- Outliers are flagged with Tukey's rule and interpreted, not removed; they are valid heavily discounted lines.
- Heavy tails make Pearson unreliable, so Spearman is reported beside it. Group comparisons use Kruskal-Wallis; uncertainty uses bootstrap intervals with fixed seeds.
- 12 charts were kept; each answers one stated business question.

## Limitations

- **Association, not causation.** Discounts were set by people, not randomly assigned, and the data has no non-purchases or cost data, so what profit would have been at another discount cannot be computed.
- **Synthetic timeline.** Dates run to 2026-12-30 (497 lines are after the audit date), so trend and seasonality findings describe the file, not a real company.
- **Sales net of discount** is inferred from price constancy, not documented by the source.
- **Thin cells.** Office Supplies has 2 lines at 21-40% discount and Technology 35 above 40%; those cells are not interpreted.
- Returns are order-level and not netted from sales or profit.
- The Python and SQL checks read the same cleaned file, so they confirm calculations, not cleaning (see the cleaning verification report).
