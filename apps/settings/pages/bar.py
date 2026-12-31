from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QCheckBox, QComboBox, QGridLayout, QHBoxLayout, QLabel, QSlider

import bar
from parts import Page, button
from sudosoc_skin import muted

SHOWS = (("word", "The word LOCKED or LAB", "The lamp itself is always there"), ("updates", "Updates that are waiting", "Checked once a day"),
         ("vpn", "My address while a VPN is on", "The one a target sees"), ("address", "My address always", ""), ("scope", "The scope", "While one is set"),
         ("load", "Processor and memory", ""), ("control", "The control centre", "Network, sound, light and power, instead of their icons in the tray"), ("notes", "The notification centre", "With the month and do not disturb"),
         ("menu", "Menus of the program in front", "File, Edit, View... on the bar"), ("seconds", "Seconds on the clock", ""))
CHOICES = (("stay", "It is", (("always", "always there"), ("behind", "behind windows that need the room"), ("auto", "hidden until I touch the top edge"))),
           ("look", "Background", (("adaptive", "clear, and solid under a maximised window"), ("solid", "solid"), ("clear", "clear"))),
           ("clock", "Clock", (("middle", "in the middle"), ("right", "at the right"))))


class Bar(Page):
    title, icon, about = "Bar", "preferences-desktop-taskbar", "The bar along the top: the lamp, the clock and what stands beside them"
    words = "panel top bar lamp locked lab clock tray height transparent address vpn updates menu"

    def build(self):
        c = self.card("The lamp", "Green is Locked, amber is Lab. Click it for the switch, the scope and your address; middle-click switches at once.")
        g = QGridLayout()
        g.setHorizontalSpacing(30)
        g.setVerticalSpacing(12)
        self.ticks = {}
        for i, (k, name, note) in enumerate(SHOWS):
            b = QCheckBox(name)
            b.setToolTip(note)
            b.clicked.connect(lambda on, k=k: self.told(bar.change(**{k: on})))
            self.ticks[k] = b
            g.addWidget(b, i // 2, i % 2)
        c.v.addLayout(g)
        c = self.card("The bar")
        self.lists = {}
        g = QGridLayout()
        g.setHorizontalSpacing(16)
        g.setVerticalSpacing(10)
        for i, (k, name, items) in enumerate(CHOICES):
            b = QComboBox()
            for _, t in items:
                b.addItem(t)
            b.activated.connect(lambda n, k=k, items=items: self.told(bar.change(**{k: items[n][0]})))
            self.lists[k] = (b, [x for x, _ in items])
            g.addWidget(QLabel(name), i, 0)
            g.addWidget(b, i, 1)
        g.setColumnStretch(2, 1)
        c.v.addLayout(g)
        self.float = QCheckBox("Apart from the edge of the screen")
        self.float.clicked.connect(lambda on: self.told(bar.change(float=on)))
        c.add(self.float)
        self.size, self.px = QSlider(Qt.Orientation.Horizontal), QLabel()
        self.size.setRange(24, 56)
        self.size.setFixedWidth(280)
        self.size.valueChanged.connect(lambda v: self.px.setText(f"{v} px"))
        self.size.sliderReleased.connect(lambda: self.told(bar.change(height=self.size.value())))
        h = QHBoxLayout()
        h.setSpacing(14)
        for w in (QLabel("Height"), self.size, self.px):
            h.addWidget(w)
        h.addStretch(1)
        c.v.addLayout(h)
        c.row(button("Back to what it came with", lambda: self.told(bar.change(**bar.FIRST))))
        n = muted("To move or remove single pieces, such as the tray, right-click the bar and choose Show Panel Configuration.", 12)
        n.setWordWrap(True)
        c.add(n)

    def told(self, ok):
        self.app.say("Changed." if ok else "The desktop did not answer.", "ok" if ok else "warn")
        self.shown()

    def shown(self):
        s = bar.state()
        self.setEnabled(s is not None)
        if s is None:
            self.app.say("There is no bar of ours on this desktop.", "warn")
            return
        for k, b in self.ticks.items():
            b.setChecked(s[k])
        for k, (b, ids) in self.lists.items():
            b.setCurrentIndex(ids.index(s[k]))
        self.float.setChecked(s["float"])
        self.size.setValue(int(s["height"]))
