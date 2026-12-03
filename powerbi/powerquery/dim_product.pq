// Power Query (M) query: dim_product
// Home > Transform data > New Source > Blank Query > Advanced Editor, paste, then rename the query to "dim_product".
// Not executed in the build environment (no Power BI Desktop there); the CSV it reads was integrity-checked
// by src/build_powerbi_model.py. If a column type fails to convert, the column list below is the first thing to check.
// Products (1,894 rows). product_key = product ID | product name, because 32 product IDs are shared by different products.
let
    // Step 1: read the file. Delimiter "," and UTF-8 (65001); QuoteStyle.Csv keeps commas inside quoted text
    // (product names contain commas) from splitting a value into two columns.
    Source = Csv.Document(File.Contents(DataFolder & "dim_product.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    // Step 2: the first row holds the column names.
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    // Step 3: set every column type explicitly. Power BI would otherwise guess from the first rows, and a wrong
    // guess (for example a customer ID read as a number) silently breaks relationships. "en-US" fixes the decimal point.
    Typed = Table.TransformColumnTypes(Promoted, {
            {"product_key", type text},
            {"product_id", type text},
            {"product_name", type text},
            {"category", type text},
            {"sub_category", type text},
            {"is_ambiguous_product_id", Int64.Type}
        }, "en-US")
in
    Typed
