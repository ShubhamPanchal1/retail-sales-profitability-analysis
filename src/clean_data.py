#!/usr/bin/env python3
"""Stage 2.3: clean the converted Superstore data and add analysis-ready fields.

Input : data/interim/{orders,people,returns}.csv   (lossless conversion, step 2.1)
Output: data/processed/{orders_clean,people_clean,returns_clean}.csv
        reports/cleaning_log.md        (what changed, how many rows, why)
        docs/data_dictionary.md        (every column: source, type, meaning)

Principles
----------
* No row is deleted. Suspicious rows are FLAGGED, not removed.
* No original value is overwritten except the postal-code repair (step 3), which only
  restores a leading zero that the source lost.
* Product names are NOT standardised: Product IDs that carry several names are
  different products (see docs/03_data_cleaning_decisions.md), so a composite key is
  added instead.
* Every step is counted and written to the log. Hard post-conditions stop the run if
  anything unexpected happened (row count, totals, nulls, unmatched joins).

Usage (from the repository root):
    python src/clean_data.py
"""
from __future__ import annotations

import argparse
import math
from pathlib import Path

import pandas as pd

# Fixed reference date so results do not change depending on the day the script is run.
# It is the date on which the future-dated orders were first identified in the audit.
AUDIT_DATE = pd.Timestamp("2026-11-29")
UNIT_PRICE_TOLERANCE = 1.001  # max/min ratio treated as "same unit price"

RENAME = {
    "Row ID": "row_id", "Order ID": "order_id", "Order Date": "order_date", "Ship Date": "ship_date",
    "Ship Mode": "ship_mode", "Customer ID": "customer_id", "Customer Name": "customer_name",
    "Segment": "segment", "Country/Region": "country", "City": "city", "State/Province": "state_province",
    "Postal Code": "postal_code", "Region": "region", "Product ID": "product_id", "Category": "category",
    "Sub-Category": "sub_category", "Product Name": "product_name", "Sales": "sales",
    "Quantity": "quantity", "Discount": "discount", "Profit": "profit",
}
ORIGINAL_COLS = list(RENAME.values())

# (column, origin, type, description)  -> also used to generate docs/data_dictionary.md
SPEC = [
    ("row_id", "Row ID", "integer", "Unique row number from the source. Not a business key."),
    ("order_id", "Order ID", "text", "Order identifier. One order has one or more lines (rows)."),
    ("order_date", "Order Date", "date", "Date the order was placed (ISO, YYYY-MM-DD)."),
    ("ship_date", "Ship Date", "date", "Date the order was shipped."),
    ("ship_mode", "Ship Mode", "text", "Shipping service: Standard Class, Second Class, First Class, Same Day."),
    ("customer_id", "Customer ID", "text", "Customer identifier."),
    ("customer_name", "Customer Name", "text", "Customer name."),
    ("segment", "Segment", "text", "Customer segment: Consumer, Corporate, Home Office."),
    ("country", "Country/Region", "text", "United States or Canada."),
    ("city", "City", "text", "City. Not unique across states: always pair with state_province."),
    ("state_province", "State/Province", "text", "US state (48 states plus DC) or Canadian province."),
    ("postal_code", "Postal Code", "text", "US ZIP (5 digits, leading zero restored) or Canadian 3-character prefix."),
    ("region", "Region", "text", "Sales region: Central, East, South, West. Shared by US and Canada."),
    ("product_id", "Product ID", "text", "Product identifier. NOT unique per product: some IDs carry more than one product."),
    ("category", "Category", "text", "Furniture, Office Supplies, Technology."),
    ("sub_category", "Sub-Category", "text", "17 sub-categories, each inside exactly one category."),
    ("product_name", "Product Name", "text", "Product name exactly as in the source (not standardised)."),
    ("sales", "Sales", "decimal", "Line revenue after discount (see sales_before_discount)."),
    ("quantity", "Quantity", "integer", "Units on the line."),
    ("discount", "Discount", "decimal", "Discount rate applied, 0 to 0.8."),
    ("profit", "Profit", "decimal", "Line profit. Negative means the line lost money."),
    ("order_year", "derived", "integer", "Year of order_date."),
    ("order_quarter", "derived", "integer", "Quarter (1-4) of order_date."),
    ("order_month", "derived", "integer", "Month (1-12) of order_date."),
    ("order_year_month", "derived", "text", "YYYY-MM of order_date, for monthly trends."),
    ("ship_lag_days", "derived", "integer", "Days from order_date to ship_date."),
    ("is_future_dated_order", "flag", "0/1", f"1 if order_date is after the audit date {AUDIT_DATE.date()}. Signals the synthetic timeline."),
    ("is_future_dated_ship", "flag", "0/1", f"1 if ship_date is after {AUDIT_DATE.date()}."),
    ("is_repeated_order_product", "flag", "0/1", "1 if the same order has this product_id on more than one line."),
    ("line_repeat_type", "flag", "text", "none, same_unit_price (looks like a split line), different_unit_price, identical_line, different_product_name."),
    ("is_exact_duplicate_line", "flag", "0/1", "1 for the LATER copy of a line identical to an earlier one in every column except row_id."),
    ("product_key", "derived", "text", "product_id, a space-pipe-space separator, then product_name. Use this, not product_id, for product-level analysis."),
    ("is_ambiguous_product_id", "flag", "0/1", "1 if this product_id appears with more than one product_name."),
    ("is_customer_id_conflict", "flag", "0/1", "1 if this order_id appears with more than one customer_id."),
    ("is_returned", "flag", "0/1", "1 if the order appears in the Returns sheet (order-level, not line-level)."),
    ("regional_manager", "joined", "text", "Manager of the row's region, from the People sheet."),
    ("sales_before_discount", "derived", "decimal", "sales / (1 - discount), rounded to 4 decimals. Inferred, assumes sales is net of discount."),
    ("discount_amount", "derived", "decimal", "sales_before_discount - sales, rounded to 4 decimals. Revenue given away as discount."),
    ("row_profit_margin", "derived", "decimal", "profit / sales for the row, rounded to 6 decimals. Row-level exploration only: never average it to get a margin."),
    ("is_loss_making", "flag", "0/1", "1 if profit < 0."),
]

log: list[tuple[str, str, str, str]] = []  # (step, action, rows affected, why)


def step(name: str, action: str, rows, why: str) -> None:
    n = f"{rows:,}" if isinstance(rows, (int,)) else str(rows)
    log.append((name, action, n, why))
    print(f"[{name}] {action}: {n}")


def fsum(s: pd.Series) -> float:
    return math.fsum(s.astype(float))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--interim", type=Path, default=Path("data/interim"))
    ap.add_argument("--processed", type=Path, default=Path("data/processed"))
    ap.add_argument("--log", type=Path, default=Path("reports/cleaning_log.md"))
    ap.add_argument("--dictionary", type=Path, default=Path("docs/data_dictionary.md"))
    args = ap.parse_args()

    raw = pd.read_csv(args.interim / "orders.csv", dtype=str, keep_default_na=False, na_values=[])
    returns = pd.read_csv(args.interim / "returns.csv", dtype=str, keep_default_na=False, na_values=[])
    people = pd.read_csv(args.interim / "people.csv", dtype=str, keep_default_na=False, na_values=[])
    n_rows = len(raw)
    totals_before = {c: fsum(raw[c]) for c in ["Sales", "Profit", "Quantity", "Discount"]}

    # 1. column names -------------------------------------------------------------
    df = raw.rename(columns=RENAME)
    step("1", "Columns renamed to snake_case", len(RENAME), "Consistent names work in SQL, Python and Power BI without quoting.")

    # 2. data types ---------------------------------------------------------------
    df["row_id"] = df["row_id"].astype(int)
    df["quantity"] = df["quantity"].astype(int)
    for c in ["sales", "discount", "profit"]:
        df[c] = df[c].astype(float)
    df["order_date"] = pd.to_datetime(df["order_date"], format="%Y-%m-%d")
    df["ship_date"] = pd.to_datetime(df["ship_date"], format="%Y-%m-%d")
    step("2", "Types set (dates, integers, decimals)", n_rows, "Dates and numbers must be real types so sorting, grouping and arithmetic are correct.")

    # 3. postal codes -------------------------------------------------------------
    us = df["country"] == "United States"
    short = us & (df["postal_code"].str.len() == 4) & df["postal_code"].str.fullmatch(r"\d+")
    kept_zero = int((us & (df["postal_code"].str.len() == 5) & df["postal_code"].str.startswith("0")).sum())
    states_fixed = sorted(df.loc[short, "state_province"].unique())
    df.loc[short, "postal_code"] = "0" + df.loc[short, "postal_code"]
    assert (df.loc[us, "postal_code"].str.fullmatch(r"\d{5}")).all(), "US postal codes not all 5 digits after repair"
    ca = df["country"] == "Canada"
    assert (df.loc[ca, "postal_code"].str.fullmatch(r"[A-Z]\d[A-Z]")).all(), "Canadian codes not all letter-digit-letter"
    step("3", "US postal codes: leading zero restored", int(short.sum()),
         f"Excel dropped the zero from ZIPs starting with 0. All repaired rows are in {', '.join(states_fixed)} "
         f"(states where such ZIPs exist). {kept_zero} other rows kept their zero in the source, which confirms the pattern.")

    # 4. date-derived fields ------------------------------------------------------
    df["order_year"] = df["order_date"].dt.year
    df["order_quarter"] = df["order_date"].dt.quarter
    df["order_month"] = df["order_date"].dt.month
    df["order_year_month"] = df["order_date"].dt.strftime("%Y-%m")
    df["ship_lag_days"] = (df["ship_date"] - df["order_date"]).dt.days
    step("4", "Added order_year, order_quarter, order_month, order_year_month, ship_lag_days", n_rows, "Needed for trends, seasonality and delivery-time analysis.")

    # 5. future-dated flags -------------------------------------------------------
    df["is_future_dated_order"] = df["order_date"] > AUDIT_DATE
    df["is_future_dated_ship"] = df["ship_date"] > AUDIT_DATE
    fo = int(df["is_future_dated_order"].sum())
    fo_orders = int(df.loc[df["is_future_dated_order"], "order_id"].nunique())
    step("5", "Flagged orders dated after the audit date (rows kept)", f"{fo:,} rows / {fo_orders:,} orders",
         f"Real transactions cannot be dated after {AUDIT_DATE.date()}, so the timeline is synthetic. Kept and flagged, so analysis can run with and without them.")
    step("5b", "Flagged ship dates after the audit date", int(df["is_future_dated_ship"].sum()), "Same reason as above.")

    # 6. repeated order + product lines -------------------------------------------
    key = ["order_id", "product_id"]
    cols_wo_id = [c for c in ORIGINAL_COLS if c != "row_id"]
    df["is_repeated_order_product"] = df.groupby(key)["row_id"].transform("size") > 1
    unit = df["sales"] / (df["quantity"] * (1 - df["discount"]))
    types: dict[int, str] = {}
    for _, g in df[df["is_repeated_order_product"]].groupby(key):
        if g["product_name"].nunique() > 1:
            t = "different_product_name"
        elif len(g[cols_wo_id].drop_duplicates()) == 1:
            t = "identical_line"
        elif unit[g.index].max() / unit[g.index].min() <= UNIT_PRICE_TOLERANCE:
            t = "same_unit_price"
        else:
            t = "different_unit_price"
        for i in g.index:
            types[i] = t
    df["line_repeat_type"] = [types.get(i, "none") for i in df.index]
    df["is_exact_duplicate_line"] = df.duplicated(subset=cols_wo_id, keep="first")
    by_type = df.loc[df["is_repeated_order_product"], "line_repeat_type"].value_counts().to_dict()
    step("6", "Flagged repeated order+product lines (rows kept)", int(df["is_repeated_order_product"].sum()),
         f"Breakdown by row: {by_type}. Most look like one product split over two lines; they may be legitimate, so none are deleted.")
    step("6b", "Flagged exact duplicate lines (later copy only, rows kept)", int(df["is_exact_duplicate_line"].sum()),
         "Identical in every column except row_id. Could be a data-entry duplicate; kept so a sensitivity check can measure the effect.")

    # 7. product key --------------------------------------------------------------
    df["product_key"] = df["product_id"] + " | " + df["product_name"]
    df["is_ambiguous_product_id"] = df.groupby("product_id")["product_name"].transform("nunique") > 1
    amb_ids = int(df.loc[df["is_ambiguous_product_id"], "product_id"].nunique())
    step("7", "Added product_key and flagged ambiguous Product IDs (names NOT changed)",
         f"{int(df['is_ambiguous_product_id'].sum()):,} rows / {amb_ids} Product IDs",
         "Product IDs with several names are different products (very different prices), so renaming them to one name would mislabel real products.")

    # 8. customer conflict --------------------------------------------------------
    df["is_customer_id_conflict"] = df.groupby("order_id")["customer_id"].transform("nunique") > 1
    step("8", "Flagged orders carrying more than one Customer ID (rows kept)", f"{int(df['is_customer_id_conflict'].sum())} rows / {df.loc[df['is_customer_id_conflict'], 'order_id'].nunique()} orders",
         "One customer name appears under four IDs. Customer-level metrics treat IDs as given; this flag allows a check without them.")

    # 9. returns and people joins -------------------------------------------------
    returned_ids = set(returns["Order ID"])
    assert returned_ids <= set(df["order_id"]), "Some returned orders are missing from Orders"
    df["is_returned"] = df["order_id"].isin(returned_ids)
    assert len(people) == people["Region"].nunique(), "People sheet has duplicate regions"
    df["regional_manager"] = df["region"].map(dict(zip(people["Region"], people["Regional Manager"])))
    assert df["regional_manager"].notna().all(), "Some regions have no manager"
    step("9", "Joined returns (order level) and regional manager", f"{int(df['is_returned'].sum()):,} returned rows / {len(returned_ids)} orders",
         "Return flag is order-level: every line of a returned order is marked. Sales and profit are NOT reduced for returns (not documented in the source).")

    # 10. derived money fields ----------------------------------------------------
    assert (df["sales"] > 0).all() and (df["discount"] < 1).all()
    df["sales_before_discount"] = (df["sales"] / (1 - df["discount"])).round(4)
    df["discount_amount"] = (df["sales_before_discount"] - df["sales"]).round(4)
    df["row_profit_margin"] = (df["profit"] / df["sales"]).round(6)
    df["is_loss_making"] = df["profit"] < 0
    step("10", "Added sales_before_discount, discount_amount, row_profit_margin, is_loss_making", n_rows,
         "Shows how much revenue discounts gave away and which lines lose money. Pre-discount values are inferred, not provided (see data dictionary).")

    # flags -> 0/1 ----------------------------------------------------------------
    flag_cols = [c for c in df.columns if c.startswith("is_")]
    df[flag_cols] = df[flag_cols].astype(int)

    # column order ----------------------------------------------------------------
    order = [s[0] for s in SPEC]
    assert set(order) == set(df.columns), f"Column spec mismatch: {set(order) ^ set(df.columns)}"
    df = df[order]

    # ---- hard post-conditions ---------------------------------------------------
    assert len(df) == n_rows, "Row count changed"
    totals_after = {c: fsum(df[c.lower()]) for c in ["Sales", "Profit", "Quantity", "Discount"]}
    for c in totals_before:
        assert totals_before[c] == totals_after[c], f"Control total changed for {c}"
    assert df["row_id"].is_unique, "row_id not unique"
    assert not df.isna().any().any(), "Nulls present after cleaning"
    assert (df["ship_lag_days"] >= 0).all()

    # ---- write -----------------------------------------------------------------
    args.processed.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.processed / "orders_clean.csv", index=False, date_format="%Y-%m-%d", lineterminator="\n")
    returns.rename(columns={"Order ID": "order_id", "Returned": "returned"}).to_csv(args.processed / "returns_clean.csv", index=False, lineterminator="\n")
    people.rename(columns={"Regional Manager": "regional_manager", "Region": "region"}).to_csv(args.processed / "people_clean.csv", index=False, lineterminator="\n")

    # ---- log -------------------------------------------------------------------
    L = [
        "# Cleaning Log (Stage 2.3)",
        "",
        "_Generated by `src/clean_data.py`. Re-run it to regenerate._",
        "",
        f"Input: `data/interim/orders.csv` ({n_rows:,} rows). Output: `data/processed/orders_clean.csv` ({len(df):,} rows, {len(df.columns)} columns).",
        f"Audit reference date used for future-dating: **{AUDIT_DATE.date()}**.",
        "",
        "## Steps",
        "",
        "| Step | Action | Rows affected | Why |",
        "|---|---|---|---|",
    ]
    for s, a, n, w in log:
        L.append(f"| {s} | {a} | {n} | {w} |")
    L += ["", "## Control totals (must not change)", "", "| Measure | Before cleaning | After cleaning | Equal |", "|---|---|---|---|"]
    for c in totals_before:
        L.append(f"| Sum of {c} | {totals_before[c]:,.4f} | {totals_after[c]:,.4f} | {totals_before[c] == totals_after[c]} |")
    L += [
        "",
        "## Post-conditions checked (the run stops if any fails)",
        "",
        "- Row count unchanged; `row_id` unique.",
        "- Sales, Profit, Quantity and Discount totals identical before and after.",
        "- No missing values in any column.",
        "- Every US postal code has 5 digits; every Canadian code is letter-digit-letter.",
        "- Every returned order exists in Orders; every region has a manager.",
        "- No ship date before its order date.",
        "",
        "## Flag summary",
        "",
        "| Flag | Rows flagged |",
        "|---|---|",
    ]
    for c in flag_cols:
        L.append(f"| {c} | {int(df[c].sum()):,} |")
    L += [
        "",
        "## Not resolved by cleaning (carried forward as limitations)",
        "",
        "- Timeline is synthetic; future-dated rows are flagged, not removed.",
        "- Unknown whether Sales and Profit already account for returns.",
        "- Product IDs shared by different products are flagged; analysis must use `product_key`.",
        "- Canadian postal codes are 3-character prefixes only.",
        "- Alaska and Hawaii do not appear in the data.",
        "",
    ]
    args.log.parent.mkdir(parents=True, exist_ok=True)
    args.log.write_text("\n".join(L), encoding="utf-8")

    D = [
        "# Data Dictionary: `orders_clean.csv`",
        "",
        "_Generated by `src/clean_data.py`._",
        "",
        f"{len(df):,} rows, {len(df.columns)} columns. One row is one order line. Origin: **original** columns come from the source (renamed), **derived** are calculated, **flag** are 0/1 markers, **joined** come from another sheet.",
        "",
        "| Column | Origin | Type | Meaning |",
        "|---|---|---|---|",
    ]
    for col, origin, typ, desc in SPEC:
        o = f"original (`{origin}`)" if origin in RENAME else origin
        D.append(f"| `{col}` | {o} | {typ} | {desc} |")
    D += ["", "Companion files: `returns_clean.csv` (order_id, returned) and `people_clean.csv` (regional_manager, region).", ""]
    args.dictionary.parent.mkdir(parents=True, exist_ok=True)
    args.dictionary.write_text("\n".join(D), encoding="utf-8")
    print(f"\nWrote {args.processed / 'orders_clean.csv'}, {args.log}, {args.dictionary}")


if __name__ == "__main__":
    main()
