#!/usr/bin/env python3
"""Stage 2.3b: independently verify the cleaned data.

The cleaning script (pandas) checks its own post-conditions. This script re-checks the
WRITTEN files through a different route: it loads them into an in-memory SQLite database
and re-derives counts and values with SQL, and it compares every original column with
the converted data from step 2.1.

Writes reports/cleaning_verification.md. Exits non-zero if any check fails.

Usage (from the repository root):
    python src/verify_cleaning.py
"""
from __future__ import annotations

import argparse
import math
import sqlite3
import sys
from pathlib import Path

import pandas as pd

from clean_data import AUDIT_DATE, ORIGINAL_COLS, RENAME

checks: list[tuple[str, str, bool, str]] = []


def record(cid: str, desc: str, ok: bool, detail: str = "") -> None:
    checks.append((cid, desc, bool(ok), detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {cid} {desc}" + (f" -- {detail}" if detail else ""))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--interim", type=Path, default=Path("data/interim"))
    ap.add_argument("--processed", type=Path, default=Path("data/processed"))
    ap.add_argument("--report", type=Path, default=Path("reports/cleaning_verification.md"))
    args = ap.parse_args()

    raw = pd.read_csv(args.interim / "orders.csv", dtype=str, keep_default_na=False, na_values=[]).rename(columns=RENAME)
    clean = pd.read_csv(args.processed / "orders_clean.csv", dtype=str, keep_default_na=False, na_values=[])
    returns_raw = pd.read_csv(args.interim / "returns.csv", dtype=str, keep_default_na=False, na_values=[])

    # ---- 1. every original column compared with the converted data ---------------
    record("V1", "Row count equals converted data", len(clean) == len(raw), f"{len(clean):,} vs {len(raw):,}")
    record("V2", "All 21 original columns present", all(c in clean.columns for c in ORIGINAL_COLS))
    changed = {}
    for c in ORIGINAL_COLS:
        if c in ("sales", "discount", "profit", "quantity", "row_id"):
            diff = clean[c].astype(float) != raw[c].astype(float)
        else:
            diff = clean[c] != raw[c]
        if diff.any():
            changed[c] = int(diff.sum())
    record("V3", "Original columns unchanged except postal_code", set(changed) <= {"postal_code"}, f"columns with changes: {changed or 'none'}")
    us_short = (raw["country"] == "United States") & (raw["postal_code"].str.len() == 4)
    expected_pc = raw["postal_code"].where(~us_short, "0" + raw["postal_code"])
    record("V4", "postal_code changed ONLY by adding a leading zero to 4-digit US codes", bool((clean["postal_code"] == expected_pc).all()),
           f"{int(us_short.sum())} codes repaired")

    # ---- 2. SQL re-derivation -----------------------------------------------------
    con = sqlite3.connect(":memory:")
    num_cols = ["row_id", "quantity", "sales", "discount", "profit", "order_year", "order_quarter", "order_month", "ship_lag_days",
                "sales_before_discount", "discount_amount", "row_profit_margin"]
    typed = pd.read_csv(args.processed / "orders_clean.csv", dtype={c: str for c in clean.columns if c not in num_cols}, keep_default_na=False, na_values=[])
    typed.to_sql("orders", con, index=False)
    q = lambda sql: con.execute(sql).fetchone()[0]  # noqa: E731

    record("S1", "SQL row count and distinct orders match source", q("SELECT COUNT(*) FROM orders") == len(raw) and q("SELECT COUNT(DISTINCT order_id) FROM orders") == raw["order_id"].nunique(),
           f"{q('SELECT COUNT(*) FROM orders'):,} rows, {q('SELECT COUNT(DISTINCT order_id) FROM orders'):,} orders")
    for col in ["sales", "profit", "quantity", "discount"]:
        sql_total = q(f"SELECT SUM({col}) FROM orders")
        src_total = math.fsum(raw[col].astype(float))
        record("S2", f"SQL SUM({col}) equals source total (tolerance 1e-6)", abs(sql_total - src_total) <= 1e-6, f"{sql_total:,.4f} vs {src_total:,.4f}")
    nulls = sum(q(f"SELECT COUNT(*) FROM orders WHERE \"{c}\" IS NULL OR \"{c}\" = ''") for c in typed.columns)
    record("S3", "No NULL or empty values in any column", nulls == 0, f"{nulls} found")
    record("S4", "Every US postal code has 5 digits", q("SELECT COUNT(*) FROM orders WHERE country='United States' AND length(postal_code)<>5") == 0)
    record("S5", "Every Canadian postal code has 3 characters", q("SELECT COUNT(*) FROM orders WHERE country='Canada' AND length(postal_code)<>3") == 0)
    ship_bad = q("SELECT COUNT(*) FROM orders WHERE CAST(julianday(ship_date)-julianday(order_date) AS INTEGER) <> ship_lag_days")
    record("S6", "ship_lag_days equals SQL date difference on every row", ship_bad == 0, f"{ship_bad} mismatches")
    ym_bad = q("SELECT COUNT(*) FROM orders WHERE strftime('%Y-%m', order_date) <> order_year_month OR CAST(strftime('%Y',order_date) AS INTEGER) <> order_year "
               "OR CAST(strftime('%m',order_date) AS INTEGER) <> order_month OR ((order_month+2)/3) <> order_quarter")
    record("S7", "order_year, quarter, month and year_month agree with order_date on every row", ym_bad == 0, f"{ym_bad} mismatches")
    audit = AUDIT_DATE.strftime("%Y-%m-%d")
    fut_rows = q(f"SELECT COUNT(*) FROM orders WHERE order_date > '{audit}'")
    fut_orders = q(f"SELECT COUNT(DISTINCT order_id) FROM orders WHERE order_date > '{audit}'")
    record("S8", "is_future_dated_order matches SQL date comparison", q("SELECT SUM(is_future_dated_order) FROM orders") == fut_rows,
           f"{fut_rows} rows, {fut_orders} orders")
    ret_orders = set(returns_raw["Order ID"])
    ret_sql = q("SELECT COUNT(DISTINCT order_id) FROM orders WHERE is_returned=1")
    record("S9", "Returned orders flagged equal the Returns sheet", ret_sql == len(ret_orders), f"{ret_sql} orders; {q('SELECT SUM(is_returned) FROM orders'):,} rows")
    record("S10", "is_returned is constant within each order", q("SELECT COUNT(*) FROM (SELECT order_id FROM orders GROUP BY order_id HAVING MIN(is_returned)<>MAX(is_returned))") == 0)
    record("S11", "is_loss_making equals (profit < 0) on every row", q("SELECT COUNT(*) FROM orders WHERE is_loss_making <> (profit < 0)") == 0, f"{q('SELECT SUM(is_loss_making) FROM orders'):,} loss-making rows")
    record("S12", "product_key equals product_id, a space-pipe-space separator, then product_name, on every row", q("SELECT COUNT(*) FROM orders WHERE product_key <> product_id || ' | ' || product_name") == 0)
    amb_sql = q("SELECT COUNT(*) FROM orders WHERE product_id IN (SELECT product_id FROM orders GROUP BY product_id HAVING COUNT(DISTINCT product_name)>1)")
    record("S13", "is_ambiguous_product_id matches SQL grouping", q("SELECT SUM(is_ambiguous_product_id) FROM orders") == amb_sql, f"{amb_sql} rows")
    cust_sql = q("SELECT COUNT(*) FROM orders WHERE order_id IN (SELECT order_id FROM orders GROUP BY order_id HAVING COUNT(DISTINCT customer_id)>1)")
    record("S14", "is_customer_id_conflict matches SQL grouping", q("SELECT SUM(is_customer_id_conflict) FROM orders") == cust_sql, f"{cust_sql} rows")
    rep_sql = q("SELECT COUNT(*) FROM orders o WHERE (SELECT COUNT(*) FROM orders x WHERE x.order_id=o.order_id AND x.product_id=o.product_id) > 1")
    record("S15", "is_repeated_order_product matches SQL grouping", q("SELECT SUM(is_repeated_order_product) FROM orders") == rep_sql, f"{rep_sql} rows")
    record("S16", "Product names unchanged (distinct names equal source)", q("SELECT COUNT(DISTINCT product_name) FROM orders") == raw["product_name"].nunique(), f"{raw['product_name'].nunique():,}")
    mgr_bad = q("SELECT COUNT(*) FROM orders WHERE regional_manager NOT IN ('Sadie Pawthorne','Chuck Magee','Roxanne Rodriguez','Fred Suzuki')")
    record("S17", "Every row has one of the four known regional managers", mgr_bad == 0)
    sbd_bad = q("SELECT COUNT(*) FROM orders WHERE abs(sales_before_discount - sales/(1-discount)) > 0.00006 OR abs(discount_amount - (sales_before_discount - sales)) > 0.00011")
    record("S18", "sales_before_discount and discount_amount recompute within rounding", sbd_bad == 0, f"{sbd_bad} mismatches")
    mar_bad = q("SELECT COUNT(*) FROM orders WHERE abs(row_profit_margin - profit/sales) > 0.0000006")
    record("S19", "row_profit_margin recomputes within rounding", mar_bad == 0, f"{mar_bad} mismatches")

    passed = sum(1 for c in checks if c[2])
    failed = len(checks) - passed
    L = [
        "# Cleaning Verification Report",
        "",
        "_Generated by `src/verify_cleaning.py`. Re-run it to regenerate._",
        "",
        f"**Result: {'ALL CHECKS PASSED' if failed == 0 else 'FAILURES PRESENT'}** ({passed} passed, {failed} failed)",
        "",
        "The cleaning script checks its own results in pandas. This report re-checks the files it WROTE through a different route: an in-memory SQLite database (SQL re-derivation) and a column-by-column comparison with the converted source data.",
        "",
        "| ID | Check | Result | Detail |",
        "|---|---|---|---|",
    ]
    for cid, desc, ok, detail in checks:
        L.append(f"| {cid} | {desc} | {'PASS' if ok else '**FAIL**'} | {detail} |")
    L += [
        "",
        "## Limitations",
        "",
        "- These checks show the cleaned file is internally consistent and faithful to the converted source. They do not show that the source data is correct.",
        "- Derived values are re-computed with the same formulas written independently in SQL. This catches coding errors, not a wrong business definition.",
        "- `sales_before_discount` assumes Sales is net of discount. That is supported by price constancy in the data (see `docs/03_data_cleaning_decisions.md`) but is not stated by the source.",
        "",
    ]
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text("\n".join(L), encoding="utf-8")
    print(f"\n{passed} passed, {failed} failed. Report: {args.report}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
