# Stage 6b: Power BI data model

![Star schema](../powerbi/diagrams/star_schema.svg)

## 1. Why a star schema

Power BI is fastest and least error-prone when one **fact table** (the events you add up) is surrounded by **dimension tables** (the things you slice by). Filters flow from a dimension to the fact: pick "West" in `dim_geography` and only West rows of `fact_sales` are summed. The Stage 3 database is already normalised, so the star is built from it by `src/build_powerbi_model.py`. The script also tests the model: 22 integrity checks (unique keys, no orphan foreign keys, a gap-free calendar, totals that reconcile with the database) pass.

## 2. Tables

| Table | Rows | Grain (one row per...) | Key | Purpose |
|---|---|---|---|---|
| `fact_sales` | 10,194 | order line | `row_id` | Sales, profit, quantity, discount per line, plus the keys to every dimension |
| `dim_order` | 5,111 | order | `order_id` | Ship mode, days to ship, returned flag (all order-level facts) |
| `dim_customer` | 804 | customer | `customer_id` | Name and segment |
| `dim_product` | 1,894 | product | `product_key` | Category, sub-category, product name |
| `dim_geography` | 59 | state or province | `geography_key` | Country, state, region, regional manager |
| `dim_discount_band` | 4 | discount band | `discount_band_key` | Sorted labels for the four bands |
| `dim_date` | 1,461 | calendar day | `date` | Year, quarter, month and day attributes, 2023-01-01 to 2026-12-31 |

The seven CSV files are generated into `powerbi/data/` and are **not committed**: they are row-level data derived from the raw file, whose redistribution licence is unverified. Regenerate them with the commands in section 7.

## 3. Relationships and cardinality

| From (many side) | To (one side) | Cardinality | Filter direction | Active |
|---|---|---|---|---|
| `fact_sales[order_date]` | `dim_date[date]` | many-to-one | dimension to fact (single) | yes |
| `fact_sales[customer_id]` | `dim_customer[customer_id]` | many-to-one | single | yes |
| `fact_sales[product_key]` | `dim_product[product_key]` | many-to-one | single | yes |
| `fact_sales[geography_key]` | `dim_geography[geography_key]` | many-to-one | single | yes |
| `fact_sales[discount_band_key]` | `dim_discount_band[discount_band_key]` | many-to-one | single | yes |
| `fact_sales[order_id]` | `dim_order[order_id]` | many-to-one | single | yes |

**Many-to-one** means many fact rows share one dimension row (one customer has many lines). The "one" side must contain every key exactly once; the integrity checks prove that for all six tables, and prove every fact key finds its dimension row.

**Single direction** is deliberate. Two-way filtering invites ambiguous paths and slows reports. Nothing in this dashboard needs a fact-to-dimension filter.

## 4. Design decisions you can defend

- **`product_key`, not `Product ID`.** 32 product IDs are shared by different products, so the ID is not unique. The key is `product ID | product name`, as in the Stage 3 database.
- **Customer on the fact, not on the order.** Two orders carry conflicting customer IDs in the source, so a customer cannot be a clean attribute of an order. The conflict is kept as recorded.
- **`dim_order` is separate.** Ship mode, ship lag and the returned flag belong to the order, not the line. Counting returned lines instead of returned orders would overstate returns (orders average 2 lines); counting distinct orders through `dim_order` avoids that.
- **Geography at state or province level.** City and postal code are kept out of the model because no KPI needs them and two orders ship to more than one city.
- **The discount band is a dimension.** A sorted band label in its own table lets Power BI order the bands 0%, 1-20%, 21-40%, Over 40% instead of alphabetically.
- **No snowflaking.** Category and sub-category sit in `dim_product`; region and manager sit in `dim_geography`. One hop from fact to every dimension keeps the model easy to explain.

## 5. Calendar table

`dim_date` covers whole calendar years with no missing day, which time-intelligence DAX (`SAMEPERIODLASTYEAR`, `TOTALYTD`) requires. After loading, mark it as a date table on `date` (Table tools > Mark as date table). Sort `month_name` by `month_number` and `year_month` by `year_month_sort`, and `day_of_week` by `day_of_week_number`, so months appear January to December, not alphabetically. `is_after_audit_date` marks days after 2026-11-29, so the synthetic-timeline caveat can be shown on a visual.

A DAX alternative (`CALENDAR`) is in `powerbi/dax/measures.dax`, section 8.

## 6. Power Query transformations

Each query in `powerbi/powerquery/` does the same five things. Every step is commented in the file.

| Step | M function | Why |
|---|---|---|
| Read the file | `Csv.Document` with `QuoteStyle.Csv`, UTF-8 | Product names contain commas inside quotes |
| Promote headers | `Table.PromoteHeaders` | Row 1 holds the column names |
| Set data types | `Table.TransformColumnTypes` with culture `en-US` | Wrong guessed types (for example a text ID read as a number) silently break relationships |
| Parameterise the path | `DataFolder` parameter | One setting moves the whole project |
| Load | Close and apply | All seven tables are loaded; none is staging-only |

Most cleaning (duplicates, flags, product keys, future-date flags) was done earlier in Stages 2 and 3 and is documented there, so Power Query here is a thin, typed load rather than a second cleaning stage. That is a design choice: transformations that must be tested live in Python, where they are validated.

## 7. Rebuild and verify

```bash
python src/clean_data.py            # needs the raw file in data/raw/ (see data/README.md)
python src/build_database.py
python src/build_kpis.py            # reports/kpis/*.csv
python src/build_powerbi_model.py   # powerbi/data/*.csv + 22 integrity checks
python src/validate_kpis.py         # reports/kpi_validation.md (156 checks)
```

## 8. Limits of this stage

- No `.pbix` file is produced here: Power BI Desktop is not available in the build environment. The model, queries and measures are specified and tested at the data level; you assemble the file by following `docs/11_powerbi_build_guide.md`.
- The Power Query and DAX code has not been executed in Power BI. The expected values the measures must return are in `reports/kpi_validation.md`.
