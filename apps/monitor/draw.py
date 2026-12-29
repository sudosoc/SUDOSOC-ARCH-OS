"""Dials, graphs and bars. They keep their own history and draw themselves."""
import math
from collections import deque

from PyQt6.QtCore import QPointF, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import QSizePolicy, QWidget

from sudosoc_skin import BODY, HEAD, PAL, glyph, plate_path


def ink(k, a=1.0):
    c = QColor(PAL.get(k, k))
    c.setAlphaF(a)
    return c


def font(px, face=HEAD, weight=QFont.Weight.Medium):
    f = QFont(face)
    f.setPixelSize(int(px))
    f.setWeight(weight)
    return f


def tone(part, calm="link"):
    """The colour of a share: calm, then amber, then red."""
    return "line" if part >= .9 else "warning" if part >= .75 else calm


class Panel(QWidget):
    """A plate with a title that can be clicked through to its page."""
    clicked = pyqtSignal()

    def __init__(self, title="", icon="", go=False):
        super().__init__()
        self.title, self.go, self.note = title, go, ""
        self.icon = glyph(icon, 17, PAL["muted"]) if icon else None
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        if go:
            self.setCursor(Qt.CursorShape.PointingHandCursor)
            self.setAccessibleName(title)

    def mouseReleaseEvent(self, e):
        if self.go and e.button() == Qt.MouseButton.LeftButton and self.rect().contains(e.position().toPoint()):
            self.clicked.emit()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h, hot = self.width(), self.height(), self.go and self.underMouse()
        p.setBrush(ink("surface2", .55))
        p.setPen(QPen(ink("line" if hot else "border", .8), 1))
        p.drawPolygon(plate_path(w, h, 13))
        p.setPen(QPen(ink("line"), 1.6))
        p.drawLine(QPointF(.5, 13), QPointF(13, .5))
        p.drawLine(QPointF(w - 13, h - .5), QPointF(w - .5, h - 13))
        x, top = 18, 0
        if self.title:
            if self.icon:
                self.icon.paint(p, 17, 14, 17, 17)
                x = 43
            p.setFont(font(14))
            p.setPen(ink("muted"))
            p.drawText(QRectF(x, 11, w - x - 18, 22), Qt.AlignmentFlag.AlignVCenter, self.title)
            if self.note:
                p.drawText(QRectF(x, 11, w - x - 18, 22), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight, self.note)
            top = 38
        self.body(p, QRectF(18, top, w - 36, h - top - 14))
        p.end()

    def body(self, p, r):
        pass


class Dial(Panel):
    """Ticks around three quarters of a circle, lit as far as the value goes."""

    def __init__(self, title, icon):
        super().__init__(title, icon, True)
        self.part, self.big, self.rows = 0, "...", []
        self.setMinimumSize(212, 168)

    def set(self, part, big, rows=(), note=""):
        self.part, self.big, self.rows, self.note = max(0, min(1, part or 0)), big, list(rows), note
        self.update()

    def body(self, p, r):
        d = min(r.height() + 8, r.width() * .56)
        c = QPointF(r.x() + d / 2, r.y() + r.height() / 2 + 4)
        n, R, col = 44, d / 2, tone(self.part, "text")
        for i in range(n):
            a = math.radians(135 + 270 * i / (n - 1))
            on = i / (n - 1) <= self.part and self.part > .004
            # Leaning a little, like everything else of ours.
            b = a + .055
            p.setPen(QPen(ink(("line" if i / (n - 1) > .75 or col != "text" and col != "warning" else col) if on else "border", 1 if on else .9), 2.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap))
            p.drawLine(QPointF(c.x() + (R - 11) * math.cos(a), c.y() + (R - 11) * math.sin(a)), QPointF(c.x() + R * math.cos(b), c.y() + R * math.sin(b)))
        p.setPen(ink("text"))
        p.setFont(font(d * .235, HEAD, QFont.Weight.DemiBold))
        p.drawText(QRectF(c.x() - R, c.y() - R, d, d), Qt.AlignmentFlag.AlignCenter, self.big)
        x, y = r.x() + d + 16, c.y() - len(self.rows) * 19 + 2
        for k, v in self.rows:
            p.setPen(ink("muted"))
            p.setFont(font(12, BODY))
            p.drawText(QRectF(x, y, r.right() - x, 16), Qt.AlignmentFlag.AlignVCenter, k)
            p.setPen(ink("text"))
            p.setFont(font(14))
            p.drawText(QRectF(x, y + 15, r.right() - x, 18), Qt.AlignmentFlag.AlignVCenter, p.fontMetrics().elidedText(str(v), Qt.TextElideMode.ElideRight, int(r.right() - x)))
            y += 38


class Graph(Panel):
    """Lines over the last minutes. Point at it to read a moment."""

    def __init__(self, title, icon, lines, says=lambda v: f"{v:.0f} %", top=100, go=False, keep=300):
        super().__init__(title, icon, go)
        self.lines = [(n, c, deque([0.0] * 2, maxlen=keep)) for n, c in lines]
        self.says, self.top, self.keep, self.at = says, top, keep, None
        self.setMouseTracking(True)
        self.setMinimumHeight(96)

    def add(self, *values):
        for (_, _, d), v in zip(self.lines, values):
            d.append(float(v or 0))
        self.update()

    def mouseMoveEvent(self, e):
        self.at = e.position().x()
        self.update()

    def leaveEvent(self, _):
        self.at = None
        self.update()

    def body(self, p, r):
        lines = [x for x in self.lines if x[0]] or self.lines
        many = len(lines) > 1 and r.height() > 70
        g = QRectF(r.x(), r.y(), r.width(), r.height() - (22 if many else 0))
        top = self.top or max(1024, max((max(d) for _, _, d in lines), default=0) * 1.15)
        p.setPen(QPen(ink("border", .55), 1))
        for i in range(5):
            y = g.y() + g.height() * i / 4
            p.drawLine(QPointF(g.x(), y), QPointF(g.right(), y))
        if not self.top and g.height() > 60:
            p.setFont(font(11, BODY))
            p.setPen(ink("muted", .9))
            p.drawText(QRectF(g.x(), g.y() + 1, 120, 14), Qt.AlignmentFlag.AlignLeft, self.says(top))
        step = g.width() / (self.keep - 1)
        for _, col, d in lines:
            path = QPainterPath()
            x0 = g.right() - (len(d) - 1) * step
            for i, v in enumerate(d):
                q = QPointF(x0 + i * step, g.bottom() - min(1, v / top) * g.height())
                path.lineTo(q) if i else path.moveTo(q)
            fill = QPainterPath(path)
            fill.lineTo(g.right(), g.bottom())
            fill.lineTo(x0, g.bottom())
            k = QLinearGradient(0, g.y(), 0, g.bottom())
            k.setColorAt(0, ink(col, .38))
            k.setColorAt(1, ink(col, .02))
            p.fillPath(fill, k)
            p.setPen(QPen(ink(col), 1.8))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(path)
        back = 0
        if self.at is not None and g.x() <= self.at <= g.right():
            back = int(round((g.right() - self.at) / step))
            p.setPen(QPen(ink("text", .5), 1))
            p.drawLine(QPointF(self.at, g.y()), QPointF(self.at, g.bottom()))
        if many:
            x = r.x()
            p.setFont(font(12.5, BODY))
            for n, col, d in lines:
                v = d[-1 - back] if back < len(d) else 0
                p.fillRect(QRectF(x, r.bottom() - 11, 12, 3), ink(col))
                t = f"{n}  {self.says(v)}"
                p.setPen(ink("text"))
                p.drawText(QPointF(x + 18, r.bottom() - 4), t)
                x += 18 + max(110, p.fontMetrics().horizontalAdvance(t)) + 22
            if back:
                p.setPen(ink("muted"))
                p.drawText(QRectF(r.x(), r.bottom() - 18, r.width(), 18), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, f"{back} s ago")
        elif back:
            p.setPen(ink("text"))
            p.setFont(font(12.5, BODY))
            p.drawText(QRectF(r.x(), r.y(), r.width(), 18), Qt.AlignmentFlag.AlignRight, self.says(lines[0][2][-1 - back] if back < len(lines[0][2]) else 0))


class Cores(Panel):
    """Every thread of the processor as a column."""

    def __init__(self, title="Threads", icon="chip"):
        super().__init__(title, icon, True)
        self.v = []
        self.setMinimumHeight(110)

    def set(self, v):
        self.v = v
        self.update()

    def body(self, p, r):
        n = max(1, len(self.v))
        gap = 6 if n <= 16 else 3
        w = min(150, (r.width() - gap * (n - 1)) / n)
        x = r.x()
        label = w >= 18
        h = r.height() - (18 if label else 0)
        for i, v in enumerate(self.v):
            seg = max(4, int(h / 7))
            for s in range(seg):
                y = r.y() + h - (s + 1) * (h / seg)
                on = v / 100 * seg > s + .15
                p.fillRect(QRectF(x, y + 1.5, w, h / seg - 2.4), ink(("line" if s / seg >= .75 else "text") if on else "border", 1 if on else .5))
            if label:
                p.setPen(ink("muted"))
                p.setFont(font(11, BODY))
                p.drawText(QRectF(x - 6, r.bottom() - 15, w + 12, 15), Qt.AlignmentFlag.AlignCenter, str(i))
            x += w + gap


class Lines(Panel):
    """Rows of text with a bar under each: the busiest programs, the disks."""
    picked = pyqtSignal(object)

    def __init__(self, title, icon, tall=38, none=""):
        super().__init__(title, icon, True)
        self.rows, self.tall, self.none = [], tall, none
        self.setMinimumHeight(120)

    def set(self, rows, note=""):
        """rows: (name, value, share or None, tone or "", key)"""
        self.rows, self.note = list(rows), note
        self.update()

    def under_(self, y):
        i = int((y - 38) // self.tall)
        return self.rows[i] if 0 <= i < len(self.rows) else None

    def mouseReleaseEvent(self, e):
        row = self.under_(e.position().y())
        if row and row[4] is not None and e.button() == Qt.MouseButton.LeftButton:
            self.picked.emit(row[4])
        else:
            super().mouseReleaseEvent(e)

    def body(self, p, r):
        if not self.rows and self.none:
            p.setPen(ink("muted"))
            p.setFont(font(13, BODY))
            p.drawText(r, Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextWordWrap, self.none)
        for i, (name, value, part, col, _) in enumerate(self.rows):
            y = r.y() + i * self.tall
            if y + self.tall > r.bottom() + 6:
                break
            f = font(13.5, BODY)
            p.setFont(f)
            m = p.fontMetrics()
            w = m.horizontalAdvance(value)
            if col and part is None:
                p.fillRect(QRectF(r.x(), y + 5, 3, 14), ink(col))
            dx = 11 if col and part is None else 0
            p.setPen(ink("text"))
            p.drawText(QRectF(r.x() + dx, y, r.width() - w - 14 - dx, 22), Qt.AlignmentFlag.AlignVCenter, m.elidedText(name, Qt.TextElideMode.ElideRight, int(r.width() - w - 14 - dx)))
            p.setPen(ink("muted"))
            p.drawText(QRectF(r.x(), y, r.width(), 22), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight, value)
            if part is not None:
                p.fillRect(QRectF(r.x(), y + 25, r.width(), 4), ink("border", .6))
                p.fillRect(QRectF(r.x(), y + 25, r.width() * max(0, min(1, part)), 4), ink(col or tone(part)))


class Parts(Panel):
    """One bar made of several things, and what each is."""

    def __init__(self, title, icon):
        super().__init__(title, icon)
        self.rows, self.all = [], 1
        self.setMinimumHeight(112)

    def set(self, rows, whole, note=""):
        self.rows, self.all, self.note = rows, max(1, whole), note
        self.update()

    def body(self, p, r):
        x = r.x()
        p.fillRect(QRectF(r.x(), r.y() + 4, r.width(), 22), ink("border", .5))
        for _, v, _, col, a in self.rows:
            w = r.width() * v / self.all
            p.fillRect(QRectF(x, r.y() + 4, max(0, w - 1.5), 22), ink(col, a))
            x += w
        x = r.x()
        for n, _, says, col, a in self.rows:
            p.fillRect(QRectF(x, r.y() + 41, 10, 10), ink(col, a))
            p.setFont(font(12, BODY))
            p.setPen(ink("muted"))
            p.drawText(QPointF(x + 17, r.y() + 50), n)
            w = p.fontMetrics().horizontalAdvance(n)
            p.setFont(font(14))
            p.setPen(ink("text"))
            p.drawText(QPointF(x + 17, r.y() + 68), says)
            x += 17 + max(w, p.fontMetrics().horizontalAdvance(says)) + 28
