# Stage 2: Data Cleaning Methodology

This document records every step taken to turn the original dataset into analysis-ready data, and why. It is updated as each step is completed.

## Status

| Step | Description | Status |
|---|---|---|
| 2.0 | Source acquisition and preservation | Done |
| 2.1 | Format conversion (.xls to CSV) | Done |
| 2.2 | Conversion verification (three independent routes) | Done: 44 of 44 checks passed |
| 2.3 | Data cleaning and flagging | Done: 26 of 26 independent checks passed |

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
| Official source file | `sample_-_superstore.xls` |
| SHA-256 | `5045ed4fec49cae2cc0dfc5ab0d204ba09efa767fe00c996822499e8cc42fbbd` |
| Size | 3,422,208 bytes |
| Format | Legacy binary Excel (OLE2 compound document) |
| Sheets | Orders, People, Returns |

The original `.xls` is the **official data source** for this project. It is stored read-only at `data/raw/` on the analyst's machine and is not committed to this repository, because the dataset's terms of use have not been verified (see `data/README.md`). The SHA-256 above identifies the exact file used.

A second file, `sample_-_superstore.xlsx` (SHA-256 `fc769133f06ddab478d718dfe04811a8546efe1d0e57a32d30cb09a4ce48e667`), is a copy of the workbook saved by Microsoft Excel. It is used **only as an independent verification check** (route 3 below) and is never used as an analysis input. It is stored read-only at `data/verification/` and is also not committed.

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
| G. Independent Excel-saved copy (route 3) | A copy saved by Microsoft Excel compared cell by cell with the interim CSVs | Pass, see below |

**An issue found and resolved during verification.** The first version of check F located 99.9% of order IDs and 99.7% of product names, not 100%. Rather than accept a tolerance, the 11 unmatched strings were investigated. Each one turned out to be split across an internal Excel storage boundary (a CONTINUE record), so a plain byte search could not find it contiguously. The check was changed to search for that case explicitly and now requires 100%.

### Route 3: independent verification with an Excel-saved copy

Routes 1 and 2 both rely on LibreOffice to read the legacy `.xls`. To remove that single point of failure, the project owner opened the original `.xls` in Microsoft Excel and saved it as `.xlsx`. The file's own properties identify Microsoft Excel as the application (check G1). Because Excel is a different program, agreement between the two is independent evidence that the data was read correctly.

**Tolerance level**

| Data type | Rule |
|---|---|
| Text, dates, Row ID, Quantity | Must match **exactly** |
| Decimal cells (Sales, Discount, Profit) | Absolute difference at most **1e-9** per cell |
| Column totals | Absolute difference at most **1e-6** |

The allowed difference is about a hundred million times smaller than one cent, so it cannot change any business figure.

**Results**

- 184,092 text, date and whole-number cells (across all three sheets): identical, 0 mismatches.
- 30,582 decimal cells: 20,112 bit-identical, 10,470 not bit-identical. Of those, 3,373 are in `Sales` and 7,097 in `Profit`; `Discount` is fully identical.
- Largest absolute difference: **3.6 x 10^-12**. Largest relative difference: **4.9 x 10^-15**.
- Column totals agree to within 4.7 x 10^-10 (Sales, Discount, Profit and Quantity totals).

**Why the decimals are not all bit-identical, in plain language.** Computers store decimals such as 5.5512 in binary, which cannot represent most decimals exactly. When a program saves a file it must choose how many digits to write out, and Excel and LibreOffice make slightly different choices. The result is a difference in the 15th or 16th significant digit, at the limit of what double-precision numbers can hold. It is a property of how numbers are written to files, not a difference in the data. This comparison cannot show which program's digits match the original `.xls` exactly; the project uses the LibreOffice-derived CSVs and treats differences at this scale as immaterial.

### Limitations of the verification

- Routes 1 and 2 use the same program (LibreOffice) to read the `.xls`. Route 3 (Excel) is independent and agrees, which substantially reduces the risk of a shared misreading.
- Route 3 compares against a re-save made by Excel, not against the bytes of the original `.xls`. An error introduced by Excel while re-saving would not be detectable this way, though it would have to coincide with LibreOffice being correct by chance.
- Decimal cells are compared with a tolerance. The tolerance is far below any business-relevant precision, but this verification does not prove bit-for-bit identity of every decimal.
- Numeric cells are not re-read directly from the `.xls` binary by a separate parser. A separate reader was not available in the working environment.
- Check F confirms text values exist in the original file. Which row each value belongs to is covered by checks C, E and G.
- Verification shows the conversion is faithful. It says nothing about whether the source data itself is correct.

## Step 2.3: Data cleaning

**Purpose.** Turn the converted data into analysis-ready data without losing or silently altering anything. Run with `src/clean_data.py`; verified independently with `src/verify_cleaning.py`.

**Outputs.** `data/processed/orders_clean.csv` (10,194 rows, 40 columns), `returns_clean.csv`, `people_clean.csv` (not committed, same licensing reason as the raw data).

| Document | Contents |
|---|---|
| [`03_data_cleaning_decisions.md`](03_data_cleaning_decisions.md) | Every decision in plain language: what was found, what was done, why it matters to the business |
| [`../reports/cleaning_log.md`](../reports/cleaning_log.md) | Generated log: rows affected per step, control totals, flag counts |
| [`../reports/cleaning_verification.md`](../reports/cleaning_verification.md) | 26 independent checks, run through an in-memory SQL database |
| [`data_dictionary.md`](data_dictionary.md) | Every column: origin, type, meaning |

**Method in brief.** Columns renamed to snake_case; types set; US ZIP leading zeros restored; date fields derived; suspicious rows flagged rather than removed; a product key added; returns and regional managers joined; discount and margin measures derived. Hard post-conditions stop the run if the row count, any control total, or any key rule changes.

**Verification result.** Row count and the four control totals are unchanged. Only `postal_code` differs from the converted data (438 repairs). Every derived column and flag matches an independent SQL calculation.

## Reproducing steps 2.1 to 2.3

```bash
pip install -r requirements.txt     # LibreOffice must also be installed
# official source:   data/raw/sample_-_superstore.xls
# optional route 3:  data/verification/sample_-_superstore.xlsx (the workbook re-saved by Excel)
python src/convert_source.py        # .xls -> CSV, original untouched
python src/verify_conversion.py     # 44 checks, exits non-zero if any fails
python src/clean_data.py            # cleaning and flagging
python src/verify_cleaning.py       # 26 independent checks via SQL
```

If `soffice` is not on your PATH, pass its location with `--soffice`. If the Excel-saved copy is absent, route 3 is skipped and the report says so; use `--excel-xlsx` to point to it elsewhere.

## Decision log

Decisions made after the Stage 2 audit of the raw data and approved by the project owner, except where marked as revised.

| # | Finding in the raw data | Decision | Reason |
|---|---|---|---|
| D1 | Order dates run to 2026-12-30. As of the audit date (2026-11-29), 497 rows (247 orders) have order dates in the future, and 550 rows have future ship dates | Keep all rows. Flag them. Document the timeline as synthetic | Dropping them would remove about 5% of rows without evidence they are wrong. The dataset is treated as a self-contained fictional period |
| D2 | 11 rows repeat an Order ID and Product ID already seen. 2 rows are identical to another row in every column except Row ID | Keep all rows. Add flag columns. Later test whether results change without the 2 identical rows | They may be legitimate repeat line items. Deleting without evidence biases totals |
| D3 (revised) | 32 Product IDs carry more than one product name. 17 product names carry more than one Product ID | **Originally approved:** use the most frequent name per ID. **Revised during cleaning:** keep every name unchanged and add a composite `product_key` | Investigation showed the names sharing an ID are different products with clearly different prices, so renaming would mislabel real products. The revision preserves information and can be reversed. See `03_data_cleaning_decisions.md` |
| D4 | Workbook has a Returns sheet (296 returned orders, 5.8% of orders) and a People sheet. 200 rows are Canadian orders | Add return analysis and a Return Rate KPI. Use People for regional-manager views. Keep Canada, with a country column to separate it | Scope of Stage 1 corrected. See amendment in `docs/01_business_framing.md` |
| D5 | 438 US rows have 4-digit postal codes (leading zero lost). Canadian codes are 3-character partial codes | Preserve as stored at conversion. Restore the zero during cleaning. Leave Canadian codes unchanged | Conversion must not change values. All 438 are in states where ZIP codes begin with 0 |
| D6 | An Excel-saved `.xlsx` copy is available | Keep the `.xls` as the official source. Use the `.xlsx` only as an independent verification check with the tolerance above | The `.xls` is the file published by the source. The `.xlsx` is a derived copy |
| D7 | One customer name appears under four Customer IDs in 2 orders | Flag, do not merge | Nothing proves they are the same person. Effect is 8 rows |
| D8 | The source does not say whether Sales is before or after discount | Infer that Sales is net of discount, from price constancy (96.6% vs 8.6%). Derive pre-discount sales and discount amount, labelled as inferred | The evidence strongly favours it; the label keeps the assumption visible |
