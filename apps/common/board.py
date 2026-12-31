"""The board of shortcuts: all of them at a glance, each one a click from being
another. Opened by sudosoc-keys, which does the asking."""
import sys

from PyQt6.QtCore import QEvent, QRectF, Qt, QTimer
from PyQt6.QtGui import QColor, QFontMetrics, QIcon, QKeySequence, QPainter
from PyQt6.QtWidgets import QApplication, QHBoxLayout, QLabel, QLineEdit, QPushButton, QScrollArea, QVBoxLayout, QWidget

import keys as K
import sudosoc_skin as skin
from sudosoc_skin import PAL, head_font, muted, plate_path

MODS = (Qt.Key.Key_Meta, Qt.Key.Key_Control, Qt.Key.Key_Alt, Qt.Key.Key_Shift, Qt.Key.Key_Super_L, Qt.Key.Key_Super_R, Qt.Key.Key_AltGr, Qt.Key.Key_unknown)


class Line(QWidget):
    """What it does, and its keys as caps."""

    def __init__(self, s, board):
        super().__init__()
        self.s, self.board, self.hot = s, board, False
        self.setFixedHeight(34)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAccessibleName(f"{s['name']}: {', '.join(s['keys']) or 'no keys'}")
        self.setToolTip(f"{s['name']}\n{', '.join(s['keys']) or 'No keys'}")

    def event(self, e):
        if e.type() in (QEvent.Type.Enter, QEvent.Type.Leave, QEvent.Type.FocusIn, QEvent.Type.FocusOut):
            self.hot = self.underMouse() or self.hasFocus() if e.type() != QEvent.Type.Leave else self.hasFocus()
            self.update()
        return super().event(e)

    def mouseReleaseEvent(self, e):
        if self.rect().contains(e.position().toPoint()):
            self.board.change(self)

    def keyPressEvent(self, e):
        self.board.change(self) if e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and self.board.waits is None else super().keyPressEvent(e)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        wait = self.board.waits is self
        if self.hot or wait:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(PAL["sel"]))
            p.drawPolygon(plate_path(self.width(), self.height(), 7))
        ink = QColor(PAL["seltext"] if self.hot or wait else PAL["text"])
        f = head_font(9.5)
        m, x = QFontMetrics(f), self.width() - 8.0
        p.setFont(f)
        if wait:
            p.setPen(QColor(PAL["hot"]))
            p.drawText(QRectF(0, 0, x, self.height()), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, "Press the new keys")
            x -= m.horizontalAdvance("Press the new keys") + 10
        else:
            wide = lambda k: sum(max(24, m.horizontalAdvance(c) + 14) + 4 for c in k.replace("++", "+Plus").split("+"))      # noqa: E731
            # The shortest first; a second one only where the name keeps its room.
            some = sorted(self.s["keys"], key=wide)[:2]
            if len(some) > 1 and wide(some[0]) + wide(some[1]) > self.width() - 40 - min(self.width() * .5, self.fontMetrics().horizontalAdvance(self.s["name"])):
                some = some[:1]
            for n, k in enumerate(some):
                if n:
                    x -= 6
                for cap in reversed(k.replace("++", "+Plus").split("+")):
                    cap = {"Plus": "+", "Meta": "Meta"}.get(cap, cap)
                    w = max(24, m.horizontalAdvance(cap) + 14)
                    x -= w
                    r = QRectF(x, 6, w, self.height() - 12)
                    p.save()
                    p.translate(r.topLeft())
                    p.setPen(QColor(PAL["border"]))
                    p.setBrush(QColor(PAL["surface2"]))
                    p.drawPolygon(plate_path(r.width(), r.height(), 5))
                    p.restore()
                    p.setPen(QColor(PAL["text"]))
                    p.drawText(r, Qt.AlignmentFlag.AlignCenter, cap)
                    x -= 4
        p.setFont(self.font())
        p.setPen(ink)
        name = self.fontMetrics().elidedText(self.s["name"], Qt.TextElideMode.ElideRight, int(x - 18))
        p.drawText(QRectF(10, 0, x - 14, self.height()), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, name)
        p.end()


class Board(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Shortcuts")
        self.setWindowIcon(QIcon.fromTheme("sudosoc-glyph-keyboard"))
        g = self.screen().availableGeometry()
        self.resize(int(min(g.width() * .86, 1500)), int(min(g.height() * .86, 960)))
        self.waits, self.lines, self.all = None, [], False
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        v.addWidget(skin.Header("Shortcuts", "Click one to give it other keys"))
        h = QHBoxLayout()
        h.setContentsMargins(24, 14, 24, 6)
        h.setSpacing(12)
        self.find = QLineEdit()
        self.find.setPlaceholderText("Find by what it does, or by its keys")
        self.find.textChanged.connect(self.fill)
        self.more = QPushButton("Those without keys too")
        self.more.setCheckable(True)
        self.more.setAutoDefault(False)
        self.more.toggled.connect(self.fill)
        h.addWidget(self.find, 1)
        h.addWidget(self.more)
        v.addLayout(h)
        self.says = muted("")
        self.says.setContentsMargins(26, 0, 24, 6)
        self.says.setWordWrap(True)
        v.addWidget(self.says)
        self.area = QScrollArea()
        self.area.setWidgetResizable(True)
        self.area.setFrameShape(QScrollArea.Shape.NoFrame)
        self.area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        v.addWidget(self.area, 1)
        QApplication.instance().installEventFilter(self)
        self.known = []
        QTimer.singleShot(0, self.read)

    def read(self):
        self.known = K.every()
        self.fill()
        if not self.known:
            self.says.setText("The desktop did not say what its shortcuts are.")

    def fill(self, *_):
        self.waits = None
        want = self.find.text().lower().strip()
        rows = [s for s in self.known if (s["keys"] or self.more.isChecked()) and all(w in f"{s['name']} {s['of']} {' '.join(s['keys'])}".lower() for w in want.split())]
        blocks = [(n, [s for s in rows if s["page"] == n]) for n, _ in K.PAGES]
        blocks = [(n, l) for n, l in blocks if l]
        # Columns of about the same length, a long page going on in the next.
        cols = max(1, min(4, self.width() // 330))
        box = QWidget()
        h = QHBoxLayout(box)
        h.setContentsMargins(24, 6, 24, 24)
        h.setSpacing(26)
        flat = [x for n, l in blocks for x in [n, *l]]
        each = max(12, -(-len(flat) // cols))
        at, head = 0, ""
        for _ in range(cols):
            c = QVBoxLayout()
            c.setSpacing(2)
            part = flat[at:at + each]
            if part and isinstance(part[-1], str):          # no heading alone at the foot
                part = part[:-1]
            at += len(part) or each
            if part and not isinstance(part[0], str):
                part = [head + ", more", *part]
            for s in part:
                if isinstance(s, str):
                    head = s.removesuffix(", more")
                    t = QLabel(s)
                    t.setFont(head_font(13))
                    t.setContentsMargins(8, 12, 0, 4)
                    c.addWidget(t)
                else:
                    c.addWidget(Line(s, self))
            c.addStretch(1)
            h.addLayout(c, 1)
        self.area.setWidget(box)
        if self.known:
            self.says.setText("" if rows else "Nothing matches.")

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if e.oldSize().width() // 330 != e.size().width() // 330 and self.known:
            QTimer.singleShot(0, self.fill)

    def change(self, line):
        old, self.waits = self.waits, line if self.waits is not line else None
        for w in (old, line):
            if w:
                w.update()
        K.ask("blockGlobalShortcuts", "b", "true" if self.waits else "false")
        self.says.setText("Press the new keys. Backspace takes them away, Esc leaves it as it is." + (f"  It came with {', '.join(line.s['first'])}: press Home for that." if self.waits and line.s["first"] and line.s["first"] != line.s["keys"] else "") if self.waits else "")

    def eventFilter(self, o, e):
        if e.type() != e.Type.KeyPress:
            return False
        if self.waits is None:
            if e.key() == Qt.Key.Key_Escape and self.isActiveWindow():
                self.find.clear() if self.find.text() else self.close()
                return True
            return False
        k = e.key()
        if k in MODS:
            return True
        line = self.waits
        if k == Qt.Key.Key_Escape and not e.modifiers():
            self.change(line)
            return True
        plain = not e.modifiers() & ~Qt.KeyboardModifier.KeypadModifier
        if plain and k in (Qt.Key.Key_Backspace, Qt.Key.Key_Delete):
            new = []
        elif plain and k == Qt.Key.Key_Home:
            new = line.s["first"]
        elif plain and not Qt.Key.Key_F1 <= k <= Qt.Key.Key_F35 and k < Qt.Key.Key_Back:
            self.says.setText("One key alone would be lost for typing. Hold Meta, Ctrl or Alt with it.")
            return True
        else:
            new = [QKeySequence(e.keyCombination()).toString().replace("Escape", "Esc")]
        who = K.taken(new[0], line.s) if new and new != line.s["first"] else None
        if who:
            self.says.setText(f"{new[0]} belongs to: {who['name']}. Give that one other keys first, or press different ones.")
            return True
        ok = K.give(line.s, new)
        name = line.s["name"]
        self.change(line)
        self.read()
        self.says.setText(f"{name}: {', '.join(new) or 'no keys'}." if ok else "The desktop did not take it.")
        return True

    def closeEvent(self, e):
        if self.waits:
            K.ask("blockGlobalShortcuts", "b", "false")
        super().closeEvent(e)

    def paintEvent(self, _):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(PAL["bg"]))
        p.end()


def main():
    app = QApplication(sys.argv[:1])
    app.setApplicationName("Shortcuts")
    app.setDesktopFileName("sudosoc-keys")
    if skin.handed_over("keys", ""):
        return 0
    skin.dress(app)
    w = Board()
    skin.listen("keys", w, lambda *_: None)
    w.show()
    return app.exec()
