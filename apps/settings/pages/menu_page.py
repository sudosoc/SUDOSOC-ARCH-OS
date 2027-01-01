from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QIcon, QPen
from PyQt6.QtWidgets import QCheckBox, QHBoxLayout, QLabel, QLineEdit, QMessageBox

import menu
from parts import Choices, Draft, Keys, Slide, button, wallpaper
from sudosoc_skin import PAL, glyph, head_font, pane

TITLE = (("title", "It shows", (("logo", "The logo"), ("user", "My name"), ("text", "Words of mine"), ("none", "Nothing"))), ("letters", "Size", (("small", "Small"), ("normal", "Normal"), ("large", "Large"))),
         ("effect", "Motion", (("none", "Still"), ("scan", "Scan"), ("type", "Typed"), ("decode", "Decoded"), ("glitch", "Glitch"), ("pulse", "Breathing"))))
LAYOUT = (("view", "Programs as", (("grid", "Pictures"), ("list", "Cards"))), ("start", "It opens on", (("all", "Everything"), ("pinned", "Pinned"), ("sudosoc", "SUDOSOC, the security tools"))))


class Menu(Draft):
    high = 250
    title, icon, about = "Menu", "sudosoc-app", "The menu at the top left: its title, its tabs, and how programs stand in it"
    words = "start menu launcher applications logo name title animation tabs categories offensive defensive forensics incident response tools"

    def build(self):
        c = self.card("The title", "What stands at the head of the menu.")
        self.head = Choices(TITLE, self.try_, 2)
        c.v.addLayout(self.head)
        h = QHBoxLayout()
        h.setSpacing(14)
        self.says, self.words_ = QLabel("The words"), QLineEdit()
        self.words_.setMaxLength(24)
        self.words_.setFixedWidth(280)
        self.words_.textEdited.connect(lambda t: self.try_("text", t.strip()))
        h.addWidget(self.says)
        h.addWidget(self.words_)
        h.addStretch(1)
        c.v.addLayout(h)
        self.again = QCheckBox("Again and again while the menu is open")
        self.again.clicked.connect(lambda on: self.try_("again", on))
        c.add(self.again)
        c = self.card("The menu")
        self.how = Choices(LAYOUT, self.try_, 2)
        c.v.addLayout(self.how)
        self.slides = {}
        for k, name, step in (("icon", "Icons", 8), ("width", "Width", 20), ("height", "Height", 20)):
            self.slides[k] = Slide(name, *menu.SPAN[k], lambda v, k=k: self.try_(k, v), step=step, live=True)
            c.v.addLayout(self.slides[k])
        self.counts = QCheckBox("How many there are, beside each tab")
        self.counts.clicked.connect(lambda on: self.try_("counts", on))
        c.add(self.counts)
        self.key = Keys("menu", self)
        c.row(self.key)
        c = self.card("Tabs", "Open the menu and choose Change this menu, at its bottom. There you make tabs and tabs inside tabs, name them, give them a picture, put programs and "
                      "security tools in them, order them, and hide the ones you do not use. Any program: right-click, Add to a tab.")
        c.row(button("The menu as it came", self.first, icon="undo"))

    def read(self):
        return menu.state()

    def write(self, ch):
        return menu.change(**ch)

    def controls(self, s):
        self.head.put(s)
        self.key.put()
        self.how.put(s)
        self.words_.setText(s["text"])
        self.again.setChecked(s["again"])
        self.counts.setChecked(s["counts"])
        for k, w in self.slides.items():
            w.put(s[k])

    def look(self):
        super().look()
        for w in (self.says, self.words_):
            w.setVisible(self.draft.get("title") == "text")

    def draw(self, p, w, h, d):
        """The menu at the left of a small screen, in its own proportions."""
        p.drawPixmap(0, 0, wallpaper(w, h))
        k = min((h - 30) / 720, .4)             # a screen of 1080 lines, and the bar
        W, H = d["width"] * k, min(h - 34, d["height"] * k)
        f = QColor(PAL["bg"])
        f.setAlphaF(.86)
        p.setPen(QPen(QColor(PAL["border"]), 1))
        p.setBrush(f)
        p.save()
        p.translate(14, 5)
        p.drawPath(pane(w - 28, 15, 5))
        p.translate(0, 21)
        p.drawPath(pane(int(W), int(H), 9))
        p.setClipPath(pane(int(W), int(H), 9))
        side = W * .27
        p.fillRect(QRectF(side, 10, 1, H - 20), QColor(PAL["border"]))
        face = lambda px, b=False: self.face(p, px, b)
        t = {"logo": "SUDOSOC", "user": __import__("getpass").getuser(), "text": d["text"] or "...", "none": ""}[d["title"]]
        face({"small": 10, "normal": 13, "large": 17}[d["letters"]], True)
        p.setPen(QColor(PAL["text"]))
        p.drawText(QRectF(10, 6, side - 14, 24), Qt.AlignmentFlag.AlignVCenter, t if d["effect"] != "decode" else t[:max(1, len(t) // 2)] + "#%$&?*"[:len(t) - len(t) // 2])
        if d["effect"] in ("scan", "type") and t:
            x = 12 + p.fontMetrics().horizontalAdvance(t)
            p.fillRect(QRectF(x if d["effect"] == "type" else 10 + (x - 10) / 2, 10, 2, 16), QColor(PAL["line"]))
        face(9)
        now = {"all": 1, "pinned": 0, "sudosoc": 2}[d["start"]]
        for i, (g, n, c) in enumerate((("pin", "Pinned", 6), ("grid", "Everything", 84), ("shield", "SUDOSOC", 460), ("penguin", "Linux", 71), ("windows", "Windows", 3), ("android", "Android", 9))):
            y = 34 + i * 19
            if y + 18 > H:
                break
            if i == now:
                p.setBrush(QColor(PAL["sel"]))
                p.setPen(QPen(QColor(PAL["line"]), 1))
                p.drawRoundedRect(QRectF(6, y, side - 12, 17), 5, 5)
            glyph(g, 11).paint(p, 11, int(y + 3), 11, 11)
            p.setPen(QColor(PAL["text"]))
            p.drawText(QRectF(27, y, side - 30, 17), Qt.AlignmentFlag.AlignVCenter, n)
            if d["counts"]:
                p.setPen(QColor(PAL["muted"]))
                p.drawText(QRectF(6, y, side - 18, 17), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight, str(c))
        p.setBrush(QColor(PAL["surface"]))
        p.setPen(QPen(QColor(PAL["line"]), 1))
        p.drawRoundedRect(QRectF(side + 10, 9, W - side - 20, 17), 6, 6)
        icons = ("org.kde.dolphin", "firefox", "sudosoc-terminal", "org.kde.kate", "sudosoc-arsenal", "sudosoc-settings", "org.kde.gwenview", "org.kde.okular", "libreoffice-writer", "gimp", "obs", "org.kde.ark")
        names = ("Dolphin", "Firefox", "Terminal", "Kate", "Arsenal", "Settings", "Gwenview", "Okular", "Writer", "GIMP", "OBS", "Ark")
        s = d["icon"] * k
        face(8)
        if d["view"] == "grid":
            cell, high = max(s + 26, 50), s + 26
            cols = max(1, int((W - side - 16) // cell))
            for i in range(60):
                x, y = side + 8 + i % cols * cell, 34 + i // cols * high
                if y > H:
                    break
                n = i % len(icons)
                QIcon.fromTheme(icons[n]).paint(p, int(x + (cell - s) / 2), int(y + 3), int(s), int(s))
                p.setPen(QColor(PAL["text"]))
                p.drawText(QRectF(x, y + s + 5, cell, 12), Qt.AlignmentFlag.AlignHCenter, names[n])
        else:
            cw, high = (W - side - 22) / 2, max(s + 8, 24)
            for i in range(40):
                x, y = side + 9 + i % 2 * (cw + 5), 33 + i // 2 * (high + 4)
                if y > H:
                    break
                n = i % len(icons)
                p.setBrush(QColor(PAL["surface2"]))
                p.setPen(QPen(QColor(PAL["border"]), 1))
                p.drawRoundedRect(QRectF(x, y, cw, high), 5, 5)
                QIcon.fromTheme(icons[n]).paint(p, int(x + 5), int(y + (high - s) / 2), int(s), int(s))
                p.setPen(QColor(PAL["text"]))
                p.drawText(QRectF(x + s + 11, y, cw - s - 12, high), Qt.AlignmentFlag.AlignVCenter, names[n])
        p.restore()

    def face(self, p, px, bold=False):
        f = QFont(head_font(10.5))
        f.setPixelSize(px)
        f.setBold(bold)
        p.setFont(f)

    def first(self):
        if QMessageBox.question(self, "The menu", "Put the menu back to what it came with? Your own tabs go. What you pinned stays.") == QMessageBox.StandardButton.Yes:
            ok = menu.change(**menu.FIRST, tabs="", hidden=[], rail=[], open=[], mine=False)
            self.app.say("The menu is as it came." if ok else "The desktop did not answer.", "ok" if ok else "warn")
            self.draft = dict(self.kept)
            self.shown()
