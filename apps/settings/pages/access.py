import json
from functools import lru_cache

from PyQt6.QtCore import QRectF, QSize, Qt
from PyQt6.QtGui import QColor, QIcon, QPainter, QPen
from PyQt6.QtWidgets import QAbstractItemView, QComboBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QPushButton, QStyle, QStyledItemDelegate, QVBoxLayout, QWidget

import system
from parts import Page, button, rule
from sudosoc_skin import PAL, glyph, head_font, muted, pane

P = (("network", "nodes", "Internet and network", "Sends and receives, here and far away"), ("files", "folder", "Your files", "Reads and changes what is in your folders"), ("camera", "camera", "Camera", "Sees through it"),
     ("sound", "mic", "Sound and microphone", "Plays, and can listen"), ("usb", "chip", "USB devices", "Talks to what is plugged in, keys and boards too"), ("bluetooth", "bluetooth", "Bluetooth", "Finds and uses devices around"),
     ("admin", "shield", "Ask for the administrator", "May ask you for the password to change the system"), ("start", "power", "Start by itself", "Is there from the login on"))
KIND = {"linux": "Linux program", "flatpak": "Flatpak", "windows": "Windows program", "android": "Android app"}
WHAT = {"linux": "From {app}. A program like this may do all that you may. What it uses is read from what it was built with; what you switch off here is not there for it the next time it is started from the menu or the dock.",
        "flatpak": "A Flatpak says what it needs, and is held to that. What you switch off holds from its next start.", "windows": "It runs as you do, and sees your files as drive Z. What you switch off is not there for it at its next start.",
        "android": "Android keeps its own permissions and asks for each. They are in Android's settings."}


sign = lru_cache(None)(glyph)                  # drawn once, not at every move of the pointer


class Line(QStyledItemDelegate):
    """A program: its picture, its name, and a small sign for each permission."""
    H = 46

    def sizeHint(self, *_):
        return QSize(200, self.H)

    def paint(self, p, o, ix):
        a = ix.data(Qt.ItemDataRole.UserRole)
        p.save()
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        on, hot = bool(o.state & QStyle.StateFlag.State_Selected), bool(o.state & QStyle.StateFlag.State_MouseOver)
        p.translate(o.rect.x(), o.rect.y() + 1)
        w = o.rect.width()
        if on or hot:
            p.setBrush(QColor(PAL["sel" if on else "near"]))
            p.setPen(QPen(QColor(PAL["line" if on else "border"]), 1))
            p.drawPath(pane(w - 2, self.H - 2, "button"))
        QIcon.fromTheme(a["icon"], QIcon.fromTheme("application-x-executable")).paint(p, 10, 8, 28, 28)
        signs = [(g, k in a["blocked"]) for k, g, _, _ in P if k in a["uses"]]
        x = w - 12 - 22 * len(signs)
        p.setPen(QColor(PAL["seltext" if on else "text"]))
        p.setFont(head_font(10.5))
        p.drawText(QRectF(50, 0, x - 58, self.H - 2), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, p.fontMetrics().elidedText(a["name"], Qt.TextElideMode.ElideRight, int(x - 60)))
        for g, no in signs:
            p.setOpacity(.28 if no else .9)
            sign(g, 16, PAL["seltext"] if on else None).paint(p, x, 15, 16, 16)
            p.setOpacity(1)
            if no:
                p.setPen(QPen(QColor(PAL["error"]), 1.8))
                p.drawLine(x + 1, 30, x + 15, 15)
            x += 22
        p.restore()


class Access(Page):
    title, icon, about = "Programs and permissions", "preferences-security-apps", "What each program may reach, and taking some of it away"
    words = "application permissions camera microphone location files network privacy flatpak sandbox block allow apps"

    def build(self):
        self.all, self.now, self.perm = [], "", ""
        c = self.card("", "")
        g = QGridLayout()
        g.setSpacing(8)
        self.tabs = {}
        for i, (k, gl, n, _) in enumerate((("", "grid", "Every program", ""), *P)):
            b = QPushButton(n)
            b.setIcon(glyph(gl, 18))
            b.setIconSize(QSize(18, 18))
            b.setCheckable(True)
            b.setAutoExclusive(True)
            b.setAutoDefault(False)
            b.setChecked(not k)
            b.clicked.connect(lambda _=0, k=k: self.only(k))
            self.tabs[k] = (b, n)
            g.addWidget(b, i // 3, i % 3)
        for i in range(3):
            g.setColumnStretch(i, 1)
        c.v.addLayout(g)
        h = QHBoxLayout()
        self.find = QLineEdit()
        self.find.setPlaceholderText("Find a program")
        self.find.textChanged.connect(lambda: self.draw())
        self.kind, self.sort = QComboBox(), QComboBox()
        for n, v in (("All kinds", ""), ("Linux", "linux"), ("Flatpak", "flatpak"), ("Windows", "windows"), ("Android", "android"), ("With something blocked", "no")):
            self.kind.addItem(n, v)
        for n in ("By name", "Most permissions first"):
            self.sort.addItem(n)
        for w in (self.kind, self.sort):
            w.activated.connect(lambda _: self.draw())
        h.addWidget(self.find, 1)
        h.addWidget(self.kind)
        h.addWidget(self.sort)
        c.v.addLayout(h)
        h = QHBoxLayout()
        h.setSpacing(20)
        self.list = QListWidget()
        self.list.setItemDelegate(Line(self.list))
        self.list.setMouseTracking(True)
        self.list.setFrameShape(QFrame.Shape.NoFrame)
        self.list.setStyleSheet("QListWidget{background:transparent;}")
        self.list.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.list.setFixedHeight(520)
        self.list.currentItemChanged.connect(lambda i, _: i and self.show_(i.data(Qt.ItemDataRole.UserRole)))
        h.addWidget(self.list, 5)
        side = QWidget()
        self.side = QVBoxLayout(side)
        self.side.setContentsMargins(0, 0, 0, 0)
        self.side.setSpacing(0)
        h.addWidget(side, 6, Qt.AlignmentFlag.AlignTop)
        c.v.addLayout(h)

    def shown(self):
        system.probe(["sudosoc-access", "--json"], self.fill)

    def fill(self, c, o):
        try:
            self.all = json.loads(o)["programs"]
        except (ValueError, KeyError):
            self.app.say("The list of programs did not come.", "warn")
            return
        for k, (b, n) in self.tabs.items():
            b.setText(f"{n}   {len(self.all) if not k else sum(k in a['uses'] and k not in a['blocked'] for a in self.all)}")
        self.draw()

    def only(self, k):
        self.perm = k
        self.draw()

    def at(self, part):
        """"Programs and permissions#camera", or a program's name."""
        if part in self.tabs:
            self.tabs[part][0].click()
        else:
            self.find.setText(part)

    def draw(self):
        f, kind = self.find.text().lower(), self.kind.currentData()
        l = [a for a in self.all if (not self.perm or self.perm in a["uses"]) and f in a["name"].lower() and (not kind or a["kind"] == kind or kind == "no" and a["blocked"])]
        if self.sort.currentIndex():
            l.sort(key=lambda a: (-len(set(a["uses"]) - set(a["blocked"])), a["name"].lower()))
        self.list.blockSignals(True)
        self.list.clear()
        at = 0
        for i, a in enumerate(l):
            it = QListWidgetItem(a["name"])
            it.setData(Qt.ItemDataRole.UserRole, a)
            self.list.addItem(it)
            at = i if a["id"] == self.now else at
        self.list.blockSignals(False)
        self.clear()
        if l:
            self.list.setCurrentRow(at)
        else:
            self.side.addWidget(muted("No program here has that." if self.perm else "No program like that."))

    def clear(self):
        while self.side.count():
            w = self.side.takeAt(0).widget()
            if w:
                w.deleteLater()

    def show_(self, a):
        self.now = a["id"]
        self.clear()
        w = QWidget()
        h = QHBoxLayout(w)
        h.setContentsMargins(0, 0, 0, 8)
        h.setSpacing(14)
        pic = QLabel()
        pic.setPixmap(QIcon.fromTheme(a["icon"], QIcon.fromTheme("application-x-executable")).pixmap(QSize(48, 48)))
        h.addWidget(pic)
        v = QVBoxLayout()
        v.setSpacing(0)
        t = QLabel(a["name"])
        t.setFont(head_font(16))
        v.addWidget(t)
        v.addWidget(muted(KIND[a["kind"]], 12))
        h.addLayout(v, 1)
        self.side.addWidget(w)
        n = muted(WHAT[a["kind"]].format(app=f"the package {a['app']}" if a["app"] else "somewhere pacman does not know") if a["can"] or a["kind"] == "android" else "A part of the system. What it does needs all of this, so nothing can be taken from it.", 12)
        n.setWordWrap(True)
        self.side.addWidget(n)
        if a["kind"] == "android":
            self.side.addWidget(button("Open Android's settings", lambda: self.runner.run(["waydroid", "app", "intent", "android.settings.MANAGE_APPLICATIONS_SETTINGS"], "Opening...", "Open.")))
            return
        # What it has comes first, and what it shows no sign of after it.
        for k, gl, name, about in sorted(P, key=lambda p: p[0] not in a["uses"]):
            has, no, can = k in a["uses"], k in a["blocked"], k in a["can"]
            self.side.addWidget(rule())
            w = QWidget()
            h = QHBoxLayout(w)
            h.setContentsMargins(0, 7, 0, 7)
            h.setSpacing(12)
            pic = QLabel()
            pic.setPixmap(glyph(gl, 20, None if has and not no else PAL["muted"]).pixmap(QSize(20, 20)))
            h.addWidget(pic)
            v = QVBoxLayout()
            v.setSpacing(0)
            t = QLabel(name)
            t.setStyleSheet("" if has or no else f"color:{PAL['muted']}")
            v.addWidget(t)
            v.addWidget(muted("Blocked" if no else about if has else "No sign that it uses this", 12))
            h.addLayout(v, 1)
            if can:
                b = QPushButton("Allow" if no else "Block")
                b.setAutoDefault(False)
                b.setAccessibleName(f"{'Allow' if no else 'Block'} {name} for {a['name']}")
                b.clicked.connect(lambda _=0, k=k, no=no: self.runner.run(["sudosoc-access", "allow" if no else "block", a["id"], k], "Changing it...", f"{a['name']}: changed, from its next start."))
                h.addWidget(b)
            elif k == "start" and has:
                h.addWidget(button("At login", lambda: self.app.go("At login")))
            self.side.addWidget(w)
