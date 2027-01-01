import json

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import QCheckBox, QHBoxLayout, QLabel, QMessageBox, QVBoxLayout, QWidget

import system
from parts import Page, button, rule
from sudosoc_skin import PAL, head_font, muted

LONG = 600000           # a full disk takes a while to add up


def human(n):
    return f"{n / 1e9:.1f} GB" if n < 1e11 and n >= 1e9 else f"{n / 1e9:.0f} GB" if n >= 1e9 else f"{n / 1e6:.0f} MB"


# What nobody misses: chosen from the start.
EASY = {"packages", "crashes", "journal", "thumbnails", "build", "flatpak"}


class Where(QWidget):
    """The disk as a ring, and its parts beside it, each with its room and a bar
    against the largest. The pointer on one lights it in both."""

    def __init__(self):
        super().__init__()
        self.parts, self.total, self.used, self.near, self.spots = [], 1, 0, -1, []
        self.setMinimumHeight(230)
        self.setMouseTracking(True)

    def put(self, parts, total):
        self.parts, self.total = [p for p in parts if p["size"] > total * .002], total
        self.used = sum(p["size"] for p in self.parts if p["id"] != "free")
        self.setAccessibleName(", ".join(f"{p['name']} {human(p['size'])}" for p in self.parts))
        self.setFixedHeight(max(230, 26 * len(self.parts) + 20))
        self.update()

    def mouseMoveEvent(self, e):
        n = next((i for i, q in enumerate(self.spots) if q.contains(e.position())), -1)
        if n != self.near:
            self.near = n
            self.update()

    def leaveEvent(self, _):
        self.near = -1
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        tones = [PAL["line"], PAL["text"], PAL["deep"], PAL["warning"], PAL["success"], PAL["muted"], "#5B6068", PAL["hot"]]
        R = 200
        box = QRectF(12, (self.height() - R) / 2 + 12, R - 24, R - 24)
        p.setPen(QPen(QColor(PAL["surface2"]), 22, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap))
        p.drawEllipse(box)
        at, big = 90.0, max((q["size"] for q in self.parts), default=1)
        for n, q in enumerate(self.parts):
            deg = 360 * q["size"] / self.total
            if q["id"] != "free":
                p.setPen(QPen(QColor(tones[n % len(tones)]), 28 if n == self.near else 22, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap))
                p.drawArc(box, int(at * 16), -int(max(.6, deg - 1) * 16))
            at -= deg
        q = self.parts[self.near] if 0 <= self.near < len(self.parts) else None
        p.setPen(QColor(PAL["text"]))
        p.setFont(head_font(21))
        p.drawText(box.adjusted(0, -12, 0, -12), Qt.AlignmentFlag.AlignCenter, (human(q["size"]) if q else f"{100 * self.used / self.total:.0f} %") if self.parts else "...")
        p.setPen(QColor(PAL["muted"]))
        p.setFont(head_font(9.5))
        p.drawText(box.adjusted(26, 24, -26, 24), Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, q["name"] if q else "used" if self.parts else "adding it up")
        self.spots = []
        x, y, w = R + 40, (self.height() - 26 * len(self.parts)) / 2, self.width() - R - 46
        for n, q in enumerate(self.parts):
            tone = QColor(PAL["surface2"] if q["id"] == "free" else tones[n % len(tones)])
            spot = QRectF(x - 8, y, w + 8, 26)
            self.spots.append(spot)
            if n == self.near:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(PAL["surface2"]))
                p.drawRoundedRect(spot, 8, 8)
            p.setPen(QPen(QColor(PAL["border"]), 1))
            p.setBrush(tone)
            p.drawRoundedRect(QRectF(x, y + 8, 10, 10), 3, 3)
            p.setFont(head_font(10.5))
            p.setPen(QColor(PAL["text"]))
            p.drawText(QRectF(x + 20, y, 250, 26), Qt.AlignmentFlag.AlignVCenter, q["name"])
            p.drawText(QRectF(x + w - 84, y, 80, 26), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight, human(q["size"]))
            room = w - 250 - 110
            if room > 60:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(PAL["surface2"]))
                p.drawRoundedRect(QRectF(x + 262, y + 10, room, 6), 3, 3)
                p.setBrush(tone if q["id"] != "free" else QColor(PAL["muted"]))
                p.drawRoundedRect(QRectF(x + 262, y + 10, max(4, room * q["size"] / big), 6), 3, 3)
            y += 26
        p.end()


class Clean(Page):
    title, icon, about = "Clean up", "sudosoc-glyph-broom", "Where the room went, and what can go without missing it"
    words = "disk space full free storage cache packages trash snapshots large files clean delete"

    def build(self):
        c = self.card()
        self.head = QLabel("Adding it up...")
        self.head.setFont(head_font(21))
        c.add(self.head)
        self.bar = c.add(Where())
        self.kinds = self.card("What can go", "Nothing goes by itself, and nothing of yours is among it. What nobody misses is chosen already; the rest says what you would notice.")
        self.can = self.fold(self.kinds)
        self.sum = QLabel("")
        self.sum.setFont(head_font(13))
        self.do = button("Clean", self.go, True, icon="broom")
        h = QHBoxLayout()
        h.addWidget(self.sum, 1)
        h.addWidget(button("Choose all", lambda: self.pick(True)))
        h.addWidget(button("Choose none", lambda: self.pick(False)))
        h.addWidget(self.do)
        self.kinds.v.addLayout(h)
        self.ticks, self.before = {}, None
        self.snaps = self.card("Snapshots", "Each keeps what has changed since it was taken, so old ones hold the most.")
        self.snaps.row(button("Open Snapshots", lambda: self.app.go("Snapshots")))
        self.mine = self.card("Your own largest files", "They are only shown. What to do with them is up to you.")
        self.own = self.fold(self.mine)
        self.fresh, self.free = True, 0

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
        else:
            self.kinds.setEnabled(True)         # one that was cut off half-way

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
        self.free = s["free"]
        self.bar.put(s["parts"], s["total"])

    def empty(self, v):
        while v.count():
            v.takeAt(0).widget().deleteLater()

    def line(self, v, size, name, says, *buttons, tick=None):
        if v.count():
            v.addWidget(rule())
        w = QWidget()
        h = QHBoxLayout(w)
        h.setContentsMargins(0, 7, 0, 7)
        h.setSpacing(14)
        if tick:
            h.addWidget(tick)
        b = QVBoxLayout()
        b.setSpacing(1)
        n = QLabel(name)
        n.setFont(head_font(11))
        n.setTextFormat(Qt.TextFormat.PlainText)
        b.addWidget(n)
        m = muted(says, 12)
        m.setWordWrap(True)
        b.addWidget(m)
        h.addLayout(b, 1)
        t = QLabel(size)
        t.setFont(head_font(13))
        t.setMinimumWidth(84)
        t.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        h.addWidget(t)
        for x in buttons:
            h.addWidget(x)
        v.addWidget(w)

    def fill(self, c, o):
        s, was = self.parse(o), {k: b.isChecked() for k, (b, _) in self.ticks.items()}
        self.empty(self.can)
        self.ticks = {}
        self.kinds.setEnabled(True)
        if not s:
            self.line(self.can, "-", "It could not look", "Not installed by this version. Run: sudosoc upgrade")
            return
        for k in s["kinds"]:
            t = QCheckBox()
            t.setAccessibleName(k["name"])
            t.setChecked(was.get(k["id"], k["id"] in EASY))
            t.toggled.connect(self.add)
            self.ticks[k["id"]] = (t, k)
            self.line(self.can, human(k["size"]) if k["size"] is not None else "Some", k["name"], f"{k['about']} {k['then']}", tick=t)
        if not s["kinds"]:
            self.line(self.can, "", "Nothing worth removing", "It is tidy already.")
        self.add()
        if self.before is not None:
            n, self.before = s["free"] - self.before, None
            self.app.say(f"{human(n)} more room than before." if n > 1e6 else "Gone.", "ok")

    def chosen(self):
        return [k for t, k in self.ticks.values() if t.isChecked()]

    def pick(self, on):
        for t, _ in self.ticks.values():
            t.setChecked(on)

    def add(self, *_):
        l = self.chosen()
        n = sum(k["size"] or 0 for k in l)
        self.sum.setText(f"{human(n)} chosen" if n else "Nothing is chosen" if not l else "Chosen")
        self.do.setEnabled(bool(l))
        self.do.setText(f"Clean {human(n)}" if n else "Clean")

    def heavy(self, c, o):
        self.empty(self.own)
        for f in self.parse(o) or []:
            self.line(self.own, human(f["size"]), f["name"], f["folder"], button("Show", lambda f=f: system.probe(["dolphin", "--select", f["path"]], lambda *_: None, 86400000)))
        self.mine.setVisible(self.own.count() > 0)

    def go(self):
        l = self.chosen()
        if not l:
            return
        B = QMessageBox.StandardButton
        says = "\n".join(f"{k['name']}: {k['then']}" for k in l) + "".join(f"\n\n{k['name']}: {k['list']}" for k in l if k.get("list"))
        if QMessageBox.question(self, "Clean up", f"Remove {human(sum(k['size'] or 0 for k in l))}?\n\n{says}", B.Yes | B.Cancel, B.Cancel) != B.Yes:
            return
        self.before = self.free
        self.kinds.setEnabled(False)
        self.step(l)

    def step(self, l):
        """One after the other, so that each says what it did."""
        if not l:
            self.app.say("Adding it up again...")
            self.look()
            return
        k = l[0]
        # What goes without the password says so itself: see sudosoc-easy.
        if not self.runner.run(["sudosoc-clean", k["id"], "--yes"], f"Removing: {k['name'].lower()}...", "Gone.", root=k["root"] and k["id"] not in EASY, then=lambda: self.step(l[1:])):
            self.kinds.setEnabled(True)
