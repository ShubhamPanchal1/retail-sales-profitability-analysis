# Stage 6 validation: business KPIs

Every KPI is recomputed by independent routes (plain SQL on the base tables, pandas on the cleaned CSV, the saved Stage 3 SQL results, and the Power BI model tables with the DAX logic re-implemented in pandas) and compared with `reports/kpis/*.csv`.

**Result: 156 of 156 checks passed.**

| Check | Value A | Value B | Tolerance | Result |
|---|---|---|---|---|
| Revenue: KPI vs SQL | 2,326,534.3543 | 2,326,534.3543 | 1e-06 | pass |
| Revenue: KPI vs CSV | 2,326,534.3543 | 2,326,534.3543 | 1e-06 | pass |
| Revenue: KPI vs Stage 3 Q01 (2 dp) | 2,326,534.3543 | 2,326,534.3500 | 0.005 | pass |
| Profit: KPI vs SQL | 292,296.8146 | 292,296.8146 | 1e-06 | pass |
| Profit: KPI vs CSV | 292,296.8146 | 292,296.8146 | 1e-06 | pass |
| Profit: KPI vs Stage 3 Q01 (2 dp) | 292,296.8146 | 292,296.8100 | 0.005 | pass |
| Profit margin %: KPI vs SQL ratio of totals | 12.5636 | 12.5636 | 0.001 | pass |
| Profit margin %: KPI vs Stage 3 Q01 | 12.5636 | 12.5600 | 0.005 | pass |
| Orders: KPI vs SQL | 5,111.0000 | 5,111.0000 | 1e-06 | pass |
| Orders: KPI vs CSV | 5,111.0000 | 5,111.0000 | 1e-06 | pass |
| Customers: KPI vs SQL | 804.0000 | 804.0000 | 1e-06 | pass |
| Customers: KPI vs Stage 3 Q01 | 804.0000 | 804.0000 | 1e-06 | pass |
| Average order value: KPI vs SQL sales/orders | 455.2014 | 455.2014 | 1e-06 | pass |
| Average order value: KPI vs mean of order totals | 455.2014 | 455.2014 | 1e-06 | pass |
| Units: KPI vs SQL | 38,654.0000 | 38,654.0000 | 1e-06 | pass |
| 2023 sales: KPI vs SQL | 494,040.2121 | 494,040.2121 | 1e-06 | pass |
| 2023 profit: KPI vs SQL | 51,684.2957 | 51,684.2957 | 1e-06 | pass |
| 2023 orders: KPI vs SQL | 995.0000 | 995.0000 | 1e-06 | pass |
| 2023 customers: KPI vs SQL | 605.0000 | 605.0000 | 1e-06 | pass |
| 2023 sales: KPI vs CSV | 494,040.2121 | 494,040.2121 | 1e-06 | pass |
| 2024 sales: KPI vs SQL | 472,993.0310 | 472,993.0310 | 1e-06 | pass |
| 2024 profit: KPI vs SQL | 62,020.9695 | 62,020.9695 | 1e-06 | pass |
| 2024 orders: KPI vs SQL | 1,053.0000 | 1,053.0000 | 1e-06 | pass |
| 2024 customers: KPI vs SQL | 577.0000 | 577.0000 | 1e-06 | pass |
| 2024 sales: KPI vs CSV | 472,993.0310 | 472,993.0310 | 1e-06 | pass |
| 2024 sales YoY %: KPI vs Stage 3 Q21 | -4.2602 | -4.2600 | 0.005 | pass |
| 2024 profit YoY %: KPI vs Stage 3 Q21 | 19.9996 | 20.0000 | 0.005 | pass |
| 2024 orders YoY %: KPI vs SQL | 5.8291 | 5.8291 | 0.001 | pass |
| 2025 sales: KPI vs SQL | 613,933.5800 | 613,933.5800 | 1e-06 | pass |
| 2025 profit: KPI vs SQL | 82,665.2018 | 82,665.2018 | 1e-06 | pass |
| 2025 orders: KPI vs SQL | 1,340.0000 | 1,340.0000 | 1e-06 | pass |
| 2025 customers: KPI vs SQL | 653.0000 | 653.0000 | 1e-06 | pass |
| 2025 sales: KPI vs CSV | 613,933.5800 | 613,933.5800 | 1e-06 | pass |
| 2025 sales YoY %: KPI vs Stage 3 Q21 | 29.7976 | 29.8000 | 0.005 | pass |
| 2025 profit YoY %: KPI vs Stage 3 Q21 | 33.2859 | 33.2900 | 0.005 | pass |
| 2025 orders YoY %: KPI vs SQL | 27.2555 | 27.2555 | 0.001 | pass |
| 2026 sales: KPI vs SQL | 745,567.5312 | 745,567.5312 | 1e-06 | pass |
| 2026 profit: KPI vs SQL | 95,926.3476 | 95,926.3476 | 1e-06 | pass |
| 2026 orders: KPI vs SQL | 1,723.0000 | 1,723.0000 | 1e-06 | pass |
| 2026 customers: KPI vs SQL | 704.0000 | 704.0000 | 1e-06 | pass |
| 2026 sales: KPI vs CSV | 745,567.5312 | 745,567.5312 | 1e-06 | pass |
| 2026 sales YoY %: KPI vs Stage 3 Q21 | 21.4411 | 21.4400 | 0.005 | pass |
| 2026 profit YoY %: KPI vs Stage 3 Q21 | 16.0420 | 16.0400 | 0.005 | pass |
| 2026 orders YoY %: KPI vs SQL | 28.5821 | 28.5821 | 0.001 | pass |
| 2026 future-dated lines: KPI vs SQL | 497.0000 | 497.0000 | 1e-06 | pass |
| Repeat customers: KPI vs SQL | 792.0000 | 792.0000 | 1e-06 | pass |
| Repeat purchase rate %: KPI vs CSV | 98.5075 | 98.5075 | 0.0001 | pass |
| 2023 new customers: KPI vs Stage 3 Q31 | 605.0000 | 605.0000 | 1e-06 | pass |
| 2023 returning customers: KPI vs Stage 3 Q31 | 0.0000 | 0.0000 | 1e-06 | pass |
| 2023 returning sales %: KPI vs Stage 3 Q31 | 0.0000 | 0.0000 | 0.005 | pass |
| 2024 new customers: KPI vs Stage 3 Q31 | 131.0000 | 131.0000 | 1e-06 | pass |
| 2024 returning customers: KPI vs Stage 3 Q31 | 446.0000 | 446.0000 | 1e-06 | pass |
| 2024 returning sales %: KPI vs Stage 3 Q31 | 78.3417 | 78.3400 | 0.005 | pass |
| 2024 retained customers: KPI vs CSV sets | 446.0000 | 446.0000 | 1e-06 | pass |
| 2024 retention %: KPI vs CSV sets | 73.7190 | 73.7190 | 0.0001 | pass |
| 2025 new customers: KPI vs Stage 3 Q31 | 57.0000 | 57.0000 | 1e-06 | pass |
| 2025 returning customers: KPI vs Stage 3 Q31 | 596.0000 | 596.0000 | 1e-06 | pass |
| 2025 returning sales %: KPI vs Stage 3 Q31 | 90.9719 | 90.9700 | 0.005 | pass |
| 2025 retained customers: KPI vs CSV sets | 459.0000 | 459.0000 | 1e-06 | pass |
| 2025 retention %: KPI vs CSV sets | 79.5494 | 79.5494 | 0.0001 | pass |
| 2026 new customers: KPI vs Stage 3 Q31 | 11.0000 | 11.0000 | 1e-06 | pass |
| 2026 returning customers: KPI vs Stage 3 Q31 | 693.0000 | 693.0000 | 1e-06 | pass |
| 2026 returning sales %: KPI vs Stage 3 Q31 | 98.9925 | 98.9900 | 0.005 | pass |
| 2026 retained customers: KPI vs CSV sets | 573.0000 | 573.0000 | 1e-06 | pass |
| 2026 retention %: KPI vs CSV sets | 87.7489 | 87.7489 | 0.0001 | pass |
| Returned orders: KPI vs SQL | 296.0000 | 296.0000 | 1e-06 | pass |
| Return rate %: KPI vs SQL | 5.7914 | 5.7914 | 0.0001 | pass |
| Sales in returned orders: KPI vs Stage 3 Q19 | 180,504.2779 | 180,504.2800 | 0.005 | pass |
| Return rate % Technology: KPI vs Stage 3 Q13 | 7.8846 | 7.8800 | 0.005 | pass |
| Return rate % Furniture: KPI vs Stage 3 Q13 | 7.4766 | 7.4800 | 0.005 | pass |
| Return rate % Office Supplies: KPI vs Stage 3 Q13 | 6.1385 | 6.1400 | 0.005 | pass |
| Band No discount sales: KPI vs Stage 3 Q11 | 1,105,323.7900 | 1,105,323.7900 | 0.005 | pass |
| Band No discount margin %: KPI vs Stage 3 Q11 | 29.5586 | 29.5600 | 0.005 | pass |
| Band No discount loss-making lines %: KPI vs Stage 3 Q11 | 0.0000 | 0.0000 | 0.005 | pass |
| Band 1-20% sales: KPI vs Stage 3 Q11 | 856,450.4145 | 856,450.4100 | 0.005 | pass |
| Band 1-20% margin %: KPI vs Stage 3 Q11 | 11.8628 | 11.8600 | 0.005 | pass |
| Band 1-20% loss-making lines %: KPI vs Stage 3 Q11 | 13.7779 | 13.7800 | 0.005 | pass |
| Band 21-40% sales: KPI vs Stage 3 Q11 | 235,465.2838 | 235,465.2800 | 0.005 | pass |
| Band 21-40% margin %: KPI vs Stage 3 Q11 | -15.2850 | -15.2900 | 0.005 | pass |
| Band 21-40% loss-making lines %: KPI vs Stage 3 Q11 | 90.3017 | 90.3000 | 0.005 | pass |
| Band Over 40% sales: KPI vs Stage 3 Q11 | 129,294.8660 | 129,294.8700 | 0.005 | pass |
| Band Over 40% margin %: KPI vs Stage 3 Q11 | -77.3656 | -77.3700 | 0.005 | pass |
| Band Over 40% loss-making lines %: KPI vs Stage 3 Q11 | 100.0000 | 100.0000 | 0.005 | pass |
| Average discount % (list-weighted): KPI vs SQL | 19.7040 | 19.7040 | 0.0001 | pass |
| Total losses on loss-making lines: KPI vs Stage 3 Q08 | -157,038.9302 | -157,038.9300 | 0.005 | pass |
| Losses on discounts of 30%+: KPI vs Stage 3 Q34 | -139,159.8727 | -139,159.8700 | 0.005 | pass |
| Category Technology profit: KPI vs Stage 3 Q02 | 146,543.3756 | 146,543.3800 | 0.005 | pass |
| Category Technology margin %: KPI vs Stage 3 Q02 | 17.4479 | 17.4500 | 0.005 | pass |
| Category Office Supplies profit: KPI vs Stage 3 Q02 | 126,023.4434 | 126,023.4400 | 0.005 | pass |
| Category Office Supplies margin %: KPI vs Stage 3 Q02 | 17.2188 | 17.2200 | 0.005 | pass |
| Category Furniture profit: KPI vs Stage 3 Q02 | 19,729.9956 | 19,730.0000 | 0.005 | pass |
| Category Furniture margin %: KPI vs Stage 3 Q02 | 2.6141 | 2.6100 | 0.005 | pass |
| Sub-category Copiers profit: KPI vs Stage 3 Q24 | 56,093.9365 | 56,093.9400 | 0.005 | pass |
| Sub-category Phones profit: KPI vs Stage 3 Q24 | 45,050.8265 | 45,050.8300 | 0.005 | pass |
| Sub-category Accessories profit: KPI vs Stage 3 Q24 | 41,936.6357 | 41,936.6400 | 0.005 | pass |
| Sub-category Paper profit: KPI vs Stage 3 Q24 | 34,511.5070 | 34,511.5100 | 0.005 | pass |
| Sub-category Binders profit: KPI vs Stage 3 Q24 | 31,426.1003 | 31,426.1000 | 0.005 | pass |
| Sub-category Chairs profit: KPI vs Stage 3 Q24 | 27,223.5323 | 27,223.5300 | 0.005 | pass |
| Sub-category Storage profit: KPI vs Stage 3 Q24 | 21,285.1115 | 21,285.1100 | 0.005 | pass |
| Sub-category Appliances profit: KPI vs Stage 3 Q24 | 18,329.4844 | 18,329.4800 | 0.005 | pass |
| Sub-category Furnishings profit: KPI vs Stage 3 Q24 | 13,891.7430 | 13,891.7400 | 0.005 | pass |
| Sub-category Envelopes profit: KPI vs Stage 3 Q24 | 6,988.0247 | 6,988.0200 | 0.005 | pass |
| Sub-category Art profit: KPI vs Stage 3 Q24 | 6,653.1962 | 6,653.2000 | 0.005 | pass |
| Sub-category Labels profit: KPI vs Stage 3 Q24 | 5,572.7780 | 5,572.7800 | 0.005 | pass |
| Sub-category Machines profit: KPI vs Stage 3 Q24 | 3,461.9769 | 3,461.9800 | 0.005 | pass |
| Sub-category Fasteners profit: KPI vs Stage 3 Q24 | 2,428.6358 | 2,428.6400 | 0.005 | pass |
| Sub-category Supplies profit: KPI vs Stage 3 Q24 | -1,171.3945 | -1,171.3900 | 0.005 | pass |
| Sub-category Bookcases profit: KPI vs Stage 3 Q24 | -3,632.0736 | -3,632.0700 | 0.005 | pass |
| Sub-category Tables profit: KPI vs Stage 3 Q24 | -17,753.2061 | -17,753.2100 | 0.005 | pass |
| Products for 80% of sales: KPI vs Stage 3 Q26 class A | 427.0000 | 427.0000 | 1e-06 | pass |
| Region West sales: KPI vs Stage 3 Q03 | 739,813.6085 | 739,813.6100 | 0.005 | pass |
| Region West margin %: KPI vs Stage 3 Q03 | 14.9766 | 14.9800 | 0.005 | pass |
| Region West orders: KPI vs Stage 3 Q03 | 1,635.0000 | 1,635.0000 | 1e-06 | pass |
| Region East sales: KPI vs Stage 3 Q03 | 691,828.1680 | 691,828.1700 | 0.005 | pass |
| Region East margin %: KPI vs Stage 3 Q03 | 13.7149 | 13.7100 | 0.005 | pass |
| Region East orders: KPI vs Stage 3 Q03 | 1,475.0000 | 1,475.0000 | 1e-06 | pass |
| Region Central sales: KPI vs Stage 3 Q03 | 503,170.6728 | 503,170.6700 | 0.005 | pass |
| Region Central margin %: KPI vs Stage 3 Q03 | 7.9228 | 7.9200 | 0.005 | pass |
| Region Central orders: KPI vs Stage 3 Q03 | 1,179.0000 | 1,179.0000 | 1e-06 | pass |
| Region South sales: KPI vs Stage 3 Q03 | 391,721.9050 | 391,721.9100 | 0.005 | pass |
| Region South margin %: KPI vs Stage 3 Q03 | 11.9343 | 11.9300 | 0.005 | pass |
| Region South orders: KPI vs Stage 3 Q03 | 822.0000 | 822.0000 | 1e-06 | pass |
| Segment Consumer sales: KPI vs Stage 3 Q04 | 1,170,659.7870 | 1,170,659.7900 | 0.005 | pass |
| Segment Corporate sales: KPI vs Stage 3 Q04 | 715,806.1348 | 715,806.1300 | 0.005 | pass |
| Segment Home Office sales: KPI vs Stage 3 Q04 | 440,068.4325 | 440,068.4300 | 0.005 | pass |
| MODEL: every fact row survives the five many-to-one joins | 10,194.0000 | 10,194.0000 | 1e-06 | pass |
| MODEL: [Total Sales] = KPI revenue | 2,326,534.3543 | 2,326,534.3543 | 1e-06 | pass |
| MODEL: [Total Profit] = KPI profit | 292,296.8146 | 292,296.8146 | 1e-06 | pass |
| MODEL: [Profit Margin %] = KPI margin | 12.5636 | 12.5636 | 0.0001 | pass |
| MODEL: [Total Orders] = KPI orders | 5,111.0000 | 5,111.0000 | 1e-06 | pass |
| MODEL: [Total Customers] = KPI customers | 804.0000 | 804.0000 | 1e-06 | pass |
| MODEL: [Return Rate %] = KPI | 5.7914 | 5.7914 | 0.0001 | pass |
| MODEL: [Average Discount %] = KPI | 19.7040 | 19.7040 | 0.0001 | pass |
| MODEL: 2023 [Total Sales] = KPI | 494,040.2121 | 494,040.2121 | 1e-06 | pass |
| MODEL: 2023 [New Customers] = KPI | 605.0000 | 605.0000 | 1e-06 | pass |
| MODEL: 2024 [Total Sales] = KPI | 472,993.0310 | 472,993.0310 | 1e-06 | pass |
| MODEL: 2024 [Sales YoY %] = KPI | -4.2602 | -4.2602 | 0.001 | pass |
| MODEL: 2024 [AOV YoY %] = KPI | -9.5336 | -9.5336 | 0.001 | pass |
| MODEL: 2024 [Margin Change (pts)] = KPI | 2.6509 | 2.6509 | 0.001 | pass |
| MODEL: 2024 [Customer Retention %] = KPI | 73.7190 | 73.7190 | 0.0001 | pass |
| MODEL: 2024 [New Customers] = KPI | 131.0000 | 131.0000 | 1e-06 | pass |
| MODEL: 2025 [Total Sales] = KPI | 613,933.5800 | 613,933.5800 | 1e-06 | pass |
| MODEL: 2025 [Sales YoY %] = KPI | 29.7976 | 29.7976 | 0.001 | pass |
| MODEL: 2025 [AOV YoY %] = KPI | 1.9977 | 1.9977 | 0.001 | pass |
| MODEL: 2025 [Margin Change (pts)] = KPI | 0.3524 | 0.3524 | 0.001 | pass |
| MODEL: 2025 [Customer Retention %] = KPI | 79.5494 | 79.5494 | 0.0001 | pass |
| MODEL: 2025 [New Customers] = KPI | 57.0000 | 57.0000 | 1e-06 | pass |
| MODEL: 2026 [Total Sales] = KPI | 745,567.5312 | 745,567.5312 | 1e-06 | pass |
| MODEL: 2026 [Sales YoY %] = KPI | 21.4411 | 21.4411 | 0.001 | pass |
| MODEL: 2026 [AOV YoY %] = KPI | -5.5537 | -5.5537 | 0.001 | pass |
| MODEL: 2026 [Margin Change (pts)] = KPI | -0.5986 | -0.5986 | 0.001 | pass |
| MODEL: 2026 [Customer Retention %] = KPI | 87.7489 | 87.7489 | 0.0001 | pass |
| MODEL: 2026 [New Customers] = KPI | 11.0000 | 11.0000 | 1e-06 | pass |
| MODEL: [Future-Dated Sales %] overall | 3.9467 | 3.9467 | 0.001 | pass |
| MODEL: [Future-Dated Sales %] in 2026 | 12.3155 | 12.3155 | 0.001 | pass |
| MODEL: [Repeat Customers] = KPI | 792.0000 | 792.0000 | 1e-06 | pass |

## Expected values for the Power BI dashboard

Use these to confirm your measures. If a card or table in Power BI disagrees, the measure or a relationship is wrong.

### Headline cards (no filters)

| Measure | Expected |
|---|---|
| Total Sales | 2,326,534.35 |
| Total Profit | 292,296.81 |
| Profit Margin % | 12.56% |
| Total Orders | 5,111 |
| Total Customers | 804 |
| Average Order Value | 455.20 |
| Units Sold | 38,654 |
| Order Lines | 10,194 |
| Return Rate % | 5.79% (296 of 5,111 orders) |
| Returned Sales Share % | 7.76% |
| Average Discount % | 19.70% |
| Future-Dated Sales % | 3.95% (12.3% when Year = 2026) |
| Repeat Purchase Rate | 98.51% (792 of 804 customers) |

### By year (dim_date[year] on rows)

| Year | Sales | Profit | Margin % | Orders | Customers | AOV | Sales YoY % | Profit YoY % | AOV YoY % | Margin change (pts) | New customers | Retention % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2023 | 494,040 | 51,684 | 10.46% | 995 | 605 | 496.52 | blank | blank | blank | blank | 605 | blank |
| 2024 | 472,993 | 62,021 | 13.11% | 1,053 | 577 | 449.19 | -4.26% | 20.00% | -9.53% | +2.65 | 131 | 73.7% |
| 2025 | 613,934 | 82,665 | 13.46% | 1,340 | 653 | 458.16 | 29.80% | 33.29% | 2.00% | +0.35 | 57 | 79.5% |
| 2026 | 745,568 | 95,926 | 12.87% | 1,723 | 704 | 432.71 | 21.44% | 16.04% | -5.55% | -0.60 | 11 | 87.7% |

### By discount band

| Band | Sales | Profit | Margin % | Loss-making lines % |
|---|---|---|---|---|
| No discount | 1,105,324 | 326,719 | 29.56% | 0.0% |
| 1-20% | 856,450 | 101,599 | 11.86% | 13.8% |
| 21-40% | 235,465 | -35,991 | -15.29% | 90.3% |
| Over 40% | 129,295 | -100,030 | -77.37% | 100.0% |

### By category

| Category | Sales | Profit | Margin % | Share of profit |
|---|---|---|---|---|
| Technology | 839,893 | 146,543 | 17.45% | 50.1% |
| Office Supplies | 731,893 | 126,023 | 17.22% | 43.1% |
| Furniture | 754,748 | 19,730 | 2.61% | 6.8% |

### By region

| Region | Sales | Profit | Margin % | Orders | Avg discount % | Return rate % |
|---|---|---|---|---|---|---|
| West | 739,814 | 110,799 | 14.98% | 1,635 | 10.9% | 11.6% |
| East | 691,828 | 94,883 | 13.71% | 1,475 | 14.3% | 3.0% |
| Central | 503,171 | 39,865 | 7.92% | 1,179 | 24.1% | 3.3% |
| South | 391,722 | 46,749 | 11.93% | 822 | 14.7% | 2.9% |

## Scope and limits

- The DAX measures themselves were **not executed** (no Power BI Desktop in the build environment). The MODEL checks re-implement their logic in pandas on the same tables, so they prove the model can produce these numbers, not that a typed formula has no typo.
- Ratios are stored in the KPI files to 4 decimal places, so percentage checks use a tolerance of 0.0001 points.
- Retention, repeat rate and new-customer counts depend on how a customer is identified (`customer_id`). Two orders carry conflicting customer IDs (see `docs/03_data_cleaning_decisions.md`); they are kept as recorded.
- 2026 includes 497 lines dated after the 2026-11-29 audit date; the timeline is synthetic, so year-over-year growth is a property of this dataset and not evidence about a real business.
- Return rate is order-level; sales and profit are not netted for returns because the source does not say whether they already are.
