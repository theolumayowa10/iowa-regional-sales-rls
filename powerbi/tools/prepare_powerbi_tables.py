"""Shape the cleaned Iowa tables into the files the Power BI model reads.

Usage: python prepare_powerbi_tables.py <cleaned tables folder> <output folder>
Run link_store_sites.py first: store_sites.csv says which licences are the same shop.
"""
import os, re, sys
import duckdb, pandas as pd

src, out = sys.argv[1].rstrip('/'), sys.argv[2].rstrip('/')
c = duckdb.connect()
read = lambda n: f"read_parquet('{src}/{n}.parquet')"
save = lambda q, n: c.execute(f"copy ({q}) to '{out}/{n}.parquet' (format parquet, compression snappy, row_group_size 1000000)")

UPPER = {'BP', 'LLC', 'II', 'III', 'USA', 'US', 'WDM', 'DSM', 'VSOP', 'XO', 'RTD', 'PET', 'DV8', 'JFK', 'MHW', 'MPL', 'NV', 'USDP', 'HP', 'BIB', 'VS', 'HA', 'EZ'}
def title(s):
    s = re.sub(r"[A-Za-z][A-Za-z']*", lambda m: m[0] if m[0].upper() in UPPER else m[0][:1].upper() + m[0][1:].lower(), s.strip())
    s = re.sub(r"(\d)(Ml|Yr|Pk|Prf|Pf|Bp|L)\b", lambda m: m[1] + (m[2].lower() if m[2] != 'L' else 'L'), s)
    return re.sub(r'\s+', ' ', s).replace('Hy-vee', 'Hy-Vee').replace('Mccormick', 'McCormick').replace('Dewitt', 'DeWitt').replace("O'brien", "O'Brien")

CHAINS = [('Hy-Vee', r'HY-?\s?VEE'), ('Fareway', 'FAREWAY'), ('Walmart', r'WAL-?MART'), ("Sam's Club", r"SAM'?S CLUB"), ("Casey's", r"CASEY'?S"),
          ('Costco', 'COSTCO'), ('Kum & Go', r'KUM (&|AND) GO'), ('Target', r'^TARGET'), ('Central City', 'CENTRAL CITY'), ('Benz', 'BENZ DIST'),
          ('Kwik Star', r'^KWIK S(TAR|HOP)'), ('Walgreens', 'WALGREENS')]
def chain(s):
    return next((n for n, p in CHAINS if re.search(p, s)), 'Independents and others')

def short(s, city):
    n = s.split(' / ')[0]
    n = re.sub(r'\s*\(\d+\)', '', n)
    n = re.sub(r",?\s+(INC\.?|LLC)$", '', n).rstrip(', ')
    n = title(n)
    for a, b in ((r'Hy-Vee Wine And Spirits', 'Hy-Vee Wine & Spirits'), (r'^Hy-Vee Food Store\b', 'Hy-Vee'), (r'Costco Wholesale', 'Costco'),
                 (r"Casey's General Store", "Casey's"), (r'Hy-Vee Food & Drugstore', 'Hy-Vee Drugstore')):
        n = re.sub(a, b, n)
    return n

c.execute(f"create table site as select * from read_csv('{os.path.dirname(os.path.abspath(__file__))}/store_sites.csv')")
# Four shops are filed under a different county after a new licence, though the address did not move.
# Each keeps the county its address is in: Wall to Wall (West Des Moines, Dallas), World Liquor (Newton, Jasper),
# Hometown Foods (Conrad, Grundy), Wilton Express (Wilton, Muscatine).
COUNTY = {'2522': 'DALLAS', '1692': 'JASPER', '2240': 'GRUNDY', '2331': 'MUSCATINE'}
c.execute("create table fix (SiteKey int, County varchar)"); c.executemany('insert into fix values (?, ?)', [(int(k), v) for k, v in COUNTY.items()])
c.execute(f"""create table fact as select s."Date", x.SiteKey as StoreKey, coalesce(k.CountyKey, s.CountyKey) as CountyKey, s.ProductKey, s.Bottles, s.SalesValue
              from {read('Sales')} s join site x using (StoreKey) left join fix using (SiteKey) left join {read('County')} k on k.County = fix.County""")
# one row per shop, described by its latest licence
st = c.execute(f"""select x.SiteKey as StoreKey, arg_max(t.StoreNumber, l.d) StoreNumber, arg_max(t.Store, l.d) Store, arg_max(t.City, l.d) City, count(*) Licences
                   from {read('Store')} t join site x using (StoreKey) join (select StoreKey, max("Date") d from {read('Sales')} group by 1) l using (StoreKey) group by 1 order by 1""").df()
home = c.execute(f"""select s.StoreKey, any_value(s.CountyKey) CountyKey, any_value(k.RegionKey) RegionKey, count(distinct s.CountyKey) n
                     from fact s join {read('County')} k using (CountyKey) group by 1""").df()
assert (home.n == 1).all(), 'a store sits in more than one county'
st = st.merge(home.drop(columns='n'), on='StoreKey', how='left', validate='1:1')
st['City'] = st.City.fillna('Not stated').map(title)
st['Chain'] = st.Store.map(chain)
st['StoreName'] = [short(s, t) for s, t in zip(st.Store, st.City)]
lab = [n if t.lower() in n.lower() else f'{n}, {t}' for n, t in zip(st.StoreName, st.City)]
dup = pd.Series(lab).str.lower().duplicated(keep=False)
st['Store'] = [f'{l} ({k})' if d else l for l, d, k in zip(lab, dup, st.StoreNumber)]
assert st.Store.str.lower().is_unique
st = st[['StoreKey', 'StoreNumber', 'Store', 'City', 'Chain', 'Licences', 'CountyKey', 'RegionKey']]
c.register('st', st); save('select * from st', 'store')

VEND = {'DIAGEO AMERICAS': 'Diageo', 'SAZERAC COMPANY  INC': 'Sazerac', 'FIFTH GENERATION DISTILLED SPIRITS, INC.': "Fifth Generation (Tito's)", 'JIM BEAM BRANDS': 'Jim Beam',
        'HEAVEN HILL BRANDS': 'Heaven Hill', 'PERNOD RICARD USA': 'Pernod Ricard', 'BACARDI USA INC': 'Bacardi', 'BROWN FORMAN CORP.': 'Brown-Forman', 'PROXIMO': 'Proximo',
        'LUXCO INC': 'Luxco', 'E & J GALLO WINERY': 'E & J Gallo', 'MOET HENNESSY USA': 'Moët Hennessy', 'CAMPARI AMERICA': 'Campari', 'MAST-JAGERMEISTER US, INC': 'Mast-Jägermeister'}
p = c.execute(f"select * from {read('Product')} order by ProductKey").df()
p['Supplier'] = [VEND.get(v) or title(re.sub(r",?\s+(INC\.?|LLC|LTD|(?<!&\s)CO\.?|CORP\.?)$", '', v or 'Not stated')) for v in p.Vendor]
p['Product'] = p.Product.map(title); p['Subcategory'] = p.Category.map(title)
dup = p.Product.str.lower().duplicated(keep=False)
size = p.BottleMl.fillna(0).map(lambda v: f'{v/1000:g}L' if v >= 1000 else f'{v:g}ml')
p['ProductName'] = [f'{a} {s}' for a, s in zip(p.Product, size)]
dup = p.ProductName.str.lower().duplicated(keep=False)
p['Product'] = [f'{a} ({i})' if d else a for a, d, i in zip(p.ProductName, dup, p.ItemNumber)]
assert p.Product.str.lower().is_unique
p = p[['ProductKey', 'ItemNumber', 'Product', 'Subcategory', 'CategoryGroup', 'Supplier', 'BottleMl']]
c.register('p', p); save('select * from p', 'product')

k = c.execute(f"select CountyKey, County, RegionKey from {read('County')} order by 1").df()
k['County'] = k.County.map(title).replace({"O'brien": "O'Brien"})
c.register('k', k); save('select * from k', 'county')
save(f"select RegionKey, Region from {read('Region')} order by 1", 'region')
save(f"""select CategoryGroup, case CategoryGroup when 'Liqueurs and schnapps' then 'Liqueurs' when 'Tequila and mezcal' then 'Tequila' else CategoryGroup end as Category
         from {read('Category group')} order by 1""", 'category')
save(f"""select "Date", "Year", MonthNumber, "Month", MonthStart, MonthYear, year("Date") * 100 + month("Date") as MonthKey,
                cast(date_trunc('week', "Date") as date) as WeekStart, dayofweek("Date") between 1 and 5 as IsWorkingDay
         from {read('Date')} order by 1""", 'date')
save(f"select * from {read('State benchmark')} order by MonthStart, CategoryGroup", 'state_benchmark')
c.execute(f"copy (select * from read_csv('{src}/User access.csv')) to '{out}/user_access.csv' (format csv, header)")
for y in (2023, 2024, 2025, 2026):
    save(f"select \"Date\", StoreKey, CountyKey, ProductKey, Bottles, SalesValue from fact where year(\"Date\") = {y} order by ProductKey, StoreKey, \"Date\"", f'sales_{y}')
n, v = c.execute(f"select count(*), sum(SalesValue) from read_parquet('{out}/sales_*.parquet')").fetchone()
print(n, v)
