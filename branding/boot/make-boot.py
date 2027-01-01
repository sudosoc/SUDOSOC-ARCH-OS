#!/usr/bin/env python3
"""
Draws the images the boot screens need, for one palette and one size.

  make-boot.py <palette.json> splash <style> <outdir> [height]
  make-boot.py <palette.json> grub <outdir> <background.jpg> [WxH]

Plymouth can move, fade and swap pictures and very little else, so every
frame of the ring is a picture. They are drawn at the height of the
screen they will be shown on, because it cannot scale without blurring.
"""
import math
import sys
from pathlib import Path

import cairocffi as cairo

sys.path[:0] = [str(Path(__file__).resolve().parent.parent / "identity"), "/usr/lib/sudosoc/identity"]
from core import FORM, LEG, PLATE, SLASH, load, mix, rgb  # noqa: E402


def col(h, a=1.0):
    return (*[v / 255 for v in rgb(h)], a)


def svgpath(cr, d):
    """The three commands the mark is written in: M, L, Q."""
    import re
    x = y = 0
    for cmd, args in re.findall(r"([MLQZ])([^MLQZ]*)", d):
        n = [float(v) for v in re.findall(r"-?[\d.]+", args)]
        if cmd == "M":
            cr.move_to(*n); x, y = n
        elif cmd == "L":
            cr.line_to(*n); x, y = n
        elif cmd == "Q":
            for i in range(0, len(n), 4):
                a, b, e, f = n[i:i + 4]
                cr.curve_to(x + 2 / 3 * (a - x), y + 2 / 3 * (b - y), e + 2 / 3 * (a - e), f + 2 / 3 * (b - f), e, f)
                x, y = e, f
        else:
            cr.close_path()


def surf(w, h):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, max(1, int(round(w))), max(1, int(round(h))))
    return s, cairo.Context(s)


def draw_mark(cr, c, size, only=None):
    k = size / 1440
    cr.save(); cr.scale(k, k); cr.translate(0, 60)
    for name, d, box, stops in (
            ("plate", PLATE, (560, 80, 760, 1270), ((0, "#F4F4F5"), (.38, "#B9BDC4"), (.62, "#8D929B"), (1, "#6E737C"))),
            ("plate", LEG, (980, 700, 1200, 1270), ((0, "#C3C7CE"), (1, "#6E737C"))),
            ("slash", SLASH, (1145, 622, 140, 1232), ((0, c["hot"]), (1, mix(c["accent"], "#000000", .35))))):
        if only and name != only:
            continue
        g = cairo.LinearGradient(*box)
        for o, h in stops:
            g.add_color_stop_rgba(o, *col(h))
        svgpath(cr, d); cr.set_source(g); cr.fill()
    cr.restore()


def rounded(cr, x, y, w, h, r):
    cr.new_sub_path()
    for cx, cy, a in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90), (x + r, y + r, 180)):
        cr.arc(cx, cy, r, math.radians(a), math.radians(a + 90))
    cr.close_path()


def draw_word(cr, c, width, light, red):
    k = width / 1292
    cr.save(); cr.scale(k, k); cr.set_line_width(30); cr.set_line_join(cairo.LINE_JOIN_MITER)

    def S(x, kx=1):
        cr.save(); cr.translate(x, 0); cr.scale(kx, 1)
        P = [("m", 183, 0), ("l", 42, 0), ("q", 0, 0, 0, 42), ("q", 0, 90, 42, 90), ("l", 134, 90), ("q", 152, 90, 152, 105),
             ("q", 152, 120, 134, 120), ("l", 16, 120), ("l", 0, 150), ("l", 142, 150), ("q", 184, 150, 184, 106), ("q", 184, 60, 142, 60),
             ("l", 50, 60), ("q", 34, 60, 34, 45), ("q", 34, 30, 50, 30), ("l", 168, 30)]
        px = py = 0
        for p in P:
            if p[0] == "m": cr.move_to(*p[1:])
            elif p[0] == "l": cr.line_to(*p[1:])
            else:
                a, b, e, f = p[1:]
                cr.curve_to(px + 2 / 3 * (a - px), py + 2 / 3 * (b - py), e + 2 / 3 * (a - e), f + 2 / 3 * (b - f), e, f)
            px, py = p[-2:]
        cr.close_path(); cr.fill(); cr.restore()
    cr.set_source_rgba(*col(light)); S(0)
    cr.new_sub_path(); cr.move_to(228, 0); cr.line_to(228, 101); cr.curve_to(228, 124, 239, 135, 262, 135); cr.line_to(319, 135); cr.curve_to(342, 135, 353, 124, 353, 101); cr.line_to(353, 0); cr.stroke()
    cr.move_to(414, 15); cr.line_to(505, 15); cr.curve_to(530, 15, 543, 28, 543, 53); cr.line_to(543, 97); cr.curve_to(543, 122, 530, 135, 505, 135); cr.line_to(414, 135); cr.close_path(); cr.stroke()
    rounded(cr, 598, 15, 130, 120, 34); cr.stroke()
    cr.set_source_rgba(*col(red)); S(768, .86)
    rounded(cr, 962, 15, 130, 120, 34); cr.stroke()
    cr.move_to(1292, 15); cr.line_to(1183, 15); cr.curve_to(1160, 15, 1149, 26, 1149, 49); cr.line_to(1149, 101); cr.curve_to(1149, 124, 1160, 135, 1183, 135); cr.line_to(1292, 135); cr.stroke()
    cr.restore()


def ring(d, c, a0, a1, w, glow=True, track=False):
    pad = d * .12
    s, cr = surf(d + 2 * pad, d + 2 * pad)
    m, r = d / 2 + pad, d / 2
    if track:
        cr.set_line_width(max(1, w * .45)); cr.set_source_rgba(*col(c["border"], .55)); cr.arc(m, m, r, 0, 2 * math.pi); cr.stroke()
    if a1 > a0:
        for lw, al in (((22, .035), (13, .06), (7, .12), (3.2, .25), (1, 1)) if glow else ((1, 1),)):
            cr.set_line_width(w * lw); cr.set_source_rgba(*col(c["line"], al))
            cr.arc(m, m, r, math.radians(a0 - 90), math.radians(a1 - 90)); cr.stroke()
    return s


def splash(c, style, out, H):
    out.mkdir(parents=True, exist_ok=True)
    u = H / 1080

    def png(s, n):
        s.write_to_png(str(out / f"{n}.png"))
    s, cr = surf(230 * u, 230 * u); draw_mark(cr, c, 230 * u); png(s, "mark")
    s, cr = surf(330 * u, 40 * u); draw_word(cr, c, 330 * u, c["text"], c["line"]); png(s, "word")
    # password box: the glass of the lock screen, and a dot for each character
    w, h = 360 * u, 48 * u
    s, cr = surf(w, h)
    rounded(cr, 1, 1, w - 2, h - 2, FORM["rc"] * u)
    cr.set_source_rgba(*col(c["surface2"], FORM["glass"])); cr.fill_preserve(); cr.set_source_rgba(*col(c["rim"])); cr.set_line_width(max(1, 1.2 * u)); cr.stroke(); png(s, "box")
    s, cr = surf(12 * u, 12 * u); cr.arc(6 * u, 6 * u, 5 * u, 0, 2 * math.pi); cr.set_source_rgba(*col(c["text"])); cr.fill(); png(s, "bullet")
    # Status lines are pictures too: the initramfs carries no font we chose.
    for n, t in (("boot", "STARTING"), ("shutdown", "SHUTTING DOWN"), ("reboot", "RESTARTING"), ("updates", "INSTALLING UPDATES")):
        fs, sp = 15 * u, 5 * u
        s, cr = surf(420 * u, 26 * u)
        cr.select_font_face("Chakra Petch", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL); cr.set_font_size(fs)
        tw = sum(cr.text_extents(ch)[4] + sp for ch in t) - sp
        x = (420 * u - tw) / 2
        cr.set_source_rgba(*col(c["muted"]))
        for ch in t:
            cr.move_to(x, 19 * u); cr.show_text(ch); x += cr.text_extents(ch)[4] + sp
        png(s, f"status-{n}")
    if style == "eclipse":
        png(ring(330 * u, c, 0, 0, 2.6 * u, track=True), "track")
        for i in range(48):
            png(ring(330 * u, c, i * 7.5, i * 7.5 + 7.7, 2.6 * u), f"seg{i}")
    elif style == "slash":
        n = 40
        for i in range(n):          # the red stroke is laid down left to right
            s, cr = surf(230 * u, 230 * u)
            cr.rectangle(0, 0, 230 * u * (.06 + .78 * (i + 1) / n), 230 * u); cr.clip(); draw_mark(cr, c, 230 * u, "slash"); png(s, f"cut{i}")
        s, cr = surf(230 * u, 230 * u); draw_mark(cr, c, 230 * u, "plate"); png(s, "plate")
    elif style == "console":
        s, cr = surf(12 * u, 22 * u); cr.set_source_rgba(*col(c["line"])); cr.paint(); png(s, "cursor")
        s, cr = surf(420 * u, 3 * u); cr.set_source_rgba(*col(c["border"])); cr.paint(); png(s, "rail")
        s, cr = surf(420 * u, 3 * u); cr.set_source_rgba(*col(c["line"])); cr.paint(); png(s, "bar")
    uki(c, out)


def uki(c, out):
    """What the firmware shows from a unified kernel image: the mark, on black,
    as plain a bitmap as there is."""
    s, cr = surf(420, 420)
    cr.set_source_rgba(0, 0, 0, 1); cr.paint()
    cr.translate(90, 90); draw_mark(cr, c, 240)
    s.write_to_png(str(out / "_u.png"))
    from PIL import Image
    Image.open(out / "_u.png").convert("RGB").save(out / "uki.bmp"); (out / "_u.png").unlink()


def grub(c, out, bg, size):
    from PIL import Image
    out.mkdir(parents=True, exist_ok=True)
    W, H = size
    u = H / 1080
    im = Image.open(bg).convert("RGB")
    k = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    x, y = (im.width - W) // 2, (im.height - H) // 2
    im = im.crop((x, y, x + W, y + H)).convert("RGBA")
    # one pane of glass on the left, with the lockup on it and room for the menu
    gap, r = 24 * u, FORM["rw"] * u * 1.4
    px, py, pw, ph = gap, gap, 850 * u, H - 2 * gap
    from PIL import ImageFilter
    m, cr = surf(W, H); rounded(cr, px, py, pw, ph, r); cr.set_source_rgba(1, 1, 1, 1); cr.fill()
    m.write_to_png(str(out / "_m.png")); mask = Image.open(out / "_m.png").convert("RGBA").getchannel("A").copy(); (out / "_m.png").unlink()
    dark = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dark.putalpha(mask.filter(ImageFilter.GaussianBlur(22 * u)).point(lambda v: int(v * .5)))
    im.alpha_composite(dark)
    im.paste(im.filter(ImageFilter.GaussianBlur(34 * u)), (0, 0), mask)
    s, cr = surf(W, H)
    rounded(cr, px, py, pw, ph, r); cr.set_source_rgba(*col(c["bg"], FORM["glass"])); cr.fill_preserve()
    cr.set_source_rgba(*col(c["rim"])); cr.set_line_width(max(1, 1.5 * u)); cr.stroke()
    cr.save(); cr.translate(70 * u, 90 * u); draw_mark(cr, c, 120 * u); cr.restore()
    cr.save(); cr.translate(216 * u, 128 * u); draw_word(cr, c, 330 * u, c["text"], c["line"]); cr.restore()
    s.write_to_png(str(out / "_o.png"))
    im.alpha_composite(Image.open(out / "_o.png").convert("RGBA"))
    (out / "_o.png").unlink()
    im.convert("RGB").save(out / "background.png")

    def box(name, m, r, fill, line=None):
        """Nine slices, the way GRUB names them."""
        L, M = m, 8
        S, cr = surf(2 * L + M, 2 * L + M); T = 2 * L + M
        rounded(cr, .5, .5, T - 1, T - 1, r)
        cr.set_source_rgba(*fill); cr.fill_preserve()
        if line:
            cr.set_source_rgba(*line); cr.set_line_width(1); cr.stroke()
        else:
            cr.new_path()
        S.write_to_png(str(out / "_b.png")); b = Image.open(out / "_b.png").convert("RGBA")
        for n, X, Y in (("nw", 0, 0), ("n", 1, 0), ("ne", 2, 0), ("w", 0, 1), ("c", 1, 1), ("e", 2, 1), ("sw", 0, 2), ("s", 1, 2), ("se", 2, 2)):
            px, py = (0, L, L + M)[X], (0, L, L + M)[Y]
            b.crop((px, py, px + (L, M, L)[X], py + (L, M, L)[Y])).save(out / f"{name}_{n}.png")
        (out / "_b.png").unlink()
    box("select", 10, FORM["rb"], col(c["sel"]))
    box("terminal", 16, FORM["rc"], col(c["bg"], .94), col(c["rim"]))
    # GRUB draws in whatever mode the firmware grants, which is often not the
    # one asked for, so nothing here is a position in pixels of one screen.
    # The picture is cropped from the left, which keeps the lockup.
    ih, fs, small = 30, 20, 14
    (out / "theme.txt").write_text(f'''# SUDOSOC ARCH OS boot menu - generated by make-boot.py
title-text: ""
desktop-image: "background.png"
desktop-image-scale-method: "crop"
desktop-image-h-align: "left"
desktop-color: "{c['bg']}"
terminal-font: "SUDOSOC Mono Regular {small}"
terminal-box: "terminal_*.png"
terminal-left: "10%"
terminal-top: "10%"
terminal-width: "80%"
terminal-height: "80%"

+ boot_menu {{
    left = 3%
    top = 30%
    width = 22%+250
    height = 44%
    item_font = "SUDOSOC Head Regular {fs}"
    selected_item_font = "SUDOSOC Head Regular {fs}"
    item_color = "{mix(c['text'], c['muted'], .35)}"
    selected_item_color = "{c['seltext']}"
    item_height = {ih}
    item_padding = 14
    item_spacing = 24
    item_icon_space = 0
    icon_width = 0
    icon_height = 0
    selected_item_pixmap_style = "select_*.png"
    scrollbar = false
}}

+ progress_bar {{
    id = "__timeout__"
    left = 3%+14
    top = 100%-92
    width = 3%+230
    height = 4
    font = "SUDOSOC Head Regular {small}"
    text = ""
    fg_color = "{c['line']}"
    bg_color = "{c['border']}"
    border_color = "{c['bg']}"
    text_color = "{c['muted']}"
}}

+ label {{
    left = 3%+14
    top = 100%-56
    width = 400
    text = "Enter starts   E edits   C opens a console"
    font = "SUDOSOC Head Regular {small}"
    color = "{c['muted']}"
}}
''')
    print(f"head={fs},{small} mono={small}")


if __name__ == "__main__":
    a = sys.argv[1:]
    pal = load(a[0] if a[0] != "-" else None)["colors"]
    if a[1] == "splash":
        splash(pal, a[2], Path(a[3]), int(a[4]) if len(a) > 4 else 1080)
    else:
        grub(pal, Path(a[2]), a[3], tuple(map(int, a[4].split("x"))) if len(a) > 4 else (1920, 1080))
