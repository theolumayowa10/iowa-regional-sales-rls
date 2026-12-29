"""Deneb (Vega) charts used in the report. Every word and number in them is live text read from the Power BI model.
Marks are placed in page pixels; `page` shifts them into the visual's own box."""
import json, os, re
from layout import *
F = 'Calibri'
V = lambda v: {'value': v}
S = lambda s: {'signal': s}
D = lambda f: f"datum['{f}']"
ONE = lambda f: f"data('one')[0]['{f}']"
fm = lambda a, e: dict(type='formula', **{'as': a}, expr=e)
flt = lambda e: dict(type='filter', expr=e)
def short(e, unit="''", d="',.2f'"):
    """27.34 M, 987.3 K, 412"""
    return f"(!isValid({e}) ? '–' : abs({e}) >= 999500 ? {unit} + format({e}/1e6, {d}) + ' M' : abs({e}) >= 1000 ? {unit} + format({e}/1e3, ',.1f') + ' K' : {unit} + format({e}, ',.0f'))"
def few(e, top, unit="''"): return short(e, unit, f"{top} < 2e7 ? ',.1f' : ',.0f'")
share = lambda e: f"(isValid({e}) ? format({e}, '.1%') : '–')"
def mark(t, data=None, name=None, **u):
    raw = ('interpolate', 'shape', 'path', 'strokeCap')
    m = dict(type=t, encode=dict(update={k: v if isinstance(v, (dict, list)) else V(v) if not isinstance(v, str) or v.startswith('#') or k in raw else S(v) for k, v in u.items()}))
    if t != 'text' and 'tooltip' not in u: m['interactive'] = False
    if data: m['from'] = dict(data=data)
    if name: m['name'] = name
    return m
def text(x, y, t, size=18, fill=INK, align='left', bold=False, data=None, name=None, limit=None, **k):
    if limit: k.update(limit=limit)
    m = mark('text', data, name, x=x, y=y, text=t, fontSize=size, font=V(F), fontWeight=bold if isinstance(bold, dict) else V('bold' if bold else 'normal'), fill=fill, align=V(align), baseline=V('alphabetic'), **k)
    m['interactive'] = False; return m
def line(x, y, parts, tag):
    """One sentence with bold or coloured words: each part starts where the last one ends."""
    o = []
    for i, (t, size, fill, bold) in enumerate(parts):
        o.append(text(x if i == 0 else f'datum.bounds.x2 + {5}', y, t, size, fill, 'left', bold, f'{tag}{i - 1}' if i else 'one', f'{tag}{i}'))
    return o
def page(b, data, marks, scales=(), signals=(), first=None):
    x, y, w, h = b
    one = dict(name='one', source='dataset', transform=[dict(type='window', ops=['row_number'], **{'as': ['_n']}), flt('datum._n == 1')])
    return {'$schema': 'https://vega.github.io/schema/vega/v5.json', 'width': round(w), 'height': round(h), 'padding': 0, 'autosize': 'none', 'signals': list(signals), 'data': [dict(name='dataset'), one, *data], 'scales': list(scales),
            'marks': [dict(type='group', encode=dict(update=dict(x=V(-round(x, 1)), y=V(-round(y, 1)))), marks=marks)]}
rows = lambda *t, name='r': dict(name=name, source='dataset', transform=list(t))
rank = lambda f, order='descending', as_='n': dict(type='window', sort=dict(field=f, order=order), ops=['row_number'], **{'as': [as_]})
most = lambda f, as_='mx', op='max': dict(type='joinaggregate', ops=[op], fields=[f], **{'as': [as_]})
def arcs(cx, cy, r, w, p, data='one'):
    a = dict(x=cx, y=cy, innerRadius=r - w, outerRadius=r)
    return [mark('arc', data, startAngle=0, endAngle=6.2832, fill=BAR, **a), mark('arc', data, startAngle=0, endAngle=f'6.2832 * ({p})', fill=BLUE, **a)]

# ---------------------------------------------------------------- page 1
def years(b):
    x0 = X(730); bw = (X(1143) - x0) / 4; base = Y1(190) - 6; H = 66; v, m, u = D('Value by year'), ONE('Metric name'), ONE('Metric unit'); y = Y1(83) + 47
    r = rows(flt(f'isValid({v})'), most('Value by year'), fm('on', f"{D('Year')} == {D('Chosen year')}"), fm('full', f"{D('Year is complete')} == 1 ? {v} : null"), most('full', 'av', 'mean'), most('Value by year', 'all', 'sum'), fm('cx', f"{x0} + {bw} * ({D('Year')} - 2022.5)"), fm('h', f'{v} / datum.mx * {H}'))
    on = dict(name='on', source='r', transform=[flt('datum.on')])
    return page(b, [r, on, dict(name='avg', source='r', transform=[rank('Year', 'ascending'), flt('datum.n == 1 && isValid(datum.av)')])],
        [text(x0, y, share("data('on')[0]['Value by year'] / data('on')[0].all"), 30, BLUE, 'left', True, 'one', 'a0'), text('datum.bounds.x2 + 7', y, f"'of ' + {m} + ' came from the highlighted year'", 19, data='a0'),
         mark('rect', 'r', x='datum.cx - 42', width=84, y=f'{base} - datum.h', height='datum.h', fill=f"datum.on ? '{BLUE}' : '{BAR}'", tooltip=f"{{'Year': {D('Year')}, 'Value': {short(v, D('Metric unit'))}}}"),
         text('datum.cx', f'{base} - datum.h / 2 + 6', few(v, 'datum.mx', D('Metric unit')), 18, f"datum.on ? '{INK}' : '{MUTED}'", 'center', S("datum.on ? 'bold' : 'normal'"), 'r'),
         mark('rule', 'avg', x=x0, x2=X(1143), y=f'{base} - datum.av / datum.mx * {H}', stroke=MUTED, strokeWidth=1.4, strokeDash=V([5, 4])),
         text(X(1196), f'{base} - datum.av / datum.mx * {H} - 6', "'Average'", 15, MUTED, 'right', data='avg'), text(X(1196), f'{base} - datum.av / datum.mx * {H} + 14', few('datum.av', 'datum.mx', u), 17, MUTED, 'right', True, 'avg')])

def weeks(b):
    """This year against last year. The lines are four-week averages, so single busy weeks do not hide the gap between them."""
    x0, x1, top, base = X(80), X(462), Y1(296), Y1(375); u = ONE('Metric unit'); a, l = D('Value by week'), D('Value by week LY')
    roll = dict(type='window', sort=dict(field='Week'), ops=['mean', 'mean'], fields=['Value by week', 'Value by week LY'], frame=[-3, 0], **{'as': ['a', 'l']})
    r = rows(flt(f'isValid({a})'), roll, fm('l', f'isValid({l}) ? datum.l : null'), fm('b', 'isValid(datum.l) ? datum.l : datum.a'), fm('lo_', 'min(datum.a, datum.b)'), fm('hi_', 'max(datum.a, datum.b)'), most('lo_', 'lo', 'min'), most('hi_', 'hi'),
             fm('raw', 'max(datum.hi - datum.lo, 1) / 2.5'), fm('ten', 'pow(10, floor(log(datum.raw) / LN10))'), fm('step', 'datum.ten * (datum.raw / datum.ten > 5 ? 10 : datum.raw / datum.ten > 2 ? 5 : datum.raw / datum.ten > 1 ? 2 : 1)'),
             fm('d0', 'floor(datum.lo / datum.step) * datum.step'), fm('d1', 'ceil(datum.hi / datum.step) * datum.step'), dict(type='collect', sort=dict(field='Week')))
    T = "data('r')[0]"; ends = '[1,32,60,91,121,152,182,213,244,274,305,335]'
    mon = dict(name='mon', source='one', transform=[fm('m', 'sequence(0, 12)'), dict(type='flatten', fields=['m']), fm('d', f'{ends}[datum.m]'), fm('e', f'{ends}[datum.m + 1] || 366'), fm('on', f"indexof(split({D('Months pressed')} || '', ','), '' + (datum.m + 1)) >= 0"), fm('l', "timeFormat(datetime(2024, datum.m, 1), '%b')")])
    grid = dict(name='grid', source='one', transform=[fm('v', f'sequence({T}.d0, {T}.d1 + {T}.step / 2, {T}.step)'), dict(type='flatten', fields=['v'])])
    last = dict(name='last', source='r', transform=[rank('Week'), flt('datum.n == 1')])
    sc = [dict(name='x', domain=[1, 52], range=[x0, x1]), dict(name='y', domain=S(f'[{T}.d0, {T}.d1]'), range=[base, top], zero=False)]
    day = lambda f: f"scale('x', clamp((datum.{f} - 1) / 7 + 1, 1, 52))"
    X_, Y_ = dict(scale='x', field='Week'), lambda f: dict(scale='y', field=f)
    y = ONE('Chosen year'); head = lambda x, v, lab, c, col: [mark('rect', 'one', x=x, y=Y1(251), width=4, height=50, fill=c), text(x + 15, Y1(251) + 24, short(ONE(v), u), 29, col, 'left', True, 'one'), text(x + 15, Y1(251) + 47, lab, 17, MUTED, data='one')]
    tick = f"{T}.d1 >= 999500 ? format(datum.v / 1e6, {T}.step % 1e6 ? ',.1f' : ',.0f') + ' M' : {T}.d1 >= 1000 ? format(datum.v / 1e3, {T}.step % 1e3 ? ',.1f' : ',.0f') + ' K' : format(datum.v, ',.0f')"
    return page(b, [r, mon, grid, last], head(X(48), 'Value total', y, BLUE, INK) + head(X(48) + 200, 'Value LY total', f'{y} - 1', GREY, VALUE) + [
        text(X(467), Y1(251) + 24, f"{ONE('Metric name')} by week".replace(' by week', " + ' by week'"), 18, INK, 'right', True, 'one'), text(X(467), Y1(251) + 47, "'Four-week average'", 17, MUTED, 'right', data='one'),
        mark('rect', 'mon', x=day('d'), x2=day('e'), y=top, y2=base, fill=BLUE, fillOpacity='datum.on ? .16 : 0'),
        mark('rule', 'grid', x=x0 - 4, x2=x1 + 6, y="scale('y', datum.v)", stroke='#DEDEDE', strokeWidth=1), text(x0 - 12, "scale('y', datum.v) + 5", tick, 16, MUTED, 'right', data='grid'),
        mark('area', 'r', x=X_, y=Y_('hi_'), y2=Y_('b'), fill=BLUE, fillOpacity=.28), mark('area', 'r', x=X_, y=Y_('lo_'), y2=Y_('b'), fill=GREY, fillOpacity=.28),
        mark('line', 'r', x=X_, y=Y_('l'), stroke=GREY, strokeWidth=2, defined='isValid(datum.l)', strokeJoin=V('round')), mark('line', 'r', x=X_, y=Y_('a'), stroke=BLUE, strokeWidth=3.4, strokeJoin=V('round'), strokeCap=V('round')),
        mark('symbol', 'last', x=X_, y=Y_('a'), size=110, fill=BLUE, stroke='#FFFFFF', strokeWidth=2),
        mark('rect', 'r', x="scale('x', datum.Week) - 3.5", width=7, y=top, y2=base, fill='#FFFFFF', fillOpacity=.001, tooltip=f"{{'Week': datum.Week, 'This year': {short(a, D('Metric unit'))}, 'Last year': {short(l, D('Metric unit'))}}}"),
        text(f"({day('d')} + {day('e')}) / 2", Y1(389), 'datum.l', 17, f"datum.on ? '{INK}' : '{MUTED}'", 'center', S("datum.on ? 'bold' : 'normal'"), 'mon')], sc)

def weekdays(b):
    v, u = D('Value'), D('Metric unit'); xl = X(657); st = (X(1165) - xl) / 7; base = Y1(373)
    r = rows(flt(f'isValid({v})'), rank('Value'), most('Value'), most('Value', 'all', 'sum'), fm('on', 'datum.n <= 3'), fm('t3', f'datum.on ? {v} : 0'), most('t3', 's3', 'sum'), fm('cx', f'{xl} + {st} * (datum.n - .5)'), fm('h', f'max({v}, 0) / datum.mx * 112'))
    return page(b, [r], line(X(641), Y1(258), [("'The highlighted weekdays made'", 19, INK, False), (share("data('r')[0].s3 / data('r')[0].all"), 28, BLUE, True), ("'of'", 19, INK, False), (ONE('Metric name'), 19, INK, True)], 'a') + [
        mark('rule', 'one', x=xl, x2=X(1165), y=base, stroke=BAR, strokeWidth=1.4),
        mark('rect', 'r', x='datum.cx - 18', width=36, y=f'{base} - datum.h', height='datum.h', fill=f"datum.on ? '{BLUE}' : '{BAR}'", tooltip=f"{{'Day': {D('Weekday')}, 'Value': {short(v, u)}, 'Share': {share(v + ' / datum.all')}}}"),
        text('datum.cx', f'{base} - datum.h - 10', short(v, u), 18, f"datum.on ? '{INK}' : '{MUTED}'", 'center', S("datum.on ? 'bold' : 'normal'"), 'r'), text('datum.cx', Y1(388), D('Weekday'), 18, MUTED, 'center', data='r')])

def chain(b):
    cx, cy, r, w = CHAIN_RING; p = f"{ONE('Top chain value')} / {ONE('Value')}"; x = X(158); c = x + 98; u = ONE('Metric unit')
    return page(b, [], arcs(cx, cy, r, w, p) + [text(c, Y1(438) + 22, f"{ONE('Top chain')} + ' makes up'", 20, INK, 'center', data='one'), text(c, Y1(438) + 58, share(p), 30, BLUE, 'center', True, 'one')] + [
        text(c, Y1(438) + 86, f"'of ' + {ONE('Metric name')}", 20, INK, 'center', data='one'),
        mark('rect', 'one', x=x + 22, y=cy + 38, width=12, height=12, fill=BLUE), text(x + 42, cy + 49, f"{ONE('Top chain')} + ' ' + {short(ONE('Top chain value'), u)}", 18, MUTED, data='one'),
        mark('rect', 'one', x=x + 22, y=cy + 66, width=12, height=12, fill=BADGE), text(x + 42, cy + 77, f"'Others ' + {short('(' + ONE('Value') + ' - ' + ONE('Top chain value') + ')', u)}", 18, MUTED, data='one')])

def quarters(b):
    v, u = D('Value'), D('Metric unit'); Q = D('Quarter'); inks = f"['#FFFFFF', '{INK}', '{INK}', '#FFFFFF'][{Q} - 1]"; cx = f'{QUARTER_X[0] + QUARTER_W / 2} + 175 * ({Q} - 1)'; my = QUARTER_Y + QUARTER_H / 2
    r = dict(name='r', source='one', transform=[fm('Quarter', '[1, 2, 3, 4]'), dict(type='flatten', fields=['Quarter']), dict(type='lookup', **{'from': 'dataset'}, key='Quarter', fields=['Quarter'], values=['Value'], **{'as': ['Value']}), most('Value', 'all', 'sum')])      # all four cards keep their label when a month button empties one
    return page(b, [r], line(X(322), Y1(434), [("'Quarterly view by'", 20, INK, False), (ONE('Metric name'), 20, INK, True)], 'a') + [
        text(cx, my + 4, short(v, u), 26, inks, 'center', True, 'r'), text(cx, my + 30, f"'Quarter 0' + {Q}", 19, inks, 'center', True, 'r'),
        text(cx, my + 52, f"{Q} * 3 > {D('Months in year')} && {Q} * 3 - 3 < {D('Months in year')} ? 'so far' : ''", 17, inks, 'center', data='r'),
        text(f'{cx} + {QUARTER_W / 2 - 6}', QUARTER_Y + QUARTER_H - 2, f"isValid({v}) ? format({v} / datum.all, '.0%') : '–'", 19, INK, 'center', data='r')])

def dots(b):
    n = ONE('Metric name'); o = []
    for i, k in enumerate(('Net sales', 'Bottles', 'Orders')):
        x = b[0] + 10 + i * b[2] / 3; y = b[1] + 14
        o += [mark('symbol', 'one', x=x, y=y, size=200, fill='#FFFFFF', stroke=INK, strokeWidth=1.6), mark('symbol', 'one', x=x, y=y, size=66, fill=INK, fillOpacity=f"{n} == '{k}' ? 1 : 0")]
    return page(b, [], o)

# ---------------------------------------------------------------- page 2
def top_bars(b, dim, f):
    v = D(f); x0 = b[0] + 23 * 1.5527; y0 = b[1] + 72
    if dim == 'Product': size = r"/\s(\d[\d.]*(?:ml|L))$/"; a, z = f"replace({D(dim)}, {size}, '')", f"({D(dim)}.match ? '' : '') + slice({D(dim)}, length(replace({D(dim)}, {size}, '')) + 1)"
    else: a, z = f"split({D(dim)}, ', ')[0]", f"replace(split({D(dim)}, ', ')[1] || '', /\\s\\(\\d+\\)$/, '')"
    z = z.replace(f"({D(dim)}.match ? '' : '') + ", '')
    r = rows(flt(f'isValid({v})'), rank(f), flt('datum.n <= 5'), most(f), fm('y', f'{y0} + 66 * (datum.n - 1)'), fm('a', a), fm('z', z))
    return page(b, [r], [mark('rect', 'r', x=x0, width=205, y='datum.y', height=46, fill='#E6E6E6', cornerRadius=2), mark('rect', 'r', x=x0, width=f'max({v}, 0) / datum.mx * 205', y='datum.y', height=46, fill=BLUE, cornerRadius=2),
        text(x0 + 10, 'datum.y + 21', 'datum.a', 18, data='r', limit=188), text(x0 + 10, 'datum.y + 39', 'datum.z', 16, '#404040', data='r'), text(x0 + 216, 'datum.y + 30', short(v, "'$'"), 19, MUTED, data='r'),
        mark('rect', 'r', x=x0, width=290, y='datum.y', height=46, fill='#FFFFFF', fillOpacity=.001, tooltip=f"{{'{dim}': {D(dim)}, 'Net sales': {short(v, chr(39) + '$' + chr(39))}}}")])
def top_ring(b, ring, f):
    cx, cy, r, w = ring; p = ONE(f)
    return page(b, [], arcs(cx, cy, r, w, p) + [mark('rect', 'one', x=cx + 112, y=cy - 60, width=3, height=48, fill=BLUE), text(cx + 124, cy - 44, "'Top 5'", 19, data='one'), text(cx + 124, cy - 14, share(p), 30, BLUE, 'left', True, 'one'),
        mark('rect', 'one', x=cx + 112, y=cy + 8, width=3, height=48, fill=GREY), text(cx + 124, cy + 24, "'Others'", 19, data='one'), text(cx + 124, cy + 53, share(f'1 - {p}'), 26, VALUE, 'left', True, 'one')])
def category(b):
    v = D('Net sales'); xa = X(711) + 22
    r = rows(flt(f'isValid({v})'), rank('Net sales'), flt('datum.n <= 8'), most('Net sales'), fm('y', f'{Y2(152)} + 45 * (datum.n - 1)'), fm('w', f'max({v}, 0) / datum.mx * 122'))
    return page(b, [r], [text(xa - 10, 'datum.y + 22', f"replace({D('Category')}, 'Specialty packages', 'Gift packs')", 18, MUTED, 'right', data='r', limit=116), mark('rect', 'r', x=xa, y='datum.y', width='datum.w', height=33, fill=f"datum.n <= 3 ? '{BLUE}' : '{BAR}'", tooltip=f"{{'Category': {D('Category')}, 'Net sales': {short(v, chr(39) + '$' + chr(39))}}}"),
        text(f'{xa} + datum.w + 9', 'datum.y + 22', short(v, "'$'"), 18, data='r'), mark('rule', 'one', x=xa, y=Y2(147), y2=Y2(355), stroke=BAR, strokeWidth=1.4)])
def price(b):
    o = []; tot = f"({ONE('Everyday sales')} + {ONE('Premium sales')})"
    for cx, f, c, top, name in ((X(973), 'Everyday sales', BLUE, 'Price below $30', 'Everyday'), (X(1127), 'Premium sales', ORANGE, '$30 and above', 'Premium')):
        p = f'{ONE(f)} / {tot}'
        o += [text(cx, Y2(173), f"'{top}'", 19, INK, 'center', data='one'), mark('symbol', 'one', x=cx, y=Y2(219), size=4 * 56 ** 2, fill=BAR), mark('symbol', 'one', x=cx, y=Y2(219), size=f'{4 * 56 ** 2} * ({p})', fill=c),
              text(cx, Y2(281), share(p), 34, c, 'center', True, 'one'), text(cx, Y2(299), f"'{name}'", 21, INK, 'center', data='one'), text(cx, Y2(325), short(ONE(f), "'$'"), 29, c, 'center', True, 'one'), text(cx, Y2(340), "'Net sales'", 17, VALUE, 'center', data='one', fontStyle=V('italic'))]
    return page(b, [], o)
def updown(b):
    o = []; tot = f"({ONE('Stores up')} + {ONE('Stores down')})"
    for (x, y, w, h), f, c, last in ((DARK[0], 'Stores down', ORANGE, 'Fell'), (DARK[1], 'Stores up', BLUE, 'Grew')):
        p = f'{ONE(f)} / {tot}'
        o += line(x + 12, y + 34, [("'Stores that'", 19, '#FFFFFF', False), (f"'{last}'", 19, '#FFFFFF', True)], last) + [mark('rect', 'one', x=x + 12, y=y + 52, width=142, height=20, fill=BAR), mark('rect', 'one', x=x + 12, y=y + 52, width=f'142 * ({p} || 0)', height=20, fill=c), text(x + w - 8, y + 68, f"{tot} > 0 ? {share(p)} : '–'", 17, '#FFFFFF', 'right', data='one')]
    return page(b, [], o)
def regions(b):
    """A column for each region, or for the largest counties when one region is in view."""
    v = D('Net sales'); x0 = X(650); w = X(910) - x0; base = Y2(468); many = "data('count')[0].n > 1"
    codes = json.dumps({'Central': 'C', 'East Central': 'EC', 'West Central': 'WC', 'North Central': 'NC', 'South Central': 'SC', 'Northeast': 'NE', 'Northwest': 'NW', 'Southeast': 'SE', 'Southwest': 'SW'}).replace('"', "'")
    count = rows(flt(f'isValid({v})'), dict(type='aggregate', ops=['distinct'], fields=['Region'], **{'as': ['n']}), name='count')
    r = rows(flt(f'isValid({v})'), fm('place', f"{many} ? {D('Region')} : {D('County')}"), dict(type='aggregate', groupby=['place'], ops=['sum'], fields=['Net sales'], **{'as': ['v']}), rank('v'), most('v'), most('v', 'all', 'sum'), flt(f'datum.n <= ({many} ? 9 : 6)'), dict(type='joinaggregate', ops=['count'], **{'as': ['k']}),
             fm('step', f'{w} / datum.k'), fm('cx', f'{x0} + datum.step * (datum.n - .5)'), fm('h', 'max(datum.v, 0) / datum.mx * 74'), fm('on', 'datum.n == 1'), fm('l', f'{many} ? {codes}[datum.place] : datum.place'), dict(type='collect', sort=dict(field='n')))
    T = "data('r')[0]"; first = f"{many} ? 'The ' + {T}.place + ' region' : {T}.place + ' County'"
    return page(b, [count, r], [text(x0 + 90, Y2(389) - 4, first, 19, data='one')] + line(x0 + 90, Y2(389) + 24, [("'made'", 19, INK, False), (share(f'{T}.v / {T}.all'), 28, BLUE, True), ("'of'", 19, INK, False), ("'Net sales'", 19, INK, True)], 'c') + [
        mark('rule', 'one', x=x0, x2=X(910), y=base, stroke=BAR, strokeWidth=1.4), mark('rect', 'r', x='datum.cx - 16', width=32, y=f'{base} - datum.h', height='datum.h', fill=f"datum.on ? '{BLUE}' : '{BAR}'", tooltip=f"{{'Place': datum.place, 'Net sales': {short('datum.v', chr(39) + '$' + chr(39))}, 'Share': {share('datum.v / datum.all')}}}"),
        text('datum.cx', Y2(484), 'datum.l', 16, MUTED, 'center', data='r', limit='datum.step - 4'), text('datum.cx', f'{base} - datum.h - 7', few('datum.v', '(datum.mx < 2e8 && datum.step > 60 ? 1 : 2e7)'), 16, f"datum.on ? '{INK}' : '{MUTED}'", 'center', S("datum.on ? 'bold' : 'normal'"), 'r')])

WORLD = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'world.json')))
def world(b):
    """Where the drinks come from, on a world map. Only origins that the category name states."""
    v = D('Net sales'); mx, my = X(941), Y2(434)
    r = rows(flt(f'isValid({v})'), most('Net sales', 'all', 'sum'), flt(f"isValid(spots[{D('Origin')}])"), rank('Net sales'), most('Net sales'), fm('p', f"spots[{D('Origin')}]"), fm('x', f'{mx} + datum.p[0]'), fm('y', f'{my} + datum.p[1]'), fm('r', f'max(30 * sqrt(max({v}, 0) / datum.mx), 13)'), dict(type='collect', sort=dict(field='n')))
    T = "data('r')[0]"
    s = page(b, [r], [text(X(955), Y2(395), f"'Drinks from ' + ({T}.Origin == 'United States' ? 'the ' : '') + {T}.Origin", 20, data='one')] + line(X(955), Y2(395) + 29, [("'Contributed'", 20, INK, False), (share(f"{T}['Net sales'] / {T}.all"), 29, BLUE, True), ("'of'", 20, INK, False), ("'Net sales'", 20, INK, True)], 'a') + [
        mark('path', 'one', x=mx, y=my, path=WORLD['path'], fill=MAP),
        mark('symbol', 'r', x='datum.x', y='datum.y', size='4 * datum.r * datum.r', fill=f"datum.n == 1 ? '{BLUE}' : '{BAR}'", tooltip=f"{{'Origin': {D('Origin')}, 'Net sales': {short(v, chr(39) + '$' + chr(39))}, 'Share': {share(v + ' / datum.all')}}}"),
        text('datum.x', 'datum.y + 6', few(v, 'datum.mx'), 17, INK, 'center', S("datum.n == 1 ? 'bold' : 'normal'"), 'r')])
    s['signals'] = [dict(name='spots', value=WORLD['at'])]
    return s

# ---------------------------------------------------------------- page 3
sg = lambda e: f"(({e}) < 0 ? '−' : '+') + {short(f"abs({e})", chr(39) + '$' + chr(39))}"
pc = lambda e: f"format({e}, '+.1%')"
NONE = lambda x, y, ok: text(x, y, "'No earlier year to compare with'", 19, MUTED, data='one', opacity=f'{ok} ? 0 : 1')
def bridge(b):
    """Last year to this year in three steps. The two years are level lines, so the steps can be drawn large enough to read."""
    x0, st = 950, 182; top, bot = 268, 398; n, l = ONE('Net sales'), ONE('Net sales LY'); ok = f'isValid({l})'
    r = dict(name='r', source='one', transform=[flt(ok.replace("data('one')[0]", 'datum')), fm('v', f"[{D('Volume effect')}, {D('Price effect')}, {D('Mix effect')}]"), fm('i', '[0, 1, 2]'), dict(type='flatten', fields=['v', 'i']),
        dict(type='window', sort=dict(field='i'), ops=['sum'], fields=['v'], **{'as': ['c']}), fm('z', f"{D('Net sales LY')} + datum.c"), fm('a', 'datum.z - datum.v'), fm('lo_', 'min(datum.a, datum.z)'), fm('hi_', 'max(datum.a, datum.z)'), most('lo_', 'lo', 'min'), most('hi_', 'hi'),
        fm('d', f"{D('Net sales')} - {D('Net sales LY')}"), fm('same', 'datum.v * datum.d > 0 ? abs(datum.v) : 0'), most('same', 'all', 'sum'), rank('same'), fm('x', f'{x0} + {st} * (datum.i + 1)')])
    Y = lambda e: f'{bot} - ({e} - datum.lo) / max(datum.hi - datum.lo, 1) * {bot - top}'
    big_ = dict(name='big', source='r', transform=[flt('datum.n == 1')]); end = dict(name='end', source='r', transform=[flt('datum.i == 2')]); start = dict(name='start', source='r', transform=[flt('datum.i == 0')])
    head = [text(944, 215, "datum.d < 0 ? ['Fewer bottles', 'Lower prices', 'A cheaper product mix'][datum.i] : ['More bottles', 'Higher prices', 'A dearer product mix'][datum.i]", 19, INK, 'left', True, 'big', 'h0'), text('datum.bounds.x2 + 5', 215, "'made'", 19, data='h0', name='h1'),
            text('datum.bounds.x2 + 5', 215, share("data('big')[0].same / data('big')[0].all"), 28, BLUE, 'left', True, 'h1', 'h2'), text('datum.bounds.x2 + 5', 215, "data('big')[0].d < 0 ? 'of the lost sales' : 'of the added sales'", 19, data='h2')]
    lvl = lambda d, i, e, c: [mark('rect', d, x=x0 + st * i, width=138, y=Y(e) + ' - 3', height=6, fill=c)]
    lab = lambda i, t, bold=False: text(x0 + st * i + 69, 438, t, 18, INK if bold else MUTED, 'center', bold, 'one')
    return page(b, [r, big_, end, start], head + [
        mark('rule', 'r', x=f'datum.x - {st - 138}', x2='datum.x', y=Y('datum.a'), stroke=GREY, strokeWidth=1.4, strokeDash=V([4, 4])), mark('rule', 'end', x='datum.x + 138', x2=f'datum.x + {st}', y=Y('datum.z'), stroke=GREY, strokeWidth=1.4, strokeDash=V([4, 4])),
        *lvl('start', 0, 'datum.a', GREY), *lvl('end', 4, 'datum.z', BLUE),
        mark('rect', 'r', x='datum.x', width=138, y=Y('datum.hi_'), y2=f"max({Y('datum.lo_')}, {Y('datum.hi_')} + 3)", fill=f"datum.v < 0 ? '{ORANGE}' : '{BLUE}'", tooltip=f"{{'Effect': ['Bottles', 'Price', 'Product mix'][datum.i], 'Change': {sg('datum.v')}, 'Of last year': format(datum.v / {D('Net sales LY')}, '+.1%')}}"),
        text('datum.x + 69', Y('datum.hi_') + ' - 9', sg('datum.v'), 20, INK, 'center', True, 'r'),
        text(x0 + 69, Y('datum.a') + ' - 12', short('datum.a', "'$'"), 20, MUTED, 'center', True, 'start'), text(x0 + st * 4 + 69, Y('datum.z') + ' - 12', short('datum.z', "'$'"), 20, INK, 'center', True, 'end'),
        lab(0, f"{ONE('Chosen year')} - 1"), lab(1, "'Bottles'"), lab(2, "'Price'"), lab(3, "'Product mix'"), lab(4, ONE('Chosen year'), True), NONE(944, 215, ok)])
def store_moves(b):
    c = ONE('Same store change'); ok = f'isValid({c})'; xz, w = 372, 112
    r = dict(name='r', source='one', transform=[flt(ok.replace("data('one')[0]", 'datum')), fm('v', f"[{D('Same store losses')}, {D('Same store gains')}, {D('New store sales')} || 0, -({D('Lost store sales LY')} || 0)]"), fm('k', f"[{D('Stores down')}, {D('Stores up')}, {D('New stores')}, {D('Lost stores')}]"),
        fm('l', "['Fell', 'Grew', 'New', 'Lost']"), fm('i', '[0, 1, 2, 3]'), dict(type='flatten', fields=['v', 'k', 'l', 'i']), fm('s', 'abs(datum.v)'), most('s'), fm('y', '562 + 50 * datum.i'), fm('w', f'datum.s / datum.mx * {w}')])
    side = 'datum.v < 0'
    return page(b, [r], [text(66, 523, "'Stores that bought in both years'", 19, INK, 'left', False, 'one', opacity=f'{ok} ? 1 : 0', name='h0')] + [text('datum.bounds.x2 + 5', 523, f"{ok} ? ({c} < 0 ? 'lost' : 'added') : ''", 19, data='h0', name='h1'), text('datum.bounds.x2 + 5', 523, f"{ok} ? {short(f'abs({c})', chr(39) + '$' + chr(39))} : ''", 28, BLUE, 'left', True, 'h1'),
        text(66, 'datum.y + 22', 'datum.l', 19, INK, 'left', True, 'r', 'n0'), text(122, 'datum.y + 22', "format(datum.k, ',') + ' stores'", 18, MUTED, data='r'),
        mark('rect', 'r', x=f'{side} ? {xz} - datum.w : {xz}', width='datum.w', y='datum.y', height=33, fill=f"{side} ? '{ORANGE}' : '{BLUE}'", tooltip=f"{{'Stores': datum.l, 'Count': format(datum.k, ','), 'Change': {sg('datum.v')}}}"),
        mark('rule', 'r', x=xz, y='datum.y - 8', y2='datum.y + 41', stroke=GREY, strokeWidth=1.4),
        text(f'{side} ? {xz} + 10 : {xz} + datum.w + 10', 'datum.y + 22', sg('datum.v'), 18, INK, 'left', True, 'r'), NONE(66, 523, ok)])
def places(b):
    """Growth of each region, or of the largest counties when one region is in view, beside the growth of the state."""
    a, l, s_ = D('Net sales'), D('Net sales LY'), ONE('State change %'); many = "data('count')[0].n > 1"; x0, W = 646, 664; top, bot = 578, 690
    count = rows(flt(f'isValid({l})'), dict(type='aggregate', ops=['distinct'], fields=['Region'], **{'as': ['n']}), name='count')
    r = rows(flt(f'isValid({l}) && isValid({a})'), fm('p', f"{many} ? {D('Region')} : {D('County')}"), dict(type='aggregate', groupby=['p'], ops=['sum', 'sum'], fields=['Net sales', 'Net sales LY'], **{'as': ['a', 'l']}), rank('l'), flt(f'datum.n <= ({many} ? 9 : 9)'), fm('g', 'datum.a / datum.l - 1'), rank('g', as_='i'), dict(type='joinaggregate', ops=['count', 'min', 'max'], fields=['p', 'g', 'g'], **{'as': ['k', 'mn', 'mx']}),
        fm('s', s_), fm('lo', 'min(datum.mn, datum.s, 0)'), fm('hi', 'max(datum.mx, datum.s, 0)'), fm('st', f'{W} / datum.k'), fm('cx', f'{x0} + datum.st * (datum.i - .5)'), fm('w', f"split({many} ? replace(datum.p, /^(North|South)(east|west)$/, '$1$2') : datum.p, ' ')"), dict(type='collect', sort=dict(field='i')))
    Y = lambda e: f'{bot} - ({e} - datum.lo) / max(datum.hi - datum.lo, .0001) * {bot - top}'
    one = dict(name='f', source='r', transform=[flt('datum.i == 1')]); dif = 'datum.g - datum.s'
    return page(b, [count, r, one], [text(x0, 523, f"datum.p + ({many} ? '' : ' County')", 19, INK, 'left', True, 'f', 'h0'), text('datum.bounds.x2 + 5', 523, f"{dif.replace('datum', 'data(chr)[0]')} >= 0 ? 'beat the state by' : 'trailed the state by'".replace('chr', "'f'"), 19, data='h0', name='h1'), text('datum.bounds.x2 + 5', 523, "format(abs(data('f')[0].g - data('f')[0].s) * 100, '.1f')", 28, BLUE, 'left', True, 'h1', 'h2'), text('datum.bounds.x2 + 5', 523, "'points'", 19, data='h2'),
        mark('rect', 'r', x='datum.cx - 21', width=42, y=f"min({Y('datum.g')}, {Y('0')})", y2=f"max({Y('datum.g')}, {Y('0')})", fill=f"datum.g >= datum.s ? '{BLUE}' : '{BADGE}'", tooltip=f"{{'Place': datum.p, 'Growth': {pc('datum.g')}, 'State': {pc('datum.s')}, 'Net sales': {short('datum.a', chr(39) + '$' + chr(39))}}}"),
        mark('rule', 'f', x=x0, x2=x0 + W, y=Y('0'), stroke=MUTED, strokeWidth=1.2), mark('rule', 'f', x=x0, x2=x0 + W, y=Y('datum.s'), stroke=INK, strokeWidth=1.6, strokeDash=V([5, 4])),
        text(x0 + W, 552, "'State ' + " + pc('datum.s'), 17, INK, 'right', True, 'f'), mark('rule', 'f', x=x0 + W - 122, x2=x0 + W - 98, y=547, stroke=INK, strokeWidth=1.6, strokeDash=V([5, 4])),
        *[text('datum.cx', f"datum.g >= 0 ? {Y('datum.g')} - 8 : {Y('datum.g')} + 19", pc('datum.g'), 17, INK, 'center', True, 'r', **k) for k in (dict(stroke=PANEL, strokeWidth=6), {})], text('datum.cx', 730, 'datum.w', 16, MUTED, 'center', data='r', limit='datum.st - 4', lineHeight=17), NONE(x0, 523, "length(data('f')) > 0")])
def calls(b):
    a, l = D('Call now'), D('Call last year'); x0 = 1384; W = 330
    r = rows(flt(f'isValid({a})'), fm('d', f'{l} - {a}'), rank('d'), flt('datum.n <= 6'), most('Call last year'), dict(type='joinaggregate', ops=['sum'], fields=['d'], **{'as': ['all']}), fm('y', '606 + 72 * (datum.n - 1)'), fm('nm', f"split({D('Store')}, ', ')[0]"), fm('tw', f"replace(split({D('Store')}, ', ')[1] || '', /\\s\\(\\d+\\)$/, '')"))
    y = ONE('Chosen year')
    return page(b, [r, dict(name='f', source='r', transform=[flt('datum.n == 1')])], line(x0, 566, [("'These six lost'", 19, INK, False), (f"length(data('f')) ? {short(ONE('x').replace(ONE('x'), 'data(chr)[0].all').replace('chr', chr(39) + 'f' + chr(39)), chr(39) + '$' + chr(39))} : '–'", 28, BLUE, True)], 'a') + [
        mark('rect', 'one', x=1716, y=553, width=12, height=12, fill=BLUE), text(1734, 565, y, 17, MUTED, data='one'), mark('rect', 'one', x=1784, y=553, width=12, height=12, fill=BADGE), text(1802, 565, f'{y} - 1', 17, MUTED, data='one'),
        text(x0, 'datum.y', 'datum.nm', 18, INK, 'left', True, 'r', 'n0', limit=250), text('datum.bounds.x2 + 7', 'datum.datum.y', 'datum.datum.tw', 17, MUTED, data='n0', limit=130),
        mark('rect', 'r', x=x0, width=f'{l} / datum.mx * {W}', y='datum.y + 9', height=22, fill=BADGE), mark('rect', 'r', x=x0, width=f'max({a}, 0) / datum.mx * {W}', y='datum.y + 9', height=22, fill=BLUE),
        text(1854, 'datum.y + 27', "'−' + " + short('datum.d', "'$'"), 20, ORANGE, 'right', True, 'r'),
        mark('rect', 'r', x=x0, width=470, y='datum.y - 18', height=52, fill='#FFFFFF', fillOpacity=.001, tooltip=f"{{'Store': {D('Store')}, 'This year': {short(a, chr(39) + '$' + chr(39))}, 'Last year': {short(l, chr(39) + '$' + chr(39))}, 'Change': format({a} / {l} - 1, '+.1%')}}")])
def steps(b):
    k = ONE('Stores to call'); ok = f'isValid({k})'; o = []
    for x, c, h, v, n1, n2 in zip(STEP_X, ('#FFFFFF', INK, '#FFFFFF'), ('1  Call first', '2  Win back half', '3  Learn from'),
            (f"format({k}, ',') + ({k} == 1 ? ' store' : ' stores')", short(ONE('Half won back'), "'$'"), ONE('Best place')),
            (f"'They made ' + {share(ONE('Stores to call share'))}", f"'Adds ' + {share(ONE('Half won back %'))}", f"'Sales ' + {pc(ONE('Best place growth'))}"), ("'of the losses'", "'to net sales'", f"'State ' + {pc(ONE('State change %'))}")):
        o += [text(x + 20, STEP_Y + 38, f"'{h}'", 19, c, 'left', True, 'one'), text(x + 20, STEP_Y + 88, f"{ok} ? {v} : '–'", 29, c, 'left', True, 'one', limit=STEP_W - 30), text(x + 20, STEP_Y + 124, f"{ok} ? {n1} : ''", 18, c, data='one'), text(x + 20, STEP_Y + 147, f"{ok} ? {n2} : ''", 18, c, data='one')]
    return page(b, [], o)
