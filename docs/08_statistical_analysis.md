# Stage 5: Statistical analysis

Notebook: [`notebooks/04_statistical_analysis.ipynb`](../notebooks/04_statistical_analysis.ipynb) ·
Code: [`src/stats_utils.py`](../src/stats_utils.py) · Validation: [`reports/stats_validation.md`](../reports/stats_validation.md) (40 checks)

Stage 4 described the data. This stage asks how much of what we saw could be chance, how large each effect is in business terms, and **how much of it is simply arithmetic**. Methods are used only where they answer a decision question.

> **Read this first.** (1) The data is observational: discounts were chosen by people, so nothing here shows what profit would have been at a different discount. (2) The discount-to-margin relationship is **largely mechanical** (section 3). It is real accounting, not a behavioural discovery. (3) **Units per line is not customer demand** (section 2).

## Design decisions

| Decision | Reason |
|---|---|
| Resample **orders**, not lines, in every bootstrap and use order-clustered standard errors | Lines in one order share a customer, date and often a discount policy (1.99 lines per order on average; 5,111 clusters). |
| Rank-based tests for line margin | Line margin is strongly skewed (skewness -2.9, excess kurtosis 10.2); ANOVA assumptions do not hold. |
| Effect sizes and intervals first, p-values second | With 10,194 lines nearly any difference has p < 0.001. The decision question is "how big?". |
| Robust standard errors in regression | Residual variance is not constant (Breusch-Pagan LM = 3,298, p < 0.001). |
| Bonferroni-adjusted intervals for group comparisons | Several comparisons per dimension; adjusting keeps the family-wise false-alarm rate at 5%. |
| Aggregate margin (sum profit / sum sales) as the business statistic | Same definition as every other stage. Line-level regressions are labelled as such. |

## Results

### 1. Margin differs sharply by discount band

| Discount band | Margin % | 95% interval (order-clustered bootstrap) |
|---|---|---|
| 0% | 29.56 | 28.22 to 30.89 |
| 1-20% | 11.86 | 10.65 to 13.14 |
| 21-40% | -15.29 | -17.96 to -12.31 |
| >40% | -77.37 | -101.57 to -54.77 |

- Kruskal-Wallis on line margin: H = 4,798, p < 0.001, **epsilon-squared = 0.47** (a very large effect). All six pairwise comparisons remain significant after Holm correction (rank-biserial 0.51 to 1.00).
- Margin gap, no discount minus over 20%: **66.8 points (95% CI 60.4 to 73.8)**. Resampling lines instead of orders gives 60.7 to 73.5, so clustering changes this interval by only about 4%.

![Margin by band](../reports/figures/14_margin_by_band_intervals.svg)

**Business reading.** Lines sold with no discount earn about 30% margin; above a 20% discount they lose money on average. The gap is far larger than sampling noise.

### 2. Do discounted lines carry more units per line?

**What this does and does not measure.** *Units per line* is the quantity on one product line of an order: basket depth for a purchase that already happened. It is **not overall customer demand**. Demand also includes whether a customer orders at all, how many orders they place, how many new customers a promotion attracts and whether they return. The data contains completed purchases only (no non-purchases, no counterfactual without the discount), so none of that is observable.

With sub-category fixed effects and order-clustered errors, **+10 points of discount goes with -0.005 units per line (95% CI -0.029 to +0.019)** against a mean of 3.79; even the upper bound is about 0.5% of average units per line. Spearman rho = -0.001 (p = 0.898).

*Conclusion, narrowly:* there is no sign that a deeper discount makes customers buy more of the same product on a line. This neither supports nor refutes the claim that discounts win extra orders or customers.

### 3. The discount-margin relationship and its assumptions

Model: line margin (points) = intercept + b x discount + sub-category effect.

| Specification | Change per +10 pts discount | 95% CI (cluster-robust) | R² |
|---|---|---|---|
| Discount only | -19.5 | -20.0 to -19.0 | 0.748 |
| Discount + sub-category | **-20.3** | -20.8 to -19.8 | 0.812 |

**Does the regression account for lines clustered in orders? Yes.** The reported standard errors are cluster-robust (CR1) with 5,111 orders as clusters. As a check, the same slope was re-estimated by resampling whole orders:

| Method | SE of slope (per 100 pts) | 95% CI per +10 pts |
|---|---|---|
| Classical (independence, equal variance) | 1.12 | -20.50 to -20.07 |
| HC3 (robust to unequal variance only) | 2.33 | -20.74 to -19.83 |
| **Cluster-robust by order (used)** | **2.53** | **-20.78 to -19.79** |
| Bootstrap, resampling orders | 2.42 | -20.76 to -19.81 |
| Bootstrap, resampling lines (Stage 4) | 2.27 | -20.73 to -19.84 |

The analytic clustered SE is about 4% more conservative than the order bootstrap, and clustering adds about 7% over a line bootstrap. The large correction is for unequal variance (classical SE is under half the robust ones), not for clustering. The Stage 4 interval (line bootstrap) is therefore almost identical, but it ignored clustering and is superseded by the figures above.

| Assumption | Check | Finding |
|---|---|---|
| Constant variance | Breusch-Pagan, residual plot | Violated (p < 0.001). Robust errors used. |
| Normal residuals | Q-Q plot, skew, kurtosis | Skewed (-1.51), heavy tails (kurtosis 6.4). Acceptable at this n because inference uses robust SEs. |
| Independence | Cluster-robust vs bootstrap (above) | Modest within-order dependence, handled by clustering. |
| Linearity | Compare with a free effect per discount level | **Only a rough fit.** Adjusted R² rises from 0.81 to 0.94 with a free effect per level. The curve steepens at high discounts (explained below). |
| Influential lines | Leverage | Maximum 0.0145; no single line drives the slope. |

![Diagnostics](../reports/figures/15_regression_diagnostics.svg)

**Business reading.** Margin falls steadily as discount rises and drops fastest at 80%, so one straight-line slope is only a rough summary. Line outcomes vary a lot at every fitted value, so intervals use robust standard errors.

### 3b. Is the relationship partly mechanical? Yes, largely

The variables are not independent measurements. In this dataset:

- `sales` = list price x (1 - discount) (verified: maximum deviation 0.00003, rounding only);
- `profit` = `sales` - cost, so the implied cost = `sales` - `profit` (**cost is not observed**, only implied);
- therefore margin = 1 - cost / (list price x (1 - discount)).

If cost stays a fixed share *c* of list price, margin = 1 - c / (1 - discount) **by construction**. A deeper discount shrinks the denominator and margin falls, with no behavioural effect needed, and it falls faster at high discounts (which is why the straight line fits poorly at 80%).

**Test of the assumption.** Within each sub-category the implied cost as a share of list price barely changes across discount bands (median deviation from the undiscounted ratio 0.008, 90th percentile 0.022, maximum 0.112, cells with at least 30 lines). A prediction built **only from undiscounted lines** (cost ratio per sub-category, then margin = 1 - c / (1 - discount)) reproduces the observed band margins to within 1.3 points and the line-level margin with **R² = 0.948** (versus 0.812 for the fitted linear regression).

| Band | Observed margin % | Arithmetic prediction % |
|---|---|---|
| 0% | 29.56 | 29.56 |
| 1-20% | 11.86 | 12.69 |
| 21-40% | -15.29 | -14.94 |
| >40% | -77.37 | -76.13 |

**What this means.**
- The strong discount-margin correlation (and the regression's R²) mostly measures how well an accounting identity holds. It should not be presented as a statistical discovery or as evidence of a behavioural effect.
- It is still useful: because cost does not fall when a discount is given, every discount point comes straight out of margin. The **break-even discount** (discount at which margin is zero, 1 minus the cost share) differs sharply by sub-category: Supplies 5.5%, Storage 16.2%, Tables 18.6%, Bookcases 19.0%, versus about 48% for Binders, Paper and Labels. 94.3% of lines agree with the rule "makes a loss if and only if the discount exceeds break-even".
- Break-even estimates for Copiers and Machines rest on fewer than 30 undiscounted lines and are only indicative.
- What is **not** mechanical, and cannot be answered with this data, is whether deeper discounts bring extra orders, customers or repeat business (section 2).

![Arithmetic and break-even](../reports/figures/17_discount_arithmetic_breakeven.svg)

**Business reading.** Margin falls with discount because cost stays a near-fixed share of list price. Set discount limits per sub-category using break-even, rather than one rule for the whole catalogue.

### 4. Which group gaps are larger than noise?

| Dimension | Clear of zero after Bonferroni adjustment? |
|---|---|
| Category | **Furniture trails Technology (14.8 pts) and Office Supplies (14.6 pts).** Technology vs Office Supplies: no (0.2 pts). |
| Region | **No gap is clear of zero.** West minus Central (7.1 points, interval -0.3 to 14.4) comes closest. Central's own interval is 2.9% to 13.1%. |
| Segment | **No.** Gaps are 0.8 to 2.4 points; consistent with the Stage 4 Kruskal-Wallis result on order value (p = 0.585). |

Furniture's aggregate margin is **14.7 points below the other categories (95% CI -17.6 to -11.8)**. Holding discount fixed roughly halves the line-level Furniture effect (-10.1 to -5.8 points) without removing it, so discounting is a large part of the explanation but not all of it.

Central has the heaviest discounting (mean 24.1%, 27.7% of lines at 30% or more, against 3.6% in the West). In a line-level regression, holding discount and sub-category fixed shrinks the region gaps relative to Central by roughly three quarters (for example West: 32.5 to 6.1 points). These line-level gaps are unweighted averages, larger than the aggregate margin gaps above, so the two sets of numbers are not comparable; the regression is used only for direction.

![Group gaps](../reports/figures/16_group_margin_gaps.svg)

**Business reading.** Furniture's margin deficit (about 15 points) is clearly real. Regional and segment differences are within noise at this sample size, so they are not grounds for action on their own; Central is the one to watch (widest gap, heaviest discounting).

## What was deliberately not tested

- **Normality tests (Shapiro-Wilk and similar):** reject for trivial departures at n = 10,194; the Q-Q plot is the useful evidence.
- **Returns by category (chi-square):** orders can contain several categories, so the groups overlap and independence fails.
- **Time-trend significance:** order dates are synthetic and 497 lines are future-dated (Stage 2), so a trend test would imply false precision.
- **A causal effect of discounting:** requires an experiment or a credible natural experiment, neither of which exists in this data.

## Limitations

- Observational data from a sample dataset; results describe this dataset, not any real retailer.
- Cost is implied (sales minus profit), not observed. The arithmetic in section 3b holds for this dataset's construction and is a statement about the data, not about how a real business sets costs.
- Sales is assumed to be net of discount (Stage 2). Returns are order-level and not netted from profit.
- Intervals are Monte-Carlo estimates from 5,000 order-level resamples with a fixed seed (reproducible; interval ends vary by about 0.5 points under a different seed).
- Regression estimates are for line-level margin (each line weighted equally) and differ from aggregate (sales-weighted) margin.

## Reproduce

```bash
python src/build_notebooks.py 04_statistical_analysis   # executes the notebook and regenerates charts 14-17
python src/validate_stats.py                            # independent re-computation (40 checks), writes reports/stats_validation.md
```
