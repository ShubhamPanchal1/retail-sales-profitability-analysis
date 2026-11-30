#!/usr/bin/env python3
"""Stage 2a: lossless format conversion of the original Sample Superstore workbook.

Original (.xls, legacy binary Excel)  ->  one plain CSV file per sheet.

This step changes the FILE FORMAT ONLY. No value is cleaned, renamed, re-typed or
dropped. Cleaning happens later, in a separate, documented step.

How it works
------------
1. Fingerprint (SHA-256) the original file.
2. Copy it to a temporary folder and let LibreOffice (headless) convert that COPY to
   .xlsx, so the original is never opened by another program or modified.
3. Read the .xlsx with pandas and write each sheet to CSV:
   - dates as ISO 8601 (YYYY-MM-DD), which removes MM/DD vs DD/MM ambiguity
   - floats with full round-trip precision (pandas default)
   - Postal Code left exactly as stored (text codes stay text; numeric codes keep
     the numeric value Excel stored, so leading zeros are NOT restored here)
4. Re-fingerprint the original and fail if it changed.
5. Write a manifest (hashes, row/column counts) for the verification step.

Usage (from the repository root):
    python src/convert_source.py
    python src/convert_source.py --soffice "soffice"   # default
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shlex
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

DEFAULT_SOURCE = Path("data/raw/sample_-_superstore.xls")
DEFAULT_OUTDIR = Path("data/interim")
DEFAULT_MANIFEST = Path("reports/conversion_manifest.json")
SHEET_TO_FILE = {"Orders": "orders.csv", "People": "people.csv", "Returns": "returns.csv"}
DATE_COLUMNS = {"Orders": ["Order Date", "Ship Date"]}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run_soffice(soffice_cmd: str, args: list[str], timeout: int = 300) -> None:
    cmd = shlex.split(soffice_cmd) + args
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if result.returncode != 0:
        sys.exit(f"LibreOffice failed ({result.returncode}):\n{result.stderr or result.stdout}")


def soffice_version(soffice_cmd: str) -> str:
    try:
        out = subprocess.run(
            shlex.split(soffice_cmd) + ["--version"], capture_output=True, text=True, timeout=60
        )
        return (out.stdout or out.stderr).strip().splitlines()[0]
    except Exception:  # version is informational only
        return "unknown"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    ap.add_argument("--outdir", type=Path, default=DEFAULT_OUTDIR)
    ap.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    ap.add_argument("--soffice", default="soffice", help="LibreOffice command (default: soffice)")
    args = ap.parse_args()

    if not args.source.exists():
        sys.exit(f"Source file not found: {args.source}")

    hash_before = sha256(args.source)
    size_before = args.source.stat().st_size
    args.outdir.mkdir(parents=True, exist_ok=True)
    args.manifest.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        work_copy = tmp_dir / "source.xls"
        shutil.copy2(args.source, work_copy)  # LibreOffice only ever sees this copy
        run_soffice(args.soffice, ["--headless", "--convert-to", "xlsx", str(work_copy), "--outdir", str(tmp_dir)])
        xlsx_path = tmp_dir / "source.xlsx"
        if not xlsx_path.exists():
            sys.exit("Conversion produced no .xlsx file.")
        sheets = pd.read_excel(xlsx_path, sheet_name=None)

    missing = set(SHEET_TO_FILE) - set(sheets)
    if missing:
        sys.exit(f"Expected sheets not found in workbook: {sorted(missing)}")

    manifest_sheets = {}
    for sheet, filename in SHEET_TO_FILE.items():
        df = sheets[sheet]
        for col in DATE_COLUMNS.get(sheet, []):
            if not pd.api.types.is_datetime64_any_dtype(df[col]):
                sys.exit(f"{sheet}.{col} was not read as a date; refusing to guess.")
            if not (df[col].dt.normalize() == df[col]).all():
                sys.exit(f"{sheet}.{col} contains time-of-day values; ISO date output would lose them.")
        out_path = args.outdir / filename
        df.to_csv(out_path, index=False, date_format="%Y-%m-%d", lineterminator="\n", encoding="utf-8")
        manifest_sheets[sheet] = {
            "output_file": out_path.name,
            "rows": int(len(df)),
            "columns": list(map(str, df.columns)),
            "output_sha256": sha256(out_path),
        }

    hash_after = sha256(args.source)
    if hash_after != hash_before:
        sys.exit("ERROR: the original file changed during conversion.")

    manifest = {
        "source_file": args.source.name,
        "source_sha256": hash_before,
        "source_size_bytes": size_before,
        "source_sha256_after_conversion": hash_after,
        "converted_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "converter": soffice_version(args.soffice),
        "pandas_version": pd.__version__,
        "sheets": manifest_sheets,
    }
    args.manifest.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    print(f"Source SHA-256 (unchanged): {hash_before}")
    for sheet, info in manifest_sheets.items():
        print(f"  {sheet:8s} -> {info['output_file']:12s} {info['rows']:>6,} rows x {len(info['columns'])} cols")
    print(f"Manifest written to {args.manifest}")


if __name__ == "__main__":
    main()
