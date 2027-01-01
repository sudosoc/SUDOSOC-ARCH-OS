#!/usr/bin/env python3
"""
The Plasma side: panel and popup shapes, window frames, colour scheme.

  gen_plasma.py <palette.json> <datadir>       e.g. /usr/share

Two paths matter here and both have been wrong before. Plasma reads
styles from <datadir>/plasma/desktoptheme, not <datadir>/desktoptheme;
and Aurorae asks for a button's "active-center", so an element called
plain "active" is a button that is there and draws nothing.
"""
import json
import sys
from pathlib import Path
from core import FORM, load, mix, rgb, rgbs, write
from nine import Sheet

HINT = '<rect id="{0}" x="{1}" y="{2}" width="{3}" height="{4}" fill="#f0f" fill-opacity="0.01"/>'


def hints(s, prefix="", **kw):
    """Size hints are elements whose size is the message."""
    for k, v in kw.items():
        side, what = k.split("_")
        w, h = (v, 6) if side in ("left", "right") else (6, v)
        s.items.append(HINT.format(f"{prefix}hint-{side}-{what}", 120, s.y, max(w, .01), max(h, .01)))
        s.y += h + 4


def margins(s, prefix, l, t=None, r=None, b=None):
    t = l if t is None else t
    r = l if r is None else r
    b = t if b is None else b
    hints(s, prefix, left_margin=l, top_margin=t, right_margin=r, bottom_margin=b)


def shadow(s, n=20, a=.42, k=0):
    """A soft edge outside the pane. Where the pane is round the shadow is too: a
    corner reaches k under it, which the margins below do not count."""
    x0, y0, mid, w = 4, s.y, 24, n + k
    stops = lambda at: "".join(f'<stop offset="{at + (1 - at) * t:.4f}" stop-color="#000" stop-opacity="{a * v:.3f}"/>' for t, v in ((0, 1), (.2, .58), (.45, .25), (.7, .08), (1, 0)))
    s.items.append("<defs>" + "".join(f'<linearGradient id="g{i}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">{stops(0)}</linearGradient>'
                                      for i, x1, y1, x2, y2 in (("t", 0, 1, 0, 0), ("b", 0, 0, 0, 1), ("l", 1, 0, 0, 0), ("r", 0, 0, 1, 0)))
                   + "".join(f'<radialGradient id="g{i}" gradientUnits="userSpaceOnUse" cx="{cx}" cy="{cy}" r="{w}"><stop offset="{max(0, k / w - .001):.4f}" stop-color="#000" stop-opacity="0"/>{stops(k / w)}</radialGradient>'
                             for i, cx, cy in (("tl", w, w), ("tr", 0, w), ("bl", w, 0), ("br", 0, 0))) + "</defs>")
    for id_, x, y, bw, bh, g in (
            ("topleft", 0, 0, w, w, "tl"), ("top", w, 0, mid, n, "t"), ("topright", w + mid, 0, w, w, "tr"),
            ("left", 0, w, n, mid, "l"), ("right", w + mid + k, w, n, mid, "r"),
            ("bottomleft", 0, w + mid, w, w, "bl"), ("bottom", w, w + mid + k, mid, n, "b"),
            ("bottomright", w + mid, w + mid, w, w, "br")):
        s.items.append(f'<g id="shadow-{id_}" transform="translate({x0+x} {y0+y})"><rect width="{bw}" height="{bh}" fill="url(#g{g})"/></g>')
    s.items.append(f'<rect id="shadow-center" x="{x0+w}" y="{y0+w}" width="{mid}" height="{mid}" fill="#000" fill-opacity="0"/>')
    s.y += 2 * w + mid + 6
    margins(s, "shadow-", n)


def surface(c, op, cut=FORM["rw"], pad=8, m=FORM["rw"] + 2, more=None, near=None, bare=False):
    """Popups, the dock, notifications: a pane of glass."""
    s = Sheet()
    fill = mix(c["bg"], c["surface"], .45)
    s.items.append("")
    s.box("X", m, fill, None if bare else c["rim"], cut, op=op, lop=.75, center="X-center")
    s.items = [i.replace('id="X-', 'id="') for i in s.items]
    s.box("mask", m, "#000000", None, cut, center="mask-center")
    margins(s, "", pad)
    shadow(s, k=near or cut, a=.42 if int(c["bg"][1:3], 16) < 128 else .20)
    s.element("hint-tile-center", 6, 6, "")
    if more:
        more(s)
    return s.svg()


# How solid a pane is: where something blurs behind it, where nothing does.
FOLDERS = (("", .92), ("translucent/", FORM["glass"]), ("solid/", 1), ("opaque/", 1))


# A pane cannot be lower than its two corners. The bar has to come down to 24
# pixels, so its corners are the ones that still fit there.
BAR = 12


# What a popup can be made of: how solid where nothing blurs behind it, and where
# something does. Its corners, and the colour of its edge.
MADE = {"clear": (.80, .52), "glass": (.92, FORM["glass"]), "smoke": (.96, .88), "solid": (1, 1)}
CORNERS = {"sharp": 3, "soft": FORM["rb"] + 1, "round": FORM["rw"], "very": 30}
EDGES = ("line", "bright", "red", "none")


def dock(c, root, shape, tint, solid, mark, pane="glass", corner="round", edge="line"):
    """The dock, the bar and the popups in a user's own shape: files that stand
    before the theme's, under <root>/plasma/desktoptheme/sudosoc."""
    k = CORNERS[corner]
    c = {**c, "rim": {"bright": mix(c["rim"], c["text"], .55), "red": c["line"]}.get(edge, c["rim"])}
    d = Path(root) / "plasma/desktoptheme/sudosoc"
    no = edge == "none"
    for folder, op in FOLDERS:
        op = op if folder in ("solid/", "opaque/") else MADE[pane][folder == "translucent/"]
        write(d / f"{folder}widgets/panel-background.svg", surface(c, op, pad=4, near=16, more=lambda s: (bar_panel(s, c, op, min(BAR, k), no), dock_panel(s, c, shape, tint, solid, no))))
        for n in ("dialogs/background", "widgets/background"):
            write(d / f"{folder}{n}.svg", surface(c, op, cut=k, m=k + 2, bare=no))
        write(d / f"{folder}widgets/tooltip.svg", surface(c, max(op, .9), cut=min(k, FORM["rb"]), pad=6, m=11, bare=no))
    write(d / "widgets/tasks.svg", tasks(c, mark))


def bar_panel(s, c, op, k=BAR, bare=False):
    """The bar along the top: the same glass, on corners of its own size."""
    s.box("north", BAR, mix(c["bg"], c["surface"], .45), None if bare else c["rim"], k, op=op, lop=.75, center="north-center")
    margins(s, "north-", 2)
    s.box("mask-north", BAR, "#000000", None, k, center="mask-north-center")


def dock_panel(s, c, shape="round", tint="theme", solid=74, bare=False):
    """The dock's own background, added to a sheet: pieces for panels at the
    bottom, beside the plain ones that every other panel uses.
    shape is round, pill, flat, line or bare."""
    op = solid / 100
    k = {"round": FORM["rw"], "pill": 24, "plate": FORM["rw"]}.get(shape, 0)
    m = max(k, 8)
    fill = {"theme": mix(c["bg"], c["surface"], .45), "ink": "#050608", "deep": mix(c["deep"], c["bg"], .35), "blood": mix(c["accent"], c["bg"], .55)}[tint]
    edge = c["rim"]
    if shape in ("line", "bare"):
        # Nothing but, for one of them, a red line along the foot.
        x0, y0, mid = 4, s.y, 24
        for n, x, y, w, h in (("topleft", 0, 0, m, m), ("top", m, 0, mid, m), ("topright", m + mid, 0, m, m), ("left", 0, m, m, mid), ("center", m, m, mid, mid), ("right", m + mid, m, m, mid),
                              ("bottomleft", 0, m + mid, m, m), ("bottom", m, m + mid, mid, m), ("bottomright", m + mid, m + mid, m, m)):
            body = f'<rect y="{h - 2}" width="{w}" height="2" fill="{c["line"]}"/>' if shape == "line" and n == "bottom" else ""
            s.items.append(f'<g id="south-{n}" transform="translate({x0+x} {y0+y})"><rect width="{w}" height="{h}" fill="#000" fill-opacity="0"/>{body}</g>')
        s.y += 2 * m + mid + 6
    else:
        s.box("south", m, fill, edge if k and not bare else None, k, op=op, lop=.75, center="south-center")
    margins(s, "south-", 4)
    # On X11 the panel is cut to what is drawn, and that would leave the line alone.
    if shape != "bare":
        s.box("mask-south", m, "#000000", None, k, center="mask-south-center")


def foot(s, name, side, m, colour, w):
    """A round stroke in the middle of one side of the box drawn last."""
    k = next(i for i in range(len(s.items) - 1, -1, -1) if s.items[i].startswith(f'<g id="{name}-{side}"'))
    x, y, a, b = {"bottom": (0, m - w - 1, 24, w), "top": (0, 1, 24, w), "left": (1, 0, w, 24), "right": (m - w - 1, 0, w, 24)}[side]
    s.items[k] = s.items[k].removesuffix("</g>") + f'<rect x="{x}" y="{y}" width="{a}" height="{b}" rx="{w / 2:g}" fill="{colour}"/></g>'


def tasks(c, dock="line"):
    """dock: how a program on the dock shows that it runs - line frame block none."""
    s = Sheet()
    ln, dp, s2, tx = c["line"], c["sel"], c["surface2"], c["text"]
    side = {"south": "bottom", "north": "top", "west": "left", "east": "right"}
    for pre in ("", "south", "north", "west", "east"):
        p = pre + "-" if pre else ""
        e = side.get(pre, "bottom")
        kw = dict(cut=FORM["rb"])
        for st, f, op, bar in (
                ("normal", s2, .0, (mix(c["muted"], s2, .35), 2)),
                ("minimized", s2, .0, None),
                ("hover", mix(s2, tx, .10), .85, (c["muted"], 2)),
                ("focus", mix(s2, tx, .10), .85, (ln, 3)),
                ("attention", c["accent"], .85, (ln, 3)),
                ("progress", dp, .95, None)):
            n, rim = f"{p}{st}", None
            if pre == "south" and dock != "line":
                rim = {"normal": mix(c["muted"], s2, .35), "focus": ln, "attention": ln}.get(st) if dock == "frame" else None
                op = {"block": {"normal": .8, "focus": 1}, "none": {"focus": 0}}.get(dock, {}).get(st, op)
                f, bar = c["accent"] if dock == "block" and st == "focus" else f, None
            s.box(n, 16, f, rim, op=op, center=f"{n}-center", **kw)
            if bar:                          # a short stroke under it, not a line from side to side
                foot(s, n, e, 16, *bar)
        margins(s, f"{p}normal-", 5)
    for g in ("north", "south", "east", "west"):
        s.element(f"group-expander-{'top' if g=='north' else 'bottom' if g=='south' else 'right' if g=='east' else 'left'}",
                  10, 6, f'<path d="M1,1 L5,5 L9,1" fill="none" stroke="{tx}" stroke-width="1.6"/>')
    return s.svg()


def edge_of(c):
    """Round what is chosen."""
    return mix(c["line"], c["sel"], .35)


def viewitem(c):
    s = Sheet()
    dp, tx = c["sel"], c["text"]
    for n, f, op, e in (("normal", dp, 0, None), ("hover", c["near"], .8, None),
                        ("selected", dp, .9, edge_of(c)), ("selected+hover", mix(dp, tx, .10), .95, edge_of(c))):
        s.box(n, 10, f, e, FORM["rb"], op=op, lop=.8, center=f"{n}-center")
    s.element("hint-tile-center", 6, 6, "")
    return s.svg()


def listitem(c):
    s = Sheet()
    for n, f, op, e in (("normal", c["surface"], 0, None), ("hover", c["near"], .8, None),
                        ("pressed", c["sel"], .95, edge_of(c)),
                        ("section", c["surface2"], .5, None)):
        s.box(n, 10, f, e, FORM["rb"], op=op, center=f"{n}-center")
        margins(s, f"{n}-", 6, 4)
    s.element("separator", 40, 1, f'<rect width="40" height="1" fill="{c["border"]}" fill-opacity=".6"/>')
    return s.svg()


def button(c):
    s = Sheet()
    s2, bd, ln, tx, ac = c["surface2"], c["border"], c["line"], c["text"], c["accent"]
    for n, f, line, op in (("normal", s2, bd, 1), ("hover", s2, ln, 0), ("focus", s2, ln, 0),
                           ("pressed", mix(ac, c["bg"], .2), ln, 1),
                           ("toolbutton-hover", mix(s2, tx, .08), None, .9),
                           ("toolbutton-focus", s2, ln, 0),
                           ("toolbutton-pressed", c["sel"], None, 1)):
        s.box(n, 10, f, line, FORM["rb"], op=op, lop=.8, center=f"{n}-center")
        margins(s, f"{n}-", 6, 4)
    s.box("mask-normal", 10, "#000000", None, FORM["rb"], center="mask-normal-center")
    s.element("normal-hint-compose-over-border", 6, 6, "")
    return s.svg()


def lineedit(c):
    s = Sheet()
    v = mix(c["bg"], c["surface"], .2)
    for n, f, line, op in (("base", v, c["border"], 1), ("hover", v, c["muted"], 0),
                           ("focus", v, c["line"], 0), ("focusframe", v, c["line"], 0)):
        s.box(n, 10, f, line, FORM["rb"], op=op, center=f"{n}-center")
        margins(s, f"{n}-", 6, 4)
    s.element("hint-focus-over-base", 6, 6, "")
    return s.svg()


def heading(c):
    s = Sheet()
    f = mix(c["bg"], c["surface"], .1)
    s.box("header", 6, f, None, 0, op=.75, center="header-center", edge={"bottom": (c["border"], 1)})
    s.box("footer", 6, f, None, 0, op=.75, center="footer-center", edge={"top": (c["border"], 1)})
    margins(s, "", 6)
    return s.svg()


def tabbar(c):
    s = Sheet()
    for d in ("north", "south", "west", "east"):
        n = f"{d}-active-tab"
        s.box(n, 10, c["sel"], edge_of(c), FORM["rb"], op=.85, center=f"{n}-center")
        margins(s, f"{n}-", 5)
    return s.svg()


def menubaritem(c):
    s = Sheet()
    for n, f, op in (("normal", c["near"], 0), ("hover", c["near"], .9), ("pressed", c["sel"], .95)):
        s.box(n, 9, f, None, 8, op=op, center=f"{n}-center")
        margins(s, f"{n}-", 7, 3)
    return s.svg()


def slider(c):
    s = Sheet()
    s.box("groove", 3, mix(c["surface2"], c["text"], .14), None, 3, center="groove-center")
    s.box("groove-highlight", 3, c["accent"], None, 3, center="groove-highlight-center")
    for o in ("horizontal", "vertical"):
        for st, f in (("handle", "#F4F1EA"), ("hover", "#FFFFFF"), ("focus", "#FFFFFF")):
            s.element(f"{o}-slider-{st}", 18, 18, f'<circle cx="9" cy="9" r="8" fill="{f}" stroke="{c["accent"]}" stroke-width="1"/>')
        s.element(f"{o}-slider-shadow", 18, 18, "")
    s.element("hint-handle-size", 18, 18, "")
    return s.svg()


def meter(c, vertical=False):
    s = Sheet()
    s.box("bar-inactive", 3, mix(c["surface2"], c["text"], .14), None, 3, center="bar-inactive-center")
    s.box("bar-active", 3, c["accent"], None, 3, center="bar-active-center")
    s.element("hint-bar-size", 6, 6, "")
    return s.svg()


def switch(c):
    s = Sheet()
    s.box("inactive", 11, mix(c["surface2"], c["text"], .10), mix(c["border"], c["muted"], .3), 11, center="inactive-center", mid=16)
    s.box("active", 11, c["accent"], c["line"], 11, center="active-center", mid=16)
    for n, f in (("handle", "#F4F1EA"), ("handle-hover", "#FFFFFF"), ("handle-focus", "#FFFFFF"), ("handle-pressed", "#FFFFFF")):
        s.element(n, 22, 22, f'<circle cx="11" cy="11" r="8" fill="{f}"/>')
    s.element("handle-shadow", 22, 22, "")
    s.element("hint-bar-size", 40, 22, "")
    return s.svg()


def checks(c):
    s = Sheet()
    s.element("checkbox", 16, 16, f'<path d="M3,8.2 L6.6,11.8 L13,4.4" fill="none" stroke="{c["line"]}" stroke-width="2.4"/>')
    s.element("radiobutton", 16, 16, f'<circle cx="8" cy="8" r="4" fill="{c["line"]}"/>')
    return s.svg()


def busy(c):
    s = Sheet()
    # two arcs and a gap, turning: the ring from the boot screen
    for p, n in (("", 64), ("22-22-", 22), ("16-16-", 16)):
        r, w = n * .40, n * .085
        h = n / 2
        body = (f'<circle cx="{h}" cy="{h}" r="{r}" fill="none" stroke="{c["border"]}" stroke-width="{w*.6}"/>'
                f'<path d="M{h},{h-r} A{r},{r} 0 0 1 {h+r},{h}" fill="none" stroke="{c["line"]}" stroke-width="{w}"/>'
                f'<path d="M{h},{h+r} A{r},{r} 0 0 1 {h-r*.7071},{h+r*.7071}" fill="none" stroke="{c["text"]}" stroke-width="{w}"/>')
        s.element(f"{p}busywidget", n, n, body)
    s.element("stopped", 64, 64, "")
    s.element("hint-rotation-angle", 6, 6, "")
    return s.svg()


def pager(c):
    s = Sheet()
    s.box("normal", 7, c["surface2"], c["border"], 6, op=.8, center="normal-center")
    s.box("hover", 7, c["surface2"], c["muted"], 6, center="hover-center")
    s.box("active", 7, c["sel"], c["line"], 6, center="active-center")
    return s.svg()


def scrollbar(c):
    s = Sheet()
    for o in ("horizontal", "vertical"):
        s.box(f"background-{o}", 2, None, None, 0, center=f"background-{o}-center")
    for n, f in (("slider", c["border"]), ("mouseover-slider", c["muted"]), ("sunken-slider", c["line"])):
        s.box(n, 4, f, None, 4, center=f"{n}-center")
    s.element("hint-scrollbar-size", 8, 8, "")
    return s.svg()


def line(c):
    s = Sheet()
    s.element("horizontal-line", 40, 1, f'<rect width="40" height="1" fill="{c["border"]}" fill-opacity=".7"/>')
    s.element("vertical-line", 1, 40, f'<rect width="1" height="40" fill="{c["border"]}" fill-opacity=".7"/>')
    return s.svg()


def desktoptheme(root, t):
    c, d = t["colors"], root / "plasma/desktoptheme/sudosoc"
    write(d / "metadata.json", json.dumps({
        "KPlugin": {"Id": "sudosoc", "Name": "SUDOSOC", "Version": "2.0",
                    "Description": f"SUDOSOC ARCH OS - {t['name']}",
                    "Authors": [{"Name": "SUDOSOC"}], "License": "MIT",
                    "Website": "https://github.com/sudosoc/SUDOSOC-ARCH-OS"},
        "X-Plasma-API": "5.0"}, indent=2))
    write(d / "plasmarc", "[Wallpaper]\ndefaultWallpaperTheme=SUDOSOC-blood-moon\n"
          "defaultFileSuffix=.jpg\ndefaultWidth=3840\ndefaultHeight=2160\n\n"
          "[AdaptiveTransparency]\nenabled=true\n\n[BlurBehindEffect]\nenabled=true\n")
    # Panels carry their own text colours, so they stay readable even if
    # the account's colour scheme is set to something else.
    write(d / "colors", colours(t))
    for folder, op in FOLDERS:
        write(d / f"{folder}dialogs/background.svg", surface(c, op))
        write(d / f"{folder}widgets/background.svg", surface(c, op))
        write(d / f"{folder}widgets/panel-background.svg", surface(c, op, pad=4, near=16, more=lambda s: (bar_panel(s, c, op), dock_panel(s, c))))
        write(d / f"{folder}widgets/tooltip.svg", surface(c, max(op, .9), cut=FORM["rb"], pad=6, m=11))
    for n, f in (("tasks", tasks), ("viewitem", viewitem), ("listitem", listitem), ("button", button),
                 ("lineedit", lineedit), ("plasmoidheading", heading), ("tabbar", tabbar),
                 ("menubaritem", menubaritem), ("slider", slider), ("bar_meter_horizontal", meter),
                 ("bar_meter_vertical", meter), ("switch", switch), ("checkmarks", checks),
                 ("busywidget", busy), ("pager", pager), ("scrollbar", scrollbar), ("line", line)):
        write(d / f"widgets/{n}.svg", f(c))


# --------------------------------------------------------- window frames

def aurorae(root, t):
    c, d = t["colors"], root / "aurorae/themes/SUDOSOC"
    P, T, B = 22, 34, 1                      # shadow, title bar, border
    s = Sheet()
    x0, mid = 4, 24
    sh = []
    for k, a in (("a", .60), ("i", .32)):
        st = (f'<stop offset="0" stop-color="#000" stop-opacity="{a}"/><stop offset=".4" stop-color="#000" stop-opacity="{a*.3:g}"/>'
              '<stop offset="1" stop-color="#000" stop-opacity="0"/>')
        for n, v in (("t", "0,1,0,0"), ("b", "0,0,0,1"), ("l", "1,0,0,0"), ("r", "0,0,1,0")):
            x1, y1, x2, y2 = v.split(",")
            sh.append(f'<linearGradient id="{k}{n}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">{st}</linearGradient>')
        for n, cx, cy in (("tl", P, P), ("tr", 0, P), ("bl", P, 0), ("br", 0, 0)):
            sh.append(f'<radialGradient id="{k}{n}" gradientUnits="userSpaceOnUse" cx="{cx}" cy="{cy}" r="{P}">{st}</radialGradient>')

    def frame(pre, k, fill, edge, cutline, maxi=False):
        p, y0, L = (0 if maxi else P), s.y, (0 if maxi else P + B)
        top = p + T

        def g(id_, x, y, w, h, body):
            if w and h:
                s.items.append(f'<g id="{pre}-{id_}" transform="translate({x0+x} {y0+y})">'
                               f'<rect width="{w}" height="{h}" fill="#000" fill-opacity="0"/>{body}</g>')
        R = lambda x, y, w, h, f, o=1: f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{f}"' + (f' fill-opacity="{o}"' if o != 1 else "") + '/>'
        g("top", L, 0, mid, top, (R(0, 0, mid, P, f"url(#{k}t)") if p else "") + R(0, p, mid, T, fill)
          + R(0, p, mid, 1, edge) + R(0, top - 1, mid, 1, mix(edge, fill, .55)))
        g("center", L, top, mid, mid, R(0, 0, mid, mid, fill))
        if maxi:
            s.y += top + mid + 8
            return
        # The corner slices are as wide as the shadow plus the border, so
        # the cut is drawn into the shadow's own room.
        W = L
        g("topleft", 0, 0, W, top,
          R(0, 0, P, P, f"url(#{k}tl)") + R(P, 0, B, P, f"url(#{k}t)") + R(0, P, P, T, f"url(#{k}l)") + R(P, P, B, T, edge))
        g("topright", L + mid, 0, W, top,
          f'<g transform="translate({B} 0)">' + R(0, 0, P, P, f"url(#{k}tr)") + R(0, P, P, T, f"url(#{k}r)") + '</g>'
          + R(0, P, B, T, edge) + R(0, 0, B, P, f"url(#{k}t)"))
        g("left", 0, top, W, mid, R(0, 0, P, mid, f"url(#{k}l)") + R(P, 0, B, mid, edge))
        g("right", L + mid, top, W, mid, f'<g transform="translate({B} 0)">' + R(0, 0, P, mid, f"url(#{k}r)") + '</g>' + R(0, 0, B, mid, edge))
        yb = top + mid
        g("bottomleft", 0, yb, W, P + B, f'<g transform="translate(0 {B})">' + R(0, 0, P, P, f"url(#{k}bl)") + '</g>' + R(0, 0, P, B, f"url(#{k}l)") + R(P, 0, B, B, edge) + R(P, B, B, P, f"url(#{k}b)"))
        g("bottom", L, yb, mid, P + B, f'<g transform="translate(0 {B})">' + R(0, 0, mid, P, f"url(#{k}b)") + '</g>' + R(0, 0, mid, B, edge))
        g("bottomright", L + mid, yb, W, P + B, f'<g transform="translate({B} {B})">' + R(0, 0, P, P, f"url(#{k}br)") + '</g>' + R(0, 0, B, B, edge) + R(0, B, B, P, f"url(#{k}b)") + R(B, 0, P, B, f"url(#{k}r)"))
        s.y += yb + P + B + 8

    act, ina = mix(c["bg"], c["surface"], .45), mix(c["surface"], c["bg"], .25)
    frame("decoration", "a", act, mix(c["border"], c["line"], .28), c["line"])
    frame("decoration-inactive", "i", ina, mix(c["border"], ina, .45), c["border"])
    frame("decoration-maximized", "a", act, act, None, True)
    frame("decoration-maximized-inactive", "i", ina, ina, None, True)
    write(d / "decoration.svg", s.svg(f"<defs>{''.join(sh)}</defs>"))

    # Buttons lean the way the slash leans.
    G = {"minimize": "M9,14.5 H17", "maximize": "M10.5,6.5 H18 L15.5,14.5 H8 Z",
         "restore": "M12,6 H19 L17,12 M9.5,8.5 H16 L14,15 H7.5 Z",
         "close": "M10,6.5 L16,14.5 M17.5,6.5 L8.5,14.5",
         "alldesktops": "M13,7 L16.5,10.5 L13,14 L9.5,10.5 Z",
         "keepabove": "M9,13 L13,8.5 L17,13", "keepbelow": "M9,8.5 L13,13 L17,8.5",
         "shade": "M9,7 H18 M9,14 L13,10 L17,14", "help": "M10,8 L13,6 L16,8 L13,11 V12.5 M13,14.5 V15.5"}
    lean = "M7,1 H25 L19,20 H1 Z"
    for n, g in G.items():
        b = Sheet(80)
        hot = c["accent"] if n == "close" else c["deep"]
        for st, bg, bgo, fg in (
                ("active", hot if n == "close" else c["surface2"], .9 if n == "close" else .9, c["text"]),
                ("inactive", c["surface2"], .5, c["muted"]),
                ("hover", mix(hot, "#FFFFFF", .16), 1, "#FFFFFF"),
                ("hover-inactive", mix(hot, "#FFFFFF", .16), 1, "#FFFFFF"),
                ("pressed", mix(hot, "#000000", .3), 1, "#FFFFFF"),
                ("pressed-inactive", mix(hot, "#000000", .3), 1, "#FFFFFF"),
                ("deactivated", c["surface2"], .25, c["border"]),
                ("deactivated-inactive", c["surface2"], .25, c["border"])):
            b.element(f"{st}-center", 26, 21,
                      f'<path d="{lean}" fill="{bg}" fill-opacity="{bgo}"/>'
                      f'<path d="{g}" fill="none" stroke="{fg}" stroke-width="1.6"/>')
        write(d / f"{n}.svg", b.svg())
    write(d / "metadata.desktop", "[Desktop Entry]\nName=SUDOSOC\nComment=SUDOSOC ARCH OS window frame\n"
          "X-KDE-PluginInfo-Author=SUDOSOC\nX-KDE-PluginInfo-Name=SUDOSOC\n"
          "X-KDE-PluginInfo-Version=2.0\nX-KDE-PluginInfo-License=MIT\n")
    write(d / "metadata.json", json.dumps({"KPlugin": {"Id": "SUDOSOC", "Name": "SUDOSOC", "Version": "2.0", "License": "MIT"}}, indent=2))
    write(d / "SUDOSOCrc", f"""[General]
ActiveTextColor={rgbs(c['text'])},255
InactiveTextColor={rgbs(c['muted'])},255
UseTextShadow=false
TitleAlignment=Center
TitleVerticalAlignment=Center
Animation=120
DecorationPosition=0
LeftButtons=M
RightButtons=IAX
Shadow=true

[Layout]
BorderLeft={B}
BorderRight={B}
BorderBottom={B}
TitleEdgeTop=4
TitleEdgeBottom=4
TitleEdgeLeft=8
TitleEdgeRight=8
TitleEdgeTopMaximized=4
TitleEdgeBottomMaximized=4
TitleEdgeLeftMaximized=8
TitleEdgeRightMaximized=6
TitleBorderLeft=8
TitleBorderRight=8
TitleHeight=26
ButtonWidth=26
ButtonHeight=21
ButtonSpacing=3
ButtonMarginTop=2
ExplicitButtonSpacer=10
PaddingLeft={P}
PaddingRight={P}
PaddingTop={P}
PaddingBottom={P}
""")


# --------------------------------------------------------- colour scheme

def writing(t):
    """The colours of text in Kate, KWrite and whatever else shows code in KDE's
    way. They take the theme whose page is the colour of ours, so it has to be it."""
    c, dark = t["colors"], t["dark"]
    lean = lambda h: mix(h, c["text"], .25) if dark else mix(h, "#000000", .25)
    red, blue, green, amber = lean(c["line"]), lean(c["link"]), lean(c["success"]), lean(c["warning"])
    inks = {"Normal": c["text"], "Keyword": red, "Function": blue, "Variable": c["text"], "ControlFlow": red, "Operator": c["text"], "BuiltIn": blue, "Extension": blue,
            "Preprocessor": amber, "Attribute": blue, "Char": green, "SpecialChar": amber, "String": green, "VerbatimString": green, "SpecialString": green, "Import": red,
            "DataType": blue, "DecVal": amber, "BaseN": amber, "Float": amber, "Constant": amber, "Comment": c["muted"], "Documentation": c["muted"], "Annotation": amber,
            "CommentVar": c["muted"], "RegionMarker": c["muted"], "Information": blue, "Warning": amber, "Alert": c["error"], "Others": green, "Error": c["error"]}
    styles = {k: {"text-color": v, "selected-text-color": c["seltext"]} for k, v in inks.items()}
    for k in ("Keyword", "ControlFlow", "Alert"):
        styles[k]["bold"] = True
    styles["Error"]["underline"] = True
    bg, soft = mix(c["bg"], c["surface"], .35), c["surface2"]
    edit = {"BackgroundColor": bg, "TextSelection": c["sel"], "CurrentLine": c["surface"], "SearchHighlight": mix(bg, c["warning"], .45), "ReplaceHighlight": mix(bg, c["success"], .45),
            "BracketMatching": mix(bg, c["line"], .35), "TabMarker": c["border"], "SpellChecking": c["error"], "IndentationLine": c["border"], "IconBorder": bg, "CodeFolding": soft,
            "LineNumbers": c["muted"], "CurrentLineNumber": c["text"], "WordWrapMarker": c["border"], "ModifiedLines": c["warning"], "SavedLines": c["success"], "Separator": c["border"],
            "MarkBookmark": c["link"], "MarkBreakpointActive": c["error"], "MarkBreakpointReached": c["warning"], "MarkBreakpointDisabled": c["muted"], "MarkExecution": c["muted"],
            "MarkWarning": c["warning"], "MarkError": c["error"], "TemplateBackground": c["surface"], "TemplatePlaceholder": mix(bg, c["success"], .3),
            "TemplateFocusedPlaceholder": mix(bg, c["success"], .45), "TemplateReadOnlyPlaceholder": mix(bg, c["error"], .3)}
    return json.dumps({"metadata": {"copyright": ["SPDX-FileCopyrightText: SUDOSOC"], "license": "SPDX-License-Identifier: MIT", "name": f"SUDOSOC {t['name']}", "revision": 1},
                       "text-styles": styles, "editor-colors": edit, "custom-styles": {}}, indent=1) + "\n"


def colours(t):
    c = t["colors"]
    view = mix(c["bg"], c["surface"], .35)

    def block(name, bg, fg=None, alt=None):
        fg = fg or c["text"]
        return (f"[Colors:{name}]\nBackgroundNormal={rgbs(bg)}\nBackgroundAlternate={rgbs(alt or mix(bg, c['text'], .05))}\n"
                f"ForegroundNormal={rgbs(fg)}\nForegroundInactive={rgbs(c['muted'])}\nForegroundActive={rgbs(c['line'])}\n"
                f"ForegroundLink={rgbs(c['link'])}\nForegroundVisited={rgbs(mix(c['link'], c['muted'], .5))}\n"
                f"ForegroundNegative={rgbs(c['error'])}\nForegroundNeutral={rgbs(c['warning'])}\nForegroundPositive={rgbs(c['success'])}\n"
                f"DecorationFocus={rgbs(c['line'])}\nDecorationHover={rgbs(c['line'])}\n\n")
    sel, seltext = c["sel"], c["seltext"]
    name = "SUDOSOC" if t["id"] == "sudosoc" else f"SUDOSOC {t['name']}"
    return (f"[General]\nName={name}\nColorScheme=SUDOSOC-{t['id']}\nshadeSortColumn=true\n\n[KDE]\ncontrast=3\n\n"
            f"[ColorEffects:Disabled]\nColor={rgbs(c['border'])}\nColorAmount=0\nColorEffect=0\nContrastAmount=0.65\nContrastEffect=1\nIntensityAmount=0.1\nIntensityEffect=2\n\n"
            f"[ColorEffects:Inactive]\nChangeSelectionColor=false\nColor={rgbs(c['muted'])}\nColorAmount=0.02\nColorEffect=0\nContrastAmount=0\nContrastEffect=0\nEnable=false\nIntensityAmount=0\nIntensityEffect=0\n\n"
            + block("Button", c["surface2"]) + block("Complementary", c["bg"]) + block("Header", mix(c["bg"], c["surface"], .5))
            + block("Header][Inactive", c["surface"], c["muted"]) + block("Selection", sel, seltext, mix(sel, c["bg"], .2))
            + block("Tooltip", c["bg"]) + block("View", view) + block("Window", c["surface"])
            + f"[WM]\nactiveBackground={rgbs(mix(c['bg'], c['surface'], .45))}\nactiveBlend={rgbs(c['line'])}\nactiveForeground={rgbs(c['text'])}\n"
              f"inactiveBackground={rgbs(c['surface'])}\ninactiveBlend={rgbs(c['border'])}\ninactiveForeground={rgbs(c['muted'])}\n")


if __name__ == "__main__":
    T_ = load(sys.argv[1] if sys.argv[1] != "-" else None)
    R_ = Path(sys.argv[2])
    desktoptheme(R_, T_)
    aurorae(R_, T_)
    write(R_ / f"color-schemes/SUDOSOC-{T_['id']}.colors", colours(T_))
    write(R_ / f"org.kde.syntax-highlighting/themes/sudosoc-{T_['id']}.theme", writing(T_))
