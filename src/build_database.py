#!/usr/bin/env python3
"""Stage 3a: build the normalised SQLite database and prove it matches the cleaned data.

Steps
-----
1. Create the schema (sql/01_schema.sql) with primary keys, foreign keys and CHECKs.
2. Load the cleaned CSVs into temporary staging tables with pandas.
3. Populate the normalised tables with SQL (sql/02_load_from_staging.sql).
   Primary keys / foreign keys / CHECK constraints reject anything the data does not
   support, so a successful load is itself evidence that the design fits the data.
4. Drop the staging tables.
5. Verify: PRAGMA foreign_key_check, PRAGMA integrity_check, row counts, control totals
   and a full round-trip comparison of the joined view against the cleaned CSV.
6. Write reports/database_build_report.md. Exit non-zero if anything fails.

Usage (from the repository root):
    python src/build_database.py
"""
from __future__ import annotations

import argparse
import math
import sqlite3
import sys
from pathlib import Path

import pandas as pd

checks: list[tuple[str, str, bool, str]] = []


def record(cid: str, desc: str, ok: bool, detail: str = "") -> None:
    checks.append((cid, desc, bool(ok), detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {cid} {desc}" + (f" -- {detail}" if detail else ""))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--processed", type=Path, default=Path("data/processed"))
    ap.add_argument("--db", type=Path, default=Path("data/processed/superstore.db"))
    ap.add_argument("--sql", type=Path, default=Path("sql"))
    ap.add_argument("--report", type=Path, default=Path("reports/database_build_report.md"))
    args = ap.parse_args()

    orders_csv = pd.read_csv(args.processed / "orders_clean.csv", dtype={"postal_code": str}, keep_default_na=False, na_values=[])
    people_csv = pd.read_csv(args.processed / "people_clean.csv", dtype=str, keep_default_na=False, na_values=[])
    returns_csv = pd.read_csv(args.processed / "returns_clean.csv", dtype=str, keep_default_na=False, na_values=[])

    if args.db.exists():
        args.db.unlink()
    con = sqlite3.connect(args.db)
    con.execute("PRAGMA foreign_keys = ON")
    sqlite_version = sqlite3.sqlite_version

    # 1-2. schema and staging ------------------------------------------------------
    con.executescript((args.sql / "01_schema.sql").read_text(encoding="utf-8"))
    con.execute("PRAGMA foreign_keys = ON")  # executescript may reset the session
    orders_csv.to_sql("stg_orders", con, index=False)
    people_csv.to_sql("stg_people", con, index=False)
    returns_csv.to_sql("stg_returns", con, index=False)

    # 3. load (constraints are enforced here) -------------------------------------
    try:
        con.executescript("BEGIN;\n" + (args.sql / "02_load_from_staging.sql").read_text(encoding="utf-8") + "\nCOMMIT;")
        record("L1", "Load into normalised tables succeeded with all PRIMARY KEY, FOREIGN KEY and CHECK constraints enforced", True)
    except sqlite3.Error as exc:
        record("L1", "Load into normalised tables succeeded with all constraints enforced", False, str(exc))
        con.close()
        sys.exit(1)

    # 4. drop staging ---------------------------------------------------------------
    for t in ("stg_orders", "stg_people", "stg_returns"):
        con.execute(f"DROP TABLE {t}")
    con.commit()

    q = lambda sql: con.execute(sql).fetchone()[0]  # noqa: E731

    # 5. verification ---------------------------------------------------------------
    fk_viol = con.execute("PRAGMA foreign_key_check").fetchall()
    record("V1", "PRAGMA foreign_key_check reports no orphan rows", not fk_viol, f"{len(fk_viol)} violations")
    integ = q("PRAGMA integrity_check")
    record("V2", "PRAGMA integrity_check", integ == "ok", str(integ))

    expected = {
        "regions": 4,
        "states": int(orders_csv.groupby(["country", "state_province"]).ngroups),
        "customers": int(orders_csv["customer_id"].nunique()),
        "products": int(orders_csv["product_key"].nunique()),
        "orders": int(orders_csv["order_id"].nunique()),
        "order_returns": len(returns_csv),
        "order_lines": len(orders_csv),
    }
    for table, n in expected.items():
        got = q(f"SELECT COUNT(*) FROM {table}")
        record("V3", f"{table}: row count equals the cleaned CSV", got == n, f"{got:,} vs {n:,}")

    for col in ("sales", "profit", "quantity", "discount"):
        got = q(f"SELECT SUM({col}) FROM order_lines")
        want = math.fsum(orders_csv[col].astype(float))
        record("V4", f"SUM({col}) in order_lines equals the cleaned CSV (tolerance 1e-6)", abs(got - want) <= 1e-6, f"{got:,.4f} vs {want:,.4f}")

    # Round trip: v_sales must reproduce every original column of the cleaned CSV.
    view = pd.read_sql_query("SELECT * FROM v_sales ORDER BY row_id", con)
    csv = orders_csv.sort_values("row_id").reset_index(drop=True)
    record("V5", "v_sales has one row per source row, in the same row_id order", len(view) == len(csv) and (view["row_id"].values == csv["row_id"].values).all())
    text_cols = ["order_id", "order_date", "ship_date", "ship_mode", "customer_id", "customer_name", "segment", "country", "city",
                 "state_province", "postal_code", "region", "product_id", "category", "sub_category", "product_name", "product_key",
                 "regional_manager", "order_year_month"]
    num_cols = ["sales", "quantity", "discount", "profit", "sales_before_discount", "discount_amount", "order_year", "order_month", "ship_lag_days"]
    flag_cols = {"is_future_dated_order": "is_future_dated_order", "is_customer_id_conflict": "is_customer_id_conflict",
                 "is_repeated_order_product": "is_repeated_order_product", "is_exact_duplicate_line": "is_exact_duplicate_line",
                 "is_ambiguous_product_id": "is_ambiguous_product_id", "is_loss_making": "is_loss_making", "is_returned": "is_returned"}
    bad_text = {c: int((view[c].astype(str) != csv[c].astype(str)).sum()) for c in text_cols}
    bad_num = {c: int((view[c].astype(float) != csv[c].astype(float)).sum()) for c in num_cols}
    bad_flag = {c: int((view[c].astype(int) != csv[src].astype(int)).sum()) for c, src in flag_cols.items()}
    n_cells = len(csv) * (len(text_cols) + len(num_cols) + len(flag_cols))
    mism = {k: v for d in (bad_text, bad_num, bad_flag) for k, v in d.items() if v}
    record("V6", f"Round trip: all {n_cells:,} values read back through the joined view equal the cleaned CSV", not mism, f"mismatching columns: {mism or 'none'}")

    # Relationship facts the design depends on
    record("V7", "Every order has at least one line", q("SELECT COUNT(*) FROM orders o WHERE NOT EXISTS (SELECT 1 FROM order_lines l WHERE l.order_id = o.order_id)") == 0)
    record("V8", "Every customer, product, state and region is used by at least one row",
           q("SELECT COUNT(*) FROM customers c WHERE NOT EXISTS (SELECT 1 FROM order_lines l WHERE l.customer_id = c.customer_id)") == 0
           and q("SELECT COUNT(*) FROM products p WHERE NOT EXISTS (SELECT 1 FROM order_lines l WHERE l.product_key = p.product_key)") == 0
           and q("SELECT COUNT(*) FROM states s WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.country = s.country AND o.state_province = s.state_province)") == 0
           and q("SELECT COUNT(*) FROM regions r WHERE NOT EXISTS (SELECT 1 FROM states s WHERE s.region = r.region)") == 0)
    record("V9", "Original Product IDs and Product Names preserved (distinct counts equal the source)",
           q("SELECT COUNT(DISTINCT product_id) FROM products") == orders_csv["product_id"].nunique()
           and q("SELECT COUNT(DISTINCT product_name) FROM products") == orders_csv["product_name"].nunique(),
           f"{q('SELECT COUNT(DISTINCT product_id) FROM products'):,} IDs, {q('SELECT COUNT(DISTINCT product_name) FROM products'):,} names, {q('SELECT COUNT(*) FROM products'):,} product keys")

    tables = {r[0]: [c[1] for c in con.execute(f"PRAGMA table_info({r[0]})")] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")}
    fks = {t: con.execute(f"PRAGMA foreign_key_list({t})").fetchall() for t in tables}
    con.close()

    passed = sum(1 for c in checks if c[2])
    failed = len(checks) - passed
    L = [
        "# Database Build Report (Stage 3)",
        "",
        "_Generated by `src/build_database.py`. Re-run it to regenerate._",
        "",
        f"**Result: {'ALL CHECKS PASSED' if failed == 0 else 'FAILURES PRESENT'}** ({passed} passed, {failed} failed). SQLite library version: {sqlite_version}.",
        "",
        "## Tables",
        "",
        "| Table | Rows | Columns |",
        "|---|---|---|",
    ]
    for t, cols in tables.items():
        n = expected.get(t)
        L.append(f"| `{t}` | {n:,} | {', '.join(cols)} |")
    L += ["", "## Foreign keys declared", "", "| Child table | Child column(s) | Parent table |", "|---|---|---|"]
    for t, rows in fks.items():
        groups: dict[int, list] = {}
        for r in rows:
            groups.setdefault(r[0], []).append(r)
        for rs in groups.values():
            L.append(f"| `{t}` | {', '.join(r[3] for r in rs)} | `{rs[0][2]}` |")
    L += ["", "## Checks", "", "| ID | Check | Result | Detail |", "|---|---|---|---|"]
    for cid, desc, ok, detail in checks:
        L.append(f"| {cid} | {desc} | {'PASS' if ok else '**FAIL**'} | {detail} |")
    L += [
        "",
        "## Limitations",
        "",
        "- SQLite does not enforce foreign keys unless `PRAGMA foreign_keys = ON` is set on each connection. The build script sets it; any other client must do the same.",
        "- The round-trip check proves the database reproduces the cleaned CSV. It does not prove the source data is correct.",
        "- Dates are stored as ISO text and money as floating point (REAL), which is normal for SQLite but differs from SQL Server (see `docs/06_sqlite_vs_sql_server.md`).",
        "",
    ]
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text("\n".join(L), encoding="utf-8")
    print(f"\n{passed} passed, {failed} failed. Database: {args.db}. Report: {args.report}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
