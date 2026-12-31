import json
from pathlib import Path

from PyQt6.QtCore import QProcess
from PyQt6.QtWidgets import QCheckBox, QFileDialog, QVBoxLayout, QWidget

import system
from parts import Keys, Page, Row, button, rule
from sudosoc_skin import head_font, muted


class Search(Page):
    title, icon, about = "Search", "preferences-desktop-search", "One search for programs, files, what is inside them, settings and tools"
    words = "find index files content baloo krunner launcher ask text inside documents"

    def build(self):
        c = self.card("Where to type", "The menu, or these keys anywhere. Programs, files, sums, security tools whether they are here or not, pages of Settings, and things to do such as lock or restart.")
        self.keys = Keys("search", self)
        c.row(self.keys, button("Try it", lambda: QProcess.startDetached("krunner", [])))
        c = self.card("Your files")
        self.how = c.add(Row("The list"))
        self.on = self.tick(c, "Keep a list of my files, so that they are found at once", "on", "off")
        self.inside = self.tick(c, "Read what is in documents too, not only their names", "inside on", "inside off")
        c.row(button("Make the list anew", lambda: self.do(["again"], "Making the list anew. It goes on by itself.")))
        c = self.card("Never look in", "Hidden folders are left out always: keys, tokens and passwords live there. So are vaults. On battery the list waits for the charger.")
        self.box = QWidget()
        self.rows = QVBoxLayout(self.box)
        self.rows.setContentsMargins(0, 0, 0, 0)
        c.add(self.box)
        c.row(button("Leave out a folder...", self.leave, icon="folder"), button("What is asked, in detail", lambda: self.app.go("kcm_plasmasearch")))

    def tick(self, card, text, yes, no):
        b = QCheckBox(text)
        b.setFont(head_font(11))
        b.clicked.connect(lambda v: self.do((yes if v else no).split(), "Changed."))
        return card.add(b)

    def do(self, args, done):
        self.runner.run(["sudosoc-search", *args], "Changing it...", done, then=lambda: (self.app.say(done, "ok"), self.shown()))

    def shown(self):
        self.keys.put()
        system.probe(["sudosoc-search", "--json"], self.fill)

    def fill(self, c, o):
        try:
            s = json.loads(o)
        except ValueError:
            self.how.set("off", "Not installed by this version. Run: sudosoc upgrade")
            return
        self.on.setChecked(s["on"])
        self.inside.setChecked(s["inside"])
        self.inside.setEnabled(s["on"])
        self.how.set("ok" if s["on"] else "off", f"{s['files']:,} files, and the list itself takes {s['size'] / 1e6:.0f} MB. It stays on this machine." if s["on"] and s["files"] else "It is being made. The first time takes a while." if s["on"] else "Off. Files are not found by the search.")
        while self.rows.count():
            self.rows.takeAt(0).widget().deleteLater()
        for f in s["left"]:
            if self.rows.count():
                self.rows.addWidget(rule())
            r = Row(f)
            r.set("ok", "Never looked into", "Look in it again", lambda f=f: self.do(["take", f.replace("~", str(Path.home()), 1)], "It is looked into again."))
            self.rows.addWidget(r)
        if not s["left"]:
            self.rows.addWidget(muted("Nothing of yours is left out besides the hidden folders."))

    def leave(self):
        f = QFileDialog.getExistingDirectory(self, "A folder to leave out", str(Path.home()))
        if f:
            self.do(["leave", f], "It is not looked into any more.")
