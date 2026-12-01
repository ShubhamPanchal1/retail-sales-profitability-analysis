# %% [markdown]
# # Stage 4.2: Trends, customers, products and regions
#
# **Business questions**
# 1. Is the business growing, and is growth profitable? Is there seasonality?
# 2. Which categories, sub-categories, regions and states make or lose money?
# 3. How concentrated are sales and profit in a few customers and products?
# 4. Are customers repeat buyers, and who is slipping away?
#
# All margins are total profit / total sales. Dates are synthetic (see README), so trends describe
# the dataset, not a real company.

# %%
import sys
sys.path.insert(0, str(ROOT / "src"))
import numpy as np, pandas as pd, matplotlib.pyplot as plt
from eda_common import *
style()
d = load()
d["ym"] = d["order_date"].dt.to_period("M")

# %% [markdown]
# ## 1. Sales and profitability over time

# %%
m = d.groupby("ym").agg(sales=("sales", "sum"), profit=("profit", "sum"))
m["margin_%"] = 100 * m.profit / m.sales
m["sales_3m_avg"] = m.sales.rolling(3).mean()
y = d.groupby("order_year").agg(sales=("sales", "sum"), profit=("profit", "sum"), orders=("order_id", "nunique"))
y["margin_%"] = (100 * y.profit / y.sales).round(2)
y["sales_yoy_%"] = (100 * y.sales.pct_change()).round(2)
y["profit_yoy_%"] = (100 * y.profit.pct_change()).round(2)
y.round(2)

# %%
fig, ax = plt.subplots(2, 1, figsize=(10, 6.2), sharex=True, gridspec_kw={"height_ratios": [2.2, 1]})
x = m.index.to_timestamp()
ax[0].plot(x, m.sales, color=GREY, lw=1, label="Monthly sales")
ax[0].plot(x, m.sales_3m_avg, color=BLUE, lw=2.2, label="3-month average")
ax[0].set_ylabel("Sales"); ax[0].set_title("Monthly sales are seasonal and trending up"); ax[0].legend(loc="upper left")
ax[1].plot(x, m["margin_%"], color=DARK, lw=1.2); ax[1].axhline(0, color=RED, lw=1)
ax[1].set_ylabel("Margin %"); ax[1].set_title("Monthly profit margin (profit / sales)")
fig.tight_layout(); save(fig, "03_monthly_trend.svg")

# %%
season = d.assign(month=d.order_date.dt.month).groupby(["order_year", "month"]).sales.sum().unstack(0)
share = (season / season.sum() * 100)
avg_share = share.mean(axis=1).round(1)
print("Average share of a year's sales by calendar month (%):")
print(avg_share.to_string())
print("\nSep+Nov+Dec share of annual sales, by year (%):")
print((share.loc[[9, 11, 12]].sum()).round(1).to_string())

# %%
fig, ax = plt.subplots(figsize=(7.5, 3.4))
ax.bar(avg_share.index, avg_share.values, color=[BLUE if v > 100/12*1.25 else GREY for v in avg_share.values])
ax.axhline(100/12, color=RED, ls="--", lw=1, label="Even split (8.3% per month)"); ax.legend(loc="upper left")
ax.set_xticks(range(1, 13)); ax.set_xlabel("Calendar month"); ax.set_ylabel("% of annual sales")
ax.set_title("September, November and December carry the largest share of annual sales (mean of 4 years)")
ax.title.set_fontsize(9.5)
fig.tight_layout(); save(fig, "04_seasonality.svg")

# %% [markdown]
# ## 2. Category, sub-category, region and state performance

# %%
cat = d.groupby("category").agg(sales=("sales", "sum"), profit=("profit", "sum"), lines=("row_id", "count"))
cat["margin_%"] = (100 * cat.profit / cat.sales).round(2)
cat["avg_discount_%"] = (100 * d.groupby("category").discount.mean()).round(1)
cat.round(2)

# %%
sub = d.groupby(["category", "sub_category"]).agg(sales=("sales", "sum"), profit=("profit", "sum"), disc=("discount", "mean")).reset_index()
sub["margin"] = 100 * sub.profit / sub.sales
sub = sub.sort_values("profit")
fig, ax = plt.subplots(figsize=(8.5, 5.4))
ax.barh(sub.sub_category, sub.profit, color=[RED if p < 0 else CAT_COLORS[c] for p, c in zip(sub.profit, sub.category)])
for i, (p, mg) in enumerate(zip(sub.profit, sub.margin)):
    ax.text(p + (700 if p >= 0 else -700), i, f"{mg:.1f}%", va="center", ha="left" if p >= 0 else "right", fontsize=8)
ax.axvline(0, color=DARK, lw=1); ax.set_xlabel("Total profit (label = margin)")
ax.set_title("Profit by sub-category (colour = category, red = loss-making)")
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=c, label=k) for k, c in CAT_COLORS.items()] + [Patch(color=RED, label="Loss-making")], loc="lower right")
ax.set_xlim(-30000, 66000)
fig.tight_layout(); save(fig, "05_subcategory_profit.svg")

# %%
reg = d.groupby("region").agg(sales=("sales", "sum"), profit=("profit", "sum"))
reg["margin_%"] = (100 * reg.profit / reg.sales).round(2)
pm = d.pivot_table(index="region", columns="category", values=["profit", "sales"], aggfunc="sum")
mat = (100 * pm["profit"] / pm["sales"]).round(1)
print(reg.round(2)); print("\nMargin % by region x category:"); print(mat)

# %%
fig, ax = plt.subplots(figsize=(6, 3.4))
im = ax.pcolormesh(np.arange(4) - .5, np.arange(5) - .5, mat.values, cmap="RdBu", vmin=-25, vmax=25); ax.invert_yaxis()
ax.set_xticks(range(3), mat.columns); ax.set_yticks(range(4), mat.index); ax.grid(False)
for i in range(4):
    for j in range(3):
        ax.text(j, i, f"{mat.values[i, j]:.1f}%", ha="center", va="center", color="white" if abs(mat.values[i, j]) > 14 else DARK)
ax.set_title("Profit margin by region and category"); fig.colorbar(im, ax=ax, label="Margin %")
fig.tight_layout(); save(fig, "06_region_category_margin.svg")

# %%
st = d.groupby("state_province").agg(sales=("sales", "sum"), profit=("profit", "sum"))
print("States/provinces losing money:", int((st.profit < 0).sum()), "of", len(st))
print("Five largest losses:"); print(st.nsmallest(5, "profit").profit.round(2).to_string())

# %% [markdown]
# ## 3. Concentration: products and customers

# %%
def concentration(s):
    s = s.sort_values(ascending=False); cum = s.cumsum() / s.sum()
    return s, cum
ps, pc = concentration(d.groupby("product_key").sales.sum())
n80 = int((pc < 0.8).sum() + 1)
print(f"Products needed for 80% of sales: {n80} of {len(ps)} ({n80/len(ps):.2%})")
cs, cc = concentration(d.groupby("customer_id").sales.sum())
print(f"Customers needed for 80% of sales: {int((cc<0.8).sum()+1)} of {len(cs)} ({(int((cc<0.8).sum()+1))/len(cs):.2%})")
cp = d.groupby("customer_id").profit.sum().sort_values(ascending=False)
pos = cp[cp > 0]
print(f"Customers with negative total profit: {(cp<0).sum()} of {len(cp)}; their profit {cp[cp<0].sum():,.2f}")
top20 = cp.head(int(np.ceil(len(cp)*.2))).sum()  # 161 customers, the same group as SQL NTILE(5) quintile 1
print(f"Top 20% of customers by profit hold {top20/cp.sum():.1%} of net profit (SQL Q27 quintile 1: 81.45%)")

# %%
fig, ax = plt.subplots(figsize=(6.5, 4.2))
ax.plot(np.arange(1, len(pc)+1)/len(pc)*100, pc*100, color=BLUE, lw=2, label="Products")
ax.plot(np.arange(1, len(cc)+1)/len(cc)*100, cc*100, color=DARK, lw=2, label="Customers")
ax.axhline(80, color=RED, ls="--", lw=1); ax.set_xlabel("% of products / customers (largest first)"); ax.set_ylabel("Cumulative % of sales")
ax.set_title("Sales concentration (Pareto curves)"); ax.legend(loc="lower right")
fig.tight_layout(); save(fig, "08_pareto_products_customers.svg")

# %% [markdown]
# ## 4. Customer purchasing behaviour

# %%
orders = d.groupby(["customer_id", "order_id"]).agg(val=("sales", "sum"), date=("order_date", "min")).reset_index()
per = orders.groupby("customer_id").agg(n_orders=("order_id", "nunique"), total=("val", "sum"), first=("date", "min"), last=("date", "max"))
print(per.n_orders.describe().round(2))
print("\nOrders per customer (share of customers, %):")
print((100 * per.n_orders.clip(upper=12).value_counts(normalize=True).sort_index()).round(1).to_string())
seg = d.drop_duplicates("order_id").merge(orders.groupby("order_id").val.sum().rename("order_value"), on="order_id")
print("\nMedian vs mean order value:", round(seg.order_value.median(), 2), round(seg.order_value.mean(), 2))

# %%
by_year = d.groupby(["customer_id", "order_year"]).size().reset_index()
first_year = by_year.groupby("customer_id").order_year.min()
act = by_year.assign(first=by_year.customer_id.map(first_year))
act["type"] = np.where(act.order_year == act["first"], "New", "Returning")
cust_mix = act.groupby(["order_year", "type"]).customer_id.nunique().unstack(fill_value=0)
fig, ax = plt.subplots(1, 2, figsize=(11, 3.8))
ax[0].hist(per.n_orders, bins=np.arange(0.5, per.n_orders.max()+1.5), color=BLUE, rwidth=.85)
ax[0].set_xlabel("Orders per customer (4 years)"); ax[0].set_ylabel("Customers"); ax[0].set_title("Most customers order repeatedly")
cust_mix.plot(kind="bar", stacked=True, ax=ax[1], color={"New": GREY, "Returning": BLUE}); ax[1].set_xlabel("Year"); ax[1].set_ylabel("Active customers")
ax[1].set_title("Active customers: new vs returning"); ax[1].tick_params(axis="x", rotation=0)
ax[1].set_ylim(0, 820); ax[1].legend(title="", ncol=2, loc="upper left")
ax[0].set_xticks(range(1, per.n_orders.max()+1, 2))
fig.tight_layout(); save(fig, "09_customer_behaviour.svg")
cust_mix

# %%
# Segment comparison at order grain, with a nonparametric test (order values are skewed)
from scipy import stats
ov = d.merge(d.groupby("order_id").sales.sum().rename("order_value"), on="order_id").drop_duplicates("order_id")
g = [ov.loc[ov.segment == s, "order_value"] for s in ["Consumer", "Corporate", "Home Office"]]
print(ov.groupby("segment").order_value.agg(["count", "median", "mean"]).round(2))
print("Kruskal-Wallis across segments: H=%.2f, p=%.3f" % stats.kruskal(*g))
seg_m = d.groupby("segment").apply(lambda x: margin(x), include_groups=False).round(2)
print("\nSegment margin %:"); print(seg_m)

# Are the segment margin differences distinguishable from noise? Bootstrap whole orders (the
# unit that is sampled), 2,000 resamples, seed fixed for reproducibility.
rng = np.random.default_rng(42)
ol = d.groupby(["segment", "order_id"]).agg(s=("sales", "sum"), p=("profit", "sum")).reset_index()
ci = {}
for sname, grp in ol.groupby("segment"):
    s_, p_ = grp.s.values, grp.p.values
    idx = rng.integers(0, len(grp), (2000, len(grp)))
    b = 100 * p_[idx].sum(1) / s_[idx].sum(1)
    ci[sname] = np.percentile(b, [2.5, 97.5]).round(2)
print("\n95% bootstrap interval for margin % by segment:"); print(pd.DataFrame(ci, index=["low", "high"]).T)

# %% [markdown]
# ## 5. Shipping and returns

# %%
ship = d.drop_duplicates("order_id").groupby("ship_mode").ship_lag_days.agg(["count", "mean"]).round(2)
ret = d.drop_duplicates("order_id").is_returned.mean()
print(ship); print(f"\nReturned orders: {ret:.1%} of orders")
print("Margin of returned vs kept lines (returns are not netted in the source):",
      round(margin(d[d.is_returned == 1]), 2), round(margin(d[d.is_returned == 0]), 2))

# %% [markdown]
# ## Findings and business interpretation
#
# | # | Finding (from the outputs above) | Interpretation | Confidence |
# |---|---|---|---|
# | 1 | Sales fell 4.3% in 2024, then grew 29.8% (2025) and 21.4% (2026). Margin moved 10.5% → 13.1% → 13.5% → 12.9%. | Profit grew faster than sales in 2024 and 2025 because margin improved; in 2026 margin slipped 0.6 points, so profit grew slower than sales. 2026 includes 497 future-dated lines (Stage 3, Q32: excluding them lifts the margin only from 12.56% to 12.69%). | Moderate: dates are synthetic |
# | 2 | September, November and December hold 13.5%, 15.2% and 14.5% of an average year's sales (about 43%); January and February together hold about 6.5%. | Strong Q4 and September peaks, a weak start of the year. Staffing, inventory and promotions should be planned around this shape. The Sep+Nov+Dec share fell from 47% (2023) to 39% (2026), so sales are broadening across the year. | Moderate: 4 years only |
# | 3 | Furniture earns a 2.6% margin against 17.2% (Office Supplies) and 17.5% (Technology) on similar sales. Tables (-8.5%), Bookcases (-3.1%) and Supplies (-2.5%) lose money overall. | Furniture is the structural profit problem; it is a pricing and discount question rather than a volume one (tested in notebook 3). | High |
# | 4 | Central has the lowest margin (7.9%), but only its Furniture line loses money (-1.7%); Central Technology earns 19.8%. | Central's weakness is not region-wide; it is a Furniture and discount issue inside the region. Twelve of 59 states/provinces lose money overall; Texas, Ohio and Pennsylvania are the largest losses. | High on the numbers, cause untested |
# | 5 | 22.5% of products give 80% of sales, but sales are much less concentrated across customers (49% of customers give 80%). Profit is more concentrated: the best 20% of customers (161) hold 81.4% of net profit, while 159 customers (19.8%) lose 71,545 in total. | Revenue is broad-based but profit is not. Customer profitability, not customer size, is the lever. For example the largest customer by sales (Sean Miller, Q06) has a negative profit. | High |
# | 6 | The median customer placed 6 orders; only 1.5% bought once. New customers per year fell 605 → 131 → 57 → 11. | The business is retention-led. Almost all growth comes from the existing 804-customer base, and acquisition has dried up in this file. This can be a real acquisition problem or an artefact of how the sample was built; it cannot be told apart from this data. | Moderate |
# | 7 | Order value (Kruskal-Wallis p = 0.585) does not differ by segment, and the 95% bootstrap intervals for segment margin overlap heavily (Consumer 8.8–14.4%, Corporate 10.1–16.3%, Home Office 9.9–17.8%). | The ranking Home Office > Corporate > Consumer in margin is **not statistically reliable**. Segment is a poor basis for targeting. | High |
# | 8 | Shipping modes behave as named (Same Day 0.05 days, Standard Class 5.0 days); 5.8% of orders are returned. Returned orders have a similar margin (12.9%) to kept orders (12.5%). | No delivery or returns red flag. The source does not say whether sales and profit already net out returns, so returns were not subtracted. | Moderate |
#
# ## Limitations
# - Time findings (1, 2, 6) rest on a synthetic four-year timeline; treat them as properties of the file.
# - All comparisons are descriptive. Nothing here shows what *caused* a margin difference.
# - Bootstrap resamples whole orders (the sampled unit); it assumes orders are independent.
