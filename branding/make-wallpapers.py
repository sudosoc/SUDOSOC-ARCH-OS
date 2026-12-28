#!/usr/bin/env python3
"""
Draw the SUDOSOC wallpapers.

Vector, in the design language of the brand sheets: angular HUD frames,
corner brackets, thin rule lines, a silver-to-red gradient, deep black.
Drawn rather than photographed because a drawing is exact at any size,
and a wallpaper is the one image on the machine that gets looked at all
day at full resolution.

  make-wallpapers.py <out-dir> [width height]
"""
import math
import os
import sys

import cairocffi as cairo

W, H = 2560, 1440


def hexc(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def new(w, h, bg):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    c = cairo.Context(s)
    c.set_source_rgb(*bg)
    c.paint()
    return s, c


def vignette(c, w, h, strength=0.75):
    g = cairo.RadialGradient(w / 2, h / 2, min(w, h) * 0.12,
                             w / 2, h / 2, max(w, h) * 0.78)
    g.add_color_stop_rgba(0, 0, 0, 0, 0)
    g.add_color_stop_rgba(1, 0, 0, 0, strength)
    c.set_source(g)
    c.rectangle(0, 0, w, h)
    c.fill()


def bracket(c, x, y, size, thick, col, flip_x=1, flip_y=1, alpha=1.0):
    """The angular corner mark that runs through every SUDOSOC surface."""
    c.save()
    c.translate(x, y)
    c.scale(flip_x, flip_y)
    c.set_source_rgba(*col, alpha)
    c.set_line_width(thick)
    c.set_line_cap(cairo.LINE_CAP_SQUARE)
    c.move_to(0, size)
    c.line_to(0, size * 0.34)
    c.line_to(size * 0.34, 0)
    c.line_to(size, 0)
    c.stroke()
    c.restore()


def rule(c, x0, y0, x1, y1, col, thick=1.0, alpha=0.5):
    c.set_source_rgba(*col, alpha)
    c.set_line_width(thick)
    c.move_to(x0, y0)
    c.line_to(x1, y1)
    c.stroke()


def mark(c, cx, cy, r, accent, text, alpha=1.0):
    c.save()
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_source_rgba(*accent, alpha)
    c.set_line_width(r * 0.095)
    c.arc(cx, cy, r, math.radians(-108), math.radians(122))
    c.stroke()
    c.set_source_rgba(*accent, alpha * 0.72)
    c.set_line_width(r * 0.048)
    c.arc(cx, cy, r * 0.66, math.radians(62), math.radians(382))
    c.stroke()
    c.set_source_rgba(*accent, alpha)
    c.rectangle(cx - r * 0.17, cy - r * 0.2, r * 0.34, r * 0.4)
    c.fill()
    for a in (-108, 12, 132):
        c.set_source_rgba(*text, alpha)
        c.arc(cx + r * math.cos(math.radians(a)),
              cy + r * math.sin(math.radians(a)), r * 0.062, 0, 2 * math.pi)
        c.fill()
    c.restore()


# ------------------------------------------------------------- wallpapers

def wp_hud(c, w, h, pal):
    """Corner brackets, a centred mark, and a faint grid. The house look."""
    bg, accent, text, dim = pal
    # grid
    step = w / 48
    for i in range(int(w / step) + 1):
        rule(c, i * step, 0, i * step, h, dim, 1, 0.16)
    for i in range(int(h / step) + 1):
        rule(c, 0, i * step, w, i * step, dim, 1, 0.16)

    glow = cairo.RadialGradient(w / 2, h * 0.48, 0, w / 2, h * 0.48, w * 0.34)
    glow.add_color_stop_rgba(0, *accent, 0.17)
    glow.add_color_stop_rgba(1, *accent, 0)
    c.set_source(glow)
    c.rectangle(0, 0, w, h)
    c.fill()

    mark(c, w / 2, h * 0.47, h * 0.16, accent, text)

    m, s, t = w * 0.045, h * 0.12, max(2.0, w / 900)
    bracket(c, m, m, s, t, accent, 1, 1, 0.9)
    bracket(c, w - m, m, s, t, accent, -1, 1, 0.9)
    bracket(c, m, h - m, s, t, accent, 1, -1, 0.9)
    bracket(c, w - m, h - m, s, t, accent, -1, -1, 0.9)
    rule(c, m * 1.6, h * 0.5, w * 0.34, h * 0.5, accent, t * 0.6, 0.35)
    rule(c, w - m * 1.6, h * 0.5, w * 0.66, h * 0.5, accent, t * 0.6, 0.35)
    vignette(c, w, h, 0.55)


def wp_ridge(c, w, h, pal):
    """Layered ridges under a low sun - the quietest of the set."""
    bg, accent, text, dim = pal
    # The glow belongs near the horizon, not across the whole sky: a red
    # wash from the top edge reads as a colour cast rather than as light.
    sky = cairo.LinearGradient(0, 0, 0, h * 0.72)
    sky.add_color_stop_rgba(0, *bg, 1)
    sky.add_color_stop_rgba(0.55, *bg, 1)
    sky.add_color_stop_rgba(0.82, *accent, 0.13)
    sky.add_color_stop_rgba(1, *accent, 0.34)
    c.set_source(sky)
    c.rectangle(0, 0, w, h)
    c.fill()

    sun = cairo.RadialGradient(w * 0.63, h * 0.655, 0, w * 0.63, h * 0.655, h * 0.22)
    sun.add_color_stop_rgba(0, *text, 0.62)
    sun.add_color_stop_rgba(0.35, *accent, 0.30)
    sun.add_color_stop_rgba(1, *accent, 0)
    c.set_source(sun)
    c.rectangle(0, 0, w, h)
    c.fill()

    import random
    rnd = random.Random(7)
    # Straight segments with sharp summits. Bezier curves between random
    # control points give rounded humps, which read as hills rather than
    # as a ridge line.
    layers = 7
    for i in range(layers):
        depth = i / (layers - 1)
        base = h * (0.635 + 0.075 * i)
        amp = h * (0.20 - 0.021 * i)
        peaks = 5 + i * 2
        c.move_to(-20, h + 20)
        c.line_to(-20, base)
        for k in range(peaks + 1):
            x = -20 + (w + 40) * k / peaks
            # alternate summits and saddles so the silhouette has teeth
            if k % 2:
                y = base - amp * rnd.uniform(0.62, 1.0)
            else:
                y = base - amp * rnd.uniform(0.0, 0.26)
            c.line_to(x, y)
        c.line_to(w + 20, h + 20)
        c.close_path()
        shade = 0.030 + 0.040 * (1 - depth)
        c.set_source_rgb(shade, shade, shade + 0.010)
        c.fill()
    rule(c, 0, h * 0.945, w, h * 0.945, accent, max(2, h / 400), 0.65)
    vignette(c, w, h, 0.6)


def wp_circuit(c, w, h, pal):
    """Traces fanning from the mark - the busiest, for a single screen."""
    bg, accent, text, dim = pal
    import random
    rnd = random.Random(19)
    cx, cy = w * 0.5, h * 0.5
    for _ in range(190):
        a = rnd.uniform(0, 2 * math.pi)
        r0 = h * rnd.uniform(0.18, 0.26)
        r1 = r0 + h * rnd.uniform(0.08, 0.52)
        x0, y0 = cx + r0 * math.cos(a), cy + r0 * math.sin(a)
        c.move_to(x0, y0)
        steps = rnd.randint(2, 4)
        x, y, rr = x0, y0, r0
        for _ in range(steps):
            rr += (r1 - r0) / steps
            a += rnd.choice([-1, 1]) * rnd.uniform(0.02, 0.1)
            nx, ny = cx + rr * math.cos(a), cy + rr * math.sin(a)
            c.line_to(nx, y)
            c.line_to(nx, ny)
            x, y = nx, ny
        c.set_source_rgba(*accent, rnd.uniform(0.10, 0.42))
        c.set_line_width(max(1.0, w / 1700) * rnd.uniform(0.7, 2.0))
        c.stroke()
        if rnd.random() < 0.26:
            c.arc(x, y, max(1.6, w / 850), 0, 2 * math.pi)
            c.set_source_rgba(*accent, 0.7)
            c.fill()
    mark(c, cx, cy, h * 0.15, accent, text)
    m, s, t = w * 0.04, h * 0.1, max(2.0, w / 950)
    bracket(c, m, m, s, t, dim, 1, 1, 0.8)
    bracket(c, w - m, h - m, s, t, dim, -1, -1, 0.8)
    vignette(c, w, h, 0.72)


def wp_void(c, w, h, pal):
    """Almost nothing: one horizon line and the mark, small and off centre."""
    bg, accent, text, dim = pal
    # Keep the field black and put the only light in a narrow band at the
    # horizon. The earlier version washed the whole frame, which banded on
    # an 8-bit display and looked muddy rather than empty.
    c.set_source_rgb(*bg)
    c.rectangle(0, 0, w, h)
    c.fill()

    band = cairo.LinearGradient(0, h * 0.52, 0, h * 0.84)
    band.add_color_stop_rgba(0, *accent, 0)
    band.add_color_stop_rgba(0.55, *accent, 0.16)
    band.add_color_stop_rgba(1, *accent, 0)
    c.set_source(band)
    c.rectangle(0, h * 0.52, w, h * 0.32)
    c.fill()

    rule(c, 0, h * 0.68, w, h * 0.68, accent, max(1.5, h / 650), 0.80)
    for i in range(1, 6):
        rule(c, w * 0.08 * i, h * 0.68 + i * h * 0.021,
             w - w * 0.08 * i, h * 0.68 + i * h * 0.021, accent, 1, 0.26 / i)
    mark(c, w * 0.78, h * 0.34, h * 0.085, accent, text, 0.92)
    bracket(c, w * 0.045, h * 0.045, h * 0.09, max(2.0, w / 1000), dim, 1, 1, .7)
    bracket(c, w - w * 0.045, h - h * 0.045, h * 0.09,
            max(2.0, w / 1000), dim, -1, -1, .7)
    vignette(c, w, h, 0.42)


STYLES = {"hud": wp_hud, "ridge": wp_ridge, "circuit": wp_circuit,
          "void": wp_void}

PALETTES = {
    "blood-moon": ("#070707", "#C21F2E", "#E8E6E3", "#2A2A2A"),
    "crimson":    ("#0A0A0C", "#FF2D46", "#F2F2F4", "#32323C"),
    "deep-navy":  ("#070707", "#2A5894", "#E8E6E3", "#242424"),
    "toxic":      ("#050806", "#3DD68C", "#D6F5DE", "#1D2A21"),
    "ember":      ("#0C0907", "#E8822A", "#F0E6DC", "#2E2421"),
}


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "wallpapers"
    w = int(sys.argv[2]) if len(sys.argv) > 2 else W
    h = int(sys.argv[3]) if len(sys.argv) > 3 else H
    os.makedirs(out, exist_ok=True)
    n = 0
    for pname, pal in PALETTES.items():
        p = tuple(hexc(x) for x in pal)
        for sname, fn in STYLES.items():
            s, c = new(w, h, p[0])
            fn(c, w, h, p)
            s.write_to_png(os.path.join(out, f"sudosoc-{sname}-{pname}.png"))
            n += 1
    print(f"  {n} wallpapers at {w}x{h} -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
