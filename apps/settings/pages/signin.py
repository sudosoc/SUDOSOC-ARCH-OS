import os
import pwd
from pathlib import Path

from PyQt6.QtWidgets import QCheckBox, QComboBox, QLabel

import conf
from parts import Page, button
from sudosoc_skin import muted

FILE = Path("/etc/sddm.conf.d/zz-sudosoc-signin.conf")


def read(group, key):
    """What SDDM goes by: its own file, then each of the folder in order."""
    v = ""
    for f in [*sorted(Path("/usr/lib/sddm/sddm.conf.d").glob("*.conf")), *sorted(Path("/etc/sddm.conf.d").glob("*.conf")), Path("/etc/sddm.conf")]:
        x = conf._find(f, f"[{group}]", key)
        v = x if x is not None else v
    return v


class SignIn(Page):
    title, icon, about = "Signing in", "system-users", "What happens between switching on and the desktop"
    words = "login automatic autologin sddm password session numlock display manager"

    def build(self):
        c = self.card("Without the password", "For a machine that nobody else can reach. The disk, if it is encrypted, still asks; so does everything that changes the system.")
        self.auto = QCheckBox("Sign me in by itself when the machine starts")
        self.again = QCheckBox("And again after I sign out")
        self.auto.toggled.connect(self.again.setEnabled)
        for w in (self.auto, self.again):
            c.add(w)
        c = self.card("At the login screen")
        self.num = QCheckBox("The number keys at the right write numbers (Num Lock)")
        c.add(self.num)
        self.kind = QComboBox()
        self.files = []
        for d, n in (("wayland-sessions", ""), ("xsessions", ", older (X11)")):
            for f in sorted(Path("/usr/share", d).glob("*.desktop")):
                self.files.append(f.name)
                self.kind.addItem((conf._find(f, "[Desktop Entry]", "Name") or f.stem) + n)
        c.row(QLabel("What starts"), self.kind)
        n = muted("How the login screen looks is set with the lock screen.", 12)
        c.add(n)
        c.row(button("Save", self.save, True), button("Lock screen", lambda: self.app.go("Lock screen")))

    def shown(self):
        who = read("Autologin", "User")
        self.auto.setChecked(who == pwd.getpwuid(os.getuid()).pw_name)
        self.again.setChecked(conf.yes(read("Autologin", "Relogin")))
        self.again.setEnabled(self.auto.isChecked())
        self.num.setChecked(read("General", "Numlock") == "on")
        s = read("Autologin", "Session")
        s = s if s.endswith(".desktop") or not s else s + ".desktop"
        self.kind.setCurrentIndex(self.files.index(s) if s in self.files else self.files.index("plasma.desktop") if "plasma.desktop" in self.files else 0)

    def save(self):
        me = pwd.getpwuid(os.getuid()).pw_name
        text = "# Written by Settings > Signing in\n[General]\nNumlock=" + ("on" if self.num.isChecked() else "none") + "\n\n[Autologin]\n" + (
            f"User={me if self.auto.isChecked() else ''}\nRelogin={'true' if self.auto.isChecked() and self.again.isChecked() else 'false'}\nSession={self.files[self.kind.currentIndex()] if self.files else ''}\n")
        self.runner.run(["sh", "-c", f"install -d -m 755 /etc/sddm.conf.d && cat >{FILE} && chmod 644 {FILE}"], "Changing how signing in works", "Saved. It holds from the next start.", root=True, stdin=text)
