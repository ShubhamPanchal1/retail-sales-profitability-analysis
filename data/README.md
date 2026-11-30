# Data

| Folder | Purpose | Committed to this repo? |
|---|---|---|
| `raw/` | Original file, never edited | No |
| `interim/` | Lossless CSV conversion of the original (step 2.1) | No |
| `processed/` | Cleaned, analysis-ready data (step 2.3) | No |

## Source

**Sample Superstore**, a fictional retailer sample dataset published by Tableau.

- Page: https://public.tableau.com/app/resources/sample-data
- File used: `sample_-_superstore.xls`
- SHA-256: `5045ed4fec49cae2cc0dfc5ab0d204ba09efa767fe00c996822499e8cc42fbbd`
- Size: 3,422,208 bytes
- File properties (as reported by the file itself): created 2020-04-16, last saved 2025-10-09
- Sheets: Orders (10,194 rows), People (4 rows), Returns (296 rows)

The SHA-256 identifies the exact file used in this project. If you download the dataset yourself, compare your file's hash to confirm it is the same version.

## License and redistribution

The terms of use for this dataset have **not been verified**: the Tableau page requires JavaScript and could not be read automatically. Until they are checked, neither the original file nor data derived from it is committed to this repository, which is why the data folders are listed in `.gitignore`.

## Getting the data

1. Download the Sample Superstore workbook from the page above.
2. Save it as `data/raw/sample_-_superstore.xls`.
3. Check its SHA-256 matches the value above.
4. Run `python src/convert_source.py` and `python src/verify_conversion.py`.
