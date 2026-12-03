# Retail Sales and Profitability Analysis

An end-to-end analytics project that investigates where a retailer makes and loses money, using the **Sample Superstore** dataset. The project covers data cleaning, advanced SQL, exploratory data analysis, statistical analysis, business KPIs, a BI dashboard, and recommendations.

> **Status: in progress.** Data preparation, SQL analysis (34 validated queries), Python exploratory analysis (3 notebooks, 12 charts), statistical analysis (1 notebook, 4 charts, 40 validation checks) and KPI and Power BI preparation (KPI definitions, star-schema model, DAX measures, wireframes, build guide; 156 validation checks) are complete. The built dashboard and final recommendations are still to come. All findings below are validated against independent calculations and describe associations, not causes.

## Key findings

![Margin by discount level](reports/figures/10_margin_by_discount.svg)

| # | Finding | Evidence |
|---|---|---|
| 1 | **Discounts above 20% destroy profit, and deeper discounts do not come with larger lines.** Margin is 29.6% with no discount, 11.9% up to 20%, -15.3% at 21-40% and -77.4% above 40%. Units per line (not overall demand) are flat across discount bands. | Notebook 03, SQL Q11 |
| 2 | **Lines discounted 30% or more are 13.9% of lines but hold 88.6% of all losses** (139,160 of 157,039). | SQL Q34, notebook 03 |
| 3 | **The discount pattern is not a product-mix artefact.** It holds inside every category and with sub-category controls (about -20 margin points per +10 points of discount). | Notebook 03 |
| 4 | **Furniture earns a 2.6% margin** against about 17% for Technology and Office Supplies. Tables, Bookcases and Supplies lose money. | Notebook 02, SQL Q02, Q10 |
| 5 | **Profit is far more concentrated than sales.** The best 20% of customers earn 81.4% of profit; 159 customers lose 71,545 in total. | SQL Q27, notebook 02 |
| 6 | **Growth comes from existing customers.** New customers per year fell 605, 131, 57, 11. | SQL Q31, notebook 02 |
| 7 | **Customer segments do not differ reliably** in order value or margin; the confidence intervals overlap. | Notebook 02 |
| 8 | **Much of the discount-margin link is arithmetic.** Cost stays a near-fixed share of list price in every sub-category, so each discount point comes straight out of margin; a prediction from undiscounted lines alone matches band margins within 1.3 points. Break-even discounts differ sharply: about 6% to 19% for Supplies, Storage, Tables and Bookcases, about 48% for Binders and Paper. | Notebook 04 (3b), [`docs/08`](docs/08_statistical_analysis.md) |
| 9 | **Furniture's margin gap is statistically clear; regional and segment gaps are not.** Furniture trails other categories by 14.7 points (95% CI 11.8 to 17.6). No regional or segment gap clears a Bonferroni-adjusted interval. | Notebook 04 |

Statistical caveats: intervals resample whole orders (lines in an order are not independent). *Units per line* measures basket depth on purchases that happened, not overall customer demand, so it cannot show whether discounts win extra orders or customers. Everything is observational.

Headline numbers: sales 2,326,534.35, profit 292,296.81, margin 12.56% (10,194 order lines, 5,111 orders, 804 customers). Twelve of 59 states and provinces lose money, led by Texas, Ohio and Pennsylvania. Results are robust to the cleaning choices: margin stays between 12.54% and 12.69% under every sensitivity scenario. Full write-up: [`docs/07_eda_findings.md`](docs/07_eda_findings.md).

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
| 4 | Python exploratory data analysis, validated against SQL | Done |
| 5 | Statistical analysis (hypothesis tests, confidence intervals, regression) | Done |
| 6 | KPI calculation and Power BI preparation | Done |
| 7 | Dashboard development | Next |
| 8 | Insights and recommendations | Planned |
| 9 | Final documentation | Planned |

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
│   ├── 07_eda_findings.md              EDA findings and method notes
│   ├── 08_statistical_analysis.md      tests, intervals, regression, arithmetic of margin
│   ├── 09_kpi_definitions.md           KPI definitions, values, caveats
│   ├── 10_powerbi_model.md             star schema, relationships, calendar
│   ├── 11_powerbi_build_guide.md       step-by-step Power BI Desktop build
│   └── data_dictionary.md
├── reports/
│   ├── conversion_manifest.json
│   ├── conversion_verification.md
│   ├── cleaning_log.md
│   ├── cleaning_verification.md
│   ├── database_build_report.md
│   ├── sql_results.md
│   ├── sql_validation.md
│   ├── eda_validation.md       Python vs SQL, 114 checks
│   ├── stats_validation.md     independent re-computation, 40 checks
│   ├── kpi_validation.md       KPIs recomputed by independent routes, 156 checks, plus expected dashboard values
│   ├── kpis/                   20 aggregate KPI tables (CSV)
│   ├── figures/                16 charts (SVG)
│   └── query_results/          one CSV per query
├── src/
│   ├── convert_source.py
│   ├── verify_conversion.py
│   ├── clean_data.py
│   ├── verify_cleaning.py
│   ├── build_database.py
│   ├── run_queries.py
│   ├── validate_queries.py
│   ├── eda_common.py
│   ├── build_notebooks.py
│   ├── validate_eda_vs_sql.py
│   ├── stats_utils.py
│   ├── validate_stats.py
│   ├── build_kpis.py
│   ├── build_powerbi_model.py
│   ├── build_wireframes.py
│   └── validate_kpis.py
├── sql/
│   ├── 01_schema.sql
│   ├── 02_load_from_staging.sql
│   └── queries/        01_beginner, 02_intermediate, 03_advanced
├── notebooks/          01 distributions, 02 trends and customers, 03 discounts and correlation, 04 statistical analysis
├── powerbi/            Power Query, DAX measures, theme, model diagram (data/ is generated, not committed)
└── dashboard/          wireframes/ now; screenshots and PDF in Stage 7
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

## Reproducing the exploratory analysis

```bash
python src/build_notebooks.py        # executes the 4 notebooks (Jupyter not required) and saves the charts
python src/validate_eda_vs_sql.py    # recomputes key figures in pandas, compares with SQL: 114 checks
```

The notebooks in [`notebooks/`](notebooks/) also run in Jupyter. Method notes and limitations: [`docs/07_eda_findings.md`](docs/07_eda_findings.md). Validation: [`reports/eda_validation.md`](reports/eda_validation.md).

## Reproducing the statistical analysis

```bash
python src/build_notebooks.py 04_statistical_analysis   # tests, intervals, regression; charts 14-17
python src/validate_stats.py                            # 40 independent checks -> reports/stats_validation.md
```

Method, assumptions and limitations: [`docs/08_statistical_analysis.md`](docs/08_statistical_analysis.md).

## Reproducing the KPIs and Power BI model

```bash
python src/build_kpis.py             # 20 aggregate KPI tables -> reports/kpis/
python src/build_powerbi_model.py    # star-schema CSVs -> powerbi/data/ (not committed), 22 integrity checks
python src/validate_kpis.py          # 156 independent checks -> reports/kpi_validation.md
python src/build_wireframes.py       # five page wireframes -> dashboard/wireframes/
```

KPI definitions: [`docs/09_kpi_definitions.md`](docs/09_kpi_definitions.md). Model: [`docs/10_powerbi_model.md`](docs/10_powerbi_model.md). Build the dashboard yourself with [`docs/11_powerbi_build_guide.md`](docs/11_powerbi_build_guide.md). The DAX and Power Query text has not been run in Power BI Desktop in this project; the values it must produce are in `reports/kpi_validation.md`.

## Data-preparation method

Cleaning method and verification: [`docs/02_data_cleaning_methodology.md`](docs/02_data_cleaning_methodology.md), [`docs/03_data_cleaning_decisions.md`](docs/03_data_cleaning_decisions.md), [`reports/conversion_verification.md`](reports/conversion_verification.md) and [`reports/cleaning_verification.md`](reports/cleaning_verification.md).

## Limitations (summary)

- This is a sample dataset with a synthetic timeline, so findings demonstrate analytical method rather than the performance of a real company.
- Profit is a single field; cost components cannot be separated.
- It is not documented whether sales and profit already account for returns.
- SQL queries were run on SQLite only; the SQL Server translations in the docs are untested.
- Some Product IDs are shared by different products, so product analysis uses a composite `product_key`.
- Relationships found between variables (for example discount and profit) are associations, not proof of causation. The discount-margin link is also largely arithmetic (cost is implied, not observed).
- Units per line is not customer demand; orders, customers and repeat purchases in response to discounts cannot be observed.

Full, current list: see Amendment A in the business framing document and the limitations in the cleaning decisions document.

## Author

Shubham Panchal | [Portfolio](https://shubhampanchal1.github.io) | [GitHub](https://github.com/ShubhamPanchal1)
