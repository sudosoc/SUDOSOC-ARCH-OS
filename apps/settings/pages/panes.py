from PyQt6.QtCore import QRectF, QSize, Qt
from PyQt6.QtGui import QColor, QFont, QPen

import dock
from parts import Choices, Draft, Tiles, button, wallpaper
from sudosoc_skin import PAL, glyph, head_font, pane

READY = (("glass", "Glass", {"pane": "glass", "corner": "round", "edge": "line"}), ("ice", "Ice", {"pane": "clear", "corner": "very", "edge": "bright"}), ("smoke", "Smoke", {"pane": "smoke", "corner": "soft", "edge": "line"}),
         ("steel", "Steel", {"pane": "solid", "corner": "sharp", "edge": "bright"}), ("blood", "Blood line", {"pane": "glass", "corner": "soft", "edge": "red"}), ("bare", "Bare", {"pane": "smoke", "corner": "round", "edge": "none"}))
HOW = (("pane", "Made of", (("clear", "clear glass"), ("glass", "frosted glass"), ("smoke", "smoked glass"), ("solid", "nothing shows through"))),
       ("corner", "Corners", (("sharp", "sharp"), ("soft", "a little round"), ("round", "round"), ("very", "very round"))),
       ("edge", "Edge", (("line", "a thin line"), ("bright", "bright, as light falls on it"), ("red", "the colour of the theme"), ("none", "none"))))
OP, R = {"clear": .52, "glass": .74, "smoke": .88, "solid": 1}, {"sharp": 2, "soft": 7, "round": 13, "very": 20}


class Panes(Draft):
    title, icon, about = "Panels and popups", "preferences-desktop-plasma-theme", "What the bar, the menus, the popups and the hints are made of"
    words = "glass transparent opaque corners round border edge popup menu style plasma blur"
    high = 210

    def build(self):
        c = self.card("Ready ones")
        self.ready = c.add(Tiles(QSize(178, 104), lambda p, w, h, k: self.small(p, w, h, next(d for i, _, d in READY if i == k))))
        for k, n, _ in READY:
            self.ready.put(k, n)
        self.ready.itemClicked.connect(lambda _: self.take())
        c = self.card("Or piece by piece", "The dock has a shape and colours of its own, under Dock.")
        self.how = Choices(HOW, self.try_)
        c.v.addLayout(self.how)
        c.row(button("Blur and motion", lambda: self.app.go("Motion and effects"), icon="spark"), button("Styles of others", lambda: self.app.go("kcm_desktoptheme")))

    def take(self):
        self.draft = dict(next(d for k, _, d in READY if k == self.ready.picked()))
        self.controls(self.draft)
        self.look()

    def read(self):
        return {k: v for k, v in dock.style().items() if k in dock.PANES}

    def write(self, ch):
        return dock.restyle(**ch)

    def controls(self, d):
        self.how.put(d)
        self.ready.setCurrentItem(next((self.ready.item(i) for i, (_, _, x) in enumerate(READY) if x == d), None))

    def plate(self, p, x, y, w, h, d, r=None):
        f = QColor(PAL["bg"])
        f.setAlphaF(OP[d["pane"]])
        p.save()
        p.translate(x, y)
        p.setBrush(f)
        e = {"line": PAL["rim"], "bright": PAL["text"], "red": PAL["line"]}.get(d["edge"])
        p.setPen(QPen(QColor(e), 1.2) if e else Qt.PenStyle.NoPen)
        p.drawPath(pane(int(w), int(h), R[d["corner"]] if r is None else min(r, R[d["corner"]])))
        p.restore()

    def small(self, p, w, h, d):
        p.drawPixmap(0, 0, wallpaper(w, h))
        self.plate(p, 8, 8, w - 16, 16, d, 6)
        self.plate(p, w * .36, 32, w * .56, h - 42, d)
        p.setPen(Qt.PenStyle.NoPen)
        for i, k in enumerate(("text", "muted", "muted")):
            p.setBrush(QColor(PAL[k]))
            p.drawRoundedRect(QRectF(w * .36 + 14, 46 + i * 12, w * (.36 - .07 * i), 3), 1.5, 1.5)

    def draw(self, p, w, h, d):
        p.drawPixmap(0, 0, wallpaper(w, h))
        f = QFont(head_font(10.5))
        f.setPixelSize(12)
        p.setFont(f)

        def says(t, x, y, k="text"):
            p.setPen(QColor(PAL[k]))
            p.drawText(QRectF(x, y, 260, 20), Qt.AlignmentFlag.AlignVCenter, t)
        self.plate(p, 8, 8, w - 16, 30, d, 12)
        says("10:42", w / 2 - 16, 13)
        for i, g in enumerate(("bell", "volume", "wifi")):
            glyph(g, 16).paint(p, int(w - 40 - i * 28), 15, 16, 16)
        # a menu, a popup, a hint
        self.plate(p, 24, 48, 190, h - 60, d)
        for i, (g, t) in enumerate((("folder", "Open"), ("copy", "Copy"), ("edit", "Rename"), ("link", "Share with a phone"), ("trash", "Throw away"))):
            y = 58 + i * 27
            if y > h - 38:
                break
            if i == 1:
                p.setBrush(QColor(PAL["sel"]))
                p.setPen(QPen(QColor(PAL["line"]), 1))
                p.drawRoundedRect(QRectF(31, y - 1, 176, 24), min(8, R[d["corner"]]), min(8, R[d["corner"]]))
            glyph(g, 15).paint(p, 42, int(y + 3), 15, 15)
            says(t, 68, y + 1)
        x = w - 300
        self.plate(p, x, 48, 284, 88, d)
        glyph("shield", 22).paint(p, int(x + 16), 64, 22, 22)
        says("Locked", x + 50, 58)
        says("Nothing gets in from outside.", x + 50, 78, "muted")
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(PAL["accent"]))
        p.drawRoundedRect(QRectF(x + 50, 102, 74, 22), min(8, R[d["corner"]]), min(8, R[d["corner"]]))
        p.setPen(QColor("#FFFFFF"))
        p.drawText(QRectF(x + 50, 102, 74, 22), Qt.AlignmentFlag.AlignCenter, "Open")
        self.plate(p, w * .46, h - 48, 132, 28, d, 8)
        says("A hint, as it shows", w * .46 + 12, h - 44)
