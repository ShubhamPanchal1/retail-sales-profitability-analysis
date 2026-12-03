"""Stage 6: business KPIs.

Reads the joined sales view (v_sales) from the Stage 3 SQLite database and writes one small
aggregate CSV per KPI group to reports/kpis/. These aggregates contain no row-level data, so they
can be committed. They are the reference values the Power BI dashboard is checked against.

Definitions (also in docs/09_kpi_definitions.md):
  revenue          = SUM(sales)                      (assumed to be net of discount)
  profit           = SUM(profit)
  profit margin    = SUM(profit) / SUM(sales)        (ratio of totals, never an average of row margins)
  orders           = COUNT DISTINCT order_id
  customers        = COUNT DISTINCT customer_id
  AOV              = SUM(sales) / orders             (average order value)
  YoY growth       = (this year - last year) / last year
  repeat rate      = customers with 2+ distinct orders / customers
  retention (year) = customers active in year Y-1 who are also active in Y / customers active in Y-1
  return rate      = returned orders / orders        (order level; sales and profit are NOT netted)

Run from the repository root:  python src/build_kpis.py
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "processed" / "superstore.db"
OUT = ROOT / "reports" / "kpis"
BAND_LABELS = ["No discount", "1-20%", "21-40%", "Over 40%"]


def load_sales() -> pd.DataFrame:
    if not DB.exists():
        sys.exit(f"{DB} not found. Build it first: python src/build_database.py")
    with sqlite3.connect(DB) as con:
        d = pd.read_sql("SELECT * FROM v_sales", con)
    d["order_date"] = pd.to_datetime(d["order_date"])
    d["discount_band"] = pd.cut(d["discount"], [-0.001, 0, 0.2, 0.4, 1], labels=BAND_LABELS).astype(str)
    return d


def pct(x, y):
    """Percentage x / y, NaN when y is 0."""
    return np.where(y == 0, np.nan, 100 * x / y)


def summarise(g: pd.DataFrame) -> pd.Series:
    """Core KPIs for any slice of order lines."""
    sales, profit = g["sales"].sum(), g["profit"].sum()
    orders, customers = g["order_id"].nunique(), g["customer_id"].nunique()
    return pd.Series({
        "order_lines": len(g), "orders": orders, "customers": customers, "units": int(g["quantity"].sum()),
        "sales": sales, "profit": profit,
        "profit_margin_pct": 100 * profit / sales if sales else np.nan,
        "avg_order_value": sales / orders if orders else np.nan,
    })


def by(d: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    return d.groupby(cols, sort=False).apply(summarise, include_groups=False).reset_index()


def add_share(t: pd.DataFrame, col: str = "sales", name: str = "share_of_sales_pct") -> pd.DataFrame:
    t[name] = 100 * t[col] / t[col].sum()
    return t


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    d = load_sales()
    d["order_year"] = d["order_date"].dt.year
    files: dict[str, pd.DataFrame] = {}

    # 1. Headline ---------------------------------------------------------------------------
    h = summarise(d).to_frame().T
    h["avg_lines_per_order"] = len(d) / d["order_id"].nunique()
    h["avg_units_per_order"] = d["quantity"].sum() / d["order_id"].nunique()
    h["first_order_date"] = d["order_date"].min().date().isoformat()
    h["last_order_date"] = d["order_date"].max().date().isoformat()
    files["01_headline"] = h

    # 2. Yearly trend and year-over-year growth ----------------------------------------------
    y = by(d, ["order_year"]).sort_values("order_year").reset_index(drop=True)
    y["future_dated_lines"] = d.groupby("order_year")["is_future_dated_order"].sum().values
    for c in ["sales", "profit", "orders", "customers", "avg_order_value"]:
        y[f"{c}_yoy_pct"] = 100 * (y[c] / y[c].shift(1) - 1)
    y["margin_change_pts"] = y["profit_margin_pct"] - y["profit_margin_pct"].shift(1)
    files["02_yearly_yoy"] = y

    # 3. Customers: repeat purchase and year-to-year retention -------------------------------
    per_cust = d.groupby("customer_id")["order_id"].nunique()
    rep = pd.DataFrame([{
        "customers": len(per_cust), "repeat_customers": int((per_cust >= 2).sum()),
        "repeat_purchase_rate_pct": 100 * (per_cust >= 2).mean(),
        "avg_orders_per_customer": per_cust.mean(), "median_orders_per_customer": per_cust.median(),
        "customers_with_1_order": int((per_cust == 1).sum()),
    }])
    files["03a_repeat_purchase"] = rep
    active = {yr: set(g["customer_id"]) for yr, g in d.groupby("order_year")}
    rows = []
    first_year = d.groupby("customer_id")["order_year"].min()
    for yr in sorted(active):
        row = {"order_year": yr, "active_customers": len(active[yr]),
               "new_customers": int((first_year.loc[list(active[yr])] == yr).sum())}
        if yr - 1 in active:
            kept = len(active[yr] & active[yr - 1])
            row.update(prior_year_customers=len(active[yr - 1]), retained_customers=kept,
                       retention_rate_pct=100 * kept / len(active[yr - 1]))
        rows.append(row)
    ret = pd.DataFrame(rows)
    ret["returning_customers"] = ret["active_customers"] - ret["new_customers"]
    ysales = d.assign(first=d["customer_id"].map(first_year)).assign(is_new=lambda x: x["first"] == x["order_year"])
    sh = ysales.groupby(["order_year", "is_new"])["sales"].sum().unstack(fill_value=0)
    ret["returning_sales_pct"] = ret["order_year"].map(100 * sh[False] / (sh[False] + sh[True]))
    files["03b_retention_by_year"] = ret

    # 4. Returns -----------------------------------------------------------------------------
    o = d.groupby("order_id").agg(sales=("sales", "sum"), profit=("profit", "sum"),
                                  returned=("is_returned", "max"), year=("order_year", "min")).reset_index()
    r_all = pd.DataFrame([{
        "orders": len(o), "returned_orders": int(o["returned"].sum()),
        "return_rate_pct": 100 * o["returned"].mean(),
        "sales_in_returned_orders": o.loc[o["returned"] == 1, "sales"].sum(),
        "returned_sales_share_pct": 100 * o.loc[o["returned"] == 1, "sales"].sum() / o["sales"].sum(),
    }])
    files["04a_returns_overall"] = r_all
    cat_ret = (d.groupby(["category", "order_id"])["is_returned"].max().reset_index()
                 .groupby("category")["is_returned"].agg(orders_with_category="size", returned_orders="sum").reset_index())
    cat_ret["return_rate_pct"] = 100 * cat_ret["returned_orders"] / cat_ret["orders_with_category"]
    files["04b_returns_by_category"] = cat_ret.sort_values("return_rate_pct", ascending=False)
    yr_ret = o.groupby("year")["returned"].agg(orders="size", returned_orders="sum").reset_index()
    yr_ret["return_rate_pct"] = 100 * yr_ret["returned_orders"] / yr_ret["orders"]
    files["04c_returns_by_year"] = yr_ret

    # 5. Discount performance ----------------------------------------------------------------
    b = by(d, ["discount_band"])
    b["discount_band"] = pd.Categorical(b["discount_band"], BAND_LABELS, ordered=True)
    b = b.sort_values("discount_band").reset_index(drop=True)
    b["loss_making_lines_pct"] = b["discount_band"].map(d.groupby("discount_band")["is_loss_making"].mean() * 100)
    b = add_share(b)
    b["share_of_lines_pct"] = 100 * b["order_lines"] / b["order_lines"].sum()
    b["discount_given"] = b["discount_band"].map(d.groupby("discount_band")["discount_amount"].sum())
    files["05a_discount_bands"] = b
    disc = pd.DataFrame([{
        "list_price_sales": d["sales_before_discount"].sum(), "discount_given": d["discount_amount"].sum(),
        "avg_discount_pct_list_weighted": 100 * d["discount_amount"].sum() / d["sales_before_discount"].sum(),
        "avg_discount_pct_line_mean": 100 * d["discount"].mean(),
        "discounted_lines_pct": 100 * (d["discount"] > 0).mean(),
        "profit_on_discounted_lines": d.loc[d["discount"] > 0, "profit"].sum(),
        "profit_on_undiscounted_lines": d.loc[d["discount"] == 0, "profit"].sum(),
        "loss_on_lines_with_discount_30pct_plus": d.loc[(d["discount"] >= 0.3) & (d["profit"] < 0), "profit"].sum(),
        "total_losses_all_lines": d.loc[d["profit"] < 0, "profit"].sum(),
    }])
    files["05b_discount_overall"] = disc
    files["05c_discount_by_year"] = (d.groupby("order_year").apply(lambda g: pd.Series({
        "avg_discount_pct_list_weighted": 100 * g["discount_amount"].sum() / g["sales_before_discount"].sum(),
        "discounted_lines_pct": 100 * (g["discount"] > 0).mean(),
        "discount_given": g["discount_amount"].sum(), "margin_pct": 100 * g["profit"].sum() / g["sales"].sum(),
    }), include_groups=False).reset_index())

    # 6. Product profitability ---------------------------------------------------------------
    cat = add_share(by(d, ["category"]).sort_values("profit", ascending=False).reset_index(drop=True))
    cat["share_of_profit_pct"] = 100 * cat["profit"] / cat["profit"].sum()
    files["06a_category"] = cat
    sub = by(d, ["category", "sub_category"]).sort_values("profit", ascending=False).reset_index(drop=True)
    sub["avg_discount_pct"] = sub["sub_category"].map(d.groupby("sub_category")["discount"].mean() * 100)
    sub["loss_making_lines_pct"] = sub["sub_category"].map(d.groupby("sub_category")["is_loss_making"].mean() * 100)
    sub["profit_rank"] = sub["profit"].rank(ascending=False, method="min").astype(int)
    files["06b_subcategory"] = sub
    p = d.groupby("product_key").agg(category=("category", "first"), sub_category=("sub_category", "first"),
                                     order_lines=("row_id", "count"), sales=("sales", "sum"), profit=("profit", "sum"),
                                     avg_discount_pct=("discount", lambda s: 100 * s.mean())).reset_index()
    p["profit_margin_pct"] = 100 * p["profit"] / p["sales"]
    p = p[p["order_lines"] >= 5]
    files["06c_top10_products"] = p.sort_values(["profit", "product_key"], ascending=[False, True]).head(10)
    files["06d_bottom10_products"] = p.sort_values(["profit", "product_key"]).head(10)
    pa = d.groupby("product_key")["sales"].sum().sort_values(ascending=False)
    cum = pa.cumsum() / pa.sum()
    files["06e_product_concentration"] = pd.DataFrame([{
        "products": len(pa), "products_for_80pct_of_sales": int((cum.shift(fill_value=0) < 0.8).sum()),
        "share_of_products_for_80pct_pct": 100 * (cum.shift(fill_value=0) < 0.8).sum() / len(pa),
    }])

    # 7. Regional performance ----------------------------------------------------------------
    reg = add_share(by(d, ["region", "regional_manager"]).sort_values("sales", ascending=False).reset_index(drop=True))
    reg["avg_discount_pct"] = reg["region"].map(d.groupby("region")["discount"].mean() * 100)
    ret_r = d.groupby(["region", "order_id"])["is_returned"].max().groupby("region").mean() * 100
    reg["return_rate_pct"] = reg["region"].map(ret_r)
    reg["share_of_profit_pct"] = 100 * reg["profit"] / reg["profit"].sum()
    files["07a_region"] = reg
    st = by(d, ["country", "state_province", "region"]).sort_values("profit", ascending=False).reset_index(drop=True)
    files["07b_state"] = st
    files["07c_region_by_year"] = by(d, ["region", "order_year"]).sort_values(["region", "order_year"])
    files["07d_region_category_profit"] = d.pivot_table(index="region", columns="category", values="profit", aggfunc="sum").reset_index()

    # 8. Segment (used by the customer page) -------------------------------------------------
    seg = add_share(by(d, ["segment"]).sort_values("sales", ascending=False).reset_index(drop=True))
    seg["repeat_purchase_rate_pct"] = seg["segment"].map(
        d.groupby(["segment", "customer_id"])["order_id"].nunique().ge(2).groupby("segment").mean() * 100)
    files["08_segment"] = seg

    counts = {"order_lines", "orders", "customers", "units", "future_dated_lines", "active_customers", "new_customers",
              "prior_year_customers", "retained_customers", "returning_customers", "repeat_customers",
              "customers_with_1_order", "returned_orders", "orders_with_category", "products",
              "products_for_80pct_of_sales", "profit_rank"}
    for name, df in files.items():
        df = df.copy()
        for c in df.columns:                         # .map() on a categorical column returns object dtype; make numbers numeric
            if df[c].dtype == object or str(df[c].dtype) == "category":
                try:
                    df[c] = pd.to_numeric(df[c])
                except (ValueError, TypeError):
                    pass
        df = df.round(4)
        for c in counts & set(df.columns):
            df[c] = df[c].astype("Int64")           # counts are whole numbers; keep them free of ".0"
        df.to_csv(OUT / f"{name}.csv", index=False)
    print(f"Wrote {len(files)} KPI files to {OUT.relative_to(ROOT)}")
    hh = files["01_headline"].iloc[0]
    print(f"Revenue {hh.sales:,.2f}  Profit {hh.profit:,.2f}  Margin {hh.profit_margin_pct:.2f}%  "
          f"Orders {int(hh.orders):,}  Customers {int(hh.customers):,}  AOV {hh.avg_order_value:,.2f}")


if __name__ == "__main__":
    main()
