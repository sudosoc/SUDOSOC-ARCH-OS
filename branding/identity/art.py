"""
The drawings behind the icons.

Every function here draws one real thing on a 64 x 64 grid: a terminal is a
terminal, a printer is a printer. What makes them one family is not a
shared tile but shared materials - the brushed silver of the mark, blood
red, dark blue, charcoal and off-white paper - one light from the upper
left, round corners, and one red part that says what the object is for.
"""
import json
import math
from pathlib import Path
from core import mark_flat, mix

G = json.loads((Path(__file__).parent / "icons/glyphs.json").read_text())


class Kit:
    """The materials, taken from a palette, and the few shapes that recur."""

    def __init__(self, c, light=False):
        self.c, self.light = c, light
        # Paper on paper needs an edge.
        self.edge = "#8D887E" if light else None
        self.line, self.red = c["line"], mix(c["accent"], c["hot"], .45)
        self.ink, self.white = "#14161A", "#F4F1EA"
        self.sky = mix(c["deep"], "#6FA4EE", .62)
        blue = mix(c["deep"], "#4F86D6", .45)
        self.blue = blue
        ramps = {
            "M": ("#FAFAFB", "#B4B9C1", "#737983"),                                  # silver
            "R": (mix(self.red, "#FFFFFF", .16), self.red, mix(c["accent"], "#000000", .38)),
            "B": (mix(blue, "#FFFFFF", .22), blue, mix(c["deep"], "#000000", .12)),
            "K": ("#565D68", "#343A43", "#1D2025"),                                  # charcoal
            "W": ("#FFFFFF", "#EFEBE2", "#C9C4B9"),                                  # paper
            "S": ("#1D2A41", "#10151F", "#0A0B0D"),                                  # a screen that is on
            "Y": ("#F2C368", "#D79A33", "#94621A"),
            "E": ("#7CC592", "#4E9A66", "#2B5F3D"),
        }
        self.defs = "".join(
            f'<linearGradient id="{k}" x1="0" y1="0" x2=".35" y2="1"><stop offset="0" stop-color="{a}"/>'
            f'<stop offset=".5" stop-color="{b}"/><stop offset="1" stop-color="{d}"/></linearGradient>'
            for k, (a, b, d) in ramps.items())

    # ---- strokes and fills
    @staticmethod
    def f(k):
        return f"url(#{k})" if len(k) == 1 else k

    def p(self, d, fill="none", stroke=None, w=1.6, o=1, extra=""):
        s = f' stroke="{self.f(stroke)}" stroke-width="{w:g}" stroke-linejoin="miter"' if stroke else ""
        a = f' opacity="{o:g}"' if o != 1 else ""
        return f'<path d="{d}" fill="{self.f(fill)}"{s}{a} {extra}/>'

    def r(self, x, y, bw, bh, fill, k=0, **a):
        """A box; k says how round its corners are."""
        k = min(k * 1.1, bw / 2, bh / 2)
        if not k:
            return self.p(f"M{x:g},{y:g} H{x+bw:g} V{y+bh:g} H{x:g} Z", fill, **a)
        c = f"A{k:g},{k:g} 0 0 1"
        return self.p(f"M{x+k:g},{y:g} H{x+bw-k:g} {c} {x+bw:g},{y+k:g} V{y+bh-k:g} {c} {x+bw-k:g},{y+bh:g} H{x+k:g} {c} {x:g},{y+bh-k:g} V{y+k:g} {c} {x+k:g},{y:g} Z", fill, **a)

    def o(self, x, y, r, fill="none", stroke=None, w=1.6, o=1, ry=None):
        s = f' stroke="{self.f(stroke)}" stroke-width="{w:g}"' if stroke else ""
        return f'<ellipse cx="{x:g}" cy="{y:g}" rx="{r:g}" ry="{ry or r:g}" fill="{self.f(fill)}"{s} opacity="{o:g}"/>'

    def g(self, name, x, y, size, fill):
        return f'<g transform="translate({x:g} {y+size:g}) scale({size/960:.5f})"><path d="{G[name]}" fill="{self.f(fill)}"/></g>'

    def under(self, cx=32, cy=59, rx=22):
        return self.o(cx, cy, rx, "#000000", o=.32, ry=3)

    # ---- bodies that several icons share
    def window(self, inside, x=5, y=9, w=54, h=46):
        """An application window: silver edge, dark title, red close."""
        return (self.under(rx=24) + self.r(x, y, w, h, "M", 7) + self.r(x + 2, y + 2, w - 4, h - 4, "K", 6.2)
                + self.r(x + 2, y + 11, w - 4, h - 13, "S")
                + self.o(x + w - 7.5, y + 6.6, 2.3, self.line)
                + self.o(x + w - 14.5, y + 6.6, 2.3, "#8A909A") + inside)

    def screen(self, inside, stand=True):
        """A monitor on its foot."""
        s = self.under(rx=16) if stand else ""
        if stand:
            s += self.p("M27,46 H37 L39,55 H25 Z", "K") + self.r(18, 54, 28, 4, "M")
        return s + self.r(4, 8, 56, 40, "M", 6) + self.r(6.4, 10.4, 51.2, 35.2, "S", 4.8) + inside

    def paper(self, inside, x=12, y=5, w=40, h=53):
        return (self.under(rx=20) + self.p(f"M{x},{y} H{x+w-11} L{x+w},{y+11} V{y+h} H{x} Z", "W", self.edge, 1.2)
                + self.p(f"M{x+w-11},{y} L{x+w},{y+11} H{x+w-11} Z", "#A9A59B") + inside)

    def lines(self, x, y, ws, gap=6, col="#8B8F97", t=2.6):
        return "".join(self.r(x, y + i * gap, w, t, col) for i, w in enumerate(ws))

    def badge(self, glyph, tone="R", x=36, y=36, d=26):
        """A second object in front, lower right."""
        return (self.r(x, y, d, d, "#0A0B0D", 6, o=.55) + self.r(x + 1.4, y + 1.4, d - 2.8, d - 2.8, tone, 5)
                + self.g(glyph, x + 4, y + 4, d - 8, self.white))

    def gear(self, cx, cy, R, fill, teeth=8, hub=None, hole="#0A0B0D"):
        pts, r = [], R * .77
        for i in range(teeth):
            a = 2 * math.pi * i / teeth - math.pi / 2
            for rr, da in ((r, -.30), (R, -.19), (R, .19), (r, .30)):
                pts.append(f"{cx+rr*math.cos(a+da):.2f},{cy+rr*math.sin(a+da):.2f}")
        return (self.p("M" + " L".join(pts) + " Z", fill, "#FFFFFF66", .8)
                + self.o(cx, cy, R * .40, hole) + (self.o(cx, cy, R * .24, hub) if hub else ""))

    def lens(self, cx, cy, r, tint="#7FB0F0"):
        """A magnifying glass, handle to the lower right."""
        k = r * .72
        return (self.p(f"M{cx+k:g},{cy+k:g} L{cx+k+r*.95:g},{cy+k+r*.95:g}", stroke="R", w=r * .46)
                + self.o(cx, cy, r, tint + "38", "M", r * .26)
                + self.p(f"M{cx-r*.55:g},{cy-r*.1:g} A{r*.56:g},{r*.56:g} 0 0 1 {cx-r*.05:g},{cy-r*.58:g}", stroke="#FFFFFF", w=r * .13, o=.8))

    def person(self, cx, top, k, body, head="M"):
        return (self.o(cx, top + 9 * k, 8.5 * k, head)
                + self.p(f"M{cx-16*k:g},{top+39*k:g} V{top+30*k:g} L{cx-9*k:g},{top+21*k:g} H{cx+9*k:g} L{cx+16*k:g},{top+30*k:g} V{top+39*k:g} Z", body))

    def globe(self, cx, cy, r, fill="B", net="#DCE8FA"):
        e = dict(stroke=net, w=r * .075, o=.85)
        return (self.o(cx, cy, r, fill, "#FFFFFF55", 1)
                + self.o(cx, cy, r * .46, "none", net, r * .075, .85, ry=r)
                + self.p(f"M{cx-r:g},{cy:g} H{cx+r:g} M{cx-r*.87:g},{cy-r*.5:g} H{cx+r*.87:g} M{cx-r*.87:g},{cy+r*.5:g} H{cx+r*.87:g} M{cx:g},{cy-r:g} V{cy+r:g}", **e))

    def mini(self, x, y, size, plate=None):
        k = size / 1440
        return f'<g transform="translate({x:g} {y:g}) scale({k:.5f})">{mark_flat(plate or self.white, self.line)}</g>'


# ------------------------------------------------------------------ this system
def terminal(k):
    return k.window(k.p("M14,28 L22,34.5 L14,41", stroke=k.white, w=4) + k.r(26, 39.5, 13, 4, k.line))

def terminal_own(k):
    """Ours: the prompt's slanted plates, and the bar with the mode on it."""
    return k.window(k.p("M12,23 H29 L25,31 H12 Z", "R") + k.p("M31.5,23 H45 L41,31 H27.5 Z", "#16305A") + k.p("M13,36.5 L18.5,41 L13,45.5", stroke=k.white, w=3)
                    + k.r(22, 39.5, 11, 3.4, k.line))

def arsenal(k):
    """The armoury: a blade and a wrench crossed, coming out of the case that
    holds all the others. What attacks and what repairs, in one place."""
    turn = lambda a, body: f'<g transform="rotate({a} 32 27)">{body}</g>'
    blade = (k.p("M32,-6 L37,1 V33 H27 V1 Z", "M") + k.p("M32,-6 L37,1 V33 H32 Z", "#4E545E", o=.6) + k.p("M32,-1 V32", stroke="#FFFFFF", w=1, o=.55)
             + k.p("M21.5,33 H42.5 L40,38 H24 Z", "R") + k.r(28.6, 38, 6.8, 15, "K", stroke="#FFFFFF44", w=.8))
    wrench = (k.p("M27.6,14 H36.4 V54 H27.6 Z", "Y") + k.p("M32,14 H36.4 V54 H32 Z", "#6B4512", o=.45)
              + k.p("M22,-3 L28,-5 V4.5 L32,7.4 L36,4.5 V-5 L42,-3 L44.4,5 L41,13 L35,17.6 H29 L23,13 L19.6,5 Z", "Y") + k.p("M36,4.5 V-5 L42,-3 L44.4,5 L41,13 L35,17.6 H32 V7.4 Z", "#6B4512", o=.4))
    case = (k.p("M5,41 H59 V52 L52,60 H5 Z", "K", "M", 2.2) + k.p("M6.2,42 H57.8 V45.6 H6.2 Z", "R") + k.r(25.5, 48, 13, 7.4, "S", 2.4, stroke="M", w=1.7) + k.r(30.6, 50, 2.8, 3.4, k.line))
    return k.under(rx=26) + turn(42, wrench) + turn(-42, blade) + case

def settings_own(k):
    return k.under(rx=18) + k.gear(32, 32, 28.5, "R", 10, None, "#0A0B0D") + k.o(32, 32, 17, "S", "M", 2.4) + k.mini(20.5, 20, 23)

def gears(k):
    return k.under(rx=20) + k.gear(26, 28, 23, "M", 9, "R") + k.gear(47, 46, 14.5, "R", 8, None)

def monitor_graph(k):
    return k.screen(k.p("M10,32 H18 L22,22 L28,40 L34,17 L39,32 H54", stroke=k.line, w=3.2)
                    + k.p("M10,38 H54 M10,26 H54", stroke="#FFFFFF", w=.7, o=.16))

def board(k):
    pins = "".join(f"M{x},8 V56 " for x in (20, 28, 36, 44)) + "".join(f"M8,{y} H56 " for y in (20, 28, 36, 44))
    return k.p(pins, stroke="M", w=3) + k.r(13, 13, 38, 38, "K", 6, stroke="#FFFFFF55", w=1) + k.r(21, 21, 22, 22, "R", 4) + k.g("info", 23, 23, 18, k.white)

def bug(k):
    legs = "M20,26 L9,19 M18,35 H6 M20,44 L10,52 M44,26 L55,19 M46,35 H58 M44,44 L54,52 M26,14 L21,6 M38,14 L43,6"
    return (k.under(rx=14) + k.p(legs, stroke="M", w=3) + k.p("M23,21 Q24,12 32,12 Q40,12 41,21 Z", "K")
            + k.p("M32,20 H42 L47,32 Q47,51 32,58 Q17,51 17,32 L22,20 Z", "R", "#FFFFFF44", 1) + k.p("M32,21 V57", stroke="#0A0B0D", w=2, o=.7)
            + k.o(25, 32, 2.8, "#0A0B0D") + k.o(39, 32, 2.8, "#0A0B0D") + k.o(26, 43, 2.3, "#0A0B0D") + k.o(38, 43, 2.3, "#0A0B0D"))

def wallet(k):
    return (k.under() + k.p("M8,18 L46,8 V20 H8 Z", "M") + k.r(6, 17, 52, 38, "K", 7, stroke="#FFFFFF44", w=1)
            + k.r(36, 28, 24, 16, "R", 4) + k.o(43.5, 36, 3, k.white))

def key(k):
    return (k.p("M29,33 L54,8 L58,12 V19 L51,19 V26 L44,26 L36,40 Z", "M") + k.o(20, 42, 15, "M") + k.o(20, 42, 11.6, "R") + k.o(16, 46, 4, "#0A0B0D"))

# ------------------------------------------------------------------ files and text
def folder_open(k):
    return (k.under(rx=25) + k.p("M5,14 L10,9 H25 L30,15 H56 V50 H5 Z", mix(k.blue, "#000000", .45))
            + k.p("M13,18 H50 V44 H13 Z", "W", extra='transform="rotate(-4 32 30)"') + k.p("M15,21 H53 V44 H15 Z", "W")
            + k.lines(20, 24.5, (18, 11), 4.4, "#9BA0A8", 1.8)
            + k.p("M11,32 H62 L55,55 H5 V34 Z", "B", "#FFFFFF44", .9) + k.p("M59.2,41 L55,55 H47 Z", k.line))

def house(k):
    return k.under() + k.p("M42,8 H50 V22 H42 Z", "K") + k.p("M11,28 L32,11 L53,28 V57 H11 Z", "W") + k.p("M32,3 L62,28 L57,33 L32,12 L7,33 L2,28 Z", "R") + k.r(26, 38, 12, 19, "B") + k.o(35, 48, 1.3, k.white)

def notes(k):
    return k.paper(k.lines(18, 17, (20, 26, 22, 26, 12))) + k.p("M31,49 L52,20 L59,25 L38,54 L30,57 Z", "R") + k.p("M52,20 L55,16 L62,21 L59,25 Z", "M") + k.p("M31,49 L38,54 L30,57 Z", "W")

def code(k):
    rows = [(11, k.line, 9), (22, k.sky, 16), (15, k.sky, 12), (29, "#C9CDD4", 17), (19, "#C9CDD4", 9), (30, k.line, 12), (11, k.sky, 15)]
    y = [25, 25, 31, 31, 37, 37, 43]
    return k.window("".join(k.r(x, yy, w, 3, col) for (x, col, w), yy in zip(rows, y)) + k.p("M46,31 L52,37 L46,43", stroke=k.white, w=3, o=.9) + k.r(11, 48.5, 24, 2, "#6E747E"))

def archive(k):
    return (k.under() + k.r(7, 20, 50, 37, "K", 0, stroke="#FFFFFF33", w=1) + k.r(4, 9, 56, 14, "M", 5) + k.r(27, 9, 10, 48, "R")
            + "".join(k.r(29 + 3.4 * (i % 2), 13 + i * 4, 2.8, 2.8, k.white) for i in range(6)) + k.r(28.4, 38, 7.2, 11, "M", 2) + k.r(31, 43, 2, 4, k.ink))

def calculator(k):
    s = k.under(rx=18) + k.r(11, 4, 42, 55, "K", 8, stroke="#FFFFFF55", w=1.2) + k.r(16, 11, 32, 12, "E", 3) + k.r(35, 14, 9, 6, "#0A0B0D", o=.55)
    for i in range(12):
        s += k.r(16 + i % 4 * 8.4, 28 + i // 4 * 9, 6.6, 6.6, "R" if i in (3, 7) else "M" if i != 11 else "R")
    return s

def picture(k):
    return (k.under(rx=24) + k.r(4, 9, 56, 46, "W", 6) + k.r(8, 13, 48, 38, "S", 4) + k.o(40, 24, 6.6, "R")
            + k.p("M8,51 V41 L22,24 L33,38 L39,32 L56,48 V51 Z", "B") + k.p("M22,24 L33,38 L27,36 L22,41 L17,36 L14.6,33 Z", "W"))

def reader(k):
    return k.paper(k.r(17, 13, 18, 3.4, k.line) + k.lines(17, 21, (28, 28, 22), 5.4) + k.r(17, 38, 14, 13, "B")) + k.lens(42, 39, 10)

def book(k):
    return (k.under() + k.p("M4,12 Q18,6 32,14 Q46,6 60,12 V52 Q46,47 32,55 Q18,47 4,52 Z", "R") + k.p("M7,11 Q20,6 32,14 V51 Q20,44 7,48 Z", "W") + k.p("M57,11 Q44,6 32,14 V51 Q44,44 57,48 Z", "W")
            + k.p("M32,14 V51", stroke="#8E8A80", w=1.4) + k.lines(12, 20, (14, 14, 10), 6) + k.lines(38, 20, (14, 10, 14), 6) + k.p("M46,8 H52 V26 L49,23 L46,26 Z", k.line))

def log(k):
    return k.paper("".join(k.r(17, 14 + i * 7, 4, 4, col) + k.r(24, 14.7 + i * 7, w, 2.6, "#8B8F97") for i, (col, w) in enumerate(((k.line, 16), ("#5E9A6B", 22), ("#5E9A6B", 18), (k.line, 22), ("#C08A2E", 14), ("#5E9A6B", 20)))))

def news(k):
    return k.under() + k.r(6, 9, 46, 47, "W", 0) + k.p("M52,18 H59 V50 L53,56 H50 Z", "#B8B3A8") + k.r(11, 14, 36, 8, "R") + k.r(11, 27, 16, 14, "B") + k.lines(31, 27, (16, 16, 16), 5.4) + k.lines(11, 46, (36, 28), 5)

def zoom(k):
    return k.lens(26, 26, 18) + k.p("M26,18 V34 M18,26 H34", stroke=k.white, w=3.6)

def search(k):
    return k.lens(26, 26, 18)

def fonts(k):
    return k.under() + k.r(4, 10, 40, 44, "W", 7) + k.p("M24,17 L37,46 H31 L28.6,40 H19.4 L17,46 H11 Z M24,28 L21.4,35 H26.6 Z", k.ink, extra='fill-rule="evenodd"') + k.badge("text_fields", "R", 36, 33, 26)

# ------------------------------------------------------------------ everyday work
# One sheet of paper, and what goes on it: the office programs are a family.
def writer(k):
    return k.paper(k.r(17, 12, 17, 3.6, k.line) + k.lines(17, 20, (29, 29, 24, 29, 18), 5.6) + k.r(17, 48, 11, 3, "B")) + k.badge("edit", "B", 38, 35, 24)

def calc(k):
    grid = k.r(16, 18, 32, 34, "#FFFFFF", stroke="#8B8F97", w=1.4) + k.r(16, 18, 32, 7, "E")
    grid += k.p("M16,32 H48 M16,39 H48 M16,46 H48 M26,18 V52 M37,18 V52", stroke="#8B8F97", w=1.4) + k.r(26.7, 32.7, 9.6, 5.6, k.line)
    return k.paper(grid)

def impress(k):
    return (k.p("M20,60 L30,42 M44,60 L34,42", stroke="M", w=4) + k.r(4, 8, 56, 37, "W", 7) + k.r(4, 8, 56, 5, "R", 5) + k.r(12, 27, 7, 12, "B") + k.r(22, 21, 7, 18, k.line)
            + k.r(32, 31, 7, 8, "B") + k.lines(43, 21, (11, 11, 8), 6))

def drawing(k):
    return k.paper(k.o(26, 25, 8.5, "B") + k.r(28, 29, 17, 15, "R", 4) + k.p("M16,50 L26,34 L35,50 Z", "Y"))

def formula(k):
    return k.paper(k.p("M17,33 L21,31 L26,43 L33,19 H47", stroke="#3A3F47", w=3) + k.p("M34,28 L43,41 M43,28 L34,41", stroke=k.line, w=3.4))

def office(k):
    return (k.p("M8,16 H36 V54 H8 Z", "#8E8A80", extra='transform="rotate(-9 22 36)"') + k.p("M20,8 H44 L55,19 V58 H20 Z", "W") + k.p("M44,8 L55,19 H44 Z", "#A9A59B")
            + k.r(25, 16, 13, 3.6, k.line) + k.lines(25, 24, (24, 24), 5.4) + k.r(25, 36, 6, 15, "B") + k.r(34, 41, 6, 10, "E") + k.r(43, 33, 6, 18, "R"))

def notebook(k):
    s = k.under(rx=20) + k.r(12, 5, 42, 54, "R", 7) + k.r(18, 9, 32, 46, "W", 4) + k.lines(23, 18, (21, 21, 14, 21), 7)
    return s + "".join(k.r(8, 11 + i * 9, 9, 3.6, "M") for i in range(5)) + k.p("M40,5 H47 V22 L43.5,18.5 L40,22 Z", "B")

def keysafe(k):
    return (k.under() + k.r(6, 6, 52, 50, "K", 8, stroke="#FFFFFF55", w=1.2) + k.r(11, 11, 42, 40, "S", 5, stroke="#FFFFFF22", w=1) + k.o(25, 31, 9, "M") + k.o(25, 31, 4.6, "#10151F")
            + k.p("M33,28.6 H49 V40 H44.4 V34 H41 V38 H36.6 V34 H33 Z", "M") + k.r(12, 56, 10, 4, "M") + k.r(42, 56, 10, 4, "M") + k.r(4, 14, 4, 9, "R") + k.r(4, 40, 4, 9, "R"))

def studio(k):
    return (k.r(3, 9, 44, 36, "K", 6, stroke="#FFFFFF44", w=1) + k.r(7, 13, 36, 28, "S", 4) + k.p("M7,41 V34 L18,23 L27,33 L32,28 L43,37 V41 Z", "B") + k.r(15, 45, 20, 4, "K") + k.r(10, 49, 30, 4, "M")
            + k.o(46, 44, 15.5, "#0A0B0D") + k.o(46, 44, 13.5, "M") + k.o(46, 44, 10.4, "S") + k.o(46, 44, 6.4, "R"))

def distant(k):
    """One screen inside another machine: working at a distance."""
    return (k.r(3, 5, 40, 29, "M", 5) + k.r(5.6, 7.6, 34.8, 23.8, "S", 4) + k.p("M11,14 L16,19 L11,24", stroke=k.white, w=2.8) + k.r(18, 22, 8, 2.6, k.line)
            + k.r(24, 27, 37, 26, "M", 5) + k.r(26.6, 29.6, 31.8, 20.8, "B", 4) + k.r(37, 53, 11, 4, "K") + k.r(32, 57, 21, 3.4, "M") + k.p("M37,33 L49,40 L43.4,41.6 L41,47 Z", k.white, "#0A0B0D", 1))

def files_safe(k):
    return (k.under(rx=24) + k.r(4, 30, 56, 25, "K", 6, stroke="#FFFFFF44", w=1) + k.r(4, 30, 56, 6, "M", 5) + k.o(50, 46, 2.6, "E") + k.r(10, 43, 24, 3, "#6E747E") + k.r(10, 48.5, 16, 3, "#6E747E")
            + k.p("M32,3 L48,19 H39 V34 H25 V19 H16 Z", "R", "#0A0B0D", 1.4, extra='transform="rotate(180 32 19)"'))

def paint(k):
    return picture(k) + k.p("M34,50 L56,17 L62,21 L41,54 Z", "K", "#0A0B0D", 1) + k.p("M34,50 L41,54 L37,60 L28,61 Q32,57 34,50 Z", "R", "#0A0B0D", 1)


# ------------------------------------------------------------------ net and mail
def browser(k):
    return k.under(rx=18) + k.globe(30, 30, 25) + k.p("M37,31 L60,41 L49,46 L44,58 Z", "R", k.white, 2)

def mail(k):
    return k.under() + k.r(5, 14, 54, 39, "W", 7) + k.p("M5,53 L25,33 M59,46 L39,33", stroke="#A39F95", w=1.8) + k.p("M12,14 H59 L32,38 L5,19 V21 Z", "M") + k.p("M9.5,16.5 L12,14 H59 L32,37 Z", "R")

def nodes(k):
    return (k.p("M32,17 V32 M32,32 L13,47 M32,32 L51,47", stroke="M", w=3.6) + k.r(21, 5, 22, 17, "R", 4) + k.r(3, 41, 21, 17, "B", 4) + k.r(40, 41, 21, 17, "B", 4)
            + k.o(32, 32, 4.4, "W") + k.r(26, 11, 12, 2.6, k.white) + k.r(8, 47, 11, 2.6, k.white) + k.r(45, 47, 11, 2.6, k.white))

def download(k):
    return k.under() + k.p("M6,40 H18 L23,47 H41 L46,40 H58 V50 L51,57 H6 Z", "K", "#FFFFFF55", 1.2) + k.p("M25,6 H39 V23 H49 L32,41 L15,23 H25 Z", "R", "#FFFFFF44", 1)

def chat(k):
    return k.p("M12,7 H52 V33 L46,39 H24 L12,49 V39 H6 V13 Z", "B", "#FFFFFF33", 1) + k.p("M28,25 H60 V47 H56 V58 L46,49 H28 Z", "R", "#0A0B0D", 2) + "".join(k.o(x, 37, 2.7, k.white) for x in (36, 44, 52))

def contacts(k):
    return k.under(rx=20) + k.r(11, 5, 43, 53, "R", 7) + k.r(11, 12, 5, 46, "#0A0B0D", o=.35) + k.r(20, 13, 28, 36, "W", 4) + k.person(34, 17, .62, "B", "#6D7480") + "".join(k.r(7, y, 8, 4, "M") for y in (16, 29, 42))

def server(k):
    return k.under() + "".join(k.r(7, y, 50, 14, "K", 4, stroke="#FFFFFF55", w=1.1) + k.lines(13, y + 4.6, (20, 14), 3.6, "#8B929D", 1.7) + k.o(44, y + 7, 2.3, "#6FC48A") + k.o(51, y + 7, 2.3, k.line) for y in (6, 23, 40))

def cloud(k):
    return k.p("M17,51 Q3,50 4,37 Q6,26 17,26 Q21,10 37,12 Q49,14 51,27 Q61,29 60,40 Q58,51 47,51 Z", "M") + k.badge("person", "R", 33, 33, 27)

def share(k):
    return folder_open(k) + k.badge("lan", "R", 36, 34, 26)

def proxy(k):
    return k.globe(26, 27, 21) + k.badge("shield", "R", 34, 33, 27)

# ------------------------------------------------------------------ software and storage
def store(k):
    return k.under() + k.p("M21,22 V16 Q21,5 32,5 Q43,5 43,16 V22", stroke="M", w=3.6) + k.p("M9,18 H55 L59,51 L52,58 H5 Z", "R", "#FFFFFF44", 1) + k.p("M9,18 H55 L55.6,23 H8.4 Z", "#FFFFFF", o=.18) + k.mini(18.5, 25, 28)

def update(k):
    a = "M32,8 A24,24 0 0 1 55,26"
    return (k.p("M12,20 A24,24 0 0 1 49,15", stroke="M", w=7) + k.p("M52,44 A24,24 0 0 1 15,49", stroke="R", w=7) + k.p("M57,5 V25 L38,22 Z", "M") + k.p("M7,59 V39 L26,42 Z", "R") + k.r(24, 24, 16, 16, "B", 4))

def disk(k):
    return k.under() + k.r(8, 5, 48, 53, "M", 7) + k.o(32, 27, 17.5, "K") + k.o(32, 27, 16, "none", "#FFFFFF", .8, .25) + k.o(32, 27, 5, "M") + k.p("M48,46 L45,51 L33,31 L36,29 Z", "R") + k.r(13, 48, 16, 5, k.ink, 0, o=.65)

def partitions(k):
    return disk(k) + k.o(47, 46, 13.5, "#0A0B0D") + k.o(47, 46, 12, "B") + k.p("M47,46 V34 A12,12 0 0 1 58.4,50 Z", "R") + k.p("M47,46 L58.4,50 A12,12 0 0 1 47,58 Z", "W")

def usage(k):
    return k.o(32, 32, 27, "K", "#FFFFFF44", 1) + k.p("M32,32 V5 A27,27 0 0 1 58,40 Z", "R") + k.p("M32,32 L58,40 A27,27 0 0 1 24,58 Z", "B") + k.o(32, 32, 11, "S", "M", 2)

def usb(k):
    return k.p("M39,3 L61,25 L53,33 L31,11 Z", "M") + k.p("M44,10 L48,14 M50,16 L54,20", stroke=k.ink, w=4) + k.p("M29,11 L53,35 L29,59 H17 L5,47 V35 Z", "K", "#FFFFFF55", 1.2) + k.p("M23,29 L35,41 L27,49 L15,37 Z", "R")

def disc(k):
    return k.o(32, 32, 27, "M") + k.p("M32,32 L51,13 A27,27 0 0 1 58.6,36 Z", k.sky, o=.55) + k.p("M32,32 L13,51 A27,27 0 0 1 5.4,28 Z", k.line, o=.5) + k.o(32, 32, 9.5, "K") + k.o(32, 32, 3.8, k.white)

def package(k):
    return k.under() + k.p("M32,5 L57,17 V46 L32,59 L7,46 V17 Z", "B") + k.p("M32,5 L57,17 L32,30 L7,17 Z", "M") + k.p("M32,30 L57,17 V46 L32,59 Z", mix(k.blue, "#000000", .42)) + k.p("M19,11 L44,23.6 V36 L38,33 L36,40 V27.8 L12,14.6 Z", "R")

def database(k):
    s = k.under()
    for y, t in ((42, "B"), (28, "B"), (14, "R")):
        s += k.p(f"M10,{y} V{y+10} A22,7 0 0 0 54,{y+10} V{y} Z", t) + k.o(32, y, 22, "M", ry=7)
    return s

# ------------------------------------------------------------------ time, media
def calendar(k):
    s = k.under() + k.r(6, 10, 52, 48, "W", 0) + k.p("M12,10 H58 V24 H6 V16 Z", "R") + "".join(k.r(x, 4, 5, 12, "M") for x in (17, 42))
    for i in range(12):
        s += k.r(12 + i % 4 * 10.7, 29 + i // 4 * 9, 7.4, 6, "R" if i == 6 else "#A7ABB2")
    return s

def clock(k):
    return (k.under(rx=16) + k.o(32, 31, 27, "M") + k.o(32, 31, 23, "S") + "".join(k.p(f"M32,11 V15", stroke=k.white, w=2, extra=f'transform="rotate({a} 32 31)"') for a in range(0, 360, 30))
            + k.p("M32,31 V18 M32,31 L42,37", stroke=k.white, w=3.6) + k.p("M27,41 L36,18", stroke=k.line, w=2) + k.o(32, 31, 3, "R"))

def music(k):
    return disc(k) + k.p("M29,10 L52,5 V16 L35,20 V46 A8.5,7 0 1 1 29,40 Z", "R", "#0A0B0D", 2)

def movie(k):
    return k.under() + k.r(6, 24, 52, 33, "K", 0, stroke="#FFFFFF44", w=1) + k.p("M4,14 L55,4 L57,13 L6,23 Z", "M") + "".join(k.p(f"M{x},{y} l7,-1.4 l3,8.7 l-7,1.4 Z", k.ink) for x, y in ((11, 12.8), (25, 10), (39, 7.2))) + k.p("M25,31 L43,40.5 L25,50 Z", "R")

def webcam(k):
    return k.p("M23,46 H41 L46,58 H18 Z", "M") + k.o(32, 27, 22.5, "K", "#FFFFFF55", 1.4) + k.o(32, 27, 14, "M") + k.o(32, 27, 11, "S") + k.o(32, 27, 5, "R") + k.o(28, 22.6, 2.4, k.white, o=.9)

def camera(k):
    return k.under() + k.p("M20,16 L24,9 H40 L44,16 Z", "M") + k.r(4, 15, 56, 39, "K", 7, stroke="#FFFFFF44", w=1) + k.r(4, 22, 56, 6, "R") + k.o(32, 35, 14, "M") + k.o(32, 35, 11, "S") + k.o(32, 35, 5.4, "B") + k.o(28, 31, 2.4, k.white)

def capture(k):
    c = "M4,18 V5 H18 M46,5 H60 V18 M60,46 V59 H46 M18,59 H4 V46"
    return k.p(c, stroke="R", w=5) + f'<g transform="translate(9.6 9) scale(.70)">{camera(k)}</g>'

def speaker(k):
    return k.p("M6,23 H18 L34,8 V56 L18,41 H6 Z", "M") + k.p("M6,23 H18 V41 H6 Z", "K") + k.p("M41,22 Q48,32 41,42", stroke="R", w=5) + k.p("M49,14 Q61,32 49,50", stroke="R", w=5)

def headphones(k):
    return k.p("M10,40 V32 A22,22 0 0 1 54,32 V40", stroke="M", w=5.4) + k.r(5, 34, 15, 24, "R", 4) + k.r(44, 34, 15, 24, "R", 4) + k.r(16, 36, 4, 20, "K") + k.r(44, 36, 4, 20, "K")

def mic(k):
    return k.p("M14,27 V32 A18,18 0 0 0 50,32 V27 M32,50 V58 M20,58 H44", stroke="M", w=4.4) + k.p("M22,12 L30,4 H42 V34 L34,42 H22 Z", "R") + k.p("M25,16 H39 M25,22 H39 M25,28 H39", stroke="#0A0B0D", w=2, o=.5)

# ------------------------------------------------------------------ make
def palette(k):
    return (k.under(rx=20) + k.p("M32,6 Q60,7 59,29 Q58,40 45,39 Q36,38 38,46 Q40,57 29,57 Q4,55 5,31 Q7,8 32,6 Z", "M")
            + "".join(k.o(x, y, 5, t) for x, y, t in ((19, 21, "R"), (33, 15, "B"), (47, 22, "Y"), (14, 36, "K"), (24, 47, "W"))))

def brush(k):
    return k.p("M56,4 L60,8 L35,39 L26,31 Z", "M") + k.p("M26,31 L35,39 L30,45 L20,36 Z", "K") + k.p("M20,36 L30,45 Q28,60 5,58 Q13,52 13,45 Q14,37 20,36 Z", "R")

def picker(k):
    return palette(k) + k.p("M31,51 L50,29 L56,34 L37,56 L30,58 Z", "W", k.ink, 1.4) + k.p("M46,26 L51,21 Q58,16 62,22 Q65,28 59,32 L54,37 Z", "R", k.ink, 1.2)

def scanner(k):
    return k.under() + k.p("M8,26 L48,6 L54,12 L14,34 Z", "M") + k.r(5, 33, 54, 22, "K", 5, stroke="#FFFFFF44", w=1) + k.r(10, 37, 44, 7, "S") + k.r(10, 39.5, 44, 2.4, k.line) + k.o(50, 50, 2, "#6FC48A") + k.o(43, 50, 2, k.line)

def printer(k):
    return k.under() + k.r(16, 5, 32, 20, "W") + k.lines(21, 10, (22, 15), 5) + k.r(5, 22, 54, 25, "K", 6, stroke="#FFFFFF55", w=1.1) + k.r(14, 38, 36, 20, "W") + k.r(14, 36, 36, 3, k.ink) + k.lines(19, 44, (26, 18), 5.4) + k.o(51, 29, 2.4, k.line) + k.o(44, 29, 2.4, "#6FC48A")

def emoji(k):
    """The picker of small pictures: a sheet of them, not one of them."""
    spots = ((9, 11, "R"), (33.5, 11, "K"), (9, 34, "K"), (33.5, 34, "B"))
    return (k.under() + k.r(4, 6, 56, 52, "M", 9) + k.r(6.4, 8.4, 51.2, 47.2, "S", 7.8) + "".join(k.r(x, y, 21.5, 20, f, 4) for x, y, f in spots)
            + k.p("M19.7,28 L13.4,21 V17.4 L16.4,15 L19.7,17.6 L23,15 L26,17.4 V21 Z", k.white) + k.p("M44.2,14.4 L46.4,19 L51.4,19.5 L47.6,22.8 L48.8,27.8 L44.2,25 L39.6,27.8 L40.8,22.8 L37,19.5 L42,19 Z", "Y")
            + k.p("M17,49.5 V38.6 L24.6,37 V47.6", stroke=k.white, w=2) + k.r(13.4, 46.6, 4.4, 3.8, k.white) + k.r(21, 44.8, 4.4, 3.8, k.white) + k.p("M46,36.6 L39.4,45 H43.8 L42,51.6 L49.4,43 H44.8 Z", k.white))

def character(k):
    return k.under() + k.r(5, 7, 54, 49, "K", 7, stroke="#FFFFFF44", w=1) + "".join(k.r(10 + i % 3 * 15.4, 12 + i // 3 * 20.5, 13, 18, "R" if i == 1 else "W", 2) for i in range(6)) + "".join(
        f'<text x="{16.5+i%3*15.4}" y="{26+i//3*20.5}" text-anchor="middle" font-family="Chakra Petch,sans-serif" font-weight="600" font-size="13" fill="{k.white if i==1 else k.ink}">{t}</text>' for i, t in enumerate(("A", "&amp;", "Ω", "ñ", "§", "€")))

# ------------------------------------------------------------------ other worlds
def wine(k):
    return k.under(rx=13) + k.p("M29,38 H35 V54 H46 V58 H18 V54 H29 Z", "M") + k.p("M16,4 H48 Q52,38 32,40 Q12,38 16,4 Z", "#FFFFFF2E", "M", 2.6) + k.p("M17.6,18 Q25,22 32,18 Q40,14 46.6,18 Q46,36 32,37.6 Q18,36 17.6,18 Z", "R") + k.p("M22,8 Q20,18 22,25", stroke="#FFFFFF", w=2, o=.6)

def panes(k):
    return k.window("".join(k.r(16 + (i % 2) * 17, 24 + (i // 2) * 14, 15, 12, "B" if i != 1 else "R") for i in range(4)))

def android(k):
    return k.under(rx=14) + k.r(14, 3, 36, 57, "M", 7) + k.r(17, 9, 30, 44, "S", 0) + k.g("android", 19, 17, 26, "E") + k.r(27, 55, 10, 2, k.ink)

def phone(k):
    return k.under(rx=14) + k.r(16, 3, 33, 57, "M", 7) + k.r(19, 9, 27, 44, "S") + "".join(k.r(22 + i % 3 * 7.6, 14 + i // 3 * 8, 5.4, 5.4, ("R", "B", "W", "B", "M", "R")[i]) for i in range(6)) + k.r(27, 55, 10, 2, k.ink)

def tiles(k):
    return "".join(k.r(6 + i % 3 * 18.4, 6 + i // 3 * 18.4, 15.4, 15.4, t, 4) for i, t in enumerate("RKBKMKBKR"))

def action(k):
    """A key that does something: the bolt on it is the doing."""
    return (k.under(rx=22) + k.r(6, 8, 52, 48, "M", 9) + k.r(9, 11, 46, 42, "K", 7.5) + k.r(9, 47, 46, 6, "#000000", o=.28)
            + k.p("M36,14 L20,34 H30.5 L27,50 L45,28 H33.5 Z", "R", "#FFFFFF66", .9))

def help_(k):
    ring = k.o(32, 32, 20.5, "none", "W", 14)
    segs = "".join(k.p("M25.6,5.6 A27.2,27.2 0 0 1 38.4,5.6 L35.2,18.9 A13.6,13.6 0 0 0 28.8,18.9 Z", "R", extra=f'transform="rotate({a} 32 32)"') for a in (45, 135, 225, 315))
    return ring + segs + k.o(32, 32, 27.4, "none", "#0A0B0D", 1, .4) + k.o(32, 32, 13.6, "none", "#0A0B0D", 1, .4)

# ------------------------------------------------------------------ hardware
def display(k):
    return k.screen(k.p("M6.4,45.6 V37 L20,25 L29,33 L41,20 L57.6,36 V40.8 L52.8,45.6 Z", "B") + k.o(24, 19, 4.4, "R"))

def laptop(k):
    return k.under(rx=26) + k.r(10, 9, 44, 34, "M", 5) + k.r(12.6, 11.6, 38.8, 28.8, "S", 3.6) + k.mini(23, 16.5, 19) + k.p("M4,43 H60 L63,51 L60,54 H4 L1,51 Z", "M") + k.p("M25,43 H39 L38,46.4 H26 Z", k.ink)

def tower(k):
    return k.under() + k.r(4, 13, 36, 28, "M", 4) + k.r(6.4, 15.4, 31.2, 23.2, "S", 3) + k.p("M18,41 H27 V50 H33 V54 H12 V50 H18 Z", "K") + k.r(41, 5, 19, 52, "K", 4, stroke="#FFFFFF55", w=1.1) + k.r(45, 11, 11, 3, "M") + k.r(45, 17, 11, 3, "M") + k.o(50.5, 46, 4, "R") + k.p("M11,33 L18,26 L23,30 L33,21", stroke=k.line, w=2.2)

def mouse(k):
    return k.under(rx=13) + k.p("M32,12 Q31,3 42,3 H52", stroke="M", w=2.6) + k.p("M24,11 H40 L49,20 V40 Q48,60 32,60 Q16,60 15,40 V20 Z", "M") + k.p("M32,11 H40 L49,20 V31 H32 Z", "R") + k.p("M32,11 V31 M15,31 H49", stroke=k.ink, w=1.6) + k.r(29.4, 16, 5.2, 10, "K", 1.4)

def touchpad(k):
    return k.under() + k.r(5, 9, 54, 46, "K", 7, stroke="#FFFFFF66", w=1.3) + k.r(9, 13, 46, 28, "S", 4) + k.r(9, 44, 22, 7, "M") + k.r(33, 44, 22, 7, "M", 0) + k.p("M19,33 Q27,20 40,25", stroke=k.line, w=3) + k.o(41, 25.5, 5, "R") + k.o(41, 25.5, 8.4, "none", k.line, 1.4, .7)

def keyboard(k):
    s = k.under() + k.r(3, 15, 58, 36, "K", 6, stroke="#FFFFFF66", w=1.3)
    for row, (n, x0) in enumerate(((7, 8), (6, 11.4))):
        s += "".join(k.r(x0 + i * 7, 20 + row * 8, 5.6, 6, "R" if (row, i) == (0, 0) else "M", 1) for i in range(n))
    return s + k.r(8, 37, 7, 7, "M", 1) + k.r(17, 37, 27, 7, "M", 1) + k.r(46, 37, 9, 7, "R", 1)

def tablet(k):
    return k.under() + k.r(4, 11, 50, 43, "M", 6) + k.r(9, 16, 40, 33, "S", 4) + k.p("M14,40 Q20,22 27,33 T40,26", stroke=k.line, w=2.8) + k.p("M38,33 L56,5 L62,9 L44,37 L37,41 Z", "R", k.ink, 1.2)

def touchscreen(k):
    return k.screen("") + k.o(30, 26, 11, "none", k.line, 1.8, .6) + k.o(30, 26, 6, "none", k.line, 2) + k.p("M28,25 H33 V38 L48,42 L46,60 H31 L21,46 L24,43 L28,46 Z", "W", k.ink, 1.4)

def battery(k):
    return k.under() + k.r(26, 3, 12, 7, "M") + k.r(15, 8, 34, 51, "M", 6) + k.r(18.6, 11.6, 26.8, 43.8, "S", 4) + k.r(18.6, 24, 26.8, 31.4, "R", 0) + k.p("M35,16 L23,36 H31 L28,51 L41,30 H33 Z", k.white)

def bluetooth(k):
    return k.p("M32,3 Q52,3 52,32 Q52,61 32,61 Q12,61 12,32 Q12,3 32,3 Z", "B", "#FFFFFF55", 1.2) + k.p("M22,22 L42,42 L32,52 V12 L42,22 L22,42", stroke=k.white, w=4)

def wifi(k):
    return "".join(k.p(d, stroke=c, w=7) for d, c in (("M5,25 Q32,1 59,25", "M"), ("M14,36 Q32,20 50,36", "M"), ("M23,46.4 Q32,39 41,46.4", "R"))) + k.o(32, 55, 4.8, "R")

def router(k):
    return k.under() + k.p("M15,34 V8 M49,34 V8", stroke="M", w=4) + k.p("M24,20 Q32,13 40,20 M20,14 Q32,4 44,14", stroke=k.line, w=3) + k.r(4, 32, 56, 22, "K", 6, stroke="#FFFFFF55", w=1.2) + "".join(k.o(x, 43, 2.7, t) for x, t in ((15, "#6FC48A"), (24, "#6FC48A"), (33, k.line))) + k.r(42, 40, 12, 6, "M")

def ethernet(k):
    return k.under() + k.p("M8,8 H56 V48 L48,56 H8 Z", "M") + k.p("M15,48 V26 H22 V19 H42 V26 H49 V48 Z", "S") + "".join(k.r(20 + i * 5, 40, 2.8, 8, "Y") for i in range(5)) + k.r(15, 12, 5, 4, k.line) + k.r(44, 12, 5, 4, "#6FC48A")

def gamepad(k):
    return k.under() + k.p("M17,16 H47 Q56,18 60,42 Q61,54 53,54 Q48,53 43,44 H21 Q16,53 11,54 Q3,54 4,42 Q8,18 17,16 Z", "K", "#FFFFFF66", 1.3) + k.p("M17,24 H22 V29 H27 V34 H22 V39 H17 V34 H12 V29 H17 Z", "M") + k.o(47, 25, 3.2, "R") + k.o(47, 37, 3.2, "B") + k.o(41, 31, 3.2, "Y") + k.o(53, 31, 3.2, "E")

def cpu(k):
    pins = "".join(f"M{x},5 V59 " for x in (19, 27.6, 36.4, 45)) + "".join(f"M5,{y} H59 " for y in (19, 27.6, 36.4, 45))
    return k.p(pins, stroke="M", w=3.2) + k.r(12, 12, 40, 40, "K", 6, stroke="#FFFFFF55", w=1) + k.r(20, 20, 24, 24, "R", 4) + k.p("M26,26 H38 V38 H26 Z", "none", k.white, 2)

def ram(k):
    return k.under() + k.p("M4,18 H60 V44 H36 L33,41 L30,44 H4 Z", "E") + "".join(k.r(9 + i * 12.4, 23, 9, 13, "K", 0) for i in range(4)) + "".join(k.r(7 + i * 4.3, 41, 2.4, 6, "Y") for i in (0, 1, 2, 3, 4, 7, 8, 9, 10, 11))

# ------------------------------------------------------------------ people and doors
def user(k):
    return k.under(rx=22) + k.person(32, 5, 1.32, "R")

def users(k):
    return k.under(rx=24) + k.person(45, 5, 1.02, "K") + k.person(24, 11, 1.18, "R")

def accessibility(k):
    return k.o(32, 32, 28, "B", "#FFFFFF66", 1.2) + k.o(32, 16.5, 4.6, k.white) + k.p("M15,24 L28,26 H36 L49,24 V28.6 L38,31 V37 L43,52 H38 L32,39 L26,52 H21 L26,37 V31 L15,28.6 Z", k.white)

def padlock(k):
    return k.under(rx=18) + k.p("M20,30 V19 Q20,7 32,7 Q44,7 44,19 V30", stroke="M", w=6) + k.r(11, 27, 42, 31, "R", 7) + k.o(32, 40, 4.4, "#0A0B0D") + k.p("M30,41 H34 L35.4,50 H28.6 Z", "#0A0B0D")

def lockscreen(k):
    return k.screen("") + f'<g transform="translate(16 9.4) scale(.5)">{padlock(k)}</g>'

def firewall(k):
    s = k.under()
    for r in range(4):
        x = 5
        for w in ((17, 17, 17) if r % 2 == 0 else (8, 17, 17, 6.4)):
            s += k.r(x, 18 + r * 10, w, 8.6, "R" if (r + int(x)) % 3 else "M")
            x += w + 1.6
    return s + k.p("M32,2 Q42,12 39,20 Q44,18 44,13 Q53,24 47,34 Q42,43 32,43 Q22,43 18,34 Q14,24 23,15 Q24,20 27,21 Q25,10 32,2 Z", "Y", k.ink, 1.6) + k.p("M32,20 Q38,27 37,33 Q36,39 32,39 Q27,39 27,33 Q27,27 32,20 Z", "W")

def shield(k):
    return k.under(rx=16) + k.p("M32,4 L56,12 V31 Q56,49 32,60 Q8,49 8,31 V12 Z", "M") + k.p("M32,8.4 L52,15 V31 Q52,46 32,55.6 Q12,46 12,31 V15 Z", "R") + k.p("M21,31 L29,39 L43,23", stroke=k.white, w=5)

def bell(k):
    return k.under(rx=16) + k.p("M25,50 H39 Q38,59 32,59 Q26,59 25,50 Z", "M") + k.r(29.5, 3, 5, 7, "M") + k.p("M32,7 Q49,9 49,27 V39 L56,46 V50 H8 V46 L15,39 V27 Q15,9 32,7 Z", "R") + k.p("M21,38 V27 Q22,15 32,13", stroke="#FFFFFF", w=2.4, o=.5)

def language(k):
    return k.globe(25, 25, 21) + k.r(29, 29, 32, 31, "#0A0B0D", 7, o=.6) + k.r(30.6, 30.6, 28.8, 27.8, "R", 6) + f'<text x="45" y="52" text-anchor="middle" font-family="IBM Plex Sans Arabic,Noto Sans Arabic,sans-serif" font-weight="700" font-size="21" fill="{k.white}">ض</text>'

def startup(k):
    return k.o(32, 33, 27, "K", "#FFFFFF44", 1.2) + k.p("M21,20 A17.5,17.5 0 1 0 43,20", stroke="M", w=6) + k.r(28.5, 5, 7, 27, "R", 2)

def logout(k):
    return k.under() + k.p("M8,5 H40 V20 M40,44 V58 H8 V5", stroke="M", w=4) + k.p("M8,5 L27,12 V60 L8,58 Z", "K", "#FFFFFF44", 1) + k.o(22, 34, 2, "M") + k.p("M34,26 H46 V16 L62,32 L46,48 V38 H34 Z", "R")

def sleep(k):
    return k.p("M39,5 A27,27 0 1 0 59,43 A23,23 0 0 1 39,5 Z", "M") + k.p("M43,17 H57 L45,31 H58", stroke="R", w=4.4)

# ------------------------------------------------------------------ look and behaviour
def wand(k):
    star = lambda x, y, r, t: k.p(f"M{x},{y-r} L{x+r*.28},{y-r*.28} L{x+r},{y} L{x+r*.28},{y+r*.28} L{x},{y+r} L{x-r*.28},{y+r*.28} L{x-r},{y} L{x-r*.28},{y-r*.28} Z", t)
    return k.p("M5,53 L37,21 L44,28 L12,60 Z", "K", "#FFFFFF55", 1.1) + k.p("M33,25 L37,21 L44,28 L40,32 Z", "M") + star(45, 17, 15, "R") + star(20, 14, 8, "W") + star(53, 42, 8, "W")

def wallpaper(k):
    return k.screen(k.p("M6.4,45.6 V36 Q18,30 30,38 T57.6,34 V40.8 L52.8,45.6 Z", "K") + k.o(38, 27, 10, "R") + k.p("M22,45.6 L36,22 L48,45.6 Z", "#0A0B0D"))

def theme(k):
    s = "".join(k.r(28, 4, 15, 42, t, 3, stroke="#0A0B0D", w=1.2, extra=f'transform="rotate({a} 35.5 50)"') for a, t in ((-58, "W"), (-29, "B"), (0, "R")))
    return f'<g transform="translate(6 8)">{s}{k.o(35.5, 40.5, 2.4, "#0A0B0D")}</g>'

def icons_(k):
    return k.under() + k.r(5, 7, 25, 25, "R", 5) + k.o(47, 20, 13, "B") + k.p("M17,35 L30,57 H4 Z", "M") + k.p("M34,37 H60 V52 L54,58 H34 Z", "K", "#FFFFFF55", 1.2)

def pointer(k):
    return k.p("M9,3 L55,34 L34,37 L46,57 L37,61 L26,41 L11,55 Z", "#0A0B0D", o=.4) + k.p("M8,2 L54,33 L33,36 L45,56 L36,60 L25,40 L10,54 Z", "M", k.ink, 1.4) + k.p("M12,9 L25,37 L13,47.6 Z", "R")

def windows_(k):
    b = f'<g transform="translate(0 -2) scale(.72)">{k.window("")}</g>'
    return b + f'<g transform="translate(17 15) scale(.74)">{k.window(k.r(11, 24, 42, 26, "B"))}</g>'

def frame(k):
    return k.window(k.r(9, 22, 46, 29, "#FFFFFF", o=.05)) + k.r(5, 9, 54, 12, "R", 7) + k.p("M49,12.4 h5 l-1.6,4.8 h-5 Z M40,12.4 h5 l-1.6,4.8 h-5 Z", k.white)

def desktops(k):
    return "".join(k.r(4 + i % 2 * 29, 8 + i // 2 * 25, 27, 22, "M", 4) + k.r(6 + i % 2 * 29, 10 + i // 2 * 25, 23, 18, "R" if i == 0 else "S", 3) for i in range(4))

def dockbar(k):
    return k.screen("") + k.r(14, 33, 36, 10, "K", 3, stroke="#FFFFFF55", w=1) + "".join(k.r(17 + i * 8, 35, 6, 6, t, 1.5) for i, t in enumerate("RBMM"))

def activities(k):
    return "".join(k.r(x, y, 34, 34, t, 7, stroke="#0A0B0D", w=1.6) for x, y, t in ((25, 4, "K"), (15, 14, "B"), (5, 25, "R")))

def shortcut(k):
    return (k.under() + k.r(5, 8, 32, 30, "K", 5) + k.r(8, 8, 26, 23, "M", 4) + k.r(26, 27, 33, 31, "K", 5) + k.r(29, 27, 27, 24, "R", 4)
            + k.g("keyboard_command_key", 12.5, 11, 17, k.ink) + f'<text x="42.5" y="46" text-anchor="middle" font-family="Chakra Petch,sans-serif" font-weight="700" font-size="19" fill="{k.white}">S</text>')

def defaults(k):
    return k.r(6, 6, 24, 24, "B", 5) + k.r(34, 6, 24, 24, "K", 5) + k.r(6, 34, 24, 24, "K", 5) + k.p("M46,28 L51,39 L63,40 L54,48 L57,60 L46,54 L35,60 L38,48 L29,40 L41,39 Z", "R", k.ink, 1.6)

def filetype(k):
    return f'<g transform="translate(-8 0)">{k.paper(k.lines(18, 18, (18, 24, 14)))}</g>' + k.badge("link", "R", 34, 32, 28)

def night(k):
    return k.screen(k.p("M38,15 A13.5,13.5 0 1 0 44,35 A12,12 0 0 1 38,15 Z", "Y") + k.o(45, 19, 1.6, k.white) + k.o(50, 27, 1.2, k.white) + k.o(17, 20, 1.2, k.white))

def colours(k):
    seg = [("R", 0), ("Y", 60), ("E", 120), ("B", 180), ("K", 240), ("W", 300)]
    return "".join(k.p("M32,32 V4 A28,28 0 0 1 56.25,18 Z", t, "#0A0B0D", 1, extra=f'transform="rotate({a} 32 32)"') for t, a in seg) + k.o(32, 32, 10, "S", "M", 2.6)

def splash(k):
    return k.screen(k.mini(20, 14, 24) + k.r(20, 38.6, 24, 2.4, "#5A616C") + k.r(20, 38.6, 15, 2.4, k.line))

def edges(k):
    return k.screen(k.p("M10,14 H24 M10,14 V28", stroke="R", w=5) + k.p("M16,20 L38,30 L28,33 L25,42 Z", "W"))

def tabbox(k):
    return k.under() + "".join(k.r(x, y, w, h, t, 5, stroke="#0A0B0D", w=1.4) for x, y, w, h, t in ((3, 17, 26, 28, "K"), (35, 17, 26, 28, "K"), (15, 10, 34, 42, "M"))) + k.r(18, 14, 28, 34, "S", 3.6) + k.r(18, 14, 28, 6, "R", 0)

def rewind(k):
    """A clock going backwards: snapshots."""
    return (k.under(rx=16) + k.p("M12,17 A25,25 0 1 1 8,38", stroke="M", w=6.5) + k.p("M4,6 L24,12 L9,27 Z", "R") + k.o(33, 32, 15.5, "S") + k.p("M33,22 V32 L41,37", stroke=k.white, w=4) + k.o(33, 32, 2.6, "R"))

def welcome(k):
    return k.under() + k.r(6, 8, 52, 46, "K", 8, stroke="#FFFFFF55", w=1.2) + k.r(6, 8, 52, 9, "R", 8) + k.mini(18, 20, 28)

def service(k):
    return k.gear(26, 26, 21, "M", 8, None) + k.badge("play_arrow", "R", 34, 34, 28)

def privacy(k):
    return k.p("M3,32 Q17,11 32,11 Q47,11 61,32 Q47,53 32,53 Q17,53 3,32 Z", "W", "#0A0B0D", 1) + k.o(32, 32, 14.5, "R") + k.o(32, 32, 6.4, "#0A0B0D") + k.o(27, 26.6, 3, k.white)

def tools(k):
    return (k.p("M8,6 L18,16 L14,20 L4,10 Z", "M") + k.p("M14,16 L18,12 L38,34 L34,38 Z", "M") + k.p("M34,38 L42,30 L60,49 Q61,57 54,60 Z", "R")
            + k.p("M59,16 L50,20 L44,14 L48,5 Q34,4 34,18 L35,22 L7,48 Q3,56 10,60 L15,57 L42,29 Q58,32 59,16 Z", "M", k.ink, 1.2))

def briefcase(k):
    return k.under() + k.p("M23,17 V10 H41 V17", stroke="M", w=4.4) + k.r(5, 16, 54, 40, "K", 7, stroke="#FFFFFF55", w=1.2) + k.r(5, 31, 54, 5, "M") + k.r(26, 28, 12, 12, "R", 3)

def flask(k):
    return k.under(rx=18) + k.p("M24,6 H40 M27,6 V24 L11,53 Q10,58 15,58 H49 Q54,58 53,53 L37,24 V6", "#FFFFFF22", "M", 3.2) + k.p("M19.6,41 Q26,45 32,41 T44.4,41 L51,53.4 Q51,56 48,56 H16 Q13,56 13,53.4 Z", "R") + k.o(28, 34, 2.4, k.line) + k.o(35, 29, 1.7, k.line)

def cap(k):
    return k.under() + k.p("M14,30 V46 Q32,57 50,46 V30 Z", "K", "#FFFFFF44", 1) + k.p("M32,9 L62,25 L32,41 L2,25 Z", "M") + k.p("M32,25 L55,29 V46", stroke="R", w=3) + k.r(52, 45, 6.4, 11, "R")

def easel(k):
    return picture(k) + k.p("M33,48 L52,25 L59,31 L40,54 L32,57 Z", "R", k.ink, 1.4) + k.p("M52,25 L55,21 L62,27 L59,31 Z", "M")

def container(k):
    ribs = "".join(k.r(x, 25, 3, 26, "#0A0B0D", o=.36) for x in (10, 16, 22, 28))
    return (k.under() + k.p("M32,4 V8 M32,8 L11,19 M32,8 L53,19", stroke="#9BA1AB", w=2.2) + k.r(4, 19, 56, 37, "R", 0, stroke="#FFFFFF55", w=1.2) + k.r(4, 19, 56, 3, "M") + ribs
            + k.r(35, 25, 11, 27, mix(k.red, "#000000", .3)) + k.r(47.4, 25, 10, 27, mix(k.red, "#000000", .3)) + k.r(43, 25, 1.8, 27, "M") + k.r(49.4, 25, 1.8, 27, "M") + k.r(40, 37, 5, 3, "W") + k.r(49, 37, 5, 3, "W"))

def spell(k):
    return k.paper(f'<text x="30" y="31" text-anchor="middle" font-family="Chakra Petch,sans-serif" font-weight="700" font-size="18" fill="{k.ink}">Abc</text>' + k.p("M18,37 l3,3 l3,-3 l3,3 l3,-3 l3,3 l3,-3 l3,3", stroke=k.line, w=2)) + k.badge("check", "R", 34, 34, 27)

def link_phone(k):
    return f'<g transform="translate(-10 0)">{phone(k)}</g>' + k.badge("sync", "R", 34, 32, 28)

def feedback(k):
    return "".join(k.r(8 + i * 13, 58 - h, 9.6, h, t, 2) for i, (h, t) in enumerate(((16, "K"), (26, "M"), (37, "B"), (50, "R"))))

def about(k):
    return k.under(rx=16) + k.o(32, 31, 27, "B", "M", 2.6) + k.o(32, 18, 4, k.white) + k.p("M26,26 H36 V43 H40 V47.6 H25 V43 H29.6 V30.6 H26 Z", k.white)

def warning(k):
    return k.under(rx=22) + k.p("M32,4 L61,56 H3 Z", "Y", "#FFFFFF55", 1.2) + k.p("M29,21 H35 L34,40 H30 Z", k.ink) + k.o(32, 47, 3.2, k.ink)

def error(k):
    return k.under(rx=16) + k.p("M21,4 H43 L59,20 V42 L43,58 H21 L5,42 V20 Z", "R", "#FFFFFF66", 1.4) + k.p("M21,20 L43,42 M43,20 L21,42", stroke=k.white, w=6)

def question(k):
    return k.under(rx=16) + k.o(32, 31, 27, "K", "M", 2.6) + k.p("M22,24 Q22,14 32,14 Q42,14 42,23 Q42,29 32,33 V38", stroke=k.white, w=5.4) + k.o(32, 46, 3.6, "R")


# object -> the names it answers to. "apps" and "prefs" are drawn at every
# size; "things" only from 24 pixels up, because a tray or a toolbar asks
# for the same names and wants a single-colour glyph.
APPS = {
    writer: "libreoffice-writer", calc: "libreoffice-calc", impress: "libreoffice-impress", drawing: "libreoffice-draw", formula: "libreoffice-math", office: "libreoffice-startcenter libreoffice-main libreoffice",
    notebook: "org.kde.marknote marknote", keysafe: "keepassxc org.keepassxc.KeePassXC", studio: "com.obsproject.Studio obs", distant: "org.remmina.Remmina remmina krdc org.kde.krdc",
    files_safe: "kup", paint: "gimp",
    terminal_own: "sudosoc-terminal", terminal: "utilities-terminal org.kde.konsole konsole yakuake org.kde.yakuake xterm-color_48x48",
    rewind: "sudosoc-snapshot timeshift com.linuxmint.timeshift", welcome: "sudosoc-welcome", arsenal: "sudosoc-arsenal", settings_own: "sudosoc-settings", gears: "systemsettings preferences-system org.kde.systemsettings preferences-desktop preferences-other",
    monitor_graph: "sudosoc-monitor utilities-system-monitor org.kde.plasma-systemmonitor org.kde.ksysguard ksysguardd preferences-system-performance",
    board: "kinfocenter org.kde.kinfocenter hwinfo", bug: "org.kde.drkonqi drkonqi tools-report-bug applications-debugging", wallet: "kwalletmanager kwalletmanager2 org.kde.kwalletmanager5 wallet-open wallet-closed",
    key: "org.kde.kleopatra kleopatra kgpg preferences-desktop-cryptography preferences-desktop-user-password pinentry", firewall: "firewall-config preferences-security-firewall",
    folder_open: "system-file-manager org.kde.dolphin dolphin", notes: "accessories-text-editor kwrite org.kde.kwrite knotes", code: "kate org.kde.kate kdevelop org.kde.kdevelop",
    archive: "ark org.kde.ark utilities-file-archiver", calculator: "qalculate-qt qalculate accessories-calculator kcalc org.kde.kcalc", picture: "gwenview org.kde.gwenview graphics-viewer",
    reader: "okular org.kde.okular graphics-viewer-document", browser: "internet-web-browser web-browser konqueror falkon org.kde.falkon preferences-web-browser-shortcuts",
    mail: "org.mozilla.Thunderbird thunderbird internet-mail mail-client kmail org.kde.kmail", store: "plasmadiscover org.kde.discover muondiscover system-software-install",
    update: "system-software-update", partitions: "partitionmanager org.kde.partitionmanager preferences-system-disks", usage: "filelight org.kde.filelight disk-quota",
    search: "kfind org.kde.kfind krunner preferences-desktop-search preferences-desktop-baloo plasma-search baloo", nodes: "network-manager nm-connection-editor preferences-system-network preferences-system-network-connection",
    download: "qbittorrent org.qbittorrent.qBittorrent kget org.kde.kget ktorrent org.kde.ktorrent", usb: "usb-creator-kde", calendar: "office-calendar korganizer org.kde.korganizer view-calendar-holiday",
    contacts: "office-address-book kaddressbook", capture: "spectacle org.kde.spectacle accessories-screenshot-tool ksnapshot", help_: "help-browser system-help khelpcenter org.kde.khelpcenter",
    action: "system-run preferences-desktop-launch-feedback", music: "strawberry org.strawberrymusicplayer.strawberry elisa org.kde.elisa juk org.kde.juk", movie: "mpv dragonplayer org.kde.dragonplayer haruna org.kde.haruna",
    webcam: "kamoso org.kde.kamoso qv4l2 qvidcap", fonts: "kfontview preferences-desktop-font-installer org.kde.kfontview preferences-desktop-font", palette: "kvantum preferences-desktop-theme-applications",
    picker: "kcolorchooser org.kde.kcolorchooser", brush: "kolourpaint org.kde.kolourpaint", scanner: "skanlite org.kde.skanlite skanpage org.kde.skanpage", news: "akregator org.kde.akregator",
    chat: "konversation org.kde.konversation", emoji: "preferences-desktop-emoticons-app org.kde.plasma.emojier preferences-desktop-emoticons", log: "utilities-log-viewer ksystemlog org.kde.kjournaldbrowser preferences-log",
    book: "org.kde.arianna accessories-dictionary assistant", android: "waydroid", tiles: "sudosoc-open kmenuedit org.kde.kmenuedit preferences-desktop-menu-edit", wine: "wine winecfg winetricks", panes: "wine-windows-app",
    clock: "org.kde.kclock kclock kalarm org.kde.kalarm ktimer kronometer org.kde.kronometer clock-app preferences-system-time", zoom: "kmag sudosoc-inspect", speaker: "multimedia-volume-control kmix preferences-desktop-sound", character: "accessories-character-map kcharselect",
    database: "libreoffice-base kexi org.kde.kexi",
    printer: "cups",
    # small utilities that come with packages the desktop needs
    icons_: "designer", language: "linguist", cpu: "hwloc", router: "qdbusviewer", easel: "lighttable", activities: "klipper", tower: "xorg qemu",
}
PREFS = {
    display: "preferences-desktop-display preferences-desktop-display-randr", night: "preferences-desktop-display-nightcolor redshift-status-on", colours: "preferences-desktop-display-color preferences-desktop-color",
    mouse: "preferences-desktop-mouse", keyboard: "preferences-desktop-keyboard", touchpad: "preferences-desktop-touchpad", touchscreen: "preferences-desktop-touchscreen preferences-desktop-gestures-touch", tablet: "preferences-desktop-tablet",
    gamepad: "preferences-desktop-gaming", bluetooth: "preferences-system-bluetooth", proxy: "preferences-system-network-proxy", share: "knetattach preferences-system-network-share-windows preferences-system-network-share preferences-system-network-sharing preferences-system-network-server-share-windows",
    battery: "preferences-system-power-management", bell: "preferences-desktop-notification preferences-desktop-notification-bell", accessibility: "preferences-desktop-accessibility", shortcut: "preferences-desktop-keyboard-shortcut configure-shortcuts",
    lockscreen: "preferences-desktop-screensaver", language: "preferences-desktop-locale", users: "preferences-system-users", user: "preferences-desktop-user", cloud: "preferences-online-accounts",
    defaults: "preferences-desktop-default-applications", filetype: "preferences-desktop-filetype-association", startup: "preferences-system-startup", logout: "preferences-system-login system-log-out",
    service: "preferences-system-services preferences-system-session-services", splash: "preferences-system-splash", theme: "preferences-desktop-theme preferences-desktop-theme-global preferences-desktop-plasma-theme preferences-desktop-plasma", frame: "preferences-desktop-theme-windowdecorations",
    icons_: "preferences-desktop-icons", pointer: "preferences-desktop-cursors", wallpaper: "preferences-desktop-wallpaper", wand: "preferences-desktop-effects preferences-desktop-animations", windows_: "preferences-system-windows preferences-system-windows-actions preferences-system-windows-behavior preferences-system-windows-move",
    dockbar: "preferences-desktop-taskbar", desktops: "preferences-desktop-virtual", activities: "preferences-desktop-activities", tabbox: "preferences-system-tabbox", edges: "preferences-desktop-gestures-screenedges", feedback: "preferences-desktop-feedback", tools: "preferences-desktop-peripherals", shield: "preferences-security preferences-security-apparmor security-high-app",
    spell: "tools-check-spelling", link_phone: "preferences-kde-connect kdeconnect", container: "preferences-virtualization-container", tower: "preferences-virtualization-vm", privacy: "preferences-desktop-privacy", printer: "preferences-devices-printer", cpu: "preferences-devices-cpu",
    scanner: "preferences-devices-scanner", headphones: "preferences-desktop-multimedia", database: "preferences-system-backup",
}
EFFECTS = "blur contrast coverswitch cubeslide desktopgrid dialog-parent diminactive dimscreen eyeonscreen fade fadedesktop fadingpopups fallapart flipswitch frozenapp fullscreen glide highlightwindow invert kscreen login logout magiclamp magnifier maximize minimize mouseclick mousemark presentwindows resize scale scale-in screenedge screenshot showfps showpaint slide slideback slidingpopups squash startupfeedback thumbnailaside trackmouse translucency windowaperture wobblywindows zoom"
THINGS = {
    display: "video-display", tower: "computer", laptop: "computer-laptop", mouse: "input-mouse", keyboard: "input-keyboard input-keyboard-virtual", touchpad: "input-touchpad", tablet: "input-tablet", 
    printer: "printer printer-laser", scanner: "scanner", camera: "camera-photo", webcam: "camera-web camera-video", phone: "phone smartphone", android: "phone-android", headphones: "audio-headphones audio-headset", mic: "audio-input-microphone", speaker: "audio-speakers audio-card",
    disk: "drive-harddisk drive-harddisk-root", partitions: "drive-partition", usb: "drive-removable-media drive-removable-media-usb drive-removable-media-usb-pendrive media-flash", disc: "drive-optical media-optical media-optical-data media-optical-audio",
    bluetooth: "network-bluetooth", wifi: "network-wireless", router: "network-wireless-hotspot network-modem", ethernet: "network-wired network-card", server: "network-server", cpu: "cpu device-cpu", ram: "media-flash-memory-stick memory device-memory",
    clock: "clock", lockscreen: "system-lock-screen", users: "system-users", user: "user-identity user-info", startup: "system-shutdown", sleep: "system-suspend system-hibernate", update: "system-reboot",
    shield: "security-high", padlock: "object-locked dialog-password", firewall: "security-medium", warning: "dialog-warning security-low", error: "dialog-error", about: "dialog-information documentinfo help-about", question: "dialog-question",
    package: "package-new", action: "media-playback-start-app",
    tiles: "applications-all applications-other", tools: "applications-utilities applications-accessories", code: "applications-development", browser: "applications-internet applications-network", easel: "applications-graphics",
    movie: "applications-multimedia", briefcase: "applications-office", gears: "applications-system", gamepad: "input-gaming input-gamepad applications-games", flask: "applications-science applications-education-science", cap: "applications-education",
    help_: "help-contents",
}


def names(table):
    return ((fn, n) for fn, ns in table.items() for n in ns.split())
