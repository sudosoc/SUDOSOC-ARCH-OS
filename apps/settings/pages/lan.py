import json
from pathlib import Path

from PyQt6.QtWidgets import QCheckBox, QFileDialog, QInputDialog, QLineEdit, QVBoxLayout, QWidget

import system
from parts import Page, Row, button, rule


class Lan(Page):
    title, icon, about = "File sharing", "network-workgroup", "Folders that other machines on your own network can open"
    words = "samba smb windows share network folder nas tv mac public phone kde connect"

    def build(self):
        c = self.card()
        self.how = c.add(Row("On your network"))
        c.add(rule())
        self.pw = c.add(Row("Password"))
        self.list = self.card("Folders")
        self.box = QWidget()
        self.rows = QVBoxLayout(self.box)
        self.rows.setContentsMargins(0, 0, 0, 0)
        self.list.add(self.box)
        self.write = QCheckBox("Others may change what is in it")
        self.list.add(self.write)
        self.add = button("Share a folder...", self.share, True)
        self.list.row(self.add)
        c = self.card("Your phone", "Files, notifications and the clipboard between the two, through KDE Connect. It needs a door of its own.")
        self.phone = c.add(Row("Phones may find this machine"))
        c.row(button("Pair a phone", lambda: self.runner.run(["kstart", "--application", "org.kde.kdeconnect.app"], "Opening KDE Connect...", "Open.")))

    def share(self):
        d = QFileDialog.getExistingDirectory(self, "Share a folder", str(Path.home()))
        if d:
            self.runner.run(["sudosoc-lan", "share", d, *(["--write"] if self.write.isChecked() else [])], "Sharing it...", "Shared, with your own network only.", root=True)

    def password(self):
        w, ok = QInputDialog.getText(self, "Password for shared folders", "The one others will type, at least 8 characters.\nChoose another than the one you log in with.", QLineEdit.EchoMode.Password)
        if ok and w:
            self.runner.run(["sudosoc-lan", "password"], "Setting it...", "The password is set.", root=True, stdin=w + "\n")

    def shown(self):
        system.probe(["sudosoc-lan", "status", "--json"], self.fill)

    def fill(self, code, o):
        while self.rows.count():
            self.rows.takeAt(0).widget().deleteLater()
        try:
            s = json.loads(o)
        except ValueError:
            s = {"samba": False, "shares": [], "phone": False, "name": "", "address": "", "user": ""}
        for w in (self.add, self.write, self.pw):
            w.setEnabled(s["samba"])
        if not s["samba"]:
            self.how.set("off", "Samba is not installed.", "Install", lambda: self.runner.run(["sudosoc-everyday", "install"], "Installing. This can take a while...", "Installed."))
        elif s["shares"]:
            at = f"\\\\{s['address'] or s['name']}"
            self.how.set("ok", f"Others open {at} on Windows, or smb:{at.replace(chr(92), '/')} elsewhere, and log in as {s['user']}.")
        else:
            self.how.set("off", "Nothing is shared, and the door is shut.")
        self.pw.set("off", "Only for shared folders. The one you log in with is not used, and not changed.", "Set it", self.password)
        for r in s["shares"]:
            if self.rows.count():
                self.rows.addWidget(rule())
            row = Row(r["name"])
            row.set("ok", f"{r['path']}. Others may {'change it' if r['write'] else 'only read it'}.", "Stop sharing",
                    lambda n=r["name"]: self.runner.run(["sudosoc-lan", "unshare", n], "Shutting it...", "No longer shared.", root=True))
            self.rows.addWidget(row)
        on = s["phone"]
        self.phone.set("ok" if on else "off", "On." if on else "Off. A phone will not see this machine.", "Turn off" if on else "Turn on",
                       lambda: self.runner.run(["sudosoc-lan", "close" if on else "open", "phone"], "Changing it...", "Off." if on else "On. Open KDE Connect on the phone, on the same network.", root=True))
