# Retail Sales and Profitability Analysis

An end-to-end analytics project that investigates where a retailer makes and loses money, using the **Sample Superstore** dataset. The project covers data cleaning, advanced SQL, exploratory data analysis, statistical testing, business KPIs, a BI dashboard, and recommendations.

> **Status: 🔨 In progress.** Stage 1 (business framing) is complete. No analysis results have been produced yet; this README will be updated with real findings as each stage is completed.

## Project goal

Answer the question: **"Where are we making and losing money, and what should we change?"**

The full set of business questions, KPI definitions, hypotheses, and limitations is in [`docs/01_business_framing.md`](docs/01_business_framing.md).

## Tools

SQL (SQLite), Python, Power BI, Excel, Statistics

## Roadmap

| Stage | Description | Status |
|---|---|---|
| 0 | Profile setup | ✅ Done |
| 1 | Business framing | ✅ Done |
| 2 | Data audit and cleaning | ⏳ Next |
| 3 | SQL layer and advanced queries | ⏳ Planned |
| 4 | Exploratory data analysis and statistical tests | ⏳ Planned |
| 5 | KPI calculation | ⏳ Planned |
| 6 | Dashboard development | ⏳ Planned |
| 7 | Insights and recommendations | ⏳ Planned |
| 8 | Final documentation | ⏳ Planned |

## Repository structure

```
retail-sales-profitability-analysis/
├── README.md
├── data/
│   ├── raw/            original, untouched dataset
│   └── processed/      cleaned output
├── sql/                schema and numbered query files
├── notebooks/          cleaning, EDA, KPIs and insights
├── src/                reusable Python code
├── dashboard/          dashboard spec, measures, screenshots
├── reports/figures/    exported charts
└── docs/               framing, data dictionary, notes
```

## Data

Sample Superstore, a **fictional** US retailer dataset commonly used for analytics practice. Source and license details will be documented in [`data/README.md`](data/README.md) once verified.

## Limitations (initial)

- This is a sample dataset, so findings demonstrate analytical method rather than the performance of a real company.
- Profit is provided as a single field; cost components cannot be separated.
- Relationships found between variables (for example discount and profit) are associations, not proof of causation.
- Conclusions are limited to the time span covered by the data.

These will be revisited and expanded as the analysis progresses.

## Author

Shubham Panchal | [Portfolio](https://shubhampanchal1.github.io) | [GitHub](https://github.com/ShubhamPanchal1)
