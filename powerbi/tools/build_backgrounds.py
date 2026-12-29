"""Draw the two page backgrounds: panels, raised cards and icons, with no text. Needs Google Chrome.

Usage: python build_backgrounds.py <folder of Lucide SVG files, https://lucide.dev, ISC licence>
"""
import os, re, subprocess, sys, tempfile
from layout import *
ICONS, OUT = sys.argv[1], os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'design')
rect = lambda x, y, w, h, c, r=0, e='': f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="{c}" {e}/>'
circle = lambda x, y, r, c, e='': f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{c}" {e}/>'
def icon(n, cx, cy, z, c, w=1.5, accent=None):
    body = re.search(r'<svg[^>]*>(.*)</svg>', open(f'{ICONS}/{n}.svg').read(), re.S)[1]
    if accent: body = ''.join(f'<g stroke="{accent if i % 3 == 1 else c}">{q}</g>' for i, q in enumerate(re.findall(r'<[a-z][^>]*/>', body)))
    return f'<svg x="{cx - z / 2:.1f}" y="{cy - z / 2:.1f}" width="{z}" height="{z}" viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round">{body}</svg>'
SOFT, SMALL = 'filter="url(#s)"', 'filter="url(#s2)"'
panels = lambda d, skip=(): ''.join(rect(*b, PANEL, 16) for k, b in d.items() if k not in skip)
tile = lambda x, y, n, c, ink: rect(x, y, 64, 64, c, 8) + icon(n, x + 32, y + 32, 44, ink, 1.4)
def ring_centre(r, n, z): return circle(r[0], r[1], r[2] - r[3] + 1, '#fff') + icon(n, r[0], r[1], z, INK, 1.5, TEAL)
def logo(x, y, c=INK):
    """Three rising bars. The tallest is a bottle."""
    return rect(x, y + 24, 9, 14, c, 2.5) + rect(x + 12.5, y + 14, 9, 24, c, 2.5) + f'<path d="M{x + 27.5} {y}h6v8.5c0 2.6 4 3.6 4 7.5v19.5a2.5 2.5 0 0 1-2.5 2.5h-9a2.5 2.5 0 0 1-2.5-2.5v-19.5c0-3.9 4-4.9 4-7.5z" fill="{c}"/>'
def time():
    b = panels(P1) + logo(60, 37)
    for i, (x, n) in enumerate(zip(CARD_X, ('barcode', 'store', 'chart-column-increasing', 'hand-coins', 'tag', 'shopping-cart'))):
        c = x + CARD_W / 2; dark = i in (0, 5); b += rect(x, CARD_Y, CARD_W, CARD_H, INK if dark else '#fff', 22, SOFT)
        if dark:
            bx, by = (x + CARD_W - 12 if i == 0 else x + 12), CARD_Y + CARD_H - 28; b += circle(bx, by, 36, '#fff', SMALL) + icon(n, bx, by, 38, INK, 1.5, TEAL)
        else: b += circle(c, CARD_Y, 29, INK) + icon(n, c, CARD_Y, 32, '#fff') + rect(c - 36, CARD_Y + 130, 72, 28, BAR, 4)
    b += ring_centre(CHAIN_RING, 'store', 56)
    for x, c, d in zip(QUARTER_X, (INK, LIME, '#fff', ORANGE), (BAR, '#fff', BAR, '#fff')): b += rect(x, QUARTER_Y, QUARTER_W, QUARTER_H, c, 22, SOFT) + circle(x + QUARTER_W - 6, QUARTER_Y + QUARTER_H - 8, 33, d, SMALL)
    return b
def detail():
    b = panels(P2) + logo(76, 47) + ring_centre(RINGS[0], 'wine', 62) + ring_centre(RINGS[1], 'store', 62)
    for (x, y), a in zip(PRODUCT_TILES, (('package', INK, '#fff'), ('package-check', BLUE, INK), ('boxes', INK, '#fff'))): b += tile(x, y, *a)
    for (x, y), a in zip(STORE_TILES, (('user-plus', INK, '#fff'), ('store', BLUE, INK))): b += tile(x, y, *a)
    return b + rect(*DARK[0], '#595959', 4) + rect(*DARK[1], INK, 4)
def drivers():
    b = panels(P3) + logo(76, 47)
    for i, (x, n) in enumerate(zip(KPI_X, ('trending-up-down', 'store', 'trending-down', 'map-pinned'))):
        c = x + KPI_W / 2; dark = i in (0, 3); b += rect(x, KPI_Y, KPI_W, KPI_H, INK if dark else '#fff', 22, SOFT)
        b += circle(c, KPI_Y, 31, '#fff' if dark else INK, SMALL) + icon(n, c, KPI_Y, 34, INK if dark else '#fff', 1.5, TEAL if dark else None) + rect(c - 58, KPI_Y + 152, 116, 32, '#404040' if dark else BAR, 4)
    for x, c, d, n in zip(STEP_X, (INK, LIME, ORANGE), ('#fff', '#fff', '#fff'), ('phone', 'hand-coins', 'trophy')): b += rect(x, STEP_Y, STEP_W, STEP_H, c, 22, SOFT) + circle(x + STEP_W - 14, STEP_Y + STEP_H - 12, 31, d, SMALL) + icon(n, x + STEP_W - 14, STEP_Y + STEP_H - 12, 32, INK, 1.5, None)
    return b
DEFS = '<defs><filter id="s" x="-60%" y="-60%" width="220%" height="220%"><feDropShadow dx="0" dy="6" stdDeviation="17" flood-color="#000" flood-opacity=".22"/></filter><filter id="s2" x="-60%" y="-60%" width="220%" height="220%"><feDropShadow dx="0" dy="3" stdDeviation="5" flood-color="#000" flood-opacity=".22"/></filter></defs>'
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if f.startswith('background_'): os.remove(f'{OUT}/{f}')
    for n, body in (('time', time()), ('detail', detail()), ('drivers', drivers())):
        f = f'{tempfile.gettempdir()}/bg_{n}.html'; open(f, 'w').write(f'<!doctype html><meta charset="utf-8"><style>*{{margin:0}}</style><svg width="1920" height="1080" style="display:block;background:#fff">{DEFS}{body}</svg>')
        subprocess.run(['google-chrome', '--headless=new', '--no-sandbox', '--disable-gpu', '--hide-scrollbars', '--virtual-time-budget=1500', f'--user-data-dir={tempfile.mkdtemp()}', '--force-device-scale-factor=2', '--window-size=1920,1080', f'--screenshot={OUT}/background_{n}.png', 'file://' + f], capture_output=True)
