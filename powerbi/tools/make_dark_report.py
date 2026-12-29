"""Build the dark report from the light one. Same pages, same charts, same data model; only the colours change.

Usage: python make_dark_report.py <folder of Lucide SVG files>
Colours: Deep Space for the page, Mist Grey for words and falls, Lime for the point of each chart, gains and buttons in use.
"""
import os, re, shutil, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); WORK = os.path.join(tempfile.gettempdir(), 'dark_build'); T = WORK + '/tools/'
SPACE, MIST, ACCENT = '#0A0D17', '#C7CCD6', '#E0F354'
PANEL, RAISED, SLATE, STEEL = '#141926', '#20273A', '#38415A', '#8D95A8'      # steps between Deep Space and Mist Grey
shutil.rmtree(WORK, ignore_errors=True); shutil.copytree(ROOT + '/tools', T, ignore=shutil.ignore_patterns('__pycache__'))
def edit(f, pairs=(), fn=None):
    s = open(T + f, encoding='utf-8').read()
    if fn: s = fn(s)
    for a, b in pairs:
        assert a in s, (f, a[:90]); s = s.replace(a, b)
    open(T + f, 'w', encoding='utf-8').write(s)
swap = lambda s, a, b: re.sub(rf'\b{a}\b', b, s)

edit('layout.py', fn=lambda s: re.sub(r'BLUE, INK, LIME.*\nMUTED, VALUE.*', f"""BLUE, INK, LIME, ORANGE, PANEL, BAR, BADGE, GREY, MAP, TEAL = '{ACCENT}', '{SPACE}', '{MIST}', '{MIST}', '{PANEL}', '{SLATE}', '#525C76', '#6F788E', '#2A3247', '{ACCENT}'
MUTED, VALUE, TXT, PAGE, RAISED, WHITE = '{STEEL}', '{STEEL}', '{MIST}', '{SPACE}', '{RAISED}', '#FFFFFF'""", s))

def charts(s):
    s = swap(s, 'INK', 'TXT').replace("'#404040'", 'TXT').replace("'#DEDEDE'", "'#232A3C'").replace("fill='#E6E6E6'", 'fill=RAISED')
    return s
edit('charts.py', [
    ("""f"['#FFFFFF', '{TXT}', '{TXT}', '#FFFFFF'][{Q} - 1]\"""", """f"['{TXT}', '{INK}', '{TXT}', '{INK}'][{Q} - 1]\""""),
    ("""18, f"datum.on ? '{TXT}' : '{MUTED}'", 'center', S("datum.on ? 'bold' : 'normal'"), 'r'),
         mark('rule', 'avg'""", """18, f"datum.on ? '{INK}' : '{TXT}'", 'center', S("datum.on ? 'bold' : 'normal'"), 'r'),
         mark('rule', 'avg'"""),
    ("stroke='#FFFFFF', strokeWidth=2", 'stroke=PANEL, strokeWidth=2'), ("size=200, fill='#FFFFFF'", 'size=200, fill=PANEL'),
    ("y='datum.y', height=46, fill=BLUE, cornerRadius=2", """y='datum.y', height=46, fill=f"datum.n == 1 ? '{BLUE}' : '{BAR}'", cornerRadius=2"""),
    ("'datum.a', 18, data='r', limit=188", """'datum.a', 18, f"datum.n == 1 ? '{INK}' : '{TXT}'", data='r', limit=188"""),
    ("'datum.z', 16, TXT", """'datum.z', 16, f"datum.n == 1 ? '{INK}' : '{TXT}'\""""),
    ("19, '#FFFFFF', False", '19, TXT, False'), ("19, '#FFFFFF', True", '19, TXT, True'), ("17, '#FFFFFF', 'right'", "17, TXT, 'right'"),
    ("""few(v, 'datum.mx'), 17, TXT""", """few(v, 'datum.mx'), 17, f"datum.n == 1 ? '{INK}' : '{TXT}'\""""),
    ("('#FFFFFF', TXT, '#FFFFFF')", "(INK, INK, TXT)"),
], charts)

def report(s):
    i = s.index('def frame'); head, body = s[:i], swap(s[i:], 'INK', 'TXT')
    head = swap(head, 'col=INK', 'col=TXT')
    body = body.replace("'#404040'", 'TXT').replace('WH if dark else TXT', 'INK if dark else TXT').replace("NOTE = '#6B6B6B'", 'NOTE = MUTED').replace("'color': '#FFFFFF'", "'color': PAGE").replace("'background': '#FFFFFF'", "'background': PANEL")
    return head + body
edit('build_report.py', [
    ("f(BLUE, 'default') + f('#8AD6F9', 'interaction:hover') + f(INK, 'selection:selected')", "f('#2B334A', 'default') + f('#3D4763', 'interaction:hover') + f(BLUE, 'selection:selected')"),
    ("fc(INK, 'default') + fc(INK if clear else WH, 'selection:selected', not clear)", "fc(TXT, 'default') + fc(TXT if clear else INK, 'selection:selected', not clear)"),
    ('BLUE if on else GREY, WH if on else TXT', "BLUE if on else '#2B334A', INK if on else TXT"),
    ("{'solid': {'color': PAGE}}, 'titleFontColor'", "{'solid': {'color': RAISED}}, 'titleFontColor'"),
    ("f'{ROOT}/Regional Sales.Report'", "f'{ROOT}/Regional Sales Dark.Report'"), ("NAME = 'Regional Sales RLS'", "NAME = 'Regional Sales RLS Dark'"), ("'path': 'Regional Sales.Report'", "'path': 'Regional Sales Dark.Report'"),
    ("'Clear Filter', ORANGE, WH", "'Clear Filter', ORANGE, INK"),
    ("'preview.json'", "'preview_dark.json'"), ("'name': 'Nova'", "'name': 'Nova Dark'"),
], report)

edit('build_backgrounds.py', [
    ("r[3] + 1, '#fff') + icon(n, r[0], r[1], z, INK", 'r[3] + 1, RAISED) + icon(n, r[0], r[1], z, TXT'), ('def logo(x, y, c=INK)', 'def logo(x, y, c=TXT)'),
    ("INK if dark else '#fff', 22, SOFT", 'TXT if dark else RAISED, 22, SOFT'), ("circle(bx, by, 36, '#fff', SMALL) + icon(n, bx, by, 38, INK, 1.5, TEAL)", 'circle(bx, by, 36, PAGE, SMALL) + icon(n, bx, by, 38, TXT, 1.5, TEAL)'),
    ('circle(c, CARD_Y, 29, INK)', 'circle(c, CARD_Y, 29, TXT)'), ("icon(n, c, CARD_Y, 32, '#fff')", 'icon(n, c, CARD_Y, 32, INK)'),
    ("(INK, LIME, '#fff', ORANGE), (BAR, '#fff', BAR, '#fff')", '(RAISED, LIME, BAR, BLUE), (PAGE,) * 4'),
    ("('package', INK, '#fff')", "('package', RAISED, TXT)"), ("('boxes', INK, '#fff')", "('boxes', RAISED, TXT)"), ("('user-plus', INK, '#fff')", "('user-plus', RAISED, TXT)"), ("('package-check', BLUE, INK)", "('package-check', BLUE, INK)"), ("('store', BLUE, INK)", "('store', BLUE, INK)"),
    ("rect(*DARK[0], '#595959', 4) + rect(*DARK[1], INK, 4)", 'rect(*DARK[0], RAISED, 4) + rect(*DARK[1], RAISED, 4)'),
    ("circle(c, KPI_Y, 31, '#fff' if dark else INK, SMALL) + icon(n, c, KPI_Y, 34, INK if dark else '#fff', 1.5, TEAL if dark else None) + rect(c - 58, KPI_Y + 152, 116, 32, '#404040' if dark else BAR, 4)",
     "circle(c, KPI_Y, 31, PAGE if dark else TXT, SMALL) + icon(n, c, KPI_Y, 34, TXT if dark else INK, 1.5, TEAL if dark else None) + rect(c - 58, KPI_Y + 152, 116, 32, '#AAB1BF' if dark else BAR, 4)"),
    ("(INK, LIME, ORANGE), ('#fff', '#fff', '#fff')", '(BLUE, LIME, BAR), (PAGE,) * 3'), ('STEP_Y + STEP_H - 12, 32, INK', 'STEP_Y + STEP_H - 12, 32, TXT'),
    ('background:#fff', 'background:{PAGE}'), ('flood-opacity=".22"', 'flood-opacity=".45"')])

for a in (['build_backgrounds.py', *sys.argv[1:2]], ['build_report.py']): subprocess.run([sys.executable, T + a[0], *a[1:]], check=True)
OUT = 'Regional Sales Dark.Report'
shutil.rmtree(f'{ROOT}/{OUT}', ignore_errors=True); shutil.copytree(f'{WORK}/{OUT}', f'{ROOT}/{OUT}'); shutil.copy(f'{WORK}/Regional Sales RLS Dark.pbip', ROOT)
