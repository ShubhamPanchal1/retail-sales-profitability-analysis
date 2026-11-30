# Retail Sales and Profitability Analysis

An end-to-end analytics project that investigates where a retailer makes and loses money, using the **Sample Superstore** dataset. The project covers data cleaning, advanced SQL, exploratory data analysis, statistical testing, business KPIs, a BI dashboard, and recommendations.

> **Status: In progress.** Stage 2 (data preparation) is under way: the source file has been converted and the conversion verified. No analysis results have been produced yet; this README will be updated with real findings as each stage is completed.

## Project goal

Answer the question: **"Where are we making and losing money, and what should we change?"**

The business questions, KPI definitions, hypotheses and limitations are in [`docs/01_business_framing.md`](docs/01_business_framing.md), including an amendment made after the data was audited.

## Tools

SQL (SQLite), Python, Power BI, Excel, Statistics

## Roadmap

| Stage | Description | Status |
|---|---|---|
| 0 | Profile setup | Done |
| 1 | Business framing | Done |
| 2 | Data audit, conversion, verification and cleaning | In progress: audit, conversion and verification done; cleaning next |
| 3 | SQL layer and advanced queries | Planned |
| 4 | Exploratory data analysis and statistical tests | Planned |
| 5 | KPI calculation | Planned |
| 6 | Dashboard development | Planned |
| 7 | Insights and recommendations | Planned |
| 8 | Final documentation | Planned |

## Repository structure

```
retail-sales-profitability-analysis/
├── README.md
├── requirements.txt
├── data/               see data/README.md (data files are not committed)
│   ├── raw/            original dataset, never edited
│   ├── interim/        lossless CSV conversion
│   └── processed/      cleaned data
├── docs/
│   ├── 01_business_framing.md
│   └── 02_data_cleaning_methodology.md
├── reports/
│   ├── conversion_manifest.json
│   └── conversion_verification.md
├── src/
│   ├── convert_source.py
│   └── verify_conversion.py
├── sql/                (Stage 3)
├── notebooks/          (Stages 2-5)
├── dashboard/          (Stage 6)
└── reports/figures/    (later stages)
```

## Data

Sample Superstore, a **fictional** retailer dataset published by Tableau. Source, file fingerprint and license status are in [`data/README.md`](data/README.md). The dataset's terms have not been verified, so data files are not committed; the README explains how to obtain the file.

## Reproducing the data preparation

```bash
pip install -r requirements.txt      # LibreOffice must also be installed
# place the original at data/raw/sample_-_superstore.xls
python src/convert_source.py         # .xls -> CSV, original untouched
python src/verify_conversion.py      # 39 integrity checks, exits non-zero on failure
```

Method and results: [`docs/02_data_cleaning_methodology.md`](docs/02_data_cleaning_methodology.md) and [`reports/conversion_verification.md`](reports/conversion_verification.md).

## Limitations (summary)

- This is a sample dataset with a synthetic timeline, so findings demonstrate analytical method rather than the performance of a real company.
- Profit is a single field; cost components cannot be separated.
- It is not documented whether sales and profit already account for returns.
- Relationships found between variables (for example discount and profit) are associations, not proof of causation.

Full, current list: see Amendment A in the business framing document.

## Author

Shubham Panchal | [Portfolio](https://shubhampanchal1.github.io) | [GitHub](https://github.com/ShubhamPanchal1)
