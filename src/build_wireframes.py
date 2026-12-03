"""Stage 6: draw the five dashboard page wireframes (layout only, no data).

Each box names the visual type, the fields or measures it uses and the question it answers. No chart
shows numbers, so nothing here can be mistaken for a result. The output is deterministic SVG.

Run from the repository root:  python src/build_wireframes.py
"""
from __future__ import annotations

from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dashboard" / "wireframes"
BLUE, RED, GREY, DARK, BG = "#2a6f97", "#c0392b", "#9aa5b1", "#22303c", "#f4f6f8"
W, H = 1280, 720

PAGES = [
    ("01_executive_overview", "1. Executive Overview", "How is the business doing, and is it getting better?",
     ["Year", "Region", "Category"],
     [("card", 20, 130, 195, 90, "Total Sales", "Sales YoY %"), ("card", 227, 130, 195, 90, "Total Profit", "Profit YoY %"),
      ("card", 434, 130, 195, 90, "Profit Margin %", "Margin Change (pts)"), ("card", 641, 130, 195, 90, "Total Orders", "Orders YoY %"),
      ("card", 848, 130, 195, 90, "Total Customers", "Customer Retention %"), ("card", 1055, 130, 205, 90, "Average Order Value", "AOV YoY %"),
      ("line", 20, 235, 760, 245, "Sales by month, this year vs prior year", "Axis: dim_date[year_month]  |  Values: Total Sales, Sales PY", "Trend and seasonality at a glance"),
      ("combo", 795, 235, 465, 245, "Profit and margin by year", "Columns: Total Profit  |  Line: Profit Margin %  |  Axis: dim_date[year]", "Is growth profitable?"),
      ("bar", 20, 495, 600, 180, "Profit by category", "Bars: Total Profit  |  Axis: dim_product[category]", "Where does profit come from?"),
      ("note", 635, 495, 625, 180, "Data note (always visible)", "Measure: Data Note", "Synthetic timeline; sales net of discount; returns not netted")]),
    ("02_sales_profitability", "2. Sales and Profitability", "Where do sales turn into profit, and where do they not?",
     ["Year", "Region", "Segment"],
     [("matrix", 20, 130, 620, 290, "Category and sub-category performance", "Rows: category > sub_category  |  Values: Total Sales, Total Profit, Profit Margin %, Sales YoY %  |  Colour scale on margin", "Which sub-categories drive or drain profit?"),
      ("bar", 655, 130, 605, 290, "Profit by sub-category", "Bars: Total Profit, sorted, negatives in red  |  Axis: dim_product[sub_category]", "Which three lose money overall?"),
      ("line", 20, 435, 620, 240, "Profit and margin by month", "Axis: dim_date[year_month]  |  Columns: Total Profit  |  Line: Profit Margin %", "Is margin stable through the year?"),
      ("scatter", 655, 435, 605, 240, "Sales vs margin by sub-category", "X: Total Sales  |  Y: Profit Margin %  |  Bubble: sub_category  |  Colour: category", "Large and thin-margin vs small and rich")]),
    ("03_product_discount", "3. Product and Discount Analysis", "How much margin do discounts cost, and which products lose money?",
     ["Year", "Category", "Region"],
     [("card", 20, 130, 300, 90, "Average Discount %", "Discounted Lines %"), ("card", 335, 130, 300, 90, "Losses (Loss-Making Lines)", "Loss-Making Lines %"),
      ("card", 650, 130, 300, 90, "Discount Given", "vs List Price Sales"), ("card", 965, 130, 295, 90, "Profit Margin %", "overall, for comparison with the bands"),
      ("bar", 20, 235, 480, 240, "Margin by discount band", "Columns: Profit Margin %  |  Axis: dim_discount_band[discount_band] (sorted)", "At what discount does margin go negative?"),
      ("bar", 515, 235, 360, 240, "Share of sales vs share of lines that lose money", "Clustered bars by band: Sales % of Total, Loss-Making Lines %", "How much sales sit in loss-making bands?"),
      ("scatter", 890, 235, 370, 240, "Average discount vs margin", "X: Average Discount %  |  Y: Profit Margin %  |  Bubble: sub_category", "Which sub-categories are over-discounted?"),
      ("table", 20, 490, 1240, 185, "Ten least profitable products (at least 5 lines)", "Rows: product_key  |  Columns: Order Lines, Total Sales, Total Profit, Profit Margin %, Average Discount %  |  Top N filter on Total Profit (bottom 10)", "Which products to reprice or drop?")]),
    ("04_customer_analytics", "4. Customer Analytics", "Who buys, do they come back, and who is worth most?",
     ["Year", "Segment", "Region"],
     [("card", 20, 130, 240, 90, "Total Customers", "Orders per Customer"), ("card", 272, 130, 240, 90, "New Customers", "first order in selection"),
      ("card", 524, 130, 240, 90, "Returning Customers", "bought in an earlier year"), ("card", 776, 130, 240, 90, "Customer Retention %", "vs prior year (year level)"),
      ("card", 1028, 130, 232, 90, "Return Rate %", "Returned Orders"),
      ("bar", 20, 235, 480, 240, "New and returning customers by year", "Stacked columns: New Customers, Returning Customers  |  Axis: dim_date[year]", "Is activity from new or existing customers?"),
      ("line", 515, 235, 360, 240, "Customer retention % by year", "Line: Customer Retention %  |  Axis: dim_date[year]", "Do customers stay?"),
      ("table", 890, 235, 370, 240, "Segment summary", "Rows: segment  |  Values: Total Customers, Total Sales, Average Order Value, Profit Margin %", "Which segment is worth most?"),
      ("bar", 20, 490, 1240, 185, "Top 10 customers by profit", "Bars: Total Profit  |  Axis: customer_name  |  Top N filter  |  Tooltip: Total Sales, Profit Margin %", "Is a handful of customers carrying profit? (some large customers lose money)")]),
    ("05_regional_performance", "5. Regional Performance", "Which regions and states make or lose money?",
     ["Year", "Category", "Segment"],
     [("bar", 20, 130, 400, 270, "Margin by region", "Bars: Profit Margin %  |  Axis: dim_geography[region]  |  Tooltip: Total Sales, Total Profit", "Which region is weakest?"),
      ("table", 435, 130, 825, 270, "Region scorecard", "Rows: region, regional_manager  |  Values: Total Sales, Total Profit, Profit Margin %, Average Discount %, Return Rate %, Sales % of Total  |  Data bars on Average Discount % and Return Rate %", "Is the weakest region also the most discounted? Where are orders returned most?"),
      ("map", 20, 415, 560, 260, "Profit by state or province", "Filled map or bubble map: Location = state_province  |  Colour or size = Total Profit (diverging)", "Where are the loss-making states?"),
      ("table", 595, 415, 665, 260, "State and province detail", "Rows: state_province, region  |  Values: Total Sales, Total Profit, Profit Margin %, Return Rate %  |  Conditional formatting on profit  |  sorted by profit", "Which twelve states lose money?")]),
]


def esc(t: str) -> str:
    return escape(t, quote=True)


def wrap(text: str, width: int) -> list[str]:
    words, lines, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > width:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    return lines + [cur] if cur else lines


def glyph(kind: str, x: int, y: int, w: int, h: int) -> str:
    """A neutral hint of the visual type (no numbers, no data)."""
    g = f'stroke="{GREY}" stroke-width="2" fill="none" opacity="0.65"'
    cx, cy = x + w // 2, y + h // 2 + 8
    if kind in ("bar",):
        return "".join(f'<rect x="{cx - 40 + i * 22}" y="{cy + 22 - hh}" width="14" height="{hh}" fill="{GREY}" opacity="0.4"/>' for i, hh in enumerate([22, 40, 30, 48]))
    if kind in ("line", "combo"):
        return f'<polyline points="{cx - 55},{cy + 18} {cx - 25},{cy - 4} {cx + 5},{cy + 8} {cx + 35},{cy - 22} {cx + 60},{cy - 10}" {g}/>'
    if kind == "scatter":
        return "".join(f'<circle cx="{cx + dx}" cy="{cy + dy}" r="5" fill="{GREY}" opacity="0.5"/>' for dx, dy in [(-40, 14), (-15, -6), (10, 8), (30, -18), (50, 2)])
    if kind in ("table", "matrix"):
        return "".join(f'<line x1="{cx - 60}" y1="{cy - 20 + i * 14}" x2="{cx + 60}" y2="{cy - 20 + i * 14}" {g}/>' for i in range(4))
    if kind == "map":
        return f'<path d="M{cx - 50} {cy + 14} L{cx - 30} {cy - 18} L{cx + 10} {cy - 8} L{cx + 50} {cy - 22} L{cx + 40} {cy + 16} Z" {g}/>'
    return ""


def render(slug: str, title: str, question: str, slicers: list[str], items: list) -> str:
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif">',
         f'<rect width="{W}" height="{H}" fill="{BG}"/>',
         f'<rect width="{W}" height="64" fill="{DARK}"/>',
         f'<text x="20" y="30" font-size="21" font-weight="bold" fill="#fff">{esc(title)}</text>',
         f'<text x="20" y="52" font-size="12.5" fill="#cfd8e0">Question this page answers: {esc(question)}</text>',
         f'<text x="{W - 20}" y="30" font-size="11.5" fill="#cfd8e0" text-anchor="end">Retail Sales and Profitability  |  WIREFRAME: layout only, no data</text>']
    # page navigation strip + slicers
    nav = ["Executive Overview", "Sales and Profitability", "Product and Discount", "Customer Analytics", "Regional Performance"]
    x = 20
    for n in nav:
        active = n.split()[0] in title
        wdt = 150
        p.append(f'<rect x="{x}" y="74" width="{wdt}" height="26" rx="13" fill="{BLUE if active else "#fff"}" stroke="{BLUE}"/>'
                 f'<text x="{x + wdt / 2}" y="91.5" font-size="11.5" text-anchor="middle" fill="{"#fff" if active else BLUE}">{esc(n)}</text>')
        x += wdt + 6
    sx = W - 20
    for s in reversed(slicers):
        p.append(f'<rect x="{sx - 140}" y="74" width="140" height="26" rx="4" fill="#fff" stroke="{GREY}"/>'
                 f'<text x="{sx - 70}" y="91.5" font-size="11.5" text-anchor="middle" fill="{DARK}">Slicer: {esc(s)}</text>')
        sx -= 148
    for it in items:
        kind, x, y, w, h, name = it[0], it[1], it[2], it[3], it[4], it[5]
        p.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="#fff" stroke="#d6dbe0"/>')
        if kind == "card":
            sub = it[6]
            p.append(f'<text x="{x + 14}" y="{y + 28}" font-size="12.5" font-weight="bold" fill="{DARK}">{esc(name)}</text>')
            p.append(f'<rect x="{x + 14}" y="{y + 38}" width="{min(110, w - 40)}" height="22" rx="3" fill="{GREY}" opacity="0.35"/>')
            p.append(f'<text x="{x + 14}" y="{y + 78}" font-size="10.5" fill="#5b6773">Subtitle: {esc(sub)}</text>')
        else:
            fields, why = it[6], it[7]
            p.append(f'<text x="{x + 14}" y="{y + 24}" font-size="13" font-weight="bold" fill="{DARK}">{esc(name)}</text>')
            p.append(glyph(kind, x, y, w, h))
            cw = max(30, int(w / 6.2))
            ty = y + h - 14 - 13 * (len(wrap(fields, cw)) + 1)
            for i, ln in enumerate(wrap(fields, cw)):
                p.append(f'<text x="{x + 14}" y="{ty + i * 13}" font-size="10.5" fill="#5b6773">{esc(ln)}</text>')
            p.append(f'<text x="{x + 14}" y="{y + h - 12}" font-size="10.5" font-style="italic" fill="{BLUE}">{esc(why)}</text>')
    p.append("</svg>")
    return "\n".join(p) + "\n"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for slug, title, q, sl, items in PAGES:
        (OUT / f"{slug}.svg").write_text(render(slug, title, q, sl, items))
    print(f"Wrote {len(PAGES)} wireframes to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
