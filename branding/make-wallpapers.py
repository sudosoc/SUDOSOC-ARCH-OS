#!/usr/bin/env python3
"""Generate the SUDOSOC OS wallpapers from the brand palette.

Run from the project root:   python3 branding/make-wallpapers.py
Requires cairocffi:          pip install cairocffi
"""
from __future__ import annotations

import math
from pathlib import Path

import cairocffi as cairo

W, H = 2560, 1440
OUT = Path(__file__).resolve().parent / "wallpapers"

BLACK = (0x0A / 255, 0x0A / 255, 0x0A / 255)
PANEL = (0x14 / 255, 0x14 / 255, 0x14 / 255)
LIGHTGRAY = (0x8A / 255, 0x8A / 255, 0x8A / 255)
NAVY = (0x2A / 255, 0x58 / 255, 0x94 / 255)
BLOOD = (0x8B / 255, 0x1A / 255, 0x26 / 255)
OFFWHITE = (0xE8 / 255, 0xE6 / 255, 0xE3 / 255)


def surface() -> tuple[cairo.ImageSurface, cairo.Context]:
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    ctx = cairo.Context(surf)
    ctx.set_antialias(cairo.ANTIALIAS_BEST)
    return surf, ctx


def fill_bg(ctx: cairo.Context, top: tuple, bottom: tuple) -> None:
    grad = cairo.LinearGradient(0, 0, 0, H)
    grad.add_color_stop_rgb(0, *top)
    grad.add_color_stop_rgb(1, *bottom)
    ctx.set_source(grad)
    ctx.paint()


def obsidian() -> None:
    """Quiet: one open ring off to the right, a faint grid behind it."""
    surf, ctx = surface()
    fill_bg(ctx, PANEL, BLACK)

    ctx.set_line_width(1)
    ctx.set_source_rgba(*OFFWHITE, 0.022)
    for x in range(0, W + 1, 80):
        ctx.move_to(x + 0.5, 0); ctx.line_to(x + 0.5, H)
    for y in range(0, H + 1, 80):
        ctx.move_to(0, y + 0.5); ctx.line_to(W, y + 0.5)
    ctx.stroke()

    cx, cy = W * 0.70, H * 0.48

    for radius, alpha, width in ((520, 0.10, 2), (400, 0.16, 2), (300, 0.26, 3)):
        ctx.set_source_rgba(*NAVY, alpha)
        ctx.set_line_width(width)
        ctx.arc(cx, cy, radius, math.radians(-150), math.radians(85))
        ctx.stroke()

    ctx.set_source_rgba(*BLOOD, 0.85)
    ctx.rectangle(cx - 26, cy - 26, 52, 52)
    ctx.fill()

    ctx.set_source_rgba(*NAVY, 0.30)
    ctx.set_line_width(2)
    ctx.rectangle(cx - 46, cy - 46, 92, 92)
    ctx.stroke()

    surf.write_to_png(str(OUT / "sudosoc-obsidian.png"))


def blood_moon() -> None:
    """Darker: a single red disc low on the left, long horizon line."""
    surf, ctx = surface()
    fill_bg(ctx, (0.04, 0.03, 0.035), BLACK)

    cx, cy, r = W * 0.26, H * 0.62, 300

    glow = cairo.RadialGradient(cx, cy, r * 0.2, cx, cy, r * 2.6)
    glow.add_color_stop_rgba(0, *BLOOD, 0.26)
    glow.add_color_stop_rgba(1, *BLOOD, 0.0)
    ctx.set_source(glow)
    ctx.paint()

    disc = cairo.RadialGradient(cx - r * 0.3, cy - r * 0.3, 0, cx, cy, r)
    disc.add_color_stop_rgb(0, 0.42, 0.08, 0.12)
    disc.add_color_stop_rgb(1, *BLOOD)
    ctx.set_source(disc)
    ctx.arc(cx, cy, r, 0, math.tau)
    ctx.fill()

    ctx.set_source_rgba(*OFFWHITE, 0.07)
    ctx.set_line_width(1)
    ctx.move_to(0, H * 0.78); ctx.line_to(W, H * 0.78)
    ctx.stroke()

    ctx.set_source_rgba(*LIGHTGRAY, 0.25)
    for i in range(3):
        x = W * 0.74 + i * 42
        ctx.arc(x, H * 0.78, 4, 0, math.tau)
        ctx.fill()

    surf.write_to_png(str(OUT / "sudosoc-blood-moon.png"))


def deep_navy() -> None:
    """Three overlapping arcs — the three systems, drawn once."""
    surf, ctx = surface()
    fill_bg(ctx, (0.035, 0.05, 0.075), BLACK)

    cx, cy, r = W / 2, H / 2, 290
    offsets = (
        (cx, cy - r * 0.55, NAVY),
        (cx - r * 0.48, cy + r * 0.32, BLOOD),
        (cx + r * 0.48, cy + r * 0.32, LIGHTGRAY),
    )
    ctx.set_line_width(3)
    for ox, oy, colour in offsets:
        ctx.set_source_rgba(*colour, 0.5)
        ctx.arc(ox, oy, r, 0, math.tau)
        ctx.stroke()

    ctx.set_source_rgba(*OFFWHITE, 0.9)
    ctx.arc(cx, cy, 7, 0, math.tau)
    ctx.fill()

    surf.write_to_png(str(OUT / "sudosoc-deep-navy.png"))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    obsidian()
    blood_moon()
    deep_navy()
    for f in sorted(OUT.glob("*.png")):
        print(f"{f.name}  {f.stat().st_size // 1024} KB")
