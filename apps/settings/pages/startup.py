import json

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QPainter
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

import system
from parts import Page, button, rule
from sudosoc_skin import PAL, head_font, muted

PARTS = (("firmware", "Firmware"), ("loader", "Boot menu"), ("kernel", "Kernel"), ("initrd", "Disk"), ("userspace", "System"))


class Bar(QWidget):
    """The whole start as one bar, each part as long as it took."""

    def __init__(self):
        super().__init__()
        self.setFixedHeight(58)
        self.parts = []

    def put(self, parts):
        self.parts = [(n, parts[k]) for k, n in PARTS if parts.get(k)]
        self.setAccessibleName(", ".join(f"{n} {s:.1f} seconds" for n, s in self.parts))
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        total = sum(s for _, s in self.parts) or 1
        tones = dict(zip((n for _, n in PARTS), (PAL["muted"], "#5B6068", PAL["deep"], PAL["text"], PAL["line"])))
        p.setFont(head_font(9.5))
        x = at = 0.0
        for n, s in self.parts:
            w = self.width() * s / total
            p.fillRect(QRectF(x, 0, max(1.0, w - 3), 16), QColor(tones[n]))
            x += w
            # The names stand in a row of their own, each with its colour.
            says = f"{n} {s:.1f} s"
            p.fillRect(QRectF(at, 31, 10, 10), QColor(tones[n]))
            p.setPen(QColor(PAL["text"]))
            wide = p.fontMetrics().horizontalAdvance(says) + 4
            p.drawText(QRectF(at + 16, 24, wide, 24), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, says)
            at += wide + 36
        p.end()


class Startup(Page):
    title, icon, about = "Start-up", "preferences-system-time", "How long starting takes, and what can wait"
    words = "slow boot fast speed services systemd analyze time later delay disable"

    def build(self):
        c = self.card()
        self.total = QLabel("Measuring...")
        self.total.setFont(head_font(24))
        c.add(self.total)
        self.bar = c.add(Bar())
        self.note = c.add(muted(""))
        self.note.setWordWrap(True)
        self.list = self.card("What takes the time", "Many run side by side, so these do not add up. What has a button can safely wait a minute, or stay off.")
        self.box = QWidget()
        self.rows = QVBoxLayout(self.box)
        self.rows.setContentsMargins(0, 0, 0, 0)
        self.list.add(self.box)

    def shown(self):
        system.probe(["sudosoc-startup", "--json"], self.fill)

    def fill(self, code, o):
        while self.rows.count():
            self.rows.takeAt(0).widget().deleteLater()
        try:
            s = json.loads(o)
        except ValueError:
            s = None
        if code or not s or not s["total"]:
            self.total.setText("Not known yet")
            self.note.setText("Not installed:  sudosoc upgrade hardware" if code == -1 else "The system is still starting, or does not say. Try again in a minute.")
            self.list.setVisible(bool(s and s["rows"]))
            if not s:
                return
        else:
            self.total.setText(f"{s['total']:.0f} seconds")
            self.bar.put(s["parts"])
            fw = s["parts"].get("firmware", 0)
            self.note.setText(f"{fw:.0f} seconds of it pass before any of this software runs. The firmware setup may have a Fast Boot option." if fw > 12 else "From the power button to the login screen.")
        for r in s["rows"]:
            if r["s"] < .3 and not r["now"]:
                continue
            if self.rows.count():
                self.rows.addWidget(rule())
            self.rows.addWidget(self.row(r))
        self.list.setVisible(self.rows.count() > 0)

    def row(self, r):
        w = QWidget()
        h = QHBoxLayout(w)
        h.setContentsMargins(0, 4, 0, 4)
        h.setSpacing(14)
        t = QLabel("-" if r["now"] else f"{r['s']:.1f} s")
        t.setFont(head_font(12))
        t.setFixedWidth(64)
        h.addWidget(t)
        v = QVBoxLayout()
        v.setSpacing(0)
        n = QLabel(r["name"].removesuffix(".service"))
        n.setFont(head_font(11))
        v.addWidget(n)
        says = {"later": "Starts a minute after the desktop. ", "stop": "Does not start by itself. "}.get(r["now"], "") + (r["what"] or "A service of a program you installed")
        if r["holds"] and not r["now"]:
            says += ". The login screen waited for it"
        if r["can"] and not r["now"]:
            says += f". If it waits: {r['lost'][:1].lower()}{r['lost'][1:]}"
        m = muted(says + ".", 13)
        m.setWordWrap(True)
        v.addWidget(m)
        h.addLayout(v, 1)
        if r["now"]:
            h.addWidget(button("As it was", lambda: self.do("back", r["name"])))
        elif r["can"]:
            h.addWidget(button("Later", lambda: self.do("later", r["name"])))
            if r["stop"]:
                h.addWidget(button("Stop", lambda: self.do("stop", r["name"])))
        return w

    def do(self, what, name):
        self.runner.run(["sudosoc-startup", what, name], "Changing it...", {"later": "It will start a minute after the desktop, from the next start on.", "stop": "It will not start by itself any more.", "back": "It starts as it did before."}[what], root=True)
