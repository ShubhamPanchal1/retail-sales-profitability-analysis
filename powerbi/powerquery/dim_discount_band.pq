// Power Query (M) query: dim_discount_band
// Home > Transform data > New Source > Blank Query > Advanced Editor, paste, then rename the query to "dim_discount_band".
// Not executed in the build environment (no Power BI Desktop there); the CSV it reads was integrity-checked
// by src/build_powerbi_model.py. If a column type fails to convert, the column list below is the first thing to check.
// Four discount bands (4 rows). discount_band is sorted by discount_band_sort so the bands do not appear alphabetically.
let
    // Step 1: read the file. Delimiter "," and UTF-8 (65001); QuoteStyle.Csv keeps commas inside quoted text
    // (product names contain commas) from splitting a value into two columns.
    Source = Csv.Document(File.Contents(DataFolder & "dim_discount_band.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    // Step 2: the first row holds the column names.
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    // Step 3: set every column type explicitly. Power BI would otherwise guess from the first rows, and a wrong
    // guess (for example a customer ID read as a number) silently breaks relationships. "en-US" fixes the decimal point.
    Typed = Table.TransformColumnTypes(Promoted, {
            {"discount_band_key", Int64.Type},
            {"discount_band", type text},
            {"discount_band_label", type text},
            {"discount_band_sort", Int64.Type}
        }, "en-US")
in
    Typed
