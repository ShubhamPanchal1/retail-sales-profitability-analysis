// Power Query (M) parameter: DataFolder
// Home > Manage Parameters > New Parameter. Name: DataFolder, Type: Text, Current value: the folder that holds the
// seven CSV files (for example C:\Projects\retail-sales-profitability-analysis\powerbi\data\ , WITH the final backslash).
// Every query below builds its file path from this one value, so moving the project means changing one setting.
"C:\Projects\retail-sales-profitability-analysis\powerbi\data\" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]
