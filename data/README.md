# Data

| Folder | Purpose | Committed to this repo? |
|---|---|---|
| `raw/` | Original `.xls`, the official source, never edited | No |
| `verification/` | Copy of the workbook re-saved by Microsoft Excel, used only for independent verification | No |
| `interim/` | Lossless CSV conversion of the original (step 2.1) | No |
| `processed/` | Cleaned, analysis-ready data (step 2.3) | No |

## Source

**Sample Superstore**, a fictional retailer sample dataset published by Tableau.

- Page: https://public.tableau.com/app/resources/sample-data
- Official source file: `sample_-_superstore.xls`
- SHA-256: `5045ed4fec49cae2cc0dfc5ab0d204ba09efa767fe00c996822499e8cc42fbbd`
- Size: 3,422,208 bytes
- File properties (as reported by the file itself): created 2020-04-16, last saved 2025-10-09
- Sheets: Orders (10,194 rows), People (4 rows), Returns (296 rows)

The SHA-256 identifies the exact file used in this project. If you download the dataset yourself, compare your file's hash to confirm it is the same version.

## Verification copy

`sample_-_superstore.xlsx` is the same workbook opened and re-saved by Microsoft Excel. It is not an analysis input. It is used only by `src/verify_conversion.py` as an independent check that the conversion read the data correctly.

- SHA-256: `fc769133f06ddab478d718dfe04811a8546efe1d0e57a32d30cb09a4ce48e667`
- Size: 1,360,139 bytes
- Creating it is optional: open the original `.xls` in Excel, choose Save As, and select `.xlsx`. If it is absent, the verification skips route 3 and says so in the report. Its hash will differ from the one above if you create your own, which is expected.

## License and redistribution

The terms of use for this dataset have **not been verified**: the Tableau page requires JavaScript and could not be read automatically. Until they are checked, neither the original file, the verification copy, nor data derived from them is committed to this repository, which is why the data folders are listed in `.gitignore`.

## Getting the data

1. Download the Sample Superstore workbook from the page above.
2. Save it as `data/raw/sample_-_superstore.xls`.
3. Check its SHA-256 matches the value above.
4. Optionally create the Excel-saved copy at `data/verification/sample_-_superstore.xlsx`.
5. Run `python src/convert_source.py` and `python src/verify_conversion.py`.
