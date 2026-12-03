// Power Query (M) query: fact_sales
// Home > Transform data > New Source > Blank Query > Advanced Editor, paste, then rename the query to "fact_sales".
// Not executed in the build environment (no Power BI Desktop there); the CSV it reads was integrity-checked
// by src/build_powerbi_model.py. If a column type fails to convert, the column list below is the first thing to check.
// Fact table: one row per order line (10,194 rows). Keys on the left, measures (numbers you add up) on the right.
let
    // Step 1: read the file. Delimiter "," and UTF-8 (65001); QuoteStyle.Csv keeps commas inside quoted text
    // (product names contain commas) from splitting a value into two columns.
    Source = Csv.Document(File.Contents(DataFolder & "fact_sales.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    // Step 2: the first row holds the column names.
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    // Step 3: set every column type explicitly. Power BI would otherwise guess from the first rows, and a wrong
    // guess (for example a customer ID read as a number) silently breaks relationships. "en-US" fixes the decimal point.
    Typed = Table.TransformColumnTypes(Promoted, {
            {"row_id", Int64.Type},
            {"order_id", type text},
            {"order_date", type date},
            {"customer_id", type text},
            {"product_key", type text},
            {"geography_key", Int64.Type},
            {"discount_band_key", Int64.Type},
            {"sales", type number},
            {"quantity", Int64.Type},
            {"discount", type number},
            {"profit", type number},
            {"sales_before_discount", type number},
            {"discount_amount", type number},
            {"is_loss_making", Int64.Type},
            {"is_future_dated_order", Int64.Type}
        }, "en-US")
in
    Typed
