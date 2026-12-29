"""Build the light report from the shared layout. It is the light twin of make_dark_report.py: same pages, same charts, same data model, same three colours.

Usage: python make_light_report.py <folder of Lucide SVG files>
Colours: Deep Space for words and falls, Mist Grey for everything in the background, Lime for the point of each chart, gains and buttons in use.
Lime words cannot be read on a light page, so a key figure is Deep Space text on a lime tab.
"""
import os, re, shutil, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); WORK = os.path.join(tempfile.gettempdir(), 'light_build'); T = WORK + '/tools/'
SPACE, MIST, LIME = '#0A0D17', '#C7CCD6', '#E0F354'
PANEL, SLATE, STEEL = '#EFF1F5', '#6F788E', '#565E72'      # steps between Mist Grey, white and Deep Space
shutil.rmtree(WORK, ignore_errors=True); shutil.copytree(ROOT + '/tools', T, ignore=shutil.ignore_patterns('__pycache__'))
def edit(f, pairs=(), fn=None):
    s = open(T + f, encoding='utf-8').read()
    if fn: s = fn(s)
    for a, b in pairs:
        assert a in s, (f, a[:90]); s = s.replace(a, b)
    open(T + f, 'w', encoding='utf-8').write(s)

edit('layout.py', fn=lambda s: re.sub(r'BLUE, INK, LIME.*\nMUTED, VALUE.*', f"""BLUE, INK, LIME, ORANGE, PANEL, BAR, BADGE, GREY, MAP, TEAL = '{LIME}', '{SPACE}', '{MIST}', '{SPACE}', '{PANEL}', '{MIST}', '#B3BAC8', '#9AA2B3', '{MIST}', '{LIME}'
MUTED, VALUE = '{STEEL}', '{SLATE}'""", s))

TAB = '''
EDGE = '#A3B51F'
def tabs(marks):
    """Put a lime tab behind each key figure: the text, the tab at the size of that text, then the text again."""
    o, keys = [], set()
    for i, m in enumerate(marks):
        u = m['encode']['update']; key = m['type'] == 'text' and u.get('fill') == V(BLUE)
        if key or m.get('from', {}).get('data') in keys:      # a little more air on both sides of a tab
            if 'signal' in u.get('x', {}): u['x'] = S(u['x']['signal'].replace('bounds.x2 + 5', 'bounds.x2 + 10'))
        if key:
            u['fill'] = V(INK); m.setdefault('name', f'key{i}'); keys.add(m['name']); again = {k: v for k, v in m.items() if k != 'name'}
            o += [m, mark('rect', m['name'], x='datum.bounds.x1 - 4', x2='datum.bounds.x2 + 4', y='datum.bounds.y1 - 1', y2='datum.bounds.y2 + 1', fill=BLUE, cornerRadius=4, opacity="datum.text ? 1 : 0"), again]
        else:
            if m['type'] in ('rect', 'arc') and 'fill' in u and BLUE in json.dumps(u['fill']) and 'fillOpacity' not in u:      # a thin darker lime edge keeps lime shapes clear on the light panel
                f = u['fill']; u['strokeWidth'] = V(1.2); u['stroke'] = V(EDGE) if 'value' in f else S(f['signal'].replace(BLUE, EDGE).replace(BAR, 'transparent').replace(BADGE, 'transparent').replace(ORANGE, 'transparent'))
            o.append(m)
    return o
'''
edit('charts.py', [
    ("def page(b, data, marks, scales=(), signals=(), first=None):\n    x, y, w, h = b", TAB.strip('\n') + "\ndef page(b, data, marks, scales=(), signals=(), first=None):\n    x, y, w, h = b; marks = tabs(marks)"),
    ("'#404040'", 'INK'), ("'#DEDEDE'", "'#DDE1E8'"), ("fill='#E6E6E6'", "fill='#E1E4EA'"), ("'datum.bounds.x2 + 7', y,", "'datum.bounds.x2 + 10', y,"),
    ("['#FFFFFF', '{INK}', '{INK}', '#FFFFFF']", "['#FFFFFF', '{INK}', '{INK}', '{INK}']"),
    ("y='datum.y', height=46, fill=BLUE, cornerRadius=2", """y='datum.y', height=46, fill=f"datum.n == 1 ? '{BLUE}' : '{BAR}'", cornerRadius=2"""),
    ("stroke=BLUE, strokeWidth=3.4", 'stroke=INK, strokeWidth=3.2'), ("size=110, fill=BLUE, stroke='#FFFFFF', strokeWidth=2", 'size=130, fill=BLUE, stroke=INK, strokeWidth=2'),
    ("'Value total', y, BLUE, INK", "'Value total', y, INK, INK"),
    ('fill=BLUE, fillOpacity=.28', 'fill=BLUE, fillOpacity=.9'), ("fillOpacity='datum.on ? .16 : 0'", "fillOpacity='datum.on ? .4 : 0'"),
    ("'Everyday sales', BLUE", "'Everyday sales', BLUE"), ("('#FFFFFF', INK, '#FFFFFF')", "(INK, '#FFFFFF', INK)"),
    ("size=f'{4 * 56 ** 2} * ({p})', fill=c)", "size=f'{4 * 56 ** 2} * ({p})', fill=c, stroke=EDGE if c == BLUE else c, strokeWidth=1.2)"), ("29, c, 'center', True, 'one'), text(cx, Y2(340)", "29, INK, 'center', True, 'one'), text(cx, Y2(340)"),
    ("mark('symbol', 'r', x='datum.x', y='datum.y', size='4 * datum.r * datum.r', fill=f\"datum.n == 1 ? '{BLUE}' : '{BAR}'\"", "mark('symbol', 'r', x='datum.x', y='datum.y', size='4 * datum.r * datum.r', stroke=f\"datum.n == 1 ? '{EDGE}' : 'transparent'\", strokeWidth=1.2, fill=f\"datum.n == 1 ? '{BLUE}' : '#FFFFFF'\""),
    ("], last) + [mark('rect', 'one', x=x + 12, y=y + 52, width=142, height=20, fill=BAR)", "], last) + [mark('rect', 'one', x=x + 12, y=y + 52, width=142, height=20, fill='#3A4256')"), ("'Stores down', ORANGE, 'Fell'", "'Stores down', BAR, 'Fell'"),
])
edit('build_report.py', [
    ("f(BLUE, 'default') + f('#8AD6F9', 'interaction:hover') + f(INK, 'selection:selected')", "f('#D9DDE5', 'default') + f(BAR, 'interaction:hover') + f(BLUE, 'selection:selected')"),
    ("fc(INK if clear else WH, 'selection:selected', not clear)", "fc(INK, 'selection:selected', not clear)"),
    ('BLUE if on else GREY, WH if on else INK', "BLUE if on else '#D9DDE5', INK"), ("'Clear Filter', ORANGE, WH", "'Clear Filter', INK, WH"), ("'#404040'", 'INK'), ("NOTE = '#6B6B6B'", 'NOTE = MUTED'),
    ("[('Top 5', BOLD, BLUE)", "[('Top 5', BOLD, INK)"), ('22, BLUE if on else VALUE', '22, INK if on else VALUE'), ("'preview.json'", "'preview_light.json'")])
edit('build_backgrounds.py', [
    ("circle(bx, by, 36, '#fff', SMALL) + icon(n, bx, by, 38, INK, 1.5, TEAL)", 'circle(bx, by, 36, BLUE, SMALL) + icon(n, bx, by, 38, INK, 1.5)'),
    ("icon(n, r[0], r[1], z, INK, 1.5, TEAL)", 'icon(n, r[0], r[1], z, INK, 1.5)'),
    ("(INK, LIME, '#fff', ORANGE), (BAR, '#fff', BAR, '#fff')", "(INK, LIME, '#fff', BLUE), (BAR, '#fff', BAR, '#fff')"),
    ("rect(*DARK[0], '#595959', 4)", 'rect(*DARK[0], INK, 4)'),
    ("circle(c, KPI_Y, 31, '#fff' if dark else INK, SMALL) + icon(n, c, KPI_Y, 34, INK if dark else '#fff', 1.5, TEAL if dark else None)", "circle(c, KPI_Y, 31, BLUE if dark else INK, SMALL) + icon(n, c, KPI_Y, 34, INK if dark else '#fff', 1.5)"),
    ("'#404040' if dark else BAR, 4)", "'#2B334A' if dark else BAR, 4)"), ('(INK, LIME, ORANGE), (', '(BLUE, INK, LIME), ('), ('flood-color="#000" flood-opacity=".22"', 'flood-color="#0A0D17" flood-opacity=".18"')])

for a in (['build_backgrounds.py', *sys.argv[1:2]], ['build_report.py']): subprocess.run([sys.executable, T + a[0], *a[1:]], check=True)
OUT = 'Regional Sales.Report'
shutil.rmtree(f'{ROOT}/{OUT}', ignore_errors=True); shutil.copytree(f'{WORK}/{OUT}', f'{ROOT}/{OUT}'); shutil.copy(f'{WORK}/Regional Sales RLS.pbip', ROOT)
for i in os.listdir(WORK + '/design'): shutil.copy(f'{WORK}/design/{i}', f'{ROOT}/design')
