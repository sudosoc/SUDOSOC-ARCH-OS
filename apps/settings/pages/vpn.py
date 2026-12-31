import json
from pathlib import Path

from PyQt6.QtWidgets import QFileDialog, QMessageBox, QVBoxLayout, QWidget

import system
from parts import Page, Row, button, rule


class Vpn(Page):
    title, icon, about = "VPN", "network-vpn", "Private networks: work, a lab, or a provider you trust"
    words = "openvpn wireguard ovpn conf tunnel private import hackthebox tryhackme htb thm"

    def build(self):
        c = self.card("Add one", "Choose the file you were given: .ovpn, or WireGuard's .conf. A double click on an .ovpn file does the same.")
        c.row(button("Choose the file...", self.add, True), button("Make one by hand", lambda: self.app.go("kcm_networkmanagement")))
        self.list = self.card("Yours")
        self.box = QWidget()
        self.rows = QVBoxLayout(self.box)
        self.rows.setContentsMargins(0, 0, 0, 0)
        self.list.add(self.box)
        c.v.addSpacing(2)

    def add(self):
        f, _ = QFileDialog.getOpenFileName(self, "Choose the file", str(Path.home() / "Downloads"), "VPN files (*.ovpn *.conf);;All files (*)")
        if f:
            self.runner.run(["sudosoc-vpn", "add", f], "Reading it...", "Added. It stays off until you switch it on.", then=None)

    def remove(self, n):
        if QMessageBox.question(self, "Remove", f"Remove {n['name']}? You will need its file to add it again.") == QMessageBox.StandardButton.Yes:
            self.runner.run(["sudosoc-vpn", "remove", n["uuid"]], "Removing it...", "Removed.")

    def shown(self):
        system.probe(["sudosoc-vpn", "--json"], self.fill)

    def fill(self, code, o):
        while self.rows.count():
            self.rows.takeAt(0).widget().deleteLater()
        try:
            s = json.loads(o)
        except ValueError:
            s = None
        if not s or not s["there"] or not s["networks"]:
            r = Row("None yet" if s and s["there"] else "NetworkManager does not answer" if s else "Not installed")
            r.set("off", "Yours will be listed here." if s and s["there"] else "Without it there are no networks to list." if s else "sudosoc upgrade everyday")
            self.rows.addWidget(r)
            return
        for n in s["networks"]:
            if self.rows.count():
                self.rows.addWidget(rule())
            r = Row(n["name"])
            r.set("ok" if n["on"] else "off", f"{n['kind']}. " + ("On: your traffic goes through it." if n["on"] else "Off."), "Switch off" if n["on"] else "Switch on",
                  lambda n=n: self.runner.run(["sudosoc-vpn", "off" if n["on"] else "on", n["uuid"]], "Switching it...", f"{n['name']} is {'off' if n['on'] else 'on'}."))
            r.layout().addWidget(button("Remove", lambda n=n: self.remove(n)))
            self.rows.addWidget(r)
