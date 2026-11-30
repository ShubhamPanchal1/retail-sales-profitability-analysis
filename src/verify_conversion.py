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

Known limitation (also written into the report): routes 1 and 2 both use LibreOffice
to parse the legacy .xls. Checks E and F are what guard against a mis-read that
would affect both routes. Numbers are not independently re-read from the .xls binary.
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
from pathlib import Path

import pandas as pd

from convert_source import SHEET_TO_FILE, sha256  # same folder

NUM_COLS = ["Row ID", "Sales", "Quantity", "Discount", "Profit"]
DATE_COLS = ["Order Date", "Ship Date"]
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


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", type=Path, default=Path("data/raw/sample_-_superstore.xls"))
    ap.add_argument("--interim", type=Path, default=Path("data/interim"))
    ap.add_argument("--manifest", type=Path, default=Path("reports/conversion_manifest.json"))
    ap.add_argument("--report", type=Path, default=Path("reports/conversion_verification.md"))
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
    lines += [
        "",
        "## Observations (informational, carried into the cleaning stage)",
        "",
        f"- Order IDs matching the pattern `XX-YYYY-NNNNNN`: {pattern_ok:,} of {len(o1):,} rows.",
        f"- Rows where the year inside the Order ID equals the Order Date year: {year_match:,} of {len(o1):,}.",
        "",
        "## Limitations of this verification",
        "",
        "- Both comparison routes use LibreOffice to parse the legacy `.xls`. A defect in LibreOffice's reading of the file would affect both routes equally, so checks C and D alone cannot detect it.",
        "- Checks E (internal consistency) and F (raw-byte text presence, independent of LibreOffice) reduce that risk but do not re-read numeric cells directly from the `.xls` binary.",
        "- Check F searches the raw bytes for each text value, including values that Excel splits across an internal CONTINUE record. It confirms text content is present in the original file; it does not confirm which row each value belongs to (checks C and E cover that).",
        "- This confirms the converted files faithfully represent the source file. It does not assess whether the source data itself is correct.",
        "",
    ]
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text("\n".join(lines), encoding="utf-8")
    print(f"\n{passed} passed, {failed} failed. Report: {args.report}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
