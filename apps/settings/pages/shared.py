import re
from pathlib import Path

import system
from parts import Page, Row, button, rule


class Shared(Page):
    title, icon, about = "Shared folder", "folder-network", "One folder that Linux, Windows and Android programs all see"
    words = "share exchange files windows android drive"

    def build(self):
        c = self.card("~/Shared")
        self.rows = {}
        for k, n in (("folder", "Linux"), ("windows", "Windows"), ("android", "Android")):
            if self.rows:
                c.add(rule())
            self.rows[k] = c.add(Row(n))
        run = self.runner.run
        self.make = button("Make it", lambda: run(["sudosoc-share", "setup"], "Making the folder...", "Ready."), True)
        c.row(self.make, button("Open it", lambda: run(["xdg-open", str(Path.home() / "Shared")], "Opening...", "Open.")))
        c = self.card("Open with", "Right-click any file and choose Open in Linux, Windows or Android. A file sent to an Android app is copied here first, because Android can only open what it can see.")
        c.v.addSpacing(2)

    def shown(self):
        def got(code, o):
            kv, r = dict(re.findall(r"^(\w+)=(.*)$", o, re.M)), self.rows
            on = bool(kv.get("folder"))
            self.make.setEnabled(not on and code == 0)
            r["folder"].set("ok" if on else "off", kv["folder"] if on else "Not made yet.")
            r["windows"].set(*(("ok", "Drive S:") if kv.get("windows") == "yes" else ("off", "Connects the first time a Windows program runs." if system.have("wine") else "Windows support is not installed.")))
            r["android"].set(*(("ok", "Internal storage > Shared") if kv.get("android") == "yes" else ("off", "Android is not installed.") if not system.have("waydroid")
                               else ("warn", "Needs bindfs:  sudosoc upgrade android") if kv.get("bindfs") != "yes" else ("off", "Connects when Android starts.")))
        system.probe(["sudosoc-share", "status"], got)
