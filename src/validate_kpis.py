"""Stage 6 validation: every business KPI is recomputed by independent routes and compared.

Routes
  KPI   the aggregate tables written by src/build_kpis.py (reports/kpis/*.csv)
  SQL   plain SQL on the base tables of the Stage 3 database (not the v_sales view)
  CSV   pandas on data/processed/orders_clean.csv (never touches the database)
  S3    the saved Stage 3 SQL results (reports/query_results/Q*.csv)
  MODEL the Power BI model CSVs (powerbi/data), re-joined the way the relationships will filter them,
        with the DAX measures re-implemented in pandas

Run from the repository root:  python src/validate_kpis.py
Writes reports/kpi_validation.md (including the expected dashboard values) and exits non-zero on failure.
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "processed" / "superstore.db"
CLEAN = ROOT / "data" / "processed" / "orders_clean.csv"
KPI = ROOT / "reports" / "kpis"
S3 = ROOT / "reports" / "query_results"
MODEL = ROOT / "powerbi" / "data"

rows: list[tuple] = []


def check(name: str, a, b, tol: float = 1e-6, note: str = "") -> None:
    ok = bool(abs(float(a) - float(b)) <= tol)
    rows.append((name, float(a), float(b), tol, ok, note))


def kpi(name: str) -> pd.DataFrame:
    return pd.read_csv(KPI / f"{name}.csv")


def main() -> None:
    for p in (DB, CLEAN, MODEL / "fact_sales.csv"):
        if not p.exists():
            sys.exit(f"Missing {p}. Run: python src/clean_data.py && python src/build_database.py && "
                     "python src/build_kpis.py && python src/build_powerbi_model.py")
    con = sqlite3.connect(DB)
    q = lambda s: pd.read_sql(s, con)                       # noqa: E731
    d = pd.read_csv(CLEAN, parse_dates=["order_date"])
    d["yr"] = d["order_date"].dt.year

    # ---- 1. headline: KPI vs SQL vs CSV vs Stage 3 Q01 ---------------------------------------
    h = kpi("01_headline").iloc[0]
    s = q("""SELECT SUM(sales) s, SUM(profit) p, COUNT(DISTINCT order_id) o, COUNT(*) l, SUM(quantity) u
             FROM order_lines""").iloc[0]
    cust = q("SELECT COUNT(DISTINCT customer_id) c FROM order_lines").iloc[0, 0]
    q01 = pd.read_csv(S3 / "Q01.csv").iloc[0]
    check("Revenue: KPI vs SQL", h.sales, s.s, 1e-6)
    check("Revenue: KPI vs CSV", h.sales, d.sales.sum(), 1e-6)
    check("Revenue: KPI vs Stage 3 Q01 (2 dp)", h.sales, q01.total_sales, 0.005)
    check("Profit: KPI vs SQL", h.profit, s.p, 1e-6)
    check("Profit: KPI vs CSV", h.profit, d.profit.sum(), 1e-6)
    check("Profit: KPI vs Stage 3 Q01 (2 dp)", h.profit, q01.total_profit, 0.005)
    check("Profit margin %: KPI vs SQL ratio of totals", h.profit_margin_pct, 100 * s.p / s.s, 1e-3)
    check("Profit margin %: KPI vs Stage 3 Q01", h.profit_margin_pct, q01.profit_margin_pct, 0.005)
    check("Orders: KPI vs SQL", h.orders, s.o)
    check("Orders: KPI vs CSV", h.orders, d.order_id.nunique())
    check("Customers: KPI vs SQL", h.customers, cust)
    check("Customers: KPI vs Stage 3 Q01", h.customers, q01.customers)
    check("Average order value: KPI vs SQL sales/orders", h.avg_order_value, s.s / s.o, 1e-6)
    # AOV computed the long way: add lines to orders first, then average the orders
    check("Average order value: KPI vs mean of order totals", h.avg_order_value, d.groupby("order_id").sales.sum().mean(), 1e-6)
    check("Units: KPI vs SQL", h.units, s.u)

    # ---- 2. yearly and year-over-year ---------------------------------------------------------
    y = kpi("02_yearly_yoy").set_index("order_year")
    q21 = pd.read_csv(S3 / "Q21.csv").set_index("order_year")
    sql_y = q("""SELECT CAST(strftime('%Y', o.order_date) AS INT) yr, SUM(ol.sales) s, SUM(ol.profit) p,
                        COUNT(DISTINCT o.order_id) o, COUNT(DISTINCT ol.customer_id) c
                 FROM order_lines ol JOIN orders o ON o.order_id = ol.order_id GROUP BY yr""").set_index("yr")
    for yr in y.index:
        check(f"{yr} sales: KPI vs SQL", y.loc[yr, "sales"], sql_y.loc[yr, "s"], 1e-6)
        check(f"{yr} profit: KPI vs SQL", y.loc[yr, "profit"], sql_y.loc[yr, "p"], 1e-6)
        check(f"{yr} orders: KPI vs SQL", y.loc[yr, "orders"], sql_y.loc[yr, "o"])
        check(f"{yr} customers: KPI vs SQL", y.loc[yr, "customers"], sql_y.loc[yr, "c"])
        check(f"{yr} sales: KPI vs CSV", y.loc[yr, "sales"], d.loc[d.yr == yr, "sales"].sum(), 1e-6)
        if yr > y.index.min():
            check(f"{yr} sales YoY %: KPI vs Stage 3 Q21", y.loc[yr, "sales_yoy_pct"], q21.loc[yr, "sales_yoy_pct"], 0.005)
            check(f"{yr} profit YoY %: KPI vs Stage 3 Q21", y.loc[yr, "profit_yoy_pct"], q21.loc[yr, "profit_yoy_pct"], 0.005)
            prev = sql_y.loc[yr - 1]
            check(f"{yr} orders YoY %: KPI vs SQL", y.loc[yr, "orders_yoy_pct"], 100 * (sql_y.loc[yr, "o"] / prev.o - 1), 1e-3)
    check("2026 future-dated lines: KPI vs SQL", y.loc[2026, "future_dated_lines"],
          q("SELECT COUNT(*) n FROM order_lines ol JOIN orders o USING(order_id) WHERE o.is_future_dated_order = 1").iloc[0, 0])

    # ---- 3. customers: repeat purchase and retention -----------------------------------------
    rep = kpi("03a_repeat_purchase").iloc[0]
    per = q("SELECT customer_id, COUNT(DISTINCT order_id) n FROM order_lines GROUP BY customer_id")
    check("Repeat customers: KPI vs SQL", rep.repeat_customers, (per.n >= 2).sum())
    check("Repeat purchase rate %: KPI vs CSV", rep.repeat_purchase_rate_pct,
          100 * (d.groupby("customer_id").order_id.nunique() >= 2).mean(), 1e-4)
    ret = kpi("03b_retention_by_year").set_index("order_year")
    q31 = pd.read_csv(S3 / "Q31.csv").set_index("order_year")
    sets = {yr: set(d.loc[d.yr == yr, "customer_id"]) for yr in sorted(d.yr.unique())}
    for yr in ret.index:
        check(f"{yr} new customers: KPI vs Stage 3 Q31", ret.loc[yr, "new_customers"], q31.loc[yr, "new_customers"])
        check(f"{yr} returning customers: KPI vs Stage 3 Q31", ret.loc[yr, "returning_customers"], q31.loc[yr, "returning_customers"])
        check(f"{yr} returning sales %: KPI vs Stage 3 Q31", ret.loc[yr, "returning_sales_pct"], q31.loc[yr, "returning_sales_pct"], 0.005)
        if yr - 1 in sets:
            kept = len(sets[yr] & sets[yr - 1])
            check(f"{yr} retained customers: KPI vs CSV sets", ret.loc[yr, "retained_customers"], kept)
            check(f"{yr} retention %: KPI vs CSV sets", ret.loc[yr, "retention_rate_pct"], 100 * kept / len(sets[yr - 1]), 1e-4)

    # ---- 4. returns -------------------------------------------------------------------------
    r = kpi("04a_returns_overall").iloc[0]
    sql_r = q("SELECT (SELECT COUNT(*) FROM order_returns) r, (SELECT COUNT(*) FROM orders) o").iloc[0]
    check("Returned orders: KPI vs SQL", r.returned_orders, sql_r.r)
    check("Return rate %: KPI vs SQL", r.return_rate_pct, 100 * sql_r.r / sql_r.o, 1e-4)
    q19 = pd.read_csv(S3 / "Q19.csv").set_index("order_status")
    check("Sales in returned orders: KPI vs Stage 3 Q19", r.sales_in_returned_orders, q19.loc["Returned", "sales"], 0.005)
    q13 = pd.read_csv(S3 / "Q13.csv").set_index("category")
    for c, v in kpi("04b_returns_by_category").set_index("category").iterrows():
        check(f"Return rate % {c}: KPI vs Stage 3 Q13", v.return_rate_pct, q13.loc[c, "return_rate_pct"], 0.005)

    # ---- 5. discounts ------------------------------------------------------------------------
    q11 = pd.read_csv(S3 / "Q11.csv")
    q11["band"] = ["No discount", "1-20%", "21-40%", "Over 40%"]
    q11 = q11.set_index("band")
    for bnd, v in kpi("05a_discount_bands").set_index("discount_band").iterrows():
        check(f"Band {bnd} sales: KPI vs Stage 3 Q11", v.sales, q11.loc[bnd, "sales"], 0.005)
        check(f"Band {bnd} margin %: KPI vs Stage 3 Q11", v.profit_margin_pct, q11.loc[bnd, "profit_margin_pct"], 0.005)
        check(f"Band {bnd} loss-making lines %: KPI vs Stage 3 Q11", v.loss_making_lines_pct, q11.loc[bnd, "loss_making_lines_pct"], 0.005)
    dsc = kpi("05b_discount_overall").iloc[0]
    sql_d = q("SELECT SUM(discount_amount) da, SUM(sales_before_discount) lp FROM order_lines").iloc[0]
    check("Average discount % (list-weighted): KPI vs SQL", dsc.avg_discount_pct_list_weighted, 100 * sql_d.da / sql_d.lp, 1e-4)
    q8 = pd.read_csv(S3 / "Q08.csv").set_index("line_result")
    check("Total losses on loss-making lines: KPI vs Stage 3 Q08", dsc.total_losses_all_lines, q8.loc["Loss-making", "profit"], 0.005)
    q34 = pd.read_csv(S3 / "Q34.csv").set_index("sub_category")
    check("Losses on discounts of 30%+: KPI vs Stage 3 Q34", dsc.loss_on_lines_with_discount_30pct_plus,
          q34.loc["ALL SUB-CATEGORIES", "losses_on_discounts_30pct_plus"], 0.005)

    # ---- 6. products and regions -----------------------------------------------------------
    q02 = pd.read_csv(S3 / "Q02.csv").set_index("category")
    for c, v in kpi("06a_category").set_index("category").iterrows():
        check(f"Category {c} profit: KPI vs Stage 3 Q02", v.profit, q02.loc[c, "profit"], 0.005)
        check(f"Category {c} margin %: KPI vs Stage 3 Q02", v.profit_margin_pct, q02.loc[c, "profit_margin_pct"], 0.005)
    q24 = pd.read_csv(S3 / "Q24.csv").set_index("sub_category")
    for sc, v in kpi("06b_subcategory").set_index("sub_category").iterrows():
        check(f"Sub-category {sc} profit: KPI vs Stage 3 Q24", v.profit, q24.loc[sc, "profit"], 0.005)
    check("Products for 80% of sales: KPI vs Stage 3 Q26 class A", kpi("06e_product_concentration").iloc[0].products_for_80pct_of_sales,
          pd.read_csv(S3 / "Q26.csv").set_index("abc_class").loc["A", "products"])
    q03 = pd.read_csv(S3 / "Q03.csv").set_index("region")
    for rg, v in kpi("07a_region").set_index("region").iterrows():
        check(f"Region {rg} sales: KPI vs Stage 3 Q03", v.sales, q03.loc[rg, "sales"], 0.005)
        check(f"Region {rg} margin %: KPI vs Stage 3 Q03", v.profit_margin_pct, q03.loc[rg, "profit_margin_pct"], 0.005)
        check(f"Region {rg} orders: KPI vs Stage 3 Q03", v.orders, q03.loc[rg, "orders"])
    q04 = pd.read_csv(S3 / "Q04.csv").set_index("segment")
    for sg, v in kpi("08_segment").set_index("segment").iterrows():
        check(f"Segment {sg} sales: KPI vs Stage 3 Q04", v.sales, q04.loc[sg, "sales"], 0.005)

    # ---- 7. Power BI model: relationships filter the fact, DAX re-implemented in pandas ------
    f = pd.read_csv(MODEL / "fact_sales.csv", parse_dates=["order_date"])
    dim_o, dim_g = pd.read_csv(MODEL / "dim_order.csv"), pd.read_csv(MODEL / "dim_geography.csv")
    dim_p, dim_c = pd.read_csv(MODEL / "dim_product.csv"), pd.read_csv(MODEL / "dim_customer.csv")
    m = (f.merge(dim_o[["order_id", "is_returned"]], on="order_id", validate="m:1")
          .merge(dim_g[["geography_key", "region"]], on="geography_key", validate="m:1")
          .merge(dim_p[["product_key", "category", "sub_category"]], on="product_key", validate="m:1")
          .merge(dim_c[["customer_id", "segment"]], on="customer_id", validate="m:1"))
    m["yr"] = m.order_date.dt.year
    check("MODEL: every fact row survives the five many-to-one joins", len(m), len(f))
    check("MODEL: [Total Sales] = KPI revenue", m.sales.sum(), h.sales, 1e-6)
    check("MODEL: [Total Profit] = KPI profit", m.profit.sum(), h.profit, 1e-6)
    check("MODEL: [Profit Margin %] = KPI margin", 100 * m.profit.sum() / m.sales.sum(), h.profit_margin_pct, 1e-4)
    check("MODEL: [Total Orders] = KPI orders", m.order_id.nunique(), h.orders)
    check("MODEL: [Total Customers] = KPI customers", m.customer_id.nunique(), h.customers)
    ro = m.groupby("order_id").is_returned.max()
    check("MODEL: [Return Rate %] = KPI", 100 * ro.mean(), r.return_rate_pct, 1e-4)
    check("MODEL: [Average Discount %] = KPI", 100 * m.discount_amount.sum() / m.sales_before_discount.sum(), dsc.avg_discount_pct_list_weighted, 1e-4)
    for yr in y.index:
        g = m[m.yr == yr]
        check(f"MODEL: {yr} [Total Sales] = KPI", g.sales.sum(), y.loc[yr, "sales"], 1e-6)
        if yr > y.index.min():
            prev = m[m.yr == yr - 1]
            check(f"MODEL: {yr} [Sales YoY %] = KPI", 100 * (g.sales.sum() / prev.sales.sum() - 1), y.loc[yr, "sales_yoy_pct"], 1e-3)
            aov, aov_prev = g.sales.sum() / g.order_id.nunique(), prev.sales.sum() / prev.order_id.nunique()
            check(f"MODEL: {yr} [AOV YoY %] = KPI", 100 * (aov / aov_prev - 1), y.loc[yr, "avg_order_value_yoy_pct"], 1e-3)
            check(f"MODEL: {yr} [Margin Change (pts)] = KPI", 100 * (g.profit.sum() / g.sales.sum() - prev.profit.sum() / prev.sales.sum()),
                  y.loc[yr, "margin_change_pts"], 1e-3)
            kept = len(set(g.customer_id) & set(prev.customer_id))          # DAX: COUNTROWS(INTERSECT(...))
            check(f"MODEL: {yr} [Customer Retention %] = KPI", 100 * kept / prev.customer_id.nunique(), ret.loc[yr, "retention_rate_pct"], 1e-4)
        first = m.groupby("customer_id").order_date.min().dt.year          # DAX: dim_customer[first_order_date]
        check(f"MODEL: {yr} [New Customers] = KPI", ((first == yr) & first.index.isin(g.customer_id)).sum(), ret.loc[yr, "new_customers"])
    fut = pd.read_csv(MODEL / "fact_sales.csv")
    check("MODEL: [Future-Dated Sales %] overall", 100 * fut.loc[fut.is_future_dated_order == 1, "sales"].sum() / fut.sales.sum(), 3.9467, 1e-3, "quoted in the build guide as 3.9%")
    f26 = fut[fut.order_date.str[:4] == "2026"]
    check("MODEL: [Future-Dated Sales %] in 2026", 100 * f26.loc[f26.is_future_dated_order == 1, "sales"].sum() / f26.sales.sum(), 12.3155, 1e-3, "quoted in the build guide as 12.3%")
    n_orders = m.groupby("customer_id").order_id.nunique()                 # DAX: [Repeat Customers]
    check("MODEL: [Repeat Customers] = KPI", (n_orders >= 2).sum(), rep.repeat_customers)

    # ---- write the report ------------------------------------------------------------------
    ok_all = all(r_[4] for r_ in rows)
    out = ["# Stage 6 validation: business KPIs", "",
           "Every KPI is recomputed by independent routes (plain SQL on the base tables, pandas on the cleaned CSV, the saved Stage 3 SQL results, "
           "and the Power BI model tables with the DAX logic re-implemented in pandas) and compared with `reports/kpis/*.csv`.", "",
           f"**Result: {sum(r_[4] for r_ in rows)} of {len(rows)} checks passed.**", "",
           "| Check | Value A | Value B | Tolerance | Result |", "|---|---|---|---|---|"]
    for name, a, b, tol, ok, _ in rows:
        out.append(f"| {name} | {a:,.4f} | {b:,.4f} | {tol:g} | {'pass' if ok else 'FAIL'} |")

    hh = h
    out += ["", "## Expected values for the Power BI dashboard", "",
            "Use these to confirm your measures. If a card or table in Power BI disagrees, the measure or a relationship is wrong.", "",
            "### Headline cards (no filters)", "", "| Measure | Expected |", "|---|---|",
            f"| Total Sales | {hh.sales:,.2f} |", f"| Total Profit | {hh.profit:,.2f} |", f"| Profit Margin % | {hh.profit_margin_pct:.2f}% |",
            f"| Total Orders | {int(hh.orders):,} |", f"| Total Customers | {int(hh.customers):,} |", f"| Average Order Value | {hh.avg_order_value:,.2f} |",
            f"| Units Sold | {int(hh.units):,} |", f"| Order Lines | {int(hh.order_lines):,} |",
            f"| Return Rate % | {r.return_rate_pct:.2f}% ({int(r.returned_orders)} of {int(r.orders):,} orders) |",
            f"| Returned Sales Share % | {r.returned_sales_share_pct:.2f}% |",
            f"| Average Discount % | {dsc.avg_discount_pct_list_weighted:.2f}% |",
            "| Future-Dated Sales % | 3.95% (12.3% when Year = 2026) |",
            f"| Repeat Purchase Rate | {rep.repeat_purchase_rate_pct:.2f}% ({int(rep.repeat_customers)} of {int(rep.customers)} customers) |", "",
            "### By year (dim_date[year] on rows)", "",
            "| Year | Sales | Profit | Margin % | Orders | Customers | AOV | Sales YoY % | Profit YoY % | AOV YoY % | Margin change (pts) | New customers | Retention % |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]

    def f_(v, spec):
        return "blank" if pd.isna(v) else format(v, spec)

    for yr, v in y.iterrows():
        rv = ret.loc[yr]
        out.append(f"| {yr} | {v.sales:,.0f} | {v.profit:,.0f} | {v.profit_margin_pct:.2f}% | {int(v.orders):,} | {int(v.customers):,} | "
                   f"{v.avg_order_value:,.2f} | {f_(v.sales_yoy_pct, '.2f')}{'' if pd.isna(v.sales_yoy_pct) else '%'} | "
                   f"{f_(v.profit_yoy_pct, '.2f')}{'' if pd.isna(v.profit_yoy_pct) else '%'} | "
                   f"{f_(v.avg_order_value_yoy_pct, '.2f')}{'' if pd.isna(v.avg_order_value_yoy_pct) else '%'} | {f_(v.margin_change_pts, '+.2f')} | {int(rv.new_customers):,} | "
                   f"{f_(rv.retention_rate_pct, '.1f')}{'' if pd.isna(rv.retention_rate_pct) else '%'} |")
    out += ["", "### By discount band", "", "| Band | Sales | Profit | Margin % | Loss-making lines % |", "|---|---|---|---|---|"]
    for bnd, v in kpi("05a_discount_bands").set_index("discount_band").iterrows():
        out.append(f"| {bnd} | {v.sales:,.0f} | {v.profit:,.0f} | {v.profit_margin_pct:.2f}% | {v.loss_making_lines_pct:.1f}% |")
    out += ["", "### By category", "", "| Category | Sales | Profit | Margin % | Share of profit |", "|---|---|---|---|---|"]
    for c, v in kpi("06a_category").set_index("category").iterrows():
        out.append(f"| {c} | {v.sales:,.0f} | {v.profit:,.0f} | {v.profit_margin_pct:.2f}% | {v.share_of_profit_pct:.1f}% |")
    out += ["", "### By region", "", "| Region | Sales | Profit | Margin % | Orders | Avg discount % | Return rate % |", "|---|---|---|---|---|---|---|"]
    for rg, v in kpi("07a_region").set_index("region").iterrows():
        out.append(f"| {rg} | {v.sales:,.0f} | {v.profit:,.0f} | {v.profit_margin_pct:.2f}% | {int(v.orders):,} | {v.avg_discount_pct:.1f}% | {v.return_rate_pct:.1f}% |")
    out += ["", "## Scope and limits", "",
            "- The DAX measures themselves were **not executed** (no Power BI Desktop in the build environment). The MODEL checks re-implement their logic in pandas on the same tables, so they prove the model can produce these numbers, not that a typed formula has no typo.",
            "- Ratios are stored in the KPI files to 4 decimal places, so percentage checks use a tolerance of 0.0001 points.",
            "- Retention, repeat rate and new-customer counts depend on how a customer is identified (`customer_id`). Two orders carry conflicting customer IDs (see `docs/03_data_cleaning_decisions.md`); they are kept as recorded.",
            "- 2026 includes 497 lines dated after the 2026-11-29 audit date; the timeline is synthetic, so year-over-year growth is a property of this dataset and not evidence about a real business.",
            "- Return rate is order-level; sales and profit are not netted for returns because the source does not say whether they already are."]
    (ROOT / "reports" / "kpi_validation.md").write_text("\n".join(out) + "\n")
    print(f"{sum(r_[4] for r_ in rows)} of {len(rows)} checks passed")
    for r_ in rows:
        if not r_[4]:
            print("FAIL:", r_[:4])
    sys.exit(0 if ok_all else 1)


if __name__ == "__main__":
    main()
