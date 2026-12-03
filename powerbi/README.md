# Power BI assets

| Path | What it is |
|---|---|
| `powerquery/` | M queries that load the seven model tables (parameter plus one query per table) |
| `dax/measures.dax` | All DAX measures, each with its format string and a plain-English explanation |
| `theme.json` | Colour and font theme (View > Themes > Browse for themes) |
| `diagrams/star_schema.svg` | The data model: one fact table, six dimensions, all relationships many-to-one |
| `data/` | Model CSV files, **generated and not committed** (row-level data from the raw file; licence unverified) |

Generate the data: `python src/build_powerbi_model.py` (after the database is built; see the project README). Then follow [`docs/11_powerbi_build_guide.md`](../docs/11_powerbi_build_guide.md).

The queries and measures have not been executed inside Power BI Desktop in this project. The values they must return are in [`reports/kpi_validation.md`](../reports/kpi_validation.md).
