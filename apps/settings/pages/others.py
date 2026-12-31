import re

from PyQt6.QtWidgets import QVBoxLayout, QWidget

import system
from parts import Page, Row, rule

SAYS = {"firefox": "Tabs, menus and its own pages. A theme you add in Firefox itself wins.", "thunderbird": "Folders, menus and lists. A theme you add there wins.",
        "gimp": "Panels and tools. The picture you work on is not touched.", "obs": "Docks and dialogs.", "keepassxc": "Windows, lists and buttons.",
        "gtk": "Everything made for GNOME: Remmina, file choosers of some programs, and more."}


class Others(Page):
    title, icon, about = "Other programs", "preferences-desktop-theme-applications", "Programs that draw themselves, in the colours of your theme"
    words = "firefox thunderbird gimp obs keepassxc gtk gnome look original colours own"

    def build(self):
        self.list = self.card("", "Each follows the theme, and changes with it from its next start. One you like better as it comes can keep its own look.")
        self.box = QWidget()
        self.rows = QVBoxLayout(self.box)
        self.rows.setContentsMargins(0, 0, 0, 0)
        self.list.add(self.box)

    def shown(self):
        system.probe(["sudosoc-theme", "programs"], self.fill)

    def fill(self, code, o):
        while self.rows.count():
            self.rows.takeAt(0).widget().deleteLater()
        for k, how, name in re.findall(r"^(\w+)=(\w+) (.+)$", o, re.M):
            if self.rows.count():
                self.rows.addWidget(rule())
            own = how == "plain"
            r = Row(name)
            r.set("off" if own else "ok", "Keeps the look it comes with." if own else SAYS.get(k, "Follows the theme."), "Follow the theme" if own else "Leave it as it comes",
                  lambda k=k, own=own, name=name: self.runner.run(["sudosoc-theme", "plain", k, "off" if own else "on"], "Changing it...", f"{name} {'follows the theme' if own else 'keeps its own look'} from its next start."))
            self.rows.addWidget(r)
