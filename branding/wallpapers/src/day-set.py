#!/usr/bin/env python3
"""
The wallpapers for the day: paper and porcelain instead of night.

  day-set.py OUTDIR [name ...]       SCALE=0.25 for a quick look

Uses what make-set.py is built from.
"""
import importlib.util
import sys
from pathlib import Path

import cairocffi as cairo
import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("night", HERE / "make-set.py")
n = importlib.util.module_from_spec(spec)
spec.loader.exec_module(n)
from core import load, mark, wordmark  # noqa: E402
from core import mark_defs as night_defs  # noqa: E402

C = load(HERE.parents[2] / "themes/daylight.json")["colors"]
K, W, H = n.K, n.W, n.H
INK, RED = "#1B1E23", "#A3141F"


def mark_defs(c):
    """The mark in ink: silver has nothing to shine against on paper."""
    d = night_defs(c)
    for a, b in (("#F4F4F5", "#6A717C"), ("#B9BDC4", "#474D57"), ("#8D929B", "#2F343C"), ("#6E737C", "#1B1E23"), ("#C3C7CE", "#4A505A")):
        d = d.replace(a, b)
    return d


def paper(top="#F1EEE8", bottom="#DDD9D1"):
    return n.black(top, bottom)


def grain(im, much=1.6, seed=4):
    """Paper is never one even colour, and a gradient without it shows steps."""
    g = np.random.default_rng(seed).normal(0, much, (H, W)).astype(np.float32)
    return np.clip(im.astype(np.float32) + g[:, :, None], 0, 255).astype(np.uint8)


def shade(im, s, dx, dy, sigma, dark):
    """What a sheet throws on the one beneath it."""
    a = cv2.resize(n.bgra(s)[:, :, 3], (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    a = cv2.GaussianBlur(a, (0, 0), max(.5, sigma * K / 4))
    a = cv2.warpAffine(a, np.float32([[1, 0, dx * K / 4], [0, 1, dy * K / 4]]), (W // 4, H // 4), borderMode=cv2.BORDER_REPLICATE)
    k = 255 - cv2.resize(cv2.convertScaleAbs(a, alpha=dark), (W, H), interpolation=cv2.INTER_CUBIC)
    return cv2.multiply(im, cv2.merge([k, k, k]), scale=1 / 255)


def name(im, cx, cy, w):
    s, c = n.layer()
    n.put(c, n.svg(f"<defs>{mark_defs(C)}</defs>{mark(C)}", w * .56, "0 0 1440 1320"), cx - w * .28, cy - w * .56)
    n.put(c, n.svg(wordmark(C, light=INK), w, "0 0 1292 150"), cx - w / 2, cy)
    n.text(c, "ARCH OS", cx, cy + w * .205, w * .07, INK, .8, w * .022)
    return n.over(im, s)


def porcelain():
    """Slabs of paper, one behind the other, and the slash between them."""
    im = paper("#F4F1EC", "#E6E2DB")
    for x, w, p, q in ((2900, 2200, "#D9D5CD", "#C9C5BD"), (3150, 1800, "#ECE9E3", "#DAD6CE"), (-1500, 1500, "#E2DED7", "#D2CEC6"), (-1700, 1350, "#F6F4F0", "#E8E5DF")):
        s, c = n.layer()
        n.poly(c, [(x + 900, -20), (x + 900 + w, -20), (x + w, 2180), (x, 2180)])
        n.grad(c, x + 900, 0, x + w, 2160, (0, p, 1), (1, q, 1))
        c.fill()
        im = n.over(shade(im, s, 26 if x < 0 else -26, 18, 46, .3), s)
    s, c = n.layer()
    for x, w, a in ((2790, 46, 1), (2872, 10, .9), (-120, 14, 1)):
        n.poly(c, [(x + 900, -20), (x + 900 + w, -20), (x + w, 2180), (x, 2180)])
        n.grad(c, x + 900, 0, x, 2160, (0, "#D2333F", a), (1, RED, a))
        c.fill()
    return grain(name(n.over(shade(im, s, 10, 10, 18, .3), s), 1920, 1010, 820))


def ridge(rnd, base, high, rough):
    """A line of hills across the picture: noise in ever smaller steps."""
    x = np.linspace(0, 1, 1921)
    y = np.zeros_like(x)
    for o in range(1, 9):
        k = 2 ** o + 1
        y += np.interp(x, np.linspace(0, 1, k), rnd.uniform(-1, 1, k)) * rough ** o
    return list(zip(x * 3840, base - y * high))


def morning():
    """Hills cut from sheets of paper, and the sun coming up between them."""
    im = paper("#EFE9E2", "#F3DCD3")
    s, c = n.layer()
    c.arc(2480, 900, 330, 0, 6.3)
    n.grad(c, 2480, 570, 2480, 1230, (0, "#C92A36", 1), (1, "#E0646A", 1))
    c.fill()
    im = n.over(n.over(im, halo(2480, 900, 1100, "#E8867F", .42)), s)
    rnd = np.random.default_rng(23)
    far, near = np.array([0xE6, 0xCF, 0xC9]), np.array([0x24, 0x33, 0x4D])
    for i in range(7):
        t = i / 6
        col = "#%02X%02X%02X" % tuple(int(v) for v in far + (near - far) * t ** 1.25)
        s, c = n.layer()
        pts = ridge(rnd, 1080 + i * 165, 250 + i * 12, .52)
        n.poly(c, pts + [(3840, 2200), (0, 2200)])
        n.grad(c, 0, 900 + i * 150, 0, 1700 + i * 130, (0, col, 1), (1, col, .93))
        c.fill()
        im = n.over(shade(im, s, 0, -14, 30, .16), s)
    return grain(im)


def halo(x, y, r, col, a, full=0):
    s, c = n.layer()
    n.radial(c, x, y, r, (0, col, a), (full, col, a), (1, col, 0))
    c.paint()
    return s


def contour():
    """A map: the heights of a country that is not there, one of them in red."""
    im = paper("#F2EFE9", "#E3DFD7")
    rnd = np.random.default_rng(11)
    h, w = 540, 960
    z = np.zeros((h, w), np.float32)
    for o, k in enumerate((3, 5, 9, 17)):
        z += cv2.resize(rnd.random((k, k * 2)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC) / 1.9 ** o
    z = cv2.GaussianBlur((z - z.min()) / (z.max() - z.min()), (0, 0), 7)
    s, c = n.layer()
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    for i in range(3, 30):
        lines, _ = cv2.findContours((z > i / 31).astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
        big, hot = i % 5 == 0, i == 19
        n.ink(c, RED if hot else "#16305A" if big else "#8E949E", .95 if hot else .5 if big else .5)
        c.set_line_width(7 if hot else 3.4 if big else 1.8)
        for l in lines:
            p = l[:, 0].astype(np.float32)
            if len(p) < 40:
                continue
            m = np.ones(9) / 9                  # the corners of the grid it was found on
            q = np.stack([np.convolve(np.pad(p[:, d], 4, mode="wrap"), m, "valid") for d in (0, 1)], 1)
            edge = (p[:, 0] < 2) | (p[:, 0] > w - 3) | (p[:, 1] < 2) | (p[:, 1] > h - 3)
            on = False
            for (a, b), e in zip(q * 4, edge):
                if e:
                    on = False
                elif on:
                    c.line_to(a, b)
                else:
                    c.move_to(a, b)
                    on = True
            c.stroke()
    im = n.over(im, s)
    return grain(name(n.over(im, halo(1920, 960, 900, "#EEEBE5", 1, .55)), 1920, 1010, 760))


def draft():
    """The mark as it is constructed, on the paper it was drawn on."""
    im = paper("#F0EDE7", "#E5E1D9")
    s, c = n.layer()
    for step, a, w in ((60, .10, 1.2), (300, .22, 1.8)):
        n.ink(c, "#16305A", a)
        c.set_line_width(w)
        for x in range(0, 3841, step):
            n.poly(c, [(x, 0), (x, 2160)], False)
        for y in range(0, 2161, step):
            n.poly(c, [(0, y), (3840, y)], False)
        c.stroke()
    cx, cy = 1920, 1020
    n.ink(c, "#16305A", .5)
    c.set_line_width(2.4)
    for r in (300, 460, 620, 840):
        c.new_sub_path()
        c.arc(cx, cy, r, 0, 6.2832)
    c.stroke()
    c.set_dash([26, 12, 4, 12])
    for dx in (-.42, .42):
        n.poly(c, [(cx - 1100 * dx, cy - 1100), (cx + 1100 * dx, cy + 1100)], False)
    n.poly(c, [(cx - 1300, cy), (cx + 1300, cy)], False)
    n.poly(c, [(cx, cy - 960), (cx, cy + 960)], False)
    c.stroke()
    c.set_dash([])
    n.ink(c, RED, .9)
    c.set_line_width(3)
    for x, y in ((cx - 620, cy), (cx + 620, cy), (cx, cy - 620), (cx, cy + 620)):
        n.poly(c, [(x - 22, y), (x + 22, y)], False)
        n.poly(c, [(x, y - 22), (x, y + 22)], False)
    c.stroke()
    n.put(c, n.svg(f"<defs>{mark_defs(C)}</defs>{mark(C)}", 760, "0 0 1440 1320"), cx - 380, cy - 380)
    n.put(c, n.svg(wordmark(C, light=INK), 440, "0 0 1292 150"), 3240, 1940)
    n.ink(c, INK, .7)
    c.set_line_width(2)
    c.rectangle(3180, 1880, 560, 170)
    c.stroke()
    return grain(n.over(im, s))


SCENES = {f.__name__: f for f in (porcelain, morning, contour, draft)}

if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for k in sys.argv[2:] or SCENES:
        cv2.imwrite(str(out / f"{k}.jpg"), SCENES[k](), [cv2.IMWRITE_JPEG_QUALITY, 90, cv2.IMWRITE_JPEG_PROGRESSIVE, 1, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, 0x111111])
        print(k)
