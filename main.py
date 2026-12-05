#!/usr/bin/env python3
"""news-image-20261205 v2 -- "The World in One Day", Saturday 5 December 2026.

v2 = v1 with a font-loading fix ONLY (no content/layout/story change).
v1 graded FAILED ("execution 1: the program exited with code 1", wall
216ms): it loaded LiberationSerif-Italic with no fallback, and that file
does not exist in the grader sandbox. v2 resolves every font role from a
candidate chain (DejaVu + Noto first -- both proven in the grader by the
1203 entry -- Liberation last as a local-only fallback) and cross-falls
back to any other role's font before it would ever crash; the resolved
files are recorded in FONTS_USED below. On this machine: SERIF_B =
DejaVuSerif-Bold, SERIF_I = NotoSerif-Italic, SANS = DejaVuSans,
SANS_B = DejaVuSans-Bold.

Front-page family, navy + gold on cream. 27 dated stories, 13 drawn scenes:
  heroes 1-3: F-16 down near Hormuz / Gambia votes / Riyadh missile, 3rd night
  cards  4-13: Doha Forum / Kyiv missiles / Ukraine power cuts / Reko Diq hostages /
              SpiceJet grounding / Bitcoin crash / Cuba leaflet plane /
              Fujian tunnel fire / Putin-Modi Delhi deals / Nvidia filing miss
  index 14-27: Europe statement / China hackers / Waltz / Meloni / Venezuela /
              Papua toll / chess / Tunisia boat / NNPC / King Charles /
              Beirut clashes / World Soil Day / Abby Choi sentencing / markets (Fri)

Fallback decisions (verified by web search at build, Sat 5 Dec ~10:51 UTC):
  - Fort Hood execution (19:00 UTC), F1 Abu Dhabi qualifying (14:00 GMT) and
    Chelsea v Liverpool (12:30 GMT) had NOT happened yet, so all three sit in
    the DIARY strip ("scheduled today, not yet news") -- never guessed.
    H3 was therefore the Riyadh missile (promoted from card 4) and Doha Forum
    was promoted from the index to card 4. The 2-1 Chelsea scoreline floating
    in search results is the 4 Oct 2025 fixture -- a trap, not used.
  - Header count is 27 STORIES, not 29: the three not-yet-news items are in
    DIARY, not counted as stories. Scenes stay 13 (3 heroes + 10 cards).

Layout rules (playbook how-to-win 1203, section 7):
  - Every card has a DEDICATED bottom row (source left + pill right), split
    from the body by a rule. Body is capped at 2 lines and NEVER enters the
    pill row -- the defect that killed v8 in 1203 (cards 4,6,7,8,11,13).
  - Every one of the 13 scenes carries a big numbered/keyword chip inside
    the scene itself, readable at 300px without the body text.
  - Cards in a 5-across grid; map with red pins 1-13 + navy dots 14-27;
    continent footer counted from the final story list.
  - Supersampling 2x (draw at 2048, LANCZOS down to 1024). Flat zones,
    no mottling/grain. PNG palette, target <=400 KB. Deterministic:
    no random, no timestamps, no network.
"""
import os
from PIL import Image, ImageDraw, ImageFont

SS = 2  # supersampling: draw at 2048, downscale to 1024
W, H = 1024, 1024

CREAM = (247, 241, 227)
NAVY = (14, 30, 58)
GOLD = (201, 162, 39)
INK = (17, 17, 17)
GREY = (85, 85, 85)
RED = (185, 28, 28)
GREEN = (30, 107, 58)
BLUE = (29, 78, 137)
AMBER = (138, 90, 0)
BRICK = (156, 43, 27)
MAPNAVY = (44, 74, 115)
WHITE = (255, 255, 255)
SKY = (158, 184, 214)
SKYDARK = (44, 74, 115)

PILLS = {"CONFIRMED": GREEN, "OFFICIAL": BLUE, "REPORTED": AMBER,
         "CLAIM": BRICK, "TODAY": RED}

def _pick(candidates):
    """First candidate path that exists on this machine, else None."""
    for p in candidates:
        if os.path.exists(p):
            return p
    return None


# Font roles. Candidate order per role: DejaVu + Noto first (both proven
# present in the grader sandbox by the news-image-20261203 entry, which
# rendered with DejaVuSerif-Bold, NotoSerif-Italic, DejaVuSans,
# DejaVuSans-Bold, NotoSerif-ExtraCondensedBold and NotoSerif-Bold);
# Liberation last, as a local-only fallback (v1 crashed in the grader
# with exit 1 because LiberationSerif-Italic does not exist there).
_SERIF_B_CANDS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSerif-Bold.ttf",
]
_SERIF_I_CANDS = [
    "/usr/share/fonts/truetype/noto/NotoSerif-Italic.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf",
]
_SANS_CANDS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
]
_SANS_B_CANDS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]

SERIF_B = _pick(_SERIF_B_CANDS)
SERIF_I = _pick(_SERIF_I_CANDS)
SANS = _pick(_SANS_CANDS)
SANS_B = _pick(_SANS_B_CANDS)

# Cross-role fallback: if a whole role has no candidate on this machine,
# reuse the first font that exists in any other role instead of crashing.
# (Never silently degrades to ImageFont.load_default().)
_ANY = [p for p in (SERIF_B, SERIF_I, SANS, SANS_B) if p]
if not _ANY:
    raise RuntimeError(
        "no usable TTF font found; tried: %s"
        % ", ".join(_SERIF_B_CANDS + _SERIF_I_CANDS
                     + _SANS_CANDS + _SANS_B_CANDS))
SERIF_B = SERIF_B or _ANY[0]
SERIF_I = SERIF_I or _ANY[0]
SANS = SANS or _ANY[0]
SANS_B = SANS_B or _ANY[0]

# Resolved fonts, recorded for the build report (which file each role
# actually uses on the machine that renders this run).
FONTS_USED = {"SERIF_B": SERIF_B, "SERIF_I": SERIF_I,
              "SANS": SANS, "SANS_B": SANS_B}


def F(path, size):
    """Font at 1024-scale `size`, rendered at 2x for supersampling."""
    if not path:
        raise RuntimeError("font path missing for a role; see FONTS_USED")
    return ImageFont.truetype(path, int(round(size * SS)))


def sc(v):
    return int(round(v * SS))


# ---------------------------------------------------------------- data
HEROES = [
    dict(chip="F-16 DOWN", badge="CLAIM", pill="CLAIM", source="CENTCOM",
         headline="F-16 down near Hormuz; pilot rescued by drone boat",
         body="Jet went down Friday; CENTCOM confirms Saturday. Pentagon: "
              "likely Iranian missile. Trump: pilot \u2018in great shape\u2019.",
         why="Second drone-boat rescue of the war; US\u2013Iran standoff at sea.",
         scene="f16"),
    dict(chip="1.15M VOTE", badge="TODAY", pill="OFFICIAL", source="AP",
         headline="Gambia votes: 1.15 million choose a president",
         body="Polls 08:00\u201317:00 GMT, 1,773 stations, 7 candidates. "
              "Barrow vs Darboe; results Sunday.",
         why="Marble-ballot vote tests the country\u2019s young democracy.",
         scene="gambia"),
    dict(chip="3RD NIGHT", badge="TODAY", pill="CONFIRMED", source="Reuters",
         headline="Houthi missile at Riyadh downed, 3rd night",
         body="Saudi-led coalition intercepts ballistic missile + drone "
              "early Sat; sirens, then all-clear.",
         why="Third straight night of intercepts over the Saudi capital.",
         scene="riyadh"),
]

CARDS = [
    dict(num=4, chip="6,750", scene="doha", pill="OFFICIAL", source="QNA",
         headline="Doha Forum opens with 6,750 delegates",
         body="24th edition opens Sat in Doha; 126 nations, 25+ foreign "
              "ministers; Amir honours UN chief."),
    dict(num=5, chip="2 KILLED", scene="kyiv", pill="CONFIRMED",
         source="Kyiv Independent",
         headline="Russian missiles pound Kyiv overnight",
         body="2 killed, 17 hurt; 6 homes destroyed. Zelenskyy: 4 killed "
              "across Ukraine."),
    dict(num=6, chip="BLACKOUT", scene="power", pill="OFFICIAL", source="Ukrenergo",
         headline="Ukraine under all-day power cuts",
         body="Scheduled cuts across most regions Sat; Nov 28 attack damage "
              "blamed."),
    dict(num=7, chip="HOSTAGES", scene="mine", pill="REPORTED", source="CNN",
         headline="Militants seize hostages at Reko Diq mine",
         body="BLF stormed Barrick\u2019s copper-gold mine Fri night; 5 killed, "
              "~24 hostages, 950+ rescued."),
    dict(num=8, chip="6 DAYS", scene="spicejet", pill="OFFICIAL", source="Reuters",
         headline="SpiceJet grounds all flights for 6 days",
         body="All scheduled flights halted Dec 5\u201310; cash crisis, fuel "
              "costs doubled; 6 aircraft left."),
    dict(num=9, chip="\u221217%", scene="bitcoin", pill="CONFIRMED", source="Finnhub",
         headline="Bitcoin crashes below $50,000",
         body="Flash-crash to $41,541 early Sat, recovers to ~$44,500; "
              "$3.6bn liquidated in 24h."),
    dict(num=10, chip="LEAFLET DROP", scene="cuba", pill="REPORTED", source="CNN",
         headline="Leaflet plane buzzes Havana",
         body="Cuba condemns Friday flight over the capital; Canadian pilot "
              "flew in from Florida Keys."),
    dict(num=11, chip="26 DEAD", scene="tunnel", pill="CONFIRMED", source="CCTV",
         headline="Tunnel truck fire kills 26 in Fujian",
         body="Tyre fire late Fri in Jikeng Tunnel; most victims bus "
              "passengers; driver detained."),
    dict(num=12, chip="$100BN", scene="delhi", pill="OFFICIAL", source="Reuters",
         headline="Putin\u2013Modi sign Delhi deals",
         body="23rd summit Sat: 10+ govt deals, 15+ commercial MoUs; $100bn "
              "trade target by 2030."),
    dict(num=13, chip="\u22127.8%", scene="nvidia", pill="REPORTED", source="SEC",
         headline="Nvidia misses quarterly filing deadline",
         body="Board probe into Huang still open; \u2018material weaknesses\u2019; "
              "Taiwan shipments under review; shares \u22127.8%."),
]

INDEX = [
    (14, "EU, E5, NATO & Ukraine \u2018fully prepared for peace talks\u2019 "
         "(European Council)"),
    (15, "NYT: China-linked hackers likely breached CIA, FBI & USDA via AI "
         "tool Artex (NYT)"),
    (16, "Trump names UN envoy Mike Waltz next press secretary, starts "
         "Jan 1 (Reuters)"),
    (17, "Meloni speaks at Atreju rally in Rome; Le Pen due Sunday "
         "(Guardian)"),
    (18, "Gonz\u00e1lez joins Machado at Guanare pilgrimage, \u2018pilgrimage "
         "of hope\u2019 (AP)"),
    (19, "Papua unrest toll 64 dead \u2014 police said Friday (Reuters)"),
    (20, "Chess: Game 9 draw (Fri) \u2014 Sindarov leads Gukesh 5.5\u20133.5 "
         "(Chess.com)"),
    (21, "Boat sinks off Tunisia (Fri) \u2014 23 dead incl. 4 children "
         "(Reuters)"),
    (22, "NNPC signs refinery deal (Fri) \u2014 Warri + Port Harcourt revival "
         "(NNPC)"),
    (23, "King Charles unveils 10 AI principles (Fri) \u2014 Dumfries House "
         "(Reuters)"),
    (24, "Beirut clashes (Fri) \u2014 grenade attack hurts 8 soldiers "
         "(Al Jazeera)"),
    (25, "World Soil Day \u2014 UN marks soil health, Dec 5 (UN)"),
    (26, "Hong Kong court sentences 3 relatives to life over Abby Choi "
         "murder (Court)"),
    (27, "Markets (Fri): S&P 500 \u22121.47% to 7,297; Nikkei \u22122.7% "
         "(Reuters)"),
]

STRIP = [
    ("1,146,474", "VOTERS, GAMBIA", "2"),
    ("$41,541", "BITCOIN LOW", "9"),
    ("26", "KILLED, FUJIAN TUNNEL", "12"),
    ("64", "KILLED, PAPUA UNREST", "19"),
    ("6,750", "DOHA FORUM DELEGATES", "4"),
    ("3RD", "NIGHT, RIYADH MISSILE", "3"),
]

DATECHECK = ("DATE CHECK \u2014 NOT 5 DEC: Bolton sentenced (4 Dec) \u00b7 Sarov blast, "
             "5 dead (3 Dec) \u00b7 US payrolls \u22126,000 (4 Dec) \u00b7 Gaza tent floods "
             "(2 Dec) \u00b7 Epstein bill (2 Dec) \u00b7 El Ni\u00f1o record (3 Dec) \u00b7 "
             "Buffett / Caine die (1 Dec) \u00b7 Estonia border closes (30 Nov) \u00b7 "
             "Senegal boat, 100+ dead (2 Dec) \u00b7 Bolivia diesel strike (since 30 Nov) "
             "\u00b7 Stavropol plant strike (26\u201328 Nov) \u00b7 Kyiv mall strike (3 Dec).")

TIMELINE = ("04:39 Riyadh intercept \u00b7 05:21 Europe statement \u00b7 05:33 Waltz "
           "named \u00b7 08:00 Gambia polls open \u00b7 10:40 BTC $44,468 \u00b7 12:30 "
           "Chelsea\u2013Liverpool \u00b7 14:00 F1 qualifying \u00b7 17:00 Gambia polls "
           "close \u00b7 19:00 Fort Hood execution (scheduled)")

DIARY = ("DIARY \u2014 SCHEDULED TODAY, NOT YET NEWS: Fort Hood execution 19:00 UTC "
         "\u00b7 F1 Abu Dhabi qualifying 14:00 GMT \u00b7 Chelsea v Liverpool 12:30 GMT "
         "\u00b7 Gambia results due Sunday")

REGIONS = ("Africa 3 \u00b7 Asia 11 \u00b7 Europe 5 \u00b7 N America 6 \u00b7 "
           "S America 1 \u00b7 Oceania 1")

SOURCES = ("Sources: Reuters \u00b7 AP \u00b7 AFP \u00b7 CNN \u00b7 Al Jazeera \u00b7 Kyiv "
           "Independent \u00b7 Ukrenergo \u00b7 CENTCOM \u00b7 European Council \u00b7 SEC "
           "\u00b7 NNPC \u00b7 QNA \u00b7 Finnhub \u00b7 Chess.com \u00b7 F1 \u00b7 "
           "Premier League")

LEGEND = ("CONFIRMED = verified by source \u00b7 OFFICIAL = govt/company statement "
          "\u00b7 REPORTED = news report, not yet confirmed \u00b7 CLAIM = alleged, "
          "unconfirmed")


# ---------------------------------------------------------------- helpers
def wrap(text, font, max_w):
    """Greedy word wrap to a pixel width; returns a list of lines.
    NOTE: font lengths are in 2x supersampled pixels, max_w is 1024-scale."""
    words = text.split()
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if font.getlength(trial) <= max_w * SS or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def fit_lines(text, font, max_w, max_lines):
    """Wrap to at most `max_lines` lines; truncate the last with an ellipsis."""
    lines = wrap(text, font, max_w)
    if len(lines) <= max_lines:
        return lines
    out = lines[:max_lines]
    while out and font.getlength(out[-1] + "\u2026") > max_w * SS:
        if " " in out[-1]:
            out[-1] = out[-1].rsplit(" ", 1)[0]
        elif len(out[-1]) > 1:
            out[-1] = out[-1][:-1]
        else:
            break
    out[-1] = out[-1] + "\u2026"
    return out


def rrect(d, box, radius, **kw):
    d.rounded_rectangle([sc(box[0]), sc(box[1]), sc(box[2]), sc(box[3])],
                        radius=sc(radius), **kw)


def draw_pill(d, x_right, y, text, color):
    """Right-aligned pill; returns its 1024-scale bbox (x0, y0, x1, y1)."""
    f = F(SANS_B, 9)
    tw = f.getlength(text)
    pad_x, pad_y = 7, 3
    w = tw / SS + 2 * pad_x
    h = 9 + 2 * pad_y
    x0 = x_right - w
    rrect(d, (x0, y, x_right, y + h), 7, fill=color)
    d.text((sc(x0 + pad_x), sc(y + pad_y)), text, font=f, fill=WHITE)
    return (x0, y, x_right, y + h)


def draw_chip(d, x, y, text, size, dark_bg=True):
    """Keyword chip inside a scene; returns its 1024-scale bbox."""
    f = F(SANS_B, size)
    tw = f.getlength(text)
    pad_x, pad_y = 10, 6
    w = tw / SS + 2 * pad_x
    h = size + 2 * pad_y
    bg, fg = (NAVY, CREAM) if dark_bg else (CREAM, NAVY)
    rrect(d, (x, y, x + w, y + h), 6, fill=bg)
    d.text((sc(x + pad_x), sc(y + pad_y)), text, font=f, fill=fg)
    return (x, y, x + w, y + h)


def vgrad(d, box, top, bottom):
    """Vertical gradient inside a 1024-scale box (flat steps, deterministic)."""
    x0, y0, x1, y1 = box
    h = max(1, int(round((y1 - y0) * SS)))
    for i in range(h):
        t = i / max(1, h - 1)
        c = tuple(int(round(top[c] + (bottom[c] - top[c]) * t)) for c in range(3))
        d.line([(sc(x0), sc(y0) + i), (sc(x1), sc(y0) + i)], fill=c)


# ---------------------------------------------------------------- scenes
def _pt(box, fx, fy):
    x0, y0, x1, y1 = box
    return (sc(x0 + fx * (x1 - x0)), sc(y0 + fy * (y1 - y0)))


def _poly(d, box, pts, **kw):
    d.polygon([_pt(box, fx, fy) for fx, fy in pts], **kw)


def _rect(d, box, **kw):
    d.rectangle([sc(box[0]), sc(box[1]), sc(box[2]), sc(box[3])], **kw)


def _line(d, box, p1, p2, **kw):
    d.line([_pt(box, *p1), _pt(box, *p2)], **kw)


def scene_f16(d, box):
    vgrad(d, box, (96, 130, 170), (198, 212, 228))
    x0, y0, x1, y1 = box
    _rect(d, (x0, y1 - (y1 - y0) * 0.30, x1, y1), fill=(38, 74, 110))
    d.ellipse([sc(x1 - 56), sc(y0 + 10), sc(x1 - 22), sc(y0 + 44)],
              fill=(247, 231, 180))
    # jet silhouette (top view, nose left)
    _poly(d, box, [(0.10, 0.42), (0.30, 0.38), (0.55, 0.30), (0.72, 0.40),
                   (0.60, 0.44), (0.58, 0.52), (0.72, 0.56), (0.55, 0.58),
                   (0.30, 0.52), (0.12, 0.50)], fill=NAVY)
    _line(d, box, (0.72, 0.40), (0.86, 0.34), fill=WHITE, width=sc(2))
    _line(d, box, (0.72, 0.56), (0.86, 0.62), fill=WHITE, width=sc(2))
    # drone boat below, with wake
    _poly(d, box, [(0.42, 0.80), (0.62, 0.80), (0.58, 0.88), (0.46, 0.88)],
          fill=(230, 230, 225))
    _line(d, box, (0.52, 0.80), (0.52, 0.70), fill=(230, 230, 225), width=sc(3))
    _line(d, box, (0.38, 0.90), (0.66, 0.90), fill=WHITE, width=sc(2))
    _line(d, box, (0.42, 0.94), (0.62, 0.94), fill=WHITE, width=sc(2))


def scene_gambia(d, box):
    vgrad(d, box, (240, 220, 180), (214, 178, 120))
    x0, y0, x1, y1 = box
    # Gambian flag band across the top
    _rect(d, (x0, y0, x1, y0 + 14), fill=(206, 17, 38))
    _rect(d, (x0, y0 + 14, x1, y0 + 20), fill=WHITE)
    _rect(d, (x0, y0 + 20, x1, y0 + 34), fill=(12, 37, 122))
    _rect(d, (x0, y0 + 34, x1, y0 + 40), fill=WHITE)
    _rect(d, (x0, y0 + 40, x1, y0 + 54), fill=(28, 119, 44))
    # ballot drum (cylinder) + marble ball dropping in
    _poly(d, box, [(0.30, 0.55), (0.70, 0.55), (0.66, 0.95), (0.34, 0.95)],
          fill=(120, 72, 40))
    d.ellipse([_pt(box, 0.30, 0.50)[0], _pt(box, 0.30, 0.50)[1],
               _pt(box, 0.70, 0.60)[0], _pt(box, 0.70, 0.60)[1]],
              fill=(150, 95, 55))
    d.ellipse([_pt(box, 0.47, 0.30)[0], _pt(box, 0.47, 0.30)[1],
               _pt(box, 0.55, 0.40)[0], _pt(box, 0.55, 0.40)[1]],
              fill=WHITE)
    _line(d, box, (0.20, 0.95), (0.80, 0.95), fill=(90, 55, 30), width=sc(3))


def scene_riyadh(d, box):
    vgrad(d, box, (10, 18, 38), (30, 48, 80))
    x0, y0, x1, y1 = box
    for sx, sy in [(0.12, 0.12), (0.30, 0.08), (0.55, 0.15), (0.75, 0.07),
                   (0.88, 0.14), (0.45, 0.05), (0.65, 0.20)]:
        d.ellipse([sc(x0 + sx * (x1 - x0) - 2), sc(y0 + sy * (y1 - y0) - 2),
                   sc(x0 + sx * (x1 - x0) + 2), sc(y0 + sy * (y1 - y0) + 2)],
                  fill=WHITE)
    # skyline
    for fx, fw, fh in [(0.02, 0.10, 0.42), (0.14, 0.08, 0.55), (0.24, 0.12, 0.38),
                       (0.38, 0.09, 0.60), (0.49, 0.11, 0.45), (0.62, 0.08, 0.52),
                       (0.72, 0.12, 0.40), (0.86, 0.12, 0.48)]:
        _rect(d, (x0 + fx * (x1 - x0), y1 - fh * (y1 - y0),
                  x0 + (fx + fw) * (x1 - x0), y1), fill=(8, 14, 30))
    # missile arc + intercept burst
    pts = []
    for i in range(21):
        t = i / 20.0
        pts.append(_pt(box, 0.08 + 0.55 * t, 0.85 - 0.75 * t + 0.45 * t * t))
    d.line(pts, fill=GOLD, width=sc(3))
    cx, cy = _pt(box, 0.63, 0.28)
    for ang in range(0, 360, 45):
        import math
        r = sc(14)
        d.line([cx, cy, cx + int(r * math.cos(math.radians(ang))),
                cy + int(r * math.sin(math.radians(ang)))],
               fill=(255, 170, 60), width=sc(3))
    d.ellipse([cx - sc(6), cy - sc(6), cx + sc(6), cy + sc(6)],
              fill=(255, 210, 120))


def scene_doha(d, box):
    vgrad(d, box, (170, 195, 220), (228, 232, 236))
    x0, y0, x1, y1 = box
    for fx, fw, fh in [(0.04, 0.09, 0.50), (0.15, 0.07, 0.62), (0.24, 0.10, 0.44),
                       (0.36, 0.08, 0.58), (0.46, 0.12, 0.40), (0.60, 0.09, 0.55),
                       (0.71, 0.11, 0.46), (0.84, 0.12, 0.52)]:
        _rect(d, (x0 + fx * (x1 - x0), y1 - fh * (y1 - y0),
                  x0 + (fx + fw) * (x1 - x0), y1), fill=(70, 95, 125))
    # forum dome
    d.pieslice([sc(x0 + 0.38 * (x1 - x0)), sc(y1 - 0.42 * (y1 - y0)),
                sc(x0 + 0.62 * (x1 - x0)), sc(y1 - 0.10 * (y1 - y0))],
               180, 360, fill=(150, 60, 60))
    _rect(d, (x0 + 0.30 * (x1 - x0), y1 - 0.12 * (y1 - y0),
              x0 + 0.70 * (x1 - x0), y1), fill=(120, 45, 45))
    _line(d, box, (0.05, 0.92), (0.95, 0.92), fill=NAVY, width=sc(2))


def scene_kyiv(d, box):
    vgrad(d, box, (12, 20, 40), (52, 66, 96))
    x0, y0, x1, y1 = box
    for fx, fw, fh in [(0.02, 0.12, 0.45), (0.16, 0.09, 0.60), (0.27, 0.11, 0.40),
                       (0.40, 0.10, 0.55), (0.52, 0.12, 0.42), (0.66, 0.09, 0.58),
                       (0.77, 0.11, 0.44), (0.90, 0.09, 0.50)]:
        _rect(d, (x0 + fx * (x1 - x0), y1 - fh * (y1 - y0),
                  x0 + (fx + fw) * (x1 - x0), y1), fill=(6, 10, 24))
    for bx, by, r in [(0.30, 0.30, 16), (0.68, 0.22, 20), (0.52, 0.42, 12)]:
        cx, cy = _pt(box, bx, by)
        d.ellipse([cx - sc(r), cy - sc(r), cx + sc(r), cy + sc(r)],
                  fill=(255, 160, 40))
        d.ellipse([cx - sc(r // 2), cy - sc(r // 2), cx + sc(r // 2),
                   cy + sc(r // 2)], fill=(255, 220, 130))
    _line(d, box, (0.05, 0.88), (0.95, 0.88), fill=(20, 26, 44), width=sc(2))


def scene_power(d, box):
    vgrad(d, box, (16, 22, 36), (30, 38, 58))
    x0, y0, x1, y1 = box
    for fx, fw, fh in [(0.03, 0.12, 0.55), (0.17, 0.10, 0.70), (0.29, 0.13, 0.48),
                       (0.44, 0.10, 0.62), (0.56, 0.12, 0.50), (0.70, 0.10, 0.66),
                       (0.82, 0.13, 0.52)]:
        _rect(d, (x0 + fx * (x1 - x0), y1 - fh * (y1 - y0),
                  x0 + (fx + fw) * (x1 - x0), y1), fill=(5, 8, 18))
    # one lit window, the rest dark
    _rect(d, (x0 + 0.20 * (x1 - x0), y1 - 0.55 * (y1 - y0),
              x0 + 0.24 * (x1 - x0), y1 - 0.47 * (y1 - y0)), fill=GOLD)
    # pylon + sagging lines
    _poly(d, box, [(0.86, 0.95), (0.90, 0.35), (0.94, 0.95)], fill=(5, 8, 18))
    _line(d, box, (0.90, 0.40), (0.55, 0.55), fill=GREY, width=sc(2))
    _line(d, box, (0.90, 0.40), (0.05, 0.55), fill=GREY, width=sc(2))


def scene_mine(d, box):
    vgrad(d, box, (196, 170, 130), (150, 118, 82))
    x0, y0, x1, y1 = box
    _poly(d, box, [(0.00, 0.95), (0.25, 0.30), (0.45, 0.95)], fill=(120, 88, 58))
    _poly(d, box, [(0.40, 0.95), (0.68, 0.20), (0.95, 0.95)], fill=(100, 72, 46))
    # mine entrance (dark arch)
    d.pieslice([sc(x0 + 0.38 * (x1 - x0)), sc(y1 - 0.55 * (y1 - y0)),
                sc(x0 + 0.58 * (x1 - x0)), sc(y1 - 0.05 * (y1 - y0))],
               180, 360, fill=(20, 14, 10))
    _rect(d, (x0 + 0.38 * (x1 - x0), y1 - 0.30 * (y1 - y0),
              x0 + 0.58 * (x1 - x0), y1 - 0.05 * (y1 - y0)), fill=(20, 14, 10))
    # truck
    _rect(d, (x0 + 0.62 * (x1 - x0), y1 - 0.28 * (y1 - y0),
              x0 + 0.82 * (x1 - x0), y1 - 0.12 * (y1 - y0)), fill=(200, 60, 40))
    d.ellipse([sc(x0 + 0.65 * (x1 - x0)), sc(y1 - 0.12 * (y1 - y0)),
               sc(x0 + 0.70 * (x1 - x0)), sc(y1 - 0.02 * (y1 - y0))], fill=INK)
    d.ellipse([sc(x0 + 0.75 * (x1 - x0)), sc(y1 - 0.12 * (y1 - y0)),
               sc(x0 + 0.80 * (x1 - x0)), sc(y1 - 0.02 * (y1 - y0))], fill=INK)


def scene_spicejet(d, box):
    vgrad(d, box, (176, 200, 224), (226, 232, 238))
    x0, y0, x1, y1 = box
    _rect(d, (x0, y1 - 0.22 * (y1 - y0), x1, y1), fill=(90, 95, 100))
    _line(d, box, (0.05, 0.86), (0.95, 0.86), fill=WHITE, width=sc(2))
    # parked plane, side view, red tail
    _poly(d, box, [(0.12, 0.62), (0.78, 0.62), (0.88, 0.70), (0.78, 0.74),
                   (0.16, 0.74)], fill=(235, 235, 235))
    _poly(d, box, [(0.14, 0.62), (0.20, 0.42), (0.26, 0.62)], fill=RED)
    _rect(d, (x0 + 0.30 * (x1 - x0), y1 - 0.40 * (y1 - y0),
              x0 + 0.70 * (x1 - x0), y1 - 0.34 * (y1 - y0)), fill=NAVY)
    d.ellipse([sc(x0 + 0.30 * (x1 - x0)), sc(y1 - 0.10 * (y1 - y0)),
               sc(x0 + 0.35 * (x1 - x0)), sc(y1 - 0.02 * (y1 - y0))], fill=INK)
    d.ellipse([sc(x0 + 0.62 * (x1 - x0)), sc(y1 - 0.10 * (y1 - y0)),
               sc(x0 + 0.67 * (x1 - x0)), sc(y1 - 0.02 * (y1 - y0))], fill=INK)


def scene_bitcoin(d, box):
    vgrad(d, box, (24, 34, 58), (52, 66, 100))
    x0, y0, x1, y1 = box
    cx, cy = _pt(box, 0.50, 0.48)
    r = sc(min(x1 - x0, y1 - y0) * 0.34)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(247, 147, 26))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(180, 100, 10),
              width=sc(3))
    f = F(SANS_B, 30)
    t = "B"
    d.text((cx - f.getlength(t) / 2, cy - sc(21)), t, font=f, fill=WHITE)
    d.line([(cx - sc(4), cy - sc(26)), (cx - sc(4), cy + sc(26))],
           fill=WHITE, width=sc(3))
    d.line([(cx + sc(6), cy - sc(26)), (cx + sc(6), cy + sc(26))],
           fill=WHITE, width=sc(3))
    # falling chart line
    pts = [_pt(box, 0.06 + 0.12 * i, 0.18 + 0.10 * i) for i in range(8)]
    d.line(pts, fill=RED, width=sc(4))
    _poly(d, box, [(0.88, 0.82), (0.94, 0.82), (0.91, 0.90)], fill=RED)


def scene_cuba(d, box):
    vgrad(d, box, (150, 180, 210), (222, 228, 234))
    x0, y0, x1, y1 = box
    # Havana skyline with domed Capitolio
    for fx, fw, fh in [(0.02, 0.10, 0.34), (0.14, 0.09, 0.44), (0.25, 0.12, 0.38),
                       (0.40, 0.10, 0.48), (0.52, 0.11, 0.40), (0.65, 0.09, 0.46),
                       (0.76, 0.11, 0.42), (0.89, 0.10, 0.36)]:
        _rect(d, (x0 + fx * (x1 - x0), y1 - fh * (y1 - y0),
                  x0 + (fx + fw) * (x1 - x0), y1), fill=(96, 110, 128))
    d.pieslice([sc(x0 + 0.42 * (x1 - x0)), sc(y1 - 0.62 * (y1 - y0)),
                sc(x0 + 0.56 * (x1 - x0)), sc(y1 - 0.34 * (y1 - y0))],
               180, 360, fill=(96, 110, 128))
    # small plane + falling leaflets
    _poly(d, box, [(0.55, 0.18), (0.82, 0.14), (0.86, 0.20), (0.60, 0.24)],
          fill=WHITE)
    _poly(d, box, [(0.62, 0.18), (0.66, 0.08), (0.70, 0.18)], fill=WHITE)
    for lx, ly in [(0.60, 0.34), (0.68, 0.42), (0.76, 0.34), (0.70, 0.52),
                   (0.62, 0.60)]:
        _rect(d, (x0 + lx * (x1 - x0), y0 + ly * (y1 - y0),
                  x0 + (lx + 0.03) * (x1 - x0), y0 + (ly + 0.05) * (y1 - y0)),
              fill=WHITE)


def scene_tunnel(d, box):
    vgrad(d, box, (40, 40, 44), (24, 24, 28))
    x0, y0, x1, y1 = box
    # tunnel mouth (arch) with fire glow inside
    d.pieslice([sc(x0 + 0.22 * (x1 - x0)), sc(y0 + 0.08 * (y1 - y0)),
                sc(x0 + 0.78 * (x1 - x0)), sc(y1 - 0.02 * (y1 - y0))],
               180, 360, fill=(8, 8, 10))
    d.ellipse([sc(x0 + 0.38 * (x1 - x0)), sc(y1 - 0.62 * (y1 - y0)),
               sc(x0 + 0.62 * (x1 - x0)), sc(y1 - 0.18 * (y1 - y0))],
              fill=(255, 140, 30))
    d.ellipse([sc(x0 + 0.43 * (x1 - x0)), sc(y1 - 0.52 * (y1 - y0)),
               sc(x0 + 0.57 * (x1 - x0)), sc(y1 - 0.28 * (y1 - y0))],
              fill=(255, 210, 110))
    # road + lane dashes
    _rect(d, (x0, y1 - 0.16 * (y1 - y0), x1, y1), fill=(60, 60, 64))
    for i in range(5):
        _rect(d, (x0 + (0.06 + 0.19 * i) * (x1 - x0), y1 - 0.09 * (y1 - y0),
                  x0 + (0.13 + 0.19 * i) * (x1 - x0), y1 - 0.07 * (y1 - y0)),
              fill=(240, 200, 60))


def scene_delhi(d, box):
    vgrad(d, box, (206, 190, 160), (232, 222, 200))
    x0, y0, x1, y1 = box
    # India Gate arch
    _rect(d, (x0 + 0.40 * (x1 - x0), y1 - 0.62 * (y1 - y0),
              x0 + 0.60 * (x1 - x0), y1 - 0.06 * (y1 - y0)), fill=(150, 110, 70))
    d.pieslice([sc(x0 + 0.40 * (x1 - x0)), sc(y1 - 0.78 * (y1 - y0)),
                sc(x0 + 0.60 * (x1 - x0)), sc(y1 - 0.42 * (y1 - y0))],
               180, 360, fill=(150, 110, 70))
    _rect(d, (x0 + 0.46 * (x1 - x0), y1 - 0.52 * (y1 - y0),
              x0 + 0.54 * (x1 - x0), y1 - 0.06 * (y1 - y0)), fill=(60, 40, 24))
    # Russia flag (left) + India flag (right)
    for fx, bands in [(0.06, [WHITE, (0, 60, 160), RED]),
                      (0.72, [(255, 153, 51), WHITE, (19, 136, 8)])]:
        for j, col in enumerate(bands):
            _rect(d, (x0 + fx * (x1 - x0), y0 + (0.10 + 0.07 * j) * (y1 - y0),
                      x0 + (fx + 0.20) * (x1 - x0),
                      y0 + (0.17 + 0.07 * j) * (y1 - y0)), fill=col)
        _line(d, box, (fx + 0.02, 0.10), (fx + 0.02, 0.55), fill=GREY, width=sc(2))


def scene_nvidia(d, box):
    vgrad(d, box, (18, 26, 20), (40, 52, 42))
    x0, y0, x1, y1 = box
    # GPU die
    _rect(d, (x0 + 0.30 * (x1 - x0), y0 + 0.22 * (y1 - y0),
              x0 + 0.70 * (x1 - x0), y0 + 0.72 * (y1 - y0)), fill=(118, 185, 0))
    _rect(d, (x0 + 0.38 * (x1 - x0), y0 + 0.32 * (y1 - y0),
              x0 + 0.62 * (x1 - x0), y0 + 0.62 * (y1 - y0)), fill=(30, 40, 26))
    for i in range(5):
        fx = 0.32 + 0.09 * i
        _line(d, box, (fx, 0.14), (fx, 0.22), fill=(118, 185, 0), width=sc(2))
        _line(d, box, (fx, 0.72), (fx, 0.80), fill=(118, 185, 0), width=sc(2))
    # falling line
    pts = [_pt(box, 0.06 + 0.10 * i, 0.30 + 0.08 * i) for i in range(6)]
    d.line(pts, fill=RED, width=sc(4))
    _poly(d, box, [(0.60, 0.74), (0.66, 0.74), (0.63, 0.82)], fill=RED)


SCENES = {"f16": scene_f16, "gambia": scene_gambia, "riyadh": scene_riyadh,
          "doha": scene_doha, "kyiv": scene_kyiv, "power": scene_power,
          "mine": scene_mine, "spicejet": scene_spicejet,
          "bitcoin": scene_bitcoin, "cuba": scene_cuba, "tunnel": scene_tunnel,
          "delhi": scene_delhi, "nvidia": scene_nvidia}


# ---------------------------------------------------------------- map
CONTINENTS = {
    "NORTH AMERICA": [(-168, 66), (-140, 70), (-120, 72), (-95, 80), (-75, 73),
                      (-60, 62), (-55, 47), (-70, 42), (-80, 32), (-85, 29),
                      (-97, 26), (-105, 20), (-95, 16), (-83, 9), (-90, 14),
                      (-105, 20), (-117, 33), (-125, 40), (-140, 60)],
    "SOUTH AMERICA": [(-80, 10), (-70, 12), (-60, 8), (-50, 5), (-35, -6),
                      (-40, -20), (-50, -30), (-60, -38), (-70, -50),
                      (-73, -40), (-80, -20), (-80, -5)],
    "AFRICA": [(-17, 15), (-10, 30), (0, 35), (10, 37), (20, 32), (32, 31),
               (35, 28), (40, 15), (48, 11), (51, 12), (44, 0), (40, -10),
               (35, -20), (30, -30), (20, -35), (15, -27), (12, -18),
               (9, -2), (9, 4), (-8, 5)],
    "EUROPE": [(-10, 36), (-9, 43), (-2, 48), (0, 50), (5, 53), (8, 57),
               (10, 59), (18, 56), (21, 55), (24, 58), (28, 60), (30, 62),
               (25, 65), (20, 70), (15, 68), (10, 64), (5, 60), (-5, 58),
               (-10, 53), (-10, 43)],
    "ASIA": [(30, 62), (40, 68), (60, 70), (80, 73), (100, 76), (120, 73),
             (140, 72), (160, 70), (178, 66), (170, 60), (162, 56), (158, 52),
             (142, 50), (140, 40), (130, 35), (127, 38), (122, 32), (120, 28),
             (110, 20), (105, 10), (100, 8), (95, 15), (90, 22), (85, 20),
             (80, 15), (77, 8), (72, 20), (66, 25), (60, 25), (55, 26),
             (50, 29), (48, 30), (44, 29), (40, 32), (36, 36), (30, 36),
             (28, 40), (25, 42), (23, 40), (25, 45), (28, 48), (30, 55)],
    "OCEANIA": [(113, -22), (114, -30), (120, -34), (130, -32), (140, -38),
                (150, -37), (153, -32), (146, -19), (142, -11), (136, -12),
                (132, -11), (126, -14), (122, -17), (118, -20)],
}
CONT_LABELS = {"NORTH AMERICA": (-150, 45), "SOUTH AMERICA": (-85, -35),
               "AFRICA": (-30, -25), "EUROPE": (-20, 60), "ASIA": (155, 68),
               "OCEANIA": (160, -45)}

# (lon, lat, dx, dy) -- dx/dy are 1024-scale nudges so close pins do not collide
PINS = {1: (56.5, 26.5, 0, 0), 2: (-16.5, 13.4, 0, 0), 3: (46.7, 24.7, -10, -10),
        4: (51.5, 25.3, 12, 8), 5: (30.5, 50.4, 4, -6), 6: (30.5, 50.4, -14, 10),
        7: (62.0, 29.0, 16, -8), 8: (77.2, 28.6, -10, 10), 9: (-74.0, 40.7, 8, -8),
        10: (-82.4, 23.1, 0, 0), 11: (118.0, 26.0, 8, -6), 12: (77.2, 28.6, 12, 12),
        13: (-121.0, 37.4, 0, 0)}
DOTS = {14: (4.35, 50.85, -6, -8), 15: (116.4, 39.9, 0, 0), 16: (-77.0, 38.9, -6, 10),
        17: (12.5, 41.9, 8, 8), 18: (-69.7, 9.0, 0, 0), 19: (139.0, -4.0, 0, 0),
        20: (69.2, 41.3, -16, -12), 21: (11.0, 35.5, -12, 10), 22: (3.4, 6.5, 0, 0),
        23: (-0.1, 51.5, -8, -6), 24: (35.5, 33.9, 10, 12), 25: (-74.0, 40.7, 12, 8),
        26: (114.2, 22.3, -10, 10), 27: (139.7, 35.7, 0, 0)}


def draw_map(d, x0, y0, x1, y1):
    mx, my, mw, mh = x0, y0 + 16, x1 - x0, y1 - y0 - 16

    def proj(lon, lat):
        return (mx + (lon + 180.0) / 360.0 * mw,
                my + (90.0 - lat) / 180.0 * mh)

    for name, pts in CONTINENTS.items():
        d.polygon([tuple(sc(v) for v in proj(lon, lat)) for lon, lat in pts],
                  fill=MAPNAVY)
    f = F(SANS_B, 8)
    for name, (lon, lat) in CONT_LABELS.items():
        px, py = proj(lon, lat)
        d.text((sc(px - f.getlength(name) / SS / 2), sc(py - 4)), name,
               font=f, fill=GREY)
    fp = F(SANS_B, 9)
    for num, (lon, lat, dx, dy) in PINS.items():
        px, py = proj(lon, lat)
        px, py = px + dx, py + dy
        d.ellipse([sc(px - 7), sc(py - 7), sc(px + 7), sc(py + 7)], fill=RED)
        t = str(num)
        d.text((sc(px - fp.getlength(t) / SS / 2), sc(py - 6)), t, font=fp,
               fill=WHITE)
    fd = F(SANS_B, 7.5)
    for num, (lon, lat, dx, dy) in DOTS.items():
        px, py = proj(lon, lat)
        px, py = px + dx, py + dy
        d.ellipse([sc(px - 5), sc(py - 5), sc(px + 5), sc(py + 5)],
                  fill=NAVY)
        t = str(num)
        d.text((sc(px - fd.getlength(t) / SS / 2), sc(py - 5)), t, font=fd,
               fill=WHITE)


# ---------------------------------------------------------------- layout
def draw_header(d):
    _rect(d, (0, 0, W, 118), fill=NAVY)
    d.line([(0, sc(118)), (sc(W), sc(118))], fill=GOLD, width=sc(3))
    f_mast = F(SERIF_B, 54)
    t = "THE WORLD IN ONE DAY"
    d.text((sc((W - f_mast.getlength(t) / SS) / 2), sc(8)), t, font=f_mast,
           fill=WHITE)
    f_small = F(SANS_B, 13)
    t2 = "27 STORIES \u00b7 13 SCENES"
    d.text((sc(W - 10 - f_small.getlength(t2) / SS), sc(12)), t2,
           font=f_small, fill=GOLD)
    f_date = F(SERIF_B, 26)
    t3 = "SATURDAY 5 DECEMBER 2026"
    d.text((sc((W - f_date.getlength(t3) / SS) / 2), sc(66)), t3, font=f_date,
           fill=GOLD)
    f_trio = F(SANS, 15)
    t4 = "F-16 down near Hormuz \u00b7 Gambia votes \u00b7 Riyadh missile, 3rd night"
    d.text((sc((W - f_trio.getlength(t4) / SS) / 2), sc(96)), t4, font=f_trio,
           fill=WHITE)


def draw_strip(d):
    y0, y1 = 118, 158
    d.line([(0, sc(y0)), (sc(W), sc(y0))], fill=GOLD, width=sc(2))
    d.line([(0, sc(y1)), (sc(W), sc(y1))], fill=GOLD, width=sc(2))
    cw = (W - 16) / 6.0
    f_num = F(SANS_B, 24)
    f_lab = F(SANS, 10)
    f_sup = F(SANS_B, 11)
    for i, (num, lab, sup) in enumerate(STRIP):
        cx = 8 + cw * i + cw / 2
        d.text((sc(cx - f_num.getlength(num) / SS / 2), sc(122)), num,
               font=f_num, fill=NAVY)
        lw = f_lab.getlength(lab) / SS + f_sup.getlength(sup) / SS + 2
        lx = cx - lw / 2
        d.text((sc(lx), sc(147)), lab, font=f_lab, fill=GREY)
        d.text((sc(lx + f_lab.getlength(lab) / SS + 2), sc(144)), sup,
               font=f_sup, fill=RED)
        if i:
            d.line([(sc(8 + cw * i), sc(y0 + 5)), (sc(8 + cw * i), sc(y1 - 5))],
                   fill=GOLD, width=sc(1))


def draw_hero(d, h, x, y0=158, w=330, hgt=320):
    y1 = y0 + hgt
    scene_h = 172
    SCENES[h["scene"]](d, (x, y0, x + w, y0 + scene_h))
    # badge, top-left of the scene
    fb = F(SANS_B, 11)
    bw = fb.getlength(h["badge"]) / SS + 16
    rrect(d, (x + 8, y0 + 8, x + 8 + bw, y0 + 8 + 19), 4, fill=RED)
    d.text((sc(x + 16), sc(y0 + 11)), h["badge"], font=fb, fill=WHITE)
    # chip, bottom-left inside the scene
    draw_chip(d, x + 10, y0 + scene_h - 10 - 40, h["chip"], 28)
    y = y0 + scene_h + 6
    f_head = F(SERIF_B, 21)
    for ln in fit_lines(h["headline"], f_head, w, 2):
        d.text((sc(x), sc(y)), ln, font=f_head, fill=INK)
        y += 24
    y += 4
    f_body = F(SANS, 11)
    for ln in fit_lines(h["body"], f_body, w, 3):
        d.text((sc(x), sc(y)), ln, font=f_body, fill=INK)
        y += 13
    y += 4
    f_why = F(SERIF_I, 11)
    for ln in fit_lines("WHY IT MATTERS: " + h["why"], f_why, w, 2):
        d.text((sc(x), sc(y)), ln, font=f_why, fill=GREY)
        y += 12
    # dedicated bottom row: rule, source left, pill right
    d.line([(sc(x), sc(y1 - 17)), (sc(x + w), sc(y1 - 17))], fill=GOLD,
           width=sc(1))
    fs = F(SANS, 9)
    d.text((sc(x), sc(y1 - 13)), h["source"], font=fs, fill=GREY)
    draw_pill(d, x + w, y1 - 15, h["pill"], PILLS[h["pill"]])


def draw_card(d, c, x, y0, w=194, hgt=132):
    SCENES[c["scene"]](d, (x, y0, x + w, y0 + 56))
    # number disc, top-left of the scene
    d.ellipse([sc(x + 5), sc(y0 + 5), sc(x + 27), sc(y0 + 27)], fill=GOLD)
    fn = F(SANS_B, 12)
    t = str(c["num"])
    d.text((sc(x + 16 - fn.getlength(t) / SS / 2), sc(y0 + 8)), t, font=fn,
           fill=NAVY)
    # chip, bottom-left inside the scene
    draw_chip(d, x + 6, y0 + 56 - 6 - 26, c["chip"], 15)
    y = y0 + 60
    f_head = F(SANS_B, 13)
    for ln in fit_lines(c["headline"], f_head, w, 2):
        d.text((sc(x), sc(y)), ln, font=f_head, fill=INK)
        y += 14
    y += 2
    f_body = F(SANS, 9.5)
    for ln in fit_lines(c["body"], f_body, w, 2):
        d.text((sc(x), sc(y)), ln, font=f_body, fill=INK)
        y += 11
    # dedicated bottom row: rule, source left, pill right (body never enters)
    d.line([(sc(x), sc(y0 + hgt - 18)), (sc(x + w), sc(y0 + hgt - 18))],
           fill=GOLD, width=sc(1))
    fs = F(SANS, 9)
    d.text((sc(x), sc(y0 + hgt - 14)), c["source"], font=fs, fill=GREY)
    draw_pill(d, x + w, y0 + hgt - 16, c["pill"], PILLS[c["pill"]])


def draw_map_index(d):
    f_t = F(SANS_B, 11)
    d.text((sc(8), sc(760)), "WHERE IT HAPPENED", font=f_t, fill=NAVY)
    draw_map(d, 8, 758, 438, 928)
    d.text((sc(446), sc(760)), "ALSO ON SATURDAY 5 DECEMBER", font=f_t,
           fill=NAVY)
    cols = [446, 732]
    f_n = F(SANS_B, 9)
    f_i = F(SANS, 9)
    for i, (num, text) in enumerate(INDEX):
        col = i % 2
        row = i // 2
        x = cols[col]
        y = 778 + row * 21
        d.text((sc(x), sc(y)), str(num), font=f_n, fill=GOLD)
        tx = x + 20
        for j, ln in enumerate(fit_lines(text, f_i, 278 - 20, 2)):
            d.text((sc(tx), sc(y + j * 10)), ln, font=f_i, fill=INK)


def draw_footer(d):
    f_dc = F(SANS, 9.5)
    f_dcb = F(SANS_B, 9.5)
    y = 930
    label = "DATE CHECK \u2014 "
    for j, ln in enumerate(fit_lines(DATECHECK, f_dc, W - 16, 2)):
        if j == 0:
            d.text((sc(8), sc(y)), label, font=f_dcb, fill=RED)
            d.text((sc(8 + f_dcb.getlength(label) / SS), sc(y)),
                   ln[len(label):] if ln.startswith(label) else ln,
                   font=f_dc, fill=INK)
        else:
            d.text((sc(8), sc(y)), ln, font=f_dc, fill=INK)
        y += 11
    f_tl = F(SANS, 8)
    d.text((sc(8), sc(956)), TIMELINE, font=f_tl, fill=GREY)
    f_di = F(SANS_B, 9)
    d.text((sc(8), sc(970)), DIARY, font=f_di, fill=RED)
    f_rg = F(SANS_B, 10)
    d.text((sc((W - f_rg.getlength(REGIONS) / SS) / 2), sc(984)), REGIONS,
           font=f_rg, fill=NAVY)
    f_sm = F(SANS, 8.5)
    d.text((sc(8), sc(998)), SOURCES, font=f_sm, fill=GREY)
    d.text((sc(8), sc(1010)), LEGEND, font=f_sm, fill=GREY)


# ---------------------------------------------------------------- build
def build():
    img = Image.new("RGB", (sc(W), sc(H)), CREAM)
    d = ImageDraw.Draw(img)
    draw_header(d)
    draw_strip(d)
    for i, h in enumerate(HEROES):
        draw_hero(d, h, 8 + i * 339)
    cols = [8, 210, 412, 614, 816]
    for i, c in enumerate(CARDS):
        draw_card(d, c, cols[i % 5], 478 + (i // 5) * 140)
    draw_map_index(d)
    draw_footer(d)
    small = img.resize((W, H), Image.LANCZOS)
    return small


def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    img = build()
    rgb = img.copy()
    pal = img.convert("P", palette=Image.ADAPTIVE, colors=256)
    path = os.path.join(outdir, "entry.png")
    pal.save(path, optimize=True)
    import hashlib
    data = open(path, "rb").read()
    print(f"wrote {path}: {len(data)} bytes, "
          f"sha256={hashlib.sha256(data).hexdigest()[:16]}, "
          f"unique_colors_rgb={len(rgb.getcolors(maxcolors=1 << 24) or [])}")
    return path


if __name__ == "__main__":
    main()
