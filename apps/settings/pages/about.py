import os
import re
import shutil
import time
from pathlib import Path

from PyQt6.QtCore import QTimer
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

import sudosoc_skin as skin
import system
from parts import Page, Status, button, grid
from sudosoc_skin import Mark, Plate, head_font, muted

MADE = (("Arch Linux", "The ground it stands on. This is not an official Arch Linux project."), ("KDE Plasma and KWin", "The desktop and its windows."), ("Wine and Waydroid", "Windows programs and Android apps."),
        ("BlackArch and the authors of every tool", "What Arsenal installs."), ("Material Symbols", "Small glyphs, by Google, Apache 2.0."), ("Chakra Petch, IBM Plex Sans Arabic, JetBrains Mono", "The letters, SIL Open Font License."))


def gb(n):
    return f"{n:.0f} GB" if n >= 10 else f"{n:.1f} GB"


class About(Page):
    title, icon, about = "About", "dialog-information", "This machine, this system, and what is new in it"
    words = "about version kernel hardware processor memory graphics licence license credits new changes update uptime serial model report copy"

    def build(self):
        go, run = self.app.go, self.runner.run
        web = lambda u: (lambda: run(["xdg-open", u], "Opening the browser...", "Opened in the browser."))
        hero = Plate("card", "bg")
        h = QHBoxLayout(hero)
        h.setContentsMargins(32, 28, 32, 28)
        h.setSpacing(30)
        h.addWidget(Mark(132))
        v = QVBoxLayout()
        v.setSpacing(3)
        v.addStretch(1)
        t = QLabel("SUDOSOC ARCH OS")
        t.setFont(head_font(30))
        v.addWidget(t)
        v.addWidget(muted("Secure. Analyze. Investigate. Innovate.", 13))
        self.line = QLabel("")
        self.line.setFont(head_font(11))
        v.addSpacing(8)
        v.addWidget(self.line)
        self.lived = muted("", 12)
        v.addWidget(self.lived)
        v.addStretch(1)
        h.addLayout(v, 1)
        v = QVBoxLayout()
        v.setSpacing(8)
        v.addStretch(1)
        for b in (button("Look for updates", lambda: go("Updates"), True, icon="download"), button("Copy all of this", self.copy, icon="copy"), button("Change the name of this machine", self.rename, icon="edit")):
            v.addWidget(b)
        v.addStretch(1)
        h.addLayout(v)
        self.v.addWidget(hero)

        self.s = {k: Status(i, n, lambda p=p: go(p)) for k, i, n, p in (
            ("cpu", "sudosoc-glyph-chip", "Processor", "Processor"), ("gpu", "sudosoc-glyph-monitor", "Graphics", "Hardware"), ("ram", "sudosoc-glyph-ram", "Memory", "Memory"),
            ("disk", "sudosoc-glyph-disk", "Disk", "Clean up"), ("screen", "sudosoc-glyph-resize", "Screen", "Screens"), ("board", "sudosoc-glyph-board", "Machine", "Hardware"),
            ("kernel", "sudosoc-glyph-penguin", "Kernel", "Updates"), ("desk", "sudosoc-glyph-layers", "Desktop", "Themes"), ("pkgs", "sudosoc-glyph-box", "Packages", "Updates"))}
        self.v.addLayout(grid(list(self.s.values()), 3, 12))

        self.new = self.card("What is new")
        self.news = QLabel("")
        self.news.setWordWrap(True)
        self.new.add(self.news)
        self.new.row(button("Everything that changed, version by version", web("https://github.com/sudosoc/SUDOSOC-ARCH-OS/blob/main/CHANGELOG.md")))

        c = self.card("More")
        c.row(button("os.sudosoc.com", web("https://os.sudosoc.com"), icon="globe"), button("The project on GitHub", web("https://github.com/sudosoc/SUDOSOC-ARCH-OS"), icon="code"), button("Something is wrong", lambda: go("Fix a problem"), icon="wrench"),
              button("First choices again", lambda: run(["setsid", "-f", "sudosoc-welcome"], "Opening the welcome...", "It is open."), icon="star"))
        c = self.card("Made with", "Free software, and the people who write it.")
        w = QWidget()
        l = []
        for n, a in MADE:
            b = QWidget()
            bv = QVBoxLayout(b)
            bv.setContentsMargins(0, 0, 0, 0)
            bv.setSpacing(1)
            t = QLabel(n)
            t.setFont(head_font(11))
            m = muted(a, 12)
            m.setWordWrap(True)
            bv.addWidget(t)
            bv.addWidget(m)
            l.append(b)
        g = grid(l, 2, 14)
        g.setContentsMargins(0, 0, 0, 0)
        w.setLayout(g)
        c.add(w)
        self.facts = {}
        self.beat = QTimer(self, interval=30000)
        self.beat.timeout.connect(self.life)

    def put(self, k, name, value, note=""):
        self.facts[name] = value + (f", {note}" if note else "")
        # A long name is for the hint and the report; the tile has room for its heart.
        s = self.s[k]
        s.set(value, note)
        s.setToolTip(self.facts[name])

    def life(self):
        up = int(float(system.read("/proc/uptime", "0").split()[0]))
        d, h, m = up // 86400, up % 86400 // 3600, up % 3600 // 60
        on = f"On for {f'{d} days, ' if d > 1 else '1 day, ' if d else ''}{h} h {m} min"
        try:
            born = time.localtime(min(os.stat(p).st_birthtime if hasattr(os.stat(p), "st_birthtime") else os.stat(p).st_ctime for p in ("/etc/machine-id", "/var/log/pacman.log") if os.path.exists(p)))
            on += time.strftime("   \u00b7   installed on %d %B %Y", born)
        except (OSError, ValueError):
            pass
        self.lived.setText(on)

    def hideEvent(self, e):
        super().hideEvent(e)
        self.beat.stop()

    def shown(self):
        self.beat.start()
        self.life()
        host = os.uname().nodename
        self.line.setText(f"Version {system.version()}   \u00b7   {host}")
        self.facts["System"], self.facts["Version"], self.facts["Name"] = "SUDOSOC ARCH OS", system.version(), host
        cpu = next((x.split(":", 1)[1].strip() for x in system.read("/proc/cpuinfo").splitlines() if x.startswith("model name")), "Unknown")
        cpu = re.sub(r"\((R|TM)\)|CPU|Processor|\d+-Core|@.*|with .*", "", cpu)
        self.put("cpu", "Processor", re.sub(r"\s+", " ", cpu).strip(), f"{os.cpu_count()} threads")
        mem = {k: int(v.split()[0]) / 2**20 for k, _, v in (x.partition(":") for x in system.read("/proc/meminfo").splitlines()) if v.split()}
        self.put("ram", "Memory", gb(mem.get("MemTotal", 0)), f"{gb(mem.get('MemAvailable', 0))} free now")
        d = shutil.disk_usage("/")
        self.put("disk", "Disk", f"{d.total / 1e9:.0f} GB", f"{d.free / 1e9:.0f} GB free")
        sc = QGuiApplication.primaryScreen()
        if sc:
            g, r = sc.geometry(), sc.devicePixelRatio()
            self.put("screen", "Screen", f"{round(g.width() * r)} \u00d7 {round(g.height() * r)}", f"{sc.refreshRate():.0f} Hz" + (f", {len(QGuiApplication.screens())} screens" if len(QGuiApplication.screens()) > 1 else ""))
        dmi = lambda n: re.sub(r"(?i)^(to be filled.*|default string|system product name|system manufacturer|none|not specified|o\.e\.m\.)$", "", system.read(f"/sys/class/dmi/id/{n}").strip())
        name, maker = dmi("product_name") or dmi("board_name"), dmi("sys_vendor") or dmi("board_vendor")
        self.put("board", "Machine", name or "A computer", maker.replace("Technology Co., Ltd.", "").strip())
        self.put("kernel", "Kernel", "Linux " + os.uname().release.split("-")[0], os.uname().release)
        session = os.environ.get("XDG_SESSION_TYPE", "").capitalize()
        theme = skin.themes().get(skin.current(), {}).get("name", "")
        self.put("desk", "Desktop", "Plasma", ", ".join(x for x in (session, theme) if x))
        system.probe(["plasmashell", "--version"], lambda c, o: c == 0 and o and self.put("desk", "Desktop", "Plasma " + o.split()[-1], ", ".join(x for x in (session, theme) if x)))
        system.probe(["pacman", "-Qq"], lambda c, o: self.put("pkgs", "Packages", str(len(o.splitlines())) if c == 0 else "?", "from Arch and BlackArch"))

        def cards(c, o):
            l = [re.sub(r"\s*\(rev.*", "", x.split(": ", 1)[1]) for x in o.splitlines() if re.search(r"VGA|3D|Display", x) and ": " in x]
            short = lambda x: (re.search(r"\[((?:GeForce|Radeon|Arc|Quadro|UHD|Iris|HD Graphics)[^\]]*)\]", x) or [None, re.sub(r"(?i)corporation|advanced micro devices, inc\.|\[.*?\]|inc\.", "", x).strip()])[1]
            self.put("gpu", "Graphics", short(l[-1]) if l else "Unknown", short(l[0]) if len(l) > 1 else "")
        system.probe(["lspci"], cards)
        self.read_news()

    def read_news(self):
        for f in (Path("/usr/share/sudosoc/CHANGELOG.md"), Path(__file__).resolve().parents[3] / "CHANGELOG.md"):
            if f.exists():
                break
        else:
            self.new.hide()
            return
        m = re.search(r"^## (\S+)[^\n]*\n(.*?)(?=^## |\Z)", f.read_text(), re.M | re.S)
        if not m:
            self.new.hide()
            return
        self.new.title.setText(f"What is new in {m[1]}")
        text, out = re.sub(r"\n  +", " ", m[2]), []
        for l in text.splitlines():
            l = re.sub(r"`([^`]+)`", r"<b>\1</b>", re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", l.replace("<", "&lt;")) if l.startswith("- ") else l)
            if l.startswith("- "):
                out.append(f"<tr><td style='color:{skin.PAL['line']}; padding-right:8px'>/</td><td style='padding-bottom:5px'>{l[2:]}</td></tr>")
            elif l.startswith("**") and l.endswith("**") and len(l) < 40:
                if len(out) > 9:
                    break
        self.news.setText("<table>" + "".join(out[:9]) + "</table>")

    def copy(self):
        QGuiApplication.clipboard().setText("\n".join(f"{k}: {v}" for k, v in self.facts.items()))
        self.app.say("It is on the clipboard.", "ok")

    def rename(self):
        from PyQt6.QtWidgets import QInputDialog
        n, ok = QInputDialog.getText(self, "The name of this machine", "How others on the network see it. Letters, figures and dashes:", text=os.uname().nodename)
        n = re.sub(r"[^a-zA-Z0-9-]+", "-", n.strip()).strip("-")[:60]
        if ok and n and n != os.uname().nodename:
            self.runner.run(["hostnamectl", "set-hostname", n], "Changing the name...", f"It is called {n}. Programs that are open learn it when they start again.", root=True)
