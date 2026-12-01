"""Shared loading and plotting helpers for the Stage 4 EDA notebooks."""
import re
from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed" / "orders_clean.csv"
FIG = ROOT / "reports" / "figures"

# One restrained palette; colour carries meaning (profit vs loss), not decoration.
BLUE, RED, GREY, DARK = "#2a6f97", "#c0392b", "#9aa5b1", "#22303c"
CAT_COLORS = {"Furniture": "#c98b2b", "Office Supplies": "#2a6f97", "Technology": "#5b8c5a"}


def load():
    """Cleaned order lines (10,194 rows). Created by src/clean_data.py."""
    if not DATA.exists():
        raise FileNotFoundError(f"{DATA} not found. Build it first: python src/clean_data.py")
    d = pd.read_csv(DATA, parse_dates=["order_date", "ship_date"])
    d["postal_code"] = d["postal_code"].astype(str)
    return d


def margin(df):
    """Margin as total profit / total sales (never the mean of row margins)."""
    return 100 * df["profit"].sum() / df["sales"].sum()


def style():
    pd.set_option("display.width", 200)          # print wide tables in full instead of truncating columns
    pd.set_option("display.max_columns", None)
    plt.rcParams.update({
        "figure.dpi": 100, "axes.spines.top": False, "axes.spines.right": False,
        "axes.edgecolor": GREY, "axes.labelcolor": DARK, "text.color": DARK,
        "xtick.color": DARK, "ytick.color": DARK, "axes.titleweight": "bold",
        "axes.titlesize": 11, "axes.labelsize": 10, "font.size": 9,
        "axes.grid": True, "grid.color": "#e6e9ed", "grid.linewidth": 0.7,
        "axes.axisbelow": True, "legend.frameon": False,
        "svg.fonttype": "none", "svg.hashsalt": "retail-sales-profitability",   # fixed salt: identical SVG on every run
        "font.family": "sans-serif",
        "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"],
    })


SAVED = []   # names saved during the current notebook cell (used by build_notebooks.py)


def _compact_svg(txt):
    """Lossless size reduction: drop unreferenced ids, turn repeated style strings into CSS classes."""
    used = set(re.findall(r'url\(#([^)]+)\)|href="#([^"]+)"', txt))
    used = {a or b for a, b in used}
    txt = re.sub(r' id="([^"]+)"', lambda m: m.group(0) if m.group(1) in used else "", txt)
    styles = {}
    for m in re.finditer(r' style="([^"]+)"', txt):
        styles[m.group(1)] = styles.get(m.group(1), 0) + 1
    classes = {st: f"s{i}" for i, (st, n) in enumerate(sorted(styles.items(), key=lambda kv: -kv[1])) if n >= 3 and len(st) > 12}
    for st, cl in classes.items():
        txt = txt.replace(f' style="{st}"', f' class="{cl}"')
    css = "".join(f".{cl}{{{st}}}" for st, cl in classes.items())
    return txt.replace("<defs>", f"<defs><style>{css}</style>", 1) if css else txt


def save(fig, name):
    """Save a chart as SVG (text, diff-friendly, crisp on GitHub). `name` must end in .svg."""
    FIG.mkdir(parents=True, exist_ok=True)
    path = FIG / name
    fig.savefig(path, format="svg", bbox_inches="tight", metadata={"Date": None})
    txt = path.read_text()
    # Trim coordinates to 1 decimal (visually identical, about 30% smaller). Applied to attribute
    # values only, so printed labels such as "-0.86" are never altered.
    txt = re.sub(r'="([^"]*)"', lambda m: '="' + re.sub(r"(\d+\.\d)\d+", r"\1", m.group(1)) + '"', txt)
    txt = re.sub(r"<metadata>.*?</metadata>|<!--.*?-->", "", txt, flags=re.S)   # drop boilerplate
    txt = re.sub(r"\s*\n\s*", " ", txt)                                          # one line, no indentation
    txt = _compact_svg(txt)
    path.write_text(txt.strip() + "\n")
    SAVED.append(name)
