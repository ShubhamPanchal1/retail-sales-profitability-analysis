# Documentation Guide

Start with the project [README](../README.md) for the summary and findings. This folder holds the supporting detail, in the order the project was built.

| # | Document | Read it to learn... |
|---|---|---|
| 1 | [Business framing](01_business_framing.md) | The business questions, KPI definitions, hypotheses and limitations |
| 2 | [Data cleaning methodology](02_data_cleaning_methodology.md) | How the source file was converted, verified and cleaned |
| 3 | [Data cleaning decisions](03_data_cleaning_decisions.md) | Each cleaning decision in plain language, with evidence |
| 4 | [Database design](04_database_design.md) | Schema, ERD, keys, and why `product_key` exists |
| 5 | [SQL query catalog](05_sql_query_catalog.md) | All 34 queries, with real results and business significance |
| 6 | [SQLite vs SQL Server](06_sqlite_vs_sql_server.md) | Dialect differences (T-SQL translations are untested) |
| 7 | [Exploratory data analysis](07_eda_findings.md) | Python EDA findings, statistical tests and Python-vs-SQL validation |
| 8 | [Statistical analysis](08_statistical_analysis.md) | Hypothesis tests, order-clustered intervals, regression with diagnostics, and the arithmetic behind the discount-margin link |
| 9 | [KPI definitions](09_kpi_definitions.md) | Every business KPI: definition, value, caveat and how it was validated |
| 10 | [Power BI data model](10_powerbi_model.md) | Star schema, relationships, cardinality, calendar table, Power Query design |
| 11 | [Power BI build guide](11_powerbi_build_guide.md) | Step-by-step Desktop build with checkpoints, explaining every measure and visual |
| - | [Data dictionary](data_dictionary.md) | Every column of the cleaned table |

Generated evidence (verification and validation reports, query results) lives in [`../reports/`](../reports/). Every number in these documents can be regenerated with the scripts in [`../src/`](../src/).
