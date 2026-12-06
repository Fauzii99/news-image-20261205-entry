#!/usr/bin/env python3
"""news-image-20261205 v9 — "The World in One Day", Saturday 5 December 2026.
v9 changes (spec-v9.md, from research-v9-jump.md): 13 scenes, 5-across
cards (Fujian + Venezuela promoted to cards 12-13; index now 17 items,
14-30, in 2 columns WITH per-item sources). Second data chip on ALL
13 scenes; card chips re-laid-out so chip1 (bottom row) and chip2 (top
row) can never touch (fixes the v8 cosmetic defect on cards 5/6/8).
Card headlines 15px / body 10px (5-across gate). DATE CHECK is now a
box with a reason per item (ala #8). Overnight results, all verified
from primary sources at build: Fort Hood EXECUTED (pronounced dead
13:17 CT / 19:17 UTC, Reuters + US Army statement); SpaceX NROL-132
launched 21:00 UTC, success (Spaceflight Now / SpaceX); Man Utd beat
Coventry 3-1 FT (Sky Sports — the "4-2" claim is false, never used).
Gambia results still due Sunday — stays DIARY. Scenes: Fujian tunnel
fire + Venezuela Guanare pilgrimage are new; Iran/Bolivia/SpiceJet
gained detail (P4). main.py untouched. Deterministic: fixed palette,
no timestamps, no randomness.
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

def draw_chip_right(d, x_right, y, text, size=13, color=NAVY, fg=WHITE):
    """Right-aligned chip (navy lozenge), size px bold, height size+12."""
    f = F(SANS_B, size)
    twd = _tw(f, text)
    h = size + 12
    x0 = x_right - twd - 16
    _rect(d, (x0, y, x_right, y + h), color)
    _text(d, x0 + 8, y + 6, text, f, fg)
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
    """v7 redraw (S16, m6, m9): DAYLIGHT scene — one big hand dropping a
    marble into a drum as the main subject; ballot boxes as background.
    No big yellow sun (it read as a fourth marble); only one of three
    heroes is dark navy now."""
    _vgrad(d, w, h, (186, 208, 226), (238, 232, 214))
    # ballot boxes, background left — raised above the chip (the chip
    # covers y=100..140, so boxes sit at y=64..100 to stay visible).
    for bx, col in ((18, (42, 96, 168)), (88, (42, 122, 74))):
        _rect(d, (bx, 64, bx + 52, 100), col)
        _rect(d, (bx, 64, bx + 52, 71), (250, 248, 243))
        _line(d, [(bx + 16, 68), (bx + 36, 68)], (26, 26, 26), 2)
    _rect(d, (0, 132, w, h), (120, 110, 88))                          # ground
    # drum (main subject, centre-right): body + open top
    _rect(d, (196, 74, 268, 132), (30, 52, 96))
    _ell(d, (196, 64, 268, 84), (52, 84, 140))
    _ell(d, (204, 68, 260, 80), (16, 28, 56))
    _rect(d, (196, 100, 268, 106), (52, 84, 140))
    # hand from top, pinching a marble over the drum
    _rect(d, (216, 0, 244, 52), (232, 190, 160))                      # forearm
    _rect(d, (212, 44, 250, 62), (232, 190, 160))                     # palm
    _rect(d, (214, 58, 224, 72), (232, 190, 160))                     # finger 1
    _rect(d, (236, 58, 246, 72), (232, 190, 160))                     # finger 2
    _ell(d, (222, 66, 238, 82), (250, 248, 243))                      # marble
    # one voter figure, small, right of the drum (clear of the chip)
    _ell(d, (284, 100, 300, 116), (232, 190, 160))
    _poly(d, [(280, 132), (304, 132), (300, 116), (284, 116)], (220, 80, 60))

def scene_forthood(d, w, h):
    """v7 redraw (S13): courthouse + sunset + BIG US flag. No clock tower
    (the old clock hands read as the letter 'L'); sky is no longer >40%
    empty grey."""
    _vgrad(d, w, h, (250, 186, 96), (214, 110, 62))                  # sunset
    _ell(d, (272, 30, 312, 70), (255, 214, 120))                     # low sun
    _rect(d, (0, 128, w, h), (88, 62, 48))                           # ground
    # big flag, left
    _line(d, [(30, 14), (30, 128)], (60, 60, 60), 3)                 # pole
    for i in range(7):                                                # stripes
        _rect(d, (30, 16 + i * 7, 104, 23 + i * 7),
              RED if i % 2 == 0 else WHITE)
    _rect(d, (30, 16, 58, 37), NAVY)
    for sx in range(34, 56, 7):
        for sy in range(20, 34, 7):
            _ell(d, (sx, sy, sx + 2, sy + 2), WHITE)
    # courthouse, centre-right: pediment + columns + steps
    _poly(d, [(120, 76), (300, 76), (210, 48)], (240, 232, 210))     # pediment
    _ell(d, (202, 54, 218, 70), GOLD_LT)                             # roundel
    _rect(d, (120, 76, 300, 128), (232, 222, 196))                   # facade
    for cx in (132, 168, 204, 240, 276):
        _rect(d, (cx, 80, cx + 12, 128), (250, 244, 226))            # columns
    _rect(d, (196, 104, 224, 128), (70, 60, 50))                     # door
    _rect(d, (110, 128, 310, 134), (200, 188, 160))                  # steps
    _rect(d, (104, 134, 316, 140), (180, 168, 140))

def scene_riyadh_hero(d, w, h):
    """NEW v6 hero 1: night skyline + missile arc + interception burst."""
    _vgrad(d, w, h, (10, 20, 44), (30, 50, 90))
    # v8: moon moved top-right — the top-left corner now holds hero chip2
    # ("MISSILE + DRONE"), and the moon would sit behind it.
    _ell(d, (288, 16, 314, 42), (240, 236, 210))                     # moon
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
    """v7 redraw (S14): Doha skyline (West Bay towers + Corniche) to match
    the kicker 'QATAR · DOHA FORUM'. The old podium + blank white board
    read as an empty sign. Card scene: h=48."""
    _vgrad(d, w, h, (64, 84, 128), (28, 40, 70))                     # dusk sky
    _ell(d, (20, 4, 30, 14), (240, 236, 210))                        # moon
    towers = [(0, 34, 22), (36, 26, 28), (64, 30, 24), (96, 22, 32),
              (120, 28, 26), (150, 24, 30), (180, 30, 22), (212, 26, 28)]
    for bx, bw, bh in towers:                                         # towers
        _rect(d, (bx, 36 - bh, bx + bw, 36), (18, 26, 48))
    _poly(d, [(100, 4), (108, 0), (116, 4)], (18, 26, 48))           # spire
    for bx, bw, bh in towers:                                         # lit windows
        for wx in range(bx + 4, bx + bw - 3, 8):
            for wy in (16, 22, 28):
                if wy > 36 - bh and (wx * 7 + wy) % 23 < 11:
                    _rect(d, (wx, wy, wx + 3, wy + 3), GOLD_LT)
    _rect(d, (0, 36, w, h), (16, 34, 64))                            # Corniche
    for x in range(6, int(w), 18):                                    # promenade lights
        _ell(d, (x, 42, x + 3, 45), GOLD_LT)

def scene_kyiv_power(d, w, h):
    """v7 redraw (1.1, K5): Kaniv dam at night — the dam wall is the single
    iconic subject (like top 3), dark city behind, ONE grid of lit windows.
    Card scene: h=48. Replaces the v6 skyline + pylon + lightning."""
    _vgrad(d, w, h, (14, 22, 42), (34, 48, 78))                      # night sky
    for sx, sy in ((18, 4), (60, 8), (120, 3), (180, 7), (220, 4)):
        _ell(d, (sx, sy, sx + 2, sy + 2), WHITE)                     # stars
    # dark city skyline behind the dam (top band, y <= 22)
    for bx, bw, bh in ((6, 26, 10), (34, 22, 13), (58, 30, 9),
                       (170, 28, 11), (200, 24, 14), (226, 20, 10)):
        _rect(d, (bx, 22 - bh, bx + bw, 22), (12, 18, 34))
    # ONE grid of lit windows on the tallest block (the "power" signal)
    for gx in range(202, 218, 5):
        for gy in range(10, 20, 5):
            _rect(d, (gx, gy, gx + 2, gy + 3), GOLD_LT)
    for wx, wy in ((14, 14), (42, 12), (66, 16), (176, 14), (232, 16)):
        _rect(d, (wx, wy, wx + 2, wy + 3), GOLD_LT)
    # dam wall + water
    _rect(d, (0, 22, w, 32), (96, 100, 104))                         # dam wall
    for x in range(10, int(w), 26):
        _line(d, [(x, 22), (x, 32)], (70, 74, 78), 2)
    _rect(d, (0, 32, w, h), (20, 36, 62))                            # water
    for wx in range(8, int(w), 30):
        _line(d, [(wx, 36), (wx + 16, 36)], (120, 160, 200), 2)
        _line(d, [(wx + 12, 42), (wx + 28, 42)], (90, 130, 170), 2)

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
    """v6 rewrite at 246 wide: grounded plane + runway + terminal.
    v9 P4: control tower (left, clear of the sun) + luggage cart (right,
    clear of the wing) — the sky/runway band was the emptiest of the
    card scenes."""
    _vgrad(d, w, h, (150, 190, 220), (210, 225, 235))
    _ell(d, (18, 6, 30, 18), GOLD_LT)                                # sun
    # control tower, left (shaft + cab + antenna)
    _rect(d, (36, 12, 46, 36), (120, 125, 130))
    _rect(d, (32, 8, 50, 14), (60, 70, 85))
    for wx in range(34, 48, 5):
        _rect(d, (wx, 10, wx + 3, 13), (180, 220, 235))
    _line(d, [(41, 8), (41, 3)], (60, 70, 85), 2)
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
    # luggage cart, right of the wing
    _rect(d, (168, 38, 190, 44), (90, 95, 100))
    _ell(d, (172, 43, 178, 48), (30, 30, 30))
    _ell(d, (182, 43, 188, 48), (30, 30, 30))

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
    # gold Bitcoin coin, bottom-right, big (one iconic subject, top 3)
    _ell(d, (206, 6, 244, 44), GOLD)                                  # outer ring
    _ell(d, (210, 10, 240, 40), (232, 190, 96))                      # face
    _text(d, 219, 12, "B", F(SANS_B, 26), (150, 110, 20))             # B mark

def scene_iran(d, w, h):
    """v7 redraw (S15): ONE recognizable F-16 side profile in dark sky.
    The old two white blobs read as clouds. v9 P4: thin cloud streaks
    top-left + a distant mountain ridge along the bottom (the sky band
    and the ground line were the emptiest parts)."""
    _vgrad(d, w, h, (16, 26, 48), (44, 60, 96))
    for sx, sy in ((16, 10), (60, 6), (120, 14), (180, 8), (224, 16)):
        _ell(d, (sx, sy, sx + 2, sy + 2), WHITE)                     # stars
    _ell(d, (w - 30, 6, w - 8, 28), (240, 220, 140))                # sun
    # thin cloud streaks, top-left
    _ell(d, (8, 6, 44, 11), (110, 130, 165))
    _ell(d, (52, 12, 84, 16), (100, 120, 155))
    # distant mountain ridge along the bottom
    _poly(d, [(0, h), (0, 44), (30, 38), (60, 44), (90, 39), (120, 44),
              (150, 38), (180, 44), (210, 40), (w, 44), (w, h)],
          (10, 18, 36))
    # F-16 side profile, nose right
    _poly(d, [(30, 26), (200, 26), (228, 32), (200, 38), (30, 38)],
          (200, 204, 210))                                           # fuselage
    _poly(d, [(60, 26), (110, 8), (140, 26)], (170, 174, 180))       # delta wing
    _poly(d, [(60, 38), (96, 46), (120, 38)], (170, 174, 180))       # tailplane
    _poly(d, [(36, 26), (52, 12), (64, 26)], (170, 174, 180))        # tail fin
    _poly(d, [(196, 26), (216, 22), (216, 30), (196, 30)], (40, 44, 50))  # cockpit
    _poly(d, [(8, 30), (30, 32), (30, 34), (8, 36)], (240, 160, 40))     # exhaust
    # small burst where it fell, bottom right
    _poly(d, [(w - 46, 46), (w - 34, 40), (w - 28, 46), (w - 38, 44),
              (w - 30, 38), (w - 40, 46)], GOLD_LT)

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
    # v9 P4: more protesters on the left + a Bolivian tricolour flag
    # on a pole at the right (clear of the truck).
    for x, col in ((22, (40, 90, 140)), (38, (200, 60, 40)),
                   (54, (220, 180, 60))):
        _ell(d, (x, 20, x + 8, 28), (232, 190, 160))
        _poly(d, [(x - 2, 36), (x + 10, 36), (x + 8, 28), (x, 28)], col)
    _line(d, [(186, 6), (186, 34)], (60, 60, 60), 2)                 # flag pole
    _rect(d, (186, 8, 214, 12), (200, 60, 40))                       # red
    _rect(d, (186, 12, 214, 16), (240, 220, 60))                     # yellow
    _rect(d, (186, 16, 214, 20), (40, 120, 60))                      # green
    _rect(d, (196, 20, 236, 36), (200, 200, 200))                    # stopped truck
    _ell(d, (204, 34, 216, 46), (30, 30, 30))
    _ell(d, (222, 34, 234, 46), (30, 30, 30))

def scene_fujian(d, w, h):
    """NEW v9 card 12: Jikeng Tunnel fire — dark tunnel mouth, flames,
    bus silhouette, smoke. Designed 246 wide (resized to card width)."""
    _vgrad(d, w, h, (40, 36, 34), (18, 16, 14))                      # dark tunnel
    # tunnel arch (lighter concrete rim around the mouth)
    _poly(d, [(60, h), (60, 18), (90, 4), (156, 4), (186, 18), (186, h)],
          (96, 90, 84))
    _poly(d, [(70, h), (70, 20), (96, 10), (150, 10), (176, 20), (176, h)],
          (24, 20, 18))
    # bus silhouette inside the mouth, left
    _rect(d, (82, 26, 138, 40), (12, 12, 12))
    for wx in range(86, 134, 10):
        _rect(d, (wx, 29, wx + 6, 34), (220, 180, 80))
    _ell(d, (90, 38, 100, 46), (10, 10, 10))
    _ell(d, (122, 38, 132, 46), (10, 10, 10))
    # flames licking from the bus roof / tunnel floor, centre-right
    for fx, fh, col in ((140, 14, (240, 120, 30)), (152, 20, (250, 180, 40)),
                        (164, 12, (240, 120, 30)), (146, 26, (250, 200, 80))):
        _poly(d, [(fx, 42), (fx + 5, 42 - fh), (fx + 10, 42)], col)
    _rect(d, (138, 40, 176, 44), (200, 90, 20))
    # smoke curling out of the mouth, top-right
    _ell(d, (188, 2, 214, 10), (150, 148, 146))
    _ell(d, (198, 8, 224, 16), (130, 128, 126))
    _ell(d, (208, 14, 232, 22), (110, 108, 106))
    # road dashes, bottom
    for x in range(8, int(w), 30):
        _rect(d, (x, 44, x + 14, 46), (200, 200, 200))

def scene_venezuela(d, w, h):
    """NEW v9 card 13: Guanare pilgrimage — sky, hills, crowd of
    pilgrims, two tricolour flags, a white banner. Designed 246 wide."""
    _vgrad(d, w, h, (150, 190, 220), (232, 226, 208))                # sky
    _ell(d, (210, 4, 228, 22), (250, 220, 140))                      # sun
    _poly(d, [(0, 30), (60, 12), (120, 30)], (110, 130, 110))        # hills
    _poly(d, [(90, 30), (170, 8), (246, 30)], (90, 110, 95))
    _rect(d, (0, 30, w, h), (150, 140, 110))                         # ground
    # crowd: rows of pilgrims (heads + shoulders), varied colours
    cols = [(200, 60, 40), (40, 90, 140), (220, 180, 60), (60, 120, 60),
            (180, 60, 90), (40, 90, 140), (200, 60, 40), (220, 180, 60)]
    for i, col in enumerate(cols):
        x = 14 + i * 28
        _ell(d, (x, 32, x + 9, 41), (232, 190, 160))
        _poly(d, [(x - 3, 48), (x + 12, 48), (x + 9, 41), (x, 41)], col)
    # two tricolour flags on poles (yellow/blue/red)
    for px in (30, 206):
        _line(d, [(px, 6), (px, 34)], (60, 60, 60), 2)
        _rect(d, (px, 8, px + 26, 12), (240, 200, 40))
        _rect(d, (px, 12, px + 26, 16), (40, 90, 180))
        _rect(d, (px, 16, px + 26, 20), (200, 60, 40))
    # white banner held across the middle of the crowd
    _rect(d, (88, 34, 158, 42), (250, 248, 243))
    _line(d, [(88, 38), (158, 38)], (178, 34, 34), 2)

# ------------------------------------------------------------------ data ---
HEROES = [
    dict(n=1, scene="riyadh", badge="1", chip="3RD NIGHT",
         chip2="MISSILE + DRONE", chip2_size=20, chip2_pos="topleft",
         pill="CONFIRMED",
         kicker="SAUDI ARABIA · MISSILE DEFENCE",
         headline="Riyadh downs Houthi missile, third night",
         body=("Air defences destroyed a Houthi ballistic missile aimed at "
               "Riyadh early Saturday, the third straight night; a drone "
               "was also downed."),
         why=("The Iran war's spillover keeps reaching Gulf capitals while "
              "Hormuz shipping runs under threat."),
         source="Reuters", region="Asia"),
    dict(n=2, scene="gambia", badge="2", chip="1.15M VOTE",
         chip2="7 CANDIDATES", chip2_size=20, chip2_pos="topleft",
         pill="OFFICIAL",
         kicker="THE GAMBIA · ELECTION",
         headline="Gambia votes; Barrow eyes a third term",
         body=("Polls open 08:00–17:00 GMT; 1,773 stations, 7 candidates, "
               "1.15m voters; Barrow faces Darboe; results due Sunday."),
         why="Marble-ballot vote tests the country's young democracy.",
         source="IEC · AP", region="Africa"),
    dict(n=3, scene="forthood", badge="3", chip="EXECUTED",
         chip2="FIRST IN 65 YRS", chip2_size=16, chip2_pos="topcenter",
         pill="OFFICIAL",
         kicker="UNITED STATES · MILITARY JUSTICE",
         headline="Army executes Fort Hood shooter",
         body=("Ex-Maj. Nidal Hasan died 13:17 CT by firing squad; SCOTUS "
               "denied a final stay; 13 killed in the 2009 shooting."),
         why=("First US military execution in 65 years; first firing "
              "squad since 1945."),
         source="US Army · AP", region="N America"),
]

CARDS = [
    dict(n=4, scene="doha", chip="600K+ KILLED", chip2="1.6M CASUALTIES",
         chip2_pos="topright", pill="OFFICIAL",
         kicker="QATAR · DOHA FORUM",
         headline="MI6 chief: 600,000+ Russians dead",
         body=("Metreweli: 1.6m casualties, 50,000 a month; war longer "
               "than WWI."),
         source="gov.uk · CNN", region="Asia"),
    dict(n=5, scene="kyiv", chip="4 KILLED", chip2="25 CRUISE MISSILES",
         chip2_pos="topright", pill="CONFIRMED",
         kicker="UKRAINE · WAR & ENERGY",
         headline="Missiles hit Kyiv dam; power cuts",
         body=("123 drones, 25 missiles; 4 killed. "
               "All-day cuts; ZNPP blackout 28."),
         source="Reuters", region="Europe"),
    dict(n=6, scene="mine", chip="HOSTAGES", chip2="950 RESCUED",
         chip2_pos="topcenter", pill="REPORTED",
         kicker="PAKISTAN · HOSTAGES",
         headline="Militants seize Reko Diq hostages",
         body=("BLF stormed mine before dawn; 5 killed, ~24 "
               "hostages; 950 rescued."),
         source="CNN", region="Asia"),
    dict(n=7, scene="spicejet", chip="6 DAYS", chip2="CASH CRISIS",
         chip2_pos="topright", pill="OFFICIAL",
         kicker="INDIA · AVIATION",
         headline="SpiceJet grounds all scheduled flights",
         body=("All flights halted Dec 5–10; cash crisis, fuel "
               "costs doubled."),
         source="Reuters", region="Asia"),
    dict(n=8, scene="bitcoin", chip="−17%", chip2="$3.6BN LIQUIDATED",
         chip2_pos="topleft", pill="CONFIRMED",
         kicker="MARKETS · CRYPTO",
         headline="Bitcoin crash deepens to $41,500",
         body=("Flash crash to $41,541 overnight, −17% in 24h; "
               "$3.6bn liquidated."),
         source="Reuters", region="N America"),
    dict(n=9, scene="iran", chip="FRIENDLY FIRE", chip2="MEHR RETRACTS",
         chip2_pos="topright", pill="CLAIM",
         kicker="IRAN · F-16 CLAIM",
         headline="Iran: F-16 downed by friendly fire",
         body=("Tehran: second F-16 downed the jet; Mehr retracts "
               "claim."),
         source="Reuters", region="Asia"),
    dict(n=10, scene="tanker", chip="33 CREW SAFE", chip2="18NM OFFSHORE",
         chip2_pos="topleft", pill="CONFIRMED",
         kicker="UAE · SHIPPING",
         headline="Tanker hit off Fujairah, crew safe",
         body=("DESH VIRAAT hit 18nm off Fujairah; fire out, all "
               "33 safe."),
         source="Reuters · UKMTO", region="Asia"),
    dict(n=11, scene="bolivia", chip="DAY 6", chip2="TALKS STALLED",
         chip2_pos="topright", pill="CONFIRMED",
         kicker="BOLIVIA · UNREST",
         headline="Bolivia diesel strike hits day six",
         body=("Blockades persist in Santa Cruz and Potosí; talks "
               "stalled."),
         source="Infobae · Reuters", region="S America"),
    dict(n=12, scene="fujian", chip="26 DEAD", chip2="TUNNEL FIRE",
         chip2_pos="topright", pill="CONFIRMED",
         kicker="CHINA · TUNNEL FIRE",
         headline="Fujian tunnel fire kills 26",
         body=("Bus fire in Jikeng tunnel late Fri; toll confirmed "
               "Sat; driver held."),
         source="Reuters · Xinhua", region="Asia"),
    dict(n=13, scene="venezuela", chip="GUANARE", chip2="PILGRIMAGE",
         chip2_pos="topright", pill="REPORTED",
         kicker="VENEZUELA · PILGRIMAGE",
         headline="González joins Machado at Guanare",
         body=("Exiled leader returns; joins Machado at Guanare "
               "pilgrimage."),
         source="AP", region="S America"),
]

# Index items (numbers 14+ assigned in list order). v9: 17 items, 2
# columns, WITH a per-item source (P6 — the v8 3-column no-source index
# was an outlier vs top 1/2/8). Fujian + Venezuela are cards 12-13 now.
# Chess is EUROPE (Geneva). Fujian toll confirmed Sat — a 5 Dec story,
# verified Reuters/Xinhua/CCTV: 26 dead, 22 at scene + 4 in hospital,
# fire 23:50 Fri, out Sat morning. Man Utd FT 3-1 (Sky Sports — the
# "4-2" claim is false, never used). SpaceX NROL-132 launched 21:00 UTC,
# success (Spaceflight Now / SpaceX).
INDEX = [
    dict(key="gaza",    title="Camps flooded; WHO warning", region="Asia", source="Al Jazeera"),
    dict(key="meloni",  title="Meloni keynotes Atreju", region="Europe", source="Guardian"),
    dict(key="putinmodi", title="Putin–Modi deals, day 2", region="Asia", source="Reuters"),
    dict(key="chelsea", title="Chelsea beat Liverpool 3-0", region="Europe", source="Premier League"),
    dict(key="wbbl",    title="Sixers win by 1 wicket", region="Oceania", source="Cricinfo"),
    dict(key="plateau", title="Plateau attacks kill 30+", region="Africa", source="Reuters"),
    dict(key="spacex",  title="SpaceX launches NROL-132", region="N America", source="SpaceX"),
    dict(key="uefa",    title="8 WWC deciders; 7 spots", region="Europe", source="UEFA"),
    dict(key="chess",   title="Chess rest day; 5.5–3.5", region="Europe", source="FIDE"),
    dict(key="soilday", title="World Soil Day", region="N America", source="UN"),
    dict(key="dohaforum", title="Doha Forum opens", region="Asia", source="QNA"),
    dict(key="quake",   title="M6.1 quake, East Pacific", region="Oceania", source="USGS"),
    dict(key="f1",      title="Hadjar maiden pole 1:23.956", region="Asia", source="F1"),
    dict(key="kzn",     title="KZN 4–6m waves warning", region="Africa", source="SAWS"),
    dict(key="nz",      title="NZ recount confirms Labour", region="Oceania", source="Reuters"),
    dict(key="manutd",  title="Man Utd beat Coventry 3-1", region="Europe", source="Sky Sports"),
    dict(key="ioc",     title="IOC approves $1.8bn package", region="Asia", source="Reuters"),
]

# Number strip: true-superscript anchors sit ON the big number (like #1/#2).
STRIP = [
    dict(num="1.15M",  anchor="2",  label="GAMBIA VOTERS"),
    dict(num="65",     anchor="3",  label="YRS SINCE LAST EXECUTION"),
    dict(num="600K+",  anchor="4",  label="RUSSIANS KILLED, MI6"),
    dict(num="$41,541", anchor="8", label="BITCOIN LOW"),
    dict(num="33",     anchor="10", label="CREW SAFE, FUJAIRAH"),
    dict(num="28TH",   anchor="5",  label="ZAPORIZHZHIA BLACKOUT"),
]

# DATE CHECK (v9 P3): a box with a reason per item, ala #8 — 8 items,
# each "story — why it is out". No Kherson toll figure (a 4 Dec fact
# that was a v6 error — it stays out of the image entirely).
DATECHECK = [
    ("F-16 Hormuz crash", "4 Dec"),
    ("Cuba leaflet plane", "4 Dec"),
    ("Bolton sentenced", "4 Dec"),
    ("US payrolls −6,000", "released 4 Dec"),
    ("Sarov blast, 5 dead", "4 Dec"),
    ("Papua toll 64", "4 Dec"),
    ("Chess Game 9 draw", "4 Dec"),
    ("Tunisia boat, 23 dead", "4 Dec"),
]

TIMELINE = ("overnight Riyadh intercept · 08:00 Gambia polls open · "
            "12:30 Chelsea–Liverpool · 14:00 F1 qualifying · "
            "17:00 Gambia polls close · 19:17 Fort Hood execution")

# DIARY: only Gambia is still pending at build time (results due
# Sunday). Fort Hood (executed 19:17 UTC) and SpaceX (launched 21:00
# UTC) are results now, not diary items.
DIARY = "Gambia results due Sunday"

SOURCES = ("SOURCES: REUTERS · AP · AFP · BBC · CNN · SKY SPORTS · "
           "CRICINFO · FIDE · UEFA · SAWS · UKMTO · IEC · GOV.UK · F1 · "
           "USGS · DOHA FORUM · XINHUA · SPACEX · US ARMY")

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

# Map pins (heroes 1-3 + cards 4-13), re-spread for the new box
# (8, 815, 400, 901): pairwise >=16px (pins are 16px wide). Scaled from
# the v7 positions, then nudged (pin 9 moved up-left to clear pins 4/6;
# pin 13 nudged to (-72, 12) so it clears pin 11 Bolivia by 17px).
PINS = {1: (244, 853), 2: (186, 853), 3: (98, 845), 4: (262, 847),
        5: (237, 836), 6: (284, 840), 7: (296, 855), 8: (71, 841),
        9: (268, 831), 10: (276, 858), 11: (134, 867), 12: (335, 845),
        13: (126, 852)}

CONT_LABELS = [("N AMERICA", 44, 821), ("S AMERICA", 160, 887),
               ("AFRICA", 228, 877), ("ASIA", 330, 820),
               ("OCEANIA", 352, 887)]

SCENES = {"gambia": scene_gambia, "forthood": scene_forthood,
          "riyadh": scene_riyadh_hero, "doha": scene_doha,
          "kyiv": scene_kyiv_power, "mine": scene_mine,
          "spicejet": scene_spicejet, "bitcoin": scene_bitcoin,
          "iran": scene_iran, "tanker": scene_tanker,
          "bolivia": scene_bolivia, "fujian": scene_fujian,
          "venezuela": scene_venezuela}

# Card grid (v9 P2): 5-across, 10 cards, w=195, gap 8, rows y0=517/661.
CARD_XS = [8, 211, 414, 617, 820]
CARD_W = 195

# ------------------------------------------------------------- drawing ---
def _center(d, y, s, font, fill):
    _text(d, (1024 - _tw(font, s)) / 2, y, s, font, fill)

def total_stories():
    # v9: 30 numbered stories (3 heroes + 10 cards + 17 index). The power
    # cuts inside card 5 are NOT counted separately any more.
    return len(HEROES) + len(CARDS) + len(INDEX)

def regions_line():
    # Continent = dateline / lead source; global stories follow the lead
    # dateline (Bitcoin -> N America via Coinbase/US; Soil Day -> N America
    # via UN HQ New York; chess -> Europe, Geneva).
    order = ["Africa", "Asia", "Europe", "N America", "S America", "Oceania"]
    counts = {r: 0 for r in order}
    for it in HEROES + CARDS + INDEX:
        counts[it["region"]] += 1
    assert sum(counts.values()) == total_stories(), "regions sum != stories"
    return " · ".join("%s %d" % (r.upper(), counts[r]) for r in order)

def wrap_segments(d, s, font, first_w, rest_w):
    """Wrap a ' · '-joined list by whole segments (never split an item
    across lines — v6 split 'US payrolls −6,000' across two lines, m1)."""
    segs = s.split(" · ")
    lines, cur = [], ""
    for seg in segs:
        t = (cur + " · " + seg).strip() if cur else seg
        cap = first_w if not lines else rest_w
        if _tw(font, t) <= cap or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = seg
    if cur:
        lines.append(cur)
    return lines

def draw_header(d):
    """v8 P1: masthead hierarchy FLIPPED, like #1/#2 — full-width navy band
    with small gold caps title on top + GIANT white date below (44px serif
    bold, cap height 33px measured). Subtitle + story-count line below."""
    _rect(d, (0, 0, 1024, 92), NAVY)
    _center(d, 11, "THE WORLD IN ONE DAY", F(SANS_B, 10), GOLD_LT)
    _center(d, 31, "Saturday 5 December 2026", F(SERIF_B, 44), WHITE)
    _center(d, 97, "Riyadh missile downed, 3rd night · Gambia votes · "
                    "Fort Hood execution carried out", F(SERIF_I, 14), INK)
    _center(d, 115, "%d SOURCED STORIES · 6 CONTINENTS · ALL 5 DEC 2026 · UTC"
                    % total_stories(), F(SANS_B, 11), NAVY)
    _line(d, [(8, 130), (1016, 130)], LINE, 2)

def draw_timeline(d):
    _rect(d, (8, 135, 1016, 155), NAVY)
    f_lab, f_it = F(SANS_B, 10), F(SANS, 10)
    _text(d, 16, 140, "THE DAY IN UTC", f_lab, GOLD_LT)
    x = 16 + _tw(f_lab, "THE DAY IN UTC") + 14
    _text(d, x, 140, TIMELINE, f_it, WHITE)
    assert x + _tw(f_it, TIMELINE) <= 1016, "timeline overflows"

def draw_strip(d):
    """v8: same 6 cells as v7, shifted down to y 157-207. Numbers 29px
    (hard floor), labels below; TRUE superscript anchors on the number."""
    _line(d, [(8, 157), (1016, 157)], GREY_LT, 1)
    _text(d, 10, 158, "SATURDAY IN NUMBERS — RED NO. = STORY NO.",
          F(SANS_B, 7), GREY)
    cw = (1024 - 16) / 6
    f_num, f_lab, f_anc = F(SANS_B, 29), F(SANS_B, 10), F(SANS_B, 12)
    for i, cell in enumerate(STRIP):
        x0 = 8 + i * cw
        cx = x0 + cw / 2
        nw = _tw(f_num, cell["num"])
        _text(d, cx - nw / 2, 167, cell["num"], f_num, INK)
        aw = _tw(f_anc, cell["anchor"])
        if nw + 2 + aw <= cw - 16:
            _text(d, cx + nw / 2 + 2, 169, cell["anchor"], f_anc, RED)
        else:
            print("strip: anchor dropped for %r (num %.1f + anchor %.1f > %.1f)"
                  % (cell["num"], nw, aw, cw - 16))
        _text(d, cx - _tw(f_lab, cell["label"]) / 2, 196, cell["label"],
              f_lab, GREY)
        if i:
            _line(d, [(x0, 163), (x0, 203)], GREY_LT, 1)
    _line(d, [(8, 207), (1016, 207)], GREY_LT, 1)

def draw_hero(page, d, hh, x, y0=211, w=330, hgt=300):
    scene_h = 142
    _scene(page, (x, y0, w, scene_h), SCENES[hh["scene"]])
    _ell(d, (x + 8, y0 + 8, x + 30, y0 + 30), RED)                    # badge
    bf = F(SANS_B, 13)
    _text(d, x + 19 - _tw(bf, hh["badge"]) / 2, y0 + 11, hh["badge"],
          bf, WHITE)
    draw_chip(d, x + 6, y0 + scene_h - 50, hh["chip"], size=28)
    # v8 P2: second data chip. "topleft" sits right of the badge (top strip
    # is sky in Riyadh/Gambia); "topcenter" sits above the pediment
    # (Fort Hood — the only clear strip there). Size 20 (16 for Fort Hood):
    # a 28px second chip cannot share the 330px scene width with chip1
    # (measured 190+295px), and 20px/16px still reads at 300px (~6px/5px).
    if hh.get("chip2"):
        s2 = hh.get("chip2_size", 20)
        if hh["chip2_pos"] == "topleft":
            draw_chip(d, x + 34, y0 + 8, hh["chip2"], size=s2)
        elif hh["chip2_pos"] == "topcenter":
            draw_chip(d, x + 108, y0 + 8, hh["chip2"], size=s2)
        elif hh["chip2_pos"] == "bottomright":
            draw_chip_right(d, x + w - 6, y0 + scene_h - 44,
                            hh["chip2"], size=s2)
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

def draw_card(page, d, cc, x, y0, w=CARD_W, hgt=138):
    """v9 P1/P2: 5-across card (w=195), scene 50px, headline 15px serif
    bold, body 10px. Chips are on TWO SEPARATE ROWS so they can never
    touch: chip2 on the TOP row (y0+0..24, size 12), chip1 on the BOTTOM
    row (y0+26..50, size 12) — a 2px vertical gap by construction. This
    fixes the v8 cosmetic defect where chip1/chip2 backgrounds merged
    on cards 5/6/8. Scenes are drawn at design width 246 then LANCZOS
    resized to 195 (flat vector scenes stretch cleanly)."""
    scene_h = 50
    _scene(page, (x, y0, w, scene_h), SCENES[cc["scene"]], design_w=246)
    _ell(d, (x + 5, y0 + 3, x + 23, y0 + 21), GOLD)                   # number
    nf = F(SANS_B, 12)
    ns = str(cc["n"])
    _text(d, x + 14 - _tw(nf, ns) / 2, y0 + 6, ns, nf, NAVY)
    if cc.get("chip2"):
        if cc["chip2_pos"] == "topright":
            draw_chip_right(d, x + w - 6, y0 + 0, cc["chip2"], size=12)
        elif cc["chip2_pos"] == "topleft":
            draw_chip(d, x + 27, y0 + 0, cc["chip2"], size=12)
        elif cc["chip2_pos"] == "topcenter":
            draw_chip(d, x + 68, y0 + 0, cc["chip2"], size=12)
    draw_chip(d, x + 6, y0 + 26, cc["chip"], size=12)
    _text(d, x + 8, y0 + 52, cc["kicker"], F(SANS_B, 10), RED)
    hf = F(SERIF_B, 15)
    hl = fit_strict(d, cc["headline"], hf, w - 16, 2, "card %d headline"
                    % cc["n"])
    hy = y0 + 63
    for j, ln in enumerate(hl):
        _text(d, x + 8, hy + j * 16, ln, hf, INK)
    bf2 = F(SANS, 10)
    bl = fit_strict(d, cc["body"], bf2, w - 16, 2, "card %d body" % cc["n"])
    by = hy + len(hl) * 16 + 2
    for j, ln in enumerate(bl):
        _text(d, x + 8, by + j * 12, ln, bf2, INK)
    assert by + (len(bl) - 1) * 12 + 10 <= y0 + 120, \
        "card %d body hits rule" % cc["n"]
    _line(d, [(x, y0 + 120), (x + w, y0 + 120)], GREY_LT, 1)
    _text(d, x + 8, y0 + 124, cc["source"], F(SANS, 9), GREY)
    draw_pill(d, x + w - 8, y0 + 122, cc["pill"], PILL_COLORS[cc["pill"]])

def _lonlat(lon, lat, box):
    x0, y0, x1, y1 = box
    return (x0 + (lon + 180) / 360 * (x1 - x0),
            y0 + (90 - lat) / 180 * (y1 - y0))

def draw_map_index(d):
    _text(d, 8, 805, "WHERE IT HAPPENED", F(SANS_B, 11), NAVY)
    _text(d, 412, 805, "THE REST OF THE DAY", F(SANS_B, 11), NAVY)
    box = (8, 815, 400, 901)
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
    # index: two columns (9+8), 9px, WITH a per-item source (v9 P6 —
    # the pattern of top 1/2/8). Row spacing 10px: last row 896 + 9px
    # text ends ~905, clear of the DATE CHECK box at 907.
    col_x = (412, 714)
    f_tag = F(SANS_B, 9)
    f_num, f_t, f_s = F(SANS_B, 9), F(SANS, 9), F(SANS_I, 9)
    for i, it in enumerate(INDEX):
        n = 14 + i
        col, row = (0, i) if i < 9 else (1, i - 9)
        x = col_x[col]
        y = 816 + row * 10
        tag = it["region"].upper() + " — "
        _text(d, x, y, tag, f_tag, RED)
        tx = x + _tw(f_tag, tag)
        _text(d, tx, y, "%d." % n, f_num, NAVY)
        tx += _tw(f_num, "%d." % n) + 5
        _text(d, tx, y, it["title"], f_t, INK)
        tx += _tw(f_t, it["title"]) + 5
        _text(d, tx, y, it["source"], f_s, GREY)
        limit = 706 if col == 0 else 1016
        assert tx + _tw(f_s, it["source"]) <= limit, \
            "index %d overflows col %d" % (n, col)

def draw_footer(d):
    """v9 P3: DATE CHECK is a BOX (907-966) with a reason per item, ala
    #8 — header + 2 columns x 4 rows. Footer lines shift down 4-21px
    vs v8 (DIARY 970, regions 982, sources 994, legend 1006)."""
    _rect(d, (8, 907, 1016, 966), NAVY)
    f_lab, f_it = F(SANS_B, 9), F(SANS, 9)
    lab = "DATE CHECK — EXCLUDED, AND WHY"
    _text(d, 16, 911, lab, f_lab, GOLD_LT)
    _text(d, 16 + _tw(f_lab, lab) + 10, 911,
          "Checked against the wires — left out, not 5 Dec:", f_it, WHITE)
    f_dc, f_x = F(SANS, 8.5), F(SANS_B, 8.5)
    for i, (story, why) in enumerate(DATECHECK):
        col, row = divmod(i, 4)
        x = 16 + col * 500
        y = 924 + row * 10.5
        _text(d, x, y, "× ", f_x, RED_LT)
        _text(d, x + _tw(f_x, "× "), y, "%s — %s" % (story, why),
              f_dc, WHITE)
    _text(d, 8, 970, "DIARY — " + DIARY, F(SANS, 9), GREY)
    _center(d, 982, regions_line(), F(SANS_B, 11), NAVY)
    _center(d, 994, SOURCES, F(SANS, 9), GREY)
    # legend: coloured dots + labels, centred as one group
    f_leg = F(SANS, 9)
    segs = [("● ", GREEN, "CONFIRMED  "), ("● ", NAVY, "OFFICIAL  "),
            ("● ", ORANGE, "REPORTED  "), ("● ", RED, "CLAIM  "),
            ("", GREY, "— ALL STORIES 5 DEC 2026 UNLESS MARKED")]
    total = sum(_tw(f_leg, b + l) for b, _, l in segs)
    x = (1024 - total) / 2
    for bullet, col, lab2 in segs:
        _text(d, x, 1006, bullet, f_leg, col)
        x += _tw(f_leg, bullet)
        _text(d, x, 1006, lab2, f_leg, GREY)
        x += _tw(f_leg, lab2)

def build():
    page = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(page)
    draw_header(d)
    draw_timeline(d)
    draw_strip(d)
    for i, hh in enumerate(HEROES):
        draw_hero(page, d, hh, 8 + i * 339, y0=211)
    for i, cc in enumerate(CARDS):
        row, col = divmod(i, 5)
        draw_card(page, d, cc, CARD_XS[col], 517 + row * 144)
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
