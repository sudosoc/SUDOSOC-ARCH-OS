from PyQt6.QtCore import QSize, Qt
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QAbstractItemView, QComboBox, QFrame, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QMessageBox, QSlider

import dock
from parts import Page, button
from sudosoc_skin import muted

HOW = (("behind", "Steps behind windows", "Out of the way when a window needs the room. Touch the bottom edge of the screen, in the middle, to bring it back."),
       ("auto", "Hidden until you ask", "Never in the way. Touch the bottom edge of the screen, in the middle, and it comes up."),
       ("always", "Always there", "Windows stop above it."))
KEY = Qt.ItemDataRole.UserRole


class Dock(Page):
    title, icon, about = "Dock", "preferences-desktop-taskbar", "What is on the dock, in which order, and when it shows"
    words = "taskbar panel pin shortcut action icons bottom bar hide auto-hide launcher add"

    def build(self):
        c = self.card("What is on it", "Drag to change the order. Programs can also be dragged onto the dock itself.")
        self.list = QListWidget()
        self.list.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.list.setFrameShape(QFrame.Shape.NoFrame)
        self.list.setIconSize(QSize(30, 30))
        self.list.model().rowsMoved.connect(self.moved)
        self.list.currentRowChanged.connect(self.can)
        c.add(self.list)
        self.up, self.down, self.gone = button("Move left", lambda: self.shift(-1)), button("Move right", lambda: self.shift(1)), button("Take off", self.remove)
        c.row(button("Add a program", lambda: self.pick("program"), True, "applications-all"), button("Folder or file", lambda: self.pick("file"), icon="folder"), button("Action", lambda: self.pick("action"), icon="system-run"))
        c.row(self.up, self.down, self.gone)
        c = self.card("How it behaves")
        self.how = QComboBox()
        for _, n, _t in HOW:
            self.how.addItem(n)
        self.says = muted("")
        self.says.setWordWrap(True)
        self.how.activated.connect(lambda i: self.told(dock.hide(HOW[i][0])))
        self.how.currentIndexChanged.connect(lambda i: self.says.setText(HOW[i][2]))
        c.row(self.how)
        c.add(self.says)
        self.size = QSlider(Qt.Orientation.Horizontal)
        self.size.setRange(44, 96)
        self.size.setFixedWidth(280)
        self.px = QLabel()
        self.size.valueChanged.connect(lambda v: self.px.setText(f"{v} px"))
        self.size.sliderReleased.connect(lambda: self.told(dock.size(self.size.value())))
        h = QHBoxLayout()
        h.setSpacing(14)
        for w in (QLabel("Size"), self.size, self.px):
            h.addWidget(w)
        h.addStretch(1)
        c.v.addLayout(h)
        c.row(button("Back to what it came with", self.reset))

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
        self.list.clear()
        for i in s["items"]:
            name, icon = dock.label(i)
            it = QListWidgetItem(QIcon(icon) if icon.startswith("/") else QIcon.fromTheme(icon, QIcon.fromTheme("application-x-executable")), name)
            it.setData(KEY, i)
            it.setSizeHint(QSize(0, 42))
            self.list.addItem(it)
        self.list.setFixedHeight(42 * max(1, self.list.count()) + 8)
        self.list.setCurrentRow(min(at, self.list.count() - 1))
        self.how.setCurrentIndex([h[0] for h in HOW].index(s["hide"]))
        self.says.setText(HOW[self.how.currentIndex()][2])
        self.size.setValue(int(s["size"]))
        self.can()

    def can(self, *_):
        r = self.list.currentRow()
        self.up.setEnabled(r > 0)
        self.down.setEnabled(0 <= r < self.list.count() - 1)
        self.gone.setEnabled(r >= 0)

    def moved(self, *_):
        self.told(dock.put(self.items()), False)

    def shift(self, d):
        r = self.list.currentRow()
        it = self.list.takeItem(r)
        self.list.insertItem(r + d, it)
        self.list.setCurrentRow(r + d)
        self.moved()

    def remove(self):
        it = self.list.currentItem()
        if it:
            self.told(dock.remove([it.data(KEY)]))

    def pick(self, kind):
        if dock.pick(kind, self):
            self.told(True)

    def reset(self):
        if QMessageBox.question(self, "The dock", "Put the dock back to what it came with? What you added is taken off it, not uninstalled.") == QMessageBox.StandardButton.Yes:
            self.told(dock.put(dock.FIRST) and dock.hide("behind") and dock.size(62))
