import json

from PyQt6.QtCore import QPointF, QRectF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QPainter, QPen, QPolygonF
from PyQt6.QtWidgets import QInputDialog, QMenu, QWidget

import system
from parts import Page, button
from sudosoc_skin import PAL, glyph, head_font, plate_path

NONE = "Nothing"
SPOTS = {"top-left": (0, 0), "top": (.5, 0), "top-right": (1, 0), "right": (1, .5), "bottom-right": (1, 1), "bottom": (.5, 1), "bottom-left": (0, 1), "left": (0, .5)}
PAD = {"3-up": "Three fingers up", "3-down": "Three fingers down", "3-in": "Pinch in, three", "3-out": "Pinch out, three", "4-in": "Pinch in, four", "4-out": "Pinch out, four"}


class Drawing(QWidget):
    """Something with places on it that can be pressed. at(): {key: rectangle}"""
    asked = pyqtSignal(str, QPointF)

    def __init__(self, high):
        super().__init__()
        self.setFixedHeight(high)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.names, self.hot, self.key = {}, "", ""

    def put(self, names):
        self.names = names
        self.setAccessibleName(", ".join(f"{k}: {v}" for k, v in names.items()))
        self.update()

    def under(self, p):
        return next((k for k, r in self.at().items() if r.contains(p)), "")

    def mouseMoveEvent(self, e):
        h = self.under(e.position())
        if h != self.hot:
            self.hot = h
            self.setCursor(Qt.CursorShape.PointingHandCursor if h else Qt.CursorShape.ArrowCursor)
            self.update()

    def leaveEvent(self, _):
        self.hot = ""
        self.update()

    def mouseReleaseEvent(self, e):
        k = self.under(e.position())
        if k:
            self.asked.emit(k, e.position())

    def keyPressEvent(self, e):
        l = list(self.at())
        if e.key() in (Qt.Key.Key_Left, Qt.Key.Key_Right, Qt.Key.Key_Up, Qt.Key.Key_Down):
            d = 1 if e.key() in (Qt.Key.Key_Right, Qt.Key.Key_Down) else -1
            self.hot = l[(l.index(self.hot) + d) % len(l)] if self.hot in l else l[0]
            self.update()
        elif e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Space) and self.hot:
            self.asked.emit(self.hot, self.at()[self.hot].center())
        else:
            super().keyPressEvent(e)

    def tag(self, p, k, r):
        name, on = self.names.get(k, NONE), self.names.get(k, NONE) != NONE
        p.save()
        p.translate(r.topLeft())
        p.setPen(QPen(QColor(PAL["line"] if on or k == self.hot else PAL["border"]), 1))
        p.setBrush(QColor(PAL["sel"] if k == self.hot else PAL["surface2"]))
        p.drawPolygon(plate_path(r.width(), r.height(), 7))
        p.restore()
        p.setFont(head_font(9.5))
        p.setPen(QColor(PAL["seltext"] if k == self.hot else PAL["text"] if on else PAL["muted"]))
        p.drawText(r.adjusted(8, 0, -8, 0), Qt.AlignmentFlag.AlignCenter, p.fontMetrics().elidedText(name, Qt.TextElideMode.ElideRight, int(r.width() - 16)))


class Screen(Drawing):
    W, H = 168, 34

    def __init__(self):
        super().__init__(330)

    def frame(self):
        w = min(self.width() - 20, 760)
        return QRectF((self.width() - w) / 2, 8, w, self.height() - 34)

    def at(self):
        f = self.frame().adjusted(12, 12, -12, -12)
        return {k: QRectF(f.x() + (f.width() - self.W) * x, f.y() + (f.height() - self.H) * y, self.W, self.H) for k, (x, y) in SPOTS.items()}

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        f = self.frame()
        p.save()
        p.translate(f.topLeft())
        p.setPen(QPen(QColor(PAL["border"]), 2))
        p.setBrush(QColor(PAL["bg"]))
        p.drawPolygon(plate_path(f.width(), f.height(), 16))
        p.restore()
        # the foot
        p.setPen(QPen(QColor(PAL["border"]), 2))
        p.setBrush(QColor(PAL["bg"]))
        m = f.center().x()
        p.drawPolygon(QPolygonF([QPointF(m - 34, f.bottom()), QPointF(m + 34, f.bottom()), QPointF(m + 58, f.bottom() + 20), QPointF(m - 58, f.bottom() + 20)]))
        glyph("mark", 44, PAL["muted"]).paint(p, int(m - 22), int(f.center().y() - 22), 44, 44)
        # what each spot is: a corner as an angle, an edge as a line
        p.setPen(QPen(QColor(PAL["line"]), 3))
        for k, r in self.at().items():
            if self.names.get(k, NONE) != NONE:
                x, y = SPOTS[k]
                a = QPointF(f.x() + f.width() * x, f.y() + f.height() * y)
                dx, dy = (1 if x == 0 else -1) * 26, (1 if y == 0 else -1) * 26
                if x != .5 and y != .5:
                    p.drawLine(a, a + QPointF(dx, 0))
                    p.drawLine(a, a + QPointF(0, dy))
                elif x == .5:
                    p.drawLine(a - QPointF(40, 0), a + QPointF(40, 0))
                else:
                    p.drawLine(a - QPointF(0, 30), a + QPointF(0, 30))
        for k, r in self.at().items():
            self.tag(p, k, r)
        p.end()


class Fingers(Drawing):
    """The gestures as small pictures: dots for the fingers, arrows for the way."""

    def __init__(self):
        super().__init__(176)

    def at(self):
        w = (self.width() - 10 * (len(PAD) - 1)) / len(PAD)
        return {k: QRectF(i * (w + 10), 0, w, 170) for i, k in enumerate(PAD)}

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        for k, r in self.at().items():
            on = self.names.get(k, NONE) != NONE
            p.save()
            p.translate(r.topLeft())
            p.setPen(QPen(QColor(PAL["line"] if k == self.hot else PAL["border"]), 1))
            p.setBrush(QColor(PAL["bg"]))
            p.drawPolygon(plate_path(r.width(), r.height(), 12))
            n, m, y = int(k[0]), r.width() / 2, 58.0
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(PAL["text"] if on else PAL["muted"]))
            ink = QPen(QColor(PAL["line"] if on else PAL["muted"]), 2.4)
            if k.endswith(("up", "down")):
                for i in range(n):
                    p.drawEllipse(QPointF(m + (i - (n - 1) / 2) * 24, y + abs(i - (n - 1) / 2) * 5), 7, 7)
                d = -1 if k.endswith("up") else 1
                p.setPen(ink)
                a, b = QPointF(m, y - d * 2 + d * 18), QPointF(m, y + d * 42)
                p.drawLine(a, b)
                p.drawLine(b, b + QPointF(-8, -d * 8))
                p.drawLine(b, b + QPointF(8, -d * 8))
            else:
                for x, z in ((-1, -1), (1, 1), (1, -1), (-1, 1))[:n]:
                    c = QPointF(m + x * 26, y + z * 22)
                    p.setPen(Qt.PenStyle.NoPen)
                    p.drawEllipse(c, 7, 7)
                    p.setPen(ink)
                    s = 1 if k.endswith("out") else -1
                    a = c + QPointF(x * 12, z * 10) if s > 0 else c - QPointF(x * 12, z * 10)
                    b = a + QPointF(x * 9 * s, z * 7.5 * s)
                    p.drawLine(a, b)
                    p.drawLine(b, b - QPointF(x * 7 * s, 0))
                    p.drawLine(b, b - QPointF(0, z * 7 * s))
            p.setFont(self.font())
            f = p.font()
            f.setPixelSize(12)
            p.setFont(f)
            p.setPen(QColor(PAL["muted"]))
            p.drawText(QRectF(4, 108, r.width() - 8, 18), Qt.AlignmentFlag.AlignCenter, p.fontMetrics().elidedText(PAD[k], Qt.TextElideMode.ElideRight, int(r.width() - 10)))
            p.restore()
            self.tag(p, k, QRectF(r.x() + 8, r.y() + 130, r.width() - 16, 32))
        p.end()


class Hands(Page):
    title, icon, about = "Gestures", "sudosoc-glyph-hand", "What the corners of the screen and the fingers on the touchpad do"
    words = "hot corners edges touchpad swipe pinch gesture fingers command trigger"

    def build(self):
        c = self.card("The screen", "Push the pointer into a corner or against an edge. Click a place to choose what it does.")
        self.screen_ = c.add(Screen())
        c = self.card("The touchpad", "Three or four fingers sideways go to the next workspace, four up show all windows and four down all workspaces. The rest is yours.")
        self.pad = c.add(Fingers())
        for w in (self.screen_, self.pad):
            w.asked.connect(lambda k, p, w=w: self.choose(k, w.mapToGlobal(p).toPoint()))
        c.row(button("As it was at first", lambda: self.do(["reset"])), button("All off", lambda: self.do(["off"])), button("Touchpad speed and clicks", lambda: self.app.go("kcm_touchpad")))
        self.now, self.what = {}, {}

    def shown(self):
        system.probe(["sudosoc-hands", "--json"], self.fill)

    def fill(self, c, o):
        try:
            s = json.loads(o)
        except ValueError:
            self.app.say("Not installed by this version. Run: sudosoc upgrade", "warn")
            return
        self.now, self.what = s["now"], s["what"]
        say = lambda k: self.what.get(self.now.get(k, ""), self.now.get(k) or NONE)          # noqa: E731
        self.screen_.put({k: say(k) for k in SPOTS})
        self.pad.put({k: say(k) for k in PAD})

    def choose(self, k, at):
        m = QMenu(self)
        for w, n in [("", NONE), *self.what.items()]:
            a = m.addAction(n)
            a.setCheckable(True)
            a.setChecked(self.now.get(k, "") == w)
            a.triggered.connect(lambda _=0, w=w: self.do(["set", k, w] if w else ["off", k]))
            if not w:
                m.addSeparator()
        m.addSeparator()
        m.addAction("A command of mine...", lambda: self.own(k))
        m.exec(at)

    def own(self, k):
        t, ok = QInputDialog.getText(self, "A command", "What should run?", text=self.now.get(k, "") if self.now.get(k) not in self.what else "")
        if ok and t.strip():
            self.do(["set", k, t.strip()])

    def do(self, args):
        self.runner.run(["sudosoc-hands", *args], "Changing it...", "Changed. Try it.", then=lambda: (self.app.say("Changed. Try it.", "ok"), self.shown()))

    def sizeHint(self):
        return QSize(760, 640)
