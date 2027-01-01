from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QIcon, QPen
from PyQt6.QtWidgets import QCheckBox, QGridLayout

import bar
from parts import Choices, Draft, Slide, button, wallpaper
from sudosoc_skin import PAL, glyph, head_font, muted, pane

SHOWS = (("word", "The word LOCKED or LAB", "The lamp itself is always there"), ("updates", "Updates that are waiting", "Checked once a day"),
         ("vpn", "My address while a VPN is on", "The one a target sees"), ("address", "My address always", ""), ("scope", "The scope", "While one is set"),
         ("load", "Processor and memory", ""), ("control", "The control centre", "Network, sound, light and power, instead of their icons in the tray"), ("notes", "The notification centre", "With the month and do not disturb"),
         ("menu", "Menus of the program in front", "File, Edit, View... on the bar"), ("seconds", "Seconds on the clock", ""))
CHOICES = (("stay", "It is", (("always", "always there"), ("behind", "behind windows that need the room"), ("auto", "hidden until I touch the top edge"))),
           ("look", "Background", (("adaptive", "clear, and solid under a maximised window"), ("solid", "solid"), ("clear", "clear"))),
           ("clock", "Clock", (("middle", "in the middle"), ("right", "at the right"))))
RUNS = (("run", "They look like", (("icons", "pictures, with a stroke under the one in front"), ("names", "pictures and names"), ("pills", "pictures and names, each on a plate"), ("dots", "dots, and the name of the one in front"))),
        ("only", "Show", (("all", "everything that is open"), ("away", "only what I put away"))))
OPEN = (("org.kde.dolphin", "Dolphin", False), ("sudosoc-terminal", "Terminal", True), ("firefox", "Firefox", False), ("org.kde.kate", "Kate", None))


class Bar(Draft):
    title, icon, about = "Bar", "preferences-desktop-taskbar", "The bar along the top: what is running, the lamp, the clock and what stands beside them"
    words = "panel top bar lamp locked lab clock tray height transparent address vpn updates menu running programs taskbar windows minimised"
    high = 150

    def build(self):
        c = self.card("What is running", "Every open window has a place on the bar, and so has one you put away. Click to bring it up, click again to put it away, middle-click to close it.")
        self.running = QCheckBox("Show what is running")
        self.running.clicked.connect(lambda on: self.try_("running", on))
        c.add(self.running)
        self.runs = Choices(RUNS, self.try_)
        c.v.addLayout(self.runs)
        self.group, self.here = QCheckBox("The windows of one program together"), QCheckBox("Only those of this workspace")
        self.group.clicked.connect(lambda on: self.try_("group", on))
        self.here.clicked.connect(lambda on: self.try_("here", on))
        c.row(self.group, self.here)
        c = self.card("The bar")
        self.lists = Choices(CHOICES, self.try_)
        c.v.addLayout(self.lists)
        self.float = QCheckBox("Apart from the edge of the screen")
        self.float.clicked.connect(lambda on: self.try_("float", on))
        c.add(self.float)
        self.size = Slide("Height", 24, 56, lambda v: self.try_("height", v), live=True)
        c.v.addLayout(self.size)
        c = self.card("What stands on it", "Green is Locked, amber is Lab. Click the lamp for the switch, the scope and your address; middle-click switches at once.")
        g = QGridLayout()
        g.setHorizontalSpacing(30)
        g.setVerticalSpacing(12)
        self.ticks = {}
        for i, (k, name, note) in enumerate(SHOWS):
            b = QCheckBox(name)
            b.setToolTip(note)
            b.clicked.connect(lambda on, k=k: self.try_(k, on))
            self.ticks[k] = b
            g.addWidget(b, i // 2, i % 2)
        c.v.addLayout(g)
        c.row(button("As it came", self.first))
        n = muted("To move or remove single pieces, such as the tray, right-click the bar and choose Show Panel Configuration.", 12)
        n.setWordWrap(True)
        c.add(n)

    def first(self):
        self.draft = {**self.draft, **bar.FIRST}
        self.controls(self.draft)
        self.look()

    def read(self):
        return bar.state()

    def write(self, ch):
        ch.pop("lamp", None)
        return bar.change(**ch)

    def controls(self, d):
        for k, b in self.ticks.items():
            b.setChecked(d[k])
        self.lists.put(d)
        self.runs.put(d)
        for k, b in (("float", self.float), ("running", self.running), ("group", self.group), ("here", self.here)):
            b.setChecked(d[k])
        self.size.put(d["height"])

    def look(self):
        super().look()
        for w in (*(b for b, _ in self.runs.lists.values()), self.group, self.here):
            w.setEnabled(self.draft.get("running", True))

    def draw(self, p, w, h, d):
        """The top of the screen at its true size, from both ends."""
        pic = wallpaper(w, h)
        p.drawPixmap(0, 0, pic)
        gap, H = 8 if d["float"] else 0, d["height"]
        if d["stay"] == "auto":
            p.setOpacity(.55)
        f = QColor(PAL["bg"])
        f.setAlphaF({"solid": 1, "clear": .55}.get(d["look"], .74))
        p.save()
        p.translate(gap, gap)
        p.setBrush(f)
        p.setPen(QPen(QColor(PAL["border"]), 1))
        p.drawPath(pane(w - 2 * gap, H, 12 if d["float"] else .01))
        p.restore()
        mid, x, s = gap + H / 2, gap + 12, max(16, min(20, H * .56))
        words = lambda t, x, c="text", size=12: self.put_words(p, t, x, mid, c, size)
        QIcon.fromTheme("sudosoc").paint(p, int(x), int(mid - H * .33), int(H * .66), int(H * .66))
        x += H * .66 + 12
        if d["running"]:
            for icon, name, state in OPEN:
                if d["only"] == "away" and state is not None:
                    continue
                front, away = state is True, state is None
                if d["run"] == "dots":
                    p.setPen(QPen(QColor(PAL["muted"]), 1.5) if away else Qt.PenStyle.NoPen)
                    p.setBrush(QColor(PAL["line"]) if front else Qt.BrushStyle.NoBrush if away else QColor(PAL["muted"]))
                    p.drawRoundedRect(QRectF(x, mid - (8 if front else 4), 4 if front else 8, 16 if front else 8), 2 if front else 4, 2 if front else 4)
                    x += 12 if front else 16
                    if front:
                        x = words(name, x, size=11) + 12
                    continue
                named = d["run"] in ("names", "pills")
                p.setFont(self.face(11))
                wide = s + 14 + (p.fontMetrics().horizontalAdvance(name) + 12 if named else 0)
                if front or d["run"] == "pills":
                    p.setBrush(QColor(PAL["sel" if front else "surface2"]))
                    p.setPen(QPen(QColor(PAL["line" if front else "border"]), 1))
                    p.drawRoundedRect(QRectF(x, gap + 3, wide, H - 6), min(9, H / 2 - 3), min(9, H / 2 - 3))
                p.setOpacity(.5 if away else p.opacity())
                QIcon.fromTheme(icon, QIcon.fromTheme("application-x-executable")).paint(p, int(x + 7), int(mid - s / 2 - (0 if named else 1)), int(s), int(s))
                p.setOpacity(.55 if d["stay"] == "auto" else 1)
                if named:
                    words(name, x + s + 13, "seltext" if front else "muted" if away else "text", 11)
                else:
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(QColor(PAL["line" if front else "muted" if away else "text"]))
                    n = 14 if front else 3
                    p.drawRoundedRect(QRectF(x + wide / 2 - n / 2, gap + H - 5, n, 3), 1.5, 1.5)
                x += wide + (5 if d["run"] == "pills" else 2)
            x += 8
        if d["menu"] and x < w * .36:
            for t in ("File", "Edit", "View"):
                x = words(t, x, size=11) + 14
        # from the other end
        r = w - gap - 14
        time = "Fri 1 Jan  10:42" + (":07" if d["seconds"] else "")
        if d["clock"] == "right":
            r = self.put_words(p, time, r, mid, "text", 13, True) - 14
        for k, g in (("notes", "bell"), ("control", "volume"), ("control", "wifi")):
            if d[k]:
                glyph(g, int(s)).paint(p, int(r - s), int(mid - s / 2), int(s), int(s))
                r -= s + 12
        if not d["control"]:
            for g in ("volume", "nodes", "battery"):
                glyph(g, int(s), PAL["muted"]).paint(p, int(r - s), int(mid - s / 2), int(s), int(s))
                r -= s + 8
        for on, t, c in ((d["updates"], "3", "muted"), (d["load"], "12%   3.4 GB", "muted"), (d["vpn"] or d["address"], ("VPN  " if d["vpn"] else "") + "10.10.14.7", "success" if d["vpn"] else "muted"), (d["scope"], "10.10.14.0/24", "text"), (d["word"], "Locked", "text")):
            if on and r > w * .5:
                r = self.put_words(p, t, r, mid, c, 11, True) - 12
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(PAL["success"]))
        p.save()
        p.translate(r - 6, mid)
        p.shear(-.34, 0)
        p.drawRect(QRectF(-3, -7.5, 6, 15))
        p.restore()
        if d["clock"] == "middle":
            p.setFont(self.face(13))
            words(time, w / 2 - p.fontMetrics().horizontalAdvance(time) / 2, size=13)

    def face(self, px):
        f = QFont(head_font(10.5))
        f.setPixelSize(px)
        return f

    def put_words(self, p, t, x, mid, c, size, right=False):
        """Returns where it ends, or where it begins when it is set from the right."""
        p.setFont(self.face(size))
        p.setPen(QColor(PAL[c]))
        n = p.fontMetrics().horizontalAdvance(t)
        p.drawText(QRectF(x - n if right else x, mid - 14, n + 2, 28), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, t)
        return x - n if right else x + n
