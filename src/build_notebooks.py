"""Build executed Jupyter notebooks from percent-format sources.

Jupyter is not installed in the build environment, so this script executes each
cell itself (exec in one shared namespace), captures stdout and the value of the
last expression, links each saved SVG chart under its cell, and writes a standard nbformat-4
.ipynb file with real outputs.  The notebooks open and re-run normally in
Jupyter; this script only makes them reproducible without it.

Source format (notebooks/_src/*.py):
    # %% [markdown]   -> markdown cell (lines prefixed with '# ')
    # %%               -> code cell

Run from the repository root:  python src/build_notebooks.py
"""
import ast, io, json, sys, traceback, contextlib
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import eda_common
SRC = ROOT / "notebooks" / "_src"
OUT = ROOT / "notebooks"


def parse(path):
    cells, cur, kind = [], [], None
    for line in path.read_text().splitlines():
        if line.startswith("# %%"):
            if kind is not None:
                cells.append((kind, "\n".join(cur).strip("\n")))
            kind = "markdown" if "[markdown]" in line else "code"
            cur = []
        else:
            cur.append(line)
    if kind is not None:
        cells.append((kind, "\n".join(cur).strip("\n")))
    out = []
    for kind, text in cells:
        if kind == "markdown":
            text = "\n".join(l[2:] if l.startswith("# ") else l.lstrip("#") for l in text.splitlines())
        out.append((kind, text))
    return out


def lines(text):
    parts = text.split("\n")
    return [p + "\n" for p in parts[:-1]] + [parts[-1]]


def run_cell(code, ns, count):
    outputs = []
    buf = io.StringIO()
    tree = ast.parse(code)
    last = None
    if tree.body and isinstance(tree.body[-1], ast.Expr):
        last = ast.Expression(tree.body.pop().value)
    try:
        with contextlib.redirect_stdout(buf):
            exec(compile(tree, "<cell>", "exec"), ns)
            value = eval(compile(last, "<cell>", "eval"), ns) if last else None
    except Exception:
        raise RuntimeError("Cell failed:\n" + code + "\n\n" + traceback.format_exc())
    if buf.getvalue():
        outputs.append({"output_type": "stream", "name": "stdout", "text": lines(buf.getvalue())})
    if value is not None:
        data = {"text/plain": lines(repr(value))}
        if hasattr(value, "_repr_html_"):
            data["text/html"] = lines(value._repr_html_())
        outputs.append({"output_type": "execute_result", "execution_count": count, "data": data, "metadata": {}})
    plt.close("all")   # charts are saved as SVG files by eda_common.save and linked below
    return outputs


def build(src_path):
    ns = {"__name__": "__main__", "ROOT": ROOT}
    nb_cells, count = [], 0
    for kind, text in parse(src_path):
        if kind == "markdown":
            nb_cells.append({"cell_type": "markdown", "metadata": {}, "source": lines(text)})
        else:
            count += 1
            eda_common.SAVED.clear()
            outs = run_cell(text, ns, count)
            nb_cells.append({"cell_type": "code", "execution_count": count, "metadata": {},
                             "outputs": outs, "source": lines(text)})
            for name in list(eda_common.SAVED):
                nb_cells.append({"cell_type": "markdown", "metadata": {},
                                 "source": [f"![{name}](../reports/figures/{name})"]})
    nb = {"cells": nb_cells, "nbformat": 4, "nbformat_minor": 5,
          "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                       "language_info": {"name": "python"}}}
    target = OUT / (src_path.stem + ".ipynb")
    target.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n")
    print("built", target.relative_to(ROOT), f"({count} code cells)")


if __name__ == "__main__":
    names = sys.argv[1:]
    for p in sorted(SRC.glob("*.py")):
        if not names or p.stem in names:
            build(p)
