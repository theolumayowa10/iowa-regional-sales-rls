"""Write the Power BI semantic model (TMDL)."""
import os, uuid, json, shutil
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAME = 'Regional Sales RLS'
OUT = f'{ROOT}/Regional Sales.SemanticModel'
tag = lambda *a: str(uuid.uuid5(uuid.UUID('6f0c1f4e-3f0b-4d53-9a52-2f2c5b7a9e10'), '|'.join(a)))
q = lambda n: n if n.replace('_', '').isalnum() and not n[0].isdigit() else f"'{n}'"
shutil.rmtree(OUT, ignore_errors=True); os.makedirs(f'{OUT}/definition/tables'); os.makedirs(f'{OUT}/definition/roles')
def write(p, s):
    with open(f'{OUT}/{p}', 'w', encoding='utf-8', newline='\n') as f: f.write(s.rstrip('\n') + '\n')
ind = lambda s, n: '\n'.join('\t' * n + l if l.strip() else '' for l in s.strip('\n').split('\n'))

def table(name, desc, cols, m, hidden=False, cat=None, measures='', extra=''):
    o = f'/// {desc}\ntable {q(name)}\n'
    if hidden: o += '\tisHidden\n'
    if cat: o += f'\tdataCategory: {cat}\n'
    o += f'\tlineageTag: {tag(name)}\n\n' + measures
    for col in cols:
        n, t, src = col[:3]; f = col[3] if len(col) > 3 else {}
        if f.get('desc'): o += f"\t/// {f['desc']}\n"
        o += f'\tcolumn {q(n)}\n\t\tdataType: {t}\n'
        if f.get('hide'): o += '\t\tisHidden\n'
        if f.get('key'): o += '\t\tisKey\n'
        if f.get('fmt'): o += f"\t\tformatString: {f['fmt']}\n"
        if f.get('geo'): o += f"\t\tdataCategory: {f['geo']}\n"
        o += f'\t\tlineageTag: {tag(name, n)}\n\t\tsummarizeBy: none\n\t\tsourceColumn: {src}\n'
        if f.get('sort'): o += f"\t\tsortByColumn: {q(f['sort'])}\n"
        o += '\n\t\tannotation SummarizationSetBy = User\n'
        if t == 'dateTime': o += '\n\t\tannotation UnderlyingDateTimeDataType = Date\n'
        o += '\n'
    o += extra
    o += f'\tpartition {q(name)} = m\n\t\tmode: import\n\t\tsource =\n{ind(m, 4)}\n\n\tannotation PBI_ResultType = Table\n'
    write(f'definition/tables/{name}.tmdl', o)

TY = {'int64': 'Int64.Type', 'string': 'type text', 'dateTime': 'type date', 'decimal': 'Currency.Type', 'double': 'type number', 'boolean': 'type logical'}
def parquet(file, cols):
    sel = ', '.join(f'"{c[2]}"' for c in cols); ty = ', '.join('{"%s", %s}' % (c[2], TY[c[1]]) for c in cols)
    return f'let\n    Source = Parquet.Document(File.Contents(DataFolder & "{file}")),\n    Columns = Table.SelectColumns(Source, {{{sel}}}),\n    Typed = Table.TransformColumnTypes(Columns, {{{ty}}})\nin\n    Typed'
H = {'hide': 1}

cols = [('Date', 'dateTime', 'Date', H), ('StoreKey', 'int64', 'StoreKey', H), ('CountyKey', 'int64', 'CountyKey', H), ('ProductKey', 'int64', 'ProductKey', H), ('Bottles', 'int64', 'Bottles', H), ('SalesValue', 'decimal', 'SalesValue', H)]
sel = ', '.join(f'"{c[2]}"' for c in cols); ty = ', '.join('{"%s", %s}' % (c[2], TY[c[1]]) for c in cols)
table('Sales', 'One row per product line on a store order. State wholesale sales to licensed stores, returns included as negatives.', cols, f'''let
    Files = {{"sales_2023.parquet", "sales_2024.parquet", "sales_2025.parquet", "sales_2026.parquet"}},
    Load = (FileName as text) as table => Parquet.Document(File.Contents(DataFolder & FileName)),
    Source = Table.Combine(List.Transform(Files, Load)),
    Columns = Table.SelectColumns(Source, {{{sel}}}),
    Typed = Table.TransformColumnTypes(Columns, {{{ty}}})
in
    Typed''')
cols = [('Date', 'dateTime', 'Date', {'key': 1, 'fmt': 'd mmm yyyy'}), ('Year', 'int64', 'Year', {'fmt': '0'}), ('Quarter', 'int64', 'Quarter', {'fmt': '0'}), ('Month number', 'int64', 'MonthNumber', {'hide': 1}),
        ('Month', 'string', 'Month', {'sort': 'Month number'}), ('Weekday number', 'int64', 'WeekdayNumber', {'hide': 1}), ('Weekday', 'string', 'Weekday', {'sort': 'Weekday number'}), ('Week', 'int64', 'Week', {'fmt': '0', 'desc': 'Seven-day blocks counted from 1 January, so every week holds each weekday once and years line up.'})]
table('Date', 'Calendar, 2023 to 2026. Marked as the date table.', cols, '''let
    Source = Parquet.Document(File.Contents(DataFolder & "date.parquet")),
    Columns = Table.SelectColumns(Source, {"Date", "Year", "MonthNumber", "Month"}),
    Dates = Table.TransformColumnTypes(Columns, {{"Date", type date}, {"Year", Int64.Type}, {"MonthNumber", Int64.Type}, {"Month", type text}}),
    Quarter = Table.AddColumn(Dates, "Quarter", each Date.QuarterOfYear([Date]), Int64.Type),
    WeekdayNumber = Table.AddColumn(Quarter, "WeekdayNumber", each Date.DayOfWeek([Date], Day.Monday) + 1, Int64.Type),
    Weekday = Table.AddColumn(WeekdayNumber, "Weekday", each Date.ToText([Date], [Format = "ddd", Culture = "en-US"]), type text),
    Week = Table.AddColumn(Weekday, "Week", each Number.IntegerDivide(Date.DayOfYear([Date]) - 1, 7) + 1, Int64.Type)
in
    Week''', cat='Time')
cols = [('RegionKey', 'int64', 'RegionKey', {'hide': 1, 'key': 1}), ('Region', 'string', 'Region')]
table('Region', 'Nine sales regions, based on the USDA crop reporting districts of Iowa. Row-level security is applied here.', cols, parquet('region.parquet', cols))
cols = [('CountyKey', 'int64', 'CountyKey', {'hide': 1, 'key': 1}), ('County', 'string', 'County'), ('RegionKey', 'int64', 'RegionKey', H)]
table('County', 'The 99 counties of Iowa, each in one region.', cols, parquet('county.parquet', cols))
cols = [('StoreKey', 'int64', 'StoreKey', {'hide': 1, 'key': 1}), ('Store number', 'string', 'StoreNumber'), ('Store', 'string', 'Store', {'desc': 'Name and town, unique for each store.'}), ('City', 'string', 'City'),
        ('Account', 'string', 'Chain', {'desc': 'Retail chain, read from the store name.'}), ('Licences', 'int64', 'Licences', {'fmt': '0', 'desc': 'Store numbers this shop has used since 2023. A shop that changed owner or licence stays one store.'}), ('CountyKey', 'int64', 'CountyKey', H), ('RegionKey', 'int64', 'RegionKey', {'hide': 1, 'desc': "The store's region. Used by row-level security so store names from other regions are hidden too."})]
table('Store', 'Shops that buy from the state. Licences at the same address that follow each other are joined, so a change of owner is not a lost store.', cols, parquet('store.parquet', cols))
cols = [('ProductKey', 'int64', 'ProductKey', {'hide': 1, 'key': 1}), ('Item number', 'string', 'ItemNumber'), ('Product', 'string', 'Product'), ('Subcategory', 'string', 'Subcategory'), ('CategoryGroup', 'string', 'CategoryGroup', H), ('Supplier', 'string', 'Supplier'), ('Bottle size (ml)', 'double', 'BottleMl', {'fmt': '0'})]
cols.append(('Origin', 'string', 'Origin', {'desc': 'Country the category name states, such as Canadian Whiskies or Scotch. Tequila and mezcal are from Mexico; bourbon and Tennessee whiskey from the United States. Not stated for the rest, such as rum and imported vodka.'}))
base = parquet('product.parquet', cols[:-1])
table('Product', 'Products sold, with supplier, category and stated origin.', cols, base[:base.rindex('\nin\n')] + ''',
    Origins = Table.AddColumn(Typed, "Origin", each
        if Text.StartsWith([Subcategory], "American") or Text.Contains([Subcategory], "Bourbon") or [Subcategory] = "Tennessee Whiskies" then "United States"
        else if [Subcategory] = "Canadian Whiskies" then "Canada"
        else if Text.Contains([Subcategory], "Tequila") or [Subcategory] = "Mezcal" then "Mexico"
        else if [Subcategory] = "Irish Whiskies" then "Ireland"
        else if Text.Contains([Subcategory], "Scotch") then "Scotland"
        else "Not stated", type text)
in
    Origins''')
cols = [('CategoryGroup', 'string', 'CategoryGroup', {'hide': 1, 'key': 1}), ('Category', 'string', 'Category')]
table('Category', 'Twelve product categories. ', cols, parquet('category.parquet', cols))
cols = [('Month start', 'dateTime', 'MonthStart', H), ('StateSalesValue', 'decimal', 'StateSalesValue', H)]
table('State benchmark', 'State net sales by month. Not filtered by security, so a manager can compare a region with the state without seeing any other region.', cols, parquet('state_benchmark.parquet', cols), hidden=True)
cols = [('UserEmail', 'string', 'UserEmail'), ('RegionKey', 'int64', 'RegionKey')]
table('User access', 'Who may see which region. Read by the security role. Demo accounts.', cols, '''let
    Source = Csv.Document(File.Contents(DataFolder & "user_access.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Headers, {{"UserEmail", type text}, {"RegionKey", Int64.Type}})
in
    Typed''', hidden=True)
cols = [('Year', 'int64', 'Year', {'key': 1, 'fmt': '0'}), ('Months', 'int64', 'Months', {'hide': 1, 'desc': 'Months of that year in the data.'})]
table('Filter year', 'Buttons that choose the year. Not related to Date, so the year chart can keep every year in view.', cols, '''let
    Source = Table.FromList({2023..Date.Year(LastMonth)}, Splitter.SplitByNothing(), {"Year"}),
    Months = Table.AddColumn(Source, "Months", each if [Year] < Date.Year(LastMonth) then 12 else Date.Month(LastMonth), Int64.Type),
    Typed = Table.TransformColumnTypes(Months, {{"Year", Int64.Type}})
in
    Typed''')
cols = [('Month number', 'int64', 'MonthNumber', {'hide': 1, 'key': 1}), ('Month', 'string', 'Month', {'sort': 'Month number'})]
table('Filter month', 'Buttons that choose months. Not related to Date, so the month line can keep the whole year in view.', cols, '''let
    Source = Table.FromList({1..12}, Splitter.SplitByNothing(), {"MonthNumber"}),
    Named = Table.AddColumn(Source, "Month", each Date.ToText(#date(2024, [MonthNumber], 1), [Format = "MMM", Culture = "en-US"]), type text),
    Typed = Table.TransformColumnTypes(Named, {{"MonthNumber", Int64.Type}})
in
    Typed''')
cols = [('Metric key', 'int64', 'MetricKey', {'hide': 1, 'key': 1}), ('Metric', 'string', 'Metric', {'sort': 'Metric key'})]
table('Metric', 'The figure shown on the Time Analyses page.', cols, '#table(type table [MetricKey = Int64.Type, Metric = text], {{1, "Net sales"}, {2, "Bottles"}, {3, "Orders"}})')

# ---------------------------------------------------------------- measures
M = []
def ms(folder, name, dax, fmt=None, desc=None, hide=False): M.append((folder, name, dax.strip('\n'), fmt, desc, hide))
USD, USD2, N0, P1, SH = r'\$#,0;-\$#,0;\$0', r'\$#,0.00', '#,0', '+0.0%;-0.0%;0.0%', '0.0%'
# the chosen year and months, and the same months one year earlier; months not in the data yet are left out of both
def when(year, months=True): return f"'Date'[Year] = {year}" + (", TREATAS ( VALUES ( 'Filter month'[Month number] ), 'Date'[Month number] ), 'Date'[Month number] <= n" if months else '')
def per(b): return f"VAR y = [Chosen year]\nVAR n = [Months in year]\nRETURN\n    CALCULATE ( {b}, {when('y')} )"
def lyr(b): return f"VAR y = [Chosen year]\nVAR n = [Months in year]\nRETURN\n    CALCULATE ( {b}, {when('y - 1')} )"

F = 'Filters'
ms(F, 'Chosen year', "VAR latest = CALCULATE ( MAX ( 'Filter year'[Year] ), ALL ( 'Filter year' ) )\nRETURN\n    SELECTEDVALUE ( 'Filter year'[Year], latest )", '0', 'The year on the button, or the latest year when no button is pressed.', 1)
ms(F, 'Months in year', "VAR y = [Chosen year]\nRETURN\n    CALCULATE ( MAX ( 'Filter year'[Months] ), ALL ( 'Filter year' ), 'Filter year'[Year] = y )", '0', None, 1)
ms(F, 'Metric name', 'SELECTEDVALUE ( Metric[Metric], "Net sales" )', None, None, 1)
ms(F, 'Metric unit', 'IF ( SELECTEDVALUE ( Metric[Metric key], 1 ) = 1, "$", "" )', None, None, 1)
ms(F, 'Viewing', '''
VAR y = [Chosen year]
VAR n = [Months in year]
VAR picked = COUNTROWS ( 'Filter month' )
VAR months = IF ( picked < 12, CONCATENATEX ( 'Filter month', 'Filter month'[Month], ", ", 'Filter month'[Month number] ), IF ( n < 12, "January to " & FORMAT ( DATE ( y, n, 1 ), "mmmm" ) ) )
VAR r = COUNTROWS ( VALUES ( Region[Region] ) )
RETURN
    IF ( NOT ISBLANK ( months ), months & " " ) & y & "  |  " & SWITCH ( TRUE (), r = 9, "All nine regions", r > 2, r & " regions", CONCATENATEX ( VALUES ( Region[Region] ), Region[Region], " and ", Region[Region] ) )''', None, 'The period and the regions in view, after security and filters.', 1)

F = 'Base'
ms(F, 'Sales value', 'SUM ( Sales[SalesValue] )', USD, None, 1)
ms(F, 'Bottle count', 'SUM ( Sales[Bottles] )', N0, None, 1)
ms(F, 'Order count', 'COUNTROWS ( SUMMARIZE ( Sales, Sales[StoreKey], Sales[Date] ) )', N0, 'One order is one store buying on one day.', 1)
ms(F, 'Metric value', "SWITCH ( SELECTEDVALUE ( Metric[Metric key], 1 ), 1, [Sales value], 2, [Bottle count], 3, [Order count] )", N0, 'The figure picked on the page, before the year and month buttons.', 1)

F = 'Sales'
ms(F, 'Net sales', per('[Sales value]'), USD, 'Wholesale value of bottles sold to stores, less returns.')
ms(F, 'Net sales LY', lyr('[Sales value]'), USD, 'The same months one year earlier.')
ms(F, 'Net sales change %', 'DIVIDE ( [Net sales] - [Net sales LY], [Net sales LY] )', P1)
ms(F, 'Bottles', per('[Bottle count]'), N0)
ms(F, 'Bottles LY', lyr('[Bottle count]'), N0)
ms(F, 'Bottles change %', 'DIVIDE ( [Bottles] - [Bottles LY], [Bottles LY] )', P1)
ms(F, 'Orders', per('[Order count]'), N0, 'One order is one store buying on one day.')
ms(F, 'Orders LY', lyr('[Order count]'), N0)
ms(F, 'Orders change %', 'DIVIDE ( [Orders] - [Orders LY], [Orders LY] )', P1)
ms(F, 'Price per bottle', 'DIVIDE ( [Net sales], [Bottles] )', USD2)
ms(F, 'Price per bottle LY', 'DIVIDE ( [Net sales LY], [Bottles LY] )', USD2)
ms(F, 'Price per bottle change %', 'DIVIDE ( [Price per bottle] - [Price per bottle LY], [Price per bottle LY] )', P1)

F = 'Stores'
ms(F, 'Buying stores', per('DISTINCTCOUNT ( Sales[StoreKey] )'), N0, 'Stores with at least one order in the period.')
ms(F, 'Buying stores LY', lyr('DISTINCTCOUNT ( Sales[StoreKey] )'), N0)
ms(F, 'Buying stores change %', 'DIVIDE ( [Buying stores] - [Buying stores LY], [Buying stores LY] )', P1)
ms(F, 'Sales per store', 'DIVIDE ( [Net sales], [Buying stores] )', USD)
ms(F, 'Sales per store LY', 'DIVIDE ( [Net sales LY], [Buying stores LY] )', USD)
ms(F, 'Sales per store change %', 'DIVIDE ( [Sales per store] - [Sales per store LY], [Sales per store LY] )', P1)
BOTH = f"VAR y = [Chosen year]\nVAR n = [Months in year]\nVAR nowStores = CALCULATETABLE ( VALUES ( Sales[StoreKey] ), {when('y')} )\nVAR lyStores = CALCULATETABLE ( VALUES ( Sales[StoreKey] ), {when('y - 1')} )\nRETURN\n    "
ms(F, 'New stores', BOTH + 'IF ( NOT ISEMPTY ( lyStores ), COUNTROWS ( EXCEPT ( nowStores, lyStores ) ) + 0 )', N0, 'Bought in the period, not in the same months last year.')
ms(F, 'Stores up', BOTH + 'COUNTROWS ( FILTER ( INTERSECT ( nowStores, lyStores ), [Net sales] > [Net sales LY] ) )', N0, 'Stores that bought in both years and spent more.')
ms(F, 'Stores down', BOTH + 'COUNTROWS ( FILTER ( INTERSECT ( nowStores, lyStores ), [Net sales] < [Net sales LY] ) )', N0, 'Stores that bought in both years and spent less.')

F = 'Products'
ms(F, 'Products listed', 'COUNTROWS ( Product )', N0, 'Every product bought since January 2023.')
ms(F, 'Products sold', per('DISTINCTCOUNT ( Sales[ProductKey] )'), N0)
ms(F, 'Products unsold', '[Products listed] - [Products sold]', N0, 'Listed, but not bought in the period.')
ms(F, 'Premium sales', 'SUMX ( FILTER ( ADDCOLUMNS ( VALUES ( Sales[ProductKey] ), "v", [Net sales], "b", [Bottles] ), DIVIDE ( [v], [b] ) >= 30 ), [v] )', USD, 'Products that average $30 or more a bottle.')
ms(F, 'Everyday sales', '[Net sales] - [Premium sales]', USD, 'Products that average less than $30 a bottle.')

F = 'Leaders'
for n, t, c in (('product', 'Product', 'Product'), ('store', 'Store', 'Store')):
    ms(F, f'Top 5 {n} sales', f"VAR leaders = TOPN ( 5, ALLSELECTED ( {t}[{c}] ), [Net sales], DESC )\nRETURN\n    IF ( SELECTEDVALUE ( {t}[{c}] ) IN leaders, [Net sales] )", USD, 'Blank for every other ' + n + '.', 1)
    ms(F, f'Top 5 {n} share', f"DIVIDE ( SUMX ( TOPN ( 5, VALUES ( {t}[{c}] ), [Net sales], DESC ), [Net sales] ), [Net sales] )", SH)

F = 'Chosen metric'
ms(F, 'Value', per('[Metric value]'), N0, 'The picked figure for the chosen year and months.')
ms(F, 'Value total', "CALCULATE ( [Value], ALLSELECTED ( 'Date' ) )", N0, 'One total beside the weekly line.', 1)
ms(F, 'Value LY', lyr('[Metric value]'), N0, 'The same months one year earlier.')
ms(F, 'Value LY total', "CALCULATE ( [Value LY], ALLSELECTED ( 'Date' ) )", N0, 'One total beside the weekly line.', 1)
WEEK = "VAR y = [Chosen year]\nVAR lastDay = CALCULATE ( MAX ( Sales[Date] ), ALL ( Sales ), ALL ( 'Date' ), 'Date'[Year] = y )\nVAR w = SELECTEDVALUE ( 'Date'[Week] )\nRETURN\n    IF ( w <= 52 && DATE ( y, 1, 1 ) + 7 * w - 1 <= lastDay + 1, CALCULATE ( [Metric value], 'Date'[Year] = {} ) )"
ms(F, 'Value by week', WEEK.format('y'), N0, 'Every full week of the chosen year, whatever month buttons are pressed.', 1)
ms(F, 'Value by week LY', WEEK.format('y - 1'), N0, 'The same week one year earlier.', 1)
ms(F, 'Months pressed', "VAR pressed = COUNTROWS ( 'Filter month' )\nRETURN\n    IF ( pressed < 12, CONCATENATEX ( 'Filter month', 'Filter month'[Month number], \",\" ), \"\" )", None, 'Month numbers on the pressed buttons, so the line chart can shade them.', 1)
ms(F, 'Value by year', "CALCULATE ( [Metric value], TREATAS ( VALUES ( 'Filter month'[Month number] ), 'Date'[Month number] ) )", N0, 'Every year, for the chosen months.', 1)
ms(F, 'Year is complete', '''
VAR y = SELECTEDVALUE ( 'Date'[Year] )
VAR n = CALCULATE ( MAX ( 'Filter year'[Months] ), ALL ( 'Filter year' ), 'Filter year'[Year] = y )
RETURN
    INT ( MAX ( 'Filter month'[Month number] ) <= n )''', '0', '0 when some of the chosen months are not in the data yet. Those years stay out of the average.', 1)
NAMED = "FILTER ( VALUES ( Store[Account] ), Store[Account] <> \"Independents and others\" )"
ms(F, 'Top chain', f"MAXX ( TOPN ( 1, {NAMED}, [Value], DESC, Store[Account], ASC ), Store[Account] )", None, 'The largest named chain.', 1)
ms(F, 'Top chain value', "VAR k = [Top chain]\nRETURN\n    CALCULATE ( [Value], Store[Account] = k )", N0, None, 1)

F = 'Text'
def big(v, unit='$'): return f'SWITCH ( TRUE (), ISBLANK ( {v} ), "–", ABS ( {v} ) >= 999500, FORMAT ( {v} / 1000000, "{unit}#,0.00" ) & " M", ABS ( {v} ) >= 10000, FORMAT ( {v} / 1000, "{unit}#,0.00" ) & " K", FORMAT ( {v}, "{unit}#,0" ) )'
for n, b, u in (('Bottles text', '[Bottles]', ''), ('Net sales text', '[Net sales]', '$'), ('Sales per store text', '[Sales per store]', '$'), ('Orders text', '[Orders]', '')): ms(F, n, f'VAR v = {b}\nRETURN\n    {big("v", u)}', None, None, 1)
for n in ('Bottles', 'Buying stores', 'Net sales', 'Sales per store', 'Price per bottle', 'Orders'):
    ms(F, f'{n} change text', f'VAR p = [{n} change %]\nRETURN\n    IF ( ISBLANK ( p ), "–", FORMAT ( p, "+0.0%;−0.0%;0.0%" ) )', None, 'Against the same months one year earlier.', 1)
for n in ('New stores', 'Buying stores', 'Products listed', 'Products sold', 'Products unsold', 'Stores down'): ms(F, f'{n} text', f'VAR v = [{n}]\nRETURN\n    IF ( ISBLANK ( v ), "–", FORMAT ( v, "#,0" ) )', None, None, 1)

# ---- page 3: why sales moved
F = 'Drivers'; DUSD = r'+\$#,0;-\$#,0;\$0'
ms(F, 'Change', 'IF ( NOT ISBLANK ( [Net sales LY] ), [Net sales] - [Net sales LY] )', DUSD, 'Net sales against the same months one year earlier.')
ms(F, 'Volume effect', '( [Bottles] - [Bottles LY] ) * [Price per bottle LY]', DUSD, "Change in bottles at last year's average price.")
ms(F, 'Price effect', '''SUMX (
    VALUES ( Sales[ProductKey] ),
    VAR q1 = [Bottles]
    VAR q0 = [Bottles LY]
    RETURN
        IF ( q1 > 0 && q0 > 0, [Net sales] - q1 * DIVIDE ( [Net sales LY], q0 ) )
)''', DUSD, "Price change of products sold in both years, at this year's bottles.")
ms(F, 'Mix effect', '[Change] - [Volume effect] - [Price effect]', DUSD, 'The rest: stores buying dearer or cheaper products, and products that are new or gone.')
ms(F, 'Lost stores', BOTH + 'IF ( NOT ISEMPTY ( lyStores ), COUNTROWS ( EXCEPT ( lyStores, nowStores ) ) + 0 )', N0, 'Bought in the same months last year, not in the period.')
ms(F, 'New store sales', BOTH + 'IF ( NOT ISEMPTY ( lyStores ), CALCULATE ( [Net sales], EXCEPT ( nowStores, lyStores ) ) )', USD)
ms(F, 'Lost store sales LY', BOTH + 'CALCULATE ( [Net sales LY], EXCEPT ( lyStores, nowStores ) )', USD, 'What the lost stores bought last year.')
SAME = BOTH.replace('RETURN\n    ', 'VAR both = ADDCOLUMNS ( INTERSECT ( nowStores, lyStores ), "d", [Net sales] - [Net sales LY] )\n')
ms(F, 'Same store gains', SAME + 'RETURN\n    SUMX ( FILTER ( both, [d] > 0 ), [d] )', USD, 'Added by stores that bought in both years and spent more.')
ms(F, 'Same store losses', SAME + 'RETURN\n    SUMX ( FILTER ( both, [d] < 0 ), [d] )', DUSD, 'Lost by stores that bought in both years and spent less.')
ms(F, 'Same store change', '[Same store gains] + [Same store losses]', DUSD, 'Stores that bought in both years.')
ms(F, 'Same store change %', 'DIVIDE ( [Same store change], [Net sales LY] - [Lost store sales LY] )', P1, 'Growth without the effect of new and lost stores.')
ms(F, 'Stores down share', 'DIVIDE ( [Stores down], [Stores down] + [Stores up] )', SH, 'Of the stores that bought in both years.')
ms(F, 'State change %', "VAR y = [Chosen year]\nVAR n = [Months in year]\nVAR a = CALCULATE ( SUM ( 'State benchmark'[StateSalesValue] ), " + when('y') + " )\nVAR b = CALCULATE ( SUM ( 'State benchmark'[StateSalesValue] ), " + when('y - 1') + " )\nRETURN\n    DIVIDE ( a - b, b )", P1, 'Growth of the whole state. Safe to show to every manager.')

F = 'Actions'
ms(F, 'Stores to call', 'ROUNDUP ( [Stores down] / 10, 0 )', N0, 'The tenth of the falling stores that lost the most sales.')
ms(F, 'Stores to call losses', SAME + 'VAR down = FILTER ( both, [d] < 0 )\nRETURN\n    SUMX ( TOPN ( ROUNDUP ( COUNTROWS ( down ) / 10, 0 ), down, [d], ASC ), [d] )', DUSD)
ms(F, 'Stores to call share', 'DIVIDE ( [Stores to call losses], [Same store losses] )', SH, 'Their share of all sales lost by falling stores.')
ms(F, 'Half won back', '- [Stores to call losses] / 2', USD, 'A what-if: these stores return half of what they lost.')
ms(F, 'Half won back %', 'DIVIDE ( [Half won back], [Net sales] )', SH)
CALL = "VAR leaders = TOPN ( 6, FILTER ( ADDCOLUMNS ( ALLSELECTED ( Store[Store] ), \"a\", [Net sales], \"b\", [Net sales LY] ), [a] > 0 && [a] < [b] ), [b] - [a], DESC )\nRETURN\n    IF ( SELECTEDVALUE ( Store[Store] ) IN SELECTCOLUMNS ( leaders, \"s\", Store[Store] ), {} )"
ms(F, 'Call now', CALL.format('[Net sales]'), USD, 'Blank for every store but the six that lost the most.', 1)
ms(F, 'Call last year', CALL.format('[Net sales LY]'), USD, None, 1)
MANY = "COUNTROWS ( VALUES ( Region[Region] ) ) > 1"
ms(F, 'Places growing text', "VAR r = FILTER ( ADDCOLUMNS ( VALUES ( Region[Region] ), \"g\", [Net sales change %] ), NOT ISBLANK ( [g] ) )\nVAR c = FILTER ( ADDCOLUMNS ( VALUES ( County[County] ), \"g\", [Net sales change %] ), NOT ISBLANK ( [g] ) )\nVAR many = " + MANY + "\nVAR total = IF ( many, COUNTROWS ( r ), COUNTROWS ( c ) )\nRETURN\n    IF ( total > 0, IF ( many, COUNTROWS ( FILTER ( r, [g] > 0 ) ), COUNTROWS ( FILTER ( c, [g] > 0 ) ) ) + 0 & \" of \" & total, \"–\" )", None, 'Regions that beat last year, or counties when one region is in view.', 1)
ms(F, 'Places label', 'IF ( ' + MANY + ', "Regions", "Counties" ) & " Growing"', None, None, 1)
ms(F, 'Best place', "VAR r = TOPN ( 1, FILTER ( ADDCOLUMNS ( VALUES ( Region[Region] ), \"g\", [Net sales change %] ), NOT ISBLANK ( [g] ) ), [g], DESC, Region[Region], ASC )\nVAR c = TOPN ( 1, FILTER ( ADDCOLUMNS ( TOPN ( 9, VALUES ( County[County] ), [Net sales LY], DESC ), \"g\", [Net sales change %] ), NOT ISBLANK ( [g] ) ), [g], DESC, County[County], ASC )\nRETURN\n    IF ( " + MANY + ", MAXX ( r, Region[Region] ), MAXX ( c, County[County] ) )", None, 'The region with the best growth, or the best of its nine largest counties when one region is in view.', 1)
ms(F, 'Best place growth', "IF ( " + MANY + ", MAXX ( VALUES ( Region[Region] ), [Net sales change %] ), MAXX ( TOPN ( 9, VALUES ( County[County] ), [Net sales LY], DESC ), [Net sales change %] ) )", P1, None, 1)

F = 'Text'
def signed(v): return f'IF ( ISBLANK ( {v} ), "–", IF ( {v} < 0, "−", "+" ) & ' + big('a').replace('/ 1000, "$#,0.00"', '/ 1000, "$#,0.0"') + ' )'
for n in ('Change', 'Same store change'): ms(F, f'{n} text', f'VAR v = [{n}]\nVAR a = ABS ( v )\nRETURN\n    {signed("v")}', None, None, 1)
ms(F, 'Same store change % text', 'VAR p = [Same store change %]\nRETURN\n    IF ( ISBLANK ( p ), "–", FORMAT ( p, "+0.0%;−0.0%;0.0%" ) )', None, None, 1)
ms(F, 'Stores down share text', 'VAR p = [Stores down share]\nRETURN\n    IF ( ISBLANK ( p ), "–", FORMAT ( p, "0.0%" ) & " of them" )', None, None, 1)
ms(F, 'State change text', 'VAR p = [State change %]\nRETURN\n    "State " & IF ( ISBLANK ( p ), "–", FORMAT ( p, "+0.0%;−0.0%;0.0%" ) )', None, None, 1)

mt = ''
for folder, name, dax, fmt, desc, hide in M:
    if desc: mt += f'\t/// {desc}\n'
    mt += f'\tmeasure {q(name)} =' + (f' {dax}\n' if '\n' not in dax else f'\n{ind(dax, 3)}\n')
    if fmt: mt += f'\t\tformatString: {fmt}\n'
    if hide: mt += '\t\tisHidden\n'
    mt += f"\t\tdisplayFolder: {folder}\n\t\tlineageTag: {tag('m', name)}\n\n"
table('Key measures', 'All measures, grouped in folders.', [('Placeholder', 'string', 'Placeholder', H)], '#table(type table [Placeholder = text], {})', measures=mt)

T = ['Key measures', 'Sales', 'Date', 'Region', 'County', 'Store', 'Product', 'Category', 'State benchmark', 'User access', 'Filter year', 'Filter month', 'Metric']
write('definition/database.tmdl', 'database\n\tcompatibilityLevel: 1606')
write('definition/model.tmdl', 'model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tsourceQueryCulture: en-US\n\tdataAccessOptions\n\t\tlegacyRedirects\n\t\treturnErrorValuesAsNull\n\n'
      'annotation __PBI_TimeIntelligenceEnabled = 0\n\nannotation PBI_QueryOrder = ' + json.dumps(['DataFolder', 'LastMonth'] + T[1:] + T[:1]) + '\n\nannotation PBI_ProTooling = ["DevMode"]\n\n'
      + '\n'.join(f'ref table {q(t)}' for t in T) + '\n\nref role ' + q('Regional manager'))
write('definition/expressions.tmdl', f'''/// Folder that holds the data files. Keep the \\ at the end.
expression DataFolder = "C:\\iowa-regional-sales-rls\\powerbi\\data\\" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]
	lineageTag: {tag('DataFolder')}

	annotation PBI_ResultType = Text

/// First day of the latest complete month in the data.
expression LastMonth = #date(2026, 11, 1) meta [IsParameterQuery=true, Type="Date", IsParameterQueryRequired=true]
	lineageTag: {tag('LastMonth')}

	annotation PBI_ResultType = Date''')
R = [('County', 'RegionKey', 'Region', 'RegionKey'), ('Sales', 'CountyKey', 'County', 'CountyKey'), ('Sales', 'StoreKey', 'Store', 'StoreKey'), ('Sales', 'ProductKey', 'Product', 'ProductKey'), ('Sales', 'Date', 'Date', 'Date'),
     ('Product', 'CategoryGroup', 'Category', 'CategoryGroup'), ('State benchmark', 'Month start', 'Date', 'Date')]
write('definition/relationships.tmdl', '\n\n'.join(f'relationship {tag("r", *r)}\n\tfromColumn: {q(r[0])}.{q(r[1])}\n\ttoColumn: {q(r[2])}.{q(r[3])}' for r in R))
rule = "VAR allowed = CALCULATETABLE ( VALUES ( 'User access'[RegionKey] ), 'User access'[UserEmail] = USERPRINCIPALNAME () ) RETURN {} IN allowed"
write('definition/roles/Regional manager.tmdl', f'''/// Everyone who reads the report. The User access table decides which regions each person sees.
role 'Regional manager'
	modelPermission: read

	tablePermission Region = {rule.format('Region[RegionKey]')}

	tablePermission Store = {rule.format('Store[RegionKey]')}

	tablePermission 'User access' = 'User access'[UserEmail] = USERPRINCIPALNAME ()

	annotation PBI_Id = {tag('role').replace('-', '')}''')
write('definition.pbism', '{\n  "version": "4.2",\n  "settings": {}\n}')
write('.platform', json.dumps({'$schema': 'https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json', 'metadata': {'type': 'SemanticModel', 'displayName': NAME}, 'config': {'version': '2.0', 'logicalId': tag('sm')}}, indent=2))
json.dump([dict(folder=a, name=b, dax=c, fmt=d, desc=e, hidden=bool(f)) for a, b, c, d, e, f in M], open(f'{ROOT}/tools/measures.json', 'w'), indent=1, ensure_ascii=False)
print(len(M), 'measures')
