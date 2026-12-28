import json

from PyQt6.QtWidgets import QCheckBox, QLabel, QMessageBox, QVBoxLayout, QWidget

import system
from parts import Page, Row, Tile, button, grid, table
from sudosoc_skin import PAL, head_font, muted


class Updates(Page):
    title, icon, about = "Updates", "system-software-update", "Keep the system and its look current"
    words = "update upgrade pacman packages mirrors orphan clean cache"

    def build(self):
        self.box = c = self.card()
        self.state = c.add(Row("Packages"))
        self.others = c.add(Row("Flathub and the AUR"))
        self.back = c.add(Row("A way back"))
        self.list = None
        self.go = button("Update everything", self.update_all, True)
        c.row(self.go, button("Check again", self.shown), button("Update in a terminal", lambda: self.app.terminal("sudosoc update")))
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
        c = self.card("SUDOSOC itself", "Fetches the latest version of the desktop, the settings and the boot screens, and installs it.")
        self.own = c.add(Row("Installed version"))
        c.row(button("Update SUDOSOC in a terminal", self.upgrade))
        c = self.card("Housekeeping")
        run = self.runner.run
        c.v.addLayout(grid([Tile("network-server", "Find fast mirrors", "Speeds up downloads", lambda: run(["reflector", "--latest", "40", "--sort", "rate", "--number", "20", "--protocol", "https", "--save", "/etc/pacman.d/mirrorlist"], "Timing the download servers...", "The fastest twenty are in use.", root=True)),
                            Tile("user-trash", "Clear old downloads", "Keeps the last two versions", lambda: run(["paccache", "-rk2"], "Clearing old packages...", "Old packages are gone.", root=True)),
                            Tile("package-new", "Unneeded packages", "Shows them before removing", self.orphans)], 3))

    def ready(self, *_):
        p = self.plan
        self.go.setEnabled(bool(p.get("packages") or p.get("flatpaks")) and not p.get("locked") and p.get("free_gb", 0) >= 3 and (self.news.isHidden() or self.read.isChecked()))

    def shown(self):
        self.state.set("off", "Checking...")
        self.back.set("off", "Checking...")
        self.others.set("off", "Checking...")
        self.own.set("ok", system.version())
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
            self.box.v.insertWidget(3, self.list)
        box, aur = p.get("flatpaks") or [], p.get("aur") or []
        says = ([f"{len(box)} from Flathub, updated with the rest"] if box else []) + ([f"{len(aur)} from the AUR, which you look at yourself"] if aur else [])
        self.others.set("warn" if says else "ok", ". ".join(says) + "." if says else "Nothing waiting.", *(("Look in a terminal", lambda: self.app.terminal("yay -Sua || paru -Sua")) if aur else ()))
        self.back.set(*(("ok", "A snapshot is taken first.") if p["snapshots"] else ("warn", "Snapshots are off, so a bad update cannot be undone.", "Turn on", lambda: self.app.go("Snapshots"))))
        while self.nv.count():
            self.nv.takeAt(0).widget().deleteLater()
        items = p["news"] if rows else []
        for n in items:
            t = QLabel(f"{n['date']} - {n['title']}")
            t.setFont(head_font(11.5))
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
        n = len(self.plan.get("packages") or ()) + len(self.plan.get("flatpaks") or ())
        if QMessageBox.question(self, "Update everything", f"Install {n} updates now?\nKeep the computer on until it finishes.") == QMessageBox.StandardButton.Yes:
            self.app.details(True)
            self.runner.run(["sudosoc-update", "--apply", "--news-read"], "Updating. Keep the computer on...", "Updated. Details says if anything is left to do.", root=True)

    def upgrade(self):
        self.app.terminal("sudosoc upgrade")

    def orphans(self):
        def got(c, o):
            names = [x for x in o.split() if x] if c == 0 else []
            if not names:
                self.app.say("Nothing to remove: every package is needed.", "ok")
                return
            if QMessageBox.question(self, "Unneeded packages", f"{len(names)} packages are not needed by anything:\n\n" + ", ".join(names[:40]) + ("..." if len(names) > 40 else "") + "\n\nRemove them?") == QMessageBox.StandardButton.Yes:
                self.runner.run(["pacman", "-Rns", "--noconfirm"] + names, "Removing unneeded packages...", f"{len(names)} packages removed.", root=True)
        system.probe(["pacman", "-Qtdq"], got)
