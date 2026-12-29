# Regional Sales with Row-Level Security: What Fell, Where, and Who to Call

One Power BI report on Iowa liquor sales, for nine regions. An executive sees the whole state, a regional manager sees only their own region, and both can see what changed, where, and which stores to call first.

A Power BI, DAX, SQL and Python project by **Mayowa Oluyole**, built on 9,964,777 real order lines worth $1.69 billion.

The report has a dark mode and a light mode, with the same pages, figures and security. The pictures here show both.

![Time Analyses page in dark mode](images/time_analyses.png)

*Time Analyses (dark mode)*

## Question

A sales director runs nine regions. Each manager should see their own numbers and nobody else's. **What fell in 2026, where, and which stores should each manager call first?**

## Short answer

**Sales fell 1.8%, but that small fall hides a much larger one.** All figures compare January to November 2026 with the same months of 2025.

- Net sales were **$376.41 M**, down $6.76 M.
- Existing stores that bought less took away **$24.46 M**, and those that bought more gave back $14.79 M, a net fall of $9.66 M. Another 119 stores with no purchases in the same months of 2025 added $6.44 M, while 89 that stopped buying took away $3.54 M. Together that makes the $6.76 M fall. Figures are rounded.
- **Fewer bottles made about half of the fall** (50.8%). Lower prices made 22.9%, and a cheaper product mix made the rest.
- **122 stores made 49.2% of the losses** among falling stores. They are the call list.
- **East Central is the only region that grew**: +1.0%, against −1.8% for the state.

## What I would do with this

1. **Call the 122 stores first.** Six of them lost $1.86 M between them, and the report names them. Winning back half of what the 122 lost would add $6.01 M, or 1.6% of net sales. That is a what-if, not a forecast.
2. **Find out what East Central did differently** before copying it. The data shows that it grew, not why.
3. **Do not read a higher store count as growth.** 2,189 stores bought, up 1.4%, but sales per store fell 3.1%.

![Growth Drivers page in light mode](images/growth_drivers_light.png)

*Growth Drivers (light mode)*

## The security

![Time Analyses page as the East Central manager sees it, in dark mode](images/manager_view.png)

*Time Analyses as the East Central manager sees it (dark mode)*

This is the same page as the one at the top, opened as the East Central manager. The other eight regions are gone from the buttons, the charts and the totals.

| Signed in as | Sees | Net sales, January to November 2026 |
| --- | --- | --- |
| executive@example.com | All nine regions | $376.41 M |
| manager.eastcentral@example.com | East Central | $99.88 M |
| manager.northeast@example.com | Northeast | $40.35 M |

- **One role for everyone.** A `User access` table lists who sees which region, so adding a manager means adding a row, not a role.
- **A fair comparison without a leak.** A manager can compare their region with the state, because the state total sits in a separate monthly table with no regional figures.
- **Tested as East Central** in Power BI Desktop with *View as*, on the light and the dark report. The figures matched a separate calculation from the data.

The emails are demo accounts. How the rules work, and what they do not cover, is in [docs/row_level_security.md](docs/row_level_security.md).

## The pages

| Page | Question it answers |
| --- | --- |
| Time Analyses | How are we doing against last year, and when do sales happen? |
| Detail Dashboard | Which products, stores, regions and origins make the sales? |
| Growth Drivers | What made up the change in sales, which stores should we call first, and what is it worth? |

![Detail Dashboard page in light mode](images/detail_dashboard_light.png)

*Detail Dashboard (light mode)*

## Data

The [Iowa Liquor Sales](https://data.iowa.gov/catalog/dataset/1051) dataset from the Iowa Department of Revenue records what stores bought from the state, which is the wholesaler. I used January 2023 to November 2026.

| Table | Rows | What it holds |
| --- | --- | --- |
| Sales | 9,964,777 | Date, store, county, product, bottles and value |
| Store | 2,407 | Shops, after joining licences |
| Product | 8,696 | Product, category and supplier |
| County and Region | 99 and 9 | Counties grouped into the nine USDA districts |

These problems would have changed the answer:

- **Licence changes looked like lost stores.** A shop that changes owner gets a new store number. I joined 2,629 numbers into 2,407 shops using the address, the town and the gap between orders.
- **Four shops moved county on paper** after a new licence, though the address did not change. I put them back.
- **Invoice numbers changed meaning in September 2025.** An order is therefore counted as one store buying on one day.
- **Costs are empty before July 2025**, so the report does not show profit.

## How I did it

1. **Cleaned the data** in Python and DuckDB (SQL), and joined the store licences.
2. **Built a star schema** in Power BI, with 95 DAX measures and one security role.
3. **Split the change in sales** into bottles, price and product mix, so the three add up to the full change.
4. **Compared stores with themselves**, so stores that started or stopped buying do not hide what the others did.
5. **Drew the charts in Deneb** (Vega). Every number is live and follows the buttons.
6. **Checked the results** outside Power BI. `verify_results.py` recalculates 24 published figures.

**How the split works.** Bottles: the change in bottles at last year's average price. Price: the same products at their new price. Product mix: the rest, from dearer or cheaper products and products that are new or gone.

## Limits

- **These are wholesale purchases by stores**, not what shoppers bought.
- **The report says what changed, not why.** It cannot see competitors, promotions or closures.
- **2026 stops in November.** It is compared with the same months of 2025.
- **Cents are missing** from November 2025 to January 2026, which makes those months about 0.3% too low.
- **The world map uses only stated origins.** Category names such as Canadian Whiskies give the country. The other 37% of 2026 sales is left off the map.
- **Security was tested in Power BI Desktop**, not in a published workspace.

## Tools

| Tool | What it did |
| --- | --- |
| Python and DuckDB (SQL) | Cleaned the data, joined the licences and checked the results |
| Power BI, DAX and Power Query | Data model, measures, security and report |
| Deneb (Vega) | Custom charts, including the map and the bridge |

## Open it

1. Download this repository and extract it to `C:\iowa-regional-sales-rls`.
2. Open `powerbi/Regional Sales RLS Dark.pbip` in an up-to-date Power BI Desktop. (`Regional Sales RLS.pbip` is the light mode of the same report.) If it asks about **Deneb**, allow it. It is a free, certified visual.
3. Select **Home > Refresh**. The data is in the repository, so no password is needed.
4. If you used another folder, go to **Home > Transform data > Edit parameters** and set `DataFolder` to your `powerbi\data\` folder, ending in a backslash.

To test the security, select **Modeling > View as**, tick **Regional manager** and **Other user**, and enter one of the emails above.

To check the figures without Power BI:

```
pip install duckdb
python verify_results.py
```

## What is in here

| Folder | Contents |
| --- | --- |
| `powerbi/` | Light and dark reports, and the data model, as text files |
| `powerbi/data/` | The finished tables the model loads |
| `powerbi/tools/` | Python that cleans the data and builds the model and report |
| `docs/` | [Security](docs/row_level_security.md), [measures](docs/measures.md) and [data preparation](docs/data.md) |
| `images/` | Pictures of the pages, taken in Power BI Desktop |

## Sources and credits

- **Sales:** [Iowa Liquor Sales](https://data.iowa.gov/catalog/dataset/1051), Iowa Department of Revenue, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Changed as described above. The department does not endorse this project.
- **Regions:** the nine USDA agricultural districts of Iowa.
- **World map:** Natural Earth.
- **Icons:** [Lucide](https://lucide.dev), ISC licence.
