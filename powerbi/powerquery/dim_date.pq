// Power Query (M) query: dim_date
// Home > Transform data > New Source > Blank Query > Advanced Editor, paste, then rename the query to "dim_date".
// Not executed in the build environment (no Power BI Desktop there); the CSV it reads was integrity-checked
// by src/build_powerbi_model.py. If a column type fails to convert, the column list below is the first thing to check.
// Calendar (1,461 days, 2023-01-01 to 2026-12-31, no gaps). Mark as date table on the date column.
let
    // Step 1: read the file. Delimiter "," and UTF-8 (65001); QuoteStyle.Csv keeps commas inside quoted text
    // (product names contain commas) from splitting a value into two columns.
    Source = Csv.Document(File.Contents(DataFolder & "dim_date.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    // Step 2: the first row holds the column names.
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    // Step 3: set every column type explicitly. Power BI would otherwise guess from the first rows, and a wrong
    // guess (for example a customer ID read as a number) silently breaks relationships. "en-US" fixes the decimal point.
    Typed = Table.TransformColumnTypes(Promoted, {
            {"date", type date},
            {"year", Int64.Type},
            {"quarter_number", Int64.Type},
            {"quarter", type text},
            {"year_quarter", type text},
            {"month_number", Int64.Type},
            {"month_name", type text},
            {"month_short", type text},
            {"year_month", type text},
            {"year_month_sort", Int64.Type},
            {"week_of_year", Int64.Type},
            {"day_of_week_number", Int64.Type},
            {"day_of_week", type text},
            {"is_after_audit_date", Int64.Type}
        }, "en-US")
in
    Typed
