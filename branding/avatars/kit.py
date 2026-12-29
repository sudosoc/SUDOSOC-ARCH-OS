"""What the pictures are drawn with. A picture is a square of 256, seen through
a circle: what matters stays within 104 of the middle."""
import math


def p(d, f="none", s=None, w=0, o=1, x=""):
    return f'<path d="{d}" fill="{f}"' + (f' stroke="{s}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"' if s else "") + (f' opacity="{o}"' if o != 1 else "") + f" {x}/>"


def c(x, y, r, f="none", s=None, w=0, o=1, ry=None):
    return f'<ellipse cx="{x}" cy="{y}" rx="{r}" ry="{ry or r}" fill="{f}"' + (f' stroke="{s}" stroke-width="{w}"' if s else "") + (f' opacity="{o}"' if o != 1 else "") + "/>"


def r(x, y, w, h, f, k=0, o=1):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{k}" fill="{f}"' + (f' opacity="{o}"' if o != 1 else "") + "/>"


def both(s):
    """A half and its mirror image."""
    return s + f'<g transform="matrix(-1 0 0 1 256 0)">{s}</g>'


def turn(s, a, x=128, y=128):
    return f'<g transform="rotate({a:g} {x} {y})">{s}</g>'


def at(s, x, y, k=1):
    return f'<g transform="translate({x} {y}) scale({k})">{s}</g>'


def ring(n, f, start=0):
    return "".join(f(start + 360 * i / n) for i in range(n))


def star(x, y, a, b, n, turn_=-90):
    pts = [(x + (a if i % 2 == 0 else b) * math.cos(math.radians(turn_ + 180 * i / n)), y + (a if i % 2 == 0 else b) * math.sin(math.radians(turn_ + 180 * i / n))) for i in range(2 * n)]
    return "M" + " L".join(f"{u:.1f},{v:.1f}" for u, v in pts) + " Z"


def stars(seed, n=34, col="#FFFFFF", low=256):
    v, s = seed, ""
    for _ in range(n):
        v = (v * 1103515245 + 12345) % 2**31
        x = v % 256
        v = (v * 1103515245 + 12345) % 2**31
        y = v % low
        s += c(x, y, .7 + (v >> 9) % 16 / 10, col, o=.35 + ((v >> 5) % 6) / 10)
    return s


def sheet(bg, body, bg2=None, a=55):
    """The whole picture on its ground, which goes from bg to bg2."""
    x, y = math.cos(math.radians(a)), math.sin(math.radians(a))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256"><defs><linearGradient id="bg" x1="0" y1="0" x2="{x:.2f}" y2="{y:.2f}"><stop offset="0" stop-color="{bg}"/>'
            f'<stop offset="1" stop-color="{bg2 or bg}"/></linearGradient></defs><rect width="256" height="256" fill="url(#bg)"/>{body}</svg>')
