import json
from datetime import date, datetime, timedelta

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFontDatabase
from PyQt6.QtWidgets import QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMessageBox, QPlainTextEdit, QVBoxLayout, QWidget

import system
from parts import Page, button, rule
from sudosoc_skin import PAL, head_font, muted

KINDS = (("", "Everything"), ("programs", "Programs"), ("settings", "Settings files"))
FEW = 25


def day(t):
    d = datetime.fromtimestamp(t).date()
    return "Today" if d == date.today() else "Yesterday" if d == date.today() - timedelta(days=1) else f"{d:%A %d %B %Y}"


class Changes(Page):
    title, icon, about = "What changed", "view-history", "Everything that came, went or was altered on this system, and the way back"
    words = "history log undo audit who when package etc configuration revert timeline"

    def build(self):
        c = self.card()
        self.kind, self.all, self.many = "", [], FEW
        self.tabs = {k: button(n, lambda k=k: self.pick(k)) for k, n in KINDS}
        for b in self.tabs.values():
            b.setCheckable(True)
        self.find = QLineEdit()
        self.find.setPlaceholderText("Find a program, a file or a person")
        self.find.setMinimumWidth(280)
        self.find.setClearButtonEnabled(True)
        self.find.textChanged.connect(self.draw)
        c.row(*self.tabs.values(), self.find, button("Look now", lambda: self.runner.run(["sudosoc-history", "look"], "Looking for changed files...", "Looked. What was found is in the list.", root=True)))
        c.add(muted("Settings files are looked at every hour and after every installation. Files with passwords or keys are never copied here.", 13)).setWordWrap(True)
        self.card_ = self.card()
        self.box = QWidget()
        self.rows = QVBoxLayout(self.box)
        self.rows.setContentsMargins(0, 0, 0, 0)
        self.card_.add(self.box)
        self.more = button("Show older ones", self.older)
        self.card_.row(self.more)
        self.pick("")

    def shown(self):
        def got(code, o):
            try:
                self.all = json.loads(o)
            except ValueError:
                self.all = []
            self.missing = code == -1
            self.draw()
        system.probe(["sudosoc-history", "--json", "400"], got)

    def pick(self, k):
        self.kind, self.many = k, FEW
        for n, b in self.tabs.items():
            b.setChecked(n == k)
        self.draw()

    def older(self):
        self.many += 50
        self.draw()

    def draw(self):
        while self.rows.count():
            self.rows.takeAt(0).widget().deleteLater()
        words = self.find.text().lower().split()
        l = [e for e in self.all if (not self.kind or e["kind"] == self.kind) and all(w in f"{e['what']} {e['who']} {e.get('why', '')} {e.get('did', '')} {e.get('files', '')}".lower() for w in words)]
        last = None
        for e in l[:self.many]:
            d = day(e["t"])
            if d != last:
                t = QLabel(d)
                t.setFont(head_font(12.5))
                t.setStyleSheet(f"color:{PAL['text']}; padding-top:{10 if last else 0}px;")
                self.rows.addWidget(t)
                last = d
            else:
                self.rows.addWidget(rule())
            self.rows.addWidget(self.row(e))
        if not l:
            self.rows.addWidget(muted("Not installed:  sudosoc upgrade hardware" if getattr(self, "missing", False) else "Nothing like that." if self.all else "Nothing is written down yet."))
        self.more.setVisible(len(l) > self.many)

    def row(self, e):
        w = QWidget()
        h = QHBoxLayout(w)
        h.setContentsMargins(0, 4, 0, 4)
        h.setSpacing(14)
        t = QLabel(f"{datetime.fromtimestamp(e['t']):%H:%M}")
        t.setFont(head_font(11))
        t.setFixedWidth(52)
        h.addWidget(t)
        v = QVBoxLayout()
        v.setSpacing(0)
        n = QLabel(e["what"])
        n.setFont(head_font(11))
        n.setWordWrap(True)
        v.addWidget(n)
        who = f"By {e['who']}" if e["who"] else "Not known who: it was found changed" if e["kind"] == "settings" else "From before this list was kept"
        s = muted(who + (f". {e['why']}" if e.get("why") not in (None, "", "Found changed") else "") + ".", 13)
        s.setWordWrap(True)
        v.addWidget(s)
        h.addLayout(v, 1)
        h.addWidget(button("Details", lambda: self.look(e)))
        if e["undo"] == "snapshot":
            h.addWidget(button("Snapshots", lambda: self.app.go("Snapshots")))
        else:
            h.addWidget(button("Put back", lambda: self.back(e)))
        return w

    def look(self, e):
        d = QDialog(self)
        d.setWindowTitle(e["what"])
        d.resize(820, 560)
        v = QVBoxLayout(d)
        v.setContentsMargins(18, 16, 18, 14)
        t = QPlainTextEdit("Reading...")
        t.setReadOnly(True)
        t.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        v.addWidget(t)
        b = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        b.rejected.connect(d.reject)
        v.addWidget(b)
        system.probe(["sudosoc-history", "show", e["id"]], lambda c, o: t.setPlainText(o or "It could not be read."))
        d.open()

    def back(self, e):
        note = "\n\nThis is written down as well, so it can be undone in turn."
        if e["kind"] == "programs":
            come, go = [x[1] for x in e["did"] if x[0] == "installed"], [x[1] for x in e["did"] if x[0] == "removed"]
            q = "\n\n".join(x for x in (f"Remove: {', '.join(come)}" if come else "", f"Install again: {', '.join(go)}" if go else "") if x)
        elif len(e["files"]) > 1:
            return self.which(e)
        else:
            w, f = e["files"][0]
            q = {"A": "Remove", "D": "Bring back"}.get(w, "Put back") + f"  /etc/{f}"
        if QMessageBox.question(self, "Put back", q + note) == QMessageBox.StandardButton.Yes:
            self.undo(e, [])

    def which(self, e):
        """Several files that were found together need not belong together."""
        d = QDialog(self)
        d.setWindowTitle("Put back")
        d.resize(620, 460)
        v = QVBoxLayout(d)
        v.setContentsMargins(18, 16, 18, 14)
        v.setSpacing(10)
        t = muted("These were found changed at the same time. Tick the ones to put back.")
        t.setWordWrap(True)
        v.addWidget(t)
        l = QListWidget()
        for w, f in e["files"]:
            it = QListWidgetItem({"A": "Remove", "D": "Bring back"}.get(w, "Put back") + f"  /etc/{f}")
            it.setData(Qt.ItemDataRole.UserRole, f)
            it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            it.setCheckState(Qt.CheckState.Unchecked)
            l.addItem(it)
        v.addWidget(l)
        b = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        go = b.addButton("Put back", QDialogButtonBox.ButtonRole.AcceptRole)
        go.setEnabled(False)

        def ticked():
            return [l.item(i).data(Qt.ItemDataRole.UserRole) for i in range(l.count()) if l.item(i).checkState() == Qt.CheckState.Checked]
        l.itemChanged.connect(lambda _: go.setEnabled(bool(ticked())))
        b.accepted.connect(d.accept)
        b.rejected.connect(d.reject)
        v.addWidget(b)
        d.accepted.connect(lambda: self.undo(e, ticked()))
        d.open()

    def undo(self, e, files):
        self.runner.run(["sudosoc-history", "undo", e["id"], *files], "Putting it back...", "Put back.", root=True)
