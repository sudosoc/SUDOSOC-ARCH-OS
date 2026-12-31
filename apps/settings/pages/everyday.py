import json

from PyQt6.QtWidgets import QVBoxLayout, QWidget

import system
from parts import Page, Row, button, rule


class Everyday(Page):
    title, icon, about = "Everyday", "applications-all", "One strong program for each everyday job"
    words = "video music office word excel mail calendar calculator notes gimp obs password remote torrent scan camera clock phone install programs apps"

    def build(self):
        c = self.card()
        self.all = c.add(Row("The set"))
        self.list = self.card("What does each job here")
        self.box = QWidget()
        self.rows = QVBoxLayout(self.box)
        self.rows.setContentsMargins(0, 0, 0, 0)
        self.list.add(self.box)
        c = self.card("Another program instead", "Install the one you prefer from Arsenal and remove the one you do not need. An update never brings it back.")
        c.row(button("Open Arsenal", lambda: self.runner.run(["sudosoc-arsenal"], "Opening Arsenal...", "Arsenal is open.")),
              button("Which program opens what", lambda: self.app.go("kcm_filetypes")))

    def shown(self):
        system.probe(["sudosoc-everyday", "status", "--json"], self.fill)

    def get(self, *jobs):
        self.runner.run(["sudosoc-everyday", "install", *jobs], "Installing. This can take a while...", "Installed. It is in the menu.")

    def fill(self, code, o):
        while self.rows.count():
            self.rows.takeAt(0).widget().deleteLater()
        try:
            s = json.loads(o)
        except ValueError:
            self.all.set("off", "Not installed:  sudosoc upgrade everyday")
            self.list.hide()
            return
        lost = [r for r in s["jobs"] if r["state"] == "missing"]
        if lost or s["support"]:
            says = f"{len(lost)} of {len(s['jobs'])} jobs have no program yet." if lost else "Every job has its program."
            self.all.set("warn", says + (f" {s['support']} smaller parts are missing too: printing, small pictures of files, letters." if s["support"] else ""), "Get them all", self.get)
        else:
            self.all.set("ok", "Every job has its program, and everything around them is there.")
        for r in s["jobs"]:
            if self.rows.count():
                self.rows.addWidget(rule())
            row = Row(r["about"])
            if r["state"] == "ours":
                row.set("ok", r["name"], "Open", lambda e=r["entry"]: self.runner.run(["kstart", "--application", e], "Opening...", "Open."))
            elif r["state"] == "other":
                row.set("ok", f"{r['other']}, which you chose.")
            else:
                row.set("off", f"Nothing yet. {r['name']} does it well.", "Install", lambda j=r["job"]: self.get(j))
            self.rows.addWidget(row)
