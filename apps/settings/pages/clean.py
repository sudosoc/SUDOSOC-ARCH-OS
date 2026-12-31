import json

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QPainter
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QMessageBox, QVBoxLayout, QWidget

import system
from parts import Page, button, rule
from sudosoc_skin import PAL, head_font, muted

LONG = 600000           # a full disk takes a while to add up


def human(n):
    return f"{n / 1e9:.1f} GB" if n < 1e11 and n >= 1e9 else f"{n / 1e9:.0f} GB" if n >= 1e9 else f"{n / 1e6:.0f} MB"


class Where(QWidget):
    """The disk as one bar, each part as long as it is large, with the names
    below it in as many rows as they need."""

    def __init__(self):
        super().__init__()
        self.parts, self.total = [], 1
        self.setFixedHeight(84)

    def put(self, parts, total):
        self.parts, self.total = [p for p in parts if p["size"] > total * .002], total
        self.setAccessibleName(", ".join(f"{p['name']} {human(p['size'])}" for p in self.parts))
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        tones = [PAL["line"], PAL["text"], PAL["deep"], PAL["warning"], PAL["success"], PAL["muted"], "#5B6068", PAL["hot"]]
        p.setFont(head_font(9.5))
        x, at, y = 0.0, 0.0, 36
        for n, part in enumerate(self.parts):
            free = part["id"] == "free"
            tone = QColor(PAL["border"] if free else tones[n % len(tones)])
            w = self.width() * part["size"] / self.total
            p.fillRect(QRectF(x, 0, max(1.0, w - 2), 22), tone)
            x += w
            says = f"{part['name']}  {human(part['size'])}"
            wide = p.fontMetrics().horizontalAdvance(says) + 4
            if at + 16 + wide > self.width():
                at, y = 0, y + 24
            p.fillRect(QRectF(at, y + 6, 10, 10), tone)
            p.setPen(QColor(PAL["text"]))
            p.drawText(QRectF(at + 16, y, wide, 22), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, says)
            at += wide + 34
        p.end()
        if self.height() != y + 28:
            self.setFixedHeight(y + 28)


class Clean(Page):
    title, icon, about = "Clean up", "sudosoc-glyph-broom", "Where the room went, and what can go without missing it"
    words = "disk space full free storage cache packages trash snapshots large files clean delete"

    def build(self):
        c = self.card()
        self.head = QLabel("Adding it up...")
        self.head.setFont(head_font(22))
        c.add(self.head)
        self.bar = c.add(Where())
        self.kinds = self.card("What can go", "Nothing goes by itself. Each says what it is and what you would notice.")
        self.can = self.fold(self.kinds)
        self.snaps = self.card("Snapshots", "Each keeps what has changed since it was taken, so old ones hold the most.")
        self.snaps.row(button("Open Snapshots", lambda: self.app.go("Snapshots")))
        self.mine = self.card("Your own largest files", "They are only shown. What to do with them is up to you.")
        self.own = self.fold(self.mine)
        self.fresh = True

    def fold(self, card):
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        card.add(w)
        return v

    def shown(self):
        if self.fresh:
            self.fresh = False
            self.look()

    def look(self):
        system.probe(["sudosoc-clean", "--json"], self.fill, LONG)
        system.probe(["sudosoc-clean", "map", "--json"], self.draw, LONG)
        system.probe(["sudosoc-clean", "large", "--json"], self.heavy, LONG)

    @staticmethod
    def parse(o):
        try:
            return json.loads(o)
        except ValueError:
            return None

    def draw(self, c, o):
        s = self.parse(o)
        if not s:
            self.head.setText("It could not be added up")
            return
        self.head.setText(f"{human(s['free'])} free of {human(s['total'])}")
        self.bar.put(s["parts"], s["total"])

    def empty(self, v):
        while v.count():
            v.takeAt(0).widget().deleteLater()

    def line(self, v, size, name, says, *buttons):
        if v.count():
            v.addWidget(rule())
        w = QWidget()
        h = QHBoxLayout(w)
        h.setContentsMargins(0, 5, 0, 5)
        h.setSpacing(16)
        t = QLabel(size)
        t.setFont(head_font(12))
        t.setFixedWidth(80)
        h.addWidget(t)
        b = QVBoxLayout()
        b.setSpacing(0)
        n = QLabel(name)
        n.setFont(head_font(11))
        n.setTextFormat(Qt.TextFormat.PlainText)
        b.addWidget(n)
        m = muted(says, 13)
        m.setWordWrap(True)
        b.addWidget(m)
        h.addLayout(b, 1)
        for x in buttons:
            h.addWidget(x)
        v.addWidget(w)

    def fill(self, c, o):
        s = self.parse(o)
        self.empty(self.can)
        if not s:
            self.line(self.can, "-", "It could not look", "Not installed by this version. Run: sudosoc upgrade")
            return
        for k in s["kinds"]:
            self.line(self.can, human(k["size"]) if k["size"] is not None else "Some", k["name"], f"{k['about']} {k['then']}", button("Remove", lambda k=k: self.go(k)))
        if not s["kinds"]:
            self.line(self.can, "0", "Nothing worth removing", "It is tidy already.")

    def heavy(self, c, o):
        self.empty(self.own)
        for f in self.parse(o) or []:
            self.line(self.own, human(f["size"]), f["name"], f["folder"], button("Show", lambda f=f: system.probe(["dolphin", "--select", f["path"]], lambda *_: None, 86400000)))
        self.mine.setVisible(self.own.count() > 0)

    def go(self, k):
        about = k["then"] + ("\n\n" + k["list"] if k.get("list") else "")
        B = QMessageBox.StandardButton
        if QMessageBox.question(self, k["name"], f"Remove {human(k['size']) if k['size'] else 'it'}?\n\n{about}", B.Yes | B.Cancel, B.Cancel) != B.Yes:
            return
        self.runner.run(["sudosoc-clean", k["id"], "--yes"], "Removing...", "Gone.", root=k["root"], then=lambda: (self.app.say("Gone.", "ok"), self.look()))
