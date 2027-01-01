"""
The SUDOSOC identity, in one place.

Three things make a surface look like this system and nothing else:

  glass   dark and frosted, round at every corner, a line of light on its edge
  slash   the red stroke of the mark. Red means on, or chosen, everywhere
  depth   dark blue sits under black, never beside red as a rival accent

FORM is the one measure: corners, gaps, sizes of words, how long a movement
takes. Nothing that draws has a number of its own for these. Every generator
in this directory, the QML of the desktop (skin.js) and our own windows
(sudosoc_skin) take colours and measures from here, so the login screen cannot
drift away from the menus.
"""
import json
from pathlib import Path

DEFAULT = {
    "bg": "#0A0B0D", "surface": "#121417", "surface2": "#1B1E23",
    "border": "#3A3F47", "text": "#E6E2DA", "muted": "#8F939B",
    "accent": "#A3141F", "accent2": "#16305A",
    "success": "#5E9A6B", "warning": "#C08A2E", "error": "#D2333F",
    "link": "#7FA3D8",
}

FORM = {
    "rw": 20, "rc": 14, "rb": 9,                 # corners: window or popup, card, button
    "gap": 8, "pad": 16, "edge": 10,             # between things, inside a card, from the screen's edge
    "tiny": 11, "small": 13, "word": 14, "strong": 17, "title": 22, "large": 28,   # words, in pixels
    "quick": 120, "calm": 220, "slow": 380,      # movements, in milliseconds
    "glass": .74, "pane": .88,                   # how solid: a popup, a whole window
}


def load(path=None):
    """A palette file, with anything it leaves out taken from the default."""
    t = {"id": "sudosoc", "name": "SUDOSOC", "dark": True, "colors": {}}
    if path:
        t.update(json.loads(Path(path).read_text()))
    c = dict(DEFAULT)
    c.update(t["colors"])
    # Two tones nothing has to declare: the slash as a thin line needs to
    # be lighter than the same red as a filled area to read as the same
    # colour, and "deep" is the blue the shadows fall into.
    # "hot" is the slash inside the mark. A red accent brightens towards
    # red; any other towards white, or a green theme would grow red edges.
    r, g, b = rgb(c["accent"])
    red = r > 1.8 * max(g, b)
    c.setdefault("line", mix(c["accent"], "#FF4A55", 0.42) if red
                 else mix(c["accent"], "#FFFFFF" if t["dark"] else "#000000", 0.12))
    c.setdefault("hot", mix(c["accent"], "#FF2A36", 0.5) if red else mix(c["accent"], "#FFFFFF", 0.15))
    c.setdefault("deep", c["accent2"])
    c.setdefault("onhover", "#FFFFFF" if t["dark"] else c["text"])
    # What is chosen in a list: the accent, dark under white words by night, pale
    # under dark words by day, because half of KDE draws the words of a chosen row
    # in their usual colour and dark on deep red cannot be read.
    c.setdefault("sel", mix(c["accent"], c["surface2"], .52 if t["dark"] else .80))
    # The edge of a pane, and what lies under the pointer.
    c.setdefault("rim", mix(c["border"], c["text"], .16 if t["dark"] else .0))
    c.setdefault("near", mix(c["surface2"], c["text"], .09))
    c.setdefault("seltext", "#FFFFFF" if t["dark"] else c["text"])
    t["colors"] = c
    return t


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgbs(h):
    return ",".join(map(str, rgb(h)))


def mix(a, b, t):
    return "#%02X%02X%02X" % tuple(
        round(x + (y - x) * t) for x, y in zip(rgb(a), rgb(b)))


def write(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def cut(x, y, w, h, k, corners="tl br"):
    """A rectangle path with the named corners cut at 45 degrees."""
    s = corners.split()
    a = k if "tl" in s else 0
    b = k if "tr" in s else 0
    c = k if "br" in s else 0
    d = k if "bl" in s else 0
    return (f"M{x+a:g},{y:g} L{x+w-b:g},{y:g} L{x+w:g},{y+b:g} "
            f"L{x+w:g},{y+h-c:g} L{x+w-c:g},{y+h:g} L{x+d:g},{y+h:g} "
            f"L{x:g},{y+h-d:g} L{x:g},{y+a:g} Z")


# ------------------------------------------------------------------ mark
# Traced from the artwork, on its 1440 x 1320 grid.

MARK_W, MARK_H = 1440, 1320
PLATE = ("M717,48 L1013,600 Q915,598 820,635 L724,428 "
         "Q615,640 572,803 Q330,955 58,1272 Z")
LEG = "M1065,705 L1385,1270 L975,1110 Q940,940 888,795 Q985,755 1065,705 Z"
SLASH = ("M1145,622 Q900,635 650,790 Q400,950 140,1232 "
         "Q380,1085 630,1000 Q690,800 1065,678 Z")


def mark_defs(c, p="m"):
    hi, lo = "#F4F4F5", "#6E737C"
    red, dark = c["hot"], mix(c["accent"], "#000000", 0.35)
    return (
        f'<linearGradient id="{p}s" gradientUnits="userSpaceOnUse" x1="560" y1="80" x2="760" y2="1270">'
        f'<stop offset="0" stop-color="{hi}"/><stop offset=".38" stop-color="#B9BDC4"/>'
        f'<stop offset=".62" stop-color="#8D929B"/><stop offset="1" stop-color="{lo}"/></linearGradient>'
        f'<linearGradient id="{p}l" gradientUnits="userSpaceOnUse" x1="980" y1="700" x2="1200" y2="1270">'
        f'<stop offset="0" stop-color="#C3C7CE"/><stop offset="1" stop-color="{lo}"/></linearGradient>'
        f'<linearGradient id="{p}r" gradientUnits="userSpaceOnUse" x1="1145" y1="622" x2="140" y2="1232">'
        f'<stop offset="0" stop-color="{red}"/><stop offset="1" stop-color="{dark}"/></linearGradient>')


def mark(c, p="m"):
    """The mark as an SVG group on its own grid. Call mark_defs first."""
    e = 'stroke-linejoin="miter" stroke-width="7"'
    return (f'<path d="{PLATE}" fill="url(#{p}s)" stroke="#FFFFFF" stroke-opacity=".55" {e}/>'
            f'<path d="{LEG}" fill="url(#{p}l)" stroke="#FFFFFF" stroke-opacity=".45" {e}/>'
            f'<path d="{SLASH}" fill="url(#{p}r)" stroke="{mix(c["hot"], "#FFFFFF", .3)}" stroke-opacity=".6" {e}/>')


def mark_flat(plate, slash):
    """One flat tone and the slash - for sizes where a gradient is mud."""
    return (f'<path d="{PLATE}" fill="{plate}"/><path d="{LEG}" fill="{plate}"/>'
            f'<path d="{SLASH}" fill="{slash}"/>')


def mark_svg(c, size=512, flat=False):
    body = (mark_flat(c["text"], c["line"]) if flat
            else f'<defs>{mark_defs(c)}</defs>{mark(c)}')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
            f'viewBox="0 -60 1440 1440">{body}</svg>\n')


# -------------------------------------------------------------- wordmark
# Letters on a 150-high grid, drawn as 30-wide strokes the way the
# artwork builds them. Each is (advance, path, extra); S and C end on the
# slant that the slash has.

def _o(x, w):
    r = 34
    return (f"M{x+r+15},15 H{x+w-r-15} Q{x+w-15},15 {x+w-15},{r+15} V{135-r} "
            f"Q{x+w-15},135 {x+w-r-15},135 H{x+r+15} Q{x+15},135 {x+15},{135-r} "
            f"V{r+15} Q{x+15},15 {x+r+15},15 Z")


def _s(x):
    # filled outline: ends are slanted, which a stroke cap cannot do
    return (f"M{x+183},0 H{x+42} Q{x},0 {x},42 Q{x},90 {x+42},90 H{x+134} "
            f"Q{x+152},90 {x+152},105 Q{x+152},120 {x+134},120 H{x+16} L{x},150 "
            f"H{x+142} Q{x+184},150 {x+184},106 Q{x+184},60 {x+142},60 H{x+50} "
            f"Q{x+34},60 {x+34},45 Q{x+34},30 {x+50},30 H{x+168} Z")


def wordmark(c, light="#D9DBDF", red=None):
    """SUDOSOC as SVG, 1296 x 150."""
    red = red or c["line"]
    st = 'fill="none" stroke-width="30" stroke-linejoin="miter"'
    out = [f'<path d="{_s(0)}" fill="{light}"/>',
           f'<path d="M228,0 V101 Q228,135 262,135 H319 Q353,135 353,101 V0" {st} stroke="{light}"/>',
           f'<path d="M414,15 H505 Q543,15 543,53 V97 Q543,135 505,135 H414 Z" {st} stroke="{light}"/>',
           f'<path d="{_o(583, 160)}" {st} stroke="{light}"/>',
           f'<path d="{_s(768)}" transform="translate(768 0) scale(.86 1) translate(-768 0)" fill="{red}"/>',
           f'<path d="{_o(947, 160)}" {st} stroke="{red}"/>',
           f'<path d="M1292,15 H1183 Q1149,15 1149,49 V101 Q1149,135 1183,135 H1292" {st} stroke="{red}"/>']
    return "".join(out)


WORD_W, WORD_H = 1292, 150


def lockup_svg(c, w=1292, mark_h=620):
    """Mark above, wordmark, and the two rules either side of ARCH OS."""
    k = mark_h / MARK_H
    mx = (1292 - MARK_W * k) / 2
    y = mark_h + 60
    ls = c["text"]
    H = y + 290
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{w*H/1292:g}" viewBox="0 0 1292 {H:g}">'
            f'<defs>{mark_defs(c)}</defs>'
            f'<g transform="translate({mx:g} 0) scale({k:g})">{mark(c)}</g>'
            f'<g transform="translate(0 {y})">{wordmark(c)}</g>'
            f'<g transform="translate(646 {y+232})" fill="{ls}" font-family="Chakra Petch" font-weight="500">'
            f'<text text-anchor="middle" font-size="62" letter-spacing="26" x="13">ARCH OS</text></g>'
            f'<path d="M20,{y+212} H410" stroke="{ls}" stroke-opacity=".5" stroke-width="3"/>'
            f'<path d="M882,{y+212} H1272" stroke="{ls}" stroke-opacity=".5" stroke-width="3"/></svg>\n')
