# %% [markdown]
# # Stage 4.3: Discounts, profitability, correlation and multivariate analysis
#
# **Business questions**
# 1. How does profitability change with the discount level, and where does it turn negative?
# 2. Does deeper discounting buy extra volume (does it pay for itself)?
# 3. Is the discount effect real once product mix is held constant, or just a sub-category effect?
# 4. Which numeric variables move together?
#
# **Causation warning.** Discounts are chosen by people, not randomly assigned. Everything below
# measures association. The one thing the data cannot show is what profit *would have been*
# at a different discount.

# %%
import sys
sys.path.insert(0, str(ROOT / "src"))
import numpy as np, pandas as pd, matplotlib.pyplot as plt
from scipy import stats
from eda_common import *
style()
d = load()
d["disc"] = d.discount.round(2)
d["band"] = pd.cut(d.discount, [-0.001, 0, .2, .4, 1], labels=["0%", "1-20%", "21-40%", ">40%"])

# %% [markdown]
# ## 1. Margin by discount level

# %%
lv = d.groupby("disc").agg(lines=("row_id", "count"), sales=("sales", "sum"), profit=("profit", "sum"),
                           loss_lines=("is_loss_making", "mean"), units=("quantity", "mean"))
lv["margin_%"] = 100 * lv.profit / lv.sales
lv["loss_lines_%"] = 100 * lv.loss_lines
bd = d.groupby("band", observed=True).agg(lines=("row_id", "count"), sales=("sales", "sum"), profit=("profit", "sum"))
bd["margin_%"] = (100 * bd.profit / bd.sales).round(2)
print(lv[["lines", "margin_%", "loss_lines_%", "units"]].round(2)); print(); print(bd.round(2))

# %%
fig, ax = plt.subplots(figsize=(9, 4.2))
big = lv[lv.lines >= 90]          # levels with enough lines to read a margin from
col = [RED if v < 0 else BLUE for v in big["margin_%"]]
ax.bar([f"{int(i*100)}%" for i in big.index], big["margin_%"], color=col)
for i, (v, n) in enumerate(zip(big["margin_%"], big.lines)):
    ax.text(i, v + (2 if v >= 0 else -6), f"n={n:,}", ha="center", fontsize=8)
ax.axhline(0, color=DARK, lw=1); ax.set_xlabel("Discount level"); ax.set_ylabel("Margin %")
ax.set_title("Margin turns negative above a 20% discount (levels with at least 90 lines)")
fig.tight_layout(); save(fig, "10_margin_by_discount.svg")
print("Levels with fewer than 90 lines omitted from the chart:", sorted(lv[lv.lines < 90].index.tolist()))

# %% [markdown]
# ## 2. Do discounted lines carry more units per line?
#
# Units per line is basket depth on a purchase that already happened. It is **not overall customer demand**:
# orders not placed, customers not won and repeat purchases are not observable in this data.

# %%
q = d.groupby("band", observed=True).quantity.agg(["mean", "median"]).round(2)
print(q)
r, p = stats.spearmanr(d.discount, d.quantity)
print(f"Spearman discount vs quantity: rho={r:.3f}, p={p:.3g}")
ratio = d.groupby("band", observed=True).apply(lambda x: x.sales.sum() / x.quantity.sum(), include_groups=False).round(2)
print("\nNet sales per unit by band (mixes products, so only indicative):"); print(ratio)

# %% [markdown]
# ## 3. Correlation analysis

# %%
cols = ["sales", "quantity", "discount", "profit", "row_profit_margin"]
pear = d[cols].corr(method="pearson").round(3)
spear = d[cols].corr(method="spearman").round(3)
print("Pearson:"); print(pear); print("\nSpearman (rank-based, robust to the heavy tails):"); print(spear)

# %%
fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
for a, c, t in zip(ax, [pear, spear], ["Pearson", "Spearman (rank)"]):
    im = a.pcolormesh(np.arange(6) - .5, np.arange(6) - .5, c.values, cmap="RdBu", vmin=-1, vmax=1); a.invert_yaxis(); a.grid(False)
    a.set_xticks(range(5), ["sales", "qty", "disc.", "profit", "margin"]); a.set_yticks(range(5), ["sales", "qty", "disc.", "profit", "margin"])
    for i in range(5):
        for j in range(5):
            a.text(j, i, f"{c.values[i, j]:.2f}", ha="center", va="center", fontsize=8, color="white" if abs(c.values[i, j]) > .55 else DARK)
    a.set_title(t)
fig.colorbar(im, ax=ax, shrink=.8, label="Correlation")
save(fig, "11_correlation_heatmaps.svg")

# %% [markdown]
# Pearson is distorted by the heavy tails (a few very large lines), so Spearman is reported beside it.

# %%
rows = []
for name, g in [("All", d)] + list(d.groupby("category")):
    rho_m, p_m = stats.spearmanr(g.discount, g.row_profit_margin)
    rho_p, p_p = stats.spearmanr(g.discount, g.profit)
    rows.append({"group": name, "lines": len(g),
                 "pearson_disc_vs_margin": round(g.discount.corr(g.row_profit_margin), 4),
                 "spearman_disc_vs_margin": round(rho_m, 3),
                 "pearson_disc_vs_profit": round(g.discount.corr(g.profit), 4),
                 "spearman_disc_vs_profit": round(rho_p, 3)})
pd.DataFrame(rows).set_index("group")

# %% [markdown]
# ## 4. Is it the discount, or the product mix? (multivariate)
# Sub-categories differ in both average discount and baseline margin, so a raw correlation could
# be a mix effect. Two checks: compare margin at the *same* discount level inside each category,
# and regress the row margin on discount with sub-category fixed effects.

# %%
mat = d.pivot_table(index="category", columns="band", values=["profit", "sales"], aggfunc="sum", observed=True)
mm = (100 * mat["profit"] / mat["sales"]).round(1)
cnt = d.pivot_table(index="category", columns="band", values="row_id", aggfunc="count", observed=True)
print("Margin % by category and discount band:"); print(mm); print("\nOrder lines:"); print(cnt)

# %%
fig, ax = plt.subplots(figsize=(6.6, 3.3))
im = ax.pcolormesh(np.arange(5) - .5, np.arange(4) - .5, mm.values, cmap="RdBu", vmin=-60, vmax=60); ax.invert_yaxis(); ax.grid(False)
ax.set_xticks(range(4), mm.columns); ax.set_yticks(range(3), mm.index)
for i in range(3):
    for j in range(4):
        thin = cnt.values[i, j] < 50     # too few lines for a reliable margin
        ax.text(j, i, f"{mm.values[i, j]:.0f}%" + (f"\n(only {cnt.values[i, j]} lines)" if thin else ""),
                ha="center", va="center", fontsize=8.5, color="white" if abs(mm.values[i, j]) > 35 else DARK)
ax.set_xlabel("Discount band"); ax.set_title("Margin falls with every discount band in every category"); fig.colorbar(im, ax=ax, label="Margin %")
fig.tight_layout(); save(fig, "12_category_discount_margin.svg")

# %%
# OLS of row margin on discount with sub-category fixed effects (numpy; statsmodels is not installed).
# Interval from a bootstrap over order LINES, 1,000 resamples, seed fixed. This ignores the fact that lines in one order
# are not independent; Stage 5 repeats the estimate with order-clustered errors (-20.8 to -19.8, almost identical).
y = d.row_profit_margin.values
X1 = np.column_stack([np.ones(len(d)), d.discount.values])
D = pd.get_dummies(d.sub_category, drop_first=True).astype(float).values
X2 = np.column_stack([X1, D])
b1 = np.linalg.lstsq(X1, y, rcond=None)[0]; b2 = np.linalg.lstsq(X2, y, rcond=None)[0]
rng = np.random.default_rng(42); boot = []
for _ in range(1000):
    i = rng.integers(0, len(d), len(d)); boot.append(np.linalg.lstsq(X2[i], y[i], rcond=None)[0][1])
lo, hi = np.percentile(boot, [2.5, 97.5])
def r2(X, b): return 1 - ((y - X @ b) ** 2).sum() / ((y - y.mean()) ** 2).sum()
# discount and margin are both fractions, so slope * 10 = change in margin POINTS per +10 points of discount
print(f"Discount only:             +10 pts of discount -> {b1[1]*10:.1f} margin points (R2={r2(X1, b1):.3f})")
print(f"With sub-category dummies: +10 pts of discount -> {b2[1]*10:.1f} margin points (95% CI {lo*10:.1f} to {hi*10:.1f}), R2={r2(X2, b2):.3f}")

# %%
# Kruskal-Wallis: do row margins differ across discount bands?
groups = [g.row_profit_margin.values for _, g in d.groupby("band", observed=True)]
H, p = stats.kruskal(*groups)
print(f"Kruskal-Wallis across 4 bands: H={H:.0f}, p < 0.001" if p < 0.001 else f"Kruskal-Wallis: H={H:.0f}, p={p:.3f}")
# bootstrap CI for the margin gap between no discount and >20%
lo_d = d[d.discount == 0]; hi_d = d[d.discount > .2]
def mg(x): return 100 * x.profit.sum() / x.sales.sum()
rng = np.random.default_rng(7)
gap = [mg(lo_d.sample(len(lo_d), replace=True, random_state=int(rng.integers(1e9)))) -
       mg(hi_d.sample(len(hi_d), replace=True, random_state=int(rng.integers(1e9)))) for _ in range(500)]
print(f"Margin gap, no discount minus >20%: {mg(lo_d) - mg(hi_d):.1f} pts (95% bootstrap CI {np.percentile(gap, 2.5):.1f} to {np.percentile(gap, 97.5):.1f})")

# %% [markdown]
# ## 5. Where do the discounts sit?

# %%
s = d.groupby("sub_category").agg(avg_disc=("discount", "mean"), sales=("sales", "sum"), profit=("profit", "sum"))
s["margin"] = 100 * s.profit / s.sales
fig, ax = plt.subplots(figsize=(7.5, 5))
ax.scatter(100 * s.avg_disc, s.margin, s=s.sales / 1500, color=BLUE, alpha=.75, edgecolor="white")
for n, r in s.iterrows():
    ax.annotate(n, (100 * r.avg_disc, r.margin), fontsize=8, xytext=(4, 4), textcoords="offset points")
ax.axhline(0, color=DARK, lw=1); ax.set_xlabel("Average discount (%)"); ax.set_ylabel("Margin %")
ax.set_title("Sub-categories with higher average discounts earn lower margins (bubble = sales)")
fig.tight_layout(); save(fig, "13_subcategory_discount_vs_margin.svg")
print("Spearman across the 17 sub-categories: rho=%.2f, p=%.3g" % stats.spearmanr(s.avg_disc, s.margin))

# %%
heavy = d[d.discount >= .3]
loss_all = d.loc[d.profit < 0, "profit"].sum()
print(f"Lines discounted >= 30%: {len(heavy):,} ({len(heavy)/len(d):.1%} of lines), {heavy.sales.sum()/d.sales.sum():.1%} of sales")
print(f"  their profit: {heavy.profit.sum():,.2f}  | margin {mg(heavy):.1f}%")
print(f"  share of ALL losses: {heavy.loc[heavy.profit<0,'profit'].sum()/loss_all:.1%}")
print(f"Lines at 0-20% discount: margin {mg(d[d.discount<=.2]):.2f}%")

# %% [markdown]
# ## Findings and business interpretation
#
# | # | Finding | Interpretation | Confidence |
# |---|---|---|---|
# | 1 | Discount is applied at 12 fixed levels; 48% of lines have no discount and 36% have exactly 20%. | Discounts follow a price-list policy, so they can be analysed as discount tiers. | High |
# | 2 | Margin by band: 0% → 29.6%, 1–20% → 11.9%, 21–40% → -15.3%, >40% → -77.4%. At the 20% level margin is still +11.8%; from 30% it is negative. All 951 lines above 40% lose money. | The break-even discount for this business is between 20% and 30%. | High |
# | 3 | Discount vs row margin: Pearson -0.865, Spearman -0.647. Discount vs profit: Pearson -0.219, Spearman -0.541. By category the relationship is strongest in Furniture (profit: Pearson -0.478, Spearman -0.718). | A strong negative association. The rank-based figures are the more trustworthy ones for profit because a few very large lines distort Pearson. Part of the margin relationship is arithmetic (a lower price against a fixed cost lowers margin), which is why the volume test below matters. | High |
# | 4 | Discounted lines do **not** sell more units: Spearman(discount, quantity) = -0.001 (p = 0.90); mean units per line are 3.8 (no discount), 3.7 (1–20%), 3.8 (21–40%), 3.9 (>40%). | In this data there is no sign that deeper discounts bring larger lines (more units of the same product). Units per line is not overall demand: it does not test whether discounts win *more orders or customers* or repeat business (the data has no non-purchases), so it cannot say the discount fails to pay for itself overall. | Moderate to high |
# | 5 | The pattern holds inside every category: margin falls at each step up in discount for Furniture, Office Supplies and Technology. With sub-category fixed effects, +10 points of discount goes with about -20 margin points (95% CI -20.7 to -19.8 from a line-level bootstrap; the order-clustered interval in Stage 5 is -20.8 to -19.8), versus -19.5 without them. | The discount effect is not an artefact of product mix. Caution: Office Supplies has only 2 lines in the 21–40% band and Technology 35 lines above 40%, so those cells are unreliable. | High for the overall pattern |
# | 6 | The margin gap between undiscounted lines and lines above 20% is 66.8 points (95% bootstrap CI 60.5 to 73.5). Kruskal-Wallis across the four bands: p < 0.001. | The difference is large and far outside sampling noise. Statistical significance only says the gap is not chance; it does not say discounting caused it. | High |
# | 7 | Across the 17 sub-categories, higher average discount goes with lower margin (Spearman -0.57, p = 0.017), with exceptions: Binders discounts heavily (about 37% on average) yet keeps a 15.2% margin overall because its undiscounted lines are very profitable. | Sub-category averages hide the line-level story: Binders loses 38,563 on heavily discounted lines and earns it back elsewhere. Policy should target discount tiers, not whole sub-categories. | Moderate (17 points) |
# | 8 | Lines discounted at 30% or more are 13.9% of lines and 15.7% of sales, yet hold 88.6% of all losses (matches SQL Q34). Their margin is -37.3%. | This sizes the problem; it does not prove that a 30% cap would remove the losses, because those lines might not have sold at all without the discount. | High on size, untested on effect |
#
# ## What cannot be concluded
# - **No causal claim.** Discounts were not randomly assigned. Customers, products or sales reps that attract deep discounts may differ in other ways.
# - **Profit cost is not observed.** Cost is only implied by sales minus profit, so a "what if the price were higher" scenario cannot be computed.
# - **No counterfactual volume.** The data records purchases only, so we cannot see sales lost at a smaller discount.
# - Sales is assumed net of discount (inferred from price constancy, not documented by the source).
