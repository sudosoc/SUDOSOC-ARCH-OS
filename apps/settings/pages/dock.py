from PyQt6.QtCore import QRectF, QSize, Qt
from PyQt6.QtGui import QColor, QIcon, QPen
from PyQt6.QtWidgets import QAbstractItemView, QCheckBox, QFrame, QGridLayout, QListWidget, QListWidgetItem, QMessageBox

import dock
from parts import Choices, Draft, Keys, Slide, button, choose_glyph, wallpaper
from sudosoc_skin import PAL, glyph, muted, pane

HOW = (("behind", "steps behind windows that need the room"), ("auto", "hidden until I touch the bottom edge, in the middle"), ("always", "always there; windows stop above it"))
LOOK = (("shape", "Shape", (("round", "Round corners"), ("pill", "Round ends"), ("flat", "Flat, no edge"), ("line", "Only a red line"), ("bare", "Nothing, icons alone"))),
        ("tint", "Colour", (("theme", "Of the theme"), ("ink", "Black"), ("deep", "Dark blue"), ("blood", "Dark red"))),
        ("mark", "What is running", (("line", "A line under it"), ("frame", "A frame around it"), ("block", "A red block behind it"), ("none", "Nothing"))),
        ("side", "Place", (("middle", "In the middle"), ("left", "At the left"), ("right", "At the right"))),
        ("gap", "Between icons", ((0, "Close"), (1, "Normal"), (2, "Wide"), (3, "Very wide"))))
PIECES = (("drawer", "The drawer and its button", "Stretches the dock into every program"), ("plus", "The + at the end", "Adds programs, folders and actions"), ("trash", "Trash", ""),
          ("windows", "List of open windows", ""), ("desktops", "Desktops", ""), ("clock", "A clock", ""))
BUTTON = (("where", "The button stands", (("among", "Among the programs: drag it anywhere"), ("first", "At the left end"), ("last", "At the right end"))),
          ("face", "It is", (("plate", "On a plate"), ("bare", "Bare, the picture alone"), ("full", "On red"))))
SHOW = (("behind", "The screen behind", (("dim", "Goes darker"), ("blur", "Goes out of focus"), ("deep", "Goes away"), ("clear", "Stays as it is"))),
        ("body", "The drawer is", (("solid", "Solid"), ("glass", "Dark glass"), ("frost", "Clear glass, with a bright edge"))))
DRAWER = (("open", "It opens on", (("folders", "Folders"), ("all", "Every program, A to Z"))), ("motion", "It comes", (("stretch", "Stretching out of the dock"), ("rise", "Rising from below"), ("none", "At once"))))
KEY = Qt.ItemDataRole.UserRole


class Dock(Draft):
    high = 160
    title, icon, about = "Dock", "preferences-desktop-taskbar", "What is on the dock, how it looks, and the drawer of programs in it"
    words = "taskbar panel pin shortcut action icons bottom bar hide auto-hide launcher add drawer folders apps shape colour round transparent trash"

    def build(self):
        c = self.card("What is on it", "Drag to change the order. Double-click one to change its name, picture or command.")
        self.list = QListWidget()
        self.list.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.list.setFrameShape(QFrame.Shape.NoFrame)
        self.list.setIconSize(QSize(30, 30))
        self.list.model().rowsMoved.connect(self.moved)
        self.list.currentRowChanged.connect(self.can)
        self.list.itemDoubleClicked.connect(lambda _: self.edit())
        c.add(self.list)
        self.up, self.down = button("Move left", lambda: self.shift(-1), icon="left"), button("Move right", lambda: self.shift(1), icon="right")
        self.change_, self.gone = button("Name, picture, command", self.edit, icon="edit"), button("Take off", self.remove, icon="cancel")
        c.row(button("Add a program", lambda: self.pick("program"), True, "plus"), button("Folder or file", lambda: self.pick("file"), icon="folder"), button("Action", lambda: self.pick("action"), icon="bolt"))
        c.row(self.up, self.down, self.change_, self.gone)
        c.add(muted("Beside the programs"))
        g, self.ticks = QGridLayout(), {}
        g.setVerticalSpacing(10)
        for i, (k, name, note) in enumerate(PIECES):
            b = QCheckBox(name)
            b.setToolTip(note)
            b.clicked.connect(lambda on, k=k: self.try_("piece " + k, on))
            self.ticks[k] = b
            g.addWidget(b, i // 3, i % 3)
        c.v.addLayout(g)

        c = self.card("How it looks")
        self.style_ = Choices(LOOK, self.try_, 2)
        c.v.addLayout(self.style_)
        self.solid = Slide("How solid", 0, 100, lambda v: self.try_("solid", v), " %", live=True)
        self.size = Slide("Size", 44, 96, lambda v: self.try_("size", v), live=True)
        c.v.addLayout(self.solid)
        c.v.addLayout(self.size)
        self.float, self.wide = QCheckBox("Apart from the edge of the screen"), QCheckBox("From one side of the screen to the other")
        self.float.clicked.connect(lambda on: self.try_("float", on))
        self.wide.clicked.connect(lambda on: self.try_("wide", on))
        c.row(self.float, self.wide)
        self.how = Choices((("hide", "It is", HOW),), self.try_)
        c.v.addLayout(self.how)

        c = self.held = self.card("The button of the drawer", "Among the programs it is one of them, so it is dragged like them, here or on the dock itself.")
        self.where = Choices(BUTTON, self.try_, 2)
        c.v.addLayout(self.where)
        self.key = Keys("drawer", self)
        c.row(button("Another picture...", self.glyph, icon="image"), self.key)
        c = self.drawn = self.card("The drawer", "Drag a program onto another there to make a folder; right-click for the rest.")
        self.open = Choices(DRAWER, self.try_, 2)
        c.v.addLayout(self.open)
        self.show_ = Choices(SHOW, self.try_, 2)
        c.v.addLayout(self.show_)
        self.fill_ = QCheckBox("Over the whole screen")
        self.fill_.clicked.connect(lambda on: self.try_("fill", on))
        c.add(self.fill_)
        self.slides = {}
        for k, name, a, b, step in (("icon", "Icons", 40, 96, 4), ("wide", "Width", 640, 1900, 20), ("tall", "Height", 420, 1040, 20)):
            self.slides[k] = Slide(name, a, b, lambda v, k=k: self.try_("d " + k, v), step=step, live=True)
            c.v.addLayout(self.slides[k])
        self.often, self.tools = QCheckBox("What I use often, at the top"), QCheckBox("Security tools")
        for k, b in (("often", self.often), ("tools", self.tools)):
            b.clicked.connect(lambda on, k=k: self.try_(k, on))
        c.row(self.often, self.tools)
        c.row(button("Folders as they came", self.unfold, icon="undo"))
        c = self.card()
        c.row(button("Everything on this page back to what it came with", self.first, icon="undo"))

    def told(self, ok, then=True):
        """What is on the dock changes at once: it is put there by hand."""
        self.app.say("Changed." if ok else "The desktop did not answer.", "ok" if ok else "warn")
        new = (dock.state() or {}).get("items")
        if new is not None:
            self.kept["items"] = self.draft["items"] = tuple(new)
            if then:
                self.fill(new)
            self.look()

    def items(self):
        return [self.list.item(i).data(KEY) for i in range(self.list.count())]

    def read(self):
        s = dock.state()
        if s is None:
            return None
        self.fill(s["items"])
        own = dock.drawer() or {}
        there = dock.pieces() or {}
        return {"items": tuple(s["items"]), "hide": s["hide"], "size": s["size"], **{k: v for k, v in dock.style().items() if k in dock.PLAIN}, **(dock.stand() or {}), **{"piece " + k: there.get(k) is not None for k in self.ticks},
                **({"where": dock.button() or "among", **{("d " + k if k in self.slides else k): v for k, v in own.items()}} if own else {})}

    def fill(self, items):
        at = self.list.currentRow()
        dock.label.all = None
        self.list.clear()
        for i in items:
            name, icon = dock.label(i)
            it = QListWidgetItem(QIcon(icon) if icon.startswith("/") else QIcon.fromTheme(icon, QIcon.fromTheme("application-x-executable")), name)
            it.setData(KEY, i)
            it.setSizeHint(QSize(0, 42))
            self.list.addItem(it)
        self.list.setFixedHeight(42 * max(1, self.list.count()) + 8)
        self.list.setCurrentRow(min(at, self.list.count() - 1))
        self.can()

    def controls(self, d):
        self.style_.put(d)
        self.solid.put(d["solid"])
        self.size.put(d["size"])
        self.how.put(d)
        self.float.setChecked(bool(d.get("float")))
        self.wide.setChecked(bool(d.get("wide")))
        for k, b in self.ticks.items():
            b.setChecked(d["piece " + k])
        own = "glyph" in d
        self.drawn.setEnabled(own)
        self.held.setEnabled(own)
        if own:
            self.where.put(d)
            self.key.put()
            self.show_.put(d)
            self.fill_.setChecked(d["fill"])
            self.open.put(d)
            for k, w in self.slides.items():
                w.put(d["d " + k])
            self.often.setChecked(d["often"])
            self.tools.setChecked(d["tools"])

    def write(self, ch):
        ok = True
        look, stand, own = {k: v for k, v in ch.items() if k in dock.PLAIN}, {k: v for k, v in ch.items() if k in dock.STAND}, {k.removeprefix("d "): v for k, v in ch.items() if k.removeprefix("d ") in dock.DRAWER}
        for k, v in ch.items():
            if k.startswith("piece "):
                ok &= bool(dock.piece(k[6:], v))
        if stand:
            ok &= bool(dock.stand(**stand))
        if "size" in ch:
            ok &= dock.size(ch["size"])
        if "hide" in ch:
            ok &= dock.hide(ch["hide"])
        if own:
            ok &= bool(dock.drawer(**own))
        if "where" in ch:
            ok &= bool(dock.button(ch["where"]))
        if look:                                # last: it makes the desktop draw everything again
            ok &= dock.restyle(**look)
        return ok

    def draw(self, p, w, h, d):
        """The foot of the screen, at the dock's true size."""
        p.drawPixmap(0, 0, wallpaper(w, h))
        H = d["size"]
        gap = 8 if d.get("float") else 0
        s, step = H * .62, H * .62 + 6 + int(d.get("gap", 1)) * 7
        items = [dock.label(i)[1] for i in d["items"]]
        ends = [g for k, g in (("piece windows", "layers"), ("piece desktops", "grid"), ("piece trash", "trash"), ("piece plus", "plus")) if d.get(k)]
        W = min(w - 2 * gap, 20 + step * len(items) + 34 * len(ends) + (70 if d.get("piece clock") else 0))
        if d.get("wide"):
            W = w - 2 * gap
        x = {"left": gap, "right": w - gap - W}.get(d.get("side"), (w - W) / 2)
        y = h - H - gap
        if d["hide"] == "auto":
            p.setOpacity(.5)
        shape, tint = d["shape"], d["tint"]
        f = QColor({"theme": PAL["bg"], "ink": "#050608", "deep": PAL.get("deep", PAL["bg"]), "blood": PAL["sel"]}[tint])
        f.setAlphaF(d["solid"] / 100)
        p.save()
        p.translate(x, y)
        if shape in ("round", "pill", "flat"):
            p.setBrush(f)
            p.setPen(Qt.PenStyle.NoPen if shape == "flat" else QPen(QColor(PAL["border"]), 1))
            p.drawPath(pane(int(W), int(H), {"round": 20, "pill": min(24, H / 2)}.get(shape, .01)))
        elif shape == "line":
            p.fillRect(QRectF(0, H - 2, W, 2), QColor(PAL["line"]))
        at = (W - step * len(items) - 34 * len(ends) - (70 if d.get("piece clock") else 0)) / 2 + (step - s) / 2
        for n, icon in enumerate(items):
            on = n in (1, 2)
            if on and d["mark"] in ("frame", "block"):
                p.setBrush(QColor(PAL["sel"]) if d["mark"] == "block" else QColor(PAL["surface2"]))
                p.setPen(QPen(QColor(PAL["line"] if n == 2 else PAL["border"]), 1.2))
                p.drawRoundedRect(QRectF(at - 4, (H - s) / 2 - 4, s + 8, s + 8), 9, 9)
            if icon == "sudosoc-drawer" or "drawer-" in icon:
                self.button(p, at, (H - s) / 2, s, d)
            else:
                (QIcon(icon) if icon.startswith("/") else QIcon.fromTheme(icon, QIcon.fromTheme("application-x-executable"))).paint(p, int(at), int((H - s) / 2), int(s), int(s))
            if on and d["mark"] == "line":
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(PAL["line"] if n == 2 else PAL["muted"]))
                p.drawRoundedRect(QRectF(at + s * .25, H - 5, s * .5, 3), 1.5, 1.5)
            at += step
        for g in ends:
            glyph(g, 18).paint(p, int(at + 4), int(H / 2 - 9), 18, 18)
            at += 34
        if d.get("piece clock"):
            p.setPen(QColor(PAL["text"]))
            p.drawText(QRectF(at, 0, 66, H), Qt.AlignmentFlag.AlignCenter, "10:42")
        p.restore()

    def button(self, p, x, y, s, d):
        face, g = d.get("face", "plate"), d.get("glyph", "mark")
        if face != "bare":
            p.setBrush(QColor(PAL["accent"] if face == "full" else PAL["surface2"]))
            p.setPen(QPen(QColor(PAL["line"] if face == "full" else PAL["border"]), 1))
            p.drawRoundedRect(QRectF(x + 1, y + 1, s - 2, s - 2), s * .25, s * .25)
        k = s * (.86 if face == "bare" else .6)
        r = (int(x + (s - k) / 2), int(y + (s - k) / 2), int(k), int(k))
        (QIcon(g) if g.startswith("/") else glyph(g, int(k), "#FFFFFF" if face == "full" else None)).paint(p, *r)

    def can(self, *_):
        r = self.list.currentRow()
        self.up.setEnabled(r > 0)
        self.down.setEnabled(0 <= r < self.list.count() - 1)
        self.gone.setEnabled(r >= 0)
        self.change_.setEnabled(r >= 0 and self.list.item(r).data(KEY).startswith("applications:"))

    def moved(self, *_):
        self.told(dock.put(self.items()), False)

    def shift(self, d):
        r = self.list.currentRow()
        it = self.list.takeItem(r)
        self.list.insertItem(r + d, it)
        self.list.setCurrentRow(r + d)
        self.moved()

    def edit(self):
        import entry_editor
        it = self.list.currentItem()
        i = it.data(KEY).removeprefix("applications:") if it else ""
        if i and not i.startswith("preferred:") and entry_editor.find(i)[0] and entry_editor.Editor(i, self).exec():
            self.told(True)

    def remove(self):
        it = self.list.currentItem()
        if it:
            self.told(dock.remove([it.data(KEY)]))

    def pick(self, kind):
        if dock.pick(kind, self):
            self.told(True)

    def glyph(self):
        g = choose_glyph(self, self.draft.get("glyph", dock.DRAWER["glyph"]))
        if g:
            self.try_("glyph", g)

    def unfold(self):
        if QMessageBox.question(self, "The drawer", "Put every program back in the folder for its kind, and take away the folders you made?") == QMessageBox.StandardButton.Yes:
            self.told(dock.drawer(folders="", hidden=[], used=""))

    def first(self):
        if QMessageBox.question(self, "The dock", "Put the dock back to what it came with? What you added is taken off it, not uninstalled.") == QMessageBox.StandardButton.Yes:
            ok = dock.as_it_came()
            self.draft = dict(self.kept)
            self.app.say("The dock is as it came." if ok else "The desktop did not answer.", "ok" if ok else "warn")
            self.shown()
