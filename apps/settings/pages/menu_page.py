from PyQt6.QtWidgets import QCheckBox, QHBoxLayout, QLabel, QLineEdit, QMessageBox

import menu
from parts import Choices, Keys, Page, Slide, button

TITLE = (("title", "It shows", (("logo", "The logo"), ("user", "My name"), ("text", "Words of mine"), ("none", "Nothing"))), ("letters", "Size", (("small", "Small"), ("normal", "Normal"), ("large", "Large"))),
         ("effect", "Motion", (("none", "Still"), ("scan", "Scan"), ("type", "Typed"), ("decode", "Decoded"), ("glitch", "Glitch"), ("pulse", "Breathing"))))
LAYOUT = (("view", "Programs as", (("grid", "Pictures"), ("list", "Cards"))), ("start", "It opens on", (("all", "Everything"), ("pinned", "Pinned"), ("sudosoc", "SUDOSOC, the security tools"))))


class Menu(Page):
    title, icon, about = "Menu", "sudosoc-app", "The menu at the top left: its title, its tabs, and how programs stand in it"
    words = "start menu launcher applications logo name title animation tabs categories offensive defensive forensics incident response tools"

    def build(self):
        c = self.card("The title", "What stands at the head of the menu.")
        self.top = Choices(TITLE, self.set_, 2)
        c.v.addLayout(self.top)
        h = QHBoxLayout()
        h.setSpacing(14)
        self.says, self.words_ = QLabel("The words"), QLineEdit()
        self.words_.setMaxLength(24)
        self.words_.setFixedWidth(280)
        self.words_.editingFinished.connect(lambda: self.words_.isModified() and self.set_("text", self.words_.text().strip()))
        h.addWidget(self.says)
        h.addWidget(self.words_)
        h.addStretch(1)
        c.v.addLayout(h)
        self.again = QCheckBox("Again and again while the menu is open")
        self.again.clicked.connect(lambda on: self.set_("again", on))
        c.add(self.again)
        c = self.card("The menu")
        self.how = Choices(LAYOUT, self.set_, 2)
        c.v.addLayout(self.how)
        self.slides = {}
        for k, name, step in (("icon", "Icons", 8), ("width", "Width", 20), ("height", "Height", 20)):
            self.slides[k] = Slide(name, *menu.SPAN[k], lambda v, k=k: self.set_(k, v), step=step)
            c.v.addLayout(self.slides[k])
        self.counts = QCheckBox("How many there are, beside each tab")
        self.counts.clicked.connect(lambda on: self.set_("counts", on))
        c.add(self.counts)
        self.key = Keys("menu", self)
        c.row(self.key)
        c = self.card("Tabs", "Open the menu and choose Change this menu, at its bottom. There you make tabs and tabs inside tabs, name them, give them a picture, put programs and "
                      "security tools in them, order them, and hide the ones you do not use. Any program: right-click, Add to a tab.")
        c.row(button("The menu as it came", self.reset, icon="undo"))

    def set_(self, k, v):
        ok = menu.change(**{k: v})
        self.app.say("Changed." if ok else "The desktop did not answer.", "ok" if ok else "warn")
        self.shown()

    def shown(self):
        s = menu.state()
        self.setEnabled(s is not None)
        if s is None:
            self.app.say("There is no menu of ours on this desktop.", "warn")
            return
        self.top.put(s)
        self.key.put()
        self.how.put(s)
        self.words_.setText(s["text"])
        for w in (self.says, self.words_):
            w.setVisible(s["title"] == "text")
        self.again.setChecked(s["again"])
        self.counts.setChecked(s["counts"])
        for k, w in self.slides.items():
            w.put(s[k])

    def reset(self):
        if QMessageBox.question(self, "The menu", "Put the menu back to what it came with? Your own tabs go. What you pinned stays.") == QMessageBox.StandardButton.Yes:
            ok = menu.change(**menu.FIRST, tabs="", hidden=[], rail=[], open=[], mine=False)
            self.app.say("The menu is as it came." if ok else "The desktop did not answer.", "ok" if ok else "warn")
            self.shown()
