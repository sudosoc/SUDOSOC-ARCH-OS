import json

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QLineEdit, QScrollArea, QVBoxLayout, QWidget

import system
from parts import Page, Row, Tile, button, grid, rule

FIX = "sudosoc-fix"
# what, its picture, its name, what one would say, and other words for it
WHAT = (("network", "sudosoc-glyph-wifi-off", "No internet", "Pages do not open", "wifi cable dns router connection online"), ("sound", "sudosoc-glyph-volume-off", "No sound", "Silent, or the wrong place", "speaker audio headphones volume hdmi"),
        ("mic", "sudosoc-glyph-mic", "The microphone", "Others do not hear you", "voice call record headset"), ("camera", "sudosoc-glyph-camera", "The camera", "Black, or not found", "webcam video call"),
        ("bluetooth", "sudosoc-glyph-bluetooth", "Bluetooth", "Will not connect", "headphones pair pairing"), ("keys", "sudosoc-glyph-keyboard", "Keyboard and mouse", "No answer, wrong letters", "touchpad pointer layout arabic keys"),
        ("screen", "sudosoc-glyph-monitor", "The screen", "Wrong size, blurred, black", "display monitor resolution hz refresh graphics nvidia flicker"), ("desktop", "sudosoc-glyph-layers", "Bar, dock, desktop", "Missing or frozen", "panel menu icons frozen hang plasma crash"),
        ("programs", "sudosoc-glyph-grid", "A program", "Does not open, or closes", "application crash start launch open close"), ("update", "sudosoc-glyph-download", "Updates", "They stop, or are refused", "pacman lock signature key mirror install package"),
        ("sleep", "sudosoc-glyph-moon", "Sleep", "Will not, or stays black", "suspend wake lid resume hibernate"), ("printer", "sudosoc-glyph-print", "The printer", "Not found, nothing comes", "print paper cups scan"),
        ("slow", "sudosoc-glyph-pulse", "Everything is slow", "Programs take long", "memory ram processor heat lag hot fan"), ("space", "sudosoc-glyph-disk", "No room", "The disk is full", "storage full disk space"))
SAFE = ("pacman", "systemctl", "rfkill", "wpctl", "nmcli", "cupsenable", "timedatectl", "rm")


class Problem(Page):
    title, icon, about = "Fix a problem", "sudosoc-glyph-wrench", "Say what does not work. It finds the cause, and asks before it changes anything"
    words = "help broken not working repair troubleshoot doctor check everything " + " ".join(f"{n} {w}" for _, _, n, _, w in WHAT).lower()

    def build(self):
        c = self.card("Check everything", "Goes through all of it in about ten seconds and shows what is wrong, with a button for each repair.")
        c.row(button("Check everything", lambda: self.at("all"), True, icon="search"), button("Write a report for whoever helps me", self.ask, icon="text"))
        self.found = self.card(" ")
        self.sub = self.found.title
        self.box = QWidget()
        self.rows = QVBoxLayout(self.box)
        self.rows.setContentsMargins(0, 0, 0, 0)
        self.found.add(self.box)
        self.every, self.right = button("Repair all of them", self.all_, True), button("", self.fold)
        self.found.row(self.every, self.right, button("Look again", lambda: self.at(self.now)), button("Close", self.found.hide))
        self.found.hide()
        c = self.card("Or say what does not work")
        self.find = QLineEdit()
        self.find.setPlaceholderText("In your own words: headphones, black screen, pacman lock...")
        self.find.setClearButtonEnabled(True)
        self.find.textChanged.connect(self.sift)
        c.add(self.find)
        self.tiles = {k: Tile(i, n, w, lambda k=k: self.at(k)) for k, i, n, w, _ in WHAT}
        self.place = QWidget()
        QVBoxLayout(self.place).setContentsMargins(0, 0, 0, 0)
        c.add(self.place)
        self.now, self.open, self.steps, self.holder = "", False, [], None
        self.sift("")

    def sift(self, t):
        """Those that match, closed up."""
        said = [w for w in t.lower().split() if len(w) > 1]
        fits = {k: sum(any(x.startswith(w) or w.startswith(x) and len(x) > 2 for x in f"{n} {a} {b}".lower().replace(",", " ").split()) for w in said) for k, _, n, a, b in WHAT}
        best = max(fits.values(), default=0)
        show = [k for k, *_ in WHAT if not said or best and fits[k] == best]
        for w in self.tiles.values():
            w.setParent(None)
        if self.holder:
            self.holder.deleteLater()
        self.holder = QWidget()
        g = grid([self.tiles[k] for k in show] or [Row("Nothing by that name. Check everything looks at all of it.")], 3)
        g.setContentsMargins(0, 0, 0, 0)
        self.holder.setLayout(g)
        self.place.layout().addWidget(self.holder)
        for k in show:
            self.tiles[k].show()

    def clear(self):
        while self.rows.count():
            self.rows.takeAt(0).widget().deleteLater()

    def at(self, k):
        if k != "all" and k not in self.tiles:
            return
        self.now, self.open = k, k != "all"
        self.sub.setText("Everything" if k == "all" else next(n for x, _, n, _, _ in WHAT if x == k))
        self.found.show()
        self.clear()
        for b in (self.every, self.right):
            b.hide()
        r = Row("Looking, step by step")
        r.set("off", "Sound, network, screens, disks, services, programs and more." if k == "all" else "One moment.")
        self.rows.addWidget(r)
        system.probe([FIX, k, "--json"], lambda c, o: self.fill(k, o), 120000)

    def fill(self, k, o):
        if k != self.now:
            return
        try:
            self.steps = json.loads(o)
        except ValueError:
            self.clear()
            r = Row("It could not look")
            r.set("off", "Not installed by this version. Run: sudosoc upgrade" if not o else o.splitlines()[-1])
            self.rows.addWidget(r)
            return
        self.draw()
        QTimer.singleShot(60, self.see)

    def draw(self):
        self.clear()
        good, rest = [s for s in self.steps if s["tone"] == "ok"], [s for s in self.steps if s["tone"] != "ok"]
        if self.now == "all":
            n = len(rest)
            self.sub.setText(f"{n} {'thing needs' if n == 1 else 'things need'} a look" if n else "Nothing is wrong that can be seen from here")
        rows = self.steps if self.now != "all" else rest + (good if self.open else [])
        if not rows:
            r = Row("All of it is as it should be")
            r.set("ok", f"{len(good)} checks went well. If something still does not work, choose it below: some things only you can see.")
            self.rows.addWidget(r)
        for n, s in enumerate(rows):
            if n:
                self.rows.addWidget(rule())
            r = Row(s["name"])
            act = (lambda s=s: self.app.go(s["open"])) if s.get("open") else (lambda s=s: self.repair([s])) if s.get("cmd") else None
            r.set(s["tone"], s["says"], s.get("label") if act else None, act)
            self.rows.addWidget(r)
        self.every.setVisible(len(self.mend()) > 1)
        self.every.setText(f"Repair these {len(self.mend())}")
        self.right.setVisible(self.now == "all" and bool(good))
        self.right.setText("Hide what is right" if self.open else f"Show the {len(good)} that are right")

    def mend(self):
        """The repairs that lose nothing."""
        return [s for s in self.steps if s["tone"] in ("bad", "warn") and s.get("cmd") and s["cmd"][0] in SAFE]

    def fold(self):
        self.open = not self.open
        self.draw()

    def see(self):
        """The answer comes to where the eyes are."""
        a = self.parentWidget()
        while a and not isinstance(a, QScrollArea):
            a = a.parentWidget()
        if a:
            a.verticalScrollBar().setValue(max(0, self.found.y() - 10))

    def all_(self):
        self.repair(self.mend())

    def repair(self, steps):
        k, s = self.now, steps[0]

        def next_():
            if steps[1:]:
                self.repair(steps[1:])
                return
            self.app.say("Done. Looking again...", "ok")
            self.at(k)
        self.runner.run(s["cmd"], s["label"] + "...", "Done.", root=s["root"], then=next_)

    def ask(self):
        self.app.details(True)
        self.runner.run(["sudosoc-doctor"], "Writing down everything that could matter...", "It is under Details, with the name of the file. Send that file to whoever helps you.")
