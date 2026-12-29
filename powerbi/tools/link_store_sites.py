"""Link licences that are the same shop. A shop that changes hands or licence type gets a new store number at the same
address, which would otherwise look like one lost store and one new store.

Rule: same address and town (or same name and town), the next number starts no more than 45 days before the previous one
stops, and no more than 180 days after it."""
import re, sys
import duckdb, pandas as pd

raw, cleaned, out = sys.argv[1:4]
c = duckdb.connect()
r = c.execute(f"""select store_no n, arg_max(store_address, ordered_on) a, arg_max(store_zip_code, ordered_on) z from read_parquet('{raw}/*.parquet') where store_no is not null group by 1""").df()
s = c.execute(f"""select t.StoreKey, t.StoreNumber, t.Store, t.City, min(Date) f, max(Date) l, sum(SalesValue)::double v
                  from read_parquet('{cleaned}/Store.parquet') t join read_parquet('{cleaned}/Sales.parquet') s using (StoreKey) group by all""").df()
r['n2'] = r.n.str.strip(); s = s.merge(r, left_on='StoreNumber', right_on='n2', how='left')
print('stores without an address match:', s.a.isna().sum())
AB = {'STREET': 'ST', 'AVENUE': 'AVE', 'ROAD': 'RD', 'DRIVE': 'DR', 'BOULEVARD': 'BLVD', 'HIGHWAY': 'HWY', 'NORTH': 'N', 'SOUTH': 'S', 'EAST': 'E', 'WEST': 'W', 'LANE': 'LN', 'PARKWAY': 'PKWY', 'COURT': 'CT', 'PLAZA': 'PLZ'}
def na(a): return ' '.join(AB.get(w, w) for w in re.sub(r'[^A-Z0-9 ]', ' ', re.sub(r"\b(STE|SUITE|UNIT|#).*$", '', str(a).upper())).split())
def nn(a): return re.sub(r'[^A-Z0-9]', '', re.sub(r'\b(LLC|INC|AND|THE)\b', '', re.sub(r'\(.*?\)', '', str(a).upper().split(' / ')[0])))
s['ka'] = [f'{na(a)}|{t}' if na(a)[:1].isdigit() else None for a, t in zip(s.a, s.City)]; s['kn'] = [f'{nn(a)}|{t}' for a, t in zip(s.Store, s.City)]
s = s.sort_values('f').reset_index(drop=True); site = {k: k for k in s.StoreKey}
def find(k):
    while site[k] != k: k = site[k]
    return k
links = []; taken = set()
for key in ('ka', 'kn'):
    for _, g in s[s[key].notna()].groupby(key):
        g = g.sort_values('f').to_dict('records')
        for i, b in enumerate(g[1:], 1):
            if b['StoreKey'] in taken: continue
            prev = [a for a in g[:i] if -45 <= (b['f'] - a['l']).days <= 180 and find(a['StoreKey']) != find(b['StoreKey']) and a['f'] < b['f'] and not any(l[0] == a['StoreKey'] for l in links)]
            if prev:
                a = max(prev, key=lambda x: x['l']); site[b['StoreKey']] = a['StoreKey']; taken.add(b['StoreKey']); links.append((a['StoreKey'], b['StoreKey'], a['Store'], b['Store'], b['City'], a['l'], b['f'], a['v'], b['v']))
d = pd.DataFrame({'StoreKey': s.StoreKey, 'SiteKey': [find(k) for k in s.StoreKey]}).sort_values('StoreKey')
d.to_csv(out, index=False)
print(len(s), 'licences,', d.SiteKey.nunique(), 'sites,', len(links), 'links')
pd.set_option('display.width', 250); L = pd.DataFrame(links, columns=['ka', 'kb', 'old', 'new', 'city', 'last', 'first', 'v0', 'v1'])
print(L.sort_values('v0', ascending=False).head(22)[['old', 'new', 'last', 'first']].to_string()); print(L.sample(25, random_state=2)[['old', 'new', 'last', 'first']].to_string())
