import re
from datetime import datetime

from PyQt6.QtWidgets import QHBoxLayout, QInputDialog, QLabel, QMessageBox, QVBoxLayout, QWidget

import system
from parts import Page, Row, button, rule
from sudosoc_skin import head_font, muted


class Snapshots(Page):
    title, icon, about = "Snapshots", "sudosoc-snapshot", "A way back, taken before every update. Your own files are never touched"
    words = "backup restore rollback timeshift undo recovery"

    def build(self):
        c = self.card()
        self.state = c.add(Row("Automatic snapshots"))
        self.on = button("Turn on", lambda: self.runner.run(["sudosoc-snapshot", "setup"], "Setting up. The first one can take several minutes...", "On. One is taken before every update.", root=True), True)
        self.now = button("Take one now", self.take)
        self.see = button("Show the list", self.fetch)
        self.off = button("Turn off", lambda: self.runner.run(["sudosoc-snapshot", "off"], "Turning off...", "Off. The ones you have stay.", root=True))
        c.row(self.on, self.now, self.see, self.off)
        self.box = self.card("Go back to")
        self.rows = QWidget()
        self.rv = QVBoxLayout(self.rows)
        self.rv.setContentsMargins(0, 0, 0, 0)
        self.box.add(self.rows)
        self.box.hide()
        c = self.card("If the system does not start")
        self.how = muted("")
        self.how.setWordWrap(True)
        c.add(self.how)

    def shown(self):
        def got(code, o):
            kv = dict(re.findall(r"^(\w+)=(.*)$", o, re.M))
            m, on = kv.get("mode", ""), bool(kv.get("mode"))
            for b in (self.now, self.see, self.off):
                b.setVisible(on)
            self.on.setVisible(not on)
            self.on.setEnabled(code == 0 and kv.get("installed") == "yes")
            if on:
                self.state.set("ok", "On. " + ("They are instant and take no room until files change (btrfs)." if m == "btrfs" else "They are copies: the first is as big as the system, later ones hold only what changed."))
            elif kv.get("reason") == "space":
                self.state.set("bad", f"There is no room: a copy needs {kv.get('need_gb')} GB and {kv.get('free_gb')} GB are free.")
            elif kv.get("reason") == "failed":
                self.state.set("bad", "The first one failed, so nothing was turned on. Details has the reason if you try again.")
            else:
                self.state.set("warn", "Off. If an update breaks something there is no way back." if kv.get("installed") == "yes" else "Not installed:  sudosoc upgrade recovery")
            self.how.setText("Choose the snapshots entry in the boot menu and start one. Then open this page and go back to it for good." if m == "btrfs" else
                             "At the login screen press Ctrl+Alt+F3, log in, and run:  sudosoc snapshot   to see the list, then:  sudosoc snapshot restore NAME.\n"
                             "If it does not get that far, start from an Arch USB stick, install timeshift there, and run:  timeshift --restore")
        system.probe(["sudosoc-snapshot", "status"], got)

    def take(self):
        note, ok = QInputDialog.getText(self, "Take a snapshot", "What is it for? Left empty, it is taken without the password.")
        if ok:
            self.runner.run(["sudosoc-snapshot", "create", note] if note.strip() else ["snapshot"], "Taking a snapshot...", "Taken.", root=True if note.strip() else "easy", then=self.fetch)

    def fetch(self):
        self.runner.run(["snapshots"], "Reading the list...", "", root="easy", then=self.fill)

    def fill(self):
        self.app._finished(0, "Ready")
        while self.rv.count():
            self.rv.takeAt(0).widget().deleteLater()
        found = re.findall(r"^(\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d)\t(.*)$", self.runner.text, re.M)
        for name, note in reversed(found):
            w = QWidget()
            h = QHBoxLayout(w)
            h.setContentsMargins(0, 4, 0, 4)
            v = QVBoxLayout()
            v.setSpacing(0)
            t = QLabel(f"{datetime.strptime(name, '%Y-%m-%d_%H-%M-%S'):%A %d %B, %H:%M}")
            t.setFont(head_font(11))
            v.addWidget(t)
            v.addWidget(muted(note.strip() or "No note", 13))
            h.addLayout(v, 1)
            h.addWidget(button("Delete", lambda n=name, x=t.text(): self.sure(n, x, False)))
            h.addWidget(button("Go back", lambda n=name, x=t.text(): self.sure(n, x, True)))
            if self.rv.count():
                self.rv.addWidget(rule())
            self.rv.addWidget(w)
        if not found:
            self.rv.addWidget(muted("None yet."))
        self.box.show()

    def sure(self, name, when, back):
        q = (f"Put the system back to {when}?\n\nPrograms and system settings return to how they were. Your home folder stays as it is now. The computer has to restart afterwards."
             if back else f"Delete the snapshot of {when}? This cannot be undone.")
        if QMessageBox.question(self, "Go back" if back else "Delete", q) == QMessageBox.StandardButton.Yes:
            if back:
                self.runner.run(["sudosoc-snapshot", "restore", name], "Going back. Do not switch off...", "Done. Restart now to be back in it.", root=True)
            else:
                self.runner.run(["sudosoc-snapshot", "delete", name], "Deleting...", "Deleted.", root=True, then=self.fetch)
