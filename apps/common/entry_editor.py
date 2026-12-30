"""Name, picture and command of a program, as the menu and the dock show it.

A program's own file is never touched: a copy with the changes goes into the
user's folder, which every desktop reads first. Deleting that copy is the way
back, and "As it came" does it.
"""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from PyQt6.QtCore import QSize, Qt
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (QApplication, QCheckBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QHBoxLayout, QLineEdit, QListWidget,
                             QListWidgetItem, QPushButton, QToolButton, QVBoxLayout)

import dock
import sudosoc_skin as skin

DIRS = [Path(d) / "applications" for d in (os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":")]
MARK = "X-SUDOSOC-Edited"


def find(i):
    """(the file in use, the program's own file or None)"""
    i = i.removeprefix("applications:").removesuffix(".desktop") + ".desktop"
    mine = dock.APPS / i
    theirs = next((d / i for d in DIRS if (d / i).exists()), None)
    return (mine if mine.exists() else theirs), theirs


def read(f):
    """The keys of the [Desktop Entry] part."""
    body = re.split(r"^\[(?!Desktop Entry\])", f.read_text(errors="replace"), maxsplit=1, flags=re.M)[0]
    return dict(re.findall(r"^([\w\-\[\]@.]+)\s*=\s*(.*)$", body, re.M))


def write(i, name, icon, exec_, hidden, strong=None):
    """A copy with these, everything else as it was."""
    f, _ = find(i)
    text = f.read_text(errors="replace")
    head, sep, rest = re.split(r"(^\[(?!Desktop Entry\]))", text, maxsplit=1, flags=re.M) if re.search(r"^\[(?!Desktop Entry\])", text, re.M) else (text, "", "")
    old = read(f)
    if name != old.get("Name"):                 # or a translation of the old one would win
        head = re.sub(r"^Name\[[^\]]+\]=.*\n", "", head, flags=re.M)
    rows = [("Name", name), ("Icon", icon), ("Exec", exec_), ("NoDisplay", "true" if hidden else "false"), (MARK, "true")]
    if strong is not None:                      # the key every desktop reads for this
        rows.append(("PrefersNonDefaultGPU", "true" if strong else "false"))
    for k, v in rows:
        line = f"{k}={v}"
        head, n = re.subn(rf"^{k}\s*=.*$", lambda _: line, head, count=1, flags=re.M)
        if not n:
            head = head.rstrip("\n") + f"\n{line}\n" + ("\n" if sep else "")
    to = dock.APPS / f.name
    to.parent.mkdir(parents=True, exist_ok=True)
    to.write_text(head + sep + rest)
    subprocess.run(["kbuildsycoca6"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def back(i):
    f, theirs = find(i)
    if theirs and f != theirs and MARK in f.read_text(errors="replace"):
        f.unlink()
        subprocess.run(["kbuildsycoca6"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    return False


def icon_of(name):
    return QIcon(name) if name.startswith("/") else QIcon.fromTheme(name, QIcon.fromTheme("application-x-executable"))


def pick_icon(parent, now=""):
    """One of the pictures of our set, or a file. "" when nothing was chosen."""
    d = QDialog(parent)
    d.setWindowTitle("Choose a picture")
    d.resize(640, 560)
    v = QVBoxLayout(d)
    v.setContentsMargins(18, 16, 18, 14)
    find_, lst = QLineEdit(), QListWidget()
    find_.setPlaceholderText("Find: terminal, network, folder...")
    lst.setViewMode(QListWidget.ViewMode.IconMode)
    lst.setResizeMode(QListWidget.ResizeMode.Adjust)
    lst.setMovement(QListWidget.Movement.Static)
    lst.setUniformItemSizes(True)
    lst.setIconSize(QSize(44, 44))
    lst.setGridSize(QSize(64, 64))
    seen = set()
    for g in ("apps", "preferences", "places", "devices", "categories", "mimetypes"):
        for f in sorted(Path("/usr/share/icons/SUDOSOC", g).glob("*.svg")):
            real = f.resolve()                  # many names, one drawing
            if real in seen or f.stem.endswith("-symbolic"):
                continue
            seen.add(real)
            it = QListWidgetItem(QIcon(str(f)), "")
            it.setData(Qt.ItemDataRole.UserRole, f.stem)
            it.setToolTip(f.stem.replace("-", " "))
            lst.addItem(it)
            if f.stem == now:
                lst.setCurrentItem(it)
    find_.textChanged.connect(lambda t: [lst.item(k).setHidden(t.lower() not in lst.item(k).toolTip().lower()) for k in range(lst.count())])
    got = [""]
    box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
    file_ = box.addButton("From a file", QDialogButtonBox.ButtonRole.ActionRole)

    def from_file():
        f, _ = QFileDialog.getOpenFileName(d, "A picture", str(Path.home()), "Pictures (*.svg *.png *.jpg *.webp *.ico)")
        if f:
            to = dock.APPS.parent / "icons/sudosoc-own"         # it stays when the original is moved
            to.mkdir(parents=True, exist_ok=True)
            got[0] = str(shutil.copy(f, to))
            d.accept()
    file_.clicked.connect(from_file)
    box.accepted.connect(d.accept)
    box.rejected.connect(d.reject)
    lst.itemDoubleClicked.connect(lambda _: d.accept())
    for w in (find_, lst, box):
        v.addWidget(w)
    if d.exec() != QDialog.DialogCode.Accepted:
        return ""
    it = lst.currentItem()
    return got[0] or (it.data(Qt.ItemDataRole.UserRole) if it else "")


class Editor(QDialog):
    def __init__(self, i, parent=None):
        super().__init__(parent)
        self.i = i
        f, theirs = find(i)
        e = read(f)
        self.setWindowTitle("Name, icon and command")
        self.resize(560, 0)
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        v.addWidget(skin.Header(e.get("Name", i), "Only how you see it. The program itself is not changed."))
        h = QHBoxLayout()
        h.setContentsMargins(20, 18, 20, 8)
        h.setSpacing(18)
        self.pic, self.icon = QToolButton(), e.get("Icon", "")
        self.pic.setIconSize(QSize(64, 64))
        self.pic.setFixedSize(88, 88)
        self.pic.setToolTip("Choose another picture")
        self.pic.setIcon(icon_of(self.icon))
        self.pic.clicked.connect(self.draw)
        h.addWidget(self.pic, 0, Qt.AlignmentFlag.AlignTop)
        form = QFormLayout()
        form.setSpacing(10)
        self.name, self.cmd, self.hide_ = QLineEdit(e.get("Name", "")), QLineEdit(e.get("Exec", "")), QCheckBox("Keep it out of the menu")
        self.hide_.setChecked(e.get("NoDisplay") == "true")
        form.addRow("Name", self.name)
        form.addRow("Command", self.cmd)
        form.addRow("", self.hide_)
        import menu
        self.gpu = QCheckBox("Always on the stronger graphics card") if menu.strong() else None
        if self.gpu:
            self.gpu.setChecked(e.get("PrefersNonDefaultGPU") == "true")
            form.addRow("", self.gpu)
        h.addLayout(form, 1)
        v.addLayout(h)
        box = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        if theirs and f != theirs:
            b = QPushButton("As it came")
            box.addButton(b, QDialogButtonBox.ButtonRole.ResetRole)
            b.clicked.connect(lambda: (back(i), self.accept()))
        box.accepted.connect(self.save)
        box.rejected.connect(self.reject)
        w = QVBoxLayout()
        w.setContentsMargins(20, 6, 20, 16)
        w.addWidget(box)
        v.addLayout(w)

    def draw(self):
        n = pick_icon(self, self.icon)
        if n:
            self.icon = n
            self.pic.setIcon(icon_of(n))

    def save(self):
        name, cmd = self.name.text().strip(), self.cmd.text().strip()
        if name and cmd:
            write(self.i, name, self.icon, cmd, self.hide_.isChecked(), self.gpu.isChecked() if self.gpu else None)
            self.accept()


def main(a):
    if not find(a[0])[0]:
        print(f"There is no program called {a[0]}.", file=sys.stderr)
        return 1
    app = QApplication(sys.argv[:1])
    app.setDesktopFileName("sudosoc-settings")
    skin.dress(app)
    Editor(a[0]).exec()
    return 0
