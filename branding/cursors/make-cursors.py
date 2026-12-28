#!/usr/bin/env python3
"""
Build the SUDOSOC cursor theme.

The shapes come from the SUDO REAPER sheet: a hollow silver arrow with a
red wedge inside it, and a companion glyph at the lower right for the
states that need one.

Drawn as vectors and rendered per size rather than scaled from one raster.
A cursor is looked at closely at 24 pixels and at 64, and a resampled
bitmap is soft at both. The Xcursor container is written here directly -
xcursorgen is a thin wrapper over a documented format, and doing it in
process means the hotspot is exact at every size instead of rounded twice.
"""

import math
import os
import struct
import sys
from pathlib import Path

import cairocffi as cairo

# Palette. The sheet is silver-to-white with a red core; these are the
# SUDOSOC values rather than eyedropped approximations.
SILVER_HI = (0.98, 0.98, 0.99)
SILVER_LO = (0.62, 0.64, 0.68)
RED_HI = (0.92, 0.16, 0.22)
RED_LO = (0.55, 0.05, 0.09)
INK = (0.04, 0.04, 0.05)

SIZES = [24, 32, 48, 64, 96]
NOMINAL = 32  # the size the drawing is authored at


# --------------------------------------------------------------- drawing


def ctx_for(size):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    c = cairo.Context(surf)
    c.scale(size / NOMINAL, size / NOMINAL)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    return surf, c


def silver(c, x0, y0, x1, y1):
    g = cairo.LinearGradient(x0, y0, x1, y1)
    g.add_color_stop_rgba(0, *SILVER_HI, 1)
    g.add_color_stop_rgba(1, *SILVER_LO, 1)
    return g


def red(c, x0, y0, x1, y1):
    g = cairo.LinearGradient(x0, y0, x1, y1)
    g.add_color_stop_rgba(0, *RED_HI, 1)
    g.add_color_stop_rgba(1, *RED_LO, 1)
    return g


def arrow_path(c):
    """The REAPER silhouette: a narrow angular arrow with a notched tail."""
    c.move_to(2.0, 1.4)
    c.line_to(2.0, 22.6)
    c.line_to(7.2, 17.8)
    c.line_to(10.6, 25.6)
    c.line_to(14.2, 24.0)
    c.line_to(10.9, 16.5)
    c.line_to(17.6, 15.9)
    c.close_path()


def draw_arrow(c, hollow=True):
    # A dark edge first so the cursor stays legible on a light window,
    # which an all-silver outline does not.
    c.save()
    arrow_path(c)
    c.set_source_rgba(*INK, 0.85)
    c.set_line_width(2.6)
    c.stroke()
    c.restore()

    c.save()
    arrow_path(c)
    c.set_source(silver(c, 2, 1, 17, 25))
    c.set_line_width(1.5)
    c.stroke_preserve()
    # The body is only filled on the hollow variant's inner wedge, so the
    # cursor never hides the pixel it is pointing at.
    if hollow:
        c.set_source_rgba(0.07, 0.07, 0.09, 0.55)
    else:
        c.set_source(silver(c, 2, 1, 17, 25))
    c.fill()
    c.restore()

    # the red wedge
    c.save()
    c.move_to(4.1, 5.0)
    c.line_to(4.1, 18.4)
    c.line_to(7.9, 14.8)
    c.line_to(10.4, 20.4)
    c.line_to(11.6, 19.8)
    c.line_to(9.1, 14.2)
    c.line_to(13.3, 13.9)
    c.close_path()
    c.set_source(red(c, 4, 5, 13, 20))
    c.fill()
    c.restore()


def glyph_ring(c, x, y, r, col):
    c.save()
    c.set_line_width(1.8)
    c.arc(x, y, r, 0, 2 * math.pi)
    c.set_source_rgba(*INK, 0.8)
    c.set_line_width(3.0)
    c.stroke_preserve()
    c.set_source_rgba(*col, 1)
    c.set_line_width(1.8)
    c.stroke()
    c.restore()


def stroke_both(c, width, col):
    """Every glyph gets a dark halo then the colour, so none of them
    disappear against a window of their own shade."""
    c.save()
    c.set_source_rgba(*INK, 0.8)
    c.set_line_width(width + 1.6)
    c.stroke_preserve()
    c.set_source_rgba(*col, 1)
    c.set_line_width(width)
    c.stroke()
    c.restore()


def g_hourglass(c, x, y, s=1.0):
    c.save()
    c.translate(x, y)
    c.scale(s, s)
    c.move_to(-3.4, -4.6); c.line_to(3.4, -4.6)
    c.line_to(-3.4, 4.6);  c.line_to(3.4, 4.6)
    c.close_path()
    stroke_both(c, 1.5, SILVER_HI)
    c.move_to(-2.1, 3.4); c.line_to(2.1, 3.4); c.line_to(0, 0.6)
    c.close_path()
    c.set_source_rgba(*RED_HI, 1); c.fill()
    c.restore()


def g_question(c, x, y):
    c.save()
    c.translate(x, y)
    c.move_to(-2.2, -2.2)
    c.curve_to(-2.2, -5.0, 2.4, -5.0, 2.4, -2.2)
    c.curve_to(2.4, -0.2, 0.1, 0.0, 0.1, 2.0)
    stroke_both(c, 1.6, SILVER_HI)
    c.arc(0.1, 4.2, 0.95, 0, 2 * math.pi)
    c.set_source_rgba(*SILVER_HI, 1); c.fill()
    c.restore()


def g_forbidden(c, x, y):
    glyph_ring(c, x, y, 4.0, RED_HI)
    c.save()
    c.move_to(x - 2.8, y + 2.8); c.line_to(x + 2.8, y - 2.8)
    stroke_both(c, 1.8, RED_HI)
    c.restore()


def g_plus(c, x, y, col=SILVER_HI):
    c.save()
    c.move_to(x - 3.2, y); c.line_to(x + 3.2, y)
    c.move_to(x, y - 3.2); c.line_to(x, y + 3.2)
    stroke_both(c, 1.7, col)
    c.restore()


def g_minus(c, x, y, col=SILVER_HI):
    c.save()
    c.move_to(x - 3.2, y); c.line_to(x + 3.2, y)
    stroke_both(c, 1.7, col)
    c.restore()


def g_link(c, x, y):
    c.save()
    c.translate(x, y)
    for sx in (-1, 1):
        c.save(); c.scale(sx, 1)
        c.move_to(0.4, -1.6)
        c.curve_to(2.8, -3.8, 5.0, -1.4, 3.0, 0.6)
        stroke_both(c, 1.5, SILVER_HI)
        c.restore()
    c.move_to(-1.6, -0.5); c.line_to(1.6, -0.5)
    stroke_both(c, 1.4, RED_HI)
    c.restore()


def g_dots(c, x, y, filled):
    for i in range(8):
        a = i * math.pi / 4
        px, py = x + 3.6 * math.cos(a), y + 3.6 * math.sin(a)
        c.arc(px, py, 0.85, 0, 2 * math.pi)
        c.set_source_rgba(*(RED_HI if i < filled else SILVER_LO), 1)
        c.fill()


def g_square(c, x, y, dashed=False):
    c.save()
    c.rectangle(x - 3.4, y - 3.0, 6.8, 6.0)
    if dashed:
        c.set_dash([1.8, 1.4])
    stroke_both(c, 1.5, SILVER_HI)
    c.restore()


# -------------------------------------------------------- whole cursors


def double_arrow(c, angle):
    """Resize cursors: two heads, red fill, dashed shaft - as on the sheet."""
    c.save()
    c.translate(16, 16)
    c.rotate(angle)
    for s in (-1, 1):
        c.save()
        c.scale(1, s)
        c.move_to(0, -10.5)
        c.line_to(-4.0, -5.0)
        c.line_to(4.0, -5.0)
        c.close_path()
        c.set_source_rgba(*INK, 0.8)
        c.set_line_width(3.0); c.stroke_preserve()
        c.set_source(red(c, 0, -10.5, 0, -5))
        c.fill_preserve()
        c.set_source_rgba(*SILVER_HI, 1); c.set_line_width(1.3); c.stroke()
        c.restore()
    c.set_dash([2.2, 1.8])
    c.move_to(0, -5.5); c.line_to(0, 5.5)
    stroke_both(c, 1.5, SILVER_HI)
    c.restore()


def four_arrow(c):
    c.save()
    c.translate(16, 16)
    for k in range(4):
        c.save()
        c.rotate(k * math.pi / 2)
        c.move_to(0, -11.0)
        c.line_to(-3.6, -6.2)
        c.line_to(3.6, -6.2)
        c.close_path()
        c.set_source_rgba(*INK, 0.8); c.set_line_width(2.8); c.stroke_preserve()
        c.set_source_rgba(*SILVER_HI, 1); c.fill()
        c.move_to(0, -6.4); c.line_to(0, -3.0)
        stroke_both(c, 1.5, SILVER_HI)
        c.restore()
    c.rectangle(-1.7, -1.7, 3.4, 3.4)
    c.set_source_rgba(*RED_HI, 1); c.fill()
    c.restore()


def crosshair(c):
    c.save()
    c.translate(16, 16)
    for k in range(4):
        c.save(); c.rotate(k * math.pi / 2)
        c.move_to(0, -10.5); c.line_to(0, -3.2)
        stroke_both(c, 1.6, SILVER_HI if k % 2 else RED_HI)
        c.restore()
    c.arc(0, 0, 1.0, 0, 2 * math.pi)
    c.set_source_rgba(*RED_HI, 1); c.fill()
    c.restore()


def ibeam(c):
    c.save()
    c.translate(16, 16)
    c.move_to(0, -9); c.line_to(0, 9)
    c.move_to(-3.4, -9); c.line_to(3.4, -9)
    c.move_to(-3.4, 9); c.line_to(3.4, 9)
    stroke_both(c, 1.7, SILVER_HI)
    c.restore()


def hand(c, closed=False):
    c.save()
    c.translate(15, 16)
    c.scale(1.05, 1.05)
    top = -2.0 if closed else -8.0
    c.move_to(-4.6, 2.0)
    c.line_to(-4.6, -1.0)
    c.curve_to(-4.6, -3.0, -2.2, -3.0, -2.2, -1.0)
    c.line_to(-2.2, top)
    c.curve_to(-2.2, top - 1.8, 0.2, top - 1.8, 0.2, top)
    c.line_to(0.2, -1.6)
    c.curve_to(0.2, -3.2, 2.4, -3.2, 2.4, -1.6)
    c.line_to(2.4, -0.6)
    c.curve_to(2.4, -2.0, 4.6, -2.0, 4.6, -0.6)
    c.line_to(4.6, 4.2)
    c.curve_to(4.6, 8.4, -4.6, 8.4, -4.6, 3.6)
    c.close_path()
    c.set_source_rgba(*INK, 0.85); c.set_line_width(2.8); c.stroke_preserve()
    c.set_source_rgba(0.09, 0.09, 0.11, 0.6); c.fill_preserve()
    c.set_source(silver(c, -5, -8, 5, 8)); c.set_line_width(1.4); c.stroke()
    c.move_to(-3.2, 4.0); c.line_to(3.2, 4.0); c.line_to(3.2, 6.0)
    c.curve_to(0, 8.0, -3.2, 7.0, -3.2, 5.4)
    c.close_path()
    c.set_source_rgba(*RED_HI, 0.9); c.fill()
    c.restore()


def with_glyph(fn):
    def draw(c):
        draw_arrow(c)
        fn(c)
    return draw


CURSORS = {
    "left_ptr":        (lambda c: draw_arrow(c), (2, 2)),
    "wait":            (with_glyph(lambda c: g_hourglass(c, 22, 20)), (2, 2)),
    "progress":        (with_glyph(lambda c: g_dots(c, 22, 20, 3)), (2, 2)),
    "help":            (with_glyph(lambda c: g_question(c, 22, 19)), (2, 2)),
    "not-allowed":     (with_glyph(lambda c: g_forbidden(c, 22, 20)), (2, 2)),
    "copy":            (with_glyph(lambda c: g_plus(c, 22, 20)), (2, 2)),
    "dnd-none":        (with_glyph(lambda c: g_minus(c, 22, 20)), (2, 2)),
    "alias":           (with_glyph(lambda c: g_link(c, 22, 20)), (2, 2)),
    "cell":            (with_glyph(lambda c: g_square(c, 22, 20, True)), (2, 2)),
    "text":            (ibeam, (16, 16)),
    "crosshair":       (crosshair, (16, 16)),
    "move":            (four_arrow, (16, 16)),
    "ns-resize":       (lambda c: double_arrow(c, 0), (16, 16)),
    "ew-resize":       (lambda c: double_arrow(c, math.pi / 2), (16, 16)),
    # cairo rotates clockwise because y grows downward, so a vertical
    # arrow turned by -45 degrees lies on the NW-SE diagonal, not the
    # NE-SW one. Getting these the wrong way round shows the opposite
    # diagonal from the corner being dragged, which reads as the theme
    # being broken rather than as a sign error.
    "nwse-resize":     (lambda c: double_arrow(c, -math.pi / 4), (16, 16)),
    "nesw-resize":     (lambda c: double_arrow(c, math.pi / 4), (16, 16)),
    "pointer":         (lambda c: hand(c, False), (10, 4)),
    "grabbing":        (lambda c: hand(c, True), (10, 6)),
}

# Every other name a toolkit might ask for. A theme that defines only the
# modern names falls back to whatever is underneath for the rest, and the
# desktop ends up mixing two cursor sets.
ALIASES = {
    "left_ptr": ["default", "arrow", "top_left_arrow", "left_arrow"],
    "wait": ["watch", "0426c94ea35c87780ff01dc239897213"],
    "progress": ["left_ptr_watch", "half-busy",
                 "00000000000000020006000e7e9ffc3f",
                 "08e8e1c95fe2fc01f976f1e063a24ccd",
                 "3ecb610c1bf2410f44200f48c40d3599"],
    "help": ["question_arrow", "whats_this", "dnd-ask",
             "5c6cd98b3f3ebcb1f9c7f1c204630408",
             "d9ce0ab605698f320427677b458ad60b"],
    "not-allowed": ["crossed_circle", "forbidden", "no-drop", "dnd-no-drop",
                    "03b6e0fcb3499374a867c041f52298f0"],
    "copy": ["dnd-copy", "1081e37283d90000800003c07f3ef6bf",
             "6407b0e94181790501fd1e167b474872"],
    "alias": ["dnd-link", "link", "3085a0e285430894940527032f8b26df",
              "640fb0e74195791501fd1ed57b41487f",
              "a2a266d0498c3104214a47bd64ab0fc8"],
    "cell": ["plus", "dnd-cell"],
    "text": ["xterm", "ibeam"],
    "crosshair": ["cross", "tcross", "color-picker", "cross_reverse"],
    "move": ["fleur", "all-scroll", "size_all", "dnd-move",
             "4498f0e0c1937ffe01fd06f973665830",
             "9081237383d90e509aa00f00170e968f"],
    "ns-resize": ["sb_v_double_arrow", "v_double_arrow", "size_ver",
                  "double_arrow", "n-resize", "s-resize", "row-resize",
                  "top_side", "bottom_side",
                  "00008160000006810000408080010102"],
    "ew-resize": ["sb_h_double_arrow", "h_double_arrow", "size_hor",
                  "e-resize", "w-resize", "col-resize",
                  "left_side", "right_side",
                  "028006030e0e7ebffc7f7070c0600140"],
    "nwse-resize": ["size_fdiag", "bd_double_arrow", "nw-resize", "se-resize",
                    "top_left_corner", "bottom_right_corner",
                    "c7088f0f3e6c8088236ef8e1e3e70000"],
    "nesw-resize": ["size_bdiag", "fd_double_arrow", "ne-resize", "sw-resize",
                    "top_right_corner", "bottom_left_corner",
                    "fcf1c3c7cd4491d801f1e1c78f100000"],
    "pointer": ["hand", "hand1", "hand2", "pointing_hand", "grab",
                "openhand", "e29285e634086352946a0e7090d73106",
                "9d800788f1b08800ae810202380a0822"],
    "grabbing": ["closedhand", "dnd-move", "fleur_closed",
                 "208530c400c041818281048008011002"],
}


# ----------------------------------------------------- Xcursor container


def xcursor_bytes(images):
    """Pack rendered frames into the Xcursor format.

    images: list of (nominal_size, width, height, xhot, yhot, BGRA bytes)
    """
    MAGIC = b"Xcur"
    IMAGE_TYPE = 0xFFFD0002
    header = struct.pack("<4sIII", MAGIC, 16, 0x00010000, len(images))

    toc_size = 12 * len(images)
    offset = 16 + toc_size
    toc = b""
    chunks = []
    for nominal, w, h, xh, yh, pixels in images:
        toc += struct.pack("<III", IMAGE_TYPE, nominal, offset)
        chunk = struct.pack("<IIIIIIII", 36, IMAGE_TYPE, nominal, 1,
                            w, h, xh, yh) + struct.pack("<I", 0) + pixels
        chunks.append(chunk)
        offset += len(chunk)
    return header + toc + b"".join(chunks)


def render(draw, hotspot, size):
    surf, c = ctx_for(size)
    draw(c)
    surf.flush()
    data = bytes(surf.get_data())
    stride = surf.get_stride()
    # cairo gives premultiplied ARGB in native order; Xcursor wants the
    # same bytes, but the row may be padded, so copy row by row.
    out = bytearray()
    for y in range(size):
        out += data[y * stride: y * stride + size * 4]
    hx = round(hotspot[0] * size / NOMINAL)
    hy = round(hotspot[1] * size / NOMINAL)
    return (size, size, size, hx, hy, bytes(out))


def main():
    out_root = Path(sys.argv[1] if len(sys.argv) > 1 else "SUDOSOC-cursors")
    theme = out_root / "SUDOSOC" / "cursors"
    theme.mkdir(parents=True, exist_ok=True)

    for name, (draw, hotspot) in CURSORS.items():
        frames = [render(draw, hotspot, s) for s in SIZES]
        (theme / name).write_bytes(xcursor_bytes(frames))

    links = 0
    for target, names in ALIASES.items():
        for n in names:
            p = theme / n
            if p.exists() or p.is_symlink():
                p.unlink()
            p.symlink_to(target)
            links += 1

    (out_root / "SUDOSOC" / "index.theme").write_text(
        "[Icon Theme]\nName=SUDOSOC\n"
        "Comment=SUDOSOC ARCH OS - SUDO REAPER\n"
        "Inherits=breeze_cursors\n")
    (out_root / "SUDOSOC" / "cursor.theme").write_text(
        "[Icon Theme]\nInherits=SUDOSOC\n")

    print(f"  {len(CURSORS)} cursors, {len(SIZES)} sizes each, {links} aliases")
    print(f"  -> {theme}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
