import json

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QScrollArea, QVBoxLayout, QWidget

import system
from parts import Page, Row, Tile, button, grid, rule

FIX = "sudosoc-fix"
WHAT = (("sound", "sudosoc-glyph-volume-off", "No sound", "Silent, or out of the wrong place"), ("network", "sudosoc-glyph-wifi-off", "No internet", "Pages do not open, Wi-Fi does not connect"),
        ("bluetooth", "sudosoc-glyph-bluetooth", "Bluetooth", "Not found, or will not connect"), ("screen", "sudosoc-glyph-monitor", "The screen", "Wrong size, blurred, black"),
        ("printer", "sudosoc-glyph-print", "The printer", "Not found, or nothing comes out"), ("slow", "sudosoc-glyph-pulse", "Everything is slow", "Programs take long to answer"),
        ("space", "sudosoc-glyph-disk", "No room", "The disk is full"))


class Problem(Page):
    title, icon, about = "Fix a problem", "sudosoc-glyph-wrench", "Say what does not work. It finds the cause, and asks before it changes anything"
    words = "help broken not working sound internet wifi printer screen black slow full repair troubleshoot doctor"

    def build(self):
        c = self.card("What does not work?")
        c.add(self.wrap(grid([Tile(i, n, w, lambda k=k: self.at(k)) for k, i, n, w in WHAT], 2)))
        self.found = self.card(" ")
        self.box = QWidget()
        self.rows = QVBoxLayout(self.box)
        self.rows.setContentsMargins(0, 0, 0, 0)
        self.found.add(self.box)
        self.found.row(button("Look again", lambda: self.at(self.now), True), button("It still does not work", self.ask))
        self.found.hide()
        self.now = ""

    def wrap(self, layout):
        w = QWidget()
        layout.setContentsMargins(0, 0, 0, 0)
        w.setLayout(layout)
        return w

    def clear(self):
        while self.rows.count():
            self.rows.takeAt(0).widget().deleteLater()

    def at(self, k):
        self.now = k
        self.found.title.setText(next(n for x, _, n, _ in WHAT if x == k))
        self.found.show()
        self.clear()
        self.rows.addWidget(Row("Looking, step by step"))
        system.probe([FIX, k, "--json"], lambda c, o: self.fill(k, o), 60000)

    def fill(self, k, o):
        if k != self.now:
            return
        self.clear()
        try:
            steps = json.loads(o)
        except ValueError:
            r = Row("It could not look")
            r.set("off", "Not installed by this version. Run: sudosoc upgrade" if not o else o.splitlines()[-1])
            self.rows.addWidget(r)
            return
        for n, s in enumerate(steps):
            if n:
                self.rows.addWidget(rule())
            r = Row(s["name"])
            act = (lambda s=s: self.app.go(s["open"])) if s.get("open") else (lambda s=s: self.repair(s)) if s.get("cmd") else None
            r.set(s["tone"], s["says"], s.get("label") if act else None, act)
            self.rows.addWidget(r)
        QTimer.singleShot(60, self.see)

    def see(self):
        """The answer comes to where the eyes are."""
        a = self.parentWidget()
        while a and not isinstance(a, QScrollArea):
            a = a.parentWidget()
        if a:
            a.verticalScrollBar().setValue(self.found.y() + 4)

    def repair(self, s):
        k = self.now

        def look():
            self.app.say("Done. Looking again...", "ok")
            self.at(k)
        self.runner.run(s["cmd"], s["label"] + "...", "Done.", root=s["root"], then=look)

    def ask(self):
        self.app.details(True)
        self.runner.run(["sudosoc-doctor"], "Writing down everything that could matter...", "It is under Details, with the name of the file. Send that file to whoever helps you.")
