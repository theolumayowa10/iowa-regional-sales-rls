"""Build the Power BI tables from the Iowa Liquor Sales data.

Change START, END or county_region_map.csv and run again to adjust the scope.
Source: the CSV parts of https://data.iowa.gov/catalog/dataset/1051 as parquet.
Usage: python build_tables.py <source parquet glob> <county_region_map.csv> <output folder>
"""
import sys
import duckdb

START, END = "2023-01-01", "2026-11-30"
SRC, MAP, OUT = sys.argv[1:4]

# Demo accounts. Replace the emails with real Power BI logins before testing security.
MANAGERS = {
    "manager.central@example.com": ["Central"],
    "manager.eastcentral@example.com": ["East Central"],
    "manager.northeast@example.com": ["Northeast"],
    "manager.west@example.com": ["West Central", "Southwest"],
    "manager.south@example.com": ["Southeast", "South Central"],
    "manager.northwest@example.com": ["Northwest"],
    "manager.northcentral@example.com": ["North Central"],
}
EXECUTIVE = "executive@example.com"

c = duckdb.connect()
c.execute("set preserve_insertion_order=false")

# Regions and counties
c.execute(f"create table m as select * from read_csv('{MAP}', header=true)")
c.execute("""create table region as
    select row_number() over (order by region)::int as RegionKey, region as Region
    from (select distinct region from m)""")
c.execute(f"""create table src as
    select cast(ordered_on as date) as d, store_no, store_name, store_city,
           county_fips_code, county_name, category_code, category_name,
           vendor_name, item_no, im_desc, try_cast(pack as int) as pack,
           try_cast(bottle_volume_ml as double) as ml,
           cast(sales_bottles as int) as bottles,
           cast(sales_dollars as decimal(12,2)) as dollars,
           cast(sales_liters as double) as liters
    from '{SRC}'""")
c.execute("""create table county as
    select f.fips::int as CountyKey, m.county_name as County, r.RegionKey
    from m join region r on r.Region = m.region
    join (select county_name, mode(county_fips_code) as fips from src
          where county_fips_code is not null group by 1) f using (county_name)""")

# A store's county comes from its other rows when a row has none
c.execute("""create table fill as select store_no, arg_max(county_name, d) as county_name
    from src where county_name is not null group by 1""")
c.execute(f"create table w as select * from src where d between '{START}' and '{END}'")

# Latest description of each store and product
c.execute("""create table store as
    select row_number() over (order by StoreNumber)::int as StoreKey, * from (
        select store_no as StoreNumber, arg_max(store_name, d) as Store,
               arg_max(store_city, d) as City
        from w group by 1)""")
c.execute("""create table cat as select category_code,
           -- two names lost an S in July 2025; use one spelling throughout
           replace(replace(arg_max(category_name, d) || '|', 'CORDIALS & LIQUEUR|', 'CORDIALS & LIQUEURS'),
                   'SPIRIT SPECIALTY|', 'SPIRITS SPECIALTY').rtrim('|') as category_name
    from w where category_code is not null group by 1""")
c.execute("""create table product as
    select row_number() over (order by i.item_no)::int as ProductKey, i.item_no as ItemNumber,
           i.Product, coalesce(cat.category_name, 'Unknown') as Category,
           case substr(i.code, 1, 3)
               when '101' then 'Whiskey' when '102' then 'Tequila and mezcal'
               when '103' then 'Vodka' when '104' then 'Gin' when '105' then 'Brandy'
               when '106' then 'Rum' when '107' then 'Cocktails'
               when '108' then 'Liqueurs and schnapps' when '109' then 'Other spirits'
               when '170' then 'Specialty packages'
               when '190' then 'Special orders'
               else 'Unknown' end as CategoryGroup,
           i.Vendor, i.BottleMl, i.BottlesPerCase
    from (select item_no, arg_max(im_desc, d) as Product, arg_max(category_code, d) as code,
                 arg_max(vendor_name, d) as Vendor, arg_max(ml, d) as BottleMl,
                 arg_max(pack, d) as BottlesPerCase
          from w group by 1) i
    left join cat on cat.category_code = i.code""")

c.execute("""create table sales as
    select w.d as Date, s.StoreKey, k.CountyKey, p.ProductKey,
           w.bottles as Bottles, w.dollars as SalesValue, round(w.liters, 3) as Liters
    from w
    left join fill on fill.store_no = w.store_no
    left join county k on k.County = coalesce(w.county_name, fill.county_name)
    left join store s on s.StoreNumber = w.store_no
    left join product p on p.ItemNumber = w.item_no""")

c.execute("""create table state_benchmark as
    select date_trunc('month', Date)::date as MonthStart, CategoryGroup,
           sum(Bottles)::bigint as StateBottles, sum(SalesValue)::decimal(18,2) as StateSalesValue
    from sales join product using (ProductKey) group by all""")
c.execute("create table category_group as select distinct CategoryGroup from product")
c.execute(f"""create table dates as
    select d::date as Date, year(d)::int as Year, quarter(d)::int as Quarter,
           month(d)::int as MonthNumber, strftime(d, '%b') as Month,
           date_trunc('month', d)::date as MonthStart, strftime(d, '%b %Y') as MonthYear
    from generate_series(date '{START}', make_date(year(date '{END}'), 12, 31), interval 1 day) t(d)""")

access = [(e, r) for e, rs in MANAGERS.items() for r in rs]
access += [(EXECUTIVE, r) for (r,) in c.execute("select Region from region").fetchall()]
c.execute("create table a (UserEmail varchar, Region varchar)")
c.executemany("insert into a values (?, ?)", access)
c.execute("create table user_access as select UserEmail, RegionKey from a join region using (Region)")

c.execute(f"copy (select * from sales order by Date, StoreKey) to '{OUT}/Sales.parquet' (format parquet, compression snappy)")
for table, name, key in [("region", "Region", "RegionKey"), ("county", "County", "CountyKey"),
                         ("store", "Store", "StoreKey"), ("product", "Product", "ProductKey"),
                         ("dates", "Date", "Date"), ("category_group", "Category group", "CategoryGroup"), ("user_access", "User access", "UserEmail, RegionKey"),
                         ("state_benchmark", "State benchmark", "MonthStart, CategoryGroup")]:
    # User access stays a CSV so logins can be edited by hand; Parquet keeps the other tables' types
    ext, opts = ("csv", "header") if table == "user_access" else ("parquet", "format parquet")
    c.execute(f"copy (select * from {table} order by {key}) to '{OUT}/{name}.{ext}' ({opts})")
