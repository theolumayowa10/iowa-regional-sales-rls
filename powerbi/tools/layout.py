"""One layout for the backgrounds and the report pages. Pixels on a 1920 x 1080 page."""
# page 1 and page 2 grids: position in design units to pixels
X = lambda x: 40 + (x - 20) * 1.5527
Y1 = lambda y: 36 + (y - 25) * 1.753
Y2 = lambda y: 36 + (y - 39) * 1.767
BLUE, INK, LIME, ORANGE, PANEL, BAR, BADGE, GREY, MAP, TEAL = '#4DC0F6', '#262626', '#E2EA49', '#FA5607', '#F2F2F2', '#D9D9D9', '#BFBFBF', '#A6A6A6', '#9CD4E3', '#2BC4B6'
MUTED, VALUE = '#595959', '#7F7F7F'
def box(Y, k):
    return lambda x, y, w, h: (X(x), Y(y), w * 1.5527, h * k)
b1, b2 = box(Y1, 1.753), box(Y2, 1.767)
P1 = dict(kpi=b1(33, 58, 619, 164), years=b1(708, 58, 496, 164), months=b1(33, 239, 443, 163), month_filter=b1(483, 239, 135, 163), weekdays=b1(626, 239, 578, 163),
          chain=b1(33, 416, 260, 182), quarters=b1(304, 416, 460, 182), region_filter=b1(776, 416, 428, 182))
P2 = dict(products=b2(43, 115, 432, 243), product_tiles=b2(484, 115, 140, 243), category=b2(634, 115, 236, 243), price=b2(879, 115, 332, 243),
          stores=b2(43, 367, 432, 243), store_tiles=b2(484, 367, 140, 128), size=b2(634, 367, 290, 128), year_filter=b2(634, 503, 290, 107), map=b2(933, 367, 278, 243))
CARD_X = [X(21 + i * 114.7) for i in range(6)]; CARD_Y, CARD_W, CARD_H = Y1(92), 150, Y1(212) - Y1(92)
QUARTER_X = [X(319) + i * 175 for i in range(4)]; QUARTER_Y, QUARTER_W, QUARTER_H = Y1(460), 138, Y1(571) - Y1(460)
CHAIN_RING = (X(99), Y1(500), 80, 16)
RINGS = [(X(43 + 273), Y2(y) + 258, 88, 24) for y in (115, 367)]
PRODUCT_TILES = [(X(504), Y2(142) + i * 138) for i in range(3)]; STORE_TILES = [(X(498), Y2(382) + i * 106 - 4) for i in range(2)]
DARK = [(X(484), Y2(501 + i * 57), 140 * 1.5527, 92) for i in range(2)]
PAGES = [dict(id='time', name='Time Analyses'), dict(id='detail', name='Detail Dashboard'), dict(id='drivers', name='Growth Drivers')]
# page 3, in pixels
P3 = dict(kpi=(40, 170, 862, 290), bridge=(918, 170, 962, 290), stores=(40, 478, 560, 290), places=(618, 478, 720, 290), calls=(1356, 478, 524, 558), filters=(40, 786, 560, 250), steps=(618, 786, 720, 250))
KPI_X = [72 + i * 206 for i in range(4)]; KPI_Y, KPI_W, KPI_H = 222, 180, 206
STEP_X = [644 + i * 230 for i in range(3)]; STEP_Y, STEP_W, STEP_H = 808, 208, 196
