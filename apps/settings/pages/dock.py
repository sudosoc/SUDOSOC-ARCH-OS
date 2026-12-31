from PyQt6.QtCore import QSize, Qt
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QAbstractItemView, QCheckBox, QFrame, QGridLayout, QListWidget, QListWidgetItem, QMessageBox

import dock
from parts import Choices, Keys, Page, Slide, button, choose_glyph
from sudosoc_skin import muted

HOW = (("behind", "steps behind windows that need the room"), ("auto", "hidden until I touch the bottom edge, in the middle"), ("always", "always there; windows stop above it"))
LOOK = (("shape", "Shape", (("plate", "Plate with cut corners"), ("round", "Round corners"), ("flat", "Flat, no edge"), ("line", "Only a red line"), ("bare", "Nothing, icons alone"))),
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


class Dock(Page):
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
            b.clicked.connect(lambda on, k=k: self.told(dock.piece(k, on)))
            self.ticks[k] = b
            g.addWidget(b, i // 3, i % 3)
        c.v.addLayout(g)

        c = self.card("How it looks")
        self.look = Choices(LOOK, lambda k, v: self.told(dock.restyle(**{k: v}) if k in dock.PLAIN else dock.stand(**{k: v})), 2)
        c.v.addLayout(self.look)
        self.solid = Slide("How solid", 0, 100, lambda v: self.told(dock.restyle(solid=v)), " %")
        self.size = Slide("Size", 44, 96, lambda v: self.told(dock.size(v)))
        c.v.addLayout(self.solid)
        c.v.addLayout(self.size)
        self.float, self.wide = QCheckBox("Apart from the edge of the screen"), QCheckBox("From one side of the screen to the other")
        self.float.clicked.connect(lambda on: self.told(dock.stand(float=on)))
        self.wide.clicked.connect(lambda on: self.told(dock.stand(wide=on)))
        c.row(self.float, self.wide)
        self.how = Choices((("hide", "It is", HOW),), lambda _k, v: self.told(dock.hide(v)))
        c.v.addLayout(self.how)

        c = self.held = self.card("The button of the drawer", "Among the programs it is one of them, so it is dragged like them, here or on the dock itself.")
        self.where = Choices(BUTTON, lambda k, v: self.told(bool(dock.button(v)) if k == "where" else dock.drawer(face=v)), 2)
        c.v.addLayout(self.where)
        self.key = Keys("drawer", self)
        c.row(button("Another picture...", self.glyph, icon="image"), self.key)
        c = self.drawn = self.card("The drawer", "Drag a program onto another there to make a folder; right-click for the rest.")
        self.open = Choices(DRAWER, lambda k, v: self.told(dock.drawer(**{k: v})), 2)
        c.v.addLayout(self.open)
        self.show_ = Choices(SHOW, lambda k, v: self.told(dock.drawer(**{k: v})), 2)
        c.v.addLayout(self.show_)
        self.fill_ = QCheckBox("Over the whole screen")
        self.fill_.clicked.connect(lambda on: self.told(dock.drawer(fill=on)))
        c.add(self.fill_)
        self.slides = {}
        for k, name, a, b, step in (("icon", "Icons", 40, 96, 4), ("wide", "Width", 640, 1900, 20), ("tall", "Height", 420, 1040, 20)):
            self.slides[k] = Slide(name, a, b, lambda v, k=k: self.told(dock.drawer(**{k: v})), step=step)
            c.v.addLayout(self.slides[k])
        self.often, self.tools = QCheckBox("What I use often, at the top"), QCheckBox("Security tools")
        for k, b in (("often", self.often), ("tools", self.tools)):
            b.clicked.connect(lambda on, k=k: self.told(dock.drawer(**{k: on})))
        c.row(self.often, self.tools)
        c.row(button("Folders as they came", self.unfold, icon="undo"))
        c = self.card()
        c.row(button("Everything on this page back to what it came with", self.reset, icon="undo"))

    def told(self, ok, then=True):
        self.app.say("Changed." if ok else "The desktop did not answer.", "ok" if ok else "warn")
        if then:
            self.shown()

    def items(self):
        return [self.list.item(i).data(KEY) for i in range(self.list.count())]

    def shown(self):
        s, at = dock.state(), self.list.currentRow()
        self.setEnabled(s is not None)
        if s is None:
            self.app.say("There is no dock on this desktop.", "warn")
            return
        dock.label.all = None
        self.list.clear()
        for i in s["items"]:
            name, icon = dock.label(i)
            it = QListWidgetItem(QIcon(icon) if icon.startswith("/") else QIcon.fromTheme(icon, QIcon.fromTheme("application-x-executable")), name)
            it.setData(KEY, i)
            it.setSizeHint(QSize(0, 42))
            self.list.addItem(it)
        self.list.setFixedHeight(42 * max(1, self.list.count()) + 8)
        self.list.setCurrentRow(min(at, self.list.count() - 1))
        look, there, own = {**dock.style(), **(dock.stand() or {})}, dock.pieces() or {}, dock.drawer()
        self.look.put(look)
        self.solid.put(look["solid"])
        self.size.put(s["size"])
        self.how.put(s)
        self.float.setChecked(bool(look.get("float")))
        self.wide.setChecked(bool(look.get("wide")))
        for k, b in self.ticks.items():
            b.setChecked(there.get(k) is not None)
        self.drawn.setEnabled(own is not None)
        self.held.setEnabled(own is not None)
        if own:
            self.where.put({"where": dock.button() or "among", "face": own["face"]})
            self.key.put()
            self.show_.put(own)
            self.fill_.setChecked(own["fill"])
            self.open.put(own)
            for k, w in self.slides.items():
                w.put(own[k])
            self.often.setChecked(own["often"])
            self.tools.setChecked(own["tools"])
        self.can()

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
        g = choose_glyph(self, (dock.drawer() or dock.DRAWER)["glyph"])
        if g:
            self.told(dock.drawer(glyph=g))

    def unfold(self):
        if QMessageBox.question(self, "The drawer", "Put every program back in the folder for its kind, and take away the folders you made?") == QMessageBox.StandardButton.Yes:
            self.told(dock.drawer(folders="", hidden=[], used=""))

    def reset(self):
        if QMessageBox.question(self, "The dock", "Put the dock back to what it came with? What you added is taken off it, not uninstalled.") == QMessageBox.StandardButton.Yes:
            self.told(dock.as_it_came())
