# Stage 4 validation: Python (pandas) versus SQL

Python recomputes each figure from `data/processed/orders_clean.csv`; SQL values are the saved Stage 3 outputs in `reports/query_results/`. A check passes when the values agree within half a unit of the SQL rounding (counts must match exactly).

**Result: 114 of 114 checks passed.**

| Check | SQL query | Python | SQL | Result |
|---|---|---|---|---|
| order lines | Q01 | 10,194 | 10,194 | pass |
| orders | Q01 | 5,111 | 5,111 | pass |
| customers | Q01 | 804 | 804 | pass |
| products (product_key) | Q01 | 1,894 | 1,894 | pass |
| units sold | Q01 | 38,654 | 38,654 | pass |
| total sales | Q01 | 2,326,534.35 | 2,326,534.35 | pass |
| total profit | Q01 | 292,296.81 | 292,296.81 | pass |
| margin % | Q01 | 12.56 | 12.56 | pass |
| category Technology: sales | Q02 | 839,893.28 | 839,893.28 | pass |
| category Technology: profit | Q02 | 146,543.38 | 146,543.38 | pass |
| category Technology: margin % | Q02 | 17.45 | 17.45 | pass |
| category Office Supplies: sales | Q02 | 731,893.31 | 731,893.31 | pass |
| category Office Supplies: profit | Q02 | 126,023.44 | 126,023.44 | pass |
| category Office Supplies: margin % | Q02 | 17.22 | 17.22 | pass |
| category Furniture: sales | Q02 | 754,747.76 | 754,747.76 | pass |
| category Furniture: profit | Q02 | 19,730.00 | 19,730.00 | pass |
| category Furniture: margin % | Q02 | 2.6141 | 2.6100 | pass |
| region West: sales | Q03 | 739,813.61 | 739,813.61 | pass |
| region West: profit | Q03 | 110,798.82 | 110,798.82 | pass |
| region West: margin % | Q03 | 14.98 | 14.98 | pass |
| region East: sales | Q03 | 691,828.17 | 691,828.17 | pass |
| region East: profit | Q03 | 94,883.26 | 94,883.26 | pass |
| region East: margin % | Q03 | 13.71 | 13.71 | pass |
| region South: sales | Q03 | 391,721.90 | 391,721.91 | pass |
| region South: profit | Q03 | 46,749.43 | 46,749.43 | pass |
| region South: margin % | Q03 | 11.93 | 11.93 | pass |
| region Central: sales | Q03 | 503,170.67 | 503,170.67 | pass |
| region Central: profit | Q03 | 39,865.31 | 39,865.31 | pass |
| region Central: margin % | Q03 | 7.92 | 7.92 | pass |
| segment Consumer: sales | Q04 | 1,170,659.79 | 1,170,659.79 | pass |
| segment Consumer: profit | Q04 | 136,371.45 | 136,371.45 | pass |
| segment Consumer: margin % | Q04 | 11.65 | 11.65 | pass |
| segment Corporate: sales | Q04 | 715,806.13 | 715,806.13 | pass |
| segment Corporate: profit | Q04 | 94,249.64 | 94,249.64 | pass |
| segment Corporate: margin % | Q04 | 13.17 | 13.17 | pass |
| segment Home Office: sales | Q04 | 440,068.43 | 440,068.43 | pass |
| segment Home Office: profit | Q04 | 61,675.73 | 61,675.73 | pass |
| segment Home Office: margin % | Q04 | 14.02 | 14.02 | pass |
| 2023: sales | Q09 | 494,040.21 | 494,040.21 | pass |
| 2023: profit | Q09 | 51,684.30 | 51,684.30 | pass |
| 2023: orders | Q09 | 995 | 995.00 | pass |
| 2023: future-dated lines | Q09 | 0 | 0.00 | pass |
| 2024: sales | Q09 | 472,993.03 | 472,993.03 | pass |
| 2024: profit | Q09 | 62,020.97 | 62,020.97 | pass |
| 2024: orders | Q09 | 1,053 | 1,053.00 | pass |
| 2024: future-dated lines | Q09 | 0 | 0.00 | pass |
| 2025: sales | Q09 | 613,933.58 | 613,933.58 | pass |
| 2025: profit | Q09 | 82,665.20 | 82,665.20 | pass |
| 2025: orders | Q09 | 1,340 | 1,340.00 | pass |
| 2025: future-dated lines | Q09 | 0 | 0.00 | pass |
| 2026: sales | Q09 | 745,567.53 | 745,567.53 | pass |
| 2026: profit | Q09 | 95,926.35 | 95,926.35 | pass |
| 2026: orders | Q09 | 1,723 | 1,723.00 | pass |
| 2026: future-dated lines | Q09 | 497 | 497.00 | pass |
| 1. No discount: lines | Q11 | 4,925 | 4,925 | pass |
| 1. No discount: margin % | Q11 | 29.56 | 29.56 | pass |
| 1. No discount: loss-making lines % | Q11 | 0.00 | 0.00 | pass |
| 2. Up to 20%: lines | Q11 | 3,854 | 3,854 | pass |
| 2. Up to 20%: margin % | Q11 | 11.86 | 11.86 | pass |
| 2. Up to 20%: loss-making lines % | Q11 | 13.78 | 13.78 | pass |
| 3. 21% to 40%: lines | Q11 | 464 | 464 | pass |
| 3. 21% to 40%: margin % | Q11 | -15.29 | -15.29 | pass |
| 3. 21% to 40%: loss-making lines % | Q11 | 90.30 | 90.30 | pass |
| 4. Over 40%: lines | Q11 | 951 | 951 | pass |
| 4. Over 40%: margin % | Q11 | -77.37 | -77.37 | pass |
| 4. Over 40%: loss-making lines % | Q11 | 100.00 | 100.00 | pass |
| Technology: orders with category | Q13 | 1,560 | 1,560 | pass |
| Technology: returned orders | Q13 | 123 | 123 | pass |
| Furniture: orders with category | Q13 | 1,819 | 1,819 | pass |
| Furniture: returned orders | Q13 | 136 | 136 | pass |
| Office Supplies: orders with category | Q13 | 3,812 | 3,812 | pass |
| Office Supplies: returned orders | Q13 | 234 | 234 | pass |
| customers above average | Q15 | 299 | 299.00 | pass |
| their share of sales % | Q15 | 69.25 | 69.25 | pass |
| states/provinces with negative profit | Q16 | 12 | 12 | pass |
| months in series | Q20 | 48 | 48 | pass |
| max abs monthly sales difference | Q20 | 0.0050 | 0 | pass |
| final cumulative sales | Q20 | 2,326,534.35 | 2,326,534.35 | pass |
| 2024: sales YoY % | Q21 | -4.2602 | -4.2600 | pass |
| 2025: sales YoY % | Q21 | 29.80 | 29.80 | pass |
| 2026: sales YoY % | Q21 | 21.44 | 21.44 | pass |
| sub-categories ranked | Q24 | 17 | 17 | pass |
| max abs sub-category profit difference | Q24 | 0.0047 | 0 | pass |
| class A products | Q26 | 427 | 427 | pass |
| class A share of sales % | Q26 | 80.03 | 80.03 | pass |
| quintile 1: customers | Q27 | 161 | 161.00 | pass |
| quintile 1: profit | Q27 | 238,072.36 | 238,072.36 | pass |
| quintile 2: customers | Q27 | 161 | 161.00 | pass |
| quintile 2: profit | Q27 | 76,815.18 | 76,815.18 | pass |
| quintile 3: customers | Q27 | 161 | 161.00 | pass |
| quintile 3: profit | Q27 | 36,809.41 | 36,809.41 | pass |
| quintile 4: customers | Q27 | 161 | 161.00 | pass |
| quintile 4: profit | Q27 | 12,144.85 | 12,144.85 | pass |
| quintile 5: customers | Q27 | 160 | 160.00 | pass |
| quintile 5: profit | Q27 | -71,544.98 | -71,544.98 | pass |
| Furniture: corr(discount, margin) | Q30 | -0.8888 | -0.8888 | pass |
| Furniture: corr(discount, profit) | Q30 | -0.4782 | -0.4782 | pass |
| Office Supplies: corr(discount, margin) | Q30 | -0.8773 | -0.8773 | pass |
| Office Supplies: corr(discount, profit) | Q30 | -0.2083 | -0.2083 | pass |
| Technology: corr(discount, margin) | Q30 | -0.7552 | -0.7552 | pass |
| Technology: corr(discount, profit) | Q30 | -0.2678 | -0.2678 | pass |
| All categories: corr(discount, margin) | Q30 | -0.8648 | -0.8648 | pass |
| All categories: corr(discount, profit) | Q30 | -0.2189 | -0.2189 | pass |
| 2023: active customers | Q31 | 605 | 605.00 | pass |
| 2023: new customers | Q31 | 605 | 605.00 | pass |
| 2024: active customers | Q31 | 577 | 577.00 | pass |
| 2024: new customers | Q31 | 131 | 131.00 | pass |
| 2025: active customers | Q31 | 653 | 653.00 | pass |
| 2025: new customers | Q31 | 57 | 57.00 | pass |
| 2026: active customers | Q31 | 704 | 704.00 | pass |
| 2026: new customers | Q31 | 11 | 11.00 | pass |
| total losses | Q34 | -157,038.93 | -157,038.93 | pass |
| losses on discounts >= 30% | Q34 | -139,159.87 | -139,159.87 | pass |
| share of losses from >= 30% discounts % | Q34 | 88.61 | 88.61 | pass |

## Scope and limits

- Not independently re-implemented in Python: the RFM segmentation (Q28), the window-function moving average and running total (Q20, beyond the final cumulative figure), and the per-product loss ranking (Q29). These were validated in Stage 3 against a separate pandas implementation (`reports/sql_validation.md`).
- The Python and SQL checks read the same cleaned file, so this check confirms the *calculations* agree; it does not re-test the cleaning (see `reports/cleaning_verification.md`).
- Statistical tests in the notebooks (Spearman, Kruskal-Wallis, bootstrap) have no SQL counterpart; SQLite lacks those functions.
