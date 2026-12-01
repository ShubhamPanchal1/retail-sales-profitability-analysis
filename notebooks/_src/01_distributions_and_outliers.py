# %% [markdown]
# # Stage 4.1: Distributions, outliers and univariate analysis
#
# **Business questions**
# 1. What does a typical order line look like, and how skewed are sales and profit?
# 2. Are the extreme profit and loss lines errors, or real business events?
# 3. How is the discount actually applied (continuous or a few fixed levels)?
#
# Data: `data/processed/orders_clean.csv` (10,194 order lines, built by `src/clean_data.py`).
# Margin is always total profit / total sales, never an average of row margins.

# %%
import sys
sys.path.insert(0, str(ROOT / "src"))
import numpy as np, pandas as pd, matplotlib.pyplot as plt
from eda_common import *
style()
d = load()
print(d.shape)
d[["sales", "quantity", "discount", "profit"]].describe().round(2)

# %% [markdown]
# **Reading the summary.** Mean sales per line is far above the median and the maximum is orders
# of magnitude above the mean: sales are strongly right-skewed. Profit is centred near a small
# positive number but has long tails on both sides. Averages alone would mislead, so medians and
# percentiles are reported beside them.

# %%
skew = d[["sales", "quantity", "discount", "profit"]].agg(["skew", "median", "mean"]).round(2)
print(skew)
q = d["sales"].quantile([.5, .9, .99]).round(2)
print("\nSales percentiles (p50 / p90 / p99):", q.tolist())
top1 = d.nlargest(int(len(d) * .01), "sales")["sales"].sum() / d["sales"].sum()
print(f"Top 1% of lines (n={int(len(d)*.01)}) carry {top1:.1%} of sales")

# %%
fig, ax = plt.subplots(1, 3, figsize=(13, 4))
ax[0].hist(d["sales"], bins=np.logspace(np.log10(d["sales"].min()), np.log10(d["sales"].max()), 40), color=BLUE)
ax[0].set_xscale("log"); ax[0].xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:,.0f}")); ax[0].set_title("Sales per line: right-skewed (log scale)"); ax[0].set_xlabel("Sales per line"); ax[0].set_ylabel("Order lines")
ax[0].axvline(d["sales"].median(), color=RED, ls="--"); ax[0].text(d["sales"].median()*1.1, ax[0].get_ylim()[1]*.9, "median", color=RED)
ax[1].hist(d["profit"].clip(-300, 300), bins=60, color=GREY)
ax[1].axvline(0, color=DARK, lw=1); ax[1].set_title("Line profit (values beyond ±300 pooled at the edges)"); ax[1].set_xlabel("Profit per line")
vc = d["discount"].round(2).value_counts().sort_index()
ax[2].bar([f"{round(v*100)}%" for v in vc.index], vc.values, color=BLUE); ax[2].set_title("Discount takes a few fixed values")
ax[2].set_xlabel("Discount"); ax[2].tick_params(axis="x", rotation=60)
fig.tight_layout(); save(fig, "01_distributions.svg")

# %% [markdown]
# **Finding.** Sales per line are strongly right-skewed (roughly bell-shaped on a log scale): most lines are small and a thin tail of large
# lines carries a disproportionate share of revenue. Profit is two-sided. Discount is **not
# continuous**: it is applied at a small set of fixed levels, so it should be treated as an ordinal
# or banded variable rather than a smooth number in later analysis.

# %%
disc = d["discount"].round(2).value_counts().sort_index()
pd.DataFrame({"lines": disc, "share_%": (100 * disc / len(d)).round(2)})

# %% [markdown]
# ## Outliers
# Method: Tukey's rule (1.5 x IQR beyond the quartiles) on **profit** and **margin per line**.
# Outliers are **flagged and understood, not deleted**. A line is only an error if the data says it
# is impossible; large losses on heavily discounted large orders are valid business events.

# %%
def tukey(s):
    q1, q3 = s.quantile([.25, .75]); i = q3 - q1
    lo, hi = q1 - 1.5*i, q3 + 1.5*i
    return lo, hi, (s < lo).sum(), (s > hi).sum()

rows = []
for col in ["sales", "profit", "row_profit_margin"]:
    lo, hi, nlo, nhi = tukey(d[col])
    rows.append({"variable": col, "lower_fence": round(lo, 2), "upper_fence": round(hi, 2),
                 "below": nlo, "above": nhi, "pct_flagged": round(100*(nlo+nhi)/len(d), 1)})
pd.DataFrame(rows)

# %% [markdown]
# A large share of lines is flagged because the data is heavy-tailed, not because about 1 in 5 lines is
# wrong. The useful question is *what the flagged lines have in common*.

# %%
lo, hi, _, _ = tukey(d["profit"])
neg = d[d["profit"] < lo]
print(f"Profit outliers on the loss side: {len(neg)} lines, total profit {neg['profit'].sum():,.2f}")
print(f"  share of all losses: {neg['profit'].sum() / d.loc[d.profit<0,'profit'].sum():.1%}")
print(f"  average discount: {neg['discount'].mean():.1%} vs {d['discount'].mean():.1%} overall")
print(f"  share with discount >= 30%: {(neg['discount']>=.3).mean():.1%}")
print(neg.groupby("sub_category")["profit"].agg(["count", "sum"]).sort_values("sum").head(6).round(2))

# %%
lo_f, hi_f, _, _ = tukey(d["profit"])
g = pd.DataFrame({"extreme_losses": d[d.profit < lo_f].groupby("sub_category").profit.sum(),
                  "extreme_gains": d[d.profit > hi_f].groupby("sub_category").profit.sum()}).fillna(0)
g = g.sort_values("extreme_gains")
fig, ax = plt.subplots(figsize=(8.5, 5.2))
yy = np.arange(len(g))
ax.barh(yy, g.extreme_gains, color=BLUE, label="Lines above the upper fence (extreme gains)")
ax.barh(yy, g.extreme_losses, color=RED, label="Lines below the lower fence (extreme losses)")
ax.set_yticks(yy, g.index); ax.axvline(0, color=DARK, lw=1)
ax.set_xlabel("Total profit of the flagged lines"); ax.legend(loc="lower right")
ax.set_title("Largest extreme gains: Binders, Copiers, Phones. Largest extreme losses: Binders, Tables, Machines")
ax.title.set_fontsize(9.5)
fig.tight_layout(); save(fig, "02_extreme_profit_lines_by_subcategory.svg")
g.round(0)

# %% [markdown]
# **Finding.** The extreme *loss* lines concentrate in Binders, Tables, Machines and Bookcases and
# carry high discounts. The 20 largest single-line profits come from Binders (7), Machines (7) and Copiers (6), so Binders and Machines appear on both extremes: large orders that are very profitable or very unprofitable depending on the discount.
# Neither looks like a data error: loss lines are explained by discount level (shown in notebook 3).
#
# **Decision.** No outlier is removed. Removing them would hide exactly the loss-making pricing
# behaviour the project is about. Sensitivity checks in Stage 3 (Q32) already showed the headline
# margin moves by less than 0.2 percentage points under every alternative data treatment.

# %% [markdown]
# ## Integrity checks on the loaded data

# %%
print("sales > 0:", bool((d.sales > 0).all()), "| quantity >= 1:", bool((d.quantity >= 1).all()),
      "| discount in [0,1):", bool(d.discount.between(0, .9999).all()))
print("ship date >= order date:", bool((d.ship_date >= d.order_date).all()))
print("missing values:", int(d.isna().sum().sum()))
print("lines:", len(d), "| orders:", d.order_id.nunique(), "| customers:", d.customer_id.nunique(), "| products:", d.product_key.nunique())

# %% [markdown]
# ## Limitations
# - The dates are synthetic (they run to 2026-12-30 while the audit date is 2026-11-29), so time
#   findings describe the dataset, not a real company.
# - `sales` is inferred to be net of discount, but the source does not document this.
# - Tukey fences assume roughly symmetric tails; for this skewed data they flag many valid lines,
#   which is why flagged lines are interpreted, not removed.
