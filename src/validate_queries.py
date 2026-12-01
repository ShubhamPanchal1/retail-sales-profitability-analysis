#!/usr/bin/env python3
"""Stage 3c: independently validate every SQL query result.

For each query Q01..Q34 this script
  1. runs the SQL against data/processed/superstore.db (SQLite, normalised tables), and
  2. recomputes the same result in pandas from data/processed/orders_clean.csv
     (a different engine AND a different data path: flat CSV, no joins, no database),
  3. compares them column by column.

Comparison rules
  * Column names and row counts must match exactly.
  * Text and integer columns must match exactly.
  * Decimal columns must match within half a unit of the decimal places the SQL rounds to
    (2 by default; see DECIMALS), because SQL rounds and pandas does not.
Extra checks guard assumptions the SQL relies on (for example that all 48 months exist, which
LAG(..., 12) needs) and tie the headline totals back to the converted source file.

Writes reports/sql_validation.md. Exits non-zero if anything fails.

Usage (from the repository root):
    python src/validate_queries.py
"""
from __future__ import annotations

import argparse
import math
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from run_queries import parse_queries

DECIMALS = {"avg_recency_days": 1, "corr_discount_vs_margin": 4, "corr_discount_vs_profit": 4}
DEFAULT_DECIMALS = 2

results: list[dict] = []
extra: list[tuple[str, bool, str]] = []


def pct(a, b):
    return 100.0 * a / b


# --------------------------------------------------------------------------------------
# Expected results, one function per query. `d` is the cleaned CSV as a DataFrame.
# Each returns (DataFrame with the same column names as the SQL, sort keys).
# --------------------------------------------------------------------------------------
def build_expected(d: pd.DataFrame) -> dict:
    E: dict = {}

    def margin(g):
        return pct(g["profit"].sum(), g["sales"].sum())

    # ---------------- Beginner ----------------
    E["Q01"] = (pd.DataFrame([{
        "order_lines": len(d), "orders": d.order_id.nunique(), "customers": d.customer_id.nunique(),
        "products": d.product_key.nunique(), "first_order_date": d.order_date.min(), "last_order_date": d.order_date.max(),
        "units_sold": int(d.quantity.sum()), "total_sales": d.sales.sum(), "total_profit": d.profit.sum(),
        "profit_margin_pct": margin(d)}]), ["orders"])

    g = d.groupby("category")
    E["Q02"] = (pd.DataFrame({
        "order_lines": g.size(), "sales": g.sales.sum(), "profit": g.profit.sum(),
        "profit_margin_pct": g.apply(margin, include_groups=False),
        "share_of_sales_pct": pct(g.sales.sum(), d.sales.sum())}).reset_index(), ["category"])

    g = d.groupby(["region", "regional_manager"])
    E["Q03"] = (pd.DataFrame({"orders": g.order_id.nunique(), "sales": g.sales.sum(), "profit": g.profit.sum(),
                              "profit_margin_pct": g.apply(margin, include_groups=False)}).reset_index(), ["region"])

    g = d.groupby("segment")
    E["Q04"] = (pd.DataFrame({"customers": g.customer_id.nunique(), "orders": g.order_id.nunique(), "sales": g.sales.sum(),
                              "profit": g.profit.sum(), "profit_margin_pct": g.apply(margin, include_groups=False)}).reset_index(), ["segment"])

    o = d.drop_duplicates("order_id")
    g = o.groupby("ship_mode")
    E["Q05"] = (pd.DataFrame({"orders": g.size(), "share_of_orders_pct": pct(g.size(), len(o)),
                              "avg_ship_lag_days": g.ship_lag_days.mean(), "min_ship_lag_days": g.ship_lag_days.min(),
                              "max_ship_lag_days": g.ship_lag_days.max()}).reset_index(), ["ship_mode"])

    g = d.groupby(["customer_id", "customer_name", "segment"])
    t = pd.DataFrame({"orders": g.order_id.nunique(), "sales": g.sales.sum(), "profit": g.profit.sum(),
                      "profit_margin_pct": g.apply(margin, include_groups=False)}).reset_index()
    t = t.sort_values(["sales", "customer_id"], ascending=[False, True]).head(10)
    E["Q06"] = (t[["customer_id", "customer_name", "segment", "orders", "sales", "profit", "profit_margin_pct"]], ["customer_id"])

    g = d.groupby("country")
    E["Q07"] = (pd.DataFrame({"orders": g.order_id.nunique(), "order_lines": g.size(), "sales": g.sales.sum(), "profit": g.profit.sum(),
                              "profit_margin_pct": g.apply(margin, include_groups=False)}).reset_index(), ["country"])

    lab = np.select([d.profit < 0, d.profit == 0], ["Loss-making", "Break-even"], "Profitable")
    g = d.assign(line_result=lab).groupby("line_result")
    E["Q08"] = (pd.DataFrame({"order_lines": g.size(), "share_of_lines_pct": pct(g.size(), len(d)), "sales": g.sales.sum(), "profit": g.profit.sum()}).reset_index(), ["line_result"])

    # ---------------- Intermediate ----------------
    g = d.groupby("order_year")
    E["Q09"] = (pd.DataFrame({"orders": g.order_id.nunique(), "order_lines": g.size(), "sales": g.sales.sum(), "profit": g.profit.sum(),
                              "profit_margin_pct": g.apply(margin, include_groups=False),
                              "future_dated_lines": g.is_future_dated_order.sum()}).reset_index(), ["order_year"])

    g = d.groupby(["category", "sub_category"])
    t = pd.DataFrame({"order_lines": g.size(), "sales": g.sales.sum(), "profit": g.profit.sum(),
                      "profit_margin_pct": g.apply(margin, include_groups=False), "avg_discount_pct": 100.0 * g.discount.mean()}).reset_index()
    E["Q10"] = (t[t.profit < 0].reset_index(drop=True), ["sub_category"])

    band = np.select([d.discount == 0, d.discount <= 0.2, d.discount <= 0.4],
                     ["1. No discount", "2. Up to 20%", "3. 21% to 40%"], "4. Over 40%")
    g = d.assign(discount_band=band).groupby("discount_band")
    E["Q11"] = (pd.DataFrame({"order_lines": g.size(), "sales": g.sales.sum(), "profit": g.profit.sum(),
                              "profit_margin_pct": g.apply(margin, include_groups=False),
                              "loss_making_lines_pct": g.apply(lambda x: 100.0 * (x.profit < 0).mean(), include_groups=False)}).reset_index(), ["discount_band"])

    pv = d.pivot_table(index="region", columns="category", values="profit", aggfunc="sum", fill_value=0.0)
    E["Q12"] = (pd.DataFrame({"region": pv.index, "furniture_profit": pv["Furniture"].values, "office_supplies_profit": pv["Office Supplies"].values,
                              "technology_profit": pv["Technology"].values, "total_profit": d.groupby("region").profit.sum().reindex(pv.index).values}), ["region"])

    g = d.groupby("category")
    ow = g.order_id.nunique()
    rw = d[d.is_returned == 1].groupby("category").order_id.nunique().reindex(ow.index).fillna(0).astype(int)
    E["Q13"] = (pd.DataFrame({"category": ow.index, "orders_with_category": ow.values, "returned_orders": rw.values,
                              "return_rate_pct": pct(rw.values, ow.values)}), ["category"])

    ot = d.groupby(["order_id", "segment"]).agg(lines=("row_id", "size"), units=("quantity", "sum"), order_sales=("sales", "sum"), order_profit=("profit", "sum")).reset_index()
    g = ot.groupby("segment")
    E["Q14"] = (pd.DataFrame({"orders": g.size(), "avg_order_value": g.order_sales.mean(), "avg_order_profit": g.order_profit.mean(),
                              "avg_lines_per_order": g.lines.mean(), "avg_units_per_order": g.units.mean()}).reset_index(), ["segment"])

    cs = d.groupby("customer_id").sales.sum()
    above = cs[cs > cs.mean()]
    E["Q15"] = (pd.DataFrame([{"customers_above_average": len(above), "total_customers": len(cs), "pct_of_customers": pct(len(above), len(cs)),
                               "pct_of_sales": pct(above.sum(), cs.sum()), "average_customer_sales": cs.mean()}]), ["total_customers"])

    g = d.groupby(["country", "state_province", "region"])
    t = pd.DataFrame({"orders": g.order_id.nunique(), "sales": g.sales.sum(), "profit": g.profit.sum(),
                      "profit_margin_pct": g.apply(margin, include_groups=False)}).reset_index()
    E["Q16"] = (t[t.profit < 0].reset_index(drop=True), ["state_province"])

    lagband = np.select([d.ship_lag_days <= 2, d.ship_lag_days <= 4, d.ship_lag_days <= 6], ["1. 0-2 days", "2. 3-4 days", "3. 5-6 days"], "4. 7+ days")
    g = d.assign(ship_lag_band=lagband).groupby("ship_lag_band")
    E["Q17"] = (pd.DataFrame({"order_lines": g.size(), "orders": g.order_id.nunique(), "sales": g.sales.sum(), "profit": g.profit.sum(),
                              "profit_margin_pct": g.apply(margin, include_groups=False)}).reset_index(), ["ship_lag_band"])

    lab = np.where(d.is_ambiguous_product_id == 1, "Product ID shared by several products", "Product ID is unique to one product")
    g = d.assign(product_id_type=lab).groupby("product_id_type")
    E["Q18"] = (pd.DataFrame({"product_ids": g.product_id.nunique(), "product_keys": g.product_key.nunique(), "order_lines": g.size(),
                              "sales": g.sales.sum(), "share_of_sales_pct": pct(g.sales.sum(), d.sales.sum())}).reset_index(), ["product_id_type"])

    ot = d.groupby("order_id").agg(order_sales=("sales", "sum"), order_profit=("profit", "sum"), ret=("is_returned", "max")).reset_index()
    ot["order_status"] = np.where(ot.ret == 1, "Returned", "Kept")
    g = ot.groupby("order_status")
    E["Q19"] = (pd.DataFrame({"orders": g.size(), "avg_order_value": g.order_sales.mean(), "avg_order_profit": g.order_profit.mean(),
                              "sales": g.order_sales.sum(), "profit": g.order_profit.sum(),
                              "profit_margin_pct": pct(g.order_profit.sum(), g.order_sales.sum())}).reset_index(), ["order_status"])

    # ---------------- Advanced ----------------
    m = d.groupby("order_year_month").agg(sales=("sales", "sum"), profit=("profit", "sum")).reset_index().rename(columns={"order_year_month": "year_month"}).sort_values("year_month").reset_index(drop=True)
    m["cumulative_sales"] = m.sales.cumsum()
    m["sales_3m_moving_avg"] = m.sales.rolling(3).mean()
    E["Q20"] = (m[["year_month", "sales", "profit", "cumulative_sales", "sales_3m_moving_avg"]], ["year_month"])

    y = d.groupby("order_year").agg(sales=("sales", "sum"), profit=("profit", "sum")).reset_index().sort_values("order_year")
    y["profit_margin_pct"] = pct(y.profit, y.sales)
    y["sales_yoy_pct"] = 100.0 * y.sales.pct_change()
    y["profit_yoy_pct"] = 100.0 * y.profit.pct_change()
    E["Q21"] = (y[["order_year", "sales", "profit", "profit_margin_pct", "sales_yoy_pct", "profit_yoy_pct"]], ["order_year"])

    cy = d.groupby(["category", "order_year"]).agg(sales=("sales", "sum"), profit=("profit", "sum")).reset_index().sort_values(["category", "order_year"])
    cy["sales_yoy_pct"] = 100.0 * cy.groupby("category").sales.pct_change()
    cy["profit_yoy_pct"] = 100.0 * cy.groupby("category").profit.pct_change()
    E["Q22"] = (cy[["category", "order_year", "sales", "profit", "sales_yoy_pct", "profit_yoy_pct"]], ["category", "order_year"])

    m2 = m[["year_month", "sales"]].copy()
    m2["sales_same_month_last_year"] = m2.sales.shift(12)
    m2["yoy_pct"] = 100.0 * (m2.sales - m2.sales_same_month_last_year) / m2.sales_same_month_last_year
    E["Q23"] = (m2[["year_month", "sales", "sales_same_month_last_year", "yoy_pct"]], ["year_month"])

    s = d.groupby(["category", "sub_category"]).agg(sales=("sales", "sum"), profit=("profit", "sum")).reset_index()
    s["profit_margin_pct"] = pct(s.profit, s.sales)
    s["rank_overall"] = s.profit.rank(method="min", ascending=False).astype(int)
    s["rank_in_category"] = s.groupby("category").profit.rank(method="min", ascending=False).astype(int)
    s["pct_of_category_profit"] = pct(s.profit, s.groupby("category").profit.transform("sum"))
    E["Q24"] = (s[["category", "sub_category", "sales", "profit", "profit_margin_pct", "rank_overall", "rank_in_category", "pct_of_category_profit"]], ["sub_category"])

    p = d.groupby(["category", "product_key", "product_name"]).agg(order_lines=("row_id", "size"), sales=("sales", "sum"), profit=("profit", "sum")).reset_index()
    p = p.sort_values(["category", "profit", "product_key"], ascending=[True, False, True])
    p["rank_in_category"] = p.groupby("category").cumcount() + 1
    p = p[p.rank_in_category <= 3].copy()
    p["profit_margin_pct"] = pct(p.profit, p.sales)
    E["Q25"] = (p[["category", "rank_in_category", "product_key", "order_lines", "sales", "profit", "profit_margin_pct"]], ["category", "rank_in_category"])

    ps = d.groupby("product_key").sales.sum().reset_index().sort_values(["sales", "product_key"], ascending=[False, True]).reset_index(drop=True)
    ps["cum"] = ps.sales.cumsum()
    total = ps.sales.sum()
    before = (ps.cum - ps.sales) / total
    ps["abc_class"] = np.select([before < 0.80, before < 0.95], ["A", "B"], "C")
    g = ps.groupby("abc_class")
    E["Q26"] = (pd.DataFrame({"products": g.size(), "pct_of_products": pct(g.size(), len(ps)), "sales": g.sales.sum(), "pct_of_sales": pct(g.sales.sum(), total)}).reset_index(), ["abc_class"])

    cp = d.groupby("customer_id").agg(sales=("sales", "sum"), profit=("profit", "sum")).reset_index().sort_values(["profit", "customer_id"], ascending=[False, True]).reset_index(drop=True)
    n, q = len(cp), 5
    base, rem = divmod(n, q)
    cp["profit_quintile"] = np.repeat(np.arange(1, q + 1), [base + 1] * rem + [base] * (q - rem))
    g = cp.groupby("profit_quintile")
    E["Q27"] = (pd.DataFrame({"customers": g.size(), "sales": g.sales.sum(), "profit": g.profit.sum(), "pct_of_total_profit": pct(g.profit.sum(), cp.profit.sum()),
                              "lowest_customer_profit": g.profit.min(), "highest_customer_profit": g.profit.max()}).reset_index(), ["profit_quintile"])

    co = d.assign(od=pd.to_datetime(d.order_date)).groupby(["customer_id", "order_id", "od"]).sales.sum().reset_index()
    ref = pd.to_datetime(d.order_date).max()
    rf = co.groupby("customer_id").agg(last=("od", "max"), frequency=("order_id", "size"), monetary=("sales", "sum")).reset_index()
    rf["recency_days"] = (ref - rf["last"]).dt.days
    nn = len(rf)
    rf["r_pct"] = (rf.recency_days.rank(method="min", ascending=False) - 1) / (nn - 1)
    rf["f_pct"] = (rf.frequency.rank(method="min", ascending=True) - 1) / (nn - 1)
    sc = lambda s_: np.select([s_ >= 0.75, s_ >= 0.50, s_ >= 0.25], [4, 3, 2], 1)  # noqa: E731
    rf["r_score"], rf["f_score"] = sc(rf.r_pct), sc(rf.f_pct)
    rf["rfm_segment"] = np.select(
        [(rf.r_score >= 3) & (rf.f_score >= 3), (rf.r_score <= 2) & (rf.f_score >= 3), (rf.r_score >= 3) & (rf.f_score <= 2)],
        ["1. Champions (recent and frequent)", "2. At risk (frequent but lapsing)", "3. Recent but infrequent"], "4. Lapsed and infrequent")
    g = rf.groupby("rfm_segment")
    E["Q28"] = (pd.DataFrame({"customers": g.size(), "avg_recency_days": g.recency_days.mean(), "avg_orders": g.frequency.mean(),
                              "sales": g.monetary.sum(), "pct_of_sales": pct(g.monetary.sum(), rf.monetary.sum())}).reset_index(), ["rfm_segment"])

    pp = d.groupby(["product_key", "sub_category"]).agg(order_lines=("row_id", "size"), loss_lines=("profit", lambda x: int((x < 0).sum())),
                                                      avg_discount=("discount", "mean"), sales=("sales", "sum"), profit=("profit", "sum")).reset_index()
    pp = pp[(pp.order_lines >= 5) & (pp.profit < 0)].sort_values(["profit", "product_key"]).head(10)
    pp["loss_lines_pct"] = pct(pp.loss_lines, pp.order_lines)
    pp["avg_discount_pct"] = 100.0 * pp.avg_discount
    E["Q29"] = (pp[["product_key", "sub_category", "order_lines", "loss_lines", "loss_lines_pct", "avg_discount_pct", "sales", "profit"]], ["product_key"])

    d2 = d.assign(margin=d.profit / d.sales)
    rows = []
    for cat, g in list(d2.groupby("category")) + [("All categories", d2)]:
        rows.append({"category": cat, "order_lines": len(g), "corr_discount_vs_margin": g.discount.corr(g.margin), "corr_discount_vs_profit": g.discount.corr(g.profit)})
    E["Q30"] = (pd.DataFrame(rows), ["category"])

    fy = d.groupby("customer_id").order_year.min().rename("first_order_year")
    dd = d.merge(fy, left_on="customer_id", right_index=True)
    rows = []
    for yr, g in dd.groupby("order_year"):
        new, ret = g[g.order_year == g.first_order_year], g[g.order_year > g.first_order_year]
        rows.append({"order_year": yr, "active_customers": g.customer_id.nunique(), "new_customers": new.customer_id.nunique(),
                     "returning_customers": ret.customer_id.nunique(), "new_customer_sales": new.sales.sum(), "returning_customer_sales": ret.sales.sum(),
                     "returning_sales_pct": pct(ret.sales.sum(), g.sales.sum())})
    E["Q31"] = (pd.DataFrame(rows), ["order_year"])

    scen = [("1. All data (baseline)", d), ("2. Excluding future-dated orders", d[d.is_future_dated_order == 0]),
            ("3. Excluding the exact duplicate lines", d[d.is_exact_duplicate_line == 0]),
            ("4. Excluding orders with a customer-ID conflict", d[d.is_customer_id_conflict == 0]),
            ("5. Excluding returned orders", d[d.is_returned == 0])]
    E["Q32"] = (pd.DataFrame([{"scenario": s_, "order_lines": len(g), "sales": g.sales.sum(), "profit": g.profit.sum(), "profit_margin_pct": margin(g)} for s_, g in scen]), ["scenario"])

    sp = d.groupby(["country", "state_province", "region"]).agg(sales=("sales", "sum"), profit=("profit", "sum")).reset_index()
    best = sp.sort_values(["profit", "state_province"], ascending=[False, True]).head(5).reset_index(drop=True)
    worst = sp.sort_values(["profit", "state_province"], ascending=[True, True]).head(5).reset_index(drop=True)
    best["group_label"], best["position"] = "Top 5", np.arange(1, 6)
    worst["group_label"], worst["position"] = "Bottom 5", np.arange(1, 6)
    t = pd.concat([best, worst], ignore_index=True)
    t["profit_margin_pct"] = pct(t.profit, t.sales)
    E["Q33"] = (t[["group_label", "position", "country", "state_province", "region", "sales", "profit", "profit_margin_pct"]], ["group_label", "position"])

    d3 = d.assign(loss=np.where(d.profit < 0, d.profit, 0.0), loss30=np.where((d.profit < 0) & (d.discount >= 0.3), d.profit, 0.0))
    sl = d3.groupby("sub_category").agg(total_losses=("loss", "sum"), losses_on_discounts_30pct_plus=("loss30", "sum"), net_profit=("profit", "sum")).reset_index()
    tot = pd.DataFrame([{"sub_category": "ALL SUB-CATEGORIES", "total_losses": sl.total_losses.sum(), "losses_on_discounts_30pct_plus": sl.losses_on_discounts_30pct_plus.sum(), "net_profit": sl.net_profit.sum()}])
    sl = pd.concat([sl, tot], ignore_index=True)
    sl["pct_of_losses_from_30pct_plus"] = np.where(sl.total_losses != 0, pct(sl.losses_on_discounts_30pct_plus, sl.total_losses.where(sl.total_losses != 0)), np.nan)
    E["Q34"] = (sl[["sub_category", "total_losses", "losses_on_discounts_30pct_plus", "pct_of_losses_from_30pct_plus", "net_profit"]], ["sub_category"])
    return E


# --------------------------------------------------------------------------------------
def compare(qid: str, got: pd.DataFrame, exp: pd.DataFrame, keys: list[str]) -> dict:
    out = {"id": qid, "rows": len(got), "cells": 0, "max_abs_diff": 0.0, "ok": True, "note": ""}
    if list(got.columns) != list(exp.columns):
        out.update(ok=False, note=f"column mismatch: SQL {list(got.columns)} vs pandas {list(exp.columns)}")
        return out
    if len(got) != len(exp):
        out.update(ok=False, note=f"row count mismatch: SQL {len(got)} vs pandas {len(exp)}")
        return out
    a = got.sort_values(keys).reset_index(drop=True)
    b = exp.sort_values(keys).reset_index(drop=True)
    problems = []
    for c in a.columns:
        x, y = a[c], b[c]
        out["cells"] += len(x)
        nx, ny = x.isna(), y.isna()
        if (nx != ny).any():
            problems.append(f"{c}: NULL pattern differs")
            continue
        keep = ~nx
        if pd.api.types.is_numeric_dtype(x) and pd.api.types.is_numeric_dtype(y):
            xf, yf = x[keep].astype(float).values, y[keep].astype(float).values
            diff = np.abs(xf - yf)
            md = float(diff.max()) if len(diff) else 0.0
            out["max_abs_diff"] = max(out["max_abs_diff"], md)
            if pd.api.types.is_integer_dtype(x):
                tol = 0.0
            else:
                tol = 0.5 * 10 ** (-DECIMALS.get(c, DEFAULT_DECIMALS)) * 1.001 + 1e-9
            if md > tol:
                problems.append(f"{c}: max difference {md:.6g} exceeds tolerance {tol:.3g}")
        else:
            if not (x[keep].astype(str).values == y[keep].astype(str).values).all():
                problems.append(f"{c}: text values differ")
    if problems:
        out.update(ok=False, note="; ".join(problems))
    return out


def check(desc: str, ok: bool, detail: str = "") -> None:
    extra.append((desc, bool(ok), detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {desc}" + (f" -- {detail}" if detail else ""))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", type=Path, default=Path("data/processed/superstore.db"))
    ap.add_argument("--csv", type=Path, default=Path("data/processed/orders_clean.csv"))
    ap.add_argument("--interim", type=Path, default=Path("data/interim/orders.csv"))
    ap.add_argument("--sql-dir", type=Path, default=Path("sql/queries"))
    ap.add_argument("--report", type=Path, default=Path("reports/sql_validation.md"))
    args = ap.parse_args()

    d = pd.read_csv(args.csv, dtype={"postal_code": str}, keep_default_na=False, na_values=[])
    queries = parse_queries(args.sql_dir)
    expected = build_expected(d)
    con = sqlite3.connect(f"file:{args.db}?mode=ro", uri=True)

    missing = [q["id"] for q in queries if q["id"] not in expected]
    extra_exp = [k for k in expected if k not in {q["id"] for q in queries}]
    check("Every query has an independent pandas calculation, and vice versa", not missing and not extra_exp, f"{len(queries)} queries; missing {missing}; unused {extra_exp}")

    for q in queries:
        if q["id"] not in expected:
            continue
        got = pd.read_sql_query(q["sql"], con)
        exp, keys = expected[q["id"]]
        r = compare(q["id"], got, exp.reset_index(drop=True), keys)
        r.update(level=q["level"], title=q["title"])
        results.append(r)
        print(f"[{'PASS' if r['ok'] else 'FAIL'}] {q['id']} {q['title']} -- {r['rows']} rows, {r['cells']} cells, max diff {r['max_abs_diff']:.3g}" + (f" -- {r['note']}" if r["note"] else ""))

    # assumption guards ----------------------------------------------------------------
    months = pd.read_sql_query("SELECT DISTINCT order_year_month AS m FROM v_sales ORDER BY 1", con)["m"].tolist()
    expect_months = [f"{y}-{mm:02d}" for y in range(2023, 2027) for mm in range(1, 13)]
    check("All 48 months from 2023-01 to 2026-12 are present with no gaps (LAG(...,12) in Q23 relies on this)", months == expect_months, f"{len(months)} months")
    src = pd.read_csv(args.interim, dtype=str, keep_default_na=False, na_values=[])
    q01 = pd.read_sql_query([q for q in queries if q["id"] == "Q01"][0]["sql"], con).iloc[0]
    check("Q01 totals equal the converted SOURCE file (data/interim/orders.csv), not just the cleaned file",
          abs(q01.total_sales - math.fsum(src.Sales.astype(float))) < 0.006 and abs(q01.total_profit - math.fsum(src.Profit.astype(float))) < 0.006
          and q01.order_lines == len(src) and q01.units_sold == int(src.Quantity.astype(int).sum()),
          f"sales {q01.total_sales:,.2f}, profit {q01.total_profit:,.2f}, lines {q01.order_lines:,}")
    ro = sqlite3.connect(f"file:{args.db}?mode=ro", uri=True)
    ok_ro = False
    try:
        ro.execute("DELETE FROM order_lines")
    except sqlite3.Error:
        ok_ro = True
    check("Validation connections are read-only (queries cannot have altered the data)", ok_ro)
    con.close()
    ro.close()

    n_pass = sum(1 for r in results if r["ok"])
    n_fail = len(results) - n_pass
    n_extra_fail = sum(1 for e in extra if not e[1])
    L = ["# SQL Validation Report", "", "_Generated by `src/validate_queries.py`. Re-run it to regenerate._", "",
         f"**Result: {'ALL QUERIES VALIDATED' if n_fail == 0 and n_extra_fail == 0 else 'FAILURES PRESENT'}** ({n_pass} of {len(results)} queries match; {len(extra) - n_extra_fail} of {len(extra)} assumption checks pass).", "",
         "## Method", "",
         "1. Each query runs against the normalised SQLite database (`data/processed/superstore.db`).",
         "2. The same question is answered again in pandas from the flat cleaned file (`data/processed/orders_clean.csv`). That is a different engine (pandas versus SQL) and a different data path (one flat table with no joins versus seven tables with joins), so a join fan-out, a wrong key or a loading error would produce a mismatch.",
         "3. Column names and row counts must match. Text and integer columns must match exactly. Decimal columns must agree within half a unit of the decimal places the SQL rounds to (2 places; 1 for `avg_recency_days`; 4 for correlations), because SQL rounds and pandas does not.",
         "4. Window-function results (running totals, moving averages, LAG growth, RANK, NTILE, PERCENT_RANK, ROW_NUMBER) are re-implemented with cumsum, rolling, shift, rank, explicit bucketing and sorting, not with the same SQL functions.", "",
         "## Results per query", "", "| ID | Level | Query | Rows | Cells compared | Max abs difference | Result |", "|---|---|---|---|---|---|---|"]
    for r in results:
        L.append(f"| {r['id']} | {r['level']} | {r['title']} | {r['rows']} | {r['cells']} | {r['max_abs_diff']:.3g} | {'PASS' if r['ok'] else '**FAIL**: ' + r['note']} |")
    L += ["", "## Assumption and integrity checks", "", "| Check | Result | Detail |", "|---|---|---|"]
    for desc, ok, detail in extra:
        L.append(f"| {desc} | {'PASS' if ok else '**FAIL**'} | {detail} |")
    L += ["", "## Limitations", "",
          "- The maximum difference on rounded decimal columns is at most half a unit of the last displayed digit; that is rounding, not disagreement.",
          "- Both paths start from the same cleaned data. This validates the SQL logic and the database load, not the cleaning (which has its own reports) and not the source data.",
          "- Tie-breaking rules (for example ordering by `customer_id` when profits are equal) are part of each query's definition and are reproduced in pandas, so a result that depends on a tie rule is reproducible but not unique in principle.", ""]
    args.report.write_text("\n".join(L), encoding="utf-8")
    print(f"\n{n_pass}/{len(results)} queries validated; {len(extra) - n_extra_fail}/{len(extra)} assumption checks pass. Report: {args.report}")
    sys.exit(1 if (n_fail or n_extra_fail) else 0)


if __name__ == "__main__":
    main()
