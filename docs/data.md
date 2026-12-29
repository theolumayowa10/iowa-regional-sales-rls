# Data preparation

The finished tables are in `powerbi/data/`, so none of this is needed to open the report.

| Step | Script in `powerbi/tools/` | What it does |
| --- | --- | --- |
| 1 | `build_tables.py` | Reads the source, keeps January 2023 to November 2026, fills missing counties and writes the first tables |
| 2 | `link_store_sites.py` | Finds store numbers that are the same shop and writes `store_sites.csv` |
| 3 | `prepare_powerbi_tables.py` | Applies the shop links, tidies names and writes the tables the model loads |
| 4 | `build_model.py` | Writes the data model |
| 5 | `make_dark_report.py` | Writes the dark report |
| 6 | `make_light_report.py` | Writes the light report, in the same colours on a light page |

Steps 1 and 2 need the [source file](https://data.iowa.gov/catalog/dataset/1051), a download of about 7 GB, converted to Parquet first. It is too large to keep here.

Steps 5 and 6 both start from the shared layout in `layout.py`, `charts.py`, `build_backgrounds.py` and `build_report.py`. Do not run `build_report.py` directly, because it writes an older colour scheme. Steps 5 and 6 need Google Chrome and the Lucide icons as SVG files. **They overwrite the report folders**, including any change made by hand in Power BI.

## Rules

- **Same shop.** Two store numbers are joined when the address and town match, or the name and town, and the new number starts no more than 45 days before the old one stops and no more than 180 days after it.
- **County.** When a row has no county, the store's other rows give it. Four shops keep the county their address is in: they were filed under another county after a new licence.
- **Returns.** Negative rows are returns, and net sales include them.
- **Repeated rows.** 29 rows from September 2025 onward repeat another row on the same invoice exactly ($27,520). They are kept, because the source does not say whether they are errors.
- **Names.** Each store and product uses its most recent description.
- **Suppliers and chains.** Grouped by name. For example, every store with Hy-Vee in its name belongs to Hy-Vee.

## Totals to check against

| Total | Value |
| --- | --- |
| Order lines | 9,964,777 |
| Sales | $1,694,548,651.29 |
| Bottles | 120,439,867 |
