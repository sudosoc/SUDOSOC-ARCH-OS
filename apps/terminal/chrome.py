"""The parts of the window that are drawn by hand: the tabs and the status bar.

Both take their colours from the terminal's palette, not the desktop's, so a
terminal with a scheme of its own is one piece from edge to edge.
"""
import math
import time
from pathlib import Path

from PyQt6.QtCore import QPoint, QPointF, QRectF, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QFontMetricsF, QPainter, QPainterPath, QPen, QPolygonF
from PyQt6.QtWidgets import QLineEdit, QSizePolicy, QToolTip, QWidget

from sudosoc_skin import MONO, head_font
from core import mix

LEAN = 9                        # how far a slash leans over the height of a bar


def poly(*p):
    return QPolygonF([QPointF(x, y) for x, y in p])


def slab(x, w, h, left=True, right=True, top=0):
    """A piece of a bar between two slashes."""
    a, b = (LEAN if left else 0), (LEAN if right else 0)
    return poly((x + a, top), (x + w + b, top), (x + w, h), (x, h))


def mono(px, bold=False):
    f = QFont(MONO)
    f.setPixelSize(px)
    f.setWeight(QFont.Weight.Bold if bold else QFont.Weight.Medium)
    return f


# ----------------------------------------------------- pictures, 14 x 14

def sign(p, name, x, y, colour):
    p.save()
    p.translate(x, y)
    c = QColor(colour)
    p.setPen(QPen(c, 1.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap, Qt.PenJoinStyle.MiterJoin))
    p.setBrush(Qt.BrushStyle.NoBrush)
    P = QPointF
    if name == "lock":
        p.drawPolyline(poly((4, 6.5), (4, 3.5), (6, 1.5), (8, 1.5), (10, 3.5), (10, 6.5)))
        p.setBrush(c)
        p.drawPolygon(poly((2.5, 6.5), (11.5, 6.5), (11.5, 11), (10, 12.5), (2.5, 12.5)))
    elif name == "flask":
        p.drawLine(P(4, 1.5), P(10, 1.5))
        p.drawPolygon(poly((5.5, 1.5), (5.5, 5.5), (2, 12.5), (12, 12.5), (8.5, 5.5), (8.5, 1.5)))
        p.setBrush(c)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawPolygon(poly((3.9, 9), (10.1, 9), (11.6, 12.3), (2.4, 12.3)))
    elif name == "target":
        p.drawPolygon(poly((7, 1), (12.5, 3), (12, 9), (7, 13), (2, 9), (1.5, 3)))
        p.drawLine(P(4.8, 9), P(9.2, 4.6))
    elif name == "branch":
        p.drawLine(P(4, 1.5), P(4, 12.5))
        p.drawPolyline(poly((4, 9.5), (10, 5.5), (10, 1.5)))
    elif name == "tick":
        p.drawPolyline(poly((2.5, 7.5), (5.7, 10.8), (11.5, 3.6)))
    elif name == "cross":
        p.drawLine(P(3, 3), P(11, 11))
        p.drawLine(P(11, 3), P(3, 11))
    elif name == "plus":
        p.drawLine(P(7, 2.5), P(7, 11.5))
        p.drawLine(P(2.5, 7), P(11.5, 7))
    elif name in ("right", "down"):
        p.drawPolygon(poly((3.5, 1.5), (12.5, 1.5), (12.5, 10), (10, 12.5), (1.5, 12.5), (1.5, 3.5)))
        p.drawLine(*((P(7, 1.5), P(7, 12.5)) if name == "right" else (P(1.5, 7), P(12.5, 7))))
    elif name == "find":
        p.drawPolygon(poly((4, 1.5), (7.5, 1.5), (10, 4), (10, 7), (7.5, 9.5), (4, 9.5), (1.5, 7), (1.5, 4)))
        p.drawLine(P(8.8, 8.8), P(12.8, 12.8))
    elif name == "tune":
        for i, at in enumerate((9.5, 4.5, 8)):
            yy = 3 + i * 4
            p.drawLine(P(1, yy), P(13, yy))
            p.fillRect(QRectF(at - 1.5, yy - 2, 3, 4), c)
    elif name == "command":
        p.drawPolyline(poly((2, 3), (6, 7), (2, 11)))
        p.drawLine(P(7.5, 11.5), P(12.5, 11.5))
    elif name == "record":
        p.setBrush(c)
        p.drawPolygon(poly((5, 3), (11, 3), (9, 11), (3, 11)))
    p.restore()


class Bar(QWidget):
    """A strip that knows what is under the pointer."""

    def __init__(self, height):
        super().__init__()
        self.setFixedHeight(height)
        self.setMouseTracking(True)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.c = {}
        self.spots, self.hot = [], None         # (rectangle, key, tip)

    def colours(self, c):
        self.c = c
        self.update()

    def at(self, pos):
        return next((s for s in reversed(self.spots) if s[0].contains(QPointF(pos))), None)

    def mouseMoveEvent(self, e):
        s = self.at(e.position().toPoint())
        k = s[1] if s else None
        if k != self.hot:
            self.hot = k
            self.setCursor(Qt.CursorShape.PointingHandCursor if k else Qt.CursorShape.ArrowCursor)
            self.update()

    def leaveEvent(self, _):
        self.hot = None
        self.update()

    def event(self, e):
        if e.type() == e.Type.ToolTip:
            s = self.at(e.pos())
            QToolTip.showText(e.globalPos(), s[2], self) if s and s[2] else QToolTip.hideText()
            return True
        return super().event(e)


# ------------------------------------------------------------------- tabs

class Tabs(Bar):
    picked, closed, renamed = pyqtSignal(int), pyqtSignal(int), pyqtSignal(int, str)
    moved = pyqtSignal(int, int)
    tool = pyqtSignal(str)
    menu = pyqtSignal(int, QPoint)
    TOOLS = [("right", "Split to the right  Ctrl+Shift+R"), ("down", "Split downwards  Ctrl+Shift+D"), ("find", "Find  Ctrl+Shift+F"),
             ("command", "Commands  Ctrl+Shift+P"), ("tune", "Customise  Ctrl+,")]

    def __init__(self):
        super().__init__(38)
        self.items, self.now, self.shift = [], 0, 0         # items: {"text", "state": "" | "run" | "bad" | "new"}
        self.on = set()
        self.press, self.drag, self.edit = None, None, None

    def show_tabs(self, items, now):
        if items != self.items or now != self.now:
            self.items, self.now = items, now
            self._keep_in_view()
            self.update()

    def room(self):
        return self.width() - 34 * len(self.TOOLS) - 14 - 38

    def each(self):
        n = max(1, len(self.items))
        return max(116, min(230, (self.room() - LEAN) / n))

    def _keep_in_view(self):
        w, room = self.each(), self.room()
        self.shift = max(0, min(self.shift, max(0, w * len(self.items) - room)))
        if self.now * w < self.shift:
            self.shift = self.now * w
        elif (self.now + 1) * w > self.shift + room:
            self.shift = (self.now + 1) * w - room

    def resizeEvent(self, e):
        self._keep_in_view()
        super().resizeEvent(e)

    def paintEvent(self, _):
        if not self.c:
            return
        c, p = self.c, QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        H, w, room = self.height(), self.each(), self.room()
        p.fillRect(self.rect(), QColor(c["surface"]))
        p.fillRect(0, H - 1, self.width(), 1, QColor(c["border"]))
        self.spots = []
        p.save()
        p.setClipRect(QRectF(0, 0, room + LEAN, H))
        f = head_font(10)
        order = [i for i in range(len(self.items)) if i != self.now] + ([self.now] if self.now < len(self.items) else [])
        for i in order:
            it, x = self.items[i], i * w - self.shift
            if self.drag and self.drag[0] == i:
                x = max(0, min(room - w, self.drag[1]))
            on, hot = i == self.now, self.hot in (("tab", i), ("close", i))
            shape = poly((x + 10, 5), (x + w - 4, 5), (x + w - 4 + LEAN, H) if on else (x + w - 4, H), (x, H), (x, 15)) if on else poly((x + 10, 5), (x + w - 4, 5), (x + w - 4, H - 1), (x, H - 1), (x, 15))
            if on:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(c["bg"]))
                p.drawPolygon(shape)
                p.setPen(QPen(QColor(c["border"]), 1))
                p.drawPolyline(poly((x + .5, H), (x + .5, 15), (x + 10, 5.5), (x + w - 4, 5.5), (x + w - 4 + LEAN, H)))
                p.setPen(QPen(QColor(c["line"]), 2.4))
                p.drawPolyline(poly((x + 1, 15), (x + 10.5, 5.5), (x + w * .62, 5.5)))
            elif hot:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(c["surface2"]))
                p.drawPolygon(shape)
            if not on and i + 1 != self.now:
                p.setPen(QPen(QColor(c["border"]), 1))
                p.drawLine(QPointF(x + w - 1, 13), QPointF(x + w - 7, H - 10))
            tx = x + 16
            tone = {"run": c["link"], "bad": c["error"], "new": c["warning"]}.get(it["state"])
            if tone:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(tone))
                p.drawPolygon(poly((tx + 3, 15), (tx + 7, 15), (tx + 4, 26), (tx, 26)))
                tx += 13
            p.setPen(QColor(c["text"] if on or hot else c["muted"]))
            p.setFont(f)
            cross = on or hot
            room_ = w - (tx - x) - (30 if cross else 12)
            p.drawText(QRectF(tx, 5, room_, H - 6), Qt.AlignmentFlag.AlignVCenter, QFontMetricsF(f).elidedText(it["text"], Qt.TextElideMode.ElideRight, room_))
            r = QRectF(x, 0, w, H).intersected(QRectF(0, 0, room, H))
            if r.width() > 0:
                self.spots.append((r, ("tab", i), it.get("tip", "")))
            if cross:
                k = QRectF(x + w - 26, 11, 18, 18)
                self.spots.append((k, ("close", i), "Close  Ctrl+Shift+W"))
                if self.hot == ("close", i):
                    p.fillRect(k, QColor(c["surface2"]))
                p.save()
                p.translate(k.x() + 3.5, k.y() + 3.5)
                p.scale(.78, .78)
                sign(p, "cross", 0, 0, c["line"] if self.hot == ("close", i) else c["muted"])
                p.restore()
        p.restore()
        x = min(len(self.items) * w - self.shift, room) + 8
        self._tool(p, "plus", x, "New tab  Ctrl+Shift+T")
        x = self.width() - 34 * len(self.TOOLS) - 8
        for name, tip in self.TOOLS:
            self._tool(p, name, x, tip)
            x += 34
        p.end()

    def _tool(self, p, name, x, tip):
        c, r = self.c, QRectF(x, 6, 30, 26)
        hot, on = self.hot == ("tool", name), name in self.on
        if hot or on:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(c["deep"] if on else c["surface2"]))
            p.drawPolygon(poly((x + 7, 6), (x + 30, 6), (x + 30, 25), (x + 23, 32), (x, 32), (x, 13)))
        sign(p, name, x + 8, 12, "#FFFFFF" if on else c["text"] if hot else c["muted"])
        self.spots.append((r, ("tool", name), tip))

    def mousePressEvent(self, e):
        s = self.at(e.position().toPoint())
        self.press = (s[1] if s else None, e.position().x())
        if s and s[1][0] == "tab" and e.button() == Qt.MouseButton.LeftButton:
            self.picked.emit(s[1][1])

    def mouseMoveEvent(self, e):
        super().mouseMoveEvent(e)
        if self.press and self.press[0] and self.press[0][0] == "tab" and e.buttons() & Qt.MouseButton.LeftButton and len(self.items) > 1:
            i, d = self.press[0][1], e.position().x() - self.press[1]
            if self.drag or abs(d) > 8:
                w = self.each()
                x = i * w - self.shift + d
                self.drag = (i, x)
                to = max(0, min(len(self.items) - 1, round((x + self.shift) / w)))
                if to != i:
                    self.moved.emit(i, to)
                    self.press = (("tab", to), self.press[1] + (to - i) * w)
                    self.drag = (to, x)
                self.update()

    def mouseReleaseEvent(self, e):
        press, self.press, dragged, self.drag = self.press, None, self.drag, None
        self.update()
        s = self.at(e.position().toPoint())
        if dragged or not s or not press or s[1] != press[0]:
            return
        kind, what = s[1]
        if e.button() == Qt.MouseButton.MiddleButton and kind == "tab" or e.button() == Qt.MouseButton.LeftButton and kind == "close":
            self.closed.emit(what)
        elif e.button() == Qt.MouseButton.RightButton and kind == "tab":
            self.menu.emit(what, e.globalPosition().toPoint())
        elif e.button() == Qt.MouseButton.LeftButton and kind == "tool":
            self.tool.emit(what)

    def mouseDoubleClickEvent(self, e):
        s = self.at(e.position().toPoint())
        if not s:
            self.tool.emit("plus")
        elif s[1][0] == "tab":
            self.rename(s[1][1])

    def wheelEvent(self, e):
        d = e.angleDelta().y() or e.angleDelta().x()
        if d and self.items:
            self.picked.emit((self.now + (-1 if d > 0 else 1)) % len(self.items))

    def rename(self, i):
        w, ed = self.each(), QLineEdit(self.items[i]["text"], self)
        ed.setGeometry(int(i * w - self.shift + 8), 7, int(w - 20), 26)
        ed.selectAll()
        done = []

        def finish(keep):
            if not done:
                done.append(1)
                if keep:
                    self.renamed.emit(i, ed.text().strip())
                ed.deleteLater()
        ed.returnPressed.connect(lambda: finish(True))
        ed.editingFinished.connect(lambda: finish(True))
        ed.show()
        ed.setFocus()


# ------------------------------------------------------------- status bar

class Status(Bar):
    """What you would otherwise have to ask for."""
    act = pyqtSignal(str)
    # The first to go when the window is narrow.
    SPARE = ("kernel", "load", "folder", "address", "pulse", "git", "clock", "record")

    def __init__(self):
        super().__init__(30)
        self.chips = []
        self.until = 0                      # when lab ends by itself
        self.mode, self.going = "", ""      # locked | lab | "" when hardening is not there; the one being switched to
        self.facts, self.past = {}, []
        self.recording, self.beat = False, 0.0
        self.t = QTimer(self)
        self.t.setInterval(40)
        self.t.timeout.connect(self._step)

    def _step(self):
        self.beat = (self.beat + .02) % 1
        self.update()

    def set(self, **k):
        for n, v in k.items():
            setattr(self, n, v)
        busy = bool(self.going)
        if busy != self.t.isActive():
            self.t.start() if busy else self.t.stop()
        self.update()

    def pieces(self):
        """[(key, sign, text, colour, tip)] for the left and the right."""
        c, f = self.c, self.facts
        left, right = [], []
        if self.recording:
            left.append(("record", "record", "JOURNAL", c["line"], "Every command is being written down. Click to stop."))
        if "scope" in self.chips:
            s = f.get("scope")
            left.append(("scope", "target", (s[0] + (f" +{len(s) - 1}" if len(s) > 1 else "")) if s else "NO SCOPE", c["line"] if s else c["muted"],
                         "In scope: " + ", ".join(s) + "\nTools aimed anywhere else do not start. Click to change." if s else "Set the targets you have permission for, and tools aimed anywhere else will not start"))
        if "git" in self.chips and f.get("branch"):
            left.append(("git", "branch", f["branch"] + ("*" if f.get("dirty") else ""), mix(c["link"], c["text"], .15), "Uncommitted changes. Click for git status." if f.get("dirty") else "Nothing to commit. Click for git status."))
        if "folder" in self.chips and f.get("folder"):
            left.append(("folder", "", f["folder"], c["muted"], "Open this folder in the file manager"))
        if "pulse" in self.chips and self.past:
            right.append(("pulse", "", "", "", "The last commands: tall ones took long, red ones failed. Click to use one again."))
        if "result" in self.chips:
            if f.get("since"):
                s = max(0, time.time() - f["since"] / 1e6)
                right.append(("result", "", (f.get("program") or "running") + "  " + span(s), c["link"], "Running now"))
            elif f.get("program"):
                right.append(("result", "", f["program"], c["link"], "Running now"))
            elif f.get("code") is not None:
                ok = f["code"] == 0
                right.append(("result", "tick" if ok else "cross", ("" if ok else f"{f['code']}  ") + span(f.get("took", 0)), c["success"] if ok else c["error"],
                              "The last command finished well" if ok else f"The last command failed with code {f['code']}{WHY.get(f['code'], '')}"))
        if "load" in self.chips and f.get("load"):
            right.append(("load", "", f["load"], c["muted"], "Processor and memory in use. Click for the system monitor."))
        if "address" in self.chips and f.get("address"):
            vpn = f.get("vpn")
            right.append(("address", "", f["address"], c["success"] if vpn else c["muted"], (f"Your address on the VPN ({vpn})" if vpn else "Your address on the network") + ". Click to copy it."))
        if "kernel" in self.chips:
            right.append(("kernel", "", f.get("kernel", ""), c["muted"], "The running kernel"))
        if "clock" in self.chips:
            right.append(("clock", "", time.strftime("%H:%M:%S"), c["text"], time.strftime("%A %d %B %Y")))
        return left, right

    def paintEvent(self, _):
        if not self.c:
            return
        c, p = self.c, QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        W, H = self.width(), self.height()
        tone = QColor(c["warning"] if "lab" in (self.mode, self.going) and self.going != "locked" else c["success"] if self.mode else c["muted"])
        p.fillRect(self.rect(), QColor(c["surface"]))
        # The edge says which mode this is even when nothing else is read.
        p.fillRect(0, 0, W, 1, QColor(c["border"]))
        for i in range(48):
            t = QColor(tone)
            t.setAlphaF(max(0, 1 - i / 48) ** 1.6)
            p.fillRect(QRectF(i * W * .55 / 48, 0, W * .55 / 48 + 1, 2), t)
        self.spots = []
        x = self._switch(p, tone)
        left, right = self.pieces()
        f = mono(11)
        m = QFontMetricsF(f)

        def width(q):
            return len(self.past) * 6 + 22 if q[0] == "pulse" else m.horizontalAdvance(q[2]) + (18 if q[1] else 0) + 26
        for spare in self.SPARE:
            if x + 10 + sum(map(width, left + right)) <= W:
                break
            left, right = [q for q in left if q[0] != spare], [q for q in right if q[0] != spare]
        p.setFont(f)
        for q in left:
            x = self._chip(p, q, x, width(q), True)
        x = W - sum(map(width, right))
        for q in right:
            x = self._chip(p, q, x, width(q), False)
        p.end()

    def _switch(self, p, tone):
        """Locked and lab, side by side: the one in force is filled."""
        c, H, x = self.c, self.height(), 0
        f = head_font(9.5)
        m = QFontMetricsF(f)
        p.setFont(f)
        if not self.mode and not self.going:
            text = "MODE NOT SET UP"
            w = m.horizontalAdvance(text) + 28
            p.setPen(QColor(c["muted"]))
            p.drawText(QRectF(12, 0, w, H), Qt.AlignmentFlag.AlignVCenter, text)
            self.spots.append((QRectF(0, 0, w, H), "mode", "The hardening stage has not been run:  sudosoc upgrade hardening"))
            return x + w
        for name, picture, tip in (("locked", "lock", "Locked: nothing gets in. For every day."), ("lab", "flask", "Lab: private networks can reach this machine, so listeners and shells work.")):
            left = self.until - time.time() if name == "lab" and self.mode == "lab" else 0
            text = name.upper() + (f"  {int(left // 3600)}:{int(left % 3600 // 60):02}" if left > 0 else "")
            w = m.horizontalAdvance(text) + 46
            on, going, hot = self.mode == name and not self.going, self.going == name, self.hot == name
            shape = slab(x, w, H, left=x > 0, top=2)
            fill = QColor(c["warning"] if name == "lab" else c["success"])
            ink = c["bg"] if QColor(c["bg"]).lightnessF() < .5 else "#FFFFFF"
            p.setPen(Qt.PenStyle.NoPen)
            if on:
                p.setBrush(fill)
                p.drawPolygon(shape)
            elif going:
                fill.setAlphaF(.25 + .3 * abs(math.sin(self.beat * math.pi)))
                p.setBrush(fill)
                p.drawPolygon(shape)
            else:
                p.setBrush(QColor(c["surface2"]))
                p.drawPolygon(shape)
            col = ink if on else c["text"] if hot or going else c["muted"]
            sign(p, picture, x + 13, 9, col)
            p.setPen(QColor(col))
            p.drawText(QRectF(x + 33, 2, w, H - 2), Qt.AlignmentFlag.AlignVCenter, text)
            self.spots.append((QRectF(x, 0, w, H), name, tip + ("" if on else "\nClick to switch; it asks for your password.") + ("\nRight-click to give it an end." if name == "lab" else "")))
            x += w
        return x + 4

    def _chip(self, p, q, x, w, left):
        key, picture, text, colour, tip = q
        c, H, hot = self.c, self.height(), self.hot == key
        last = key == "clock"
        if hot or last:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(mix(c["deep"], c["surface"], .35) if last and not hot else c["surface2"]))
            p.drawPolygon(slab(x, w + (LEAN if last else 0), H, top=1))
        p.setPen(QPen(QColor(c["border"]), 1.2))
        e = x + w if left else x
        p.drawLine(QPointF(e + LEAN, 3), QPointF(e, H))
        tx = x + 17
        if key == "pulse":
            for i, (code, took, _) in enumerate(self.past):
                h = 5 + min(13, 3.2 * math.log2(1 + took))
                p.setPen(Qt.PenStyle.NoPen)
                k = QColor(c["success"] if code == 0 else c["error"])
                k.setAlphaF(.35 + .65 * (i + 1) / len(self.past))
                p.setBrush(k)
                b = H - 7
                p.drawPolygon(poly((tx + i * 6 + h * .28, b - h), (tx + i * 6 + h * .28 + 3, b - h), (tx + i * 6 + 3, b), (tx + i * 6, b)))
        else:
            if picture:
                sign(p, picture, tx, 9, colour)
                tx += 18
            p.setPen(QColor(c["text"] if hot else colour))
            p.drawText(QRectF(tx, 1, w, H), Qt.AlignmentFlag.AlignVCenter, text)
        self.spots.append((QRectF(x, 0, w, H), key, tip))
        return x + w

    def mouseReleaseEvent(self, e):
        s = self.at(e.position().toPoint())
        if s and e.button() in (Qt.MouseButton.LeftButton, Qt.MouseButton.RightButton):
            self.act.emit(s[1] if e.button() == Qt.MouseButton.LeftButton else "ends" if s[1] == "lab" else "menu")


WHY = {126: ": it is not a program, or not allowed to run", 127: ": there is no such command", 130: ": stopped with Ctrl+C", 137: ": it was killed", 139: ": it crashed", 143: ": it was asked to stop"}


def span(s):
    if s < 1:
        return f"{int(s * 1000)}ms"
    if s < 10:
        return f"{s:.1f}s"
    s = int(s)
    return f"{s}s" if s < 60 else f"{s // 60}m {s % 60:02}s" if s < 3600 else f"{s // 3600}h {s % 3600 // 60:02}m"


class Scan(QWidget):
    """Faint lines over the text, like a tube. The pointer goes through."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.much, self.glow = 0, "#FFFFFF"

    def paintEvent(self, e):
        p = QPainter(self)
        r, k = e.rect(), QColor(0, 0, 0)
        k.setAlphaF(.34 * self.much / 100)
        for y in range(r.top() - r.top() % 3, r.bottom() + 1, 3):
            p.fillRect(r.left(), y, r.width(), 1, k)
        w, h = self.width(), self.height()
        g = QPainterPath()
        g.addRect(QRectF(0, 0, w, h))
        c = QColor(self.glow)
        c.setAlphaF(.035 * self.much / 100)
        p.fillPath(g, c)
        p.end()


def load_now(before):
    """("cpu 12%  mem 3.1G", numbers for the next call)"""
    try:
        v = [int(x) for x in Path("/proc/stat").read_text().split("\n", 1)[0].split()[1:9]]
        m = dict(r.split(":") for r in Path("/proc/meminfo").read_text().splitlines()[:3])
        used = (int(m["MemTotal"].split()[0]) - int(m["MemAvailable"].split()[0])) / 1048576
    except (OSError, ValueError, KeyError):
        return "", before
    now = (sum(v), v[3] + v[4])
    d = now[0] - before[0] if before else 0
    return f"cpu {100 - 100 * (now[1] - before[1]) // d if d > 0 else 0}%  mem {used:.1f}G", now
