"""Write the Power BI report (PBIR). Panels, cards and icons sit in the page backgrounds. Every word and number is a live Power BI object."""
import json, os, re, shutil, tempfile, uuid
import charts as ch
from layout import *
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); NAME = 'Regional Sales RLS'; OUT = f'{ROOT}/Regional Sales.Report'
SCH = 'https://developer.microsoft.com/json-schemas/fabric/item/report/definition'
WH, REG, BOLD = '#FFFFFF', 'Calibri', 'Calibri bold'      # Calibri bold is Calibri with the bold switch on
COL = {}      # field name -> table, for columns
for t, cs in {'Region': ['Region'], 'County': ['County'], 'Store': ['Store', 'Account'], 'Product': ['Product', 'Origin'], 'Category': ['Category'], 'Date': ['Year', 'Quarter', 'Month', 'Weekday', 'Week'], 'Metric': ['Metric']}.items():
    for x in cs: COL[x] = t
MEAS = {m['name'] for m in json.load(open(f'{ROOT}/tools/measures.json'))}
def lit(v): return {'expr': {'Literal': {'Value': v}}}
def val(v):
    if isinstance(v, bool): return lit('true' if v else 'false')
    if isinstance(v, (int, float)): return lit(f'{v:g}D')
    if isinstance(v, dict): return v
    if v.startswith('#'): return {'solid': {'color': lit(f"'{v}'")}}
    return lit(v[1:] if v.startswith('=') else "'" + v.replace("'", "''") + "'")
def fnt(f): return 'Calibri'
def ob(p, sel=None):
    o = {'properties': {k: val(v) for k, v in p.items()}}
    if sel: o['selector'] = {'id': sel} if isinstance(sel, str) else sel
    return [o]
FILTERS = {'Filter year.Year', 'Filter month.Month'}
def field(n):
    if n in FILTERS: t, n = n.split('.'); return {'Column': {'Expression': {'SourceRef': {'Entity': t}}, 'Property': n}}
    if n in COL: return {'Column': {'Expression': {'SourceRef': {'Entity': COL[n]}}, 'Property': n}}
    assert n in MEAS, n
    return {'Measure': {'Expression': {'SourceRef': {'Entity': 'Key measures'}}, 'Property': n}}
def ref(n): return n if n in FILTERS else f"{COL.get(n, 'Key measures')}.{n}"
def proj(n, name=None, **k):
    p = {'field': field(n), 'queryRef': ref(n), 'nativeQueryRef': n.split('.')[-1], **k}
    if name: p['displayName'] = name
    return p
def by(measure): return {'solid': {'color': {'expr': {'Measure': {'Expression': {'SourceRef': {'Entity': 'Key measures'}}, 'Property': measure}}}}}
ROWS = {'data': [{'dataViewWildcard': {'matchingOption': 1}}]}

pages, prev, images = {}, {}, set()
class Page:
    def __init__(s, p): s.p, s.v, s.w, s.z = p, [], [], 1000; pages[p['id']] = s; prev[p['id']] = s.w
    def add(s, name, kind, x, y, w, h, objects=None, query=None, alt=None, tip=False, link=None, group=None, panel=None, **pv):
        s.z += 1; name = name.replace(' ', '_')
        name = re.sub(r'[^A-Za-z0-9_-]+', '_', name).strip('_')[:50]  # safe as a Windows folder name
        assert name not in [v['name'] for v in s.v], name
        assert x >= 0 and y >= 0 and x + w <= 1920.5 and y + h <= 1080.5, (name, x, y, w, h)
        off = lambda: ob({'show': False})
        vc = {'general': ob({'keepLayerOrder': True, 'altText': alt or name.replace('_', ' ')}), 'title': off(), 'background': off(), 'border': off(), 'dropShadow': off(), 'visualHeader': off(),
              'visualTooltip': ob({'show': bool(tip)}), 'padding': ob({'top': 0, 'bottom': 0, 'left': 0, 'right': 0})}
        if link: vc['visualLink'] = ob({'show': True, 'type': 'PageNavigation', 'navigationSection': link[0], 'tooltip': link[1]})
        vis = {'visualType': kind, **({'query': query} if query else {}), 'objects': objects or {}, 'visualContainerObjects': vc}
        if panel:
            vc['background'] = ob({'show': True, 'color': panel['fill'], 'transparency': panel.get('clear', 0)}); vc['border'] = ob({'show': True, 'color': panel.get('edge', panel['fill']), 'radius': panel['radius'], 'width': 1})
        if group: vis['syncGroup'] = {'groupName': group, 'fieldChanges': True, 'filterChanges': True}
        vis['drillFilterOtherVisuals'] = True
        s.v.append({'$schema': f'{SCH}/visualContainer/2.9.0/schema.json', 'name': name, 'position': dict(x=round(x, 1), y=round(y, 1), z=s.z, height=round(h, 1), width=round(w, 1), tabOrder=s.z), 'visual': vis})
        s.w.append(dict(kind=kind, x=x, y=y, w=w, h=h, name=name, **pv))
    def panel(s, name, x, y, w, h, fill, radius=0, clear=0, edge=None):
        s.add(name, 'shape', x, y, w, h, {'fill': ob({'show': False}), 'outline': ob({'show': False})}, panel=dict(fill=fill, radius=radius, clear=clear, **({'edge': edge} if edge else {})), fill=fill, radius=radius, clear=clear, edge=edge)
    def image(s, name, file, x, y, w, h):
        images.add(file)
        s.add(name, 'image', x, y, w, h, {'general': [{'properties': {'imageUrl': {'expr': {'ResourcePackageItem': {'PackageName': 'RegisteredResources', 'PackageType': 1, 'ItemName': file}}}}}], 'imageScaling': ob({'imageScalingType': 'Fit'})}, file=file)
    def text(s, t, x, y, w, size=11, col=INK, font=REG, h=None, al='left', name=None):
        runs = t if isinstance(t, list) else [[(t, font, col)]]
        h = h or size * 2.15 * len(runs)
        par = []
        for r in runs:
            q = {'textRuns': [{'value': v, 'textStyle': {'fontFamily': 'Calibri', 'fontSize': f'{sz or size}pt', 'color': c, **({'fontWeight': 'bold'} if f == BOLD else {})}} for v, f, c, sz in [(*q_, None)[:4] for q_ in r]]}
            if al != 'left': q['horizontalTextAlignment'] = al
            par.append(q)
        plain = ' '.join(v for r in runs for v, *_ in r)
        s.add(name or 'text ' + ''.join(c for c in plain[:40].lower() if c.isalnum() or c == ' ').strip() + (f' {len(s.v)}' if name is None else ''), 'textbox', x, y, w, h, {'general': [{'properties': {'paragraphs': par}}]}, alt=plain[:200], runs=runs, size=size, al=al)
    def card(s, m, x, y, w, size=11, col=INK, font=REG, h=None, al='left', wrap=False, colour=None):
        h = h or size * 2.1; one = 'default'
        o = {'value': ob({'fontSize': size, 'fontFamily': fnt(font), 'fontColor': by(colour) if colour else col, 'bold': font == BOLD, 'horizontalAlignment': al, 'textWrap': wrap}, one), 'label': ob({'show': False}, one), 'outline': ob({'show': False}, one), 'fillCustom': ob({'show': False, 'transparency': 100}, one),
             'shadowCustom': ob({'show': False}, one), 'padding': ob({'paddingIndividual': True, 'topMargin': 0, 'bottomMargin': 0, 'leftMargin': 0, 'rightMargin': 0}, one), 'layout': ob({'backgroundShow': False, 'paddingUniform': 0}, one)}
        nm = re.sub('^(Buying stores|Products (listed|sold|unsold)) text$', r'\1', m)
        s.add(f'card {nm}' + (f' {len(s.v)}' if any(v['name'] == f'card {nm}'.replace(' ', '_') for v in s.v) else ''), 'cardVisual', x, y, w, h, o, {'queryState': {'Data': {'projections': [proj(m)]}}}, alt=m, m=m, size=size, col=col, font=font, al=al, wrap=wrap, colour=colour)
    def deneb(s, name, fields, spec, x, y, w, h, alt):
        js = json.dumps(spec, separators=(',', ':'), ensure_ascii=False).replace("'", "''")
        sup = {f: dict(highlight=False, highlightStatus=False, highlightComparator=False, format=False, formatted=False, names=False) for f in fields}
        o = {'vega': [{'properties': {'provider': lit("'vega'"), 'jsonSpec': lit(f"'{js}'"), 'jsonConfig': lit("'{}'"), 'version': lit("'6.4.0'"), 'enableTooltips': lit('true'), 'enableSelection': lit('false'), 'enableHighlight': lit('false'), 'enableContextMenu': lit('false'), 'selectionMode': lit("'simple'"), 'selectionMaxDataPoints': lit('50D')}}],
             'display': [{'properties': {}}], 'developer': [{'properties': {'version': lit("'2.0.1.0'")}}],
             'stateManagement': [{'properties': {'denebMetaVersion': lit("'2'"), 'consolidateFieldParameters': lit('false'), 'supportFieldConfiguration': lit("'" + json.dumps(sup, separators=(',', ':')) + "'"), 'viewportHeight': lit(f'{round(h)}D'), 'viewportWidth': lit(f'{round(w)}D')}}]}
        s.add(name, 'deneb7E15AEF80B9E4D4F8E12924291ECE89A', x, y, w, h, o, {'queryState': {'dataset': {'projections': [proj(f) for f in fields]}}}, alt=alt, tip=True, fields=fields, spec=spec)
    def buttons(s, n, x, y, w, h, cols, rows, group=None, single=False, al='left', size=15, gap=5, clear=False):
        """A button slicer. Sky blue when idle, black when pressed. With `clear` the buttons are see-through."""
        f = lambda c, i, t=0: [{'properties': {'fillColor': val(c), 'show': val(True), 'transparency': val(t)}, 'selector': {'id': i}}]
        fc = lambda c, i, b=False: ob({'fontColor': c, 'fontFamily': 'Calibri', 'fontSize': size, 'bold': b, 'horizontalAlignment': al}, i)
        pad = 24 if clear else 12 if al == 'left' else 1
        o = {'layout': ob({'orientation': '=0D', 'columnCount': f'={cols}L', 'rowCount': f'={rows}L', 'cellPadding': f'={gap}L'}),
             'fillCustom': f(WH, 'default', 100) + f(WH, 'interaction:hover', 100) + f(WH, 'selection:selected', 100) if clear else f(BLUE, 'default') + f('#8AD6F9', 'interaction:hover') + f(INK, 'selection:selected'),
             'value': fc(INK, 'default') + fc(INK if clear else WH, 'selection:selected', not clear), 'label': ob({'show': False}, 'default'), 'outline': ob({'show': False}, 'default') + ob({'show': False}, 'selection:selected'),
             'shapeCustomRectangle': ob({'tileShape': 'rectangleRoundedByPixel', 'rectangleRoundedCurve': '=4L'}, 'default'), 'padding': ob({'paddingSelection': 'Custom', 'leftMargin': f'={pad}L', 'rightMargin': '=1L', 'topMargin': '=0L', 'bottomMargin': '=0L'}, 'default'),
             'selection': ob({'singleSelect': single, 'strictSingleSelect': False})}
        s.add(f'filter {n}', 'advancedSlicerVisual', x, y, w, h, o, {'queryState': {'Values': {'projections': [proj(n, active=True)]}}}, alt=f'Filter by {n.split(".")[-1].lower()}', group=group, field=n, cols=cols, rows=rows, al=al, size=size, gap=gap, clear=clear, pad=pad)
    def button(s, name, t, fill, col, x, y, w, h, link=None, clear=False):
        o = {'icon': ob({'shapeType': 'blank'}, 'default'), 'outline': ob({'show': False}), 'fill': ob({'show': True}) + ob({'fillColor': fill, 'transparency': 0}, 'default'),
             'shape': ob({'tileShape': 'rectangleRounded', 'rectangleRoundedCurve': '=12L'}, 'default'),
             'text': ob({'show': True}) + ob({'text': t, 'fontColor': col, 'fontFamily': 'Calibri', 'fontSize': 15, 'horizontalAlignment': 'center', 'verticalAlignment': 'middle'}, 'default')}
        s.add(name, 'actionButton', x, y, w, h, o, alt=t, link=link, label=t, fill=fill, col=col)
        if clear: s.v[-1]['visual']['visualContainerObjects']['visualLink'] = ob({'show': True, 'type': 'ClearAllSlicers', 'tooltip': 'Clear every button'})

px = lambda n: n * .75      # text sizes are set in points
def frame(p, x, y):
    s = Page(p)
    s.text([[('Iowa Liquor ', BOLD, INK), ('Sales Analysis', REG, INK)]], x + 51, y - 29, 350, 22.5, h=52, name='report title')
    for i, z in enumerate(PAGES):
        on = z is p; w = (136, 164, 150)[i]
        keep = s.z; s.z += 900 * (i == 2)
        s.button(f'go {z["id"]}', z['name'], BLUE if on else GREY, WH if on else INK, x + 408 + (0, 148, 324)[i], y - 30, w, 42, None if on else (z['id'], z['name']))
        if i == 2: s.z = keep
    keep = s.z; s.z += 0 if p is PAGES[0] else 901; s.button('clear filter', 'Clear Filter', ORANGE, WH, x + 894, y - 30, 118, 42, clear=True)
    if p is not PAGES[0]: s.z = keep
    return s
def title(s, words, x, y, w=300, size=21):
    """A panel title, last word bold. y is the text line."""
    a, b = words; s.text([[(a + ' ', REG, INK), (b, BOLD, INK)]], x - 5, y - size * 1.15, w, px(size), h=size * 1.9, name=f'heading {a} {b}')
def chart(s, name, b, make, fields, alt, *a): s.deneb(name, fields, make(b, *a), *b, alt)
M3 = ['Value', 'Metric name', 'Metric unit']
NOTE = '#6B6B6B'

# ---------------------------------------------------------------- 1 time analyses
s = frame(PAGES[0], 60, 66)
s.card('Viewing', X(708), 40, X(1204) - X(708), 13.5, INK, BOLD, h=36, al='right')
for i, (x, l, m, c) in enumerate(zip(CARD_X, ('Bottles Sold', 'Buying Stores', 'Net Sales', 'Sales per Store', 'Price per Bottle', 'Orders'), ('Bottles text', 'Buying stores text', 'Net sales text', 'Sales per store text', 'Price per bottle', 'Orders text'), ('Bottles', 'Buying stores', 'Net sales', 'Sales per store', 'Price per bottle', 'Orders'))):
    dark = i in (0, 5); d = -22 if dark else 0; k = WH if dark else INK
    s.text(l, x, CARD_Y + 43 + d, CARD_W, 15, k, BOLD, h=36, al='center', name=f'label {l}'); s.card(m, x, CARD_Y + 72 + d, CARD_W, 21.75, WH if dark else '#404040', BOLD, h=42, al='center')
    s.card(f'{c} change text', x + (0 if dark else 39), CARD_Y + (90 if dark else 126), CARD_W if dark else 72, 13.5, WH if dark else '#404040', BOLD, h=28, al='center')
b = P1['years']; chart(s, 'sales by year', (b[0], b[1], b[2], Y1(191) - b[1]), ch.years, ['Year', 'Value by year', 'Year is complete', 'Chosen year', 'Metric name', 'Metric unit'], 'The chosen figure for each year, with the average of the full years')
s.deneb('metric dots', ['Metric name'], ch.dots((X(730) - 2, Y1(83) - 14, 380, 28)), X(730) - 2, Y1(83) - 14, 380, 28, 'Which figure is shown')
s.buttons('Metric', X(730) - 2, Y1(83) - 14, 380, 28, 3, 1, single=True, size=13.5, clear=True, gap=0)
s.buttons('Filter year.Year', X(730), Y1(191), X(1143) - X(730), 30, 4, 1, group='Year', single=True, size=14.25)
chart(s, 'this year and last year', P1['months'], ch.weeks, ['Week', 'Value by week', 'Value by week LY', 'Value total', 'Value LY total', 'Chosen year', 'Months pressed', 'Metric name', 'Metric unit'], 'This year against last year, week by week')
title(s, ('Filter by', 'Month'), X(498), Y1(262) + 4, 190, 20); s.buttons('Filter month.Month', X(499), Y1(288), 163, 168, 3, 4, group='Month', al='center', size=14.25)
chart(s, 'weekdays', P1['weekdays'], ch.weekdays, ['Weekday'] + M3, 'The chosen figure for each weekday, largest first')
chart(s, 'largest chain', P1['chain'], ch.chain, ['Top chain', 'Top chain value'] + M3, 'Share of the largest chain')
chart(s, 'quarters', P1['quarters'], ch.quarters, ['Quarter', 'Months in year'] + M3, 'The chosen figure for each quarter')
title(s, ('Filter by', 'Region'), X(794), Y1(431), 300, 19); s.buttons('Region', X(792) + 2, Y1(440), X(1187) - X(792) - 5, 247, 3, 3, group='Region', single=True, size=15)
s.text('An order is one store buying on one day. Changes compare with the same months last year. The average leaves out years still in progress. Source: Iowa Liquor Sales, Iowa Department of Revenue, CC BY 4.0.', 55, 1046, 1300, 10, NOTE, h=28, name='page note')

# ---------------------------------------------------------------- 2 detail dashboard
s = frame(PAGES[1], 76, 76)
s.card('Viewing', 76, 108, 670, 13.5, INK, BOLD, h=36)
s.buttons('Region', X(752) + 2, 38, X(1200) - X(752) - 5, 87, 5, 2, group='Region', single=True, size=13.5)
for k, y, n, r, f in (('products', 115, 'Products', RINGS[0], 'product'), ('stores', 367, 'Stores', RINGS[1], 'store')):
    b = P2[k]; dim = n[:-1]; title(s, ('Top 5', n), X(66), Y2(y) + 44)
    left = (b[0], b[1], 330, b[3]); right = (b[0] + 330, b[1], b[2] - 330, b[3])
    chart(s, f'top five {k}', left, ch.top_bars, [dim, f'Top 5 {f} sales'], f'The five largest {k} by net sales', dim, f'Top 5 {f} sales'); chart(s, f'top five {k} share', right, ch.top_ring, [f'Top 5 {f} share'], f'Share of net sales from the five largest {k}', r, f'Top 5 {f} share')
    s.text([[('Share of net sales, the', REG, INK)], [('Top 5', BOLD, BLUE), (f' {n} vs Others', REG, INK)]], r[0] - 75, Y2(y) + 92, 260, px(19), h=62, name=f'heading share {k}')
def tile(p, a, b_, m, on):
    x, y = p; s.text([[(a, REG, INK)], [(b_, BOLD, INK)]], x + 75, y - 12, 118, px(19), h=52, name=f'label {a} {b_}'); s.card(m, x + 74, y + 33, 116, 22, BLUE if on else VALUE, BOLD if on else REG, h=38)
for p, (a, m, on) in zip(PRODUCT_TILES, (('All', 'Products listed text', 0), ('Sold', 'Products sold text', 1), ('Unsold', 'Products unsold text', 0))): tile(p, a, 'Products', m, on)
for p, (a, m, on) in zip(STORE_TILES, (('New', 'New stores text', 0), ('Total', 'Buying stores text', 1))): tile(p, a, 'Stores', m, on)
title(s, ('Net Sales by', 'Category'), X(649), Y2(136)); chart(s, 'categories', (P2['category'][0], Y2(145), P2['category'][2], Y2(357) - Y2(145)), ch.category, ['Category', 'Net sales'], 'Net sales by category')
title(s, ('Net Sales by Bottle', 'Price'), X(906), Y2(144)); chart(s, 'bottle price', (P2['price'][0], Y2(155), P2['price'][2], Y2(357) - Y2(155)), ch.price, ['Everyday sales', 'Premium sales'], 'Net sales of products below $30 a bottle and from $30')
chart(s, 'stores up and down', (DARK[0][0], DARK[0][1], DARK[0][2], DARK[1][1] + 92 - DARK[0][1]), ch.updown, ['Stores up', 'Stores down'], 'Stores that fell and stores that grew against last year')
chart(s, 'regions', P2['size'], ch.regions, ['Region', 'County', 'Net sales'], 'Net sales by region, or by county when one region is in view')
title(s, ('Filter by', 'Year'), X(655), Y2(521), 300, 19); s.buttons('Filter year.Year', X(652), Y2(531), 404, 118, 2, 2, group='Year', single=True, size=15)
chart(s, 'world map', P2['map'], ch.world, ['Origin', 'Net sales'], 'Net sales by the country the category name states')

# ---------------------------------------------------------------- 3 growth drivers
s = frame(PAGES[2], 76, 76); s.card('Viewing', 76, 108, 900, 13.5, INK, BOLD, h=36)
s.buttons('Region', X(752) + 2, 38, X(1200) - X(752) - 5, 87, 5, 2, group='Region', single=True, size=13.5)
for i, (x, l, m, c) in enumerate(zip(KPI_X, ('Net Sales Change', 'Same-Store Growth', 'Stores Falling', None), ('Change text', 'Same store change % text', 'Stores down text', 'Places growing text'), ('Net sales change text', 'Same store change text', 'Stores down share text', 'State change text'))):
    dark = i in (0, 3); k = WH if dark else INK
    if l: s.text(l, x, KPI_Y + 40, KPI_W, 15, k, BOLD, h=36, al='center', name=f'label {l}')
    else: s.card('Places label', x, KPI_Y + 32, KPI_W, 15, k, BOLD, h=32, al='center')
    s.card(m, x, KPI_Y + 88, KPI_W, 23, WH if dark else '#404040', BOLD, h=50, al='center'); s.card(c, x + KPI_W / 2 - 58, KPI_Y + 149, 116, 13.5, WH if dark else '#404040', BOLD, h=28, al='center')
chart(s, 'why sales moved', P3['bridge'], ch.bridge, ['Net sales', 'Net sales LY', 'Volume effect', 'Price effect', 'Mix effect', 'Chosen year'], 'From last year to this year: the effect of bottles, price and product mix')
chart(s, 'which stores moved sales', P3['stores'], ch.store_moves, ['Same store change', 'Same store gains', 'Same store losses', 'New store sales', 'Lost store sales LY', 'Stores up', 'Stores down', 'New stores', 'Lost stores'], 'Sales gained and lost by falling, growing, new and lost stores')
chart(s, 'growth against the state', P3['places'], ch.places, ['Region', 'County', 'Net sales', 'Net sales LY', 'State change %'], 'Growth of each region, or county, against the growth of the state')
title(s, ('Stores to', 'Call First'), 1384, 522); chart(s, 'stores to call', (1356, 540, 524, 496), ch.calls, ['Store', 'Call now', 'Call last year', 'Chosen year'], 'The six stores that lost the most sales')
title(s, ('Filter by', 'Year'), 66, 822, 200, 19); s.buttons('Filter year.Year', 66, 836, 508, 40, 4, 1, group='Year', single=True, size=15)
title(s, ('Filter by', 'Month'), 66, 918, 200, 19); s.buttons('Filter month.Month', 66, 932, 508, 84, 6, 2, group='Month', al='center', size=14.25)
chart(s, 'what to do next', P3['steps'], ch.steps, ['Stores to call', 'Stores to call share', 'Half won back', 'Half won back %', 'Best place', 'Best place growth', 'State change %'], 'Three next steps: call, win back, learn')
s.text('Bottles: change in bottles at last year\'s price. Price: same products, new price. Mix: dearer or cheaper products, new and dropped ones. Stores to call: the tenth of the falling stores that lost the most. Winning back half is a what-if, not a forecast.', 71, 1050, 1700, 10, NOTE, h=28, name='page note')

# ---------------------------------------------------------------- write
if __name__ == '__main__':
    shutil.rmtree(OUT, ignore_errors=True); os.makedirs(f'{OUT}/StaticResources/RegisteredResources'); os.makedirs(f'{OUT}/StaticResources/SharedResources/BaseThemes')
    def w(p, o):
        os.makedirs(os.path.dirname(f'{OUT}/{p}'), exist_ok=True)
        with open(f'{OUT}/{p}', 'w', encoding='utf-8', newline='\n') as f: json.dump(o, f, indent=2, ensure_ascii=False)
    res = []
    for img in [f'background_{p}.png' for p in pages]: shutil.copy(f'{ROOT}/design/{img}', f'{OUT}/StaticResources/RegisteredResources/{img}'); res.append(dict(name=img, path=img, type='Image'))
    for pid, s in pages.items():
        w(f'definition/pages/{pid}/page.json', {'$schema': f'{SCH}/page/2.1.0/schema.json', 'name': pid, 'displayName': s.p['name'], 'displayOption': 'FitToPage', 'height': 1080, 'width': 1920, 'objects': {
            'background': [{'properties': {'image': {'image': {'name': val(f'background_{pid}.png'), 'url': {'expr': {'ResourcePackageItem': {'PackageName': 'RegisteredResources', 'PackageType': 1, 'ItemName': f'background_{pid}.png'}}}, 'scaling': val('Fit')}}, 'transparency': val(0)}}],
            'outspace': ob({'color': '#FFFFFF', 'transparency': 0}), 'displayArea': ob({'verticalAlignment': 'Middle'})}})
        for v in s.v: w(f"definition/pages/{pid}/visuals/{v['name']}/visual.json", v)
    w('definition/pages/pages.json', {'$schema': f'{SCH}/pagesMetadata/1.1.0/schema.json', 'pageOrder': [p['id'] for p in PAGES], 'activePageName': 'time'})
    w('definition/version.json', {'$schema': f'{SCH}/versionMetadata/1.0.0/schema.json', 'version': '2.0.0'})
    theme = {'name': 'Nova', 'dataColors': [BLUE, ORANGE, INK, LIME, BAR, GREY, MAP, TEAL], 'good': BLUE, 'neutral': GREY, 'bad': ORANGE, 'maximum': BLUE, 'center': PANEL, 'minimum': ORANGE,
             'background': '#FFFFFF', 'foreground': INK, 'tableAccent': BLUE, 'textClasses': {'label': {'fontFace': REG, 'fontSize': 12, 'color': INK}, 'callout': {'fontFace': REG, 'fontSize': 22, 'color': INK}, 'title': {'fontFace': REG, 'fontSize': 15, 'color': INK}, 'header': {'fontFace': REG, 'fontSize': 13, 'color': INK}},
             'visualStyles': {'*': {'*': {'visualTooltip': [{'background': {'solid': {'color': '#FFFFFF'}}, 'titleFontColor': {'solid': {'color': MUTED}}, 'valueFontColor': {'solid': {'color': INK}}, 'fontFamily': REG, 'fontSize': 12, 'transparency': 0}]}}}}
    w('StaticResources/RegisteredResources/Nova.json', theme); shutil.copy(f'{ROOT}/tools/CY24SU10.json', f'{OUT}/StaticResources/SharedResources/BaseThemes/CY24SU10.json')
    ver = {'visual': '2.16.0', 'report': '3.5.0', 'page': '2.4.0'}
    w('definition/report.json', {'$schema': f'{SCH}/report/3.3.0/schema.json', 'themeCollection': {'baseTheme': dict(name='CY24SU10', reportVersionAtImport=ver, type='SharedResources'), 'customTheme': dict(name='Nova.json', reportVersionAtImport=ver, type='RegisteredResources')},
        'objects': {'outspacePane': ob({'expanded': False, 'visible': True})}, 'publicCustomVisuals': ['deneb7E15AEF80B9E4D4F8E12924291ECE89A'],
        'resourcePackages': [dict(name='SharedResources', type='SharedResources', items=[dict(name='CY24SU10', path='BaseThemes/CY24SU10.json', type='BaseTheme')]), dict(name='RegisteredResources', type='RegisteredResources', items=res + [dict(name='Nova.json', path='Nova.json', type='CustomTheme')])],
        'settings': dict(useStylableVisualContainerHeader=True, exportDataMode='AllowSummarized', defaultDrillFilterOtherVisuals=True, allowChangeFilterTypes=True, useEnhancedTooltips=True, useDefaultAggregateDisplayName=True)})
    w('definition.pbir', {'version': '4.0', 'datasetReference': {'byPath': {'path': '../Regional Sales.SemanticModel'}}})
    w('.platform', {'$schema': 'https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json', 'metadata': {'type': 'Report', 'displayName': NAME}, 'config': {'version': '2.0', 'logicalId': str(uuid.uuid5(uuid.NAMESPACE_URL, NAME + ' report'))}})
    with open(f'{ROOT}/{NAME}.pbip', 'w') as f: json.dump({'version': '1.0', 'artifacts': [{'report': {'path': 'Regional Sales.Report'}}], 'settings': {'enableAutoRecovery': True}}, f, indent=2)
    json.dump(prev, open(os.path.join(tempfile.gettempdir(), 'preview.json'), 'w'), ensure_ascii=False)
    print({k: len(s.v) for k, s in pages.items()})
