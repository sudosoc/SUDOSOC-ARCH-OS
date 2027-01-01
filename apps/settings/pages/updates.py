import json

from PyQt6.QtWidgets import QCheckBox, QDialog, QDialogButtonBox, QLabel, QMessageBox, QVBoxLayout, QWidget

import system
from parts import Page, Row, Tile, button, grid, table
from sudosoc_skin import PAL, head_font, muted


class Updates(Page):
    title, icon, about = "Updates", "system-software-update", "Arch, Flathub, the AUR and SUDOSOC, in one go"
    words = "update upgrade pacman packages mirrors orphan clean cache"

    def build(self):
        self.box = c = self.card()
        self.state = c.add(Row("Packages"))
        self.others = c.add(Row("Flathub and the AUR"))
        self.own = c.add(Row("SUDOSOC"))
        self.back = c.add(Row("A way back"))
        self.list = None
        self.go = button("Update everything", self.update_all, True)
        c.row(self.go, button("Check again", self.shown), button("Is the system whole?", lambda: self.app.terminal("sudosoc update --check")))
        self.news = self.card("Read this before updating", "Arch announces here when an update needs something from you.")
        self.items = QWidget()
        self.nv = QVBoxLayout(self.items)
        self.nv.setContentsMargins(0, 0, 0, 0)
        self.nv.setSpacing(12)
        self.news.add(self.items)
        self.read = QCheckBox("I have read it")
        self.read.toggled.connect(self.ready)
        self.news.add(self.read)
        self.news.hide()
        self.plan = {}
        c = self.card("Housekeeping")
        run = self.runner.run
        c.v.addLayout(grid([Tile("network-server", "Find fast mirrors", "Speeds up downloads", lambda: run(["reflector", "--latest", "40", "--sort", "rate", "--number", "20", "--protocol", "https", "--save", "/etc/pacman.d/mirrorlist"], "Timing the download servers...", "The fastest twenty are in use.", root=True)),
                            Tile("user-trash", "Clear old downloads", "Keeps the last two versions", lambda: run(["clean", "packages"], "Clearing old packages...", "Old packages are gone.", root="easy")),
                            Tile("package-new", "Unneeded packages", "Shows them before removing", self.orphans)], 3))

    def ready(self, *_):
        p = self.plan
        self.go.setEnabled(bool(p.get("packages") or p.get("flatpaks") or p.get("aur") or (p.get("sudosoc") or {}).get("state") in ("waiting", "missing")) and not p.get("locked") and p.get("free_gb", 0) >= 3 and (self.news.isHidden() or self.read.isChecked()))

    def shown(self):
        self.state.set("off", "Checking...")
        self.back.set("off", "Checking...")
        self.others.set("off", "Checking...")
        self.own.set("off", f"{system.version()}. Checking...")
        self.plan = {}
        self.ready()
        system.probe(["sudosoc-update", "--json"], self.got, 90000)

    def got(self, code, o):
        try:
            p = json.loads(o[o.index("{"):])
        except ValueError:
            self.state.set("warn", "Could not check.")
            return
        self.plan, rows = p, p["packages"]
        if self.list:
            self.list.deleteLater()
            self.list = None
        if rows is None:
            self.state.set("warn", "Could not get the list. Is the network up?")
        elif not rows:
            self.state.set("ok", f"Everything is up to date. Last update: {p['last']}.")
        elif p["locked"]:
            self.state.set("warn", "Another package manager is running, or one was cut short.", "Look", lambda: self.app.go("Health"))
        elif p["free_gb"] < 3:
            self.state.set("bad", f"Only {p['free_gb']} GB are free. Running out of room half way breaks a system.")
        else:
            rows.sort(key=lambda r: not r["heavy"])
            big = sum(r["heavy"] for r in rows)
            self.state.set("warn", f"{len(rows)} waiting" + (f", {big} of them important" if big else "") + f". Last update: {p['last']}.")
            self.list = table([(r["name"], f"{r['old']}  &rarr;  {r['new']}") for r in rows[:10]] + ([("and more", f"{len(rows) - 10} others")] if len(rows) > 10 else []))
            self.box.v.insertWidget(4, self.list)
        box, aur = p.get("flatpaks") or [], p.get("aur") or []
        says = ([f"{len(box)} from Flathub"] if box else []) + ([f"{len(aur)} from the AUR"] if aur else [])
        self.others.set("warn" if says else "ok", ", ".join(says) + " waiting." if says else "Nothing waiting.")
        o = p.get("sudosoc") or {"state": "unknown", "next": "", "changes": []}
        self.own.set(*{"current": ("ok", f"{system.version()}, the latest."), "waiting": ("warn", (f"{o['next']} is out; {system.version()} is here." if o['next'] != system.version() else f"{o['next']} has corrections since.") + (f" {o['changes'][0]}." if o["changes"] else "")),
                       "missing": ("warn", "Its folder is gone. Updating fetches it again."), "unknown": ("off", f"{system.version()}. GitHub could not be reached.")}[o["state"]])
        self.back.set(*(("ok", "Snapshots are on. You are asked whether to take one.") if p["snapshots"] else ("warn", "Snapshots are off, so a bad update cannot be undone.", "Turn on", lambda: self.app.go("Snapshots"))))
        while self.nv.count():
            self.nv.takeAt(0).widget().deleteLater()
        items = p["news"] if rows else []
        for n in items:
            t = QLabel(f"{n['date']} - {n['title']}")
            t.setFont(head_font(11))
            t.setWordWrap(True)
            if n["hand"]:
                t.setText(t.text() + "   (may need you to do something first)")
                t.setStyleSheet(f"color:{PAL['warning']};")
            self.nv.addWidget(t)
            x = muted(n["text"][:900] + ("..." if len(n["text"]) > 900 else ""))
            x.setWordWrap(True)
            self.nv.addWidget(x)
            self.nv.addWidget(button("Read it on archlinux.org", lambda u=n["link"]: self.runner.run(["xdg-open", u], "Opening the browser...", "Opened in the browser.")))
        if rows and not p["news_ok"]:
            self.nv.addWidget(muted("The news could not be read. Look at archlinux.org/news before going on."))
        self.news.setVisible(bool(rows) and (bool(items) or not p["news_ok"]))
        self.read.setChecked(False)
        self.ready()

    def update_all(self):
        p, d = self.plan, QDialog(self)
        d.setWindowTitle("Update everything")
        v = QVBoxLayout(d)
        v.setContentsMargins(24, 20, 24, 16)
        v.setSpacing(12)
        what = [f"{len(p[k])} {n}" for k, n in (("packages", "packages"), ("flatpaks", "from Flathub")) if p.get(k)] + ([f"SUDOSOC {p['sudosoc']['next']}"] if p["sudosoc"]["state"] == "waiting" else [])
        t = QLabel(", ".join(what) or "The AUR")
        t.setFont(head_font(13))
        v.addWidget(t)
        snap = QCheckBox("Take a snapshot first, to go back to if something breaks" if p["snapshots"] else "Turn snapshots on and take one first. The first can take several minutes")
        snap.setChecked(p["snapshots"])
        aur = QCheckBox(f"The {len(p['aur'])} from the AUR too: {', '.join(p['aur'][:4])}")
        aur.setToolTip("Each is a script written by a user, and is built on this machine.")
        aur.setVisible(bool(p["aur"]))
        v.addWidget(snap)
        v.addWidget(aur)
        v.addWidget(muted("It runs in a terminal, where you see every step and can answer a question.\nKeep the computer on until it finishes; it checks the system at the end."))
        b = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        b.button(QDialogButtonBox.StandardButton.Ok).setText("Update")
        b.accepted.connect(d.accept)
        b.rejected.connect(d.reject)
        v.addWidget(b)
        if d.exec() == QDialog.DialogCode.Accepted:
            self.app.terminal("sudosoc update --yes --news-read " + ("--snapshot" if snap.isChecked() else "--no-snapshot") + (" --aur" if aur.isChecked() else ""))

    def orphans(self):
        def got(c, o):
            names = [x for x in o.split() if x] if c == 0 else []
            if not names:
                self.app.say("Nothing to remove: every package is needed.", "ok")
                return
            if QMessageBox.question(self, "Unneeded packages", f"{len(names)} packages are not needed by anything:\n\n" + ", ".join(names[:40]) + ("..." if len(names) > 40 else "") + "\n\nRemove them?") == QMessageBox.StandardButton.Yes:
                self.runner.run(["pacman", "-Rns", "--noconfirm"] + names, "Removing unneeded packages...", f"{len(names)} packages removed.", root=True)
        system.probe(["pacman", "-Qtdq"], got)
