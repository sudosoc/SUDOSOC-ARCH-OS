#!/usr/bin/env python3
"""
The SUDOSOC wallpaper set.

  make-set.py OUTDIR [name ...]      SCALE=0.25 for a quick look

Scenes with the mark on them, drawn at 3840 x 2160. The subjects
follow the artwork the identity started from: cloth, smoke, a planet, a
reactor of circuits, a skyline under a red moon. Nothing is an enlarged
picture, so nothing is soft. Needs: gcc, python-cairocffi, python-opencv.
"""
import math
import os
import random
import subprocess
import sys
import tempfile
from pathlib import Path

import cairocffi as cairo
import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "identity"))
from core import load, mark, mark_defs, rgb, wordmark  # noqa: E402

K = float(os.environ.get("SCALE", 1))
W, H = round(3840 * K), round(2160 * K)
C = load(None)["colors"]
RED, LINE, BLUE = "#C81E2A", C["line"], C["deep"]
TMP = Path(tempfile.mkdtemp())


# ------------------------------------------------------------- plumbing
def layer():
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(s)
    c.scale(K, K)
    return s, c


def ink(c, h, a=1.0):
    c.set_source_rgba(*(v / 255 for v in rgb(h)), a)


def grad(c, x0, y0, x1, y1, *stops):
    g = cairo.LinearGradient(x0, y0, x1, y1)
    for o, h, a in stops:
        g.add_color_stop_rgba(o, *(v / 255 for v in rgb(h)), a)
    c.set_source(g)


def radial(c, x, y, r, *stops):
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    for o, h, a in stops:
        g.add_color_stop_rgba(o, *(v / 255 for v in rgb(h)), a)
    c.set_source(g)


def poly(c, pts, close=True):
    c.move_to(*pts[0])
    for p in pts[1:]:
        c.line_to(*p)
    if close:
        c.close_path()


def bgra(s):
    s.flush()
    return np.ndarray((H, W, 4), np.uint8, bytes(s.get_data())).copy()


def over(base, s):
    a = bgra(s)
    k = 255 - a[:, :, 3]
    return cv2.add(cv2.multiply(base, cv2.merge([k, k, k]), scale=1 / 255), a[:, :, :3])


def glow(base, s, *passes):
    """Light the layer gives off: blurred at quarter size and added."""
    a = cv2.resize(bgra(s)[:, :, :3], (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    for sigma, gain in passes:
        b = cv2.GaussianBlur(a, (0, 0), max(.5, sigma * K / 4))
        base = cv2.add(base, cv2.resize(cv2.convertScaleAbs(b, alpha=gain), (W, H), interpolation=cv2.INTER_CUBIC))
    return base


def lit(base, s, *passes):
    return over(glow(base, s, *(passes or ((10, .9), (46, .8), (150, .55)))), s)


def black(top="#0C0D11", bottom="#050608"):
    s, c = layer()
    grad(c, 0, 0, 0, 2160, (0, top, 1), (1, bottom, 1))
    c.paint()
    return bgra(s)[:, :, :3]


def svg(body, w, vb):
    f = TMP / "a.svg"
    f.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" width="{w}">{body}</svg>')
    r = subprocess.run(["rsvg-convert", "-w", str(max(1, round(w * K))), str(f)], capture_output=True, check=True).stdout
    (TMP / "a.png").write_bytes(r)
    return cairo.ImageSurface.create_from_png(str(TMP / "a.png"))


def put(c, s, x, y):
    c.save()
    c.translate(x, y)
    c.scale(1 / K, 1 / K)
    c.set_source_surface(s, 0, 0)
    c.paint()
    c.restore()


def text(c, s, x, y, size, col, a=1, sp=0, bold=False, face="Chakra Petch"):
    c.select_font_face(face, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)
    w = sum(c.text_extents(ch)[4] + sp for ch in s) - sp
    x -= w / 2
    ink(c, col, a)
    for ch in s:
        c.move_to(x, y)
        c.show_text(ch)
        x += c.text_extents(ch)[4] + sp
    return w


def the_mark(c, cx, cy, w):
    put(c, svg(f"<defs>{mark_defs(C)}</defs>{mark(C)}", w, "0 0 1440 1320"), cx - w / 2, cy - w * 1320 / 1440 / 2)


def lockup(base, cx, cy, w=760, with_mark=True, side=False, tag=True):
    """Mark, name, ARCH OS between two rules, and the four words."""
    s, c = layer()
    word = svg(wordmark(C, light="#E4E5E8"), w, "0 0 1292 150")
    wh, mw = w * 150 / 1292, w * .62
    if side:
        the_mark(c, cx - w * .78, cy + wh * .55, w * .46)
    elif with_mark:
        the_mark(c, cx, cy - mw * .56, mw)
    put(c, word, cx - w / 2, cy)
    y = cy + wh + w * .115
    tw = text(c, "ARCH OS", cx, y, w * .082, "#E6E2DA", .95, w * .022)
    for a, b in ((cx - w / 2, cx - tw / 2 - w * .05), (cx + tw / 2 + w * .05, cx + w / 2)):
        ink(c, "#8F939B", .7)
        c.rectangle(a, y - w * .031, b - a, max(2, w * .004))
        c.fill()
    if tag:
        text(c, "SECURE   •   ANALYZE   •   INVESTIGATE   •   INNOVATE", cx, y + w * .105, w * .0315, "#B9BDC4", .95, w * .0045)
    # a little darkness behind, so it reads on any scene
    a = bgra(s)[:, :, 3]
    sh = cv2.GaussianBlur(cv2.resize(a, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 9 * K)
    k = 255 - cv2.resize(cv2.convertScaleAbs(sh, alpha=.75), (W, H), interpolation=cv2.INTER_LINEAR)
    return over(cv2.multiply(base, cv2.merge([k, k, k]), scale=1 / 255), s)


def field(kind):
    exe = TMP / "fields"
    if not exe.exists():
        subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", "-fopenmp", str(HERE / "fields.c"), "-o", str(exe), "-lm"], check=True)
    out = TMP / kind
    subprocess.run([str(exe), kind, str(W), str(H), str(out)], check=True)
    if kind != "smoke":
        return cv2.imread(str(out.rename(out.with_suffix(".ppm"))))
    a = np.fromfile(out, "f4").reshape(H, W, 3)
    top = float(np.percentile(a[::4, ::4].max(2), 99.3)) + 1e-6
    a = np.log1p(a * (9 / top)) / math.log(10)
    a = np.clip(a, 0, 1) ** 1.25
    return cv2.add((a[:, :, ::-1] * 255).astype(np.uint8), np.full((H, W, 3), (9, 7, 6), np.uint8))


# --------------------------------------------------------------- scenes
def silk():
    return lockup(field("silk"), 1920, 1010, 820)


def smoke():
    return lockup(field("smoke"), 1880, 760, 780)


def orbit():
    return lockup(field("planet"), 2920, 560, 720, with_mark=False)


def traces(c, rnd, start, side, y0, y1, n):
    """Circuit runs: straight, one 45 degree jog, straight, a pad."""
    for i in range(n):
        y = y0 + (y1 - y0) * (i + .5) / n
        hot = rnd.random() < .26
        ink(c, LINE if hot else "#3A3F47", .95 if hot else .55)
        c.set_line_width(5 if hot else 3)
        x0 = start(y) if callable(start) else start
        a, jog, b = rnd.uniform(160, 620), rnd.choice((-1, 1)) * rnd.choice((44, 88, 132)), rnd.uniform(200, 900)
        pts = [(x0, y), (x0 + side * a, y), (x0 + side * (a + abs(jog)), y + jog), (x0 + side * (a + abs(jog) + b), y + jog)]
        poly(c, pts, False)
        c.stroke()
        c.arc(*pts[-1], 11, 0, 7)
        c.set_line_width(4)
        c.stroke()


def reactor():
    im = black("#0D0E12", "#070709")
    rnd = random.Random(8)
    s, c = layer()
    for side in (-1, 1):
        traces(c, rnd, lambda y, d=side: 1920 + d * (math.sqrt(max(0, 860 ** 2 - (y - 1000) ** 2)) + (0 if abs(y - 1000) < 860 else 260)), side, 100, 2060, 36)
    im = lit(im, s, (14, .6), (60, .4))
    s, c = layer()
    radial(c, 1920, 1000, 900, (0, "#1A0508", 1), (.75, "#0A0B0D", 1), (1, "#0A0B0D", 0))
    c.arc(1920, 1000, 900, 0, 7)
    c.fill()
    for r, w, col, a in ((860, 3, "#3A3F47", 1), (800, 26, "#1B1E23", 1), (742, 3, "#565D68", 1), (610, 2, "#3A3F47", 1)):
        ink(c, col, a)
        c.set_line_width(w)
        c.arc(1920, 1000, r, 0, 7)
        c.stroke()
    for i in range(120):
        a = i * math.pi / 60
        ink(c, "#8F939B" if i % 10 == 0 else "#3A3F47", .9)
        c.set_line_width(5 if i % 10 == 0 else 3)
        r0 = 700 if i % 10 == 0 else 712
        c.move_to(1920 + r0 * math.cos(a), 1000 + r0 * math.sin(a))
        c.line_to(1920 + 728 * math.cos(a), 1000 + 728 * math.sin(a))
        c.stroke()
    im = over(im, s)
    s, c = layer()
    for r, w, arcs in ((800, 20, ((-2.75, -1.85), (-1.2, .1), (.55, 1.1), (1.75, 2.9))), (640, 7, ((-.6, .9), (2.2, 3.9)))):
        c.set_line_width(w)
        for a, b in arcs:
            ink(c, LINE)
            c.arc(1920, 1000, r, a, b)
            c.stroke()
    return lockup(lit(im, s), 1920, 1010, 700)


def mesh():
    im = black("#08090C", "#050507")
    n, m = 92, 40
    P = {}
    for j in range(m):
        z = 1 + (m - 1 - j) * .17
        for i in range(n):
            x = (i / (n - 1) - .5) * 15
            h = 1.9 * math.exp(-((x - 1.7) ** 2 * .30 + (z - 4.2) ** 2 * .55)) + .24 * math.sin(x * 1.3 + z * 1.1) + .16 * math.sin(x * 2.9 - z * 1.7) + .55 * math.exp(-((x + 4.3) ** 2 * .5 + (z - 5) ** 2 * .5))
            P[i, j] = (1920 + x / z * 2050, 1120 + (1.42 - h) / z * 1500, z, h)
    s, c = layer()
    for j in range(m):
        for i in range(n):
            x, y, z, h = P[i, j]
            f = max(0, min(1, 1.25 - z / 7.6))
            for q in ((i + 1, j), (i, j + 1), (i + 1, j + 1) if (i + j) % 2 else (i - 1, j + 1)):
                if q in P:
                    ink(c, "#E5303B" if h > .5 else "#8E1A24", f * (.70 if h > .5 else .50))
                    c.set_line_width(1.2 + 2.2 * f)
                    c.move_to(x, y)
                    c.line_to(*P[q][:2])
                    c.stroke()
    im = lit(im, s, (12, .5), (70, .55))
    s, c = layer()
    rnd = random.Random(4)
    for (i, j), (x, y, z, h) in P.items():
        f = max(0, min(1, 1.25 - z / 7.6))
        if rnd.random() < .5:
            big = rnd.random() < .06
            ink(c, "#FFD8D2" if big else "#FF5A5F", f)
            c.arc(x, y, (9 if big else 4.6) * (.5 + f), 0, 7)
            c.fill()
    return lockup(lit(im, s, (8, .9), (34, .7)), 1010, 640, 700, with_mark=False)


def cubes():
    im = black("#0B0C10", "#060709")
    rnd = random.Random(21)
    s, c = layer()
    g, cg = layer()
    a = 190
    dx, dy = a * math.cos(math.pi / 6), a * .5
    for row in range(-2, 17):
        for col in range(-1, 13):
            x, y = col * 2 * dx + (row % 2) * dx, row * 1.5 * a - 60
            d = math.hypot((x - 1000) / 1500, (y - 1080) / 1100)
            if rnd.random() < d * .55:
                continue
            up = rnd.choice((0, 0, 30, 64, 104)) if d < 1.1 else 0
            y -= up
            k = max(.25, 1.1 - d * .62)
            hot = rnd.random() < .13 and d < 1.0
            T, L, R = [(x, y - a), (x + dx, y - dy), (x, y), (x - dx, y - dy)], [(x - dx, y - dy), (x, y), (x, y + a), (x - dx, y + dy)], [(x + dx, y - dy), (x, y), (x, y + a), (x + dx, y + dy)]
            for pts, (p, q) in ((T, ("#4A505B", "#23272E")), (L, ("#1E2127", "#0E1013")), (R, ("#121419", "#08090B"))):
                poly(c, pts)
                grad(c, x - dx, y - a, x + dx * .4, y + a, (0, p, k), (1, q, k))
                c.fill_preserve()
                ink(c, "#6B727E", .30 * k)
                c.set_line_width(2.4)
                c.stroke()
            if hot:
                poly(cg, L if rnd.random() < .5 else R)
                grad(cg, x - dx, y - dy, x, y + a, (0, "#FF4650", 1), (1, "#7E0D17", 1))
                cg.fill()
                cg.new_path()
                ink(cg, "#FF8A8A", .9)
                cg.set_line_width(4)
                poly(cg, T)
                cg.stroke()
    im = lit(over(im, s), g, (16, .6), (90, .6), (240, .4))
    s, c = layer()
    grad(c, 1700, 0, 3300, 0, (0, "#060709", 0), (.55, "#060709", .90), (1, "#060709", .96))
    c.paint()
    return lockup(over(im, s), 2850, 1010, 780)


def skyline():
    s, c = layer()
    grad(c, 0, 0, 0, 1500, (0, "#07080D", 1), (.62, "#1A0D16", 1), (1, "#4A1019", 1))
    c.paint()
    rnd = random.Random(12)
    for _ in range(420):
        ink(c, "#F4F1EA", rnd.uniform(.15, .8))
        c.arc(rnd.uniform(0, 3840), rnd.uniform(0, 1000) ** 1, rnd.uniform(1, 2.8), 0, 7)
        c.fill()
    im = bgra(s)[:, :, :3]
    s, c = layer()
    radial(c, 1010, 600, 330, (0, "#F2414A", 1), (.8, "#C81E2A", 1), (1, "#8E121D", 1))
    c.arc(1010, 600, 330, 0, 7)
    c.fill_preserve()
    c.clip()
    for _ in range(46):
        x, y, r = 1010 + rnd.uniform(-280, 280), 600 + rnd.uniform(-280, 280), rnd.uniform(40, 210)
        radial(c, x, y, r, (0, "#6E0C16", .20), (.5, "#6E0C16", .11), (1, "#6E0C16", 0))
        c.arc(x, y, r, 0, 7)
        c.fill()
    im = lit(im, s, (40, .5), (190, .75), (420, .5))
    base = 1560
    for depth, (lo, hi, wmin, wmax, col, win) in enumerate(((260, 760, 60, 150, "#2A101B", .20), (240, 940, 90, 210, "#150C14", .45), (90, 560, 120, 300, "#08080C", .75))):
        s, c = layer()
        g, cg = layer()
        x = -40
        while x < 3900:
            w = rnd.uniform(wmin, wmax)
            mid = 1 - .45 * math.exp(-((x + w / 2 - 1010) / 420) ** 2) - .30 * math.exp(-((x + w / 2 - 2820) / 560) ** 2)
            h = rnd.uniform(lo, hi) * mid
            top = base - h
            shape = rnd.random()
            pts = [(x, base), (x, top), (x + w, top), (x + w, base)]
            if shape < .3:
                pts = [(x, base), (x, top + w * .35), (x + w, top), (x + w, base)]
            elif shape < .5:
                pts = [(x, base), (x, top), (x + w * .24, top), (x + w * .24, top - 60), (x + w * .76, top - 60), (x + w * .76, top), (x + w, top), (x + w, base)]
            poly(c, pts)
            grad(c, 0, top, 0, base, (0, col, 1), (1, "#3A0F1A" if depth < 2 else "#0C0A0F", 1))
            c.fill()
            if depth and rnd.random() < .4:
                ink(c, col)
                c.rectangle(x + w * .5 - 3, top - 170, 6, 180)
                c.fill()
                ink(cg, "#FF3B45")
                cg.arc(x + w * .5, top - 172, 7, 0, 7)
                cg.fill()
            step, yy = (15, 21, 27)[depth], top + 90
            while yy < base - 14:
                xx = x + 12
                while xx < x + w - 14:
                    if rnd.random() < win * .42:
                        ink(cg, rnd.choice(("#FF4A52", "#D92A35", "#D92A35", "#FFB9A6", "#5D86C8")), rnd.uniform(.35, .95))
                        cg.rectangle(xx, yy, step * .52, step * .42)
                        cg.fill()
                    xx += step
                yy += step * 1.12
            if depth and rnd.random() < .32:
                ink(cg, LINE)
                cg.rectangle(x + w - 7, top + 50, 5, h - 60)
                cg.fill()
            x += w + rnd.uniform(-8, 26)
        im = lit(over(im, s), g, (8, .5), (36, .55))
        if depth < 2:
            s, c = layer()
            grad(c, 0, 1000, 0, base, (0, "#5A1420", 0), (1, "#5A1420", .34))
            c.rectangle(0, 0, 3840, base)
            c.fill()
            im = over(im, s)
    # the water: the same picture upside down, smeared, darker
    b = round(base * K)
    h = H - b
    ref = cv2.flip(im[b - h:b], 0)
    ref = cv2.GaussianBlur(ref, (0, 0), sigmaX=max(.6, 3 * K), sigmaY=max(.6, 34 * K))
    yy, xx = np.mgrid[0:h, 0:W].astype(np.float32)
    amp = (2 + 15 * (yy / h)) * K
    ref = cv2.remap(ref, xx + amp * (np.sin(yy / (9 * K) + 1.6 * np.sin(xx / (310 * K))) + .6 * np.sin(yy / (23 * K) + xx / (190 * K))), yy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    im = im.copy()
    im[b:] = cv2.convertScaleAbs(ref, alpha=.62)
    return lockup(im, 2820, 560, 760)


def vault():
    im = black("#0B0C10", "#060608")
    rnd = random.Random(5)
    s, c = layer()
    for side, x in ((-1, 800), (1, 1460)):
        if side > 0:                       # leave the words a clear field
            c.rectangle(0, 0, 3840, 700)
            c.rectangle(0, 1500, 3840, 660)
            c.rectangle(0, 700, 2180, 800)
            c.clip()
        traces(c, rnd, x, side, 340, 1820, 24)
    im = lit(im, s, (12, .55), (60, .4))
    s, c = layer()
    path = lambda c, k: (c.move_to(1130, 1060 - 700 * k), c.line_to(1130 + 540 * k, 1060 - 520 * k), c.line_to(1130 + 540 * k, 1060 + 60 * k),
                         c.curve_to(1130 + 540 * k, 1060 + 420 * k, 1130 + 260 * k, 1060 + 610 * k, 1130, 1060 + 740 * k),
                         c.curve_to(1130 - 260 * k, 1060 + 610 * k, 1130 - 540 * k, 1060 + 420 * k, 1130 - 540 * k, 1060 + 60 * k), c.line_to(1130 - 540 * k, 1060 - 520 * k), c.close_path())
    path(c, 1)
    grad(c, 600, 360, 1660, 1800, (0, "#34393F", 1), (.5, "#14161A", 1), (1, "#0A0B0D", 1))
    c.fill()
    path(c, .86)
    grad(c, 1130, 460, 1130, 1700, (0, "#1D0A0F", 1), (1, "#0A0809", 1))
    c.fill()
    im = over(im, s)
    s, c = layer()
    for k, w in ((1, 13), (.86, 5)):
        path(c, k)
        ink(c, LINE)
        c.set_line_width(w)
        c.stroke()
    im = lit(im, s, (14, .8), (60, .8), (190, .6))
    s, c = layer()
    c.set_line_width(64)
    grad(c, 960, 700, 1300, 1000, (0, "#F6F6F7", 1), (.5, "#9CA1AB", 1), (1, "#5E636D", 1))
    c.move_to(960, 1010)
    c.line_to(960, 880)
    c.arc(1130, 880, 170, math.pi, 2 * math.pi)
    c.line_to(1300, 1010)
    c.stroke()
    poly(c, [(904, 990), (1400, 990), (1400, 1300), (1340, 1360), (860, 1360), (860, 1034)])
    grad(c, 860, 990, 1400, 1360, (0, "#D6D8DC", 1), (.5, "#7D838D", 1), (1, "#3A3F47", 1))
    c.fill()
    im = over(im, s)
    s, c = layer()
    ink(c, LINE)
    c.arc(1130, 1140, 44, 0, 7)
    c.fill()
    poly(c, [(1110, 1160), (1150, 1160), (1166, 1270), (1094, 1270)])
    c.fill()
    return lockup(lit(im, s, (10, .8), (40, .8)), 2760, 1040, 860)


def spectrum():
    im = black("#070709", "#030304")
    s, c = layer()
    rnd = random.Random(3)
    n = 88
    for i in range(n):
        u = (i + .5) / n * 2 - 1
        x, h = 1920 + u * 1000, (1 - abs(u)) ** 1.15 * 1060 * rnd.uniform(.80, 1.04) + 16
        cool = u < -.02
        grad(c, 0, 1330 - h, 0, 1330, (0, "#F4F4F5" if cool else "#FF5058", 1), (.55, "#A9ADB5" if cool else "#C81E2A", 1), (1, "#33373E" if cool else "#4A0A12", 1))
        c.rectangle(x - 7, 1330 - h, 14, h)
        c.fill()
    im = lit(im, s, (12, .30), (90, .40), (260, .35))
    b, h = round(1340 * K), round(300 * K)
    ref = cv2.GaussianBlur(cv2.flip(im[b - h:b], 0), (0, 0), max(.6, 7 * K))
    im = im.copy()
    f = np.linspace(.30, 0, h, dtype=np.float32)[:, None, None]
    im[b:b + h] = cv2.add(im[b:b + h], (ref * f).astype(np.uint8))
    s, c = layer()
    grad(c, 300, 0, 3540, 0, (0, "#C9CDD4", 0), (.4, "#F4F4F5", 1), (.6, "#FF5058", 1), (1, "#C81E2A", 0))
    c.rectangle(300, 1336, 3240, 4)
    c.fill()
    return lockup(lit(im, s, (12, 1), (60, .8)), 1920, 1500, 760, with_mark=False)


def plates():
    im = black("#101217", "#08090B")
    s, c = layer()
    e = []
    for x, w, p, q in ((-900, 900, "#1C1F25", "#0D0F12"), (60, 380, "#30353D", "#14161A"), (480, 130, "#1A1D22", "#0B0C0F"), (2560, 520, "#22262D", "#0F1114"), (3120, 240, "#3A4049", "#191C21"), (3400, 1400, "#15171C", "#0A0B0D")):
        pts = [(x + 1100, -20), (x + 1100 + w, -20), (x + w, 2180), (x, 2180)]
        poly(c, pts)
        grad(c, x + 1100, 0, x + w, 2160, (0, p, 1), (1, q, 1))
        c.fill()
        ink(c, "#8F96A1", .5)
        c.set_line_width(2.5)
        poly(c, pts[:1] + pts[3:], False)
        c.stroke()
    im = over(im, s)
    s, c = layer()
    for x, w in ((640, 34), (700, 8), (2470, 60), (3076, 12)):
        poly(c, [(x + 1100, -20), (x + 1100 + w, -20), (x + w, 2180), (x, 2180)])
        grad(c, x + 1100, 0, x, 2160, (0, "#FF4650", 1), (.5, "#B81824", 1), (1, "#5A0B13", 1))
        c.fill()
    return lockup(lit(im, s, (14, .5), (80, .55), (240, .4)), 1960, 1040, 900)


def hive():
    im = black("#0B0C0F", "#060709")
    rnd = random.Random(31)
    s, c = layer()
    g, cg = layer()
    a = 150
    hx = lambda x, y, r: [(x + r * math.cos(math.pi / 6 + i * math.pi / 3), y + r * math.sin(math.pi / 6 + i * math.pi / 3)) for i in range(6)]
    for row in range(-1, 12):
        for col in range(-1, 17):
            x, y = col * a * math.sqrt(3) + (row % 2) * a * .866, row * 1.5 * a
            d = math.hypot((x - 1920) / 1920, (y - 1040) / 1080)
            t = rnd.uniform(0, 1)
            poly(c, hx(x, y, a - 7))
            grad(c, x - a, y - a, x + a, y + a, (0, "#2A2E36", .30 + .6 * t), (1, "#0C0D10", 1))
            c.fill_preserve()
            ink(c, "#4C525D", .55)
            c.set_line_width(2.5)
            c.stroke()
            if d > .55 and rnd.random() < .30 * d:
                poly(cg, hx(x, y, a - 4))
                ink(cg, LINE)
                cg.set_line_width(rnd.choice((5, 5, 9)))
                cg.stroke()
                if rnd.random() < .22:
                    poly(cg, hx(x, y, a - 18))
                    grad(cg, x, y - a, x, y + a, (0, "#E02B36", 1), (1, "#5A0B13", 1))
                    cg.fill()
    im = lit(over(im, s), g, (12, .7), (60, .6), (200, .4))
    s, c = layer()
    radial(c, 1920, 1040, 1300, (0, "#060709", .95), (.45, "#060709", .82), (1, "#060709", 0))
    c.paint()
    return lockup(over(im, s), 1920, 1040, 860)


def shell():
    im = black("#101217", "#07080A")
    s, c = layer()
    poly(c, [(2500, 0), (3840, 0), (3840, 2160), (1400, 2160)])
    grad(c, 1900, 0, 3840, 2160, (0, "#16181E", 1), (1, "#0A0B0D", 1))
    c.fill()
    c.select_font_face("JetBrains Mono")
    rows = [("[sudosoc@arch ~]$", " whoami", "#D2333F"), ("", "sudosoc", "#E6E2DA"), ("[sudosoc@arch ~]$", " cat motto", "#D2333F"), ("", "secure. analyze. investigate. innovate.", "#E6E2DA"), ("[sudosoc@arch ~]$", " ", "#D2333F")]
    c.set_font_size(50)
    y = 420
    for a, b, col in rows:
        x = 300
        if a:
            ink(c, col)
            c.move_to(x, y)
            c.show_text(a)
            x += c.text_extents(a)[4]
        ink(c, "#E6E2DA", .95 if a else .62)
        c.move_to(x, y)
        c.show_text(b)
        y += 92 if a else 130
    im = over(im, s)
    s, c = layer()
    ink(c, LINE)
    c.rectangle(300 + 18 * 30.6, y - 92 - 42, 30, 56)
    c.fill()
    poly(c, [(180, 340), (196, 340), (196, 1010), (180, 1030)])
    grad(c, 0, 340, 0, 1030, (0, "#FF4650", 1), (1, "#8E93A0", 1))
    c.fill()
    poly(c, [(2496, 0), (2508, 0), (1408, 2160), (1396, 2160)])
    grad(c, 0, 0, 0, 2160, (0, "#FF4650", 1), (1, "#5A0B13", .3))
    c.fill()
    return lockup(lit(im, s, (12, .6), (70, .5)), 2800, 1180, 800)


def crest():
    return lockup(scene("blood-moon"), 900, 780, 820)


def stillness():
    return lockup(scene("still-water"), 1920, 620, 720)


def scene(name):
    return cv2.resize(cv2.imread(str(HERE.parent / f"{name}.jpg")), (W, H), interpolation=cv2.INTER_AREA)


SCENES = {f.__name__: f for f in (silk, smoke, orbit, reactor, mesh, cubes, skyline, vault, spectrum, plates, hive, shell, crest, stillness)}

if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for name in sys.argv[2:] or SCENES:
        cv2.imwrite(str(out / f"{name}.jpg"), SCENES[name](), [cv2.IMWRITE_JPEG_QUALITY, 90, cv2.IMWRITE_JPEG_PROGRESSIVE, 1, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, 0x111111])
        print(name)
