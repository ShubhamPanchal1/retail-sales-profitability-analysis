# Stage 2: Data Cleaning Methodology

This document records every step taken to turn the original dataset into analysis-ready data, and why. It is updated as each step is completed.

## Status

| Step | Description | Status |
|---|---|---|
| 2.0 | Source acquisition and preservation | Done |
| 2.1 | Format conversion (.xls to CSV) | Done |
| 2.2 | Conversion verification | Done: 39 of 39 checks passed |
| 2.3 | Data cleaning and flagging | Not yet performed |

## Principles

1. **The original file is never edited.** It is fingerprinted with SHA-256 before and after every step that touches the data pipeline.
2. **Every transformation lives in code**, so it is repeatable and reviewable.
3. **Every decision is logged with its reason.**
4. **Flag rather than delete** when the evidence does not prove a row is wrong.
5. **Verify after each step** and publish the result, including limitations.

## Step 2.0: Source acquisition and preservation

| Item | Value |
|---|---|
| Dataset | Sample Superstore |
| Source | Tableau Public sample data: https://public.tableau.com/app/resources/sample-data |
| File | `sample_-_superstore.xls` |
| SHA-256 | `5045ed4fec49cae2cc0dfc5ab0d204ba09efa767fe00c996822499e8cc42fbbd` |
| Size | 3,422,208 bytes |
| Format | Legacy binary Excel (OLE2 compound document) |
| Sheets | Orders, People, Returns |

The original is stored read-only at `data/raw/` on the analyst's machine. It is not committed to this repository because the dataset's terms of use have not been verified (see `data/README.md`). The SHA-256 above identifies the exact file used, so anyone can confirm they hold the same one.

## Step 2.1: Format conversion (.xls to CSV)

**Purpose.** Convert the legacy binary format into plain CSV so that every tool in this project (SQLite, pandas, Power BI) can read the data the same way, and so that dates are stored unambiguously.

**This step changes the file format only.** No value is cleaned, renamed, re-typed, trimmed or dropped.

**Method** (`src/convert_source.py`):

1. Compute the SHA-256 of the original.
2. Copy the original to a temporary folder. LibreOffice (headless) converts only that copy to `.xlsx`, so the original is never opened by another program.
3. Read each sheet with pandas and write it to CSV in `data/interim/`.
4. Recompute the SHA-256 of the original and stop with an error if it changed.
5. Write `reports/conversion_manifest.json` (hashes, row counts, column names, tool versions).

**Design decisions**

| Decision | Reason |
|---|---|
| Dates written as ISO 8601 (`YYYY-MM-DD`) | A direct LibreOffice CSV export writes `MM/DD/YYYY`, which is ambiguous with `DD/MM/YYYY`. ISO removes the ambiguity. The script refuses to continue if any date contains a time of day, so nothing is silently lost. |
| Floating-point numbers written with full round-trip precision | Avoids rounding `Sales`, `Discount` and `Profit`. |
| `Postal Code` kept exactly as stored | Fixing it is a cleaning decision, not a conversion decision. In the source, some US codes lost their leading zero and Canadian codes are text. See step 2.3. |
| Column names, order and values untouched | Keeps the conversion auditable. |

**Environment:** Python 3.12, pandas 3.0.6, openpyxl 3.1.5, LibreOffice 24.2.7.2.

**Output:** `data/interim/orders.csv` (10,194 rows, 21 columns), `people.csv` (4 rows, 2 columns), `returns.csv` (296 rows, 2 columns). Hashes of these files are in the manifest. The CSV files are not committed (same licensing reason as the original).

## Step 2.2: Conversion verification

**Purpose.** Prove that the converted files faithfully represent the original, rather than assume it. Run with `src/verify_conversion.py`. Full results: [`reports/conversion_verification.md`](../reports/conversion_verification.md).

| Check group | What it tests | Result |
|---|---|---|
| A. Original untouched | SHA-256 of the original equals the hash recorded at conversion, and is unchanged after the whole run | Pass |
| B. Structure | Same sheets, row counts and column names and order as a second, separate export | Pass |
| C. Cell-level equality | Every cell compared against a second export route: 214,074 Orders cells, 8 People cells, 592 Returns cells. Numbers must match exactly | Pass, 0 mismatches |
| D. Control totals | Sum of Sales, Profit, Quantity and Discount, and distinct counts of key columns, equal across routes | Pass |
| E. Sanity invariants | Row ID is exactly 1 to N; all dates valid; no ship date before order date; each sub-category in one category; product-ID prefix matches category; quantities are whole numbers; discounts between 0 and 1; every returned order exists in Orders; no stray spaces | Pass |
| F. Raw-byte text presence | Every distinct text value (order IDs, customer IDs, product IDs, names, cities, managers) is found in the raw bytes of the original `.xls`, independent of LibreOffice | Pass, 100% |

**An issue found and resolved during verification.** The first version of check F located 99.9% of order IDs and 99.7% of product names, not 100%. Rather than accept a tolerance, the 11 unmatched strings were investigated. Each one turned out to be split across an internal Excel storage boundary (a CONTINUE record), so a plain byte search could not find it contiguously. The check was changed to search for that case explicitly and now requires 100%.

**Limitations of this verification**

- Both comparison routes use LibreOffice to read the legacy `.xls`. A defect in LibreOffice's reading would affect both routes equally, so checks C and D alone could not detect it. Checks E and F reduce that risk.
- Numeric cells are not re-read directly from the `.xls` binary by a separate parser. A separate reader was not available in the working environment.
- Check F confirms text values exist in the original file. Which row each value belongs to is covered by checks C and E.
- Verification shows the conversion is faithful. It says nothing about whether the source data itself is correct.

## Reproducing steps 2.1 and 2.2

```bash
pip install -r requirements.txt     # LibreOffice must also be installed
# place the original at data/raw/sample_-_superstore.xls (see data/README.md)
python src/convert_source.py
python src/verify_conversion.py     # exits non-zero if any check fails
```

If `soffice` is not on your PATH, pass its location with `--soffice`.

## Decision log

Decisions made after the Stage 2 audit of the raw data and approved by the project owner.

| # | Finding in the raw data | Decision | Reason |
|---|---|---|---|
| D1 | Order dates run to 2026-12-30. As of the audit date (2026-11-29), 497 rows (247 orders) have order dates in the future, and 550 rows have future ship dates | Keep all rows. Document the timeline as synthetic | Dropping them would remove about 5% of rows without evidence they are wrong. The dataset is treated as a self-contained fictional period |
| D2 | 11 rows repeat an Order ID and Product ID already seen. 2 rows are identical to another row in every column except Row ID | Keep all rows. Add a flag column. Later test whether results change without the 2 identical rows | They may be legitimate repeat line items. Deleting without evidence biases totals |
| D3 | 32 Product IDs carry more than one product name. 17 product names carry more than one Product ID | Analyse by Product ID. Use the most frequent name per ID as the display name | Product ID is the more reliable key. Choice documented because it affects product-level results |
| D4 | Workbook has a Returns sheet (296 returned orders, 5.8% of orders) and a People sheet. 200 rows are Canadian orders | Add return analysis and a Return Rate KPI. Use People for regional-manager views. Keep Canada, with a country column to separate it | Scope of Stage 1 corrected. See amendment in `docs/01_business_framing.md` |
| D5 | 438 US rows have 4-digit postal codes (leading zero lost). Canadian codes are 3-character partial codes | Preserve as stored at conversion. Correct during cleaning (step 2.3) | Conversion must not change values |

These counts come from the audit of the raw file and will be re-confirmed by the cleaning script.

## Step 2.3: Planned cleaning actions (not yet performed)

1. Store `Postal Code` as text. Pad US codes to 5 digits. Leave Canadian 3-character codes as they are and note that they are partial.
2. Parse dates as dates. Add `ship_lag_days`, `order_year`, `order_month`.
3. Add flags: `is_future_dated`, `is_possible_duplicate_line`, `is_returned`, `is_loss_making`.
4. Standardise product names per Product ID (D3).
5. Investigate the 2 Order IDs that appear with more than one customer.
6. Join Returns and People to Orders without altering Orders values.
7. Rename columns to snake_case for SQL, keeping a mapping table.
8. Re-verify: row count unchanged, control totals unchanged, every change counted and logged.
