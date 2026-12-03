"""Stage 6: build the Power BI star-schema tables from the Stage 3 database.

Writes seven CSV files to powerbi/data/ (one fact table, five dimensions and a calendar). These are
row-level derived data, so powerbi/data/ is git-ignored (the raw dataset's redistribution licence is
not verified; see data/README.md). Anyone with the raw file can regenerate them:

    python src/clean_data.py && python src/build_database.py && python src/build_powerbi_model.py

Model (star schema, every relationship many-to-one, single direction, dimension filters fact):

    dim_date ---------\\
    dim_customer -----+
    dim_product ------+---<  fact_sales
    dim_geography ----+
    dim_discount_band-+
    dim_order --------/            (order-level attributes: ship mode, ship lag, returned)

The script also checks the model's integrity (unique keys, no orphan foreign keys, totals that
reconcile with the database) and stops with a non-zero exit code if any check fails.
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "processed" / "superstore.db"
OUT = ROOT / "powerbi" / "data"
AUDIT_DATE = pd.Timestamp("2026-11-29")      # same audit date as src/clean_data.py
BANDS = [(1, "No discount", "0%"), (2, "1-20%", "Up to 20%"), (3, "21-40%", "21% to 40%"), (4, "Over 40%", "Above 40%")]


def band_key(discount: pd.Series) -> pd.Series:
    return pd.cut(discount, [-0.001, 0, 0.2, 0.4, 1], labels=[1, 2, 3, 4]).astype(int)


def build(con: sqlite3.Connection) -> dict[str, pd.DataFrame]:
    v = pd.read_sql("SELECT * FROM v_sales", con)

    geo = (v[["country", "state_province", "region", "regional_manager"]].drop_duplicates()
           .sort_values(["country", "state_province"]).reset_index(drop=True))
    geo.insert(0, "geography_key", np.arange(1, len(geo) + 1))
    gk = geo.set_index(["country", "state_province"])["geography_key"]

    fact = v[["row_id", "order_id", "order_date", "customer_id", "product_key", "country", "state_province",
              "sales", "quantity", "discount", "profit", "sales_before_discount", "discount_amount",
              "is_loss_making", "is_future_dated_order"]].copy()
    fact["geography_key"] = [gk[(c, s)] for c, s in zip(fact.pop("country"), fact.pop("state_province"))]
    fact["discount_band_key"] = band_key(fact["discount"])
    fact = fact[["row_id", "order_id", "order_date", "customer_id", "product_key", "geography_key",
                 "discount_band_key", "sales", "quantity", "discount", "profit", "sales_before_discount",
                 "discount_amount", "is_loss_making", "is_future_dated_order"]].sort_values("row_id")

    dim_order = (v.groupby("order_id").agg(order_date=("order_date", "first"), ship_date=("ship_date", "first"),
                                           ship_mode=("ship_mode", "first"), ship_lag_days=("ship_lag_days", "first"),
                                           is_returned=("is_returned", "max"),
                                           is_future_dated_order=("is_future_dated_order", "max"))
                 .reset_index().drop(columns=["order_date"]))

    dim_customer = (v[["customer_id", "customer_name", "segment"]].drop_duplicates("customer_id")
                    .sort_values("customer_id").reset_index(drop=True))
    dim_product = (v[["product_key", "product_id", "product_name", "category", "sub_category", "is_ambiguous_product_id"]]
                   .drop_duplicates("product_key").sort_values("product_key").reset_index(drop=True))
    dim_band = pd.DataFrame(BANDS, columns=["discount_band_key", "discount_band", "discount_band_label"])
    dim_band["discount_band_sort"] = dim_band["discount_band_key"]

    # Calendar: whole calendar years, no gaps (time-intelligence functions need a contiguous date column).
    first, last = pd.to_datetime(v["order_date"]).min(), pd.to_datetime(v["order_date"]).max()
    days = pd.date_range(f"{first.year}-01-01", f"{last.year}-12-31", freq="D")
    cal = pd.DataFrame({"date": days})
    cal["year"] = cal["date"].dt.year
    cal["quarter_number"] = cal["date"].dt.quarter
    cal["quarter"] = "Q" + cal["quarter_number"].astype(str)
    cal["year_quarter"] = cal["year"].astype(str) + "-Q" + cal["quarter_number"].astype(str)
    cal["month_number"] = cal["date"].dt.month
    cal["month_name"] = cal["date"].dt.strftime("%B")
    cal["month_short"] = cal["date"].dt.strftime("%b")
    cal["year_month"] = cal["date"].dt.strftime("%Y-%m")
    cal["year_month_sort"] = cal["year"] * 100 + cal["month_number"]
    cal["week_of_year"] = cal["date"].dt.isocalendar().week.astype(int)
    cal["day_of_week_number"] = cal["date"].dt.dayofweek + 1          # 1 = Monday
    cal["day_of_week"] = cal["date"].dt.strftime("%A")
    cal["is_after_audit_date"] = (cal["date"] > AUDIT_DATE).astype(int)
    cal["date"] = cal["date"].dt.date.astype(str)

    return {"fact_sales": fact, "dim_order": dim_order, "dim_customer": dim_customer, "dim_product": dim_product,
            "dim_geography": geo, "dim_discount_band": dim_band, "dim_date": cal}


def check(t: dict[str, pd.DataFrame], con: sqlite3.Connection) -> list[tuple[str, bool, str]]:
    f = t["fact_sales"]
    res = []

    def add(name, ok, note=""):
        res.append((name, bool(ok), note))

    for tbl, key in [("dim_order", "order_id"), ("dim_customer", "customer_id"), ("dim_product", "product_key"),
                     ("dim_geography", "geography_key"), ("dim_discount_band", "discount_band_key"), ("dim_date", "date")]:
        add(f"{tbl}[{key}] is unique and never blank", t[tbl][key].is_unique and t[tbl][key].notna().all())
    add("fact_sales[row_id] is unique", f["row_id"].is_unique)
    for col, tbl, key in [("order_id", "dim_order", "order_id"), ("customer_id", "dim_customer", "customer_id"),
                          ("product_key", "dim_product", "product_key"), ("geography_key", "dim_geography", "geography_key"),
                          ("discount_band_key", "dim_discount_band", "discount_band_key"), ("order_date", "dim_date", "date")]:
        add(f"every fact_sales[{col}] exists in {tbl}[{key}]", f[col].astype(str).isin(t[tbl][key].astype(str)).all())
    d = pd.to_datetime(t["dim_date"]["date"])
    add("dim_date is contiguous (no missing day)", (d.diff().dropna() == pd.Timedelta(days=1)).all(),
        f"{d.min().date()} to {d.max().date()}, {len(d):,} days")
    db = con.execute("SELECT COUNT(*), SUM(sales), SUM(profit), SUM(quantity), COUNT(DISTINCT order_id), COUNT(DISTINCT customer_id) FROM order_lines").fetchone()
    add("fact_sales row count equals order_lines", len(f) == db[0], f"{len(f):,}")
    add("fact_sales sales reconciles to the database", abs(f["sales"].sum() - db[1]) < 1e-6, f"{f['sales'].sum():,.2f}")
    add("fact_sales profit reconciles to the database", abs(f["profit"].sum() - db[2]) < 1e-6, f"{f['profit'].sum():,.2f}")
    add("fact_sales units reconcile to the database", int(f["quantity"].sum()) == db[3], f"{int(f['quantity'].sum()):,}")
    add("distinct orders and customers reconcile", f["order_id"].nunique() == db[4] and f["customer_id"].nunique() == db[5],
        f"{f['order_id'].nunique():,} orders, {f['customer_id'].nunique():,} customers")
    ret = con.execute("SELECT COUNT(*) FROM order_returns").fetchone()[0]
    add("dim_order returned flag equals order_returns", int(t["dim_order"]["is_returned"].sum()) == ret, f"{ret} returned orders")
    add("every order date is inside the calendar", pd.to_datetime(f["order_date"]).between(d.min(), d.max()).all())
    add("discount_band_key matches the band rule", (band_key(f["discount"]) == f["discount_band_key"]).all())
    return res


def main() -> None:
    if not DB.exists():
        sys.exit(f"{DB} not found. Build it first: python src/build_database.py")
    OUT.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB) as con:
        tables = build(con)
        results = check(tables, con)
    for name, df in tables.items():
        df.to_csv(OUT / f"{name}.csv", index=False)
        print(f"  {name:18s} {len(df):>7,} rows x {df.shape[1]:>2} columns")
    bad = [r for r in results if not r[1]]
    print(f"Integrity checks: {len(results) - len(bad)} of {len(results)} passed")
    for name, ok, note in results:
        if not ok:
            print("  FAIL:", name, note)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
