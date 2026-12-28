from PyQt6.QtWidgets import QMessageBox

import system
from parts import Page, Row, Tile, button, grid, table


class Updates(Page):
    title, icon, about = "Updates", "system-software-update", "Keep the system and its look current"
    words = "update upgrade pacman packages mirrors orphan clean cache"

    def build(self):
        self.box = c = self.card()
        self.state = c.add(Row("Packages"))
        self.list = None
        self.go = button("Update everything", self.update_all, True)
        c.row(self.go, button("Check again", self.shown))
        c = self.card("SUDOSOC itself", "Fetches the latest version of the desktop, the settings and the boot screens, and installs it.")
        self.own = c.add(Row("Installed version"))
        c.row(button("Update SUDOSOC in a terminal", self.upgrade))
        c = self.card("Housekeeping")
        run = self.runner.run
        c.v.addLayout(grid([Tile("network-server", "Find fast mirrors", "Speeds up downloads", lambda: run(["reflector", "--latest", "40", "--sort", "rate", "--number", "20", "--protocol", "https", "--save", "/etc/pacman.d/mirrorlist"], "Timing the download servers...", "The fastest twenty are in use.", root=True)),
                            Tile("user-trash", "Clear old downloads", "Keeps the last two versions", lambda: run(["paccache", "-rk2"], "Clearing old packages...", "Old packages are gone.", root=True)),
                            Tile("package-new", "Unneeded packages", "Shows them before removing", self.orphans)], 3))

    def shown(self):
        self.state.set("off", "Checking...")
        self.own.set("ok", system.version())

        def got(c, o):
            rows = [x.split() for x in o.splitlines() if "->" in x]
            if self.list:
                self.list.deleteLater()
                self.list = None
            if c == -1:
                self.state.set("off", "Counting them needs pacman-contrib. Updating works without it.")
            elif rows:
                self.state.set("warn", f"{len(rows)} can be updated.")
                self.list = table([(r[0], f"{r[1]}  &rarr;  {r[3]}") for r in rows[:12] if len(r) > 3] + ([("and more", f"{len(rows) - 12} others")] if len(rows) > 12 else []))
                self.box.v.insertWidget(1, self.list)
            elif c in (0, 2):
                self.state.set("ok", "Everything is up to date.")
            else:
                self.state.set("warn", "Could not reach the servers to check.")
        system.probe(["checkupdates"], got, 60000)

    def update_all(self):
        # Arch shows news and asks questions during an update; answering them
        # blind is how systems break, so big ones are shown first.
        if QMessageBox.question(self, "Update everything", "Download and install every waiting update now?\nKeep the computer on until it finishes.") == QMessageBox.StandardButton.Yes:
            self.runner.run(["pacman", "-Syu", "--noconfirm"], "Updating. Keep the computer on...", "Updated. Restart if the kernel was in the list.", root=True)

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
