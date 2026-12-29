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
from core import load, mix, rgb, rgbs, write
from nine import Sheet, _poly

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


def shadow(s, n=18, a=.55):
    """A soft edge outside the plate."""
    x0, y0, mid = 4, s.y, 24
    s.items.append(
        '<defs>'
        + "".join(f'<linearGradient id="g{k}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">'
                  f'<stop offset="0" stop-color="#000" stop-opacity="{a}"/><stop offset=".45" stop-color="#000" stop-opacity="{a*.3:g}"/>'
                  f'<stop offset="1" stop-color="#000" stop-opacity="0"/></linearGradient>'
                  for k, x1, y1, x2, y2 in (("t", 0, 1, 0, 0), ("b", 0, 0, 0, 1), ("l", 1, 0, 0, 0), ("r", 0, 0, 1, 0)))
        + "".join(f'<radialGradient id="g{k}" gradientUnits="userSpaceOnUse" cx="{cx}" cy="{cy}" r="{n}">'
                  f'<stop offset="0" stop-color="#000" stop-opacity="{a}"/><stop offset=".45" stop-color="#000" stop-opacity="{a*.3:g}"/>'
                  f'<stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient>'
                  for k, cx, cy in (("tl", n, n), ("tr", 0, n), ("bl", n, 0), ("br", 0, 0)))
        + '</defs>')
    for id_, x, y, w, h, g in (
            ("topleft", 0, 0, n, n, "tl"), ("top", n, 0, mid, n, "t"), ("topright", n + mid, 0, n, n, "tr"),
            ("left", 0, n, n, mid, "l"), ("right", n + mid, n, n, mid, "r"),
            ("bottomleft", 0, n + mid, n, n, "bl"), ("bottom", n, n + mid, mid, n, "b"),
            ("bottomright", n + mid, n + mid, n, n, "br")):
        s.items.append(f'<g id="shadow-{id_}" transform="translate({x0+x} {y0+y})">'
                       f'<rect width="{w}" height="{h}" fill="url(#g{g})"/></g>')
    s.items.append(f'<rect id="shadow-center" x="{x0+n}" y="{y0+n}" width="{mid}" height="{mid}" fill="#000" fill-opacity="0"/>')
    s.y += 2 * n + mid + 6
    margins(s, "shadow-", n)


def surface(c, op, cut=14, pad=8, m=16, more=None):
    """Popups, the dock, notifications: the plate itself."""
    s = Sheet()
    fill = mix(c["bg"], c["surface"], .45)
    s.items.append("")
    s.box("X", m, fill, mix(c["border"], c["surface"], .15), cut, op=op,
          center="X-center", edge={"cut": (c["line"], 1)})
    s.items = [i.replace('id="X-', 'id="') for i in s.items]
    s.box("mask", m, "#000000", None, cut, center="mask-center")
    margins(s, "", pad)
    shadow(s)
    s.element("hint-tile-center", 6, 6, "")
    if more:
        more(s)
    return s.svg()


def dock(c, root, shape, tint, solid, mark):
    """The dock in a user's own colours and shape: files that stand before the
    theme's, under <root>/plasma/desktoptheme/sudosoc."""
    d = Path(root) / "plasma/desktoptheme/sudosoc"
    for folder, op in (("", .94), ("translucent/", .84), ("solid/", 1), ("opaque/", 1)):
        write(d / f"{folder}widgets/panel-background.svg", surface(c, op, 12, 4, 13, lambda s: dock_panel(s, c, shape, tint, solid)))
    write(d / "widgets/tasks.svg", tasks(c, mark))


def dock_panel(s, c, shape="plate", tint="theme", solid=94):
    """The dock's own background, added to a sheet: pieces for panels at the
    bottom, beside the plain ones that every other panel uses.
    shape is plate, round, flat, line or bare."""
    m, op = 14, solid / 100
    fill = {"theme": mix(c["bg"], c["surface"], .45), "ink": "#050608", "deep": mix(c["deep"], c["bg"], .35), "blood": mix(c["accent"], c["bg"], .55)}[tint]
    edge = mix(c["border"], c["surface"], .15)
    if shape in ("plate", "flat"):
        s.box("south", m, fill, edge if shape == "plate" else None, 13 if shape == "plate" else 0, op=op, center="south-center", edge={"cut": (c["line"], 1)} if shape == "plate" else None)
    else:
        x0, y0, mid, k = 4, s.y, 24, shape == "round"
        def piece(n, x, y, w, h, body):
            s.items.append(f'<g id="south-{n}" transform="translate({x0+x} {y0+y})"><rect width="{w}" height="{h}" fill="#000" fill-opacity="0"/>{body}</g>')
        f = f'fill="{fill}" fill-opacity="{op:g}"'
        e = f'fill="none" stroke="{edge}"'
        a, z = m + mid, m
        for n, x, y, d, q in (("topleft", 0, 0, f"M0,{z} A{z},{z} 0 0 1 {z},0 V{z} Z", f"M.5,{z} A{z-.5},{z-.5} 0 0 1 {z},.5"), ("topright", a, 0, f"M0,0 A{z},{z} 0 0 1 {z},{z} H0 Z", f"M0,.5 A{z-.5},{z-.5} 0 0 1 {z-.5},{z}"),
                              ("bottomleft", 0, a, f"M0,0 H{z} V{z} A{z},{z} 0 0 1 0,0 Z", f"M.5,0 A{z-.5},{z-.5} 0 0 0 {z},{z-.5}"), ("bottomright", a, a, f"M0,0 H{z} A{z},{z} 0 0 1 0,{z} Z", f"M{z-.5},0 A{z-.5},{z-.5} 0 0 1 0,{z-.5}")):
            piece(n, x, y, z, z, f'<path d="{d}" {f}/><path d="{q}" {e}/>' if k else "")
        r = lambda w, h, x=0, y=0, g=f: f'<rect x="{x}" y="{y}" width="{w}" height="{h}" {g}/>'
        ink = f'fill="{edge}"'
        piece("top", z, 0, mid, z, r(mid, z) + r(mid, 1, g=ink) if k else "")
        piece("bottom", z, a, mid, z, r(mid, z) + r(mid, 1, 0, z - 1, ink) if k else r(mid, 2, 0, z - 2, f'fill="{c["line"]}"') if shape == "line" else "")
        piece("left", 0, z, z, mid, r(z, mid) + r(1, mid, g=ink) if k else "")
        piece("right", a, z, z, mid, r(z, mid) + r(1, mid, z - 1, 0, ink) if k else "")
        piece("center", z, z, mid, mid, r(mid, mid) if k else "")
        s.y += 2 * m + mid + 6
    margins(s, "south-", 4)
    # On X11 the panel is cut to what is drawn, and that would leave the line alone.
    if shape == "line":
        s.box("mask-south", m, "#000000", None, 0, center="mask-south-center")


def tasks(c, dock="line"):
    """dock: how a program on the dock shows that it runs - line frame block none."""
    s = Sheet()
    ln, dp, s2, tx = c["line"], c["deep"], c["surface2"], c["text"]
    side = {"south": "bottom", "north": "top", "west": "left", "east": "right"}
    for pre in ("", "south", "north", "west", "east"):
        p = pre + "-" if pre else ""
        e = side.get(pre, "bottom")
        kw = dict(cut=7, corners="tl br")
        for st, f, op, bar in (
                ("normal", s2, .0, (mix(c["muted"], s2, .35), 2)),
                ("minimized", s2, .0, None),
                ("hover", mix(s2, tx, .10), .85, (c["muted"], 2)),
                ("focus", mix(dp, s2, .25), .95, (ln, 3)),
                ("attention", c["accent"], .85, (ln, 3)),
                ("progress", dp, .95, None)):
            n, rim = f"{p}{st}", None
            if pre == "south" and dock != "line":
                rim = {"normal": mix(c["muted"], s2, .35), "focus": ln, "attention": ln}.get(st) if dock == "frame" else None
                op = {"block": {"normal": .8, "focus": 1}, "none": {"focus": 0}}.get(dock, {}).get(st, op)
                f, bar = c["accent"] if dock == "block" and st == "focus" else f, None
            s.box(n, 7, f, rim, op=op, center=f"{n}-center", edge={e: bar} if bar else None, **kw)
        margins(s, f"{p}normal-", 5)
    for g in ("north", "south", "east", "west"):
        s.element(f"group-expander-{'top' if g=='north' else 'bottom' if g=='south' else 'right' if g=='east' else 'left'}",
                  10, 6, f'<path d="M1,1 L5,5 L9,1" fill="none" stroke="{tx}" stroke-width="1.6"/>')
    return s.svg()


def viewitem(c):
    s = Sheet()
    ln, dp, tx = c["line"], c["deep"], c["text"]
    red = {"left": (ln, 3)}
    for n, f, op, e in (("normal", dp, 0, None), ("hover", mix(dp, c["surface"], .35), .85, None),
                        ("selected", dp, .95, red), ("selected+hover", mix(dp, tx, .10), .95, red)):
        s.box(n, 7, f, None, 6, "br", op=op, center=f"{n}-center", edge=e)
    s.element("hint-tile-center", 6, 6, "")
    return s.svg()


def listitem(c):
    s = Sheet()
    for n, f, op, e in (("normal", c["surface"], 0, None), ("hover", c["surface2"], .9, None),
                        ("pressed", c["deep"], .95, {"left": (c["line"], 3)}),
                        ("section", c["surface2"], .5, None)):
        s.box(n, 7, f, None, 6, "br", op=op, center=f"{n}-center", edge=e)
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
                           ("toolbutton-pressed", c["deep"], None, 1)):
        s.box(n, 7, f, line, 6, op=op, center=f"{n}-center",
              edge={"bottom": (ln, 2)} if n == "toolbutton-pressed" else None)
        margins(s, f"{n}-", 6, 4)
    s.box("mask-normal", 7, "#000000", None, 6, center="mask-normal-center")
    s.element("normal-hint-compose-over-border", 6, 6, "")
    return s.svg()


def lineedit(c):
    s = Sheet()
    v = mix(c["bg"], c["surface"], .2)
    for n, f, line, op in (("base", v, c["border"], 1), ("hover", v, c["muted"], 0),
                           ("focus", v, c["line"], 0), ("focusframe", v, c["line"], 0)):
        s.box(n, 6, f, line, 5, "br", op=op, center=f"{n}-center")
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
    for d, e in (("north", "bottom"), ("south", "top"), ("west", "right"), ("east", "left")):
        n = f"{d}-active-tab"
        s.box(n, 5, c["surface2"], None, 0, op=.6, center=f"{n}-center", edge={e: (c["line"], 2)})
        margins(s, f"{n}-", 5)
    return s.svg()


def menubaritem(c):
    s = Sheet()
    for n, op, e in (("normal", 0, None), ("hover", .95, {"bottom": (c["line"], 2)}),
                     ("pressed", .95, {"bottom": (c["line"], 2)})):
        s.box(n, 5, c["deep"], None, 0, op=op, center=f"{n}-center", edge=e)
        margins(s, f"{n}-", 7, 3)
    return s.svg()


def slider(c):
    s = Sheet()
    s.box("groove", 2, c["border"], None, 0, center="groove-center")
    s.box("groove-highlight", 2, c["line"], None, 0, center="groove-highlight-center")
    for o in ("horizontal", "vertical"):
        d = "M6,0 H14 L10,16 H2 Z" if o == "horizontal" else "M0,6 V14 L16,10 V2 Z"
        for st, f in (("handle", c["text"]), ("hover", "#FFFFFF"), ("focus", "#FFFFFF")):
            s.element(f"{o}-slider-{st}", 16, 16, f'<path d="{d}" fill="{f}"/>')
        s.element(f"{o}-slider-shadow", 16, 16, "")
    s.element("hint-handle-size", 16, 16, "")
    return s.svg()


def meter(c, vertical=False):
    s = Sheet()
    s.box("bar-inactive", 2, c["border"], None, 0, center="bar-inactive-center")
    s.box("bar-active", 2, c["line"], None, 0, center="bar-active-center")
    s.element("hint-bar-size", 5, 5, "")
    return s.svg()


def switch(c):
    s = Sheet()
    s.box("inactive", 5, c["surface2"], c["muted"], 5, center="inactive-center")
    s.box("active", 5, c["accent"], c["line"], 5, center="active-center")
    for n, f in (("handle", c["text"]), ("handle-hover", "#FFFFFF"), ("handle-focus", "#FFFFFF"), ("handle-pressed", "#FFFFFF")):
        s.element(n, 18, 18, f'<path d="M8,3 H15 L10,15 H3 Z" fill="{f}"/>')
    s.element("handle-shadow", 18, 18, "")
    s.element("hint-bar-size", 34, 18, "")
    return s.svg()


def checks(c):
    s = Sheet()
    s.element("checkbox", 16, 16, f'<path d="M3,8.2 L6.6,11.8 L13,4.4" fill="none" stroke="{c["line"]}" stroke-width="2.4"/>')
    s.element("radiobutton", 16, 16, f'<path d="M8,3.5 L12.5,8 L8,12.5 L3.5,8 Z" fill="{c["line"]}"/>')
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
    s.box("normal", 3, c["surface2"], c["border"], 0, op=.8, center="normal-center")
    s.box("hover", 3, c["surface2"], c["muted"], 0, center="hover-center")
    s.box("active", 3, c["deep"], c["line"], 0, center="active-center")
    return s.svg()


def scrollbar(c):
    s = Sheet()
    for o in ("horizontal", "vertical"):
        s.box(f"background-{o}", 2, None, None, 0, center=f"background-{o}-center")
    for n, f in (("slider", c["border"]), ("mouseover-slider", c["muted"]), ("sunken-slider", c["line"])):
        s.box(n, 3, f, None, 3, center=f"{n}-center")
    s.element("hint-scrollbar-size", 7, 7, "")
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
    for folder, op in (("", .94), ("translucent/", .84), ("solid/", 1), ("opaque/", 1)):
        write(d / f"{folder}dialogs/background.svg", surface(c, op))
        write(d / f"{folder}widgets/background.svg", surface(c, op))
        write(d / f"{folder}widgets/panel-background.svg", surface(c, op, cut=12, pad=4, m=13))
        write(d / f"{folder}widgets/tooltip.svg", surface(c, op, cut=8, pad=6, m=9))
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
        cut = 0 if maxi else 13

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
    sel = c["deep"]
    seltext = "#FFFFFF" if sum(rgb(sel)) < 420 else "#0A0A0A"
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
