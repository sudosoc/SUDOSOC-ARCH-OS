import shutil

from PyQt6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout

import system
from parts import Page, Status, Tile, grid
from sudosoc_skin import Mark, Plate, head_font, muted


class Overview(Page):
    title, icon, about = "Overview", "sudosoc-app", "How this system stands right now"
    words = "home status dashboard version"

    def build(self):
        go = self.app.go
        hero = Plate("card", "bg")
        h = QHBoxLayout(hero)
        h.setContentsMargins(28, 22, 28, 22)
        h.setSpacing(24)
        h.addWidget(Mark(84))
        v = QVBoxLayout()
        v.setSpacing(2)
        t = QLabel("SUDOSOC ARCH OS")
        t.setFont(head_font(21))
        v.addWidget(t)
        self.line = muted("Version " + system.version())
        v.addWidget(self.line)
        h.addLayout(v, 1)
        self.v.addWidget(hero)

        self.s = {k: Status(i, n, lambda p=p: go(p)) for k, i, n, p in (
            ("mode", "preferences-security", "Protection", "Mode"), ("updates", "system-software-update", "Updates", "Updates"),
            ("disk", "drive-harddisk", "Storage", "Health"), ("windows", "wine", "Windows programs", "Windows"),
            ("android", "waydroid", "Android apps", "Android"), ("health", "utilities-system-monitor", "Services", "Health"))}
        self.v.addLayout(grid(list(self.s.values()), 3, 12))

        c = self.card("Quick actions")
        c.v.addLayout(grid([
            Tile("preferences-desktop-theme", "Change the theme", "One click changes everything", lambda: go("Themes")),
            Tile("preferences-desktop-wallpaper", "Change the wallpaper", "The SUDOSOC collection", lambda: go("Wallpapers")),
            Tile("sudosoc-arsenal", "Open Arsenal", "Install security tools", self.arsenal),
            Tile("system-file-manager", "Run a Windows program", "Choose an .exe or .msi", lambda: (go("Windows programs"), self.app.page("Windows").choose())),
            Tile("tools-report-bug", "Check the system", "Find problems and fix them", lambda: go("Health")),
            Tile("sudosoc-snapshot", "Take a snapshot", "A way back before you change things", lambda: go("Snapshots")),
        ], 3))

    def arsenal(self):
        if not self.runner.run(["sudosoc-arsenal"], "Opening Arsenal...", "Arsenal is open."):
            return

    def shown(self):
        s = self.s
        kernel, plasma = [""], [""]

        def line():
            self.line.setText("   ·   ".join(x for x in ("Version " + system.version(), kernel[0], plasma[0]) if x))
        system.probe(["uname", "-r"], lambda c, o: (kernel.__setitem__(0, "Linux " + o), line()))
        system.probe(["plasmashell", "--version"], lambda c, o: (plasma.__setitem__(0, "Plasma " + o.split()[-1] if c == 0 and o else ""), line()))

        def mode(c, o):
            m = dict(x.split("=", 1) for x in o.splitlines() if "=" in x).get("mode")
            s["mode"].set(*({"locked": ("Locked", "Daily use: everything closed", "ok"), "lab": ("Lab", "Open for testing tools", "warn")}.get(m, ("Not set up", "Run the hardening stage", "off"))))
        system.probe(["sudosoc-mode", "--porcelain"], mode)

        def updates(c, o):
            n = len([x for x in o.splitlines() if "->" in x])
            if c == -1:
                s["updates"].set("Unknown", "Needs pacman-contrib", "off")
            elif n:
                s["updates"].set(f"{n} waiting", "Click to install", "warn")
            else:
                s["updates"].set("Up to date" if c in (0, 2) else "Could not check", "" if c in (0, 2) else "Is the network up?", "ok" if c in (0, 2) else "off")
        s["updates"].set("Checking...")
        system.probe(["checkupdates"], updates, 60000)

        d = shutil.disk_usage("/")
        free = d.free / d.total
        s["disk"].set(f"{d.free / 2**30:.0f} GB free", f"of {d.total / 2**30:.0f} GB", "bad" if free < .05 else "warn" if free < .12 else "ok")
        system.probe(["wine", "--version"], lambda c, o: s["windows"].set(*(("Ready", o.splitlines()[-1].replace("wine-", "Wine "), "ok") if c == 0 and o else ("Not installed", "", "off"))))
        system.probe(["waydroid", "status"], lambda c, o: s["android"].set(*(("Not installed", "", "off") if c == -1 else ("Running", "", "ok") if "RUNNING" in o else ("Stopped", "Starts when you need it", "off"))))

        def failed(c, o):
            n = len([x for x in o.splitlines() if x.strip()])
            s["health"].set(*(("Unknown", "", "off") if c else (f"{n} failed", "Click to see which", "bad") if n else ("All running", "No failed services", "ok")))
        system.probe(["systemctl", "--failed", "--no-legend", "--plain"], failed)
