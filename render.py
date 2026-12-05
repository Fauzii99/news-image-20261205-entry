#!/usr/bin/env python3
"""news-image-20261205 v6 — "The World in One Day", Saturday 5 December 2026.
v6 changes (spec-v6.md): 4-across card grid (11 scenes, cards 246px wide),
bigger type (card headline 16px, hero headline 24px, strip numbers 32px),
true-superscript anchors on the big numbers, F-16 crash moved to DATE CHECK
(it happened Friday 4 Dec), hero 1 = Riyadh, new cards MI6 / Iran F-16 claim /
Fujairah tanker, Fort Hood phrasing unified to "since 1945",
Reko Diq body without the mine operator's name.
Renders locally with PIL only. main.py (stdlib-only copier) is untouched.
Deterministic: fixed palette, no timestamps, no randomness.
"""
import hashlib
import os
from PIL import Image, ImageDraw, ImageFont

SS = 2                      # supersampling factor (draw at 2048, downscale to 1024)
W = 1024 * SS
H = 1024 * SS
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.png")

# --- palette (same family as v5; navy/red/gold paper) ---
INK      = (26, 26, 26)
PAPER    = (250, 248, 243)
NAVY     = (18, 38, 74)
NAVY_LT  = (36, 64, 110)
RED      = (178, 34, 34)
RED_LT   = (214, 74, 62)
GOLD     = (197, 148, 44)
GOLD_LT  = (232, 190, 96)
CREAM    = (244, 234, 214)
SKY      = (176, 204, 222)
SKY_DK   = (120, 160, 190)
GREY     = (110, 110, 105)
GREY_LT  = (214, 210, 200)
LINE     = (26, 26, 26)
WHITE    = (255, 255, 255)
GREEN    = (42, 110, 62)
ORANGE   = (224, 122, 40)

# --- fonts (DejaVu first, Noto fallback, Liberation last; never load_default) ---
def _pick(names):
    for n in names:
        for d in ("/usr/share/fonts/truetype/dejavu",
                  "/usr/share/fonts/truetype/noto",
                  "/usr/share/fonts/truetype/liberation"):
            p = os.path.join(d, n)
            if os.path.exists(p):
                return p
    raise FileNotFoundError("no font found for %r" % (names,))

SERIF_B  = _pick(["DejaVuSerif-Bold.ttf", "NotoSerif-Bold.ttf"])
SERIF_I  = _pick(["NotoSerif-Italic.ttf", "DejaVuSerif-Italic.ttf",
                  "LiberationSerif-Italic.ttf"])
SERIF    = _pick(["DejaVuSerif.ttf", "NotoSerif-Regular.ttf"])
SANS     = _pick(["DejaVuSans.ttf", "LiberationSans-Regular.ttf"])
SANS_B   = _pick(["DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"])
SANS_I   = _pick(["DejaVuSans-Oblique.ttf", "DejaVuSans.ttf"])

def F(path, px):
    return ImageFont.truetype(path, int(round(px * SS)))

# --- low-level drawing helpers (all coords in 1024 scale, scaled by SS) ---
def _sc(v):
    return int(round(v * SS))

def _rect(d, box, fill, outline=None, width=1):
    d.rectangle([_sc(box[0]), _sc(box[1]), _sc(box[2]), _sc(box[3])],
                fill=fill, outline=outline, width=_sc(width))

def _ell(d, box, fill, outline=None, width=1):
    d.ellipse([_sc(box[0]), _sc(box[1]), _sc(box[2]), _sc(box[3])],
              fill=fill, outline=outline, width=_sc(width))

def _poly(d, pts, fill=None, outline=None):
    d.polygon([(_sc(x), _sc(y)) for x, y in pts], fill=fill, outline=outline)

def _line(d, pts, fill, width=1):
    d.line([(_sc(x), _sc(y)) for x, y in pts], fill=fill, width=_sc(width))

def _vgrad(d, w, h, top, bot):
    """vertical gradient across a w x h layer (local coords)."""
    for yy in range(int(h * SS)):
        t = yy / max(1, int(h * SS) - 1)
        c = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        d.line([(0, yy), (int(w * SS), yy)], fill=c)

def _text(d, x, y, s, font, fill):
    d.text((_sc(x), _sc(y)), s, font=font, fill=fill)

def _tw(font, s):
    return font.getbbox(s)[2] / SS

def _th(font, s):
    b = font.getbbox(s)
    return (b[3] - b[1]) / SS

# --- text wrapping (never truncates with ellipsis: fit_strict raises) ---
def wrap(d, s, font, max_w):
    words, lines, cur = s.split(), [], ""
    for wd in words:
        t = (cur + " " + wd).strip()
        if _tw(font, t) <= max_w or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines

def fit_strict(d, s, font, max_w, max_lines, where):
    lines = wrap(d, s, font, max_w)
    if len(lines) > max_lines:
        raise ValueError("OVERFLOW %s: %d lines > %d for %r"
                         % (where, len(lines), max_lines, s))
    return lines

# --- pills / chips ---
def draw_pill(d, x_right, y, text, color):
    """Right-aligned pill, 9px bold, height 14."""
    f = F(SANS_B, 9)
    twd = _tw(f, text)
    x0 = x_right - twd - 12
    _rect(d, (x0, y, x_right, y + 14), color)
    _text(d, x0 + 6, y + 2.5, text, f, WHITE)
    return x0

PILL_COLORS = {"CONFIRMED": GREEN, "OFFICIAL": NAVY, "REPORTED": ORANGE,
               "CLAIM": RED, "DIARY": GREY}

def draw_chip(d, x, y, text, size=15, color=NAVY, fg=WHITE):
    """Left-aligned chip (navy lozenge), size px bold, height size+12."""
    f = F(SANS_B, size)
    twd = _tw(f, text)
    h = size + 12
    _rect(d, (x, y, x + twd + 16, y + h), color)
    _text(d, x + 8, y + 6, text, f, fg)
    return twd + 16

# --- scene layers (scenes draw on their own layer so nothing bleeds past frame) ---
def scene_layer(w, h, bg_top, bg_bot):
    img = Image.new("RGB", (int(w * SS), int(h * SS)), bg_top)
    d = ImageDraw.Draw(img)
    _vgrad(d, w, h, bg_top, bg_bot)
    return img, d

def paste_scene(page, img, x, y, w, h):
    page.paste(img, (_sc(x), _sc(y)))

def _scene(page, box, fn, design_w=None):
    """Draw scene fn(d, w, h) into box (x, y, w, h). If design_w is given and
    differs from the box width, draw at design width then LANCZOS-resize
    (flat vector scenes stretch cleanly)."""
    x, y, w, h = box
    dw = design_w if design_w else w
    img, d = scene_layer(dw, h, (255, 255, 255), (255, 255, 255))
    fn(d, dw, h)
    if dw != w:
        img = img.resize((int(w * SS), int(h * SS)), Image.LANCZOS)
    paste_scene(page, img, x, y, w, h)

# ---------------------------------------------------------------- scenes ---
# Heroes are 330x150; cards are 246x48. All scenes use (w, h) local coords.

def scene_gambia(d, w, h):
    _vgrad(d, w, h, (16, 26, 44), (52, 74, 100))
    _ell(d, (278, 22, 318, 62), (232, 190, 96))                    # sun
    _rect(d, (0, 128, w, h), (24, 34, 52))                          # ground
    for bx, col in ((40, (42, 96, 168)), (140, (42, 122, 74)),
                    (240, (196, 116, 44))):                          # ballot boxes
        _rect(d, (bx, 78, bx + 56, 128), col)
        _rect(d, (bx, 78, bx + 56, 86), (250, 248, 243))
        _line(d, [(bx + 18, 82), (bx + 38, 82)], (26, 26, 26), 2)
        _ell(d, (bx + 20, 58, bx + 36, 74), (250, 248, 243))        # marble
    for x, col in ((16, (220, 80, 60)), (116, (60, 140, 90)),
                   (216, (220, 160, 60)), (296, (90, 120, 200))):  # voters
        _ell(d, (x, 96, x + 16, 112), (232, 190, 160))
        _poly(d, [(x - 4, 128), (x + 20, 128), (x + 16, 112), (x, 112)], col)

def scene_forthood(d, w, h):
    _vgrad(d, w, h, (168, 176, 186), (120, 130, 142))
    _rect(d, (0, 132, w, h), (74, 78, 84))                          # ground
    _line(d, [(36, 22), (36, 132)], (60, 60, 60), 3)                # flag pole
    for i in range(4):                                               # flag stripes
        _rect(d, (36, 22 + i * 8, 86, 30 + i * 8),
              RED if i % 2 == 0 else WHITE)
    _rect(d, (36, 22, 56, 40), NAVY)
    _rect(d, (90, 96, 290, 132), (150, 148, 142))                    # wall
    _rect(d, (150, 108, 190, 132), (70, 70, 74))                     # gate
    _rect(d, (240, 48, 290, 132), (168, 164, 156))                   # tower
    _poly(d, [(236, 48), (294, 48), (265, 30)], (90, 60, 50))        # roof
    _ell(d, (258, 58, 282, 82), WHITE)                               # clock
    _line(d, [(270, 70), (270, 62)], INK, 2)
    _line(d, [(270, 70), (277, 70)], INK, 2)
    for x in range(96, 238, 14):                                     # fence
        _line(d, [(x, 112), (x, 132)], (60, 60, 60), 2)
    _line(d, [(90, 114), (238, 114)], (60, 60, 60), 2)

def scene_riyadh_hero(d, w, h):
    """NEW v6 hero 1: night skyline + missile arc + interception burst."""
    _vgrad(d, w, h, (10, 20, 44), (30, 50, 90))
    _ell(d, (52, 22, 78, 48), (240, 236, 210))                       # moon
    for sx, sy in ((120, 18), (170, 34), (210, 14), (260, 26), (300, 44),
                   (90, 44), (150, 52), (230, 58)):
        _ell(d, (sx, sy, sx + 3, sy + 3), WHITE)                     # stars
    for bx, bw, bh in ((0, 34, 44), (36, 26, 60), (64, 40, 36),
                       (106, 30, 52), (138, 44, 30), (184, 28, 56),
                       (214, 38, 42), (254, 30, 50), (286, 44, 34)):
        _rect(d, (bx, h - bh, bx + bw, h), (12, 18, 36))             # skyline
    for wx, wy in ((44, 116), (76, 100), (120, 122), (150, 108),
                   (196, 118), (226, 104), (266, 120), (296, 108)):
        _rect(d, (wx, wy, wx + 4, wy + 6), GOLD_LT)                  # lit windows
    _line(d, [(30, 142), (110, 108), (190, 74), (252, 46)],          # missile arc
          (220, 225, 235), 3)
    _poly(d, [(246, 40), (262, 48), (246, 56), (254, 48)],           # missile
          (240, 240, 240))
    for a, b in (((252, 46), (252, 22)), ((252, 46), (252, 70)),
                 ((252, 46), (228, 46)), ((252, 46), (276, 46)),
                 ((252, 46), (236, 30)), ((252, 46), (268, 30)),
                 ((252, 46), (236, 62)), ((252, 46), (268, 62))):
        _line(d, [a, b], GOLD_LT, 3)                                 # burst
    _ell(d, (244, 38, 260, 54), GOLD)

def scene_doha(d, w, h):
    """NEW v6 card 4: conference stage — podium + two flags (simplified)."""
    _vgrad(d, w, h, (58, 72, 104), (30, 40, 66))
    _rect(d, (0, 36, w, h), (20, 26, 44))                            # floor
    for fx, col in ((34, (178, 34, 34)), (w - 56, (255, 255, 255))):
        _line(d, [(fx + 10, 6), (fx + 10, 36)], (200, 200, 200), 2)  # flag poles
        _rect(d, (fx, 6, fx + 22, 18), col)                          # flags
    _rect(d, (w / 2 - 30, 16, w / 2 + 30, h), (96, 62, 32))          # podium
    _rect(d, (w / 2 - 30, 16, w / 2 + 30, 22), (120, 82, 44))
    _line(d, [(w / 2, 6), (w / 2, 16)], (200, 200, 200), 2)          # mic
    _ell(d, (w / 2 - 3, 4, w / 2 + 3, 10), (30, 30, 30))

def scene_kyiv_power(d, w, h):
    """NEW v6 card 5: Kyiv skyline + power pylon + lightning (merged)."""
    _vgrad(d, w, h, (64, 72, 96), (30, 36, 56))
    for bx, bw, bh in ((4, 30, 18), (36, 24, 24), (62, 34, 14),
                       (98, 26, 20), (126, 30, 16)):
        _rect(d, (bx, h - bh, bx + bw, h), (16, 20, 34))             # skyline
    for wx, wy in ((12, 38), (44, 34), (70, 40), (106, 36), (134, 40)):
        _rect(d, (wx, wy, wx + 4, wy + 5), GOLD_LT)                  # lit windows
    _line(d, [(176, h), (192, 8)], (200, 200, 200), 3)               # pylon legs
    _line(d, [(208, h), (192, 8)], (200, 200, 200), 3)
    _line(d, [(168, 18), (216, 18)], (200, 200, 200), 2)             # cross-arms
    _line(d, [(172, 28), (208, 28)], (200, 200, 200), 2)
    _poly(d, [(226, 4), (214, 26), (222, 26), (210, 46),
              (230, 22), (222, 22), (234, 4)], GOLD_LT)              # lightning

def scene_mine(d, w, h):
    """v6 rewrite at 246 wide: mine headframe + truck + figures."""
    _vgrad(d, w, h, (222, 196, 150), (196, 160, 110))
    _rect(d, (0, 34, w, h), (170, 130, 90))                          # ground
    _line(d, [(34, 34), (52, 6)], (70, 50, 30), 3)                   # headframe
    _line(d, [(66, 34), (52, 6)], (70, 50, 30), 3)
    _line(d, [(38, 24), (62, 24)], (70, 50, 30), 2)
    _ell(d, (46, 4, 58, 16), (50, 36, 22))
    _rect(d, (140, 22, 205, 36), (224, 122, 40))                     # truck bed
    _rect(d, (185, 14, 208, 36), (200, 100, 30))                     # cab
    _rect(d, (190, 18, 204, 26), (180, 220, 235))                    # cab window
    _ell(d, (150, 34, 164, 48), (30, 30, 30))                        # wheels
    _ell(d, (190, 34, 204, 48), (30, 30, 30))
    for x, col in ((96, (200, 60, 40)), (116, (40, 90, 140))):       # figures
        _ell(d, (x, 22, x + 8, 30), (232, 190, 160))
        _poly(d, [(x - 2, 36), (x + 10, 36), (x + 8, 30), (x, 30)], col)
    _ell(d, (168, 40, 190, 46), (232, 210, 170))                     # dust

def scene_spicejet(d, w, h):
    """v6 rewrite at 246 wide: grounded plane + runway + terminal."""
    _vgrad(d, w, h, (150, 190, 220), (210, 225, 235))
    _ell(d, (18, 6, 30, 18), GOLD_LT)                                # sun
    _rect(d, (0, 36, w, h), (120, 125, 130))                         # runway
    for x in range(8, int(w), 22):
        _rect(d, (x, 41, x + 12, 44), WHITE)                         # centre line
    _ell(d, (56, 14, 196, 32), WHITE)                                # fuselage
    _rect(d, (56, 20, 196, 26), RED)                                 # livery stripe
    _poly(d, [(168, 14), (190, 2), (196, 14)], (178, 34, 34))        # tail fin
    _poly(d, [(110, 32), (140, 44), (150, 32)], (200, 200, 200))     # wing
    for wx in range(76, 168, 14):
        _rect(d, (wx, 18, wx + 7, 22), (40, 60, 90))                 # windows
    _rect(d, (206, 20, 242, 36), (180, 180, 180))                    # terminal
    for wx in range(210, 240, 9):
        _rect(d, (wx, 24, wx + 5, 30), (40, 60, 90))

def scene_bitcoin(d, w, h):
    """v6 rewrite at 246 wide: falling candles + gold coin."""
    _vgrad(d, w, h, (16, 28, 52), (24, 40, 70))
    for x in range(0, int(w), 30):
        _line(d, [(x, 0), (x, h)], (40, 60, 90), 1)                  # grid
    for y in range(0, int(h), 12):
        _line(d, [(0, y), (w, y)], (40, 60, 90), 1)
    candles = [(22, 10, 26, GREEN), (62, 16, 30, RED), (102, 22, 34, RED),
               (142, 28, 40, GREEN), (172, 32, 42, RED)]
    for cx, top, bot, col in candles:
        _line(d, [(cx + 6, top - 4), (cx + 6, bot + 4)], col, 2)     # wick
        _rect(d, (cx, top, cx + 12, bot), col)                       # body
    _ell(d, (196, 6, 232, 42), GOLD)                                 # coin
    _ell(d, (200, 10, 228, 38), GOLD_LT)
    _text(d, 208, 12, "B", F(SANS_B, 22), (120, 80, 10))

def scene_iran(d, w, h):
    """NEW v6 card 9: two jets + interception burst over the sea."""
    _vgrad(d, w, h, (70, 80, 110), (30, 36, 60))
    _rect(d, (0, 38, w, h), (20, 40, 70))                            # sea
    for wx in range(10, int(w), 34):
        _line(d, [(wx, 42), (wx + 18, 42)], (120, 160, 200), 2)      # waves
    _ell(d, (60, 8, 102, 20), (210, 215, 225))                       # jet 1
    _poly(d, [(76, 20), (88, 30), (92, 20)], (210, 215, 225))
    _ell(d, (140, 18, 188, 30), (190, 195, 205))                     # jet 2
    _poly(d, [(158, 30), (170, 40), (174, 30)], (190, 195, 205))
    for a, b in (((118, 14), (118, 2)), ((118, 14), (118, 26)),
                 ((118, 14), (106, 14)), ((118, 14), (130, 14)),
                 ((118, 14), (110, 6)), ((118, 14), (126, 6)),
                 ((118, 14), (110, 22)), ((118, 14), (126, 22))):
        _line(d, [a, b], GOLD_LT, 2)                                 # burst
    _ell(d, (112, 8, 124, 20), GOLD)
    _ell(d, (196, 4, 236, 12), (180, 185, 200))                      # cloud
    _ell(d, (8, 2, 44, 10), (180, 185, 200))

def scene_tanker(d, w, h):
    """NEW v6 card 10: tanker + waves + thin smoke."""
    _vgrad(d, w, h, (140, 180, 205), (190, 210, 225))
    _rect(d, (0, 32, w, h), (36, 80, 120))                           # sea
    for wx in range(6, int(w), 30):
        _line(d, [(wx, 38), (wx + 16, 38)], (200, 220, 235), 2)      # waves
        _line(d, [(wx + 10, 44), (wx + 26, 44)], (180, 205, 225), 2)
    _poly(d, [(36, 22), (52, 22), (44, 36), (36, 36)], (140, 50, 40))  # bow
    _rect(d, (52, 22, 208, 36), (140, 50, 40))                       # hull
    _rect(d, (52, 22, 208, 26), (170, 70, 55))
    _rect(d, (168, 10, 200, 22), (240, 240, 240))                    # superstructure
    _rect(d, (172, 13, 180, 19), (40, 60, 90))
    _rect(d, (186, 13, 194, 19), (40, 60, 90))
    _rect(d, (180, 2, 192, 12), (60, 60, 60))                        # funnel
    _ell(d, (182, 0, 200, 6), (200, 200, 200))                       # thin smoke
    _ell(d, (188, -2, 202, 4), (215, 215, 215))

def scene_bolivia(d, w, h):
    """v6 rewrite at 246 wide: road blockade + mountains."""
    _vgrad(d, w, h, (120, 140, 170), (180, 190, 205))
    _poly(d, [(0, 30), (50, 4), (100, 30)], (90, 100, 120))          # mountains
    _poly(d, [(80, 30), (150, 0), (220, 30)], (70, 82, 104))
    _rect(d, (0, 30, w, h), (110, 110, 110))                         # road
    for x in range(8, int(w), 24):
        _rect(d, (x, 38, x + 12, 41), (240, 240, 240))               # dashes
    for tx in (66, 82, 98):                                           # tyres
        _ell(d, (tx, 22, tx + 16, 38), (30, 30, 30))
        _ell(d, (tx + 5, 27, tx + 11, 33), (90, 90, 90))
    _rect(d, (60, 18, 120, 24), (150, 110, 60))                      # planks
    for x, col in ((140, (200, 60, 40)), (160, (40, 90, 140))):      # figures
        _ell(d, (x, 20, x + 8, 28), (232, 190, 160))
        _poly(d, [(x - 2, 36), (x + 10, 36), (x + 8, 28), (x, 28)], col)
    _rect(d, (196, 20, 236, 36), (200, 200, 200))                    # stopped truck
    _ell(d, (204, 34, 216, 46), (30, 30, 30))
    _ell(d, (222, 34, 234, 46), (30, 30, 30))

# ------------------------------------------------------------------ data ---
HEROES = [
    dict(n=1, scene="riyadh", badge="1", chip="3RD NIGHT", pill="CONFIRMED",
         kicker="SAUDI ARABIA · MISSILE DEFENCE",
         headline="Riyadh downs Houthi missile, third night",
         body=("Air defences destroyed a Houthi ballistic missile aimed at "
               "Riyadh early Saturday, the third straight night; a drone "
               "was also downed."),
         why=("The Iran war's spillover keeps reaching Gulf capitals while "
              "Hormuz shipping runs under threat."),
         source="Reuters", region="Asia"),
    dict(n=2, scene="gambia", badge="2", chip="1.15M VOTE", pill="OFFICIAL",
         kicker="THE GAMBIA · ELECTION",
         headline="Gambia votes; Barrow eyes a third term",
         body=("Polls open 08:00–17:00 GMT; 1,773 stations, 7 candidates, "
               "1.15m voters; Barrow faces Darboe; results due Sunday."),
         why="Marble-ballot vote tests the country's young democracy.",
         source="IEC · AP", region="Africa"),
    dict(n=3, scene="forthood", badge="3", chip="1 P.M. CT", pill="OFFICIAL",
         kicker="UNITED STATES · MILITARY JUSTICE",
         headline="Fort Hood set for first execution since 1961",
         body=("SCOTUS denied a final stay Friday; ex-Maj. Nidal Hasan "
               "faces a firing squad at 1 p.m. CT for the 2009 shooting "
               "that killed 13."),
         why=("First US military execution in 65 years; first firing "
              "squad since 1945."),
         source="SCOTUS · AP", region="N America"),
]

CARDS = [
    dict(n=4, scene="doha", chip="600K+ KILLED", pill="OFFICIAL",
         kicker="QATAR · DOHA FORUM",
         headline="MI6 chief puts Russian dead at 600,000+",
         body=("Metreweli: 1.6m casualties, 50,000 a month; war now longer "
               "than WWI."),
         source="gov.uk · CNN", region="Asia"),
    dict(n=5, scene="kyiv", chip="4 KILLED", pill="CONFIRMED",
         kicker="UKRAINE · WAR & ENERGY",
         headline="Russian missiles hit Kyiv and Kaniv dam",
         body=("123 drones and 25 cruise missiles overnight; 4 killed; "
               "Kaniv dam road shut."),
         source="Reuters", region="Europe"),
    dict(n=6, scene="mine", chip="HOSTAGES", pill="REPORTED",
         kicker="PAKISTAN · HOSTAGES",
         headline="Militants seize hostages at Reko Diq mine",
         body=("BLF stormed the mine Fri night; 5 killed, ~24 hostages; "
               "rescue under way."),
         source="CNN", region="Asia"),
    dict(n=7, scene="spicejet", chip="6 DAYS", pill="OFFICIAL",
         kicker="INDIA · AVIATION",
         headline="SpiceJet grounds all flights for 6 days",
         body=("All scheduled flights halted Dec 5–10; cash crisis, fuel "
               "costs doubled."),
         source="Reuters", region="Asia"),
    dict(n=8, scene="bitcoin", chip="−13.8%", pill="CONFIRMED",
         kicker="MARKETS · CRYPTO",
         headline="Bitcoin crashes below $50,000",
         body=("Flash crash to $41,400 by midday Sat, down 13.8%; $3.6bn "
               "liquidated."),
         source="Reuters", region="N America"),
    dict(n=9, scene="iran", chip="FRIENDLY FIRE", pill="CLAIM",
         kicker="IRAN · F-16 CLAIM",
         headline="Iran says US F-16 downed by friendly fire",
         body=("Tehran: second US F-16 downed the jet that crashed Fri; "
               "Mehr retracts claim."),
         source="Reuters", region="Asia"),
    dict(n=10, scene="tanker", chip="33 CREW SAFE", pill="CONFIRMED",
         kicker="UAE · SHIPPING",
         headline="Tanker hit off Fujairah; 33 crew safe",
         body=("MT DESH VIRAAT struck by projectile 18nm off Fujairah; "
               "fire out, all 33 safe."),
         source="Reuters · UKMTO", region="Asia"),
    dict(n=11, scene="bolivia", chip="DAY 6", pill="CONFIRMED",
         kicker="BOLIVIA · UNREST",
         headline="Bolivia diesel strike hits day six nationwide",
         body=("Blockades persist in Santa Cruz and Potosí; talks fail; "
               "army guards sites."),
         source="Infobae · Reuters", region="S America"),
]

# Index items (numbers 12+ assigned in list order; dots follow the item, so
# dropping one item renumbers everything downstream automatically).
INDEX = [
    dict(key="gaza",    title="Storm floods 12 camps; WHO warns meningitis",
         source="Gaza Media", pill="CONFIRMED", region="Asia",
         dot=(227, 843)),
    dict(key="venezuela", title="González, Machado at Guanare rally",
         source="AP", pill="REPORTED", region="S America", dot=(131, 858)),
    dict(key="meloni",  title="Meloni keynotes Atreju rally, Rome",
         source="Guardian", pill="CONFIRMED", region="Europe",
         dot=(216, 840)),
    dict(key="putinmodi", title="Putin–Modi deals, day two in Delhi",
         source="Reuters", pill="CONFIRMED", region="Asia", dot=(295, 843)),
    dict(key="chelsea", title="Chelsea beat Liverpool 3-0; Caicedo 17'",
         source="Sky", pill="CONFIRMED", region="Europe", dot=(194, 834)),
    dict(key="wbbl",    title="Sixers win WBBL by 1 wicket, 1 ball left",
         source="Cricinfo", pill="CONFIRMED", region="Oceania",
         dot=(369, 884)),
    dict(key="plateau", title="Plateau attacks kill 30+; 1,000+ homes burnt",
         source="Reuters", pill="REPORTED", region="Africa",
         dot=(214, 858)),
    dict(key="spacex",  title="SpaceX targets Falcon 9 NROL-132 launch",
         source="SpaceX", pill="OFFICIAL", region="N America",
         dot=(116, 847)),
    dict(key="uefa",    title="8 WWC deciders; 7 spots at stake",
         source="UEFA", pill="OFFICIAL", region="Europe", dot=(218, 826)),
    dict(key="chess",   title="Chess rest day in Geneva; Sindarov leads Gukesh 5.5–3.5",
         source="FIDE", pill="OFFICIAL", region="Asia", dot=(207, 847)),
    dict(key="soilday", title="World Soil Day marks soil health",
         source="UN", pill="OFFICIAL", region="N America", dot=(124, 838)),
    dict(key="markets", title="S&P 500 −1.47%; Nikkei −2.7%",
         source="Reuters", pill="CONFIRMED", region="N America",
         dot=(356, 843)),
    dict(key="eutalks", title="EU, E5, NATO 'ready for talks'",
         source="Council", pill="OFFICIAL", region="Europe",
         dot=(208, 832)),
    dict(key="f1",      title="Verstappen takes F1 pole in Abu Dhabi, 1:22.207",
         source="F1", pill="CONFIRMED", region="Asia", dot=(262, 868)),
    dict(key="kzn",     title="KZN coast warned of 4–6m waves Sat",
         source="ANA", pill="CONFIRMED", region="Africa", dot=(238, 882)),
    dict(key="nz",      title="NZ recount confirms Labour win",
         source="Reuters", pill="OFFICIAL", region="Oceania",
         dot=(394, 889)),
    dict(key="manutd",  title="Man Utd–Coventry delayed by bus protest",
         source="Reuters", pill="CONFIRMED", region="Europe",
         dot=(200, 824)),
    dict(key="ioc",     title="IOC approves $1.8bn green ammonia plan",
         source="Reuters", pill="CONFIRMED", region="Asia",
         dot=(310, 850)),
]

# Number strip: true-superscript anchors sit ON the big number (like #1/#2).
STRIP = [
    dict(num="1.15M",  anchor="2",  label="GAMBIA VOTERS"),
    dict(num="65",     anchor="3",  label="YRS SINCE LAST EXECUTION"),
    dict(num="600K+",  anchor="4",  label="RUSSIANS KILLED, MI6"),
    dict(num="$41,400", anchor="8", label="BITCOIN LOW"),
    dict(num="33",     anchor="10", label="CREW SAFE, FUJAIRAH"),
    dict(num="40,500", anchor="5",  label="WITHOUT HEAT, KHERSON"),
]

DATECHECK = ("F-16 Hormuz crash (4 Dec) · Fujian tunnel fire (4 Dec) · "
             "Cuba leaflet plane (4 Dec) · Bolton sentenced (4 Dec) · "
             "Sarov blast, 5 dead (4 Dec) · US payrolls −6,000 (4 Dec) · "
             "UN Horn famine appeal (2 Dec) · Papua toll 64 (4 Dec) · "
             "Chess Game 9 draw (4 Dec) · Nvidia 10-Q late (4 Dec) · "
             "Tunisia boat, 23 dead (4 Dec) · Artex AI hack report (4 Dec).")

TIMELINE = ("early Sat Riyadh intercept · 08:00 Gambia polls open · "
            "12:30 Chelsea–Liverpool · 14:00 F1 qualifying · "
            "17:00 Gambia polls close · 19:00 Fort Hood execution")

# DIARY is finalised at render time: Chelsea drops out once FT is verified
# as a story; F1 drops out once a qualifying result is verified.
DIARY = ("Fort Hood execution 19:00 UTC · Gambia results due Sunday")

SOURCES = ("SOURCES: REUTERS · AP · AFP · BBC · CNN · SKY SPORTS · "
           "CRICINFO · FIDE · UEFA · SAWS · UKMTO · IEC · GOV.UK · F1")

CONTINENTS = {
    "N America": [(-168, 66), (-140, 70), (-125, 72), (-110, 73), (-95, 80),
                  (-85, 76), (-75, 73), (-65, 62), (-55, 52), (-60, 47),
                  (-70, 44), (-75, 39), (-80, 32), (-85, 29), (-90, 21),
                  (-97, 26), (-105, 20), (-110, 24), (-117, 33), (-125, 40),
                  (-125, 49), (-135, 58), (-150, 61), (-165, 60)],
    "S America": [(-80, 10), (-75, 7), (-70, 12), (-62, 10), (-52, 5),
                  (-50, -5), (-40, -10), (-35, -15), (-40, -22), (-48, -28),
                  (-58, -35), (-65, -45), (-70, -54), (-73, -40), (-73, -30),
                  (-70, -18), (-77, -12), (-81, -5), (-80, 2)],
    "Europe": [(-10, 36), (-9, 43), (-2, 48), (-4, 50), (0, 51), (5, 53),
               (8, 57), (10, 59), (18, 56), (21, 55), (24, 58), (28, 60),
               (30, 62), (32, 70), (40, 68), (45, 65), (40, 60), (35, 55),
               (30, 50), (28, 45), (23, 40), (19, 42), (12, 44), (8, 44),
               (3, 42), (0, 38)],
    "Africa": [(-17, 15), (-16, 20), (-10, 30), (0, 36), (10, 37), (20, 32),
               (30, 31), (35, 28), (40, 20), (43, 12), (51, 11), (48, 2),
               (40, -5), (35, -15), (30, -25), (25, -33), (18, -35),
               (15, -27), (12, -18), (9, -1), (9, 4), (-8, 5), (-13, 8),
               (-17, 12)],
    "Asia": [(40, 68), (55, 70), (70, 72), (90, 75), (110, 76), (130, 72),
             (150, 70), (160, 65), (162, 60), (158, 52), (155, 45),
             (142, 42), (140, 38), (135, 34), (130, 33), (127, 35),
             (122, 38), (120, 30), (115, 22), (108, 18), (105, 10),
             (100, 8), (98, 15), (92, 20), (88, 22), (80, 15), (77, 8),
             (72, 20), (66, 25), (60, 25), (56, 26), (52, 28), (48, 30),
             (44, 29), (40, 32), (38, 36), (36, 36), (35, 40), (40, 45),
             (42, 50), (45, 55), (50, 60), (55, 65)],
    "Australia": [(113, -22), (114, -30), (115, -35), (120, -34), (125, -32),
                  (130, -32), (135, -35), (140, -38), (145, -38), (150, -37),
                  (153, -32), (150, -22), (146, -19), (142, -15), (142, -11),
                  (137, -12), (135, -15), (132, -12), (130, -13), (126, -14),
                  (122, -17), (118, -20)],
}

# Map pins (heroes 1-3 + cards 4-11), hand-spread: pairwise >=18px.
PINS = {1: (246, 856), 2: (186, 856), 3: (98, 845), 4: (264, 846),
        5: (237, 832), 6: (282, 839), 7: (298, 862), 8: (71, 835),
        9: (264, 826), 10: (278, 862), 11: (130, 874)}

CONT_LABELS = [("N AMERICA", 52, 824), ("S AMERICA", 160, 902),
               ("AFRICA", 228, 890), ("ASIA", 340, 820),
               ("OCEANIA", 360, 890)]

SCENES = {"gambia": scene_gambia, "forthood": scene_forthood,
          "riyadh": scene_riyadh_hero, "doha": scene_doha,
          "kyiv": scene_kyiv_power, "mine": scene_mine,
          "spicejet": scene_spicejet, "bitcoin": scene_bitcoin,
          "iran": scene_iran, "tanker": scene_tanker,
          "bolivia": scene_bolivia}

# ------------------------------------------------------------- drawing ---
def _center(d, y, s, font, fill):
    _text(d, (1024 - _tw(font, s)) / 2, y, s, font, fill)

def total_stories():
    return len(HEROES) + len(CARDS) + len(INDEX)

def regions_line():
    order = ["Africa", "Asia", "Europe", "N America", "S America", "Oceania"]
    counts = {r: 0 for r in order}
    for it in HEROES + CARDS + INDEX:
        counts[it["region"]] += 1
    assert sum(counts.values()) == total_stories(), "regions sum != stories"
    return " · ".join("%s %d" % (r.upper(), counts[r]) for r in order)

def draw_header(d):
    _center(d, 8, "Saturday 5 December 2026", F(SANS_B, 13), GREY)
    _center(d, 24, "THE WORLD IN ONE DAY", F(SERIF_B, 48), INK)
    _center(d, 78, "Riyadh missile downed, 3rd night · Gambia votes · "
                    "Fort Hood execution set", F(SERIF_I, 14), INK)
    _center(d, 98, "%d SOURCED STORIES · 6 CONTINENTS · ALL 5 DEC 2026 · UTC"
                    % total_stories(), F(SANS_B, 11), NAVY)
    _line(d, [(8, 114), (1016, 114)], LINE, 2)

def draw_timeline(d):
    _rect(d, (8, 118, 1016, 140), NAVY)
    f_lab, f_it = F(SANS_B, 10), F(SANS, 10)
    _text(d, 16, 124, "THE DAY IN UTC", f_lab, GOLD_LT)
    x = 16 + _tw(f_lab, "THE DAY IN UTC") + 14
    _text(d, x, 124, TIMELINE, f_it, WHITE)
    assert x + _tw(f_it, TIMELINE) <= 1016, "timeline overflows"

def draw_strip(d):
    """Six cells; numbers 32px with TRUE superscript anchors on the number.
    Anchor dropped for a cell if number+anchor would exceed cell-16px."""
    cw = (1024 - 16) / 6
    f_num, f_lab, f_anc = F(SANS_B, 31), F(SANS_B, 10), F(SANS_B, 12)
    for i, cell in enumerate(STRIP):
        x0 = 8 + i * cw
        cx = x0 + cw / 2
        nw = _tw(f_num, cell["num"])
        _text(d, cx - nw / 2, 142, cell["num"], f_num, INK)
        aw = _tw(f_anc, cell["anchor"])
        if nw + 2 + aw <= cw - 16:
            _text(d, cx + nw / 2 + 2, 144, cell["anchor"], f_anc, RED)
        else:
            print("strip: anchor dropped for %r (num %.1f + anchor %.1f > %.1f)"
                  % (cell["num"], nw, aw, cw - 16))
        _text(d, cx - _tw(f_lab, cell["label"]) / 2, 173, cell["label"],
              f_lab, GREY)
        if i:
            _line(d, [(x0, 142), (x0, 182)], GREY_LT, 1)
    _line(d, [(8, 140), (1016, 140)], GREY_LT, 1)
    _line(d, [(8, 186), (1016, 186)], GREY_LT, 1)

def draw_hero(page, d, hh, x, y0=188, w=330, hgt=312):
    scene_h = 150
    _scene(page, (x, y0, w, scene_h), SCENES[hh["scene"]])
    _ell(d, (x + 8, y0 + 8, x + 30, y0 + 30), RED)                    # badge
    bf = F(SANS_B, 13)
    _text(d, x + 19 - _tw(bf, hh["badge"]) / 2, y0 + 11, hh["badge"],
          bf, WHITE)
    draw_chip(d, x + 6, y0 + scene_h - 50, hh["chip"], size=28)
    _text(d, x + 8, y0 + scene_h + 6, hh["kicker"], F(SANS_B, 10), RED)
    hf = F(SERIF_B, 24)
    hl = fit_strict(d, hh["headline"], hf, w - 16, 2, "hero %d headline"
                    % hh["n"])
    hy = y0 + scene_h + 18
    for j, ln in enumerate(hl):
        _text(d, x + 8, hy + j * 26, ln, hf, INK)
    bf2 = F(SANS, 11)
    bl = fit_strict(d, hh["body"], bf2, w - 16, 3, "hero %d body" % hh["n"])
    by = hy + len(hl) * 26 + 3
    for j, ln in enumerate(bl):
        _text(d, x + 8, by + j * 13, ln, bf2, INK)
    wf = F(SERIF_I, 11)
    wl = fit_strict(d, "WHY IT MATTERS: " + hh["why"], wf, w - 16, 2,
                    "hero %d why" % hh["n"])
    wy = by + len(bl) * 13 + 3
    for j, ln in enumerate(wl):
        _text(d, x + 8, wy + j * 12.5, ln, wf, INK)
    assert wy + (len(wl) - 1) * 12.5 + 11 <= y0 + hgt - 17, \
        "hero %d text hits rule" % hh["n"]
    _line(d, [(x, y0 + hgt - 17), (x + w, y0 + hgt - 17)], GREY_LT, 1)
    _text(d, x + 8, y0 + hgt - 13, hh["source"], F(SANS, 9), GREY)
    draw_pill(d, x + w - 8, y0 + hgt - 15, hh["pill"],
              PILL_COLORS[hh["pill"]])

def draw_card(page, d, cc, x, y0, w=246, hgt=140):
    scene_h = 48
    _scene(page, (x, y0, w, scene_h), SCENES[cc["scene"]])
    _ell(d, (x + 5, y0 + 3, x + 23, y0 + 21), GOLD)                   # number
    nf = F(SANS_B, 12)
    ns = str(cc["n"])
    _text(d, x + 14 - _tw(nf, ns) / 2, y0 + 6, ns, nf, NAVY)
    draw_chip(d, x + 6, y0 + 19, cc["chip"], size=13)
    _text(d, x + 8, y0 + 50, cc["kicker"], F(SANS_B, 10), RED)
    hf = F(SERIF_B, 16)
    hl = fit_strict(d, cc["headline"], hf, w - 16, 2, "card %d headline"
                    % cc["n"])
    hy = y0 + 61
    for j, ln in enumerate(hl):
        _text(d, x + 8, hy + j * 17, ln, hf, INK)
    bf2 = F(SANS, 11)
    bl = fit_strict(d, cc["body"], bf2, w - 16, 2, "card %d body" % cc["n"])
    by = hy + len(hl) * 17 + 2
    for j, ln in enumerate(bl):
        _text(d, x + 8, by + j * 13, ln, bf2, INK)
    assert by + (len(bl) - 1) * 13 + 11 <= y0 + 122, \
        "card %d body hits rule" % cc["n"]
    _line(d, [(x, y0 + 122), (x + w, y0 + 122)], GREY_LT, 1)
    _text(d, x + 8, y0 + 126, cc["source"], F(SANS, 9), GREY)
    draw_pill(d, x + w - 8, y0 + 124, cc["pill"], PILL_COLORS[cc["pill"]])

def _lonlat(lon, lat, box):
    x0, y0, x1, y1 = box
    return (x0 + (lon + 180) / 360 * (x1 - x0),
            y0 + (90 - lat) / 180 * (y1 - y0))

def draw_map_index(d):
    _text(d, 8, 800, "WHERE IT HAPPENED", F(SANS_B, 11), NAVY)
    _text(d, 412, 800, "THE REST OF THE DAY", F(SANS_B, 11), NAVY)
    box = (8, 810, 400, 918)
    _rect(d, box, (222, 232, 238))
    for pts in CONTINENTS.values():
        _poly(d, [_lonlat(lon, lat, box) for lon, lat in pts],
              (214, 196, 160), (160, 140, 110))
    for name, lx, ly in CONT_LABELS:
        _text(d, lx, ly, name, F(SANS_B, 7), GREY)
    for n, (px, py) in PINS.items():                                  # pins
        _ell(d, (px - 8, py - 8, px + 8, py + 8), WHITE, RED, 2)
        pf = F(SANS_B, 12)
        ns = str(n)
        _text(d, px - _tw(pf, ns) / 2, py - 6, ns, pf, RED)
    for i, it in enumerate(INDEX):                                     # dots
        n = 12 + i
        px, py = it["dot"]
        _ell(d, (px - 4.5, py - 4.5, px + 4.5, py + 4.5), NAVY)
        df = F(SANS_B, 8)
        ns = str(n)
        _text(d, px - _tw(df, ns) / 2, py - 4, ns, df, WHITE)
    # index: two columns, one line per item, no wrap
    col_x = (412, 716)
    f_num, f_t, f_s = F(SANS_B, 8.5), F(SANS, 8.5), F(SANS, 8.5)
    for i, it in enumerate(INDEX):
        n = 12 + i
        col, row = divmod(i, 10)
        x = col_x[col]
        y = 814 + row * 10.5
        _text(d, x, y, "%d." % n, f_num, NAVY)
        tx = x + _tw(f_num, "%d." % n) + 5
        _text(d, tx, y, it["title"], f_t, INK)
        sx = tx + _tw(f_t, it["title"]) + 4
        _text(d, sx, y, "(%s)" % it["source"], f_s, GREY)
        assert sx + _tw(f_s, "(%s)" % it["source"]) <= 1016, \
            "index %d overflows" % n

def draw_footer(d):
    _rect(d, (8, 922, 1016, 950), NAVY)
    f_lab, f_it = F(SANS_B, 9.5), F(SANS, 9.5)
    lab = "DATE CHECK — NOT 5 DECEMBER, SO LEFT OUT:"
    lw = _tw(f_lab, lab)
    _text(d, 16, 926, lab, f_lab, GOLD_LT)
    first_w = 1016 - 16 - lw - 12
    lines = wrap(d, DATECHECK, f_it, first_w)
    # re-wrap the overflow of line 1 onto full-width lines
    if len(lines) > 1:
        rest = " ".join(lines[1:])
        lines = [lines[0]] + wrap(d, rest, f_it, 1016 - 32)
    assert len(lines) <= 2, "DATE CHECK wraps to %d lines" % len(lines)
    for j, ln in enumerate(lines):
        _text(d, 16 + lw + 12 if j == 0 else 16, 926 + j * 11, ln, f_it, WHITE)
    _text(d, 8, 954, "DIARY — " + DIARY, F(SANS, 9), GREY)
    _center(d, 968, regions_line(), F(SANS_B, 11), NAVY)
    _center(d, 982, SOURCES, F(SANS, 9), GREY)
    # legend: coloured dots + labels, centred as one group
    f_leg = F(SANS, 9)
    segs = [("● ", GREEN, "CONFIRMED  "), ("● ", NAVY, "OFFICIAL  "),
            ("● ", ORANGE, "REPORTED  "), ("● ", RED, "CLAIM  "),
            ("", GREY, "— ALL STORIES 5 DEC 2026 UNLESS MARKED")]
    total = sum(_tw(f_leg, b + l) for b, _, l in segs)
    x = (1024 - total) / 2
    for bullet, col, lab2 in segs:
        _text(d, x, 994, bullet, f_leg, col)
        x += _tw(f_leg, bullet)
        _text(d, x, 994, lab2, f_leg, GREY)
        x += _tw(f_leg, lab2)

def build():
    page = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(page)
    draw_header(d)
    draw_timeline(d)
    draw_strip(d)
    for i, hh in enumerate(HEROES):
        draw_hero(page, d, hh, 8 + i * 339)
    for i, cc in enumerate(CARDS):
        row, col = divmod(i, 4)
        draw_card(page, d, cc, 8 + col * 254, 508 + row * 148)
    draw_map_index(d)
    draw_footer(d)
    small = page.resize((1024, 1024), Image.LANCZOS)
    pal = small.convert("P", palette=Image.ADAPTIVE, colors=256)
    pal.save(OUT, optimize=True)
    data = open(OUT, "rb").read()
    print("stories=%d scenes=%d" % (total_stories(), len(HEROES) + len(CARDS)))
    print("regions: %s" % regions_line())
    print("file=%d bytes sha256=%s" % (len(data), hashlib.sha256(data).hexdigest()))

if __name__ == "__main__":
    build()
