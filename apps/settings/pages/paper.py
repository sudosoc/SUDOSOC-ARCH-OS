import json
import re

import system
from parts import Page, Row, button, rule


class Paper(Page):
    title, icon, about = "Print and scan", "printer", "Paper in and paper out"
    words = "printer scanner print scan paper cups ipp airprint usb network document"

    def build(self):
        c = self.card("Printing")
        self.service = c.add(Row("Printing service"))
        c.add(rule())
        self.found = c.add(Row("Printers"))
        c.row(button("Add or change a printer", lambda: self.app.go("kcm_printer_manager"), True), button("What is being printed", lambda: self.runner.run(["kde-print-queue"] if system.have("kde-print-queue") else ["kcmshell6", "kcm_printer_manager"], "Opening...", "Closed.")))
        c = self.card("On the network", "Most printers since 2015 need no driver: once they are found, they work. Looking for them opens one door in the firewall, to your own network only.")
        self.net = c.add(Row("Look for printers on the network"))
        c = self.card("Scanning")
        self.scan = c.add(Row("Skanpage"))

    def shown(self):
        system.service("cups.socket", self.cups)
        system.probe(["lpstat", "-e"], self.printers)
        system.probe(["sudosoc-lan", "status", "--json"], self.lan)
        if system.have("skanpage"):
            self.scan.set("ok", "Lay the page down, press Scan, save it as a PDF or a picture.", "Scan", lambda: self.runner.run(["sh", "-c", "setsid skanpage >/dev/null 2>&1 &"], "Opening...", "Open."))
        else:
            self.scan.set("off", "Not installed.", "Install", lambda: self.runner.run(["sudosoc-everyday", "install", "scanner"], "Installing...", "Installed."))

    def cups(self, s):
        if s == "missing":
            self.service.set("off", "Not installed.", "Install", lambda: self.runner.run(["sudosoc-everyday", "install"], "Installing. This can take a while...", "Printing is ready."))
        elif s == "active":
            self.service.set("ok", "Ready. It starts when something is printed, and rests otherwise.")
        else:
            self.service.set("warn", "Off.", "Turn on", lambda: self.runner.run(["systemctl", "enable", "--now", "cups.socket"], "Turning it on...", "Printing is on.", root=True))

    def printers(self, code, o):
        names = [x.split()[0] for x in o.splitlines() if re.match(r"^[\w.-]+$", x.strip())] if code == 0 else []
        self.found.set("ok" if names else "off", ", ".join(n.replace("_", " ") for n in names) + "." if names else "None found. Plug one in, or look on the network below.")

    def lan(self, code, o):
        try:
            on = json.loads(o)["printers"]
        except (ValueError, KeyError):
            self.net.set("off", "Not installed:  sudosoc upgrade everyday")
            return
        self.net.set("ok" if on else "off", "On. Printers and scanners on your network show up by themselves." if on else "Off. Only what is on a cable is looked for.", "Turn off" if on else "Turn on",
                     lambda: self.runner.run(["sudosoc-lan", "close" if on else "open", "printers"], "Changing it...", "Only printers on a cable are looked for now." if on else "On. Give it a few seconds, then look again.", root=True))
