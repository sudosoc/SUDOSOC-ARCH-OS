#!/usr/bin/env python3
"""
Welcome - the first few choices, asked once.

  sudosoc-welcome           open it
  sudosoc-welcome --first   at the first login, and not by itself again

Nothing is changed while you go through it. The last page lists what will
happen and does it, one line at a time.
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for _d in (HERE.parent / "settings", HERE.parent / "common", HERE.parent):
    if _d.is_dir():
        sys.path.insert(0, str(_d))

from PyQt6.QtCore import QSize, Qt, QTimeZone  # noqa: E402
from PyQt6.QtGui import QIcon, QImage, QKeySequence, QShortcut  # noqa: E402
from PyQt6.QtWidgets import (QApplication, QCheckBox, QCompleter, QHBoxLayout, QLabel, QLineEdit, QPushButton, QRadioButton,  # noqa: E402
                             QScrollArea, QSizePolicy, QStackedWidget, QVBoxLayout, QWidget)

import sudosoc_skin as skin  # noqa: E402

DONE = skin.STATE / "welcomed"
KEYS = (("English", "us", ""), ("English and Arabic", "us,ara", ","), ("English and French", "us,fr", ","), ("English and German", "us,de", ","))
BROWSERS = (("Firefox", "firefox", "firefox"), ("Chromium", "chromium", "chromium"), ("None for now", "", ""))


def installed_browser():
    return next((b for b in ("firefox", "chromium", "google-chrome-stable", "brave", "vivaldi-stable", "falkon", "librewolf", "microsoft-edge-stable") if shutil.which(b)), "")


class Welcome(QWidget):
    def __init__(self):
        super().__init__()
        import system
        from parts import Row
        self.system, self.Row = system, Row
        self.setWindowTitle("Welcome")
        self.setWindowIcon(QIcon.fromTheme("sudosoc-welcome"))
        self.resize(860, 640)
        self.runner = system.Runner()
        self.runner.finished.connect(self.did)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        self.heads, self.fine = [], True
        self.stack = QStackedWidget()
        root.addWidget(self.stack, 1)
        foot = QWidget()
        foot.setObjectName("foot")
        foot.setStyleSheet(f"QWidget#foot{{background:transparent;border-top:1px solid {skin.PAL['border']};}}")
        h = QHBoxLayout(foot)
        h.setContentsMargins(24, 12, 24, 12)
        self.steps = QLabel()
        h.addWidget(self.steps, 1)
        self.later, self.back, self.next = QPushButton("Not now"), QPushButton("Back"), QPushButton("Next")
        self.next.setDefault(True)
        skin.first(self.next)
        self.later.clicked.connect(self.close)
        self.back.clicked.connect(lambda: self.go(self.stack.currentIndex() - 1))
        self.next.clicked.connect(self.forward)
        for b in (self.later, self.back, self.next):
            h.addWidget(b)
        root.addWidget(foot)
        for k in ("Return", "Enter"):
            QShortcut(QKeySequence(k), self, lambda: self.next.isEnabled() and self.forward())
        self.hello()
        self.region()
        self.net()
        self.look()
        self.face()
        self.protection()
        self.bring()
        self.programs()
        self.finish()
        self.go(0)

    # ---- pages
    def page(self, icon, title, about):
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(40, 30, 40, 24)
        v.setSpacing(12)
        h = QHBoxLayout()
        h.setSpacing(18)
        i = QLabel()
        i.setPixmap(QIcon.fromTheme(icon).pixmap(QSize(64, 64)))
        h.addWidget(i)
        t = QVBoxLayout()
        t.setSpacing(0)
        n = QLabel(title)
        n.setFont(skin.head_font(21))
        t.addWidget(n)
        a = skin.muted(about)
        self.heads.append((n, a))
        a.setWordWrap(True)
        t.addWidget(a)
        h.addLayout(t, 1)
        v.addLayout(h)
        v.addSpacing(8)
        s = QScrollArea()
        s.setWidgetResizable(True)
        s.setFrameShape(QScrollArea.Shape.NoFrame)
        s.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        s.setWidget(w)
        self.stack.addWidget(s)
        return v

    def head(self, v, text):
        t = QLabel(text)
        t.setFont(skin.head_font(13))
        v.addWidget(t)

    def pick(self, v, rows, first=0):
        out = []
        box = QWidget()                     # radio buttons group by parent
        bv = QVBoxLayout(box)
        bv.setContentsMargins(0, 0, 0, 6)
        bv.setSpacing(4)
        for i, (name, line) in enumerate(rows):
            r = QRadioButton(name)
            r.setFont(skin.head_font(11))
            r.setChecked(i == first)
            bv.addWidget(r)
            if line:
                m = skin.muted(line, 13)
                m.setWordWrap(True)
                m.setContentsMargins(28, 0, 0, 4)
                bv.addWidget(m)
            out.append(r)
        v.addWidget(box)
        return out

    def hello(self):
        v = self.page("sudosoc-welcome", "Welcome to SUDOSOC ARCH OS", "A few choices, a few minutes. Any of them can be left as it is with Next. Everything here can be changed later in Settings.")
        for icon, name, line in (("utilities-terminal", "Three systems in one", "Linux programs, Windows .exe files and Android apps, in one menu."),
                                 ("sudosoc-arsenal", "Arsenal", "Security tools to browse and install without the terminal."),
                                 ("sudosoc-settings", "Settings", "One place for everything, with a search box."),
                                 ("preferences-desktop-keyboard-shortcut", "The key with the logo", "Opens the menu. Right-click the desktop for the rest.")):
            h = QHBoxLayout()
            h.setSpacing(16)
            i = QLabel()
            i.setPixmap(QIcon.fromTheme(icon).pixmap(QSize(44, 44)))
            h.addWidget(i)
            t = QVBoxLayout()
            t.setSpacing(0)
            n = QLabel(name)
            n.setFont(skin.head_font(11))
            t.addWidget(n)
            t.addWidget(skin.muted(line))
            h.addLayout(t, 1)
            v.addLayout(h)
            v.addSpacing(6)
        v.addStretch(1)

    def region(self):
        v = self.page("preferences-desktop-locale", "Where and how you type", "The clock and the keyboard")
        self.head(v, "Time zone")
        zones = sorted(bytes(z).decode() for z in QTimeZone.availableTimeZoneIds() if b"/" in bytes(z) and not bytes(z).startswith((b"Etc/", b"SystemV/")))
        try:
            here = os.readlink("/etc/localtime").split("zoneinfo/")[-1]
        except OSError:
            here = "UTC"
        self.was_zone = here
        self.zone = QLineEdit("" if here in ("UTC", "Etc/UTC") else here)
        self.zone.setPlaceholderText("Type a city, for example Cairo")
        c = QCompleter(zones, self)
        c.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        c.setFilterMode(Qt.MatchFlag.MatchContains)
        self.zone.setCompleter(c)
        self.zones = set(zones)
        v.addWidget(self.zone)
        v.addSpacing(10)
        self.head(v, "Keyboard")
        now = subprocess.run(["kreadconfig6", "--file", "kxkbrc", "--group", "Layout", "--key", "LayoutList"], capture_output=True, text=True).stdout.strip() if shutil.which("kreadconfig6") else ""
        rows = [(n, "Alt+Shift switches between them" if "," in k else "") for n, k, _ in KEYS]
        self.had_keys = now
        rows.append(("Leave it as it is", now and f"Now: {now}"))
        self.keys = self.pick(v, rows, next((i for i, k in enumerate(KEYS) if k[1] == now), len(KEYS) if now else 1))
        v.addStretch(1)

    def net(self):
        self.net_at = self.stack.count()
        v = self.page("preferences-system-network", "The network", "For updates, programs and the right time. It can wait, too")
        self.net_row = self.Row("Connection")
        v.addWidget(self.net_row)
        self.wifi = QVBoxLayout()
        self.wifi.setSpacing(6)
        v.addLayout(self.wifi)
        v.addStretch(1)

    def net_look(self):
        def state(c, o):
            on = "full" in o or "limited" in o or "portal" in o
            self.net_row.set("ok" if "full" in o else "warn" if on else "off", "Connected." if "full" in o else "Connected, but the world is not reached. This network may want you to sign in on its page." if on else
                             "Not connected. Plug in a cable, or choose a network below." if c == 0 else "The network service did not answer.")
        self.system.probe(["nmcli", "-t", "-f", "CONNECTIVITY", "general"], state)
        self.system.probe(["sudosoc-control", "wifi", "list"], self.net_fill)

    def net_fill(self, c, o):
        while self.wifi.count():
            self.wifi.takeAt(0).widget().deleteLater()
        try:
            nets = json.loads(o)
        except ValueError:
            nets = []
        for n in nets[:8]:
            b = QPushButton(f"{n['name']}" + ("   connected" if n.get("on") else ""))
            b.setIcon(skin.glyph("wifi", 18))
            b.setStyleSheet("text-align:left; padding-left:14px;")
            b.setEnabled(not n.get("on"))
            b.clicked.connect(lambda _=0, n=n: self.net_join(n["id"]))
            self.wifi.addWidget(b)

    def net_join(self, name):
        """The desktop's own window asks for the password, so it is kept where
        all the others are."""
        self.net_row.set("warn", f"Connecting to {name}...")
        self.system.probe(["sudosoc-control", "wifi", "join", name], lambda c, o: (self.net_look() if c == 0 else self.net_row.set("bad", (o.splitlines() or ["It did not connect."])[-1])), 130000)

    def face(self):
        from pages import picture
        v = self.page("user-identity", "A picture for your name", "At login, on the lock screen and in the menu. A photo of your own can be used from Settings")
        self.picture, self.had_face = picture, picture.current()
        packs = picture.packs()
        self.faces = picture.Faces()
        self.faces.chosen.connect(lambda f: setattr(self, "new_face", f))
        self.new_face = ""
        if packs:
            line = QHBoxLayout()
            for k in list(packs)[:6]:
                b = QPushButton(k)
                b.setCheckable(True)
                b.setAutoExclusive(True)
                b.setChecked(line.count() == 0)
                b.clicked.connect(lambda _=0, k=k: self.faces.put(packs[k]))
                line.addWidget(b, 1)
            v.addLayout(line)
            self.faces.put(packs[next(iter(packs))])
        v.addWidget(self.faces)
        v.addStretch(1)

    def bring(self):
        self.bring_at = self.stack.count()
        v = self.page("folder-download", "Files from Windows", "If this computer has a Windows, your files there can be copied over. It is opened for reading only")
        self.bring_says = skin.muted("Looking for one...")
        self.bring_says.setWordWrap(True)
        v.addWidget(self.bring_says)
        self.bring_box = QVBoxLayout()
        self.bring_box.setSpacing(6)
        v.addLayout(self.bring_box)
        v.addStretch(1)
        self.bring_go = QPushButton("Look inside")
        self.bring_go.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.bring_go.clicked.connect(self.bring_open)
        self.bring_go.hide()
        self.bring_box.addWidget(self.bring_go)
        self.brings, self.looked = [], False

    def bring_look(self):
        if not self.looked:
            self.looked = True
            self.system.probe(["sudosoc-bring", "any"], self.bring_any)

    def bring_any(self, c, _):
        self.bring_go.setVisible(c == 0)
        self.bring_says.setText("There is a disk that Windows uses. Opening it may ask for your password." if c == 0 else "There is no Windows on this computer. Nothing to do here.")

    def bring_open(self):
        self.bring_go.hide()
        self.bring_says.setText("Looking, and adding up how large everything is...")
        self.system.probe(["sudosoc-bring", "--json"], self.bring_fill, 600000)

    def bring_fill(self, c, o):
        try:
            found = json.loads(o)
        except ValueError:
            found = []
        locked = [x for x in found if x["locked"]]
        people = [(x["disk"], p) for x in found for p in x["people"]]
        self.bring_says.setText("Choose what to copy. Each goes into your folder of the same name, inside From Windows." if people else
                                "There is one, locked with BitLocker. Open it in the file manager with its key, then open this again from Settings." if locked else "It has no Windows with files of anybody on it.")
        for disk, p in people:
            t = QLabel(p["name"])
            t.setFont(skin.head_font(13))
            self.bring_box.addWidget(t)
            for k in p["kinds"]:
                b = QCheckBox(f"{k['id']}   {k['size'] / 1e9:.1f} GB")
                b.setFont(skin.head_font(11))
                self.bring_box.addWidget(b)
                self.brings.append((b, disk, p["name"], k["id"]))

    def look(self):
        from pages.look import Themes
        from parts import Tiles
        v = self.page("preferences-desktop-theme", "Choose a look", "It changes everything together: windows, icons, terminal, login and boot")
        self.themes = skin.themes()
        cur = skin.current() or "sudosoc"
        painter = type("P", (), {"all": self.themes})()
        self.tiles = Tiles(QSize(226, 128), lambda p, w, h, k: Themes.paint(painter, p, w, h, k))
        for tid, t in sorted(self.themes.items(), key=lambda x: (x[0] != "sudosoc", x[1]["name"])):
            self.tiles.put(tid, t["name"], tid == cur)
        self.was_theme = cur
        v.addWidget(self.tiles)
        v.addStretch(1)

    def protection(self):
        v = self.page("preferences-security", "How closed should it be?", "You can switch at any time from Settings")
        self.has_mode = bool(shutil.which("sudosoc-mode"))
        if self.has_mode:
            self.mode = self.pick(v, (("Locked", "For daily use. Nothing gets in from the network, and programs are held to what they need."),
                                      ("Lab", "For testing tools in a private network. Machines near you can reach this one.")))
        else:
            self.mode = []
            v.addWidget(skin.muted("The protection stage is not installed yet. Add it with:  sudosoc upgrade hardening"))
        v.addSpacing(10)
        self.head(v, "A way back")
        s = subprocess.run(["sudosoc-snapshot", "status"], capture_output=True, text=True).stdout if shutil.which("sudosoc-snapshot") else ""
        self.snap = QCheckBox("Take a snapshot before every update")
        self.snap.setFont(skin.head_font(11))
        on, can = bool(re.search(r"^mode=\w+", s, re.M)), "installed=yes" in s
        self.snap_on = on
        self.snap.setChecked(can)
        self.snap.setEnabled(can and not on)
        v.addWidget(self.snap)
        m = skin.muted("Already on." if on else "If an update breaks something you go back in a minute. The first one can take several minutes." if can else "Snapshots are not installed yet:  sudosoc upgrade recovery")
        m.setWordWrap(True)
        m.setContentsMargins(28, 0, 0, 0)
        v.addWidget(m)
        v.addStretch(1)

    def programs(self):
        v = self.page("applications-all", "Programs", "A browser, and one folder for all three systems")
        self.head(v, "Browser")
        have = installed_browser()
        self.browser = [] if have else self.pick(v, [(n, "") for n, _, _ in BROWSERS])
        if have:
            v.addWidget(skin.muted(f"You already have one: {have}."))
        v.addSpacing(10)
        self.head(v, "Shared folder")
        self.share = QCheckBox("Make ~/Shared, and show it to Windows and Android programs")
        self.share.setFont(skin.head_font(11))
        self.share.setChecked(True)
        v.addWidget(self.share)
        v.addSpacing(10)
        self.head(v, "Mail")
        self.mail = QCheckBox("Set up my mail when this is done")
        self.mail.setFont(skin.head_font(11))
        self.mail.setEnabled(bool(shutil.which("thunderbird")))
        v.addWidget(self.mail)
        m = skin.muted("Thunderbird opens and asks for your address. It finds the rest by itself." if self.mail.isEnabled() else "There is no mail program yet:  sudosoc upgrade everyday")
        m.setContentsMargins(28, 0, 0, 0)
        v.addWidget(m)
        v.addStretch(1)

    def finish(self):
        self.v_end = self.page("system-software-update", "Ready", "This is what will happen")
        self.rows = []
        self.v_end.addStretch(1)

    # ---- moving about
    def go(self, i):
        self.stack.setCurrentIndex(i)
        n = self.stack.count()
        on, off = skin.PAL["line"], skin.PAL["border"]
        self.steps.setText("".join(f"<span style='color:{on if k <= i else off}; font-size:18px'>&#9642;</span> " for k in range(n)))
        self.back.setVisible(i > 0)
        self.later.setVisible(i < n - 1)
        if i == n - 1:
            self.plan()
        self.next.setText("Do it" if i == n - 1 and self.jobs else "Finish" if i == n - 1 else "Next")
        if i == 1:
            self.zone.setFocus()
        if i == self.net_at:
            self.net_look()
        if i == self.bring_at:
            self.bring_look()

    def forward(self):
        i = self.stack.currentIndex()
        if i == 1 and self.zone.text() and self.zone.text() not in self.zones:
            hit = [z for z in self.zones if self.zone.text().lower().replace(" ", "_") in z.lower()]
            if len(hit) != 1:
                self.zone.selectAll()
                self.zone.setFocus()
                return
            self.zone.setText(hit[0])
        if i < self.stack.count() - 1:
            self.go(i + 1)
        elif self.jobs:
            self.later.hide()
            self.back.setEnabled(False)
            self.next.setEnabled(False)
            self.at, self.fine = -1, True
            self.step()
        else:
            self.end()

    def plan(self):
        for r in self.rows:
            r.deleteLater()
        self.rows, j = [], []
        z = self.zone.text()
        if z in self.zones and z != self.was_zone:
            j.append((f"Set the clock to {z.split('/')[-1].replace('_', ' ')} time", ["zone", z], "easy"))
            j.append(("Keep the clock right over the network", ["ntp", "on"], "easy"))
        k = next((i for i, r in enumerate(self.keys) if r.isChecked()), len(KEYS))
        if k < len(KEYS) and KEYS[k][1] != self.had_keys:
            _, lay, var = KEYS[k]
            opt = "grp:alt_shift_toggle" if "," in lay else ""
            j.append((f"Keyboard: {KEYS[k][0]}", ["sh", "-c", 'for p in "Use=true" "LayoutList=$1" "VariantList=$2" "Options=$3" "ResetOldOptions=true"; do kwriteconfig6 --file kxkbrc --group Layout --key "${p%%=*}" -- "${p#*=}"; done; '
                      'dbus-send --type=signal /Layouts org.kde.keyboard.reloadConfig 2>/dev/null; true', "sh", lay, var, opt], False))
        t = self.tiles.picked()
        if t and t != self.was_theme:
            n = self.themes[t]["name"]
            j += [(f"Draw the {n} theme", ["theme", t], "easy"), (f"Use {n}", ["sudosoc-theme", "apply", t], False)]
        if self.browser:
            b = next(i for i, r in enumerate(self.browser) if r.isChecked())
            if BROWSERS[b][1]:
                j.append((f"Install {BROWSERS[b][0]}", ["pacman", "-S", "--needed", "--noconfirm", BROWSERS[b][1]], True))
                j.append((f"Make {BROWSERS[b][0]} the default browser", ["xdg-settings", "set", "default-web-browser", BROWSERS[b][2] + ".desktop"], False))
        if self.share.isChecked() and not (Path.home() / "Shared").is_dir() and shutil.which("sudosoc-share"):
            j.append(("Make the shared folder", ["sudosoc-share", "setup"], False))
        if self.mode:
            m = "locked" if self.mode[0].isChecked() else "lab"
            now = subprocess.run(["sudosoc-mode", "--porcelain"], capture_output=True, text=True).stdout
            if f"mode={m}" not in now.split():
                j.append((f"Protection: {m}", *((["locked"], "easy") if m == "locked" else (["sudosoc-mode", m], True))))
        if self.snap.isChecked() and not self.snap_on:
            j.append(("Turn on snapshots and take the first one", ["sudosoc-snapshot", "setup"], True))
        if self.new_face and self.new_face != self.had_face:
            j.append((f"Your picture: {Path(self.new_face).stem}", self.wear, False))
        for (disk, who) in dict.fromkeys((d, w) for b, d, w, _ in self.brings if b.isChecked()):
            kinds = [k for b, d, w, k in self.brings if b.isChecked() and (d, w) == (disk, who)]
            j.append((f"Copy {', '.join(kinds)} of {who}. This can take long", ["sudosoc-bring", "copy", disk, who, *kinds], False))
        self.jobs = j
        for n, _, _ in j:
            r = self.Row(n)
            r.set("off", "Waiting")
            self.v_end.insertWidget(self.v_end.count() - 1, r)
            self.rows.append(r)
        if not j:
            r = self.Row("Nothing to change")
            r.set("ok", "Everything is the way you want it.")
            self.v_end.insertWidget(self.v_end.count() - 1, r)
            self.rows.append(r)

    # ---- doing it
    def step(self):
        self.at += 1
        if self.at >= len(self.jobs):
            self.next.setEnabled(True)
            self.next.setText("Finish")
            self.heads[-1][0].setText("Done" if self.fine else "Almost all of it")
            self.heads[-1][1].setText("All of this can be changed in Settings")
            self.jobs = []
            return
        _, args, root = self.jobs[self.at]
        self.rows[self.at].set("warn", "Working...")
        if callable(args):
            bad = args()
            return self.did(1 if bad else 0, bad or "Done.")
        self.runner.run(args, "", "Done.", root=root)

    def did(self, code, says):
        self.fine = self.fine and code == 0
        self.rows[self.at].set("ok" if code == 0 else "bad", says if code == 0 else self.why(says))
        self.step()                     # one that failed does not stop the rest

    def why(self, says):
        """The last thing the command itself said, when we have no better words."""
        if "Details" not in says:
            return says
        last = [x.strip() for x in re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", self.runner.text).splitlines() if x.strip()]
        return (last[-1][:140] if last else "It did not finish.") + "  Settings can try again."

    def wear(self):
        return self.picture.use(QImage(self.new_face))

    def end(self):
        if self.mail.isChecked():
            subprocess.Popen(["thunderbird", "-mail"], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        DONE.parent.mkdir(parents=True, exist_ok=True)
        DONE.write_text("1\n")
        self.close()

    def closeEvent(self, e):
        e.ignore() if self.runner.busy() else e.accept()


def main():
    if "--first" in sys.argv:
        if DONE.exists():
            return 0
        DONE.parent.mkdir(parents=True, exist_ok=True)      # asked once; the menu and About open it again
        DONE.write_text("1\n")
    app = QApplication(sys.argv[:1])
    app.setApplicationName("Welcome")
    app.setDesktopFileName("sudosoc-welcome")
    skin.dress(app)
    w = Welcome()
    w.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
