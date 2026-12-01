# %% [markdown]
# # Stage 5: Statistical analysis
#
# Stage 4 described the data. This stage asks how much of what we saw could be chance, and how big
# each effect is in business terms. Methods are used only where they answer a decision question.
#
# | # | Business question | Method |
# |---|---|---|
# | 1 | Do margins really differ across discount bands, and by how much? | Kruskal-Wallis, rank-biserial effect size, order-clustered bootstrap CI |
# | 2 | Do discounted lines carry more units per line? (not the same as demand) | OLS with order-clustered standard errors, CI on the effect |
# | 3 | Is the discount effect still there once product mix is held fixed, and is clustering handled? | OLS with sub-category fixed effects, HC3, clustered and bootstrap SEs, diagnostics |
# | 3b | How much of the discount-margin link is arithmetic? | Implied cost-to-list-price ratio, arithmetic prediction, break-even discount |
# | 4 | Are the category, region and segment margin gaps larger than noise? | Clustered bootstrap CIs, Bonferroni-adjusted differences, regression adjustment |
#
# **Two choices that matter**
# - *Lines are not independent.* Lines in the same order share a customer, a date and often a discount
#   policy. Every interval below resamples whole **orders** (5,111 clusters), not lines (10,194).
# - *Statistical significance is cheap here.* With 10,194 lines almost any difference gives p < 0.001.
#   The decision-relevant outputs are the **effect sizes and confidence intervals**, not the p-values.
#
# **Causation warning.** Discounts were chosen by people, not randomly assigned. Every result below
# is an association in observational data. Nothing here proves that cutting a discount would raise profit.
# Section 3b also shows that most of the discount-margin link is **arithmetic**: profit is sales minus an
# implied cost, and sales is list price times (1 - discount). That makes the link real as accounting,
# but it is not evidence of a behavioural effect, and it is not a discovery to be "explained" by a regression.

# %%
import sys
sys.path.insert(0, str(ROOT / "src"))
import numpy as np, pandas as pd, matplotlib.pyplot as plt
from scipy import stats
from eda_common import *
from stats_utils import *
style()
d = load()
d["m"] = 100 * d.profit / d.sales                        # line margin, percentage points
BANDS = ["0%", "1-20%", "21-40%", ">40%"]
d["band"] = pd.cut(d.discount, [-0.001, 0, .2, .4, 1], labels=BANDS).astype(str)
B = 5000                                                  # bootstrap replicates, seed fixed in stats_utils


def takeaway(fig, text, h=0.14):
    """Add a short business reading under a chart (wrapped to the figure width, kept inside the saved SVG)."""
    import textwrap
    wrapped = textwrap.fill(text, width=int(fig.get_figwidth() * 12))
    h = (0.12 + 0.17 * (wrapped.count("\n") + 1)) / fig.get_figheight()      # inches reserved for the caption
    fig.tight_layout(rect=[0, h, 1, 1])
    fig.text(0.012, 0.012, wrapped, fontsize=8.6, style="italic", color=DARK, ha="left", va="bottom")

print(f"{len(d):,} lines in {d.order_id.nunique():,} orders; mean lines per order {len(d)/d.order_id.nunique():.2f}")
print(f"Bootstrap: {B:,} order-level resamples, seed {SEED}")

# %% [markdown]
# ## 1. Do margins differ across discount bands?
#
# **Assumptions.** Line margin is heavily skewed with a floor near -275 points, so a one-way ANOVA
# (which assumes roughly normal residuals and equal variances) is not appropriate. The rank-based
# Kruskal-Wallis test needs only independent observations and comparable distribution shapes.
# Independence is only approximate, which is why the bootstrap below is the primary inference.

# %%
print(d.m.describe().round(2).to_string()); print(f"\nSkewness {stats.skew(d.m):.2f}, excess kurtosis {stats.kurtosis(d.m):.2f}")
groups = [d.m[d.band == b] for b in BANDS]
H, p = stats.kruskal(*groups)
def pf(x): return "< 0.001" if x < 1e-3 else f"{x:.3f}"
print(f"\nKruskal-Wallis on line margin: H = {H:,.1f}, p {pf(p)} (underflows to 0), epsilon^2 = {epsilon_squared(H, len(d)):.3f}")
pairs = [(a, b) for i, a in enumerate(BANDS) for b in BANDS[i + 1:]]
rows = []
for a, b in pairs:
    x, y = d.m[d.band == a], d.m[d.band == b]
    rows.append({"pair": f"{a} vs {b}", "rank_biserial": rank_biserial(x, y),
                 "p_raw": stats.mannwhitneyu(x, y).pvalue})
pw = pd.DataFrame(rows); pw["p_holm"] = holm(pw.p_raw)
pw["p_raw"] = pw.p_raw.map(pf); pw["p_holm"] = pw.p_holm.map(pf)
print("\nPairwise Mann-Whitney with Holm correction (rank-biserial: +1 = first group always higher)")
print(pw.round({"rank_biserial": 3}).to_string(index=False))

# %% [markdown]
# *Reading it.* epsilon-squared of about 0.47 means discount band alone accounts for roughly
# 47% of the rank variation in line margin, a very large effect by any convention. Every pairwise
# gap survives Holm correction. That settles "is it chance?". The interval on the aggregate margin
# says how big the gap is: the 0% band earns about 30 points of margin and the over-20% bands lose money.
# Resampling orders instead of lines widens the 0% vs over-20% gap interval by only about 4%, so for
# this comparison the clustering correction is a safeguard rather than a game-changer.

# %%
cb = ClusterBootstrap(d, "band", BANDS, n_boot=B)
ci = cb.ci()
print("Aggregate margin % by band, 95% order-clustered bootstrap interval"); print(ci.round(2).to_string())
d["gt20"] = np.where(d.discount > 0.2, "over 20%", "up to 20%")
d["nodisc"] = np.where(d.discount == 0, "none", "some")
gap, lo, hi = cb.diff("0%", ">40%")
print(f"\n0% minus >40%: {gap:.1f} points (95% CI {lo:.1f} to {hi:.1f})")
a_, b_ = (d.discount == 0), (d.discount > 0.2)
cl = ClusterBootstrap(d.assign(g=np.where(a_, "none", np.where(b_, "over20", "other"))), "g", ["none", "over20", "other"], n_boot=B)
g, glo, ghi = cl.diff("none", "over20")
lg, llo, lhi = line_bootstrap_diff(d, a_.to_numpy(), b_.to_numpy(), n_boot=B)
print(f"No discount minus over 20%: {g:.1f} points, clustered 95% CI {glo:.1f} to {ghi:.1f} (width {ghi-glo:.1f})")
print(f"  same gap resampling lines instead of orders: {llo:.1f} to {lhi:.1f} (width {lhi-llo:.1f})")
print(f"  ignoring clustering understates the interval width by {100*(1-(lhi-llo)/(ghi-glo)):.0f}%")

# %%
fig, (ax, ax2) = plt.subplots(1, 2, figsize=(10, 3.8), gridspec_kw={"width_ratios": [1.15, 1]})
y = np.arange(len(BANDS))[::-1]
for yy, (b, r) in zip(y, ci.iterrows()):
    c = RED if r["margin_%"] < 0 else BLUE
    ax.plot([r.lo, r.hi], [yy, yy], color=c, lw=2.2, solid_capstyle="butt")
    ax.plot(r["margin_%"], yy, "o", color=c, ms=7)
    ax.text(r.hi + 7, yy, f"{r['margin_%']:.1f}%", va="center", fontsize=8.5)
ax.axvline(0, color=DARK, lw=1); ax.set_yticks(y, BANDS); ax.set_ylim(-0.6, 3.6); ax.set_xlim(-115, 55)
ax.set_xlabel("Margin % (point and 95% interval)"); ax.set_ylabel("Discount band")
ax.set_title("Margin by discount band, with 95% intervals")
ax2.set_visible(False); ax2 = fig.add_subplot(1, 2, 2)
ax2.plot([glo, ghi], [1, 1], color=BLUE, lw=2.2, solid_capstyle="butt"); ax2.plot(g, 1, "o", color=BLUE, ms=7)
ax2.plot([llo, lhi], [0, 0], color=GREY, lw=2.2, solid_capstyle="butt"); ax2.plot(lg, 0, "o", color=GREY, ms=7)
ax2.set_yticks([1, 0], ["Resample orders\n(used)", "Resample lines\n(ignores clustering)"]); ax2.set_ylim(-0.6, 1.6); ax2.set_xlim(55, 80)
ax2.set_xlabel("No-discount minus over-20% margin gap (points)")
ax2.set_title("Gap interval: clustering adds little here")
takeaway(fig, "Business reading: lines sold at no discount earn about 30% margin; above a 20% discount lines lose money on average. The gap (about 67 points) is far larger than sampling noise. Treating lines as independent would barely change that conclusion.")
save(fig, "14_margin_by_band_intervals.svg")

# %% [markdown]
# ## 2. Do discounted lines carry more units per line?
#
# **What this measures, and what it does not.** *Units per line* is the quantity on one product line of
# an order, that is, basket depth for a purchase that already happened. It is **not overall customer demand**.
# Demand also includes whether a customer places an order at all, how many orders they place, how many new
# customers a promotion attracts, and whether they come back. None of that is observable here, because the
# data records completed purchases only (no non-purchases, no visitors, no counterfactual without the discount).
# So this test answers one narrow question: *when a line is sold at a deeper discount, is more of that product bought?*
#
# The outcome is a small count (1 to 14), so the OLS slope is read as an average change in units per line,
# with order-clustered standard errors. Sub-category fixed effects keep the comparison like-for-like.

# %%
print(d.groupby("band").quantity.agg(["mean", "median"]).reindex(BANDS).round(2).to_string())
Xq, nq = design_matrix(d, ["discount"], ["sub_category"])
mq = OLS(d.quantity.values, Xq, nq, clusters=d.order_id.values)
t = mq.table("cluster").loc["discount"]
print(f"\nUnits per line vs discount (sub-category fixed effects): slope {t.coef:.3f} per 100 pts of discount")
print(f"  per +10 points of discount: {t.coef/10:+.3f} units (95% CI {t.lo/10:+.3f} to {t.hi/10:+.3f}); mean units/line = {d.quantity.mean():.2f}")
print(f"  upper bound as % of mean units: {100*(t.hi/10)/d.quantity.mean():.1f}%")
rho, pr = stats.spearmanr(d.discount, d.quantity); print(f"Spearman rho = {rho:.3f}, p = {pr:.3f} (no monotone relationship)")

# %% [markdown]
# *Reading it.* The interval around the units-per-line effect includes zero and its upper end is about 0.5% of an
# average line's units. So there is no sign that a deeper discount makes customers buy *more of the same product*
# on a line. That is all this shows. It says nothing about whether discounts bring in more orders, more customers
# or repeat business, which is where a promotion would normally earn its return, and the data cannot test that.

# %% [markdown]
# ## 3. Is the discount effect real once product mix is held fixed?
#
# Model: `line margin (points) = a + b * discount + sub-category effect + error`.
# Margins differ by product (Furniture and Binders start lower), so without the sub-category terms
# the discount slope could be a product-mix artefact.
#
# **Assumptions checked below:** linearity (binned means), constant variance (Breusch-Pagan, residual plot),
# residual normality (Q-Q), independence (does the model account for lines clustered in orders? see the
# verification cell), influential points (leverage).
#
# **Read Section 3b before interpreting the slope.** The slope is largely an arithmetic consequence of how margin is built.

# %%
Xa, na = design_matrix(d, ["discount"], [])
Xb, nb = design_matrix(d, ["discount"], ["sub_category"])
m_a = OLS(d.m.values, Xa, na, clusters=d.order_id.values)
m_b = OLS(d.m.values, Xb, nb, clusters=d.order_id.values)
Xc, nc = design_matrix(d, [], ["sub_category"]); m_c = OLS(d.m.values, Xc, nc)
for lbl, m in [("Discount only", m_a), ("Discount + sub-category", m_b)]:
    t = m.table("cluster").loc["discount"]
    print(f"{lbl:26s} per +10 pts: {t.coef/10:6.2f} (95% CI {t.lo/10:6.2f} to {t.hi/10:6.2f})   R2 = {m.r2:.3f}  adj R2 = {m.adj_r2:.3f}")
print(f"\nSub-category alone explains R2 = {m_c.r2:.3f}; adding discount lifts it to {m_b.r2:.3f}")
print(f"Partial R2 of discount given sub-category = {(m_b.r2-m_c.r2)/(1-m_c.r2):.3f}")
se = pd.DataFrame({"classic": m_b.table("classic").loc["discount"][["se"]].iloc[0],
                   "HC3": m_b.table("hc3").loc["discount"][["se"]].iloc[0],
                   "order-clustered": m_b.table("cluster").loc["discount"][["se"]].iloc[0]}, index=["SE of discount slope"])
print("\nStandard error of the discount slope under three assumptions:"); print(se.round(2).to_string())
print(f"Classical to HC3 SE ratio {m_b.se_hc3[1]/m_b.se_classic[1]:.2f} (non-constant variance); HC3 to clustered ratio {m_b.se_cluster[1]/m_b.se_hc3[1]:.2f} (lines within orders). Classical intervals would be about {100*(1-m_b.se_classic[1]/m_b.se_cluster[1]):.0f}% too narrow")
lm, dfb, pb = breusch_pagan(m_b)
print(f"\nBreusch-Pagan: LM = {lm:,.0f}, df = {dfb}, p {pf(pb)}  -> variance is NOT constant, so HC3 / clustered SEs are the ones to use")
print(f"Residual skewness {stats.skew(m_b.resid):.2f}, excess kurtosis {stats.kurtosis(m_b.resid):.2f}  -> not normal; fine for large n, so intervals rest on robust SEs, not on normal errors")
print(f"Max leverage {m_b.leverage.max():.4f} (values near 1 would mean one line drives the fit; the cut-off of concern is far higher), so no single line dominates the slope")

# %% [markdown]
# ### Verifying that the regression accounts for lines clustered in orders
# The standard errors in this section (`order-clustered`) are cluster-robust (CR1) with 5,111 orders as clusters.
# To check they really capture the clustering, the same slope is re-estimated by a bootstrap that resamples
# whole orders, and by one that resamples lines (which ignores clustering).

# %%
codes, uniq = pd.factorize(d.order_id.values)
order_rows = [np.flatnonzero(codes == k) for k in range(len(uniq))]      # row positions of every order
ym = d.m.values
rng = np.random.default_rng(SEED)
sl_order, sl_line = [], []
for _ in range(1000):
    pick = rng.integers(0, len(uniq), len(uniq))                           # resample ORDERS (keeps lines together)
    ix = np.concatenate([order_rows[k] for k in pick])
    sl_order.append(np.linalg.lstsq(Xb[ix], ym[ix], rcond=None)[0][1])
    ix = rng.integers(0, len(d), len(d))                                   # resample LINES (ignores clustering)
    sl_line.append(np.linalg.lstsq(Xb[ix], ym[ix], rcond=None)[0][1])
cmp = pd.DataFrame({"SE of slope (per 100 pts)": [m_b.se_classic[1], m_b.se_hc3[1], m_b.se_cluster[1], np.std(sl_order, ddof=1), np.std(sl_line, ddof=1)]},
                   index=["Classical (assumes independence and equal variance)", "HC3 (robust to unequal variance only)",
                          "Cluster-robust CR1 by order (analytic, used)", "Bootstrap resampling orders", "Bootstrap resampling lines (Stage 4 method)"])
cmp["95% CI per +10 pts"] = [f"{(m_b.beta[1]-1.96*x)/10:.2f} to {(m_b.beta[1]+1.96*x)/10:.2f}" for x in cmp.iloc[:, 0]]
print(f"{len(uniq):,} clusters (orders); {len(d):,} lines; average {len(d)/len(uniq):.2f} lines per order")
print(cmp.round(2).to_string())
print(f"\nAnalytic clustered SE vs order bootstrap SE: {m_b.se_cluster[1]:.2f} vs {np.std(sl_order, ddof=1):.2f} ({100*(np.std(sl_order, ddof=1)/m_b.se_cluster[1]-1):+.0f}%)")
print(f"Order bootstrap vs line bootstrap SE: {np.std(sl_order, ddof=1):.2f} vs {np.std(sl_line, ddof=1):.2f} -> clustering adds {100*(np.std(sl_order, ddof=1)/np.std(sl_line, ddof=1)-1):.0f}% to the SE")

# %% [markdown]
# *Verdict.* **Yes: the Stage 5 regression accounts for clustering.** The analytic cluster-robust SE and the order
# bootstrap agree closely. The analytic SE is about 4% more conservative than the order bootstrap, and clustering adds about 7% to the SE relative to a line bootstrap, so the Stage 4 interval
# (which resampled lines) was almost identical to the corrected one. The big correction is for *unequal variance*
# (classical SE is less than half the robust ones), not for clustering. Stage 4's interval is therefore still valid
# in practice, but it was computed without clustering and is superseded by the figures in this stage.

# %%
# Linearity: does one straight line describe margin vs discount? Compare with free band dummies.
d["disc_lvl"] = d.discount.round(2)
Xn, nn = design_matrix(d.assign(disc_lvl=d.disc_lvl.astype(str)), [], ["sub_category", "disc_lvl"])
m_n = OLS(d.m.values, Xn, nn)
print(f"Linear in discount (+ sub-category): adj R2 = {m_b.adj_r2:.3f}")
print(f"Free effect for each discount level (+ sub-category): adj R2 = {m_n.adj_r2:.3f}")
lv = d.groupby("disc_lvl").agg(n=("m", "size"), mean_m=("m", "mean"))
lv = lv[lv.n >= 90]
print("\nBinned mean line margin by discount level (levels with >= 90 lines)"); print(lv.round(1).T.to_string())

# %%
fig, axs = plt.subplots(1, 3, figsize=(11, 3.7))
ax = axs[0]
rng = np.random.default_rng(SEED); idx = rng.choice(len(d), 300, replace=False)
ax.scatter(m_b.fitted[idx], m_b.resid[idx], s=5, color=GREY, alpha=.5, linewidths=0)
ax.axhline(0, color=DARK, lw=1); ax.set_xlabel("Fitted line margin (points)"); ax.set_ylabel("Residual (points)")
ax.set_title("Residual spread varies with fit")
ax = axs[1]
(osm, osr), (slope, icpt, rr) = stats.probplot(m_b.resid, dist="norm")
ax.scatter(osm[::60], osr[::60], s=5, color=BLUE, alpha=.6, linewidths=0)
ax.plot(osm, slope * osm + icpt, color=RED, lw=1.2)
ax.set_xlabel("Normal quantiles"); ax.set_ylabel("Residual quantiles"); ax.set_title("Heavy tails: not normal")
ax = axs[2]
ax.scatter(lv.index * 100, lv.mean_m, s=np.sqrt(lv.n) * 2.2, color=BLUE, alpha=.8, label="Mean margin at each level")
xs = np.array([0, 80]); ax.plot(xs, m_a.beta[0] + m_a.beta[1] * xs / 100, color=RED, lw=1.5, label="Straight-line fit")
ax.axhline(0, color=DARK, lw=.8); ax.set_xlabel("Discount %"); ax.set_ylabel("Mean line margin (points)")
ax.set_title("Straight line: rough summary"); ax.legend(loc="lower left", fontsize=8)
takeaway(fig, "Business reading: margin falls steadily as discount rises and drops fastest at 80%, so a single straight-line slope is only a rough summary. Line outcomes vary a lot at every fitted value (unequal spread, heavy tails), so intervals use robust standard errors.")
save(fig, "15_regression_diagnostics.svg")

# The two scatter panels hold several hundred identical dot elements. Rewrite each run of dots as one path of
# zero-length round-capped segments (same position, size, colour and opacity), which keeps the file small
# enough to review and diff on GitHub. Only the dot markup changes; no data is altered.
import re
_p15 = FIG / "15_regression_diagnostics.svg"
_t = _p15.read_text()
_css = dict(re.findall(r"\.(s\d+)\{([^}]*)\}", _t))
def _dots(m):
    pts = re.findall(r'x="([\d.]+)" y="([\d.]+)"', m.group(0))
    st = dict(kv.split(": ") for kv in _css[m.group(1)].split("; "))
    return ('<path d="' + "".join(f"M{x} {y}h0" for x, y in pts) + '" style="fill: none; stroke: ' + st["fill"]
            + "; stroke-opacity: " + st["fill-opacity"] + '; stroke-width: 2.2; stroke-linecap: round"/> ')
_t2 = re.sub(r'(?:<use xlink:href="#\w+" x="[\d.]+" y="[\d.]+" class="(s\d+)"/> ?){20,}', _dots, _t)
_p15.write_text(_t2)
print(f"chart 15 compacted: {len(_t):,} -> {len(_t2):,} bytes")

# %% [markdown]
# *Reading it.* The slope barely moves when product mix is controlled (about -20.3 versus -19.5 points per +10),
# so the discount association is not a sub-category artefact; discount explains most of the variance sub-category leaves
# unexplained (partial R2 about 0.76). The residual spread differs a lot across fitted values (Breusch-Pagan confirms
# non-constant variance) and the residuals are skewed with heavy tails. The classical standard error is less than half the robust ones, so the intervals reported
# use the order-clustered errors. **The linear form is only a rough summary:** letting each discount level have its own
# effect lifts adjusted R2 from 0.81 to 0.94, because margin is nearly flat between 10% and 20%, falls steadily from 30%,
# and drops most steeply at 80%. Use the slope for direction and average size, not to forecast margin at an exact discount.
# The steepening at high discounts is not a mystery: Section 3b shows the arithmetic that produces it.

# %% [markdown]
# ## 3b. How much of the discount-margin link is arithmetic?
#
# The variables are not independent measurements. In this dataset
# - `sales` = list price x (1 - discount) (checked below; sales is net of discount),
# - `profit` = `sales` - cost, so the implied `cost` = `sales` - `profit` (cost is **not observed**, only implied),
# - `margin` = profit / sales = 1 - cost / (list price x (1 - discount)).
#
# So if cost stays a fixed share *c* of list price, margin = 1 - c / (1 - discount) **by construction**: a deeper discount lowers
# the denominator and margin falls, with no behavioural effect required, and it falls faster at high discounts
# (the 80% bar). A regression of margin on discount mostly recovers this identity. What is *not* mechanical:
# (1) whether cost really stays a fixed share of list price when discounts deepen, (2) whether volume or demand responds,
# (3) which lines get discounted. The first is tested here; the second is Section 2.

# %%
d["list_price"] = d.sales_before_discount
d["cost"] = d.sales - d.profit                                  # implied cost (not observed)
print(f"Check: max |sales - list x (1 - discount)| = {(d.sales - d.list_price * (1 - d.discount)).abs().max():.5f}  (rounding only)")
cell = d.groupby(["sub_category", "band"]).agg(n=("row_id", "count"), cost=("cost", "sum"), lst=("list_price", "sum"))
cell["ratio"] = cell.cost / cell.lst
tab = cell[cell.n >= 30].ratio.unstack().reindex(columns=BANDS)
print("\nImplied cost as a share of LIST price, by sub-category and discount band (cells with at least 30 lines):")
print(tab.round(2).to_string())
dev = tab.drop(columns="0%").sub(tab["0%"], axis=0).abs()
print(f"\nDeviation from the undiscounted ratio: median {np.nanmedian(dev.values):.3f}, 90th percentile {np.nanpercentile(dev.values[~np.isnan(dev.values)], 90):.3f}, max {np.nanmax(dev.values):.3f}")

# %%
c_sub = d[d.discount == 0].groupby("sub_category").apply(lambda x: x.cost.sum() / x.list_price.sum(), include_groups=False)
d["pred_profit"] = d.list_price * (1 - d.discount - d.sub_category.map(c_sub))   # uses ONLY the undiscounted lines' cost ratio
pb = d.groupby("band").agg(sales=("sales", "sum"), profit=("profit", "sum"), pred=("pred_profit", "sum")).reindex(BANDS)
pb["observed_margin_%"] = 100 * pb.profit / pb.sales
pb["arithmetic_margin_%"] = 100 * pb.pred / pb.sales
pb["gap_pts"] = pb["arithmetic_margin_%"] - pb["observed_margin_%"]
print("Observed margin vs the margin implied by 'cost stays a fixed share of list price' (cost ratio learned from 0% lines only):")
print(pb[["observed_margin_%", "arithmetic_margin_%", "gap_pts"]].round(2).to_string())
pred_m = 100 * d.pred_profit / d.sales
ss_res = ((d.m - pred_m) ** 2).sum(); ss_tot = ((d.m - d.m.mean()) ** 2).sum()
print(f"\nLine-level R2 of the arithmetic prediction: {1 - ss_res/ss_tot:.3f}  (the fitted linear regression: {m_b.r2:.3f})")
d["breakeven"] = 1 - d.sub_category.map(c_sub)
be = d.groupby("sub_category").agg(lines=("row_id", "count"), undiscounted_lines=("discount", lambda s: (s == 0).sum()), breakeven_disc=("breakeven", "first"),
                                   mean_disc_of_discounted=("discount", lambda s: s[s > 0].mean()))
be["lines_above_breakeven_%"] = d.assign(x=d.discount > d.breakeven).groupby("sub_category").x.mean() * 100
be["breakeven_disc"] *= 100; be["mean_disc_of_discounted"] *= 100
be = be.sort_values("breakeven_disc")
print("\nBreak-even discount (the discount at which a line's margin is zero if cost is a fixed share of list price):")
print(be.round(1).to_string())
agree = ((d.discount > d.breakeven + 1e-9) == (d.profit < 0)).mean()
print(f"\nShare of lines where 'discount above break-even' matches 'line makes a loss': {100*agree:.1f}%")

# %%
fig, (ax, ax2) = plt.subplots(1, 2, figsize=(11, 4.6), gridspec_kw={"width_ratios": [1, 1.25]})
x = np.arange(len(BANDS)); w = .38
ax.bar(x - w / 2, pb["observed_margin_%"], w, color=BLUE, label="Observed")
ax.bar(x + w / 2, pb["arithmetic_margin_%"], w, color=GREY, label="Arithmetic prediction")
ax.axhline(0, color=DARK, lw=1); ax.set_xticks(x, BANDS); ax.set_xlabel("Discount band"); ax.set_ylabel("Margin %")
ax.set_title("Margin is what arithmetic predicts"); ax.legend(loc="lower left")
be2 = be.iloc[::-1]
cols = [CAT_COLORS[d.loc[d.sub_category == n, "category"].iloc[0]] for n in be2.index]
ax2.barh(be2.index, be2.breakeven_disc, color=cols)
for i, (n, r) in enumerate(be2.iterrows()):
    ax2.text(r.breakeven_disc + 1, i, f"{r['lines_above_breakeven_%']:.0f}% of lines above", va="center", fontsize=7.5)
ax2.set_xlim(0, 78); ax2.set_xlabel("Break-even discount %"); ax2.tick_params(axis="y", labelsize=8)
ax2.set_title("Break-even discount by sub-category")
from matplotlib.patches import Patch
ax2.legend(handles=[Patch(color=c, label=k) for k, c in CAT_COLORS.items()], loc="upper right", fontsize=8)
takeaway(fig, "Business reading: because cost stays a near-fixed share of list price, every discount point comes straight out of margin; no behaviour is needed to explain it. Discount limits should be set per sub-category: supplies, storage, tables and bookcases break even at roughly 6 to 19%; binders and paper only near 48%.")
save(fig, "17_discount_arithmetic_breakeven.svg")

# %% [markdown]
# *Reading it.* Within each sub-category the implied cost share of list price barely moves across discount bands, and a
# prediction that uses only the undiscounted lines reproduces the observed margin in every band to within about 1 to 1.5 points
# (line-level R2 about 0.95, higher than the regression's 0.81 because it respects the 1/(1-discount) curvature). So:
# - The strong, negative discount-margin link is **mostly accounting**: price falls, cost does not. It is not a surprising
#   statistical finding, and R2 here measures how well the identity holds, not how well discounts "explain" profit.
# - The practical use is the **break-even discount per sub-category** (the right panel): above it, a line loses money.
#   This depends on the assumption that cost does not fall when a discount is given, and on the cost ratio estimated from
#   the undiscounted lines. Where those are few (Copiers and Machines have fewer than 30 undiscounted lines) the break-even
#   is only indicative. 94% of lines agree with the rule "loss if and only if discount is above break-even".
# - What stays open is behavioural and cannot be answered with this data: do deeper discounts bring extra orders or customers?
#   Section 2 shows no sign of larger lines, but demand effects beyond units per line are unobserved.

# %% [markdown]
# ## 4. Are the category, region and segment gaps bigger than noise?
#
# For each dimension: an order-clustered bootstrap interval on every group's aggregate margin, then
# the pairwise differences. Because each dimension makes several comparisons, differences are judged against a
# **Bonferroni-adjusted** interval (the confidence level is raised so the chance of any false alarm in the family stays at 5%).

# %%
dims = {"category": ["Technology", "Office Supplies", "Furniture"],
        "region": ["West", "East", "South", "Central"],
        "segment": ["Home Office", "Corporate", "Consumer"]}
cbs, diffs = {}, []
for dim, gs in dims.items():
    cbs[dim] = ClusterBootstrap(d, dim, gs, n_boot=B)
    pr_ = [(a, b) for i, a in enumerate(gs) for b in gs[i + 1:]]
    lvl = 1 - 0.05 / len(pr_)
    for a, b in pr_:
        pt, lo, hi = cbs[dim].diff(a, b, level=lvl)
        diffs.append({"dimension": dim, "comparison": f"{a} - {b}", "gap_pts": pt, "lo": lo, "hi": hi,
                      "level_%": 100 * lvl, "clear_of_zero": (lo > 0) or (hi < 0)})
dd = pd.DataFrame(diffs)
for dim in dims: print(f"{dim.title()} margin % with 95% interval"); print(cbs[dim].ci().round(2).to_string()); print()
print("Pairwise gaps with Bonferroni-adjusted intervals"); print(dd.round(1).to_string(index=False))

# %%
others = d.assign(f=np.where(d.category == "Furniture", "Furniture", "Other"))
cf = ClusterBootstrap(others, "f", ["Furniture", "Other"], n_boot=B)
gf, flo, fhi = cf.diff("Furniture", "Other")
print(f"Furniture margin minus all other categories: {gf:.1f} points (95% CI {flo:.1f} to {fhi:.1f})")
# Is the Furniture gap explained by its heavier discounting?
Xf0, nf0 = design_matrix(d.assign(is_furn=(d.category == "Furniture").astype(float)), ["is_furn"], [])
Xf1, nf1 = design_matrix(d.assign(is_furn=(d.category == "Furniture").astype(float)), ["is_furn", "discount"], [])
f0 = OLS(d.m.values, Xf0, nf0, clusters=d.order_id.values).table("cluster").loc["is_furn"]
f1 = OLS(d.m.values, Xf1, nf1, clusters=d.order_id.values).table("cluster").loc["is_furn"]
print(f"Line-level Furniture effect, no controls:        {f0.coef:6.1f} points (95% CI {f0.lo:.1f} to {f0.hi:.1f})")
print(f"Line-level Furniture effect, holding discount:   {f1.coef:6.1f} points (95% CI {f1.lo:.1f} to {f1.hi:.1f})")
print(f"Mean discount: Furniture {d.discount[d.category=='Furniture'].mean():.3f} vs others {d.discount[d.category!='Furniture'].mean():.3f}")
# Is the Central gap explained by discount and product mix?
d["reg"] = d.region
Xr0, nr0 = design_matrix(d, [], ["reg"]); Xr1, nr1 = design_matrix(d, ["discount"], ["reg", "sub_category"])
r0 = OLS(d.m.values, Xr0, nr0, clusters=d.order_id.values).table("cluster")
r1 = OLS(d.m.values, Xr1, nr1, clusters=d.order_id.values).table("cluster")
print("\nRegion effect on line margin, relative to Central (points)")
cmp_ = pd.DataFrame({"unadjusted": r0.coef.filter(like="reg_"), "adjusted (discount + sub-category)": r1.coef.filter(like="reg_"),
                     "adj lo": r1.lo.filter(like="reg_"), "adj hi": r1.hi.filter(like="reg_")})
print(cmp_.round(2).to_string())
print("\nDiscount and mix by region:"); print(d.groupby("region").agg(mean_discount=("discount", "mean"), share_over_30=("discount", lambda s: (s >= .3).mean())).round(3).to_string())

# %%
fig, ax = plt.subplots(figsize=(8.6, 4.4))
dd2 = dd.iloc[::-1].reset_index(drop=True)
for i, r in dd2.iterrows():
    c = BLUE if r.clear_of_zero else GREY
    ax.plot([r.lo, r.hi], [i, i], color=c, lw=2.2, solid_capstyle="butt"); ax.plot(r.gap_pts, i, "o", color=c, ms=6)
ax.axvline(0, color=DARK, lw=1)
ax.set_yticks(range(len(dd2)), [f"{r.comparison}" for _, r in dd2.iterrows()], fontsize=8.5)
ax.set_xlabel("Margin gap in points (Bonferroni-adjusted interval; blue = clear of zero, grey = not distinguishable from zero)")
ax.set_title("Which margin gaps are larger than noise?")
ax.xaxis.label.set_size(8.5)
takeaway(fig, "Business reading: Furniture's margin deficit (about 15 points) is clearly real. Regional and segment differences are within noise at this sample size, so they are not grounds for action on their own. Central is the one to watch (widest gap, heaviest discounting).")
save(fig, "16_group_margin_gaps.svg")

# %% [markdown]
# *Reading it.* Furniture trails Office Supplies and Technology by about 15 points, well outside noise. Technology and
# Office Supplies are indistinguishable. **No regional gap is clear of zero after Bonferroni adjustment**: West minus
# Central (7.1 points) comes closest, its interval just touches zero, and Central's own interval (2.9% to 13.1%) is wide. No
# segment gap is clear either, consistent with the Stage 4 Kruskal-Wallis result on order value (p = 0.585).
#
# The regression adjustments use *unweighted line margins*, which weight every line equally and are pulled down by
# small, heavily discounted lines, so their gaps (about 27 to 32 points for regions) are larger than the aggregate
# margin gaps (about 1 to 7 points) and are not comparable to them. What they do show is direction: holding discount
# and sub-category fixed shrinks the region gaps by about three quarters, and Central is also the region with the
# heaviest discounting (24.1% mean discount, 27.7% of lines at 30% or more, against 3.6% in the West). The Furniture
# gap roughly halves (-10.1 to -5.8) once discount is held fixed but does not disappear, so discounting is a large
# part of the story, not all of it. Both are associations, not proof of cause.

# %% [markdown]
# ## 5. What was deliberately not tested
#
# - **Normality tests (Shapiro, Anderson).** With 10,194 lines they reject for trivial departures. The Q-Q plot and skew/kurtosis are the useful evidence.
# - **Returns by category (chi-square).** Orders can contain several categories, so the groups overlap and the test's independence assumption fails.
# - **Time trend or year-over-year significance.** The order dates are synthetic and 497 lines are future-dated (see Stage 2). A trend test on them would give false precision.
# - **A causal estimate of discounting.** Needs an experiment or a credible natural experiment; neither exists here.
#
# ## 6. Summary of evidence
#
# | Finding | Effect size | Uncertainty | Assumptions that matter |
# |---|---|---|---|
# | Margin differs across discount bands | epsilon-squared 0.47 | all pairs significant after Holm | independence approximate; bootstrap clusters on order |
# | No discount vs over 20%: margin gap | 66.8 points | 95% CI 60.4 to 73.8 (order-clustered) | lines clustered in orders |
# | +10 pts discount vs line margin | -20.3 points | 95% CI -20.8 to -19.8 (cluster-robust, confirmed by order bootstrap) | largely arithmetic (Section 3b); linear form is rough (adj R2 0.81 vs 0.94 free-form); heteroscedastic residuals |
# | Cost as share of list price is stable across discount bands | median deviation under 0.01 | arithmetic prediction within about 1.5 points of observed margin per band | cost is implied, not observed |
# | +10 pts discount vs units per line (basket depth, not demand) | -0.005 units | 95% CI -0.029 to +0.019 | measures units on lines that exist; orders, customers and repeat purchase unobserved |
# | Furniture vs other categories (aggregate margin) | -14.7 points | 95% CI -17.6 to -11.8 | association only; about half remains after holding discount fixed |
# | Regional and segment margin gaps | 1 to 7 points | none clear of zero after Bonferroni | wide intervals; cannot rule out real differences |
#
# The margin results are mostly accounting identities plus an observational association; they size the problem and set break-even limits,
# but they do not show what a policy change would deliver.
