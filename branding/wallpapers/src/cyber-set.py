#!/usr/bin/env python3
"""
The cyber set: sixteen scenes for sixteen tastes.

  cyber-set.py OUTDIR [name ...]      SCALE=0.25 for a quick look

Drawn at 3840 x 2160 with the plumbing of make-set.py, and without the mark, so
they suit whoever wants the subject and not the name. land.json is the outline
of the continents, from Natural Earth, which is in the public domain.
"""
import importlib.util
import json
import math
import random
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("make_set", HERE / "make-set.py")
m = importlib.util.module_from_spec(_s)
_s.loader.exec_module(m)
K, W, H = m.K, m.W, m.H
layer, ink, grad, radial, poly, over, glow, lit, black = m.layer, m.ink, m.grad, m.radial, m.poly, m.over, m.glow, m.lit, m.black
MONO, HEAD = "JetBrains Mono", "Chakra Petch"


def bgr(h):
    r, g, b = (int(h[i:i + 2], 16) for i in (1, 3, 5))
    return np.array((b, g, r), np.float32)


def done(im, vignette=.45, grain=2.2, seed=1):
    """Darker towards the corners, and a little grain so that slopes of colour
    do not fall into bands."""
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    d = ((x / W - .5) ** 2 + (y / H - .5) ** 2) * 2
    f = im.astype(np.float32) * (1 - vignette * d ** 1.2)[:, :, None]
    f += np.random.default_rng(seed).normal(0, grain, (H, W, 1)).astype(np.float32)
    return np.clip(f, 0, 255).astype(np.uint8)


def write(c, s, x, y, size, col, a=1.0, face=MONO):
    c.select_font_face(face)
    c.set_font_size(size)
    ink(c, col, a)
    c.move_to(x, y)
    c.show_text(s)


def slope(*stops):
    """A sky: colours from the top to the bottom."""
    y = np.linspace(0, 1, H, dtype=np.float32)
    ps, cs = [p for p, _ in stops], np.array([bgr(c) for _, c in stops])
    return np.repeat(np.stack([np.interp(y, ps, cs[:, i]) for i in range(3)], 1)[:, None, :], W, 1).astype(np.uint8)


def rain():
    im, rnd, sign = slope((0, "#010603"), (1, "#020A06")), random.Random(5), "0123456789ABCDEF<>[]{}/\\|=+*$#%&@;:"
    for size, n, dim, blur in ((26, 150, .30, 5), (44, 86, .62, 1.6), (74, 34, 1, 0)):
        s, c = layer()
        for _ in range(n):
            x, head, long = rnd.uniform(-20, 3840), rnd.uniform(200, 2500), rnd.randint(9, 34)
            for i in range(long):
                y = head - i * size * 1.12
                f = (1 - i / long) ** 1.3
                write(c, rnd.choice(sign), x, y, size, "#E9FFEF" if i == 0 else "#7CFFA4" if i < 3 else "#1FC95B", dim * (1 if i < 2 else f))
        if blur:
            a = cv2.GaussianBlur(m.bgra(s)[:, :, :3], (0, 0), max(.3, blur * K))
            im = cv2.add(im, a)
        else:
            im = lit(im, s, (12, .9), (60, .7), (170, .4))
    return done(im)


def land():
    return json.loads((HERE / "land.json").read_text())


def threat_map():
    im = slope((0, "#040812"), (.55, "#071226"), (1, "#03060D"))
    mask, c = layer()
    P = lambda lo, la: ((lo + 169) / 360 * 3700 + 70, (84 - la) / 142 * 1960 + 120)
    for ring in land():
        poly(c, [P(*p) for p in ring])
        ink(c, "#FFFFFF")
        c.fill()
    at = m.bgra(mask)[:, :, 3]
    s, c = layer()
    rnd, step = random.Random(9), 20
    for j in range(int(2160 / step / .87)):
        for i in range(3840 // step):
            x, y = i * step + (j % 2) * step / 2, j * step * .87
            u, v = int(x * K), int(y * K)
            if u < W and v < H and at[v, u] > 90:
                b = rnd.random()
                ink(c, "#8CC4FF" if b > .94 else "#2C6FC0", .95 if b > .94 else .35 + .4 * rnd.random())
                c.arc(x, y, 5.4 if b > .94 else 4.6, 0, 7)
                c.fill()
    im = lit(im, s, (10, .5), (70, .55))
    towns = [(31.2, 30), (-74, 40.7), (-122, 37.4), (37.6, 55.7), (116, 39.9), (8.7, 50.1), (-0.1, 51.5), (103.8, 1.3), (139.7, 35.7), (-46.6, -23.5), (77.2, 28.6), (151, -33.8), (28, -26), (55.3, 25.2), (126, 37.5), (-99, 19.4), (18, 59.3), (3.4, 6.5)]
    s, c = layer()
    for n in range(34):
        a, b = rnd.sample(towns, 2)
        if n < 15:
            b = towns[0]
            if a == b:
                continue
        (x0, y0), (x1, y1) = P(*a), P(*b)
        d = math.hypot(x1 - x0, y1 - y0)
        hot = n % 3 != 0
        grad(c, x0, y0, x1, y1, (0, "#FF3B47" if hot else "#4FE3FF", .05), (.75, "#FF3B47" if hot else "#4FE3FF", .85), (1, "#FFFFFF", 1))
        c.set_line_width(3.6)
        c.move_to(x0, y0)
        up = d * .34 + 40
        c.curve_to(x0 + (x1 - x0) * .25, y0 + (y1 - y0) * .25 - up, x0 + (x1 - x0) * .75, y0 + (y1 - y0) * .75 - up, x1, y1)
        c.stroke()
    for n, t in enumerate(towns):
        x, y = P(*t)
        for r, a in ((46 if n else 90, .25), (26 if n else 52, .55), (8 if n else 14, 1)):
            ink(c, "#4FE3FF" if n else "#FF3B47", a)
            c.arc(x, y, r, 0, 7)
            c.set_line_width(3)
            c.fill() if r < 20 else c.stroke()
    return done(lit(im, s, (9, .9), (44, .7), (140, .35)))


def neon_grid():
    im = slope((0, "#0B0526"), (.30, "#2A0B4E"), (.50, "#7A1866"), (.60, "#F0436B"), (.601, "#0A0420"), (1, "#12062E"))
    rnd, hz = random.Random(3), 1296
    s, c = layer()
    for _ in range(520):
        y = rnd.uniform(0, 900)
        ink(c, "#FFFFFF", rnd.uniform(.15, .95) * (1 - y / 1100))
        c.arc(rnd.uniform(0, 3840), y, rnd.uniform(1, 3.2), 0, 7)
        c.fill()
    im = over(im, s)
    s, c = layer()
    c.rectangle(0, 0, 3840, hz)
    c.clip()
    y = 470
    grad(c, 0, 470, 0, hz, (0, "#FFE36E", 1), (.45, "#FF9A4D", 1), (1, "#FF2F87", 1))
    for i in range(40):                         # cut into bands towards the bottom
        gap = max(0, (y - 860) * .085)
        c.rectangle(1200, y, 1440, 34 - gap * .62)
        y += 34
    c.clip()
    c.arc(1920, 1010, 540, 0, 7)
    grad(c, 0, 470, 0, hz, (0, "#FFE36E", 1), (.45, "#FF9A4D", 1), (1, "#FF2F87", 1))
    c.fill()
    im = lit(im, s, (40, .35), (190, .5))
    s, c = layer()
    for col, base, tall, sd in (("#2B0F52", 0, 250, 4), ("#150730", 0, 150, 8)):
        r2, pts, x = random.Random(sd), [(0, hz)], 0
        while x < 3840:
            pts.append((x, hz - r2.uniform(.25, 1) * tall * (.35 + abs(x - 1920) / 1500)))
            x += r2.uniform(60, 190)
        poly(c, pts + [(3840, hz)])
        ink(c, col)
        c.fill()
        poly(c, pts[1:], False)
        ink(c, "#FF4FA8", .55)
        c.set_line_width(3)
        c.stroke()
    im = over(im, s)
    s, c = layer()
    for i in range(-46, 47):
        grad(c, 0, hz, 0, 2160, (0, "#FF4FD8", .25), (.3, "#D94BFF", .9), (1, "#59E1FF", 1))
        c.set_line_width(3.4)
        c.move_to(1920 + i * 42, hz)
        c.line_to(1920 + i * 420, 2160)
        c.stroke()
    y, d = hz, 7
    while y < 2160:
        ink(c, "#E05BFF", min(1, .35 + (y - hz) / 700))
        c.set_line_width(2 + (y - hz) / 190)
        c.move_to(0, y)
        c.line_to(3840, y)
        c.stroke()
        y += d
        d *= 1.24
    return done(lit(im, s, (9, .8), (50, .7), (170, .4)), .3)


def neon_city():
    im = slope((0, "#05060F"), (.35, "#121036"), (.58, "#4A1C6B"), (.68, "#B23A7E"), (1, "#0A0716"))
    rnd, hz = random.Random(44), 1500
    neon = ("#FF3FA4", "#35E0FF", "#FFD25A", "#8C6BFF", "#FF5A4D")
    for far, (col, n, lo, hi, wl, wh, lights) in enumerate((("#2B1B55", 70, 240, 640, 60, 150, .16), ("#170F36", 46, 420, 1000, 90, 220, .30), ("#090717", 26, 520, 1330, 150, 330, .42))):
        s, c = layer()
        g, cg = layer()
        x = -100
        while x < 3900:
            w, h = rnd.uniform(wl, wh), rnd.uniform(lo, hi) * (.72 + .5 * math.exp(-((x - 2350) / 900) ** 2))
            grad(c, 0, hz - h, 0, hz, (0, col, 1), (1, "#05040D" if far == 2 else col, 1))
            c.rectangle(x, hz - h, w, h + 4)
            c.fill()
            if rnd.random() < .35:
                ink(c, col)
                c.rectangle(x + w / 2 - 3, hz - h - rnd.uniform(60, 190), 6, 200)
                c.fill()
            q, step = (7, 9, 12)[far], (20, 26, 34)[far]
            tint = rnd.choice(("#FFD9A0", "#A8E6FF", "#FFD9A0", "#FF9AD0"))
            for yy in np.arange(hz - h + 24, hz - 20, step):
                for xx in np.arange(x + 14, x + w - 16, step * .72):
                    if rnd.random() < lights:
                        ink(cg, tint, rnd.uniform(.25, .95))
                        cg.rectangle(xx, yy, q * .75, q)
                        cg.fill()
            if far and rnd.random() < (.35, .5, .75)[far]:
                k, yy, hh = rnd.choice(neon), hz - h + rnd.uniform(60, max(80, h * .4)), rnd.uniform(110, 340)
                if rnd.random() < .55:
                    ink(cg, k)
                    cg.set_line_width(7)
                    cg.rectangle(x + w * .3, yy, w * .24, min(hh, h * .5))
                    cg.stroke()
                    for t in range(int(min(hh, h * .5) // 46)):
                        cg.rectangle(x + w * .3 + 12, yy + 14 + t * 46, w * .24 - 24, 22 * rnd.uniform(.4, 1))
                        cg.fill()
                else:
                    ink(cg, k)
                    cg.rectangle(x + 6, yy, w - 12, 8)
                    cg.rectangle(x + 6, yy + 26, w - 12, 5)
                    cg.fill()
            x += w + rnd.uniform(-20, 34)
        im = lit(over(im, s), g, (7, .5), (40, .55), (150, .45))
        haze = np.zeros((H, W), np.float32)
        yy = np.arange(H)[:, None] / K
        haze += np.clip(1 - np.abs(yy - hz + 60) / 460, 0, 1) * (.34 - far * .1)
        im = np.clip(im + haze[:, :, None] * bgr("#C2458F"), 0, 255).astype(np.uint8)
    # wet ground: the city again, upside down, pulled into streaks
    h0, n = int(hz * K), H - int(hz * K)
    up = cv2.flip(im[h0 - n:h0], 0)
    up = cv2.blur(up, (1, max(3, int(90 * K) | 1)))
    y, x = np.mgrid[0:n, 0:W].astype(np.float32)
    up = cv2.remap(up, x + np.sin(y / (7 * K)) * (2 + y / n * 16) * K, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    im[h0:] = (up * np.linspace(.78, .22, n)[:, None, None]).astype(np.uint8)
    s, c = layer()
    for _ in range(900):
        x, y, l = rnd.uniform(0, 4000), rnd.uniform(-100, 2160), rnd.uniform(30, 110)
        ink(c, "#CFE3FF", rnd.uniform(.03, .15))
        c.set_line_width(2)
        c.move_to(x, y)
        c.line_to(x - l * .16, y + l)
        c.stroke()
    return done(over(im, s), .35)


def circuit():
    im = slope((0, "#03120F"), (1, "#020A0C"))
    rnd = random.Random(31)
    free = np.ones((2160 // 30 + 2, 3840 // 30 + 2), bool)
    cx, cy = 86, 36
    free[cy - 11:cy + 12, cx - 11:cx + 12] = False
    s, c = layer()
    g, cg = layer()
    seeds = [(cx + dx, cy + d, dx > 0, 0) for d in range(-10, 11, 1) for dx in (-12, 12)] + [(cx + d, cy + dy, 0, 1 if dy > 0 else -1) for d in range(-10, 11, 1) for dy in (-12, 12)]
    seeds = [(x, y, (1 if a else -1) if b == 0 else 0, b) for x, y, a, b in seeds]
    others = [(rnd.randrange(128), rnd.randrange(72), rnd.choice((-1, 1)), 0) for _ in range(260)]
    for n, (x, y, dx, dy) in enumerate(seeds + others):
        pts, chip = [(x, y)], n < len(seeds)
        for _ in range(rnd.randint(22, 90) if chip else rnd.randint(6, 30)):
            nx, ny = x + dx, y + dy
            if not (0 <= ny < free.shape[0] and 0 <= nx < free.shape[1]) or not free[ny, nx]:
                break
            x, y = nx, ny
            free[y, x] = False
            pts.append((x, y))
            if rnd.random() < .13:              # a turn of 45 degrees, never back
                dx, dy = rnd.choice([(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1) if (a or b) and a * dx + b * dy > 0])
        if len(pts) < 4:
            continue
        hot = chip and rnd.random() < .5
        t = cg if hot else c
        col = rnd.choice(("#3CF2B4", "#3CF2B4", "#FFC94D")) if hot else rnd.choice(("#14594B", "#14594B", "#0F4540", "#6B5320"))
        ink(t, col, 1 if hot else .9)
        t.set_line_width(6 if hot else 7)
        poly(t, [(a * 30, b * 30) for a, b in pts], False)
        t.stroke()
        t.arc(x * 30, y * 30, 12, 0, 7)
        t.set_line_width(6)
        t.stroke()
    im = lit(over(im, s), g, (9, .8), (50, .7), (170, .45))
    s, c = layer()
    X, Y, R = cx * 30, cy * 30, 330
    ink(c, "#B9A15C")
    for i in range(-10, 11):
        for a, b, w, h in ((X - R - 34, Y + i * 30 - 7, 40, 14), (X + R - 6, Y + i * 30 - 7, 40, 14), (X + i * 30 - 7, Y - R - 34, 14, 40), (X + i * 30 - 7, Y + R - 6, 14, 40)):
            c.rectangle(a, b, w, h)
    c.fill()
    poly(c, [(X - R + 60, Y - R), (X + R, Y - R), (X + R, Y + R - 60), (X + R - 60, Y + R), (X - R, Y + R), (X - R, Y - R + 60)])
    grad(c, X - R, Y - R, X + R, Y + R, (0, "#26302F", 1), (1, "#0B100F", 1))
    c.fill_preserve()
    ink(c, "#5C7A72")
    c.set_line_width(4)
    c.stroke()
    im = over(im, s)
    s, c = layer()
    ink(c, "#3CF2B4")
    c.set_line_width(7)
    for r in (230, 170):
        poly(c, [(X - r + 40, Y - r), (X + r, Y - r), (X + r, Y + r - 40), (X + r - 40, Y + r), (X - r, Y + r), (X - r, Y - r + 40)])
        c.stroke()
    for i in range(8):
        for j in range(8):
            ink(c, "#3CF2B4" if rnd.random() < .72 else "#FFC94D", rnd.choice((.25, .6, 1)))
            c.rectangle(X - 126 + i * 33, Y - 126 + j * 33, 21, 21)
            c.fill()
    return done(lit(im, s, (10, .9), (60, .8), (220, .6)))


def bastion():
    im = slope((0, "#040A18"), (.5, "#071B3B"), (1, "#030812"))
    rnd, s, g = random.Random(17), *(layer() for _ in range(2))
    (s, c), (g, cg) = s, g
    R = 74
    for j in range(-1, 21):
        for i in range(-1, 32):
            x, y = i * R * 1.732 + (j % 2) * R * .866, j * R * 1.5
            u, v = (x - 2500) / 760, (y - 1060) / 880
            # the shape of a shield, as a distance
            d = max(abs(u) - (.92 if v < .1 else .92 * math.sqrt(max(0, 1 - ((v - .1) / .98) ** 2))), -v - .92 + .10 * math.cos(u * 3))
            pts = [(x + R * .93 * math.sin(k * math.pi / 3), y - R * .93 * math.cos(k * math.pi / 3)) for k in range(6)]
            poly(c, pts)
            f = max(0, min(1, .5 - d * 3)) if d > -.2 else 1
            far = math.exp(-max(0, d) * 2.2)
            grad(c, x, y - R, x, y + R, (0, "#2A66C4", .10 + .5 * f), (1, "#0B2A5C", .08 + .42 * f))
            c.fill_preserve()
            ink(c, "#4C8DF0", .12 + .3 * far)
            c.set_line_width(2.4)
            c.stroke()
            if -.16 < d <= .02 or d < -.1 and rnd.random() < .10:
                poly(cg, pts)
                edge = -.16 < d <= .02
                ink(cg, "#7CC0FF" if edge else "#D8ECFF", .95 if edge else .5)
                cg.set_line_width(6)
                cg.stroke()
                if edge and rnd.random() < .3:
                    poly(cg, pts)
                    ink(cg, "#4AA3FF", .5)
                    cg.fill()
    im = lit(over(im, s), g, (12, .9), (70, .8), (240, .55))
    s, c = layer()
    for _ in range(17):                         # what comes in from the left, and stops
        y = rnd.uniform(200, 1950)
        v = (y - 1060) / 880
        edge = 2500 - 760 * (.96 if v < .1 else .96 * math.sqrt(max(0, 1 - ((v - .1) / .98) ** 2)))
        x0 = rnd.uniform(-100, 900)
        grad(c, x0, y, edge, y, (0, "#FF2F3F", 0), (1, "#FF4A55", 1))
        c.set_line_width(rnd.uniform(3, 8))
        c.move_to(x0, y - rnd.uniform(-160, 160))
        c.line_to(edge, y)
        c.stroke()
        for _ in range(9):
            a, r = rnd.uniform(1.8, 4.5), rnd.uniform(14, 120)
            ink(c, "#FFB0A8", .9)
            c.set_line_width(3)
            c.move_to(edge + 8 * math.cos(a), y + 8 * math.sin(a))
            c.line_to(edge + r * math.cos(a), y + r * math.sin(a))
            c.stroke()
    return done(lit(im, s, (9, .9), (60, .8)))


def radar():
    im = slope((0, "#030806"), (1, "#020504"))
    X, Y, rnd = 1250, 1130, random.Random(6)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32) / K
    a, r = np.arctan2(y - Y, x - X), np.hypot(x - X, y - Y)
    sweep = ((-.62 - a) % (2 * math.pi)) / (2 * math.pi)            # behind the arm
    f = np.where(r < 980, np.exp(-sweep * 7) * .62 + .05, 0) * (1 - r / 2200)
    im = np.clip(im + f[:, :, None] * bgr("#25D66B"), 0, 255).astype(np.uint8)
    s, c = layer()
    for i, q in enumerate((980, 760, 540, 320, 110)):
        ink(c, "#38F083", .75 if not i else .4)
        c.set_line_width(6 if not i else 2.6)
        c.arc(X, Y, q, 0, 7)
        c.stroke()
    for i in range(360):
        t = math.radians(i)
        n = 46 if i % 30 == 0 else 28 if i % 10 == 0 else 14
        ink(c, "#38F083", .8 if i % 10 == 0 else .45)
        c.set_line_width(4 if i % 30 == 0 else 2.4)
        c.move_to(X + 996 * math.cos(t), Y + 996 * math.sin(t))
        c.line_to(X + (996 + n) * math.cos(t), Y + (996 + n) * math.sin(t))
        c.stroke()
        if i % 30 == 0:
            m.text(c, f"{(i + 90) % 360:03d}", X + 1090 * math.cos(t), Y + 1090 * math.sin(t) + 12, 34, "#38F083", .8, face=MONO)
    for t in range(0, 180, 30):
        q = math.radians(t)
        ink(c, "#38F083", .2)
        c.set_line_width(2)
        c.move_to(X - 980 * math.cos(q), Y - 980 * math.sin(q))
        c.line_to(X + 980 * math.cos(q), Y + 980 * math.sin(q))
        c.stroke()
    ink(c, "#B9FFD3")
    c.set_line_width(7)
    c.move_to(X, Y)
    c.line_to(X + 980 * math.cos(-.62), Y + 980 * math.sin(-.62))
    c.stroke()
    tags = []
    for n in range(26):
        t, q = -.62 - rnd.uniform(.02, 3.6), rnd.uniform(140, 930)
        bad = n % 6 == 0
        px, py = X + q * math.cos(t), Y + q * math.sin(t)
        ink(c, "#FFB13D" if bad else "#C9FFDD", .95 if bad else .75)
        c.arc(px, py, 13 if bad else 8, 0, 7)
        c.fill()
        if bad:
            for k in range(4):
                ink(c, "#FFB13D")
                c.set_line_width(4)
                o = k * math.pi / 2
                c.move_to(px + 34 * math.cos(o) - 14 * math.sin(o) * 1, py + 34 * math.sin(o) + 14 * math.cos(o))
                c.line_to(px + 34 * math.cos(o) + 14 * math.sin(o), py + 34 * math.sin(o) - 14 * math.cos(o))
                c.stroke()
            tags.append((px, py))
    for i, (px, py) in enumerate(tags):
        y0 = 420 + i * 270
        ink(c, "#FFB13D", .6)
        c.set_line_width(2.4)
        poly(c, [(px + 40, py), (2560, y0 - 12), (2660, y0 - 12)], False)
        c.stroke()
        write(c, f"TRACK {i + 1:02d}", 2690, y0, 46, "#FFB13D", 1, HEAD)
        write(c, f"{rnd.randint(11, 210)}.{rnd.randint(0, 255)}.{rnd.randint(0, 255)}.{rnd.randint(1, 254)}", 2690, y0 + 52, 32, "#C9FFDD", .75)
        for b in range(24):
            ink(c, "#38F083", .7)
            h = rnd.uniform(6, 60)
            c.rectangle(3240 + b * 17, y0 + 50 - h, 10, h)
            c.fill()
    return done(lit(im, s, (9, .7), (60, .5)))


def hexdump():
    im = slope((0, "#0B0C0F"), (1, "#070709"))
    rnd, s, g = random.Random(77), *(layer() for _ in range(2))
    (s, c), (g, cg) = s, g
    lines = ["MZ", "This program cannot be run in DOS mode", ".text", ".rdata", "kernel32.dll", "VirtualAlloc", "CreateRemoteThread", "ntdll.dll", "http://", "cmd.exe /c", "WriteProcessMemory", "svchost.exe"]
    data = bytearray(rnd.choice((0, 0, 0, rnd.randrange(256), rnd.randrange(256))) for _ in range(16 * 60))
    marks = {}
    for n, t in enumerate(lines):
        at = 16 * (n * 5) + rnd.randrange(0, 6)
        data[at:at + len(t)] = t.encode()
        if n in (0, 5, 6, 8, 10):
            marks.update({at + k: 1 for k in range(len(t))})
    size, row = 34, 46
    for r in range(47):
        y = 58 + r * row
        write(c, f"{0x7FF6A1B0 + r * 16:012X}", 150, y, size, "#5C636E", .9)
        for k in range(16):
            i = r * 16 + k
            b, hot = data[i], i in marks
            x = 520 + k * 66 + (28 if k > 7 else 0)
            t = cg if hot else c
            if hot:
                ink(c, "#5A0E16", .8)
                c.rectangle(x - 8, y - 32, 62, row - 2)
                c.fill()
            write(t, f"{b:02X}", x, y, size, "#FF5560" if hot else "#E8E4DA" if 32 < b < 127 else "#3A4049" if not b else "#8A93A1", 1)
            write(t, chr(b) if 32 <= b < 127 else ".", 1690 + k * 25, y, size, "#FF5560" if hot else "#9FC1F2" if 32 < b < 127 else "#2C323B", 1)
    im = lit(over(im, s), g, (9, .7), (50, .6), (150, .35))
    # the same bytes as a picture: what an analyst sees first
    s, c = layer()
    for r in range(58):
        for k in range(42):
            z = .5 + .5 * math.sin(r * .23 + math.sin(k * .31) * 2.2) * math.cos(k * .17)
            v = z * rnd.uniform(.35, 1) if 8 < r < 22 or 33 < r < 50 else rnd.choice((0, 0, .1, .9)) * z
            ink(c, "#CA2C38" if v > .74 else "#2E5BA8" if v > .42 else "#5C636E", v * .92)
            c.rectangle(2360 + k * 32, 60 + r * 35.6, 26, 29)
            c.fill()
    im = lit(im, s, (30, .25), (150, .25))
    return done(im, .7)


def ghost():
    im = slope((0, "#07060B"), (1, "#050508"))
    art = ["......########......", "....############....", "...##############...", "..################..", "..################..", ".##################.", ".###....####....###.", ".##......##......##.", ".##......##......##.", ".##......##......##.",
           ".###....####....###.", ".########..########.", "..######....######..", "...#####....#####...", "....############....", "....############....", "....##.##..##.##....", "....##.##..##.##....", "....##.##..##.##....", ".....#.##..##.#....."]
    rnd, s = random.Random(12), None
    size = 27
    out = np.zeros((H, W, 4), np.uint8)
    s, c = layer()
    for r in range(int(2160 / (size * 1.1)) + 1):
        for k in range(int(3840 / (size * .62)) + 1):
            x, y = k * size * .62, r * size * 1.1
            u, v = (x - 1130) / 79, (y - 270) / 81
            on = 0 <= v < 20 and 0 <= u < 20 and art[int(v)][int(u)] == "#"
            if on:
                write(c, rnd.choice("01"), x, y, size, "#F4F1EA", rnd.uniform(.72, 1))
            elif rnd.random() < .42:
                write(c, rnd.choice("01"), x, y, size, "#8F4BD0" if rnd.random() < .5 else "#2C7FA0", .16 + .1 * rnd.random())
    out = m.bgra(s)
    a = out[:, :, :3].astype(np.float32)
    split = np.zeros_like(a)                    # red one way, blue the other
    q = int(16 * K)
    split[:, :, 2] = np.roll(a[:, :, 2], -q, 1)
    split[:, :, 1] = a[:, :, 1] * .92
    split[:, :, 0] = np.roll(a[:, :, 0], q, 1)
    for _ in range(26):                         # and strips torn sideways
        y0 = rnd.randrange(int(200 * K), int(1950 * K))
        h, dx = int(rnd.uniform(8, 70) * K) + 1, int(rnd.uniform(-190, 190) * K)
        split[y0:y0 + h] = np.roll(split[y0:y0 + h], dx, 1) * rnd.uniform(.8, 1.5)
    im = cv2.add(im, np.clip(split, 0, 255).astype(np.uint8))
    b = cv2.GaussianBlur(im, (0, 0), 38 * K + .1)
    im = cv2.add(im, cv2.convertScaleAbs(b, alpha=.8))
    im[::max(2, int(6 * K))] = (im[::max(2, int(6 * K))] * .62).astype(np.uint8)
    return done(im)


def swarm():
    im = slope((0, "#060414"), (1, "#04030C"))
    rng = np.random.default_rng(4)
    n = 26000
    i = np.arange(n) + .5
    ph, th = np.arccos(1 - 2 * i / n), math.pi * (1 + 5 ** .5) * i
    p = np.stack([np.sin(ph) * np.cos(th), np.cos(ph), np.sin(ph) * np.sin(th)], 1)
    w = 1 + .16 * np.sin(p[:, 0] * 5 + p[:, 1] * 3) * np.cos(p[:, 2] * 4) + .05 * np.sin(p[:, 1] * 17 + p[:, 0] * 9)
    away = rng.random(n) < .10
    w[away] *= 1 + rng.exponential(.28, away.sum())
    p *= w[:, None]
    a, b = .55, .32
    x, z = p[:, 0] * math.cos(a) + p[:, 2] * math.sin(a), -p[:, 0] * math.sin(a) + p[:, 2] * math.cos(a)
    y, z = p[:, 1] * math.cos(b) - z * math.sin(b), p[:, 1] * math.sin(b) + z * math.cos(b)
    s, c = layer()
    for k in np.argsort(z):
        f = 2.9 / (2.9 - z[k])
        t = (x[k] * .5 + y[k] * .5 + 1) / 2
        col = "#FF5FA8" if t < .30 else "#A66BFF" if t < .55 else "#5C8DFF" if t < .78 else "#4FE8FF"
        ink(c, col, max(.05, min(1, .34 + z[k] * .5)))
        c.arc(1920 + x[k] * 800 * f, 1080 + y[k] * 800 * f, 1.3 + 2.4 * max(0, f - .7), 0, 7)
        c.fill()
    return done(lit(im, s, (7, .7), (44, .7), (190, .6)))


def fingerprint():
    # Noise, filtered again and again along the direction the ridges should have.
    h, w = 720, 640
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    core, delta = (322, 300), (150, 560)
    o = .5 * (np.arctan2(y - core[1], x - core[0]) - np.arctan2(y - delta[1], x - delta[0])) + math.pi / 2 + .12
    f = np.random.default_rng(8).normal(0, 1, (h, w)).astype(np.float32)
    n, per = 24, 9.4
    bank = [cv2.getGaborKernel((25, 25), 4.2, k * math.pi / n, per, .72, 0, cv2.CV_32F) for k in range(n)]
    bank = [b - b.mean() for b in bank]
    pick = np.round((o + math.pi / 2) % math.pi / math.pi * n).astype(int) % n
    for _ in range(16):
        all_ = np.stack([cv2.filter2D(f, cv2.CV_32F, b, borderType=cv2.BORDER_REFLECT) for b in bank])
        f = np.tanh(np.take_along_axis(all_, pick[None], 0)[0] * 1.6)
    r = np.hypot((x - 320) / 262, (y - 340) / 330)
    edge = np.clip((1.0 - r) * 7 + np.random.default_rng(3).normal(0, .10, (h, w)), 0, 1)
    g = np.clip(f * .5 + .5, 0, 1) * edge
    side = int(2080 * K)
    big = cv2.resize(g, (int(side * w / h), side), interpolation=cv2.INTER_CUBIC)
    big = np.clip((big - .44) * 5, 0, 1)
    im = slope((0, "#050A12"), (1, "#03060B")).astype(np.float32)
    X, Y = int(2560 * K) - big.shape[1] // 2, (H - side) // 2
    cy = np.linspace(0, 1, side)[:, None]
    col = bgr("#35C8FF") * (1 - cy)[..., None] + bgr("#2A5BD8") * cy[..., None]
    lay = np.zeros((H, W, 3), np.float32)
    lay[Y:Y + side, X:X + big.shape[1]] = big[..., None] * col * np.where(cy < .46, 1, .42)[..., None]
    im = im + lay + cv2.GaussianBlur(lay, (0, 0), 16 * K + .1) * .5 + cv2.GaussianBlur(lay, (0, 0), 90 * K + .1) * .5
    im = np.clip(im, 0, 255).astype(np.uint8)
    s, c = layer()
    yy = (Y + side * .46) / K
    grad(c, 1500, 0, 3620, 0, (0, "#9BE8FF", 0), (.2, "#E4FAFF", 1), (.8, "#E4FAFF", 1), (1, "#9BE8FF", 0))
    c.rectangle(1500, yy - 4, 2120, 8)
    c.fill()
    rnd = random.Random(2)
    for n in range(13):                         # the points an examiner marks
        a, q = rnd.uniform(0, 7), rnd.uniform(.15, .8)
        px, py = 2560 + 720 * q * math.cos(a), 1000 + 860 * q * math.sin(a)
        ink(c, "#FF4A55")
        c.set_line_width(5)
        c.rectangle(px - 20, py - 20, 40, 40)
        c.stroke()
        if n < 6:
            ty = 420 + n * 250
            ink(c, "#FF4A55", .45)
            c.set_line_width(2.4)
            poly(c, [(px - 22, py), (1330, ty - 14), (1220, ty - 14)], False)
            c.stroke()
            for k, t in enumerate((("RIDGE ENDING", "BIFURCATION", "CORE", "DELTA", "ISLAND", "ENCLOSURE")[n], f"x {px:07.2f}   y {py:07.2f}   {math.degrees(a):05.1f}")):
                write(c, t, 420, ty + k * 46, 46 if not k else 30, "#EAF6FF" if not k else "#6E93B5", 1, HEAD if not k else MONO)
    return done(lit(im, s, (9, .7), (50, .6)))


def tunnel():
    im = slope((0, "#02040A"), (1, "#02040A"))
    rnd, X, Y = random.Random(19), 1980, 1020
    s, c = layer()
    sides, far, near = 12, .012, 1.6
    P = lambda t, q: (X + 1900 * q * math.cos(t), Y + 1900 * q * math.sin(t))
    q = far
    rings = []
    while q < near:
        rings.append(q)
        q *= 1.17
    for a, b in zip(rings, rings[1:]):
        for k in range(sides * 3):
            t0, t1 = (k + .06) * 2 * math.pi / (sides * 3), (k + .94) * 2 * math.pi / (sides * 3)
            f = min(1, (a / .5) ** .5)
            r = rnd.random()
            b1 = b * .965
            poly(c, [P(t0, a), P(t1, a), P(t1, b1), P(t0, b1)])
            if r < .10:
                ink(c, rnd.choice(("#38D6FF", "#38D6FF", "#FFA63D", "#FFFFFF")), .5 + .5 * rnd.random())
            else:
                ink(c, rnd.choice(("#0E2136", "#0A1828", "#12304C")), .35 + .65 * f)
            c.fill()
    im = lit(im, s, (10, .6), (60, .7), (200, .55))
    s, c = layer()
    for _ in range(150):
        t, a = rnd.uniform(0, 7), rnd.uniform(.03, .7)
        b = a * rnd.uniform(1.2, 2.2)
        (x0, y0), (x1, y1) = P(t, a), P(t, b)
        grad(c, x0, y0, x1, y1, (0, "#38D6FF", 0), (1, rnd.choice(("#BFF3FF", "#BFF3FF", "#FFD08A")), .95))
        c.set_line_width(1 + 9 * b)
        c.move_to(x0, y0)
        c.line_to(x1, y1)
        c.stroke()
    radial(c, X, Y, 330, (0, "#FFFFFF", 1), (.12, "#BFF3FF", .9), (.5, "#38D6FF", .25), (1, "#38D6FF", 0))
    c.arc(X, Y, 330, 0, 7)
    c.fill()
    return done(lit(im, s, (12, .7), (90, .6)), .25)


def operator():
    im = slope((0, "#04060C"), (1, "#04050A"))
    rnd = random.Random(23)
    s, c = layer()
    cols = ("#2E9BE6", "#2E9BE6", "#36D9C0", "#D8434E", "#E0A13A")
    for j in range(4):
        for i in range(7):
            x, y, w, h, col = 60 + i * 536 + (j % 2) * 0, 40 + j * 400, 506, 366, rnd.choice(cols)
            d = 1 - min(1, abs(x + w / 2 - 1920) / 2500)
            ink(c, "#0A1420", 1)
            c.rectangle(x, y, w, h)
            c.fill()
            kind, a = rnd.randrange(5), .35 + .5 * d
            if kind == 0:
                for r in range(13):
                    ink(c, col, a * rnd.uniform(.4, 1))
                    c.rectangle(x + 24 + rnd.choice((0, 0, 26, 52)), y + 26 + r * 25, rnd.uniform(60, 380), 9)
                    c.fill()
            elif kind == 1:
                ink(c, col, a)
                c.set_line_width(5)
                v = .5
                for k in range(60):
                    v = max(.08, min(.92, v + rnd.uniform(-.15, .15)))
                    (c.line_to if k else c.move_to)(x + 20 + k * 7.9, y + h - 20 - v * (h - 40))
                c.stroke()
            elif kind == 2:
                for k in range(26):
                    q = rnd.uniform(.1, 1) * (h - 60)
                    ink(c, col, a)
                    c.rectangle(x + 24 + k * 17.8, y + h - 24 - q, 11, q)
                    c.fill()
            elif kind == 3:
                pts = [(x + rnd.uniform(40, w - 40), y + rnd.uniform(40, h - 40)) for _ in range(13)]
                for p in pts:
                    for q in pts:
                        if math.dist(p, q) < 170:
                            ink(c, col, a * .4)
                            c.set_line_width(2.4)
                            c.move_to(*p)
                            c.line_to(*q)
                            c.stroke()
                    ink(c, col, a)
                    c.arc(*p, 8, 0, 7)
                    c.fill()
            else:
                for r in range(4):
                    ink(c, col, a * (1 - r * .2))
                    c.set_line_width(4)
                    c.arc(x + w / 2, y + h / 2, 40 + r * 38, r, r + 4.6)
                    c.stroke()
    im = lit(im, s, (12, .5), (70, .6), (220, .5))
    im = cv2.GaussianBlur(im, (0, 0), 2.6 * K + .1)
    # one person, seen from behind
    X = 1920
    body = [(X - 1120, 2160), (X - 1000, 1810), (X - 640, 1600), (X - 372, 1480), (X - 330, 1240), (X - 400, 1010), (X - 350, 760), (X - 190, 580), (X, 500), (X + 190, 580), (X + 350, 760), (X + 400, 1010), (X + 330, 1240), (X + 372, 1480), (X + 640, 1600), (X + 1000, 1810), (X + 1120, 2160)]
    def round_(c, pts):
        c.move_to(*pts[0])
        for k in range(1, len(pts) - 1):
            p, q = pts[k], pts[k + 1]
            mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            x0, y0 = c.get_current_point()
            c.curve_to(x0 + (p[0] - x0) * 2 / 3, y0 + (p[1] - y0) * 2 / 3, mid[0] + (p[0] - mid[0]) * 2 / 3, mid[1] + (p[1] - mid[1]) * 2 / 3, *mid)
        c.line_to(*pts[-1])
    s, c = layer()
    round_(c, body)
    c.close_path()
    grad(c, X, 600, X, 2160, (0, "#0C1119", 1), (.5, "#070A10", 1), (1, "#030408", 1))
    c.fill()
    im = over(im, s)
    s, c = layer()
    round_(c, body)
    grad(c, X - 1100, 0, X + 1100, 0, (0, "#45C6FF", .9), (.42, "#45C6FF", .5), (.58, "#FF4A55", .5), (1, "#FF4A55", .9))
    c.set_line_width(9)
    c.stroke()
    for d, col in ((-1, "#45C6FF"), (1, "#FF4A55")):        # where the hood meets the shoulders
        ink(c, col, .30)
        c.set_line_width(6)
        c.move_to(X + d * 362, 1470)
        c.curve_to(X + d * 250, 1600, X + d * 110, 1650, X, 1655)
        c.stroke()
        ink(c, col, .13)
        c.move_to(X + d * 300, 1330)
        c.curve_to(X + d * 220, 1480, X + d * 110, 1530, X + d * 20, 1540)
        c.stroke()
    im = lit(im, s, (10, .8), (60, .7), (160, .4))
    s, c = layer()
    grad(c, 0, 1700, 0, 2160, (0, "#04050A", 0), (1, "#04050A", .9))
    c.rectangle(0, 1700, 3840, 460)
    c.fill()
    return done(over(im, s), .5)


def streams():
    im = slope((0, "#05060C"), (1, "#07060F"))
    rng = np.random.default_rng(15)
    g = [cv2.resize(rng.random((a, b)).astype(np.float32), (384, 216), interpolation=cv2.INTER_CUBIC) * w for a, b, w in ((4, 6, 1), (8, 13, .38), (17, 30, .1))]
    f = sum(g) * 7.2
    s, c = layer()
    pal = ("#FF3D54", "#FF7A45", "#FFC857", "#E94FD0", "#6B6BFF", "#35C2FF", "#35F0C2")
    for n in range(5200):
        x, y = rng.uniform(-100, 3940), rng.uniform(-100, 2260)
        col = pal[int(np.clip((x / 3840 * .65 + y / 2160 * .35) * 7 + rng.normal(0, .5), 0, 6))]
        ink(c, col, rng.uniform(.10, .62))
        c.set_line_width(rng.uniform(1.2, 4.6))
        c.move_to(x, y)
        for _ in range(int(rng.integers(20, 90))):
            a = f[int(np.clip(y / 10, 0, 215)), int(np.clip(x / 10, 0, 383))]
            x, y = x + math.cos(a) * 13, y + math.sin(a) * 13
            c.line_to(x, y)
        c.stroke()
    return done(lit(im, s, (9, .4), (70, .45), (220, .4)))


def girih():
    im = slope((0, "#04181C"), (.5, "#06252B"), (1, "#031216"))
    s, c = layer()
    g, cg = layer()
    A = 480
    for j in range(-1, 6):
        for i in range(-1, 10):
            X, Y = i * A, j * A
            d = min(1, math.hypot((X - 1920) / 2300, (Y - 1080) / 1500))
            f = 1 - d * .72
            def star(t, x, y, r, q, n=8, turn=0.0):
                poly(t, [(x + (r if k % 2 == 0 else q) * math.cos(k * math.pi / n + turn), y + (r if k % 2 == 0 else q) * math.sin(k * math.pi / n + turn)) for k in range(2 * n)])
            star(c, X, Y, 240, 184, 8, 0)
            grad(c, X - 200, Y - 200, X + 200, Y + 200, (0, "#0F5560", .9 * f), (1, "#062B33", .9 * f))
            c.fill()
            star(c, X, Y, 118, 90, 8, math.pi / 8)
            grad(c, X, Y - 120, X, Y + 120, (0, "#C8963B", .8 * f), (1, "#5E3F14", .8 * f))
            c.fill()
            for r, q, tn, w, a in ((240, 184, 0, 7, 1), (214, 164, 0, 3, .6), (150, 115, math.pi / 8, 6, 1), (118, 90, math.pi / 8, 3, .7), (54, 41, 0, 5, 1)):
                star(cg, X, Y, r, q, 8, tn)
                ink(cg, "#F4C766", a * f)
                cg.set_line_width(w)
                cg.stroke()
            cx, cy = X + A / 2, Y + A / 2
            star(cg, cx, cy, 98, 56, 4, math.pi / 4)
            ink(cg, "#4FE0D8", .85 * f)
            cg.set_line_width(5)
            cg.stroke()
            star(cg, cx, cy, 44, 25, 4, 0)
            cg.fill()
    im = lit(over(im, s), g, (8, .45), (46, .45), (200, .3))
    return done(im, .7)


def blueprint():
    im = slope((0, "#E9EEF4"), (1, "#D5DEE8"))
    s, c = layer()
    blue, red = "#2B5C9E", "#C2303B"
    for i in range(0, 3841, 40):
        ink(c, blue, .20 if i % 200 == 0 else .08)
        c.set_line_width(2)
        c.move_to(i, 0)
        c.line_to(i, 2160)
        c.stroke()
    for i in range(0, 2161, 40):
        ink(c, blue, .20 if i % 200 == 0 else .08)
        c.move_to(0, i)
        c.line_to(3840, i)
        c.stroke()
    X, Y = 2480, 1240
    def line(pts, w=5, col=blue, a=.95, close=False, dash=()):
        ink(c, col, a)
        c.set_line_width(w)
        c.set_dash(list(dash))
        poly(c, pts, close)
        c.stroke()
        c.set_dash([])
    def ring(x, y, r, w=5, a0=0, a1=7, col=blue, a=.95, dash=()):
        ink(c, col, a)
        c.set_line_width(w)
        c.set_dash(list(dash))
        c.new_path()
        c.arc(x, y, r, a0, a1)
        c.stroke()
        c.set_dash([])
    # a padlock, opened up: body, shackle, cylinder, pins
    line([(X - 520, Y - 340), (X + 520, Y - 340), (X + 520, Y + 440), (X + 440, Y + 520), (X - 520, Y + 520)], 9, close=True)
    line([(X - 486, Y - 306), (X + 486, Y - 306), (X + 486, Y + 424), (X + 424, Y + 486), (X - 486, Y + 486)], 3, a=.6, close=True)
    for r, w in ((400, 9), (290, 9), (345, 2.5)):
        ring(X, Y - 520, r, w, math.pi, 2 * math.pi, dash=(26, 14) if w < 3 else ())
    for d in (-1, 1):
        for r in (400, 290):
            line([(X + d * r, Y - 520), (X + d * r, Y - 340)], 9)
        line([(X + d * 400, Y - 340), (X + d * 400, Y - 130), (X + d * 290, Y - 130), (X + d * 290, Y - 340)], 4, a=.6, dash=(18, 12))
    ring(X, Y + 90, 250, 8)
    ring(X, Y + 90, 210, 3)
    ring(X, Y + 90, 60, 6)
    line([(X - 34, Y + 140), (X - 58, Y + 270), (X + 58, Y + 270), (X + 34, Y + 140)], 6)
    for k in range(5):
        x, h = X - 150 + k * 75, (60, 96, 74, 110, 82)[k]
        line([(x - 20, Y - 300), (x + 20, Y - 300), (x + 20, Y - 300 + h), (x, Y - 280 + h), (x - 20, Y - 300 + h)], 4, red, close=True)
        for z in range(5):
            line([(x - 16, Y - 296 + z * 9), (x + 16, Y - 291 + z * 9)], 2.4, red, .8)
    for a0, b0, t in (((X - 520, Y + 640), (X + 520, Y + 640), "1040.00"), ((X + 660, Y - 340), (X + 660, Y + 520), "860.00")):
        line([a0, b0], 3)
        for q in (a0, b0):
            line([(q[0] - 16, q[1] + 16), (q[0] + 16, q[1] - 16)], 5, red)
        mx, my = (a0[0] + b0[0]) / 2, (a0[1] + b0[1]) / 2
        write(c, t, mx + (24 if a0[0] == b0[0] else -80), my - 16, 38, blue, .95)
    line([(X, Y - 1010), (X, Y + 760)], 2.4, red, .7, dash=(60, 14, 10, 14))
    line([(X - 760, Y + 90), (X + 860, Y + 90)], 2.4, red, .7, dash=(60, 14, 10, 14))
    for n, (px, py, ty, t, u) in enumerate(((X - 340, Y - 860, 420, "SHACKLE", "hardened, 11 mm"), (X - 150, Y - 240, 690, "PIN STACK", "five, of unequal length"), (X - 200, Y + 10, 960, "CYLINDER", "turns when all pins clear"), (X - 40, Y + 220, 1230, "KEYWAY", "the only way in"), (X - 470, Y + 420, 1500, "BODY", "everything else is noise"))):
        line([(px, py), (1330, ty - 14), (1000, ty - 14)], 3, blue, .7)
        c.arc(px, py, 10, 0, 7)
        ink(c, red)
        c.fill()
        write(c, f"{n + 1:02d}", 300, ty + 6, 64, red, 1, HEAD)
        write(c, t, 420, ty, 54, "#1B3558", 1, HEAD)
        write(c, u, 420, ty + 50, 32, blue, .8)
    line([(120, 120), (3720, 120), (3720, 2040), (120, 2040)], 6, close=True)
    write(c, "ACCESS CONTROL", 300, 1810, 110, "#1B3558", 1, HEAD)
    write(c, "SHEET 1 OF 1     SCALE 1:1     TRUST NOTHING, VERIFY ALL", 304, 1880, 34, blue, .8)
    return done(over(im, s), .12, 1.6)


SCENES = {"rain": rain, "threat-map": threat_map, "neon-grid": neon_grid, "neon-city": neon_city, "circuit": circuit, "bastion": bastion, "radar": radar, "hexdump": hexdump,
          "ghost": ghost, "swarm": swarm, "fingerprint": fingerprint, "tunnel": tunnel, "operator": operator, "streams": streams, "girih": girih, "blueprint": blueprint}

if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for name in sys.argv[2:] or SCENES:
        cv2.imwrite(str(out / f"{name}.jpg"), SCENES[name](), [cv2.IMWRITE_JPEG_QUALITY, 88, cv2.IMWRITE_JPEG_PROGRESSIVE, 1])
        print(name, flush=True)
