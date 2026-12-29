"""Recalculate the headline figures from the published tables and compare them with the README.

Usage: python verify_results.py
Takes a few seconds. Needs duckdb only. Exits with an error if any figure is different.
"""
import math
import os
import sys
import duckdb

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "powerbi", "data")
c = duckdb.connect()
c.execute(f"""create table sales as
    select s.*, year(s."Date") y, month(s."Date") m, r.Region, t.Chain
    from read_parquet('{DATA}/sales_*.parquet') s
    join '{DATA}/county.parquet' k using (CountyKey)
    join '{DATA}/region.parquet' r using (RegionKey)
    join '{DATA}/store.parquet' t using (StoreKey)""")
c.execute("create table p as select * from sales where m <= 11 and y >= 2025")   # January to November, both years
one = lambda q: c.execute(q).fetchone()

rows, value, shops = one("select count(*), sum(SalesValue)::double, count(distinct StoreKey) from sales")
now, last, b_now, b_last, st_now, st_last = one("""select
    sum(SalesValue) filter (y = 2026)::double, sum(SalesValue) filter (y = 2025)::double,
    sum(Bottles) filter (y = 2026)::double, sum(Bottles) filter (y = 2025)::double,
    count(distinct StoreKey) filter (y = 2026), count(distinct StoreKey) filter (y = 2025) from p""")
volume = (b_now - b_last) * last / b_last
price = one("""select sum(qa * (a / qa - b / qb)) from (select sum(SalesValue) filter (y = 2026)::double a, sum(SalesValue) filter (y = 2025)::double b,
    sum(Bottles) filter (y = 2026)::double qa, sum(Bottles) filter (y = 2025)::double qb from p group by ProductKey) where qa > 0 and qb > 0""")[0]
c.execute("""create table store as select StoreKey, coalesce(sum(SalesValue) filter (y = 2026), 0)::double a,
    coalesce(sum(SalesValue) filter (y = 2025), 0)::double b, count(*) filter (y = 2026) na, count(*) filter (y = 2025) nb from p group by 1""")
fell, lost_by, grew, gained = one("""select count(*) filter (a < b), sum(b - a) filter (a < b), count(*) filter (a > b), sum(a - b) filter (a > b)
    from store where na > 0 and nb > 0""")
both = one("select count(*) from store where na > 0 and nb > 0")[0]
calls = math.ceil(fell / 10)
call_loss = one(f"select sum(l) from (select b - a l from store where na > 0 and nb > 0 and a < b order by l desc limit {calls})")[0]
region = dict(c.execute("""select Region, (sum(SalesValue) filter (y = 2026) / sum(SalesValue) filter (y = 2025) - 1)::double from p group by 1""").fetchall())
east = one("select sum(SalesValue)::double from p where y = 2026 and Region = 'East Central'")[0]
hyvee = one("select sum(SalesValue)::double from p where y = 2026 and Chain = 'Hy-Vee'")[0]

checks = [
    ("Order lines", rows, 9964777, 0), ("Total sales, $", value, 1694548651.29, 0.01), ("Shops", shops, 2407, 0),
    ("Net sales 2026, $ M", now / 1e6, 376.41, 0.005), ("Net sales 2025, $ M", last / 1e6, 383.17, 0.005),
    ("Change in net sales, %", (now / last - 1) * 100, -1.8, 0.05), ("Change in bottles, %", (b_now / b_last - 1) * 100, -0.9, 0.05),
    ("Buying stores", st_now, 2189, 0), ("Sales per store, %", (now / st_now / (last / st_last) - 1) * 100, -3.1, 0.05),
    ("Volume effect, $ M", volume / 1e6, -3.44, 0.005), ("Price effect, $ M", price / 1e6, -1.55, 0.005),
    ("Mix effect, $ M", (now - last - volume - price) / 1e6, -1.78, 0.005),
    ("Stores that fell", fell, 1220, 0), ("Share that fell, %", fell / both * 100, 58.9, 0.05), ("Lost by them, $ M", lost_by / 1e6, 24.46, 0.005),
    ("Stores that grew", grew, 850, 0), ("Gained by them, $ M", gained / 1e6, 14.79, 0.005),
    ("Stores to call", calls, 122, 0), ("Their share of losses, %", call_loss / lost_by * 100, 49.2, 0.05), ("Half won back, $ M", call_loss / 2e6, 6.01, 0.005),
    ("Regions growing", sum(v > 0 for v in region.values()), 1, 0), ("East Central, %", region["East Central"] * 100, 1.0, 0.05),
    ("East Central, $ M", east / 1e6, 99.88, 0.005), ("Hy-Vee share, %", hyvee / now * 100, 29.9, 0.05),
]
bad = 0
for name, got, want, tol in checks:
    ok = abs(got - want) <= tol + 1e-9
    bad += not ok
    print(f"{'ok ' if ok else 'BAD'}  {name:<26} {got:>18,.2f}   published {want:,}")
print(f"\n{len(checks) - bad} of {len(checks)} figures match.")
sys.exit(bool(bad))
