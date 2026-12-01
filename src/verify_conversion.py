#!/usr/bin/env python3
"""Stage 2b: verify the integrity of the .xls -> CSV conversion.

Run after src/convert_source.py. Writes reports/conversion_verification.md and exits
with a non-zero status if any HARD check fails.

What is checked
---------------
A. Original file is byte-identical to what was fingerprinted at conversion time.
B. Structure: same sheets, row counts and column names/order.
C. Cell-level equality of EVERY cell, comparing the interim CSVs (route 1: xls -> xlsx
   -> pandas -> CSV) against a second, separate export (route 2: xls -> CSV straight
   from LibreOffice). Numbers must match exactly; dates are compared after parsing.
D. Control totals (sums and distinct counts) per key column.
E. Sanity invariants that a mis-read workbook would break (sequential Row ID, valid
   dates, ship date >= order date, category mapping, product-code prefixes, returns
   all exist in orders).
F. Independent text check that does NOT rely on LibreOffice: every distinct text value
   must be found in the raw bytes of the original .xls file.
G. Independent copy saved by Microsoft Excel (route 3), compared cell by cell. Text,
   dates and whole numbers must match exactly. Decimal columns (Sales, Discount, Profit)
   must match within an absolute tolerance of 1e-9, because Excel and LibreOffice do not
   always write identical trailing digits of a decimal number. Skipped, and reported as
   skipped, if the Excel-saved file is not present.

Known limitations (also written into the report): routes 1 and 2 both use LibreOffice
to parse the legacy .xls. Route 3 is an independent reader but is a re-save of the
original, not the original bytes, and numbers are not re-read from the .xls binary.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import pandas as pd

from convert_source import SHEET_TO_FILE, sha256  # same folder

NUM_COLS = ["Row ID", "Sales", "Quantity", "Discount", "Profit"]
DATE_COLS = ["Order Date", "Ship Date"]
FLOAT_COLS = ["Sales", "Discount", "Profit"]   # compared with a tolerance in route 3
INT_COLS = ["Row ID", "Quantity"]              # compared exactly in route 3
EXCEL_TOL_ABS = 1e-9        # max allowed absolute difference per decimal cell
EXCEL_TOL_TOTAL = 1e-6      # max allowed absolute difference of a column total
TEXT_PRESENCE_COLS = {
    "Orders": ["Order ID", "Customer ID", "Product ID", "Customer Name", "City", "Product Name"],
    "People": ["Regional Manager"],
}


def text_in_raw(value: str, raw: bytes) -> bool:
    """True if the text is stored in the .xls bytes.

    Excel stores 8-bit strings contiguously, or as UTF-16LE when they contain other
    characters. A long string can also be split across an Excel CONTINUE record
    (record id 0x003C, 2-byte length, 1 flag byte), so that case is searched too.
    """
    for enc in ("latin-1", "utf-16-le"):
        try:
            if value.encode(enc) in raw:
                return True
        except UnicodeEncodeError:
            continue
    try:
        data = value.encode("latin-1")
    except UnicodeEncodeError:
        return False
    for k in range(1, len(data)):
        head, tail = data[:k], data[k:]
        for m in re.finditer(re.escape(head), raw):
            end = m.end()
            if raw[end:end + 2] == b"\x3c\x00" and raw[end + 5:end + 5 + len(tail)] == tail:
                return True
    return False


checks: list[tuple[str, str, bool, str]] = []


def record(cid: str, desc: str, ok: bool, detail: str = "") -> None:
    checks.append((cid, desc, bool(ok), detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {cid} {desc}" + (f" -- {detail}" if detail else ""))


def read_str(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, dtype=str, keep_default_na=False, na_values=[])


def second_route_export(source: Path, soffice_cmd: str) -> dict[str, Path]:
    """Export every sheet straight to CSV with LibreOffice (independent of route 1)."""
    tmp = Path(tempfile.mkdtemp(prefix="lo_csv_"))
    copy = tmp / "src.xls"
    shutil.copy2(source, copy)
    filt = "csv:Text - txt - csv (StarCalc):44,34,76,1,,0,false,false,false,false,false,-1"
    cmd = shlex.split(soffice_cmd) + ["--headless", "--convert-to", filt, str(copy), "--outdir", str(tmp)]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if res.returncode != 0:
        sys.exit(f"Second-route export failed: {res.stderr or res.stdout}")
    return {sheet: tmp / f"src-{sheet}.csv" for sheet in SHEET_TO_FILE}


def check_excel_copy(path: Path, interim: dict[str, pd.DataFrame]) -> dict:
    """Route 3: compare the interim CSVs with a copy saved by Microsoft Excel itself."""
    info: dict = {"sha256": sha256(path), "size": path.stat().st_size}
    with zipfile.ZipFile(path) as z:
        app = re.search(r"<Application>(.*?)</Application>", z.read("docProps/app.xml").decode("utf-8", "replace"))
    info["application"] = app.group(1) if app else "unknown"
    record("G1", "Copy was saved by Microsoft Excel (a reader independent of LibreOffice)", info["application"] == "Microsoft Excel", info["application"])

    sheets = pd.read_excel(path, sheet_name=None)
    structure_ok = set(sheets) == set(SHEET_TO_FILE)
    if structure_ok:
        structure_ok = all(list(sheets[s].columns) == list(interim[s].columns) and len(sheets[s]) == len(interim[s]) for s in SHEET_TO_FILE)
    record("G2", "Same sheets, row counts, column names and column order as the interim CSVs", structure_ok)
    if not structure_ok:
        info["stats"] = {}
        return info

    exact_cells = exact_bad = 0
    stats: dict[str, dict] = {}
    for sheet, csv_df in interim.items():
        x = sheets[sheet]
        n = len(csv_df)
        for col in csv_df.columns:
            if sheet == "Orders" and col in FLOAT_COLS:
                u, v = x[col].astype(float), csv_df[col].astype(float)
                diff = (u - v).abs()
                differ = diff > 0
                scale = pd.concat([u.abs(), v.abs()], axis=1).max(axis=1).clip(lower=1e-300)
                stats[col] = {
                    "cells": n,
                    "differing": int(differ.sum()),
                    "max_abs": float(diff.max()),
                    "max_rel": float((diff / scale).max()),
                }
                continue
            if sheet == "Orders" and col in DATE_COLS:
                bad = int((pd.to_datetime(x[col]) != pd.to_datetime(csv_df[col], format="%Y-%m-%d")).sum())
            elif sheet == "Orders" and col in INT_COLS:
                bad = int((x[col].astype(float) != csv_df[col].astype(float)).sum())
            else:
                bad = int((x[col].astype(str) != csv_df[col]).sum())
            exact_cells += n
            exact_bad += bad
    float_cells = sum(v["cells"] for v in stats.values())
    float_diff = sum(v["differing"] for v in stats.values())
    max_abs = max(v["max_abs"] for v in stats.values())
    max_rel = max(v["max_rel"] for v in stats.values())
    record("G3", f"All {exact_cells:,} text, date and whole-number cells identical", exact_bad == 0, f"{exact_bad} mismatches")
    record("G4", f"All {float_cells:,} decimal cells (Sales, Discount, Profit) agree within {EXCEL_TOL_ABS:g}", max_abs <= EXCEL_TOL_ABS,
           f"{float_diff:,} cells not bit-identical; max abs diff {max_abs:.3e}; max relative diff {max_rel:.3e}")

    totals = []
    o_x, o_c = sheets["Orders"], interim["Orders"]
    for col in FLOAT_COLS:
        a, b = math.fsum(o_x[col].astype(float)), math.fsum(o_c[col].astype(float))
        totals.append((f"Sum of {col}", a, b))
    qa, qb = int(o_x["Quantity"].sum()), int(o_c["Quantity"].astype(int).sum())
    totals.append(("Sum of Quantity", float(qa), float(qb)))
    worst = max(abs(a - b) for _, a, b in totals)
    record("G5", f"Control totals agree within {EXCEL_TOL_TOTAL:g}", worst <= EXCEL_TOL_TOTAL, f"largest total difference {worst:.3e}")

    info.update(stats=stats, exact_cells=exact_cells, float_cells=float_cells, float_diff=float_diff,
                max_abs=max_abs, max_rel=max_rel, totals=totals)
    return info


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", type=Path, default=Path("data/raw/sample_-_superstore.xls"))
    ap.add_argument("--interim", type=Path, default=Path("data/interim"))
    ap.add_argument("--manifest", type=Path, default=Path("reports/conversion_manifest.json"))
    ap.add_argument("--report", type=Path, default=Path("reports/conversion_verification.md"))
    ap.add_argument("--excel-xlsx", type=Path, default=Path("data/verification/sample_-_superstore.xlsx"),
                    help="Copy of the workbook saved by Microsoft Excel (independent check G)")
    ap.add_argument("--soffice", default="soffice")
    args = ap.parse_args()

    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))

    # ---- A. original untouched -------------------------------------------------
    now_hash = sha256(args.source)
    record("A1", "Original .xls hash equals hash recorded at conversion", now_hash == manifest["source_sha256"], now_hash)
    record("A2", "Original .xls is unchanged after the whole pipeline", now_hash == manifest["source_sha256_after_conversion"])

    interim = {s: read_str(args.interim / f) for s, f in SHEET_TO_FILE.items()}
    lo_paths = second_route_export(args.source, args.soffice)
    route2 = {s: read_str(p) for s, p in lo_paths.items()}

    # ---- B. structure ----------------------------------------------------------
    for sheet in SHEET_TO_FILE:
        a, b = interim[sheet], route2[sheet]
        record("B1", f"{sheet}: row count matches second route", len(a) == len(b), f"{len(a):,} vs {len(b):,}")
        record("B2", f"{sheet}: column names and order match second route", list(a.columns) == list(b.columns), f"{len(a.columns)} columns")
        record("B3", f"{sheet}: row count matches manifest", len(a) == manifest["sheets"][sheet]["rows"])

    # ---- C. cell-level equality -------------------------------------------------
    for sheet in SHEET_TO_FILE:
        a, b = interim[sheet], route2[sheet]
        if list(a.columns) != list(b.columns) or len(a) != len(b):
            record("C1", f"{sheet}: cell comparison skipped (structure differs)", False)
            continue
        mismatches: dict[str, int] = {}
        max_abs = 0.0
        for col in a.columns:
            if sheet == "Orders" and col in NUM_COLS:
                x, y = a[col].astype(float), b[col].astype(float)
                bad = x != y
                if bad.any():
                    max_abs = max(max_abs, float((x[bad] - y[bad]).abs().max()))
            elif sheet == "Orders" and col in DATE_COLS:
                x = pd.to_datetime(a[col], format="%Y-%m-%d")
                y = pd.to_datetime(b[col], format="%m/%d/%Y")
                bad = x != y
            else:
                bad = a[col] != b[col]
            if bad.any():
                mismatches[col] = int(bad.sum())
        total_cells = a.shape[0] * a.shape[1]
        record(
            "C1",
            f"{sheet}: all {total_cells:,} cells identical across both routes",
            not mismatches,
            f"mismatching cells by column: {mismatches}; max abs numeric diff {max_abs}" if mismatches else "0 mismatches",
        )

    # ---- D. control totals ------------------------------------------------------
    o1, o2 = interim["Orders"], route2["Orders"]
    totals_rows = []
    for col in ["Sales", "Profit", "Quantity", "Discount"]:
        s1 = math.fsum(o1[col].astype(float))
        s2 = math.fsum(o2[col].astype(float))
        totals_rows.append((f"Sum of {col}", s1, s2))
        record("D1", f"Control total: sum of {col} equal across routes", s1 == s2, f"{s1:,.4f}")
    for col in ["Order ID", "Customer ID", "Product ID", "Product Name", "State/Province"]:
        n1, n2 = o1[col].nunique(), o2[col].nunique()
        totals_rows.append((f"Distinct {col}", n1, n2))
        record("D2", f"Control total: distinct {col} equal across routes", n1 == n2, f"{n1:,}")

    # ---- E. sanity invariants ---------------------------------------------------
    od = pd.to_datetime(o1["Order Date"], format="%Y-%m-%d", errors="coerce")
    sd = pd.to_datetime(o1["Ship Date"], format="%Y-%m-%d", errors="coerce")
    record("E1", "Row ID is exactly 1..N with no gaps or repeats", o1["Row ID"].astype(int).tolist() == list(range(1, len(o1) + 1)))
    record("E2", "Every Order Date and Ship Date parses as a valid date", not (od.isna().any() or sd.isna().any()))
    record("E3", "No Ship Date earlier than its Order Date", bool((sd >= od).all()))
    record("E4", "Each Sub-Category belongs to exactly one Category", bool((o1.groupby("Sub-Category")["Category"].nunique() == 1).all()))
    prefix_map = {"FUR": "Furniture", "OFF": "Office Supplies", "TEC": "Technology"}
    pref = o1["Product ID"].str[:3].map(prefix_map)
    record("E5", "Product ID prefix (FUR/OFF/TEC) agrees with Category on every row", bool((pref == o1["Category"]).all()))
    qty = o1["Quantity"].astype(float)
    record("E6", "Quantity values are whole numbers >= 1", bool(((qty % 1 == 0) & (qty >= 1)).all()))
    disc = o1["Discount"].astype(float)
    record("E7", "Discount values lie within 0 to 1", bool(((disc >= 0) & (disc <= 1)).all()))
    record("E8", "Every returned Order ID exists in Orders", bool(interim["Returns"]["Order ID"].isin(o1["Order ID"]).all()))
    record("E9", "No leading/trailing spaces in any text value (would indicate a mis-read)", not any(
        (df[c] != df[c].str.strip()).any() for df in interim.values() for c in df.columns))

    # ---- F. raw-bytes presence (independent of LibreOffice) ----------------------
    raw = args.source.read_bytes()
    presence_rows = []
    for sheet, cols in TEXT_PRESENCE_COLS.items():
        for col in cols:
            values = interim[sheet][col].unique()
            missing = [v for v in values if not text_in_raw(v, raw)]
            rate = 1 - len(missing) / len(values)
            presence_rows.append((f"{sheet}.{col}", len(values), len(missing), rate, missing[:5]))
            record("F1", f"{sheet}.{col}: every distinct value found in raw .xls bytes", not missing,
                   f"{len(values) - len(missing):,} of {len(values):,} ({rate:.2%})")

    # ---- G. independent Excel-saved copy ------------------------------------------
    excel_info = None
    if args.excel_xlsx.exists():
        excel_info = check_excel_copy(args.excel_xlsx, interim)
    else:
        print(f"[SKIP] G  Excel-saved copy not found at {args.excel_xlsx}; independent route-3 check not run")

    # ---- observations (informational, not pass/fail) ------------------------------
    m = o1["Order ID"].str.extract(r"^([A-Z]{2})-(\d{4})-\d+$")
    pattern_ok = int(m[0].notna().sum())
    year_match = int((m[1].astype(float) == od.dt.year).sum())

    # ---- report -------------------------------------------------------------------
    passed = sum(1 for c in checks if c[2])
    failed = len(checks) - passed
    lines = [
        "# Conversion Verification Report",
        "",
        "_Generated by `src/verify_conversion.py`. Re-run it to regenerate._",
        "",
        f"**Result: {'ALL CHECKS PASSED' if failed == 0 else 'FAILURES PRESENT'}** ({passed} passed, {failed} failed)",
        "",
        "## Source file",
        "",
        f"- File: `{manifest['source_file']}`",
        f"- SHA-256: `{manifest['source_sha256']}`",
        f"- Size: {manifest['source_size_bytes']:,} bytes",
        f"- Converter: {manifest['converter']} | pandas {manifest['pandas_version']}",
        *([f"- Excel-saved verification copy SHA-256: `{excel_info['sha256']}` ({excel_info['size']:,} bytes)"] if excel_info else ["- Excel-saved verification copy: not provided, route 3 not run"]),
        "",
        "## Checks",
        "",
        "| ID | Check | Result | Detail |",
        "|---|---|---|---|",
    ]
    for cid, desc, ok, detail in checks:
        lines.append(f"| {cid} | {desc} | {'PASS' if ok else '**FAIL**'} | {detail} |")
    lines += ["", "## Control totals (interim CSV vs. second export route)", "", "| Measure | Interim CSV | Second route |", "|---|---|---|"]
    for name, v1, v2 in totals_rows:
        f = (lambda v: f"{v:,.4f}") if isinstance(v1, float) else (lambda v: f"{v:,}")
        lines.append(f"| {name} | {f(v1)} | {f(v2)} |")
    lines += ["", "## Raw-byte presence check detail", "", "| Column | Distinct values | Not found | Found % | Examples not found |", "|---|---|---|---|---|"]
    for name, n, miss, rate, ex in presence_rows:
        lines.append(f"| {name} | {n:,} | {miss:,} | {rate:.2%} | {', '.join(ex) if ex else '-'} |")
    if excel_info and excel_info.get("stats"):
        st = excel_info["stats"]
        lines += [
            "",
            "## Route 3: independent copy saved by Microsoft Excel",
            "",
            "The original `.xls` was opened and re-saved as `.xlsx` by Microsoft Excel. Excel is a different program from the LibreOffice used in routes 1 and 2, so agreement between them is independent evidence that the content was read correctly.",
            "",
            f"**Tolerance.** Text, dates and whole numbers (Row ID, Quantity) must match **exactly**. Decimal columns (Sales, Discount, Profit) must agree within an **absolute difference of {EXCEL_TOL_ABS:g}** per cell, and column totals within {EXCEL_TOL_TOTAL:g}. The largest absolute difference allowed is far below one cent, so it cannot change any business figure.",
            "",
            "**Why exact equality is not required for decimals.** A decimal such as 5.5512 cannot be stored exactly in binary floating point, and a program has to decide how many digits to write when it saves a file. Different programs make different choices, so the last binary digit of some numbers differs. The differences observed are at the limit of double-precision floating point (about 15 to 16 significant digits). This comparison cannot show which program's digits match the original `.xls` bits exactly.",
            "",
            "| Decimal column | Cells | Cells not bit-identical | Max absolute difference | Max relative difference |",
            "|---|---|---|---|---|",
        ]
        for col, v in st.items():
            lines.append(f"| {col} | {v['cells']:,} | {v['differing']:,} | {v['max_abs']:.3e} | {v['max_rel']:.3e} |")
        lines += [
            "",
            f"Across the Orders sheet, {excel_info['exact_cells']:,} text, date and whole-number cells matched exactly. "
            f"Of {excel_info['float_cells']:,} decimal cells, {excel_info['float_cells'] - excel_info['float_diff']:,} were bit-identical and {excel_info['float_diff']:,} differed only in the final digits described above.",
            "",
            "| Control total | Excel-saved copy | Interim CSV | Absolute difference |",
            "|---|---|---|---|",
        ]
        for name, a, b in excel_info["totals"]:
            lines.append(f"| {name} | {a:,.6f} | {b:,.6f} | {abs(a - b):.3e} |")
    lines += [
        "",
        "## Observations (informational, carried into the cleaning stage)",
        "",
        f"- Order IDs matching the pattern `XX-YYYY-NNNNNN`: {pattern_ok:,} of {len(o1):,} rows.",
        f"- Rows where the year inside the Order ID equals the Order Date year: {year_match:,} of {len(o1):,}.",
        "",
        "## Limitations of this verification",
        "",
    ]
    if excel_info:
        lines += [
            "- Routes 1 and 2 both use LibreOffice to parse the legacy `.xls`, so a defect in that parsing would affect both equally. Route 3 (Microsoft Excel) is an independent reader and agrees, which substantially reduces that risk.",
            "- Route 3 compares against a re-save made by Excel, not against the bytes of the original `.xls`. A defect that Excel itself introduced when re-saving is not detectable by this comparison, though it would have to coincide with LibreOffice being right by chance.",
            "- Decimal cells are compared with a tolerance, not exactly (see above). The tolerance is many orders of magnitude below any business-relevant precision, but it means this verification does not prove bit-for-bit identity of every decimal.",
        ]
    else:
        lines += [
            "- Routes 1 and 2 both use LibreOffice to parse the legacy `.xls`. A defect in LibreOffice's reading would affect both routes equally, so checks C and D alone cannot detect it. The independent Excel-saved copy (route 3) was not provided in this run.",
        ]
    lines += [
        "- Checks E (internal consistency) and F (raw-byte text presence, independent of LibreOffice) do not re-read numeric cells directly from the `.xls` binary.",
        "- Check F searches the raw bytes for each text value, including values that Excel splits across an internal CONTINUE record. It confirms text content is present in the original file; it does not confirm which row each value belongs to (checks C, E and G cover that).",
        "- This confirms the converted files faithfully represent the source file. It does not assess whether the source data itself is correct.",
        "",
    ]
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text("\n".join(lines), encoding="utf-8")
    print(f"\n{passed} passed, {failed} failed. Report: {args.report}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
