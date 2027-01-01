import shutil
from pathlib import Path

from PyQt6.QtWidgets import QVBoxLayout, QWidget

import system
from parts import Page, Row, button, rule


# Plasma reads the files in this folder when you log in.
FORCE = Path.home() / ".config/plasma-workspace/env/sudosoc-animations.sh"


class Health(Page):
    title, icon, about = "Health", "utilities-system-monitor", "What could go wrong, whether it has, and how to put it right"
    words = "diagnostics doctor graphics acceleration animations services failed disk clock time zone repair check problems"
    CHECKS = (("services", "Services"), ("disk", "Disk space"), ("clock", "Clock and time zone"), ("network", "Network"),
              ("pacnew", "Configuration files"), ("lock", "Package manager"), ("kernel", "Running kernel"), ("draw", "Graphics"), ("look", "SUDOSOC files"), ("boot", "Boot screen"), ("fit", "Settings and terminal"))

    def build(self):
        c = self.card()
        self.rows = {}
        for k, n in self.CHECKS:
            if self.rows:
                c.add(rule())
            self.rows[k] = c.add(Row(n))
            if k == "services":
                box = QWidget()
                self.units = QVBoxLayout(box)
                self.units.setContentsMargins(28, 0, 0, 6)
                self.units.setSpacing(2)
                c.add(box)
        c.row(button("Check again", self.shown, True), button("Full report", self.report))

    # Why one stopped, in the words of systemd and in ours.
    WHY = {"exit-code": "It ended with a mistake", "timeout": "It took too long to start and was stopped", "signal": "Something ended it", "core-dump": "It crashed", "start-limit-hit": "It failed several times in a row, so the system stopped trying",
           "dependency": "Something it needs did not start", "oom-kill": "There was no memory left for it", "resources": "The system could not give it what it needs", "watchdog": "It stopped answering"}
    # Some that fail are only in the way.
    KNOWN = {"systemd-networkd-wait-online.service": ("It waits for a network that NetworkManager looks after, so it waits in vain at every start.", "Turn it off", ["systemctl", "disable", "--now", "systemd-networkd-wait-online.service", "systemd-networkd.socket", "systemd-networkd.service"]),
             "NetworkManager-wait-online.service": ("The network was not up in time. Nothing is broken: starting only took longer.", "Do not wait", ["systemctl", "disable", "NetworkManager-wait-online.service"])}

    def failed(self):
        """Each service that failed has a line of its own: what it is, why, and
        what can be done. One button for all of them could only say that it did
        not work."""
        def fill(user, c, o):
            l = [x.split()[0] for x in o.splitlines() if x.strip()]
            if c == 0:
                self.bad_units += [(user, n) for n in l]
            self.left -= 1
            if self.left:
                return
            row = self.rows["services"]
            if not self.bad_units:
                row.set("ok" if c == 0 else "off", "No service has failed." if c == 0 else "The service manager is not answering.")
            else:
                n = len(self.bad_units)
                row.set("bad", f"{n} failed. {'It is' if n == 1 else 'They are'} below, each with its reason.")
            for u, name in self.bad_units[:12]:
                system.probe(["systemctl", *(["--user"] if u else []), "show", name, "-p", "Description,Result,ExecMainStatus"], lambda c, o, u=u, n=name: self.unit(u, n, o))

        while self.units.count():
            self.units.takeAt(0).widget().deleteLater()
        self.bad_units, self.left = [], 2
        for user in (False, True):
            system.probe(["systemctl", *(["--user"] if user else []), "--failed", "--no-legend", "--plain"], lambda c, o, u=user: fill(u, c, o))

    def unit(self, user, name, o):
        kv = dict(x.split("=", 1) for x in o.splitlines() if "=" in x)
        says, label, cmd = self.KNOWN.get(name, ("", "", None))
        short = name.removesuffix(".service")
        r = Row(f"{kv.get('Description') or short}  ({short})" if kv.get("Description") not in (None, short) else short)
        why = self.WHY.get(kv.get("Result", ""), "It did not start") + (f" ({kv['ExecMainStatus']})" if kv.get("Result") == "exit-code" and kv.get("ExecMainStatus", "0") != "0" else "") + "."
        run, pre = self.runner.run, ["systemctl", *(["--user"] if user else [])]
        if cmd:
            r.set("warn", says, label, lambda: run(cmd, "Turning it off...", "Off. It will not fail again.", root=True))
        else:
            r.set("bad", why, "Start it again", lambda: run(pre + ["restart", name], f"Starting {short}...", f"{short} runs again.", root=not user))
        r.also(button("What it said", lambda: (self.app.details(True), run(["journalctl", *(["--user"] if user else []), "-u", name, "-b", "-n", "25", "--no-pager", "-o", "cat"], f"The last words of {short}", "They are under Details."))),
               button("Ignore", lambda: run(pre + ["reset-failed", name] if user else ["forget", name], "Putting it aside...", "It is no longer counted, until it fails again.", root=False if user else "easy")))
        if self.units.count():
            self.units.addWidget(rule())
        self.units.addWidget(r)

    def report(self):
        self.app.details(True)
        self.runner.run(["sudosoc-doctor"], "Writing the full report...", "The report is under Details, and its file name with it.")

    def shown(self):
        r, run = self.rows, self.runner.run
        for x in r.values():
            x.set("off", "Checking...")

        self.failed()

        d = shutil.disk_usage("/")
        f, says = d.free / d.total, f"{d.free / 2**30:.0f} GB of {d.total / 2**30:.0f} GB free."
        r["disk"].set(*(("bad" if f < .05 else "warn", says, "Free some", lambda: self.app.go("Clean up")) if f < .12 else ("ok", says)))

        def clock(c, o):
            kv = dict(x.split("=", 1) for x in o.splitlines() if "=" in x)
            z = kv.get("Timezone", "")
            if c:
                r["clock"].set("off", "Could not ask.")
            elif z in ("", "UTC", "Etc/UTC"):
                r["clock"].set("warn", "The time zone is UTC, so the clock is probably not your local time.", "Choose yours", lambda: self.app.go("kcm_clock"))
            elif kv.get("NTP") != "yes":
                r["clock"].set("warn", f"{z}. The clock is not kept right over the network.", "Turn on", lambda: run(["ntp", "on"], "Turning on network time...", "The clock now keeps itself right.", root="easy"))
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

        system.probe(["/usr/lib/sudosoc/boot-look", "check"], lambda c, o: r["boot"].set(*(("ok", o) if c == 0 else ("off", "Not known.") if c == -1 else
                     ("warn", ". ".join(o.splitlines()[:3]) + ".", "Put it right", lambda: run(["/usr/lib/sudosoc/boot-look", "repair"], "Building the boot image. Do not switch off...", "Done. You will see it at the next start.", root=True)))))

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
        self.runner.run(["theme", skin.current() or "sudosoc"], "Drawing the missing files...", "Complete again.", root="easy")
