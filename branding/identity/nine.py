"""
Nine-slice drawing, shared by the Qt style and the Plasma style.

Both want the same picture cut into the same nine named pieces, and both
stretch the edges and leave the corners alone. Nothing here uses clipping
or filters: QtSvg ignores the first and the second is not worth the risk
on a surface the whole desktop is drawn with.
"""


def _poly(pts, fill, op=1.0):
    if fill is None:
        return ""
    p = " ".join(f"{x:g},{y:g}" for x, y in pts)
    o = f' fill-opacity="{op:g}"' if op != 1 else ""
    return f'<polygon points="{p}" fill="{fill}"{o}/>'


class Sheet:
    """Collects boxes down one tall canvas."""

    def __init__(self, width=260):
        self.items, self.y, self.w = [], 4, width

    def raw(self, svg, h):
        """A single element; svg is a function of its x, y origin."""
        self.items.append(svg(4, self.y))
        self.y += h + 6

    def element(self, id_, w, h, body):
        """One named element of an exact size. body draws at 0,0."""
        self.items.append(
            f'<g id="{id_}" transform="translate(4 {self.y})">'
            f'<rect width="{w}" height="{h}" fill="#000" fill-opacity="0"/>{body}</g>')
        self.y += h + 6

    def box(self, name, m, fill, line=None, cut=0, corners="tl br", lw=1,
            op=1.0, lop=1.0, center=None, mid=24, edge=None):
        """
        name    id prefix, e.g. "button-normal"
        m       margin: a number or (left, top, right, bottom)
        cut     corner size; must fit inside the margins
        center  id of the middle piece; Kvantum wants the bare name and
                Plasma wants "<name>-center"
        edge    {"left": (colour, width), ...} drawn over the border
        """
        l, t, r, b = (m,) * 4 if isinstance(m, (int, float)) else m
        cs = corners.split()
        edge = edge or {}
        x0, y0 = 4, self.y
        W, H = l + mid + r, t + mid + b
        out = []

        def piece(id_, x, y, w, h, body):
            if w <= 0 or h <= 0:
                return
            out.append(f'<g id="{id_}" transform="translate({x0+x} {y0+y})">'
                       f'<rect width="{w}" height="{h}" fill="#000" fill-opacity="0"/>'
                       f'{body}</g>')

        def straight(side, w, h):
            s = _poly([(0, 0), (w, 0), (w, h), (0, h)], fill, op)
            col, wd = edge.get(side, (line, lw))
            o = 1.0 if side in edge else lop
            if col:
                rect = {"top": [(0, 0), (w, 0), (w, wd), (0, wd)],
                        "bottom": [(0, h - wd), (w, h - wd), (w, h), (0, h)],
                        "left": [(0, 0), (wd, 0), (wd, h), (0, h)],
                        "right": [(w - wd, 0), (w, 0), (w, h), (w - wd, h)]}[side]
                s += _poly(rect, col, o)
            return s

        def corner(which, w, h):
            """Drawn as a top-left corner, then mirrored into place."""
            k = min(cut, w, h) if which in cs else 0
            fx, fy = which[1] == "r", which[0] == "b"
            P = lambda pts: [((w - x) if fx else x, (h - y) if fy else y) for x, y in pts]
            s = _poly(P([(k, 0), (w, 0), (w, h), (0, h), (0, k)]), fill, op)
            va = "bottom" if fy else "top"
            ha = "right" if fx else "left"
            vc, vw = edge.get(va, (line, lw))
            hc, hw = edge.get(ha, (line, lw))
            if vc and w > k:
                s += _poly(P([(k, 0), (w, 0), (w, vw), (k, vw)]), vc, 1 if va in edge else lop)
            if hc and h > k:
                y = k if k else (vw if vc else 0)
                s += _poly(P([(0, y), (hw, y), (hw, h), (0, h)]), hc, 1 if ha in edge else lop)
            if k and line:
                d = lw * 1.414
                s += _poly(P([(0, k), (k, 0), (k + d, 0), (0, k + d)]),
                           edge.get("cut", (line, lw))[0], 1 if "cut" in edge else lop)
            return s

        piece(f"{name}-topleft", 0, 0, l, t, corner("tl", l, t))
        piece(f"{name}-topright", l + mid, 0, r, t, corner("tr", r, t))
        piece(f"{name}-bottomleft", 0, t + mid, l, b, corner("bl", l, b))
        piece(f"{name}-bottomright", l + mid, t + mid, r, b, corner("br", r, b))
        piece(f"{name}-top", l, 0, mid, t, straight("top", mid, t))
        piece(f"{name}-bottom", l, t + mid, mid, b, straight("bottom", mid, b))
        piece(f"{name}-left", 0, t, l, mid, straight("left", l, mid))
        piece(f"{name}-right", l + mid, t, r, mid, straight("right", r, mid))
        piece(center or name, l, t, mid, mid,
              _poly([(0, 0), (mid, 0), (mid, mid), (0, mid)], fill, op))
        self.items += out
        self.y += H + 6

    def svg(self, extra=""):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" '
                f'height="{self.y}" viewBox="0 0 {self.w} {self.y}">{extra}\n'
                + "\n".join(self.items) + "\n</svg>\n")
