# Stage 6c: Power BI Desktop build guide

This guide takes you from the generated CSV files to a five-page dashboard, one step at a time. Each measure and visual comes with the reason it exists. The wireframes in `dashboard/wireframes/` show the target layout. The numbers your dashboard must show are in `reports/kpi_validation.md` ("Expected values"); **check them at the marked checkpoints**, because that is how you know a formula is right.

> **Honest status.** The data, the relationships, the measures and the expected values are prepared and tested at the data level. The DAX and Power Query text has not been run inside Power BI Desktop in this project, and Power BI menus change between releases. If a button has moved, search the name in the Power BI ribbon search ("Tell me what you want to do"). If a measure disagrees with its expected value, believe the expected value and debug the measure.

**Time:** about 3 to 4 hours the first time. **Software:** Power BI Desktop (free, Windows). On a Mac, use a Windows PC or virtual machine; the Power BI web service cannot do the data-modelling steps in this guide.

## 0. Prepare the files

1. In the project folder, run the commands in `docs/10_powerbi_model.md`, section 7. You need the raw dataset in `data/raw/` (see `data/README.md`). This creates seven CSV files in `powerbi/data/`.
2. Open `reports/kpi_validation.md` and keep it open beside Power BI. It lists the values your cards and tables must show.

## 1. Create the report and apply the theme

1. Open Power BI Desktop and save a new file as `retail_sales_profitability.pbix`.
2. **View > Themes > Browse for themes** and choose `powerbi/theme.json`. This sets the colours (blue for the main series, red for losses, grey for neutral, amber and green for the category colours) used in every chart, so the dashboard looks consistent without per-visual formatting.
3. **View > Page view > Actual size**. Then on the page, open the **Format** pane (paint-roller icon) > **Canvas settings**: Type **Custom**, width **1280**, height **720**. All five pages use this size so the layout matches the wireframes.

## 2. Load the data with Power Query

1. **Home > Transform data** opens the Power Query Editor.
2. **Home > Manage Parameters > New Parameter.** Name `DataFolder`, Type Text, Current Value = the full path of `powerbi/data/` **ending in a backslash** (for example `C:\Projects\retail-sales-profitability-analysis\powerbi\data\`). Why a parameter: all seven queries read their file from this one value, so if you move the project you change one setting.
3. For each file in `powerbi/powerquery/` (not the `00_` file): **Home > New Source > Blank Query**, **Home > Advanced Editor**, delete everything, paste the file's text, **Done**, then rename the query (right-click in the query list > Rename) to the file name without `.pq`, for example `fact_sales`.
4. For each query, check the **Applied Steps** list on the right: Source, Promoted, Typed. Click the last step. Dates should show a calendar icon, whole numbers `123`, decimals `1.2`, text `ABC`.
5. **Home > Close & Apply.** Wait for the load. The Data pane (right) lists seven tables.

Row counts to verify (Table view, or a table visual with Count of the key): `fact_sales` 10,194; `dim_order` 5,111; `dim_customer` 804; `dim_product` 1,894; `dim_geography` 59; `dim_discount_band` 4; `dim_date` 1,461.

**What you just practised:** parameters, the M language's step-by-step query structure, explicit data types, and why a text ID must never be left to automatic type detection.

## 3. Build the model

1. Click the **Model view** icon (left rail). Power BI may auto-detect relationships. **Delete any it created** and make them yourself, so you know each one.
2. Drag the key column from the fact table onto the key column of the dimension, in this table's pairs (the full table is in `docs/10_powerbi_model.md`, section 3):

   | Drag from `fact_sales[...]` | Onto |
   |---|---|
   | `order_date` | `dim_date[date]` |
   | `customer_id` | `dim_customer[customer_id]` |
   | `product_key` | `dim_product[product_key]` |
   | `geography_key` | `dim_geography[geography_key]` |
   | `discount_band_key` | `dim_discount_band[discount_band_key]` |
   | `order_id` | `dim_order[order_id]` |

3. Double-click each line. Each must read **Many to one (*:1)**, **Cross filter direction: Single**, **Make this relationship active: checked**. If any says One to many or many-to-many, a key is not unique: stop and check the table.
4. **Arrange the diagram** like `powerbi/diagrams/star_schema.svg`: fact in the middle, dimensions around it. A star you can read is a star you can explain.
5. **Mark the date table.** Select `dim_date` in the Data pane, then **Table tools > Mark as date table**, choose the `date` column. Why: time-intelligence DAX (`SAMEPERIODLASTYEAR`, `TOTALYTD`) needs a complete, marked calendar to know what "a year earlier" means.
6. **Sort text columns correctly** (Data view, select the column, **Column tools > Sort by column**):
   - `dim_date[month_name]` sort by `month_number`; `dim_date[month_short]` by `month_number`
   - `dim_date[year_month]` by `year_month_sort`
   - `dim_date[day_of_week]` by `day_of_week_number`
   - `dim_discount_band[discount_band]` by `discount_band_sort`
   Without this, months appear April, August, December... and bands appear alphabetically.
7. **Hide columns nobody should drag into a visual.** Right-click > Hide in report view on: all key columns in the fact table (`row_id`, `order_id`, `customer_id`, `product_key`, `geography_key`, `discount_band_key`), the raw numeric columns you aggregate through measures (`sales`, `profit`, `quantity`, `discount`, `discount_amount`, `sales_before_discount`), and the sort-helper columns (`*_number`, `*_sort`). People should build visuals from measures, not from raw columns.
8. **Add the calculated column** `first_order_date` to `dim_customer`: Data view, select `dim_customer`, **Table tools > New column**, enter

   ```
   first_order_date = CALCULATE ( MIN ( fact_sales[order_date] ) )
   ```
   Format as Date. Why a column and not a measure: it must hold each customer's first purchase and must not move when a slicer changes. A column is computed once, at refresh.

**Checkpoint 1.** Model view shows six lines, all many-to-one, single direction, and the row counts in section 2 match.

## 4. Create the measures

1. In Report view: **Home > Enter data**, do not type anything, name the table `_Measures`, **Load**. This empty table is a folder for measures, so you can find them in one place. (The underscore sorts it to the top.)
2. Select `_Measures`, then **Home > New measure** (or **Table tools > New measure**). Paste one measure at a time from `powerbi/dax/measures.dax`, then set its **Format** (Measure tools ribbon) as written in the comment on its first line. Display folders are optional: select a measure, Properties pane > Display folder.
3. Build them in the order in the file; later measures use earlier ones. The table below says what each does so you can explain it to anyone who asks.

| Measure | Question it answers | The DAX idea to remember |
|---|---|---|
| Total Sales, Total Profit | How much, in whatever slice the visual shows? | `SUM` is re-evaluated in each cell's **filter context** |
| Profit Margin % | How much of each dollar is kept? | A ratio of totals with `DIVIDE`; never average a margin column |
| Total Orders, Total Customers | How many distinct orders, buyers? | `DISTINCTCOUNT`, because an order has several lines |
| Average Order Value | How big is a typical order? | Sales divided by **orders**, not by lines |
| Sales PY, Profit PY, Orders PY, AOV PY | What was this a year earlier? | `CALCULATE` + `SAMEPERIODLASTYEAR` changes the date filter |
| Sales YoY %, Profit YoY %, Orders YoY %, AOV YoY % | How fast is it growing? | (current - prior) / prior; blank in the first year |
| Margin Change (pts) | Did margin rise or fall, in points? | Subtracting two percentages gives points, not percent |
| Sales Running Total (YTD) | What is the cumulative total this year? | `TOTALYTD` resets each 1 January |
| New Customers | Who bought for the first time in this period? | Filters `dim_customer[first_order_date]` between the first and last selected date |
| Returning Customers | Who is not new? | Total minus New |
| Prior-Year Customers, Retained Customers, Customer Retention % | Do last year's customers come back? | `INTERSECT` of two customer lists (this period, same period last year) |
| Repeat Customers, Repeat Purchase Rate | Who has 2 or more orders? | `SUMX` over customers, `CALCULATE` turns each customer into a filter |
| Orders per Customer | How active is a customer? | Orders / customers |
| Returned Orders, Return Rate %, Sales in Returned Orders, Returned Sales Share % | How often are orders returned? | A filter through `dim_order[is_returned]` counts orders, not lines |
| List Price Sales, Discount Given, Average Discount % | How much was given away? | Value-weighted: discount dollars / list-price dollars |
| Discounted Lines %, Loss-Making Lines, Loss-Making Lines %, Losses (Loss-Making Lines) | How common and how costly are losses? | `CALCULATE` with a column filter |
| Sales % of Total, Profit % of Total | What share does this row hold? | `ALLSELECTED()` keeps slicers, removes the row's own filter |
| Margin vs Company (pts) | Above or below the overall margin? | Same `ALLSELECTED` idea, in points |
| Sub-Category Profit Rank | Where does it rank? | `RANKX` over `ALLSELECTED` sub-categories |
| Future-Dated Sales, Future-Dated Sales %, Data Note | How much rests on the synthetic dates? | A disclosure measure you show on the dashboard |

**Checkpoint 2 (the most important one).** Add a **Card** visual for each of these (then delete the cards, or move them to a scratch page). With no slicer chosen they must read:

| Card | Expected |
|---|---|
| Total Sales | 2,326,534 (full: 2,326,534.35) |
| Total Profit | 292,297 (292,296.81) |
| Profit Margin % | 12.6% (12.56%) |
| Total Orders | 5,111 |
| Total Customers | 804 |
| Average Order Value | $455.20 |
| Return Rate % | 5.8% (5.79%) |
| Average Discount % | 19.7% |

Now add a **Table** visual: `dim_date[year]` on rows with Total Sales, Total Profit, Profit Margin %, Total Orders, Total Customers, Sales YoY %, Profit YoY %, AOV YoY %, Margin Change (pts), New Customers, Customer Retention %. Compare it with the "By year" table in `reports/kpi_validation.md`. Every number must match (YoY and retention are blank in 2023, which is correct). **If one does not match, stop and fix it before building any page.** A beautiful dashboard on a wrong number is worse than no dashboard.

## 5. Build the pages

General method for every visual: click an empty spot, choose the visual type in the **Visualizations** pane, drag fields into the field wells (Axis, Values, Legend...), then set title, size and position in the **Format** pane. Keep a 20-pixel margin between visuals and align them (select several, **Format > Align**). The theme supplies colours and fonts.

Use the same header on every page: a dark rectangle across the top (colour `#22303c`) with the page title in white; below it, page-navigation buttons (**Insert > Buttons > Navigator > Page navigator**) and slicers. The wireframes show positions.

**Slicers.** Insert a **Slicer** for `dim_date[year]`, `dim_geography[region]`, `dim_product[category]` or `dim_customer[segment]` as the wireframe shows. Format > Slicer settings > Style: **Dropdown** keeps the header slim. To make a slicer apply on every page: **View > Sync slicers**, tick the pages where it should appear and apply.

### Page 1: Executive Overview

Question: *how is the business doing, and is it getting better?*

| Visual | Fields | Why this visual |
|---|---|---|
| 6 cards: Total Sales, Total Profit, Profit Margin %, Total Orders, Total Customers, Average Order Value | one measure each. Under each, add its growth measure as a reference label or a second small card: Sales YoY %, Profit YoY %, Margin Change (pts), Orders YoY %, Customer Retention %, AOV YoY % | Executives read headline numbers first; the growth beside each tells them the direction |
| **Line chart** "Sales by month, this year vs prior year" | Axis `dim_date[month_short]`; Values `Total Sales`, `Sales PY` | Two lines on the same months show seasonality and growth together |
| **Line and clustered column chart** "Profit and margin by year" | Shared axis `dim_date[year]`; Column values `Total Profit`; Line values `Profit Margin %` | Dollars (columns) and rate (line) on two axes answer "is growth profitable?" |
| **Bar chart** "Profit by category" | Axis `dim_product[category]`; Values `Total Profit` | Three bars; shows Furniture earns little despite similar sales |
| **Card or text box** "Data note" | `Data Note` | Always visible, so a reader never mistakes the synthetic 2026 for a real year |

**This page needs the Year slicer set to a single year** (slicer settings: turn on **Single select**, turn off **Select all**). Year-over-year measures compare a period with the one a year earlier, so they are only meaningful for one chosen year. Start with 2025.

**Checkpoint 3.** With Year = 2025: Total Sales 613,934, Profit 82,665, Margin 13.5%, Orders 1,340, Customers 653, Sales YoY +29.8%, Profit YoY +33.3%, AOV YoY +2.0%, Margin Change +0.35 pts, Retention 79.5%.

### Page 2: Sales and Profitability

Question: *where do sales turn into profit, and where do they not?*

| Visual | Fields | Why |
|---|---|---|
| **Matrix** | Rows `dim_product[category]` then `dim_product[sub_category]` (use the drill-down arrow); Values `Total Sales`, `Total Profit`, `Profit Margin %`, `Sales YoY %`. Add **Conditional formatting > Background colour** on `Profit Margin %` (diverging: red low, white at 0, blue high) | A matrix can drill from 3 categories into 17 sub-categories without a second visual |
| **Bar chart** "Profit by sub-category" | Axis `dim_product[sub_category]`; Values `Total Profit`; sort descending by Total Profit; Format > Bars > Colors > **fx** > rules: negative values red | Ranking makes the three loss-makers (Tables, Bookcases, Supplies) obvious |
| **Line and clustered column chart** | Axis `dim_date[year_month]`; Columns `Total Profit`; Line `Profit Margin %` | Shows whether profit and margin are stable through the year |
| **Scatter chart** "Sales vs margin" | X `Total Sales`; Y `Profit Margin %`; Values `dim_product[sub_category]`; Legend `dim_product[category]` | Reveals large-but-thin-margin sub-categories (the Furniture ones) |

**Checkpoint 4.** In the matrix with no filters: Furniture margin 2.6%, Technology 17.4%, Office Supplies 17.2%; Tables profit -17,753.

### Page 3: Product and Discount Analysis

Question: *how much margin do discounts cost, and which products lose money?*

| Visual | Fields | Why |
|---|---|---|
| 4 cards | Average Discount % (subtitle Discounted Lines %), Losses (Loss-Making Lines) (subtitle Loss-Making Lines %), Discount Given, Profit Margin % | The scale of the discount issue in four numbers |
| **Clustered column chart** "Margin by discount band" | Axis `dim_discount_band[discount_band]`; Values `Profit Margin %`; colour negatives red | Shows exactly where margin crosses zero (between the 1-20% and 21-40% bands) |
| **Clustered bar chart** | Axis `dim_discount_band[discount_band]`; Values `Sales % of Total`, `Loss-Making Lines %` | Compares how much of sales sits in each band with how many lines in it lose money |
| **Scatter chart** | X `Average Discount %`; Y `Profit Margin %`; Values `dim_product[sub_category]` | Which sub-categories are over-discounted for their margin |
| **Table** "Ten least profitable products" | Rows `dim_product[product_key]`; Values `Order Lines`, `Total Sales`, `Total Profit`, `Profit Margin %`, `Average Discount %`. In the Filters pane: on `product_key`, **Top N**, Bottom 10, By value `Total Profit`; and a visual filter `Order Lines` is at least 5 | Names the individual products to reprice or drop |

**Checkpoint 5.** Margin by band: No discount 29.6%, 1-20% 11.9%, 21-40% -15.3%, Over 40% -77.4%. Loss-making lines %: 0.0, 13.8, 90.3, 100.0.

*What this page can and cannot say.* It shows where money is lost. Stage 5 showed that most of the discount-margin link is arithmetic (cost stays a near-fixed share of list price), so the page does not claim that cutting discounts would raise profit. Add a text box saying so.

### Page 4: Customer Analytics

Question: *who buys, do they come back, and who is worth most?*

| Visual | Fields | Why |
|---|---|---|
| 5 cards | Total Customers (subtitle Orders per Customer), New Customers, Returning Customers, Customer Retention %, Return Rate % | Customer health at a glance |
| **Stacked column chart** | Axis `dim_date[year]`; Values `New Customers`, `Returning Customers` | Shows how the mix of new and returning changes; in 2023 every customer is "new" because the data starts there |
| **Line chart** | Axis `dim_date[year]`; Values `Customer Retention %` | One line, one question: do customers stay? |
| **Table** "Segment summary" | Rows `dim_customer[segment]`; Values `Total Customers`, `Total Sales`, `Average Order Value`, `Profit Margin %` | Compares the three segments |
| **Bar chart** "Top 10 customers by profit" | Axis `dim_customer[customer_name]`; Values `Total Profit`; Top N filter, Top 10 by `Total Profit` | Shows how concentrated profit is in a few customers |

**Checkpoint 6.** Retention: 2024 73.7%, 2025 79.5%, 2026 87.7%. New customers: 605, 131, 57, 11. Segment Consumer: 416 customers, sales 1,170,660, margin 11.6%.

*Interpretation limit.* Repeat purchase rate (98.5%) is in `measures.dax` but is not shown as a headline, because almost every customer places 2 or more orders and the figure does not separate customers. Retention by year is the informative measure. The customer pool is fixed at 804, so "few new customers after 2023" is a property of the data, not a business finding.

### Page 5: Regional Performance

Question: *which regions and states make or lose money?*

| Visual | Fields | Why |
|---|---|---|
| **Bar chart** "Margin by region" | Axis `dim_geography[region]`; Values `Profit Margin %`; Tooltips `Total Sales`, `Total Profit` | The one-glance ranking of regions |
| **Table** "Region scorecard" | Rows `dim_geography[region]`, `regional_manager`; Values `Total Sales`, `Total Profit`, `Profit Margin %`, `Average Discount %`, `Return Rate %`, `Sales % of Total`. Format > Cell elements > **Data bars** on Average Discount % and Return Rate % | Puts the discount and return context beside margin, in one visual instead of three charts |
| **Map** (filled map or bubble map) | Location `dim_geography[state_province]`; Bubble size or colour `Total Profit` (diverging colour) | Shows where the losing states are |
| **Table** "State and province detail" | Rows `state_province`, `region`; Values `Total Sales`, `Total Profit`, `Profit Margin %`, `Return Rate %`; conditional formatting on `Total Profit`; sort ascending by `Total Profit` | The map shows the pattern; this table gives the exact numbers |

If the map shows nothing or asks for permission, your organisation may block map services. Replace it with a bar chart of `Total Profit` by `state_province`, sorted ascending, top 12.

**Checkpoint 7.** Region margins West 15.0%, East 13.7%, South 11.9%, Central 7.9%. Return rates West 11.6%, Central 3.3%, East 3.0%, South 2.9%. Twelve states or provinces have negative profit; Texas is the largest at -25,729.

*Interpretation limit.* The West's return rate is about four times the others', which is worth investigating, but the data cannot say why. Regional margin differences are not statistically distinguishable after multiple-comparison adjustment (Stage 5), so they are observations, not conclusions.

## 6. Polish (the difference between a draft and a portfolio piece)

- **One idea per visual.** Every visual has a title that states its question (as in the tables above), not just its fields.
- **Same colours, same meaning.** Red means a loss or negative growth; blue is the main series; grey is context. The theme enforces this.
- **Number formats.** Currency without decimals on cards; one decimal on percentages; points labelled "pts".
- **Remove visuals that do not answer a question.** If two visuals say the same thing, keep one. The pages above avoid repeating the same chart type with only the field changed.
- **Tooltips.** Add `Total Sales`, `Total Profit` and `Profit Margin %` to the Tooltips well of the main charts so a reader can hover for detail.
- **Edit interactions.** Select a visual, **Format > Edit interactions**, and turn off cross-filtering where it confuses (for example, a Top-10 table should not be filtered by clicking a bar elsewhere).
- **Alt text.** Format > General > Alt text, one line each, for accessibility.
- **Disclosure.** Keep the Data Note on page 1, and a one-line note under the discount charts about the arithmetic.

## 7. Check the whole dashboard

Tick each item before you call it finished.

- [ ] Checkpoints 1 to 7 matched.
- [ ] Every card with no filter matches the headline table in `reports/kpi_validation.md`.
- [ ] With no slicer, the Data Note shows 3.9% of sales dated after 29 Nov 2026; with Year = 2026 it shows 12.3%.
- [ ] Select Region = West and confirm Total Orders equals 1,635 and Return Rate % is 11.6%.
- [ ] Clear all slicers; totals return to the headline values.
- [ ] Months appear January to December, discount bands in order.
- [ ] No visual shows an error triangle; hover any blank to confirm it is expected (YoY in 2023).

## 8. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| All YoY measures blank | `dim_date` not marked as a date table, or `fact_sales[order_date]` not related to `dim_date[date]` | Section 3, steps 2 and 5 |
| Months in alphabetical order | Sort by column not set | Section 3, step 6 |
| Total Orders much larger than 5,111 | Counting rows, not distinct IDs | Use `DISTINCTCOUNT ( fact_sales[order_id] )` |
| Return Rate % is 0 or wrong | `dim_order` relationship missing or inverted | Check relationship direction in the table in section 3 |
| New Customers shows 804 everywhere | `first_order_date` not created, or created as a measure | Section 3, step 8 (calculated column on `dim_customer`) |
| Retention at month level looks odd | The measure compares with the same month last year | Use it at year level only |
| Card shows "(Blank)" | The filter combination has no rows | Expected; check slicers |
| Query fails with "column not found" | Header typo or wrong file in `DataFolder` | Open Power Query, check Source step |

## 9. Publishing and sharing: please read

- **Do not publish the report to the web and do not commit the `.pbix` or the CSV files.** The report contains row-level data from the Tableau Sample Superstore, and its redistribution terms have not been verified (see `data/README.md`). Publishing it or sharing the `.pbix` could redistribute the data.
- For your portfolio, export **screenshots** or **File > Export > PDF** of the five pages and put those in the repository (Stage 7). Aggregate numbers shown in screenshots are the same ones already published in the project's reports.
- If you later confirm the licence allows it, revisit this.

## 10. Skills you will have practised

Power Query (parameters, typed loads), star-schema design, relationships and cardinality, date tables, calculated columns, measures and filter context, time intelligence, `CALCULATE`, `INTERSECT`, `SUMX`, `RANKX`, `ALLSELECTED`, conditional formatting, Top N filters, slicer syncing, interaction control, dashboard layout and storytelling, and validating a dashboard against an independent source.
