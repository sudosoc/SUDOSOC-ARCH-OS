#!/usr/bin/env python3
"""
Open with... - every program that can take this file, from all three worlds.

  sudosoc-open FILE...

Linux programs come from the desktop's own database, Windows programs from
what Wine has installed, Android apps from Waydroid. A file for Android is
copied to the shared folder first: Android can only open what it can see.
"""
import configparser
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path[:0] = [str(p) for p in (Path("/usr/lib/sudosoc"), Path(__file__).resolve().parent) if p.is_dir()]
from PyQt6.QtCore import QMimeDatabase, QProcess, QSize, Qt  # noqa: E402
from PyQt6.QtGui import QIcon  # noqa: E402
from PyQt6.QtWidgets import (QApplication, QCheckBox, QFrame, QHBoxLayout, QLineEdit, QListWidget, QListWidgetItem, QPushButton,  # noqa: E402
                             QTabBar, QVBoxLayout, QWidget)

import sudosoc_skin as skin  # noqa: E402

DIRS = [Path(d) / "applications" for d in [os.environ.get("XDG_DATA_HOME", str(Path.home() / ".local/share"))] + (os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":")]
KEY = Qt.ItemDataRole.UserRole


def here(e):
    """Whether an entry is meant for this desktop."""
    now = set((os.environ.get("XDG_CURRENT_DESKTOP") or "KDE").split(":"))
    only, never = ({x for x in e.get(k, "").split(";") if x} for k in ("OnlyShowIn", "NotShowIn"))
    return (not only or bool(only & now)) and not never & now


def programs():
    """id -> (name, exec, icon, mimes, hidden), the user's own files first."""
    out = {}
    for d in DIRS:
        for f in sorted(d.rglob("*.desktop")) if d.is_dir() else ():
            i = str(f.relative_to(d)).replace("/", "-")
            if i in out:
                continue
            c = configparser.RawConfigParser(strict=False, interpolation=None)
            c.optionxform = str
            try:
                c.read(f, encoding="utf-8")
                e = c["Desktop Entry"]
            except (configparser.Error, KeyError, UnicodeDecodeError, OSError):
                continue
            if e.get("Type") != "Application" or e.get("Hidden") == "true" or not e.get("Exec"):
                continue
            out[i] = (e.get("Name", i), e["Exec"], e.get("Icon", ""), {m for m in e.get("MimeType", "").split(";") if m}, e.get("NoDisplay") == "true" or not here(e), e.get("Terminal") == "true")
    return out


def world(i, p):
    if i.startswith("waydroid.") or "waydroid" in p[1]:
        return "Android"
    if re.search(r"\bwine\b|sudosoc-run-exe|\.exe\b", p[1]) or i.startswith("wine-"):
        return "Windows"
    return "Linux"


def choices(files):
    """world -> [(name, icon, id, fits)] - the ones made for this type first."""
    db, all_ = QMimeDatabase(), programs()
    types = set()
    for f in files:
        m = db.mimeTypeForFile(f)
        types |= {m.name(), *m.allAncestors()} - {"application/octet-stream"}
    out = {"Linux": [], "Windows": [], "Android": []}
    for i, p in all_.items():
        fits = bool(p[3] & types)
        if (p[4] and not fits) or i.startswith(("kcm_", "sudosoc-open")) or "%" not in p[1] and not world(i, p) == "Android":
            continue
        out[world(i, p)].append((p[0], p[2], i, fits))
    for w in out:
        out[w].sort(key=lambda x: (not x[3], x[0].lower()))
    return out, all_


def command(exec_, files):
    """The Exec line with its field codes filled in."""
    import shlex
    args = []
    for a in shlex.split(exec_):
        if a in ("%f", "%u"):
            args.append(files[0])
        elif a in ("%F", "%U"):
            args += files
        elif a in ("%i", "%c", "%k"):
            continue
        else:
            args.append(re.sub(r"%([fuFU])", lambda _: files[0], a).replace("%%", "%"))
    return args


def android(package, files):
    """Copy to the shared folder, then ask Android to show it."""
    subprocess.run(["sudosoc-share", "add", *files], stdout=subprocess.DEVNULL)
    if "RUNNING" not in subprocess.run(["waydroid", "status"], capture_output=True, text=True).stdout:
        return ["sudosoc-terminal", "-e", "bash", "-c", "sudosoc-android start && waydroid app launch " + package + "; sleep 3"]
    if package:
        subprocess.Popen(["waydroid", "app", "launch", package])
    from urllib.parse import quote
    return ["waydroid", "app", "intent", "android.intent.action.VIEW", "file:///sdcard/Shared/" + quote(Path(files[0]).name)]


class Chooser(QWidget):
    def __init__(self, files):
        super().__init__()
        self.files = files
        self.by, self.all = choices(files)
        self.setWindowTitle("Open with")
        self.setWindowIcon(QIcon.fromTheme("sudosoc-app"))
        self.resize(560, 600)
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        name = Path(files[0]).name + (f" and {len(files) - 1} more" if len(files) > 1 else "")
        v.addWidget(skin.Header("Open with", name))
        b = QVBoxLayout()
        b.setContentsMargins(20, 14, 20, 16)
        b.setSpacing(10)
        v.addLayout(b, 1)
        self.tabs = QTabBar()
        self.tabs.setDrawBase(False)
        self.tabs.setIconSize(QSize(20, 20))
        for w, i in (("Linux", "utilities-terminal"), ("Windows", "wine-windows-app"), ("Android", "waydroid")):
            self.tabs.addTab(QIcon.fromTheme(i), w)
        self.find = QLineEdit()
        self.find.setPlaceholderText("Find a program")
        self.find.setClearButtonEnabled(True)
        self.list = QListWidget()
        self.list.setFrameShape(QFrame.Shape.NoFrame)
        self.list.setIconSize(QSize(32, 32))
        self.keep = QCheckBox(f"Always use it for this type ({QMimeDatabase().mimeTypeForFile(files[0]).comment()})")
        for w in (self.tabs, self.find, self.list, self.keep):
            b.addWidget(w)
        h = QHBoxLayout()
        h.addStretch(1)
        no, self.yes = QPushButton("Cancel"), QPushButton("Open")
        self.yes.setDefault(True)
        skin.first(self.yes)
        no.clicked.connect(self.close)
        self.yes.clicked.connect(self.open)
        h.addWidget(no)
        h.addWidget(self.yes)
        b.addLayout(h)
        self.tabs.currentChanged.connect(self.fill)
        self.find.textChanged.connect(self.fill)
        self.find.returnPressed.connect(self.open)
        self.list.itemActivated.connect(self.open)
        ext = Path(files[0]).suffix.lower()
        self.tabs.setCurrentIndex({".exe": 1, ".msi": 1, ".lnk": 1, ".apk": 2}.get(ext, 0))
        self.fill()
        self.find.setFocus()

    def world(self):
        return self.tabs.tabText(self.tabs.currentIndex())

    def fill(self, *_):
        self.list.clear()
        w, words = self.world(), self.find.text().lower().split()
        rows = list(self.by[w])
        if w == "Windows" and shutil.which("wine"):
            rows.insert(0, ("Whatever Windows would use", "wine-windows-app", "@start", True))
        if w == "Android" and shutil.which("waydroid"):
            rows.insert(0, ("Send to the shared folder in Android", "folder-network", "@send", True))
        for name, icon, i, fits in rows:
            if all(x in name.lower() for x in words):
                it = QListWidgetItem(QIcon.fromTheme(icon, QIcon.fromTheme("application-x-executable")) if not icon.startswith("/") else QIcon(icon), name)
                it.setData(KEY, i)
                it.setSizeHint(QSize(0, 46))
                if not fits:
                    it.setForeground(skin.QColor(skin.PAL["muted"]))
                    it.setToolTip("Not made for this type, but it may still open it")
                self.list.addItem(it)
        if not self.list.count():
            it = QListWidgetItem({"Linux": "Nothing by that name", "Windows": "No Windows programs. Get the layer with:  sudosoc upgrade windows",
                                  "Android": "No Android apps. Get the layer with:  sudosoc upgrade android"}[w])
            it.setFlags(Qt.ItemFlag.NoItemFlags)
            self.list.addItem(it)
        else:
            self.list.setCurrentRow(0)
        self.keep.setVisible(w == "Linux")

    def open(self, *_):
        it = self.list.currentItem()
        i = it.data(KEY) if it else None
        if not i:
            return
        if i == "@start":
            args = ["wine", "start", "/unix", self.files[0]]
        elif i == "@send":
            subprocess.run(["sudosoc-share", "add", *self.files], stdout=subprocess.DEVNULL)
            args = ["notify-send", "-i", "folder-network", "Sent to Android", "Internal storage > Shared"]
        elif self.world() == "Android":
            args = android(i.removeprefix("waydroid.").removesuffix(".desktop"), self.files)
        else:
            p = self.all[i]
            args = command(p[1], self.files)
            if p[5]:
                args = ["sudosoc-terminal", "-e", *args]
            if self.world() == "Linux" and self.keep.isChecked():
                subprocess.run(["xdg-mime", "default", i, QMimeDatabase().mimeTypeForFile(self.files[0]).name()])
        QProcess.startDetached(args[0], args[1:], str(Path(self.files[0]).resolve().parent))
        self.close()


def main():
    files = [str(Path(re.sub(r"^file://", "", f)).resolve()) for f in sys.argv[1:]]
    files = [f for f in files if Path(f).exists()]
    if not files:
        print("usage: sudosoc-open FILE...", file=sys.stderr)
        return 2
    app = QApplication(sys.argv[:1])
    app.setDesktopFileName("sudosoc-open")
    skin.dress(app)
    w = Chooser(files)
    w.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
