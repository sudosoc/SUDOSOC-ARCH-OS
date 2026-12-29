import shutil
from pathlib import Path

import system
from parts import Page, Row, button, rule


# Plasma reads the files in this folder when you log in.
FORCE = Path.home() / ".config/plasma-workspace/env/sudosoc-animations.sh"


class Health(Page):
    title, icon, about = "Health", "utilities-system-monitor", "What could go wrong, whether it has, and how to put it right"
    words = "diagnostics doctor graphics acceleration animations services failed disk clock time zone repair check problems"
    CHECKS = (("services", "Services"), ("disk", "Disk space"), ("clock", "Clock and time zone"), ("network", "Network"),
              ("pacnew", "Configuration files"), ("lock", "Package manager"), ("kernel", "Running kernel"), ("draw", "Graphics"), ("look", "SUDOSOC files"), ("fit", "Settings and terminal"))

    def build(self):
        c = self.card()
        self.rows = {}
        for k, n in self.CHECKS:
            if self.rows:
                c.add(rule())
            self.rows[k] = c.add(Row(n))
        c.row(button("Check again", self.shown, True), button("Full report", self.report))

    def report(self):
        self.app.details(True)
        self.runner.run(["sudosoc-doctor"], "Writing the full report...", "The report is under Details, and its file name with it.")

    def shown(self):
        r, run = self.rows, self.runner.run
        for x in r.values():
            x.set("off", "Checking...")

        def failed(c, o):
            n = [x.split()[0] for x in o.splitlines() if x.strip()]
            r["services"].set(*(("off", "The service manager is not answering.") if c else ("bad", "Failed: " + ", ".join(n[:4]) + ("..." if len(n) > 4 else ""), "Restart them",
                              lambda: run(["systemctl", "restart"] + n, "Restarting...", "Restarted.", root=True)) if n else ("ok", "No service has failed.")))
        system.probe(["systemctl", "--failed", "--no-legend", "--plain"], failed)

        d = shutil.disk_usage("/")
        f, says = d.free / d.total, f"{d.free / 2**30:.0f} GB of {d.total / 2**30:.0f} GB free."
        r["disk"].set(*(("bad" if f < .05 else "warn", says, "Free some", lambda: self.app.go("Updates")) if f < .12 else ("ok", says)))

        def clock(c, o):
            kv = dict(x.split("=", 1) for x in o.splitlines() if "=" in x)
            z = kv.get("Timezone", "")
            if c:
                r["clock"].set("off", "Could not ask.")
            elif z in ("", "UTC", "Etc/UTC"):
                r["clock"].set("warn", "The time zone is UTC, so the clock is probably not your local time.", "Choose yours", lambda: self.app.go("kcm_clock"))
            elif kv.get("NTP") != "yes":
                r["clock"].set("warn", f"{z}. The clock is not kept right over the network.", "Turn on", lambda: run(["timedatectl", "set-ntp", "true"], "Turning on network time...", "The clock now keeps itself right.", root=True))
            else:
                r["clock"].set("ok", f"{z}, kept right over the network.")
        system.probe(["timedatectl", "show"], clock)

        system.probe(["nmcli", "-t", "-f", "STATE,CONNECTIVITY", "general"], lambda c, o: r["network"].set(*(
            ("off", "NetworkManager is not in use.") if c else ("ok", "Connected.") if o.endswith("full") else ("warn", f"State: {o.replace(':', ', ')}.", "Open network", lambda: self.app.go("kcm_networkmanagement")))))

        def pac(c, o):
            n = [x for x in o.splitlines() if x.strip()]
            r["pacnew"].set(*(("warn", f"{len(n)} updates left a new version beside yours: " + ", ".join(Path(x).name for x in n[:3]) + ".", "Compare", lambda: self.app.terminal("sudo DIFFPROG='diff --color' pacdiff")) if n else ("ok", "No update is waiting for you to compare files.")))
        system.probe(["find", "/etc", "-name", "*.pacnew", "-not", "-path", "/etc/pacman.d/gnupg/*"], lambda c, o: pac(c, "\n".join(x for x in o.splitlines() if x.endswith(".pacnew"))))

        def lock(c, o):
            stale = Path("/var/lib/pacman/db.lck").exists() and c != 0
            r["lock"].set(*(("warn", "Locked, but nothing is using it. An update was probably cut short.", "Unlock", lambda: run(["rm", "/var/lib/pacman/db.lck"], "Unlocking...", "Unlocked.", root=True)) if stale else ("ok", "Free." if c else "Busy: an install is running.")))
        system.probe(["pgrep", "-x", "pacman"], lock)
        system.probe(["uname", "-r"], lambda c, o: r["kernel"].set(*(("ok", o + ".") if Path("/usr/lib/modules", o).is_dir() else ("warn", f"{o} was replaced by an update. New devices will not work until you restart."))))

        def draw(c, o):
            o = o.replace("\\n", "\n")
            card = next((x.split(":", 1)[1].strip() for x in o.splitlines() if x.startswith("OpenGL renderer string")), "")
            forced = FORCE.exists()
            if c or "Compositing" not in o:
                r["draw"].set("off", "The window manager did not say.")
            elif "OpenGL" in o and card and not any(x in card.lower() for x in ("llvmpipe", "softpipe", "swrast")):
                r["draw"].set("ok", f"Drawn by {card}.")
            elif forced:
                r["draw"].set("warn", "Drawn by the processor, with animations on because you asked. If windows feel slow, stop them.", "Stop them", lambda: self.force(False))
            else:
                r["draw"].set("warn", "Drawn by the processor: no 3D acceleration reaches this system. Window animations are off because of that, and Look > Motion offers only None. In a virtual machine, turn on its 3D setting.", "Show them anyway", lambda: self.force(True))
        system.probe(["busctl", "--user", "call", "org.kde.KWin", "/KWin", "org.kde.KWin", "supportInformation"], draw)

        need = {"icons": "icons/SUDOSOC/index.theme", "menus": "Kvantum/SUDOSOC/SUDOSOC.svg", "panels": "plasma/desktoptheme/sudosoc/metadata.json", "window frames": "aurorae/themes/SUDOSOC/decoration.svg", "desktop": "plasma/shells/com.sudosoc.desktop/metadata.json"}
        gone = [n for n, p in need.items() if not Path("/usr/share", p).exists()]
        r["look"].set(*(("bad", "Missing: " + ", ".join(gone) + ".", "Draw again", self.redraw) if gone else ("ok", f"Complete. Version {system.version()}.")))

        def fit(c, o):
            r["fit"].set(*(("ok", "Fitted to the Qt and KDE on this machine.") if c == 0 else ("off", "Not installed by this version. Run: sudosoc upgrade") if c == -1 else
                           ("warn", " ".join(x + "." for x in o.splitlines()[:2]), "Build again", lambda: run(["/usr/lib/sudosoc/build-bridges"], "Building. This takes about half a minute...", "Built. Open them again.", root=True))))
        system.probe(["/usr/lib/sudosoc/build-bridges", "--check"], fit)

    def force(self, on):
        if on:
            FORCE.parent.mkdir(parents=True, exist_ok=True)
            FORCE.write_text("# Written by Settings > System > Health.\nexport KWIN_EFFECTS_FORCE_ANIMATIONS=1\n")
        else:
            FORCE.unlink(missing_ok=True)
        self.app.say("Log out and back in for it to apply.", "ok")
        self.shown()

    def redraw(self):
        import sudosoc_skin as skin
        self.runner.run(["sudosoc-theme", "system", skin.current() or "sudosoc"], "Drawing the missing files...", "Complete again.", root=True)
