"""The first page of a section: a card for everything that is in it."""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QIcon, QPainter, QPen
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout

from parts import Page, Tap, grid
from sudosoc_skin import FORM, PAL, glyph, head_font, muted, pane


class Entry(Tap):
    """A picture on its own ground, a name, a line on what it is for."""

    def __init__(self, icon, name, line, act):
        super().__init__(68)
        self.icon = icon
        h = QHBoxLayout(self)
        h.setContentsMargins(70, 8, 38, 8)
        v = QVBoxLayout()
        v.setSpacing(0)
        v.addStretch(1)
        t = QLabel(name)
        t.setFont(head_font(11))
        v.addWidget(t)
        self.line = muted("", 12)
        self.line.setMinimumWidth(1)
        self.says = line
        v.addWidget(self.line)
        v.addStretch(1)
        h.addLayout(v, 1)
        self.clicked.connect(act)
        self.setAccessibleName(name)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.line.setText(self.line.fontMetrics().elidedText(self.says, Qt.TextElideMode.ElideRight, self.width() - 112))

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        hot = self.underMouse() or self.hasFocus()
        f = QColor(PAL["near" if hot else "surface2"])
        f.setAlphaF(.75 if hot else .42)
        p.setBrush(f)
        p.setPen(QPen(QColor(PAL["line" if self.hasFocus() else "rim" if hot else "border"]), 1))
        p.drawPath(pane(self.width(), self.height(), "card"))
        p.translate(14, 14)
        f = QColor(PAL["text"])
        f.setAlphaF(.06)
        p.setBrush(f)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawPath(pane(40, 40))
        self.icon.paint(p, 6, 6, 28, 28)
        p.resetTransform()
        glyph("right", 14, PAL["text" if hot else "muted"]).paint(p, self.width() - 30, self.height() // 2 - 7, 14, 14)
        p.end()


class Index(Page):
    def __init__(self, app, section):
        self.section = section
        self.title, self.icon, self.about, self.words = section.title, section.icon, section.about, ""
        super().__init__(app)

    def build(self):
        self.v.setSpacing(FORM["gap"] + 2)
        for name, tabs in self.section.groups:
            if name:
                t = QLabel(name)
                t.setFont(head_font(11))
                t.setStyleSheet(f"color:{PAL['muted']};")
                self.v.addSpacing(FORM["gap"])
                self.v.addWidget(t)
            cards = []
            for t in tabs:
                if isinstance(t, self.app.K):
                    _, about, _, icon = self.app.panels.describe(t.kcm)
                else:
                    about, icon = t.about, t.icon
                pic = QIcon.fromTheme(icon)
                cards.append(Entry(pic if not pic.isNull() else QIcon.fromTheme(self.section.icon), t.title, about, lambda t=t: self.app.go(t.title, self.section.title)))
            self.v.addLayout(grid(cards, 2, FORM["gap"] + 2, fill=True))
