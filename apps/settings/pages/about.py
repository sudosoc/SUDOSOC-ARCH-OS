import os

from PyQt6.QtWidgets import QLabel

import sudosoc_skin as skin
import system
from parts import Page, button, table


class About(Page):
    title, icon, about = "About", "dialog-information", "This machine and this system"
    words = "about version kernel hardware processor memory licence license credits"

    def build(self):
        self.box = self.card("This system")
        self.facts = None
        c = self.card("Where to go")
        run = self.runner.run
        web = lambda u: (lambda: run(["xdg-open", u], "Opening the browser...", "Opened in the browser."))
        c.row(button("Project on GitHub", web("https://github.com/sudosoc/SUDOSOC-ARCH-OS")), button("sudosoc.com", web("https://sudosoc.com")), button("Hardware details", lambda: self.app.go("Hardware")),
              button("First choices again", lambda: self.runner.run(["setsid", "-f", "sudosoc-welcome"], "Opening the welcome...", "It is open.")))
        c = self.card("Made with")
        t = QLabel("Based on Arch Linux; not an official Arch Linux project. The desktop is KDE Plasma. Windows programs run through Wine, Android through Waydroid. "
                   "Small glyphs are Material Symbols by Google (Apache 2.0). Fonts are Chakra Petch, IBM Plex Sans Arabic and JetBrains Mono (SIL OFL).")
        t.setWordWrap(True)
        c.add(t)

    def shown(self):
        cpu = next((x.split(":", 1)[1].strip() for x in system.read("/proc/cpuinfo").splitlines() if x.startswith("model name")), "")
        mem = next((int(x.split()[1]) / 2**20 for x in system.read("/proc/meminfo").splitlines() if x.startswith("MemTotal")), 0)
        facts = {"System": "SUDOSOC ARCH OS", "Version": system.version(), "Kernel": os.uname().release, "Desktop": "", "Session": os.environ.get("XDG_SESSION_TYPE", "").capitalize(),
                 "Theme": skin.themes().get(skin.current(), {}).get("name", ""), "Packages": "", "Processor": f"{cpu} ({os.cpu_count()} threads)" if cpu else "", "Memory": f"{mem:.1f} GB" if mem else ""}

        def draw():
            if self.facts:
                self.facts.deleteLater()
            self.facts = table([(k, v) for k, v in facts.items() if v])
            self.box.v.addWidget(self.facts)
        draw()
        system.probe(["plasmashell", "--version"], lambda c, o: (facts.update(Desktop="Plasma " + o.split()[-1] if c == 0 and o else ""), draw()))
        system.probe(["pacman", "-Qq"], lambda c, o: (facts.update(Packages=str(len(o.splitlines())) if c == 0 else ""), draw()))
