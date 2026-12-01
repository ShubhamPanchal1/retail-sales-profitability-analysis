# Retail Sales and Profitability Analysis

An end-to-end analytics project that investigates where a retailer makes and loses money, using the **Sample Superstore** dataset. The project covers data cleaning, advanced SQL, exploratory data analysis, statistical testing, business KPIs, a BI dashboard, and recommendations.

> **Status: In progress.** Stages 2 (data preparation) and 3 (SQL analysis) are complete. The SQL layer has 34 queries, each executed and independently validated in pandas. Statistical testing, KPIs, the dashboard and final recommendations are still to come; findings below are SQL-stage findings only.

## Project goal

Answer the question: **"Where are we making and losing money, and what should we change?"**

The business questions, KPI definitions, hypotheses and limitations are in [`docs/01_business_framing.md`](docs/01_business_framing.md), including an amendment made after the data was audited. A guide to all documentation is in [`docs/README.md`](docs/README.md).

## Tools

SQL (SQLite), Python, Power BI, Excel, Statistics

## Roadmap

| Stage | Description | Status |
|---|---|---|
| 0 | Profile setup | Done |
| 1 | Business framing | Done |
| 2 | Data audit, conversion, verification and cleaning | Done |
| 3 | Relational schema and 34 validated SQL queries | Done |
| 4 | Exploratory data analysis and statistical tests | Next |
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
│   ├── raw/            original .xls, never edited
│   ├── verification/   Excel-saved copy, used only for verification
│   ├── interim/        lossless CSV conversion
│   └── processed/      cleaned data
├── docs/
│   ├── README.md                       documentation guide
│   ├── 01_business_framing.md
│   ├── 02_data_cleaning_methodology.md
│   ├── 03_data_cleaning_decisions.md   plain-language decisions
│   ├── 04_database_design.md           schema, ERD, key decisions
│   ├── 05_sql_query_catalog.md         all 34 queries explained with real results
│   ├── 06_sqlite_vs_sql_server.md      dialect differences (T-SQL untested)
│   └── data_dictionary.md
├── reports/
│   ├── conversion_manifest.json
│   ├── conversion_verification.md
│   ├── cleaning_log.md
│   ├── cleaning_verification.md
│   ├── database_build_report.md
│   ├── sql_results.md
│   ├── sql_validation.md
│   └── query_results/   one CSV per query
├── src/
│   ├── convert_source.py
│   ├── verify_conversion.py
│   ├── clean_data.py
│   ├── verify_cleaning.py
│   ├── build_database.py
│   ├── run_queries.py
│   └── validate_queries.py
├── sql/
│   ├── 01_schema.sql
│   ├── 02_load_from_staging.sql
│   └── queries/        01_beginner, 02_intermediate, 03_advanced
├── notebooks/          (Stages 4-5)
├── dashboard/          (Stage 6)
└── reports/figures/    (later stages)
```

## Data

Sample Superstore, a **fictional** retailer dataset published by Tableau. Source, file fingerprint and license status are in [`data/README.md`](data/README.md). The dataset's terms have not been verified, so data files are not committed; the README explains how to obtain the file. The cleaned table has 10,194 rows and 40 columns, described in [`docs/data_dictionary.md`](docs/data_dictionary.md).

## Reproducing the data preparation

```bash
pip install -r requirements.txt      # LibreOffice must also be installed
# place the original at data/raw/sample_-_superstore.xls
python src/convert_source.py         # .xls -> CSV, original untouched
python src/verify_conversion.py      # 44 integrity checks, exits non-zero on failure
python src/clean_data.py             # clean and flag; no rows deleted
python src/verify_cleaning.py        # 26 independent checks via SQL
```

## Reproducing the SQL analysis

```bash
python src/build_database.py         # builds data/processed/superstore.db (SQLite), 19 checks
python src/run_queries.py            # runs Q01-Q34, writes reports/query_results/ and sql_results.md
python src/validate_queries.py       # recomputes every query in pandas and compares
```

Schema and key decisions: [`docs/04_database_design.md`](docs/04_database_design.md). Every query explained with its real result: [`docs/05_sql_query_catalog.md`](docs/05_sql_query_catalog.md). Validation: [`reports/sql_validation.md`](reports/sql_validation.md).

## Findings from the SQL stage (all validated; associations, not causes)

- Total sales 2,326,534.35, profit 292,296.81, margin 12.56% (10,194 order lines, 5,111 orders, 804 customers).
- **Furniture earns a 2.61% margin** against about 17% for Technology and Office Supplies. Tables (-17,753.21) and Bookcases (-3,632.07) lose money.
- **Discounting is the strongest pattern.** Lines with no discount have a 29.56% margin; every line discounted over 40% lost money. 88.61% of all losses (139,159.87 of 157,038.93) sit on lines discounted 30% or more.
- **Profit is concentrated in customers.** The top 20% of customers earn 81.45% of profit; the bottom 20% have a profit of -71,544.98.
- **Twelve states and provinces lose money**, led by Texas (-25,729.36), Ohio and Pennsylvania.
- Results are robust to the cleaning choices: margin is 12.54% to 12.69% across all four sensitivity scenarios.

Method and results: [`docs/02_data_cleaning_methodology.md`](docs/02_data_cleaning_methodology.md), [`docs/03_data_cleaning_decisions.md`](docs/03_data_cleaning_decisions.md), [`reports/conversion_verification.md`](reports/conversion_verification.md) and [`reports/cleaning_verification.md`](reports/cleaning_verification.md).

## Limitations (summary)

- This is a sample dataset with a synthetic timeline, so findings demonstrate analytical method rather than the performance of a real company.
- Profit is a single field; cost components cannot be separated.
- It is not documented whether sales and profit already account for returns.
- SQL queries were run on SQLite only; the SQL Server translations in the docs are untested.
- Some Product IDs are shared by different products, so product analysis uses a composite `product_key`.
- Relationships found between variables (for example discount and profit) are associations, not proof of causation.

Full, current list: see Amendment A in the business framing document and the limitations in the cleaning decisions document.

## Author

Shubham Panchal | [Portfolio](https://shubhampanchal1.github.io) | [GitHub](https://github.com/ShubhamPanchal1)
