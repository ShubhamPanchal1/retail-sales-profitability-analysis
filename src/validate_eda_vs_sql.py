"""Stage 4 validation: recompute key figures in pandas and compare with the SQL results.

Python side : data/processed/orders_clean.csv (pandas, no SQL involved).
SQL side    : reports/query_results/Q##.csv (the saved output of the Stage 3 queries).
A figure passes when it is within half a unit of the SQL rounding (0.005 for 2-decimal
values, 0.00005 for 4-decimal correlations); counts must match exactly.

Run from the repository root:  python src/validate_eda_vs_sql.py
Writes reports/eda_validation.md and exits non-zero if any check fails.
"""
import sys
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from eda_common import load

QR = ROOT / "reports" / "query_results"
d = load()
sql = lambda q: pd.read_csv(QR / f"{q}.csv")
checks = []


def check(name, query, py, sq, tol=0.005):
    ok = abs(float(py) - float(sq)) <= tol + 1e-9
    checks.append((name, query, py, sq, ok))


def pct(a, b): return 100 * a / b

# Q01 headline KPIs
q = sql("Q01").iloc[0]
check("order lines", "Q01", len(d), q.order_lines, 0)
check("orders", "Q01", d.order_id.nunique(), q.orders, 0)
check("customers", "Q01", d.customer_id.nunique(), q.customers, 0)
check("products (product_key)", "Q01", d.product_key.nunique(), q.products, 0)
check("units sold", "Q01", d.quantity.sum(), q.units_sold, 0)
check("total sales", "Q01", d.sales.sum(), q.total_sales)
check("total profit", "Q01", d.profit.sum(), q.total_profit)
check("margin %", "Q01", pct(d.profit.sum(), d.sales.sum()), q.profit_margin_pct)

# Q02 / Q03 / Q04 group totals
for qn, col, key in [("Q02", "category", "category"), ("Q03", "region", "region"), ("Q04", "segment", "segment")]:
    g = d.groupby(col).agg(s=("sales", "sum"), p=("profit", "sum"))
    for _, r in sql(qn).iterrows():
        k = r[key]
        check(f"{col} {k}: sales", qn, g.loc[k, "s"], r.sales)
        check(f"{col} {k}: profit", qn, g.loc[k, "p"], r.profit)
        check(f"{col} {k}: margin %", qn, pct(g.loc[k, "p"], g.loc[k, "s"]), r.profit_margin_pct)

# Q09 yearly
y = d.groupby("order_year").agg(s=("sales", "sum"), p=("profit", "sum"), o=("order_id", "nunique"))
for _, r in sql("Q09").iterrows():
    yr = int(r.order_year)
    check(f"{yr}: sales", "Q09", y.loc[yr, "s"], r.sales)
    check(f"{yr}: profit", "Q09", y.loc[yr, "p"], r.profit)
    check(f"{yr}: orders", "Q09", y.loc[yr, "o"], r.orders, 0)
    check(f"{yr}: future-dated lines", "Q09", d[d.order_year == yr].is_future_dated_order.sum(), r.future_dated_lines, 0)

# Q11 discount bands
bands = {"1. No discount": d.discount == 0, "2. Up to 20%": (d.discount > 0) & (d.discount <= .2),
         "3. 21% to 40%": (d.discount > .2) & (d.discount <= .4), "4. Over 40%": d.discount > .4}
for _, r in sql("Q11").iterrows():
    g = d[bands[r.discount_band]]
    check(f"{r.discount_band}: lines", "Q11", len(g), r.order_lines, 0)
    check(f"{r.discount_band}: margin %", "Q11", pct(g.profit.sum(), g.sales.sum()), r.profit_margin_pct)
    check(f"{r.discount_band}: loss-making lines %", "Q11", 100 * (g.profit < 0).mean(), r.loss_making_lines_pct)

# Q13 return rate by category (orders containing the category)
ro = d.drop_duplicates("order_id").set_index("order_id").is_returned
for _, r in sql("Q13").iterrows():
    ids = d.loc[d.category == r.category, "order_id"].unique()
    check(f"{r.category}: orders with category", "Q13", len(ids), r.orders_with_category, 0)
    check(f"{r.category}: returned orders", "Q13", ro.loc[ids].sum(), r.returned_orders, 0)

# Q15 customers above the average customer
cs = d.groupby("customer_id").sales.sum()
above = cs[cs > cs.mean()]
q = sql("Q15").iloc[0]
check("customers above average", "Q15", len(above), q.customers_above_average, 0)
check("their share of sales %", "Q15", pct(above.sum(), cs.sum()), q.pct_of_sales)

# Q16 loss-making states/provinces
st = d.groupby(["country", "state_province"]).profit.sum()
check("states/provinces with negative profit", "Q16", (st < 0).sum(), len(sql("Q16")), 0)

# Q20 monthly sales (48 months)
m = d.groupby(d.order_date.dt.strftime("%Y-%m")).sales.sum()
q20 = sql("Q20")
check("months in series", "Q20", len(m), len(q20), 0)
check("max abs monthly sales difference", "Q20", max(abs(m.loc[r.year_month] - r.sales) for _, r in q20.iterrows()), 0)
check("final cumulative sales", "Q20", m.sum(), q20.cumulative_sales.iloc[-1])

# Q21 year-over-year growth
yo = d.groupby("order_year").sales.sum().pct_change() * 100
for _, r in sql("Q21").dropna(subset=["sales_yoy_pct"]).iterrows():
    check(f"{int(r.order_year)}: sales YoY %", "Q21", yo.loc[int(r.order_year)], r.sales_yoy_pct)

# Q24 sub-category profit
sp = d.groupby("sub_category").profit.sum()
q24 = sql("Q24")
check("sub-categories ranked", "Q24", len(sp), len(q24), 0)
check("max abs sub-category profit difference", "Q24", max(abs(sp[r.sub_category] - r.profit) for _, r in q24.iterrows()), 0)

# Q26 Pareto: products needed for 80% of sales
ps = d.groupby("product_key").sales.sum().sort_values(ascending=False)
cum = ps.cumsum() / ps.sum()
n_a = int((cum.shift(fill_value=0) < 0.8).sum())          # product that crosses 80% is included
q26 = sql("Q26").set_index("abc_class")
check("class A products", "Q26", n_a, q26.loc["A", "products"], 0)
check("class A share of sales %", "Q26", 100 * cum.iloc[n_a - 1], q26.loc["A", "pct_of_sales"])

# Q27 customer profit quintiles (NTILE(5): extra rows go to the first buckets; ties by customer_id)
cp = d.groupby("customer_id").profit.sum().reset_index().sort_values(["profit", "customer_id"], ascending=[False, True])
n = len(cp); base, extra = divmod(n, 5)
sizes = [base + (1 if i < extra else 0) for i in range(5)]
cp["q"] = np.repeat(np.arange(1, 6), sizes)
for _, r in sql("Q27").iterrows():
    g = cp[cp.q == r.profit_quintile]
    check(f"quintile {int(r.profit_quintile)}: customers", "Q27", len(g), r.customers, 0)
    check(f"quintile {int(r.profit_quintile)}: profit", "Q27", g.profit.sum(), r.profit)

# Q30 correlations (4 decimals)
for _, r in sql("Q30").iterrows():
    g = d if r.category == "All categories" else d[d.category == r.category]
    check(f"{r.category}: corr(discount, margin)", "Q30", g.discount.corr(g.row_profit_margin), r.corr_discount_vs_margin, 0.00005)
    check(f"{r.category}: corr(discount, profit)", "Q30", g.discount.corr(g.profit), r.corr_discount_vs_profit, 0.00005)

# Q31 new vs returning customers
first = d.groupby("customer_id").order_year.min()
for _, r in sql("Q31").iterrows():
    yr = int(r.order_year); act = d[d.order_year == yr].customer_id.unique()
    new = int((first.loc[act] == yr).sum())
    check(f"{yr}: active customers", "Q31", len(act), r.active_customers, 0)
    check(f"{yr}: new customers", "Q31", new, r.new_customers, 0)

# Q34 share of losses on discounts >= 30%
loss = d[d.profit < 0]
q34 = sql("Q34"); tot = q34[q34.sub_category == "ALL SUB-CATEGORIES"].iloc[0]
check("total losses", "Q34", loss.profit.sum(), tot.total_losses)
check("losses on discounts >= 30%", "Q34", loss[loss.discount >= .3].profit.sum(), tot.losses_on_discounts_30pct_plus)
check("share of losses from >= 30% discounts %", "Q34", pct(loss[loss.discount >= .3].profit.sum(), loss.profit.sum()), tot.pct_of_losses_from_30pct_plus)

# report
passed = sum(c[4] for c in checks)
lines = ["# Stage 4 validation: Python (pandas) versus SQL", "",
         "Python recomputes each figure from `data/processed/orders_clean.csv`; SQL values are the saved Stage 3 outputs in `reports/query_results/`. "
         "A check passes when the values agree within half a unit of the SQL rounding (counts must match exactly).", "",
         f"**Result: {passed} of {len(checks)} checks passed.**", "",
         "| Check | SQL query | Python | SQL | Result |", "|---|---|---|---|---|"]
for name, qn, py, sq, ok in checks:
    fmt = lambda v: f"{v:,.4f}" if isinstance(v, (float, np.floating)) and abs(v) < 5 and v != int(v) else (f"{v:,.2f}" if isinstance(v, (float, np.floating)) else f"{int(v):,}")
    lines.append(f"| {name} | {qn} | {fmt(py)} | {fmt(sq)} | {'pass' if ok else '**FAIL**'} |")
lines += ["", "## Scope and limits", "",
          "- Not independently re-implemented in Python: the RFM segmentation (Q28), the window-function moving average and running total (Q20, beyond the final cumulative figure), and the per-product loss ranking (Q29). These were validated in Stage 3 against a separate pandas implementation (`reports/sql_validation.md`).",
          "- The Python and SQL checks read the same cleaned file, so this check confirms the *calculations* agree; it does not re-test the cleaning (see `reports/cleaning_verification.md`).",
          "- Statistical tests in the notebooks (Spearman, Kruskal-Wallis, bootstrap) have no SQL counterpart; SQLite lacks those functions."]
(ROOT / "reports" / "eda_validation.md").write_text("\n".join(lines) + "\n")
print(f"{passed}/{len(checks)} checks passed")
for c in checks:
    if not c[4]: print("FAIL:", c[:4])
sys.exit(0 if passed == len(checks) else 1)
