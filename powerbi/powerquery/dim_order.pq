// Power Query (M) query: dim_order
// Home > Transform data > New Source > Blank Query > Advanced Editor, paste, then rename the query to "dim_order".
// Not executed in the build environment (no Power BI Desktop there); the CSV it reads was integrity-checked
// by src/build_powerbi_model.py. If a column type fails to convert, the column list below is the first thing to check.
// Order-level attributes (5,111 rows): ship mode, days to ship, and whether the order was returned.
let
    // Step 1: read the file. Delimiter "," and UTF-8 (65001); QuoteStyle.Csv keeps commas inside quoted text
    // (product names contain commas) from splitting a value into two columns.
    Source = Csv.Document(File.Contents(DataFolder & "dim_order.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    // Step 2: the first row holds the column names.
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    // Step 3: set every column type explicitly. Power BI would otherwise guess from the first rows, and a wrong
    // guess (for example a customer ID read as a number) silently breaks relationships. "en-US" fixes the decimal point.
    Typed = Table.TransformColumnTypes(Promoted, {
            {"order_id", type text},
            {"ship_date", type date},
            {"ship_mode", type text},
            {"ship_lag_days", Int64.Type},
            {"is_returned", Int64.Type},
            {"is_future_dated_order", Int64.Type}
        }, "en-US")
in
    Typed
