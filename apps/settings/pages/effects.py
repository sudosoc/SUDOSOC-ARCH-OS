import math
import random
import time

from PyQt6.QtCore import QPointF, QRectF, QSize, Qt, QTimer
from PyQt6.QtGui import QColor, QPainterPath, QPen, QPolygonF
from PyQt6.QtWidgets import QCheckBox, QGridLayout

import conf
import system
from parts import Choices, Draft, Slide, Tiles, button, wallpaper
from sudosoc_skin import PAL, pane

# How windows come and go: KWin lets one of these be on. ours is the first nine.
STYLES = (("sudosoc_glass", "Glass"), ("sudosoc_rise", "Rise"), ("sudosoc_drop", "Drop"), ("sudosoc_unfold", "Unfold"), ("sudosoc_slash", "Slash"), ("sudosoc_ember", "Ember"), ("sudosoc_signal", "Signal"),
          ("sudosoc_pixels", "Pixels"), ("sudosoc_focus", "Focus"), ("glide", "Glide"), ("scale", "Scale"), ("fade", "Fade"), ("none", "Nothing"))
MS = {"sudosoc_glass": 220, "sudosoc_rise": 300, "sudosoc_drop": 420, "sudosoc_unfold": 280, "sudosoc_slash": 380, "sudosoc_ember": 620, "sudosoc_signal": 420, "sudosoc_pixels": 420, "sudosoc_focus": 320, "glide": 160, "scale": 200, "fade": 150}
EXTRAS = (("wobblywindows", "Windows wobble when I drag them", False), ("diminactive", "The window in front is bright, the rest are dimmed", False), ("translucency", "A window is see-through while I move it", False), ("dialogparent", "A question darkens its window", True),
          ("slide", "Workspaces slide past each other", True), ("fallapart", "A closed window falls to pieces", False), ("cube", "Workspaces as a cube, with Meta+C", False), ("trackmouse", "Ctrl+Meta shows where the pointer is", False))
LISTS = (("popups", "Menus and panes", (("0", "grow a little"), ("1", "slide down"), ("2", "fade"), ("none", "are just there"))),
         ("minimise", "Put away", (("squash", "shrinks to its place"), ("magiclamp", "is drawn in like smoke"), ("none", "is just gone"))))
SPEEDS = (2.0, 1.4, 1.0, .7, .45, 0.0)
SAID = ("Very calm", "Calm", "As it came", "Quick", "Very quick", "No motion at all")


def on(name, first):
    return conf.yes(conf.get("kwinrc", "Plugins", f"{name}Enabled", default=str(first).lower()))


def out_back(t):
    return 1 + 2.7 * (t - 1) ** 3 + 1.7 * (t - 1) ** 2


def little(p, r):
    """A window, small: a frame, its bar and a few lines."""
    p.save()
    p.translate(r.topLeft())
    w, h = r.width(), r.height()
    p.setBrush(QColor(PAL["surface"]))
    p.setPen(QPen(QColor(PAL["line"]), 1.2))
    p.drawPath(pane(w, h, min(10, w / 9)))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(PAL["surface2"]))
    p.drawRect(QRectF(w * .05, h * .17, w * .9, 1.4))
    p.setBrush(QColor(PAL["line"]))
    p.drawRect(QRectF(w * .88, h * .07, w * .05, h * .045))
    for i, (c, n) in enumerate((("text", .62), ("muted", .76), ("muted", .5), ("border", .68))):
        p.setBrush(QColor(PAL[c]))
        p.drawRoundedRect(QRectF(w * .08, h * (.28 + i * .15), w * n, max(2, h * .035)), 1.5, 1.5)
    p.restore()


def moving(p, W, H, style, t):
    """One way of coming, t of the way in."""
    w, h = W * .56, H * .62
    r = QRectF((W - w) / 2, (H - h) / 2, w, h)
    e = 1 - (1 - t) ** 3
    k = style.removeprefix("sudosoc_")
    p.save()
    if k in ("glass", "scale", "glide", "fade"):
        s = {"glass": .9, "scale": .8, "glide": .86, "fade": 1}[k]
        s = s + (1 - s) * e
        p.setOpacity(p.opacity() * e)
        p.translate(W / 2, H / 2)
        p.scale(s, s * (.8 + .2 * e if k == "glide" else 1))
        p.translate(-W / 2, -H / 2)
    elif k == "rise":
        p.setOpacity(p.opacity() * e)
        p.translate(0, H * .3 * (1 - e))
    elif k == "drop":
        p.setOpacity(p.opacity() * e)
        p.translate(0, -H * .4 * (1 - out_back(t)))
    elif k == "unfold":
        p.translate(0, H / 2)
        p.scale(1, max(.02, e))
        p.translate(0, -H / 2)
    elif k == "slash" and t < 1:
        x = r.left() - h * .4 + (w + h * .8) * t
        cut = QPainterPath()
        cut.addPolygon(QPolygonF([QPointF(0, 0), QPointF(x + h * .34, 0), QPointF(x - h * .34, H), QPointF(0, H)]))
        p.save()
        p.setClipPath(cut, Qt.ClipOperation.IntersectClip)
        little(p, r)
        p.restore()
        p.setPen(QPen(QColor(PAL["line"]), 3))
        p.drawLine(QPointF(x + h * .18, r.top() - 3), QPointF(x - h * .18, r.bottom() + 3))
        p.restore()
        return
    elif k in ("pixels", "ember") and t < 1:
        n, z = random.Random(7), W / (18 if k == "pixels" else 40)
        cut, hot = QPainterPath(), []
        cut.setFillRule(Qt.FillRule.WindingFill)
        for i in range(int(w / z) + 2):
            for j in range(int(h / z) + 2):
                a = n.random()
                at = a * .8 if k == "pixels" else (1 - j * z / h) * .62 + a * .3
                q = QRectF(r.left() + i * z - 1, r.top() + j * z - 1, z + .6, z + .6)
                if t > at:
                    cut.addRect(q)
                    if k == "ember" and t - at < .09:
                        hot.append(q)
        p.save()
        p.setClipPath(cut, Qt.ClipOperation.IntersectClip)
        little(p, r)
        p.restore()
        p.setPen(Qt.PenStyle.NoPen)
        for q in hot:
            p.fillRect(q, QColor("#FF8A3C" if n.random() > .5 else PAL["line"]))
        p.restore()
        return
    elif k == "signal" and t < 1:
        n = random.Random(int(t * 14))
        p.setOpacity(p.opacity() * min(1, t * 2))
        y = 0
        while y < H:
            b = 3 + n.random() * H * .12
            p.save()
            p.setClipRect(QRectF(0, y, W, b), Qt.ClipOperation.IntersectClip)
            p.translate((n.random() - .5) * W * .3 * (1 - t) ** 1.4, 0)
            little(p, r)
            p.restore()
            y += b
        p.restore()
        return
    elif k == "focus" and t < 1:
        o = p.opacity()
        for i in range(8):
            a, d = i * math.pi / 4, W * .06 * (1 - e)
            p.setOpacity(o * (.16 + .84 * e * e) * (.5 if t < .9 else 1))
            little(p, r.translated(math.cos(a) * d, math.sin(a) * d))
        p.restore()
        return
    little(p, r)
    p.restore()


class Effects(Draft):
    title, icon, about = "Motion and effects", "preferences-desktop-effects", "How windows come and go, how menus appear, and how fast"
    words = "animation animations effects kwin speed wobbly blur minimise magic lamp slow fast transparent cube motion reduce"
    high = 190

    def build(self):
        self.t0, self.turn = time.monotonic(), 0
        self.clock = QTimer(self, interval=33)
        self.clock.timeout.connect(self.tick)
        self.still = self.card("Nothing moves on this machine", "The processor draws everything here, because the graphics card has no driver with 3D or the virtual machine has 3D switched off. KWin does not animate then. What you choose is kept for when it can.")
        self.still.row(button("Find out why", lambda: self.app.go("Fix a problem#screen"), icon="wrench"))
        self.still.hide()
        c = self.card("How windows come and go", "Choose one and watch it above. Apply puts it on your desktop.")
        self.tiles = c.add(Tiles(QSize(150, 92), self.paint))
        for k, n in STYLES:
            self.tiles.put(k, n)
        self.tiles.itemClicked.connect(lambda _: self.again("style", self.tiles.picked()))
        c = self.card("Speed")
        self.speed = Slide("", 0, len(SPEEDS) - 1, lambda v: self.again("speed", v), unit="", live=True)
        c.v.addLayout(self.speed)
        c = self.card("The rest of the desktop")
        self.lists = Choices(LISTS, self.again)
        c.v.addLayout(self.lists)
        self.blur = Slide("Blur behind glass", 0, 15, lambda v: self.try_("blur", v), unit="", live=True)
        c.v.addLayout(self.blur)
        c = self.card("More")
        g = QGridLayout()
        g.setHorizontalSpacing(30)
        g.setVerticalSpacing(12)
        self.ticks = {}
        for i, (k, n, _) in enumerate(EXTRAS):
            b = QCheckBox(n)
            b.clicked.connect(lambda v, k=k: self.try_(k, v))
            self.ticks[k] = b
            g.addWidget(b, i // 2, i % 2)
        c.v.addLayout(g)
        c.row(button("As it came", self.first), button("Every effect of KWin", lambda: self.app.go("kcm_kwin_effects")))

    def paint(self, p, w, h, k):
        p.fillRect(0, 0, w, h, QColor(PAL["bg"]))
        moving(p, w, h, k, {"sudosoc_slash": .55, "sudosoc_ember": .6, "sudosoc_pixels": .55, "sudosoc_signal": .45, "sudosoc_focus": .35, "none": 1}.get(k, .55))

    def first(self):
        self.draft = {"style": "sudosoc_glass", "speed": 2, "popups": "0", "minimise": "squash", "blur": 9, **{k: f for k, _, f in EXTRAS}}
        self.controls(self.draft)
        self.look()

    def read(self):
        now = next((k for k, _ in STYLES[:-1] if on(k, k == "scale" and not on("sudosoc_glass", False))), "none")
        try:
            f = float(conf.get("kdeglobals", "KDE", "AnimationDurationFactor", default="1"))
        except ValueError:
            f = 1.0
        return {"style": now, "speed": min(range(len(SPEEDS)), key=lambda i: abs(SPEEDS[i] - f)), "popups": conf.get("kwinrc", "Effect-sudosoc_popups", "Kind", default="0") if on("sudosoc_popups", False) else "0" if on("fadingpopups", True) else "none",
                "minimise": "magiclamp" if on("magiclamp", False) else "squash" if on("squash", True) else "none", "blur": int(conf.get("kwinrc", "Effect-blur", "BlurStrength", default="9")) if on("blur", True) else 0, **{k: on(k, f) for k, _, f in EXTRAS}}

    def shown(self):
        super().shown()
        system.probe(["busctl", "--user", "call", "org.kde.KWin", "/Effects", "org.kde.kwin.Effects", "isEffectSupported", "s", "sudosoc_glass"], lambda _c, o: self.still.setVisible(o.strip() == "b false"))

    def controls(self, d):
        self.tiles.setCurrentItem(next((self.tiles.item(i) for i in range(self.tiles.count()) if STYLES[i][0] == d["style"]), None))
        self.speed.put(d["speed"])
        self.lists.put(d)
        self.blur.put(d["blur"])
        for k, b in self.ticks.items():
            b.setChecked(d[k])

    def again(self, k, v):
        self.t0 = time.monotonic()
        self.turn = 0
        self.try_(k, v)

    def look(self):
        super().look()
        if "speed" in self.draft:
            self.speed.says.setText(SAID[self.draft["speed"]])

    def write(self, ch):
        rows, was = [], []
        plug = lambda n, v: (rows.append(("kwinrc", "Plugins", f"{n}Enabled", str(bool(v)).lower())), was.append((n, bool(v))))
        if "style" in ch:
            for k, _ in STYLES[:-1]:
                plug(k, k == ch["style"])
        if "popups" in ch:
            plug("sudosoc_popups", ch["popups"] != "none")
            plug("fadingpopups", False)
            if ch["popups"] != "none":
                rows.append(("kwinrc", "Effect-sudosoc_popups", "Kind", ch["popups"]))
        if "minimise" in ch:
            for k in ("squash", "magiclamp"):
                plug(k, k == ch["minimise"])
        if "blur" in ch:
            plug("blur", ch["blur"] > 0)
            if ch["blur"]:
                rows.append(("kwinrc", "Effect-blur", "BlurStrength", ch["blur"]))
        for k, _, _ in EXTRAS:
            if k in ch:
                plug(k, ch[k])
        if "speed" in ch:
            rows.append(("kdeglobals", "KDE", "AnimationDurationFactor", SPEEDS[ch["speed"]]))
        conf.put(rows)
        call = lambda m, *a: conf.bus("call", "org.kde.KWin", "/Effects", "org.kde.kwin.Effects", m, *a)
        for n, v in sorted(was, key=lambda x: x[1]):    # the old one goes before the new one comes
            call("loadEffect" if v else "unloadEffect", "s", n)
        if "popups" in ch and ch["popups"] != "none":
            call("reconfigureEffect", "s", "sudosoc_popups")
        if "blur" in ch and ch["blur"]:
            call("reconfigureEffect", "s", "blur")
        if "speed" in ch:                       # Plasma and every program hear this one
            conf.bus("emit", "/KGlobalSettings", "org.kde.KGlobalSettings", "notifyChange", "ii", "3", "0")
            conf.bus("call", "org.kde.KWin", "/KWin", "org.kde.KWin", "reconfigure")
        return True

    # ---- the picture
    def showEvent(self, e):
        super().showEvent(e)
        self.t0 = time.monotonic()
        self.clock.start()

    def hideEvent(self, e):
        super().hideEvent(e)
        self.clock.stop()

    def tick(self):
        if time.monotonic() - self.t0 < 30:     # then it rests: nobody is looking
            self.sight.update()

    def draw(self, p, w, h, d):
        p.drawPixmap(0, 0, wallpaper(w, h))
        slow = SPEEDS[d["speed"]]
        now = (time.monotonic() - self.t0) % 4.2
        p.setPen(Qt.PenStyle.NoPen)
        f = QColor(PAL["bg"])
        f.setAlphaF(.8)
        p.fillRect(0, 0, w, 16, f)
        def part(at, ms):                       # how far something is that begins at this second
            return 1.0 if not slow and now >= at else max(0.0, min(1.0, (now - at) / max(.001, ms * slow * 1.6 / 1000)))
        left = QRectF(w * .30 - h * .8, 20, h * 1.6, h - 26)
        come, go = part(.3, MS.get(d["style"], 1)), part(2.5, MS.get(d["style"], 1) * .8)
        put = d["style"] != "none"
        t = (come if put else float(now > .3)) * (1 - (go if put else float(now > 2.5)))
        if t > 0:
            p.save()
            p.translate(left.topLeft())
            moving(p, left.width(), left.height(), d["style"], t)
            p.restore()
        # a menu, and a window that is put away
        k = d["popups"]
        a = part(.9, 140) * (1 - part(2.6, 100)) if k != "none" else float(.9 < now < 2.6)
        e = 1 - (1 - a) ** 3
        x, mw, mh = w * .58, 120, h * .55
        if a > 0:
            p.save()
            p.setOpacity(e)
            if k == "0":
                p.translate(x + mw / 2, 20)
                p.scale(.9 + .1 * e, .9 + .1 * e)
                p.translate(-x - mw / 2, -20)
            elif k == "1":
                p.translate(0, -18 * (1 - e))
            p.translate(x, 21)
            p.setBrush(QColor(PAL["surface"]))
            p.setPen(QPen(QColor(PAL["border"]), 1))
            p.drawPath(pane(mw, mh, 9))
            p.setPen(Qt.PenStyle.NoPen)
            for i in range(5):
                p.setBrush(QColor(PAL["line" if i == 1 else "muted"]))
                p.drawRoundedRect(QRectF(12, 14 + i * (mh - 22) / 5, mw * (.62 - .07 * (i % 3)), 4), 2, 2)
            p.restore()
        bar = QRectF(w * .84, h - 14, 60, 5)
        p.fillRect(bar, QColor(PAL["line"]))
        q = QRectF(w * .84 - 30, 34, 120, h * .5)
        m = part(1.7, 240)
        if d["minimise"] == "none":
            m = float(now > 1.7)
        if m < 1:
            e = m ** 2 * (3 - 2 * m)
            p.save()
            p.setOpacity(1 - e * .8)
            if d["minimise"] == "magiclamp":
                for i in range(24):             # row by row, each later than the one under it
                    y = i / 24
                    s = max(0.0, min(1.0, m * 2 - (1 - y)))
                    s = s * s * (3 - 2 * s)
                    p.save()
                    Y = q.top() + y * q.height()
                    p.translate((bar.left() - q.left()) * s, (bar.top() - Y) * s * m)
                    p.translate(q.left(), 0)
                    p.scale(1 - (1 - bar.width() / q.width()) * s, 1)
                    p.translate(-q.left(), 0)
                    p.setClipRect(QRectF(q.left(), Y, q.width(), q.height() / 24 + .8), Qt.ClipOperation.IntersectClip)
                    little(p, q)
                    p.restore()
            else:
                s = 1 - e * .55
                little(p, QRectF(q.left() + (bar.left() - q.left()) * e, q.top() + (bar.top() - q.top()) * e, q.width() * s, max(8, q.height() * (1 - e * .93))))
            p.restore()
