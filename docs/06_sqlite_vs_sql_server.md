# Stage 3.3: SQLite versus Microsoft SQL Server (T-SQL)

All queries in this project were **executed and validated on SQLite 3.53.1**. No SQL Server instance was available, so **none of the T-SQL below was executed**. It is translation guidance written from knowledge of T-SQL, and it should be tested on a real SQL Server before being relied on. Every row in the tables says which project queries are affected.

## 1. Syntax differences that affect this project

| Topic | SQLite (used here) | SQL Server (T-SQL, untested) | Queries affected |
|---|---|---|---|
| Year from a date | `CAST(strftime('%Y', d) AS INTEGER)` | `YEAR(d)` | Q09, and the `order_year` and `order_year_month` columns of the view `v_sales` (used by Q20 to Q23 and Q31) |
| Year-month text | `strftime('%Y-%m', d)` | `FORMAT(d, 'yyyy-MM')` or `CONVERT(char(7), d, 126)` | the `v_sales` view (Q20, Q23) |
| Days between dates | `julianday(b) - julianday(a)` | `DATEDIFF(day, a, b)` | Q05, Q17, Q28, the `ship_lag_days` column of `v_sales` |
| Limit rows | `LIMIT 10` | `SELECT TOP (10) ...` or `ORDER BY ... OFFSET 0 ROWS FETCH NEXT 10 ROWS ONLY` | Q06, Q29 |
| String concatenation | `a \|\| ' \| ' \|\| b` | `a + ' \| ' + b` (NULL-sensitive) or `CONCAT(a, ' \| ', b)` | schema, product_key |
| GROUP BY a SELECT alias | allowed (`GROUP BY order_year`) | **not allowed**; repeat the expression or use a subquery or CTE | Q08, Q09, Q11, Q17, Q19, Q28 |
| ORDER BY alias | allowed | allowed | all |
| Integer division | `1/2 = 0`; `100.0 * a / b` gives decimals | same; `100.0 * a / b` gives decimals | all ratios |
| Division by zero | returns NULL | **raises an error**; guard with `NULLIF(denominator, 0)` | Q34 (already guarded with `NULLIF`); every other ratio divides by a sum that is never zero in this data |
| Square root | `SQRT(x)` (available in SQLite builds with math functions, 3.35 and later) | `SQRT(x)` | Q30 |
| Correlation | no `CORR`; computed from sums | no `CORR`; same sums formula works | Q30 |
| Boolean flags | integers 0 and 1 | `BIT` type (0, 1) | flags in `v_sales` |
| Dates | stored as ISO text; compare as text | `DATE` type | all date columns |
| Auto-numbering | `INTEGER PRIMARY KEY` | `INT IDENTITY(1,1)` | not used (keys are natural) |
| Foreign keys | **off by default**; `PRAGMA foreign_keys = ON` per connection | always enforced | schema |
| Row-limited sort inside a view or CTE | allowed | `ORDER BY` in a view or CTE needs `TOP` or `OFFSET` | none |
| Type enforcement | type affinity (loose); `CHECK` constraints used to compensate | strict column types | schema |
| Text comparison | `=` is case-sensitive by default (`NOCASE` collation optional) | depends on database collation, usually case-insensitive | joins on IDs |
| Batch separator and comments | `;` ends statements; `--` and `/* */` comments | `GO` separates batches in SSMS; same comment styles | scripts |

## 2. Features that work the same

Window functions (`SUM() OVER`, `LAG`, `RANK`, `ROW_NUMBER`, `NTILE`, `PERCENT_RANK`), `ROWS BETWEEN` frames, CTEs with `WITH`, `CASE WHEN`, `UNION ALL`, `LEFT JOIN`, `HAVING` and scalar subqueries use the same syntax in both products. SQL Server 2012 or later is needed for the window frame and `LAG` features used here.

One subtle difference: `NTILE()` puts the extra rows in the first buckets when the row count does not divide evenly. The project's validation confirms this for SQLite (804 customers give buckets of 161, 161, 161, 161, 160); SQL Server is documented to behave the same way, but that was not tested here.

## 3. Worked translations (untested T-SQL)

**Q09, yearly totals.**

SQLite (executed):
```sql
SELECT CAST(strftime('%Y', o.order_date) AS INTEGER) AS order_year,
       ROUND(SUM(ol.sales), 2) AS sales
FROM order_lines ol JOIN orders o ON o.order_id = ol.order_id
GROUP BY order_year ORDER BY order_year;
```

T-SQL (not executed):
```sql
SELECT YEAR(o.order_date) AS order_year,
       ROUND(SUM(ol.sales), 2) AS sales
FROM order_lines ol JOIN orders o ON o.order_id = ol.order_id
GROUP BY YEAR(o.order_date)      -- alias not allowed here
ORDER BY order_year;
```

**Q06, top 10 customers.** SQLite ends with `LIMIT 10`. In T-SQL write `SELECT TOP (10) ...` and keep the `ORDER BY`.

**Q05 and Q17, shipping lag.** Replace `julianday(ship_date) - julianday(order_date)` with `DATEDIFF(day, order_date, ship_date)`. `DATEDIFF` counts date boundaries crossed and returns an integer, so the `CAST ... AS INTEGER` and the fractional average in Q05 behave slightly differently; check that `AVG` is applied to a decimal (`AVG(CAST(DATEDIFF(...) AS DECIMAL(9,2)))`) or SQL Server will truncate the average to an integer.

**Q20, running total and moving average.** The window syntax is identical, including the `CASE WHEN COUNT(*) OVER (... ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) = 3` guard that leaves the moving average NULL for the first two months. The month text comes from the view, so only the view definition changes (`FORMAT(order_date, 'yyyy-MM')`).

**Q30, correlation.** The sums formula is identical. In SQL Server, make sure the inputs are `FLOAT`; sums of squares of `DECIMAL` columns can overflow precision.

**Schema.** `TEXT` becomes `NVARCHAR(n)` (or `VARCHAR(n)`), `REAL` becomes `DECIMAL(12,2)` for money or `FLOAT`, `INTEGER` flags become `BIT`, dates become `DATE`. `CHECK` and `FOREIGN KEY` clauses are standard. Remove the `PRAGMA`. A composite text primary key such as `product_key` is allowed but should have a length limit (SQL Server limits index keys to 900 bytes for clustered and 1,700 for nonclustered indexes in recent versions); the longest key here is 145 characters, which fits within those limits, but a surrogate integer key would be the usual choice in production.

## 4. Why SQLite was chosen here

- Runs anywhere with no server, so the whole repository is reproducible with one command.
- The dataset (10,194 rows) is tiny, so performance differences are irrelevant.
- It supports modern window functions and CTEs, which is what the project needs to demonstrate.

SQLite's limitations for real analytics work: single writer, no stored procedures, no `CORR` or `PERCENTILE_CONT`, loose typing, and limited date handling.

## 5. Scope of validation

The SQL in this project was written and validated on SQLite. The differences above are documented so the queries can be ported; the main changes are date functions, `TOP` versus `LIMIT`, alias use in `GROUP BY`, and division by zero. The T-SQL shown has not been executed.
