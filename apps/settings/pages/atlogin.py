import os
import shlex
import shutil
import subprocess
from pathlib import Path

from PyQt6.QtCore import QSize
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QCheckBox, QFileDialog, QHBoxLayout, QLabel, QVBoxLayout, QWidget

import conf
import system
from parts import Page, button, rule
from sudosoc_skin import head_font, muted

MINE, ALL = conf.CONFIG / "autostart", Path("/etc/xdg/autostart")
# Parts of the desktop that start with it. Turning one off breaks something, so
# they are shown with what they do and without a switch.
PARTS = {"org.kde.plasmashell": "The desktop itself", "powerdevil": "Sleep, brightness and the battery", "polkit-kde-authentication-agent-1": "Asks for the password", "kaccess": "Help for hands and eyes",
         "at-spi-dbus-bus": "Lets a screen reader read", "xembedsniproxy": "Icons of older programs in the tray", "gmenudbusmenuproxy": "Menus of GTK programs on the bar", "xdg-user-dirs": "Names of your folders",
         "sudosoc-ready": "Finishes an update of SUDOSOC", "org.kde.plasma-fallback-session-restore": "Brings back what was open, if that is on", "xapp-sn-watcher": "Icons of older programs in the tray"}


def entry(f):
    e, here = {}, False
    try:
        for line in f.read_text(errors="replace").splitlines():
            if line.startswith("["):
                here = line.strip() == "[Desktop Entry]"
            elif here:
                k, _, v = line.partition("=")
                e[k.strip()] = v.strip()
    except OSError:
        pass
    return e


def starts(e):
    """Whether the desktop would start it, by the rules that it follows."""
    only, never = e.get("OnlyShowIn", "").split(";"), e.get("NotShowIn", "").split(";")
    first = (shlex.split(e.get("TryExec", "")) or [""])[0]
    return e.get("Hidden") != "true" and e.get("X-GNOME-Autostart-enabled") != "false" and (only == [""] or "KDE" in only) and "KDE" not in never and (not first or bool(shutil.which(first)))


def programs():
    """Everything that starts with the desktop: one of your own wins over the
    system's of the same name, which is also how one of those is switched off."""
    out = []
    names = {f.name for d in (MINE, ALL) if d.is_dir() for f in d.glob("*.desktop")} - {"sudosoc-welcome.desktop"}      # it opens at the first login only
    for n in sorted(names):
        own, sys_ = MINE / n, ALL / n
        e = {**entry(sys_), **entry(own)}
        if not e.get("Exec") and not sys_.exists():
            continue
        only = entry(sys_).get("OnlyShowIn", "").split(";") if sys_.exists() else [""]
        if only != [""] and "KDE" not in only or "KDE" in e.get("NotShowIn", "").split(";"):
            continue                            # of another desktop
        base = n.removesuffix(".desktop")
        out.append({"file": n, "name": e.get("Name", base), "icon": e.get("Icon", ""), "says": PARTS.get(base) or e.get("Comment", "") or e.get("Exec", ""), "on": starts(e), "part": base in PARTS, "own": own.exists() and not sys_.exists()})
    for f in sorted((conf.CONFIG / "autostart-scripts").glob("*")) if (conf.CONFIG / "autostart-scripts").is_dir() else ():
        out.append({"file": str(f), "name": f.name, "icon": "application-x-shellscript", "says": "A script", "on": True, "part": False, "own": True, "script": True})
    return out


def switch(p, on):
    f = MINE / p["file"]
    if on:
        if p["own"]:
            conf.put([(f"autostart/{p['file']}", "Desktop Entry", "Hidden", "false"), (f"autostart/{p['file']}", "Desktop Entry", "X-GNOME-Autostart-enabled", "true")])
        else:
            f.unlink(missing_ok=True)
    else:
        had = entry(f) or entry(ALL / p["file"])
        if not f.exists():
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text("[Desktop Entry]\nType=Application\n" + "".join(f"{k}={had[k]}\n" for k in ("Name", "Icon", "Exec") if k in had))
        conf.put([(f"autostart/{p['file']}", "Desktop Entry", "Hidden", "true")])


class AtLogin(Page):
    title, icon, about = "At login", "preferences-desktop-startup", "What starts by itself when you sign in"
    words = "autostart startup start automatically session restore open programs login background"

    def build(self):
        c = self.card("What was open", "")
        self.back = QCheckBox("Open again what was open when I left")
        self.back.clicked.connect(self.restore)
        c.add(self.back)
        n = muted("With this on, every window that was open when you shut down comes back at the next login. Off, you start with an empty desktop.", 12)
        n.setWordWrap(True)
        c.add(n)
        self.list = self.card("Programs", "These start with every login. A switch takes effect at the next one; nothing is closed now.")
        self.rows = QVBoxLayout()
        self.list.v.addLayout(self.rows)
        self.list.row(button("Add a program...", self.add, True), button("Add a script...", self.script))
        self.units = self.card("In the background", "Started by the system for your account, without a window.")
        self.urows = QVBoxLayout()
        self.units.v.addLayout(self.urows)
        self.parts = self.card("Parts of the desktop", "They belong together, so they have no switch.")
        self.prows = QVBoxLayout()
        self.parts.v.addLayout(self.prows)

    def shown(self):
        self.back.setChecked(conf.get("ksmserverrc", "General", "loginMode", default="restorePreviousLogout") != "emptySession")
        every = programs()
        self.fill(self.rows, [p for p in every if not p["part"]], "Nothing starts by itself.")
        self.fill(self.prows, [p for p in every if p["part"]], "")
        system.probe(["systemctl", "--user", "list-unit-files", "--type=service,timer", "--state=enabled", "--no-legend", "--plain"], self.services)

    def restore(self, on):
        conf.put([("ksmserverrc", "General", "loginMode", "restorePreviousLogout" if on else "emptySession")])
        self.app.say("What was open comes back at the next login." if on else "The next login starts with an empty desktop.", "ok")

    def services(self, c, o):
        skip = ("plasma-", "xdg-", "pipewire", "wireplumber", "dbus", "gcr", "p11-kit", "systemd", "kwin", "gpg-agent", "dirmngr", "keyboxd", "ssh-agent")
        l = [x.split()[0] for x in o.splitlines() if x.strip() and not x.startswith(skip)] if c == 0 else []
        self.units.setVisible(bool(l))
        self.fill(self.urows, [{"file": n, "name": n.rsplit(".", 1)[0].replace("-", " ").capitalize(), "icon": "system-run", "says": "On a clock" if n.endswith(".timer") else "A service", "on": True, "part": False, "own": False, "unit": True} for n in l], "")

    def fill(self, box, items, none):
        while box.count():
            w = box.takeAt(0).widget()
            if w:
                w.deleteLater()
        if not items and none:
            box.addWidget(muted(none))
        for p in items:
            if box.count():
                box.addWidget(rule())
            w = QWidget()
            h = QHBoxLayout(w)
            h.setContentsMargins(0, 4, 0, 4)
            h.setSpacing(14)
            pic = QLabel()
            pic.setPixmap(QIcon.fromTheme(p["icon"], QIcon.fromTheme("application-x-executable")).pixmap(QSize(32, 32)))
            h.addWidget(pic)
            v = QVBoxLayout()
            v.setSpacing(0)
            t = QLabel(p["name"])
            t.setFont(head_font(11))
            v.addWidget(t)
            s = muted(p["says"][:110], 12)
            v.addWidget(s)
            h.addLayout(v, 1)
            if not p["part"]:
                if p["own"]:
                    h.addWidget(button("Remove", lambda p=p: self.remove(p)))
                if not p.get("script"):
                    b = QCheckBox("Starts")
                    b.setChecked(p["on"])
                    b.setAccessibleName(f"{p['name']} starts at login")
                    b.clicked.connect(lambda on, p=p: self.flip(p, on))
                    h.addWidget(b)
            box.addWidget(w)

    def flip(self, p, on):
        if p.get("unit"):
            ok = subprocess.run(["systemctl", "--user", "enable" if on else "disable", p["file"]], capture_output=True).returncode == 0
            self.app.say(f"{p['name']} {'starts' if on else 'no longer starts'} at login." if ok else "That did not work: it may belong to the whole system.", "ok" if ok else "warn")
            return
        switch(p, on)
        self.app.say(f"{p['name']} {'starts' if on else 'no longer starts'} at login.", "ok")

    def remove(self, p):
        (Path(p["file"]) if p.get("script") else MINE / p["file"]).unlink(missing_ok=True)
        self.shown()

    def add(self):
        from PyQt6.QtWidgets import QDialog, QDialogButtonBox, QLineEdit, QListWidget, QListWidgetItem
        d = QDialog(self.window())
        d.setWindowTitle("Start at login")
        d.resize(460, 560)
        v = QVBoxLayout(d)
        find, l = QLineEdit(), QListWidget()
        find.setPlaceholderText("Find a program")
        l.setIconSize(QSize(24, 24))
        seen = set()
        for base in (Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "applications", Path("/usr/local/share/applications"), Path("/usr/share/applications"), Path("/var/lib/flatpak/exports/share/applications")):
            for f in sorted(base.glob("*.desktop")) if base.is_dir() else ():
                if f.name in seen:
                    continue
                seen.add(f.name)
                e = entry(f)
                if e.get("NoDisplay") == "true" or e.get("Hidden") == "true" or not e.get("Exec"):
                    continue
                it = QListWidgetItem(QIcon.fromTheme(e.get("Icon", ""), QIcon.fromTheme("application-x-executable")), e.get("Name", f.stem))
                it.setData(256, str(f))
                l.addItem(it)
        l.sortItems()
        find.textChanged.connect(lambda t: [l.item(i).setHidden(t.lower() not in l.item(i).text().lower()) for i in range(l.count())])
        b = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        b.accepted.connect(d.accept)
        b.rejected.connect(d.reject)
        l.itemDoubleClicked.connect(d.accept)
        for w in (find, l, b):
            v.addWidget(w)
        find.setFocus()
        if d.exec() and l.currentItem():
            f = Path(l.currentItem().data(256))
            MINE.mkdir(parents=True, exist_ok=True)
            (MINE / f.name).write_text("\n".join(x for x in f.read_text(errors="replace").splitlines() if not x.startswith("X-KDE-Shortcuts")) + "\n")
            self.app.say(f"{l.currentItem().text()} starts at login.", "ok")
            self.shown()

    def script(self):
        f, _ = QFileDialog.getOpenFileName(self, "Choose a script", str(Path.home()))
        if f:
            n = Path(f)
            MINE.mkdir(parents=True, exist_ok=True)
            (MINE / f"{n.stem}.desktop").write_text(f"[Desktop Entry]\nType=Application\nName={n.name}\nExec={shlex.quote(f) if os.access(f, os.X_OK) else 'sh ' + shlex.quote(f)}\nIcon=application-x-shellscript\n")
            self.shown()
