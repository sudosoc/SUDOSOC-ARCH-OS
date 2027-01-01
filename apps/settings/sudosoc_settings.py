#!/usr/bin/env python3
"""
SUDOSOC Settings - the one place the system is configured from.

  sudosoc-settings [tab, section, or panel name]

Our own pages and Plasma's panels in one window: sections down the side, a
page of cards for each, and behind a card the page itself. Our pages drive the commands a terminal has, so the two
cannot disagree. A second start hands its request to the window that is
already open.

  panels.py   Plasma's panels, loaded into this window
  index.py    the page of cards a section opens on
  pages/      the list of sections, and one file per page of ours
  ../common   what Arsenal uses too: system.py asks the machine and tells it,
              never waiting; parts.py is cards, tiles and rows
"""
import json
import shlex
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parent / "common")]

from PyQt6.QtCore import QProcess, QSize, Qt, QTimer  # noqa: E402
from PyQt6.QtGui import QIcon, QKeySequence, QShortcut  # noqa: E402
from PyQt6.QtWidgets import (QApplication, QFrame, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMessageBox,  # noqa: E402
                             QPlainTextEdit, QPushButton, QScrollArea, QStackedWidget, QVBoxLayout, QWidget)

import sudosoc_skin as skin  # noqa: E402
from index import Index  # noqa: E402
from parts import Grip  # noqa: E402

APP = "Settings"
KEY = Qt.ItemDataRole.UserRole


class Settings(QWidget):
    def __init__(self):
        super().__init__()
        import pages
        import panels
        import system
        from parts import TONE
        self.sys, self.panels, self.K, self.TONE = system, panels, pages.K, TONE
        self.sections = pages.sections()
        self.setWindowTitle(APP)
        self.setWindowIcon(QIcon.fromTheme("sudosoc-settings"))
        self.resize(1240, 820)
        self.setMinimumSize(900, 580)
        self.runner = system.Runner()
        self.pages, self.here = {}, (None, None)       # built pages; section and page now
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        body = QHBoxLayout()
        body.setSpacing(0)
        root.addLayout(body, 1)
        body.addWidget(self._side())
        body.addWidget(self._main(), 1)
        root.addWidget(self._activity())
        self.runner.started.connect(self._started)
        self.runner.line.connect(self.log.appendPlainText)
        self.runner.finished.connect(self._finished)
        QShortcut(QKeySequence.StandardKey.Find, self, self.find.setFocus)
        QShortcut(QKeySequence.StandardKey.Back, self, self.up)
        QShortcut(QKeySequence("Ctrl+Tab"), self, lambda: self.step(1))
        QShortcut(QKeySequence("Ctrl+Shift+Tab"), self, lambda: self.step(-1))
        self.go("Overview")
        self.nav.setFocus()

    # ---- the left column
    def _side(self):
        PAL = skin.PAL
        side = QFrame()
        side.setFixedWidth(248)
        side.setObjectName("side")
        side.setStyleSheet(f"QFrame#side{{background:transparent;border:none;border-right:1px solid {PAL['border']};}}")
        v = QVBoxLayout(side)
        v.setContentsMargins(12, 16, 12, 12)
        v.setSpacing(12)
        h = QHBoxLayout()
        h.setSpacing(10)
        h.addSpacing(4)
        h.addWidget(skin.Mark(34))
        t = QLabel("Settings")
        t.setFont(skin.head_font(16))
        h.addWidget(t, 1)
        v.addLayout(h)
        self.find = QLineEdit()
        self.find.setPlaceholderText("Find a setting")
        self.find.setClearButtonEnabled(True)
        self.find.addAction(QIcon.fromTheme("search-symbolic", QIcon.fromTheme("edit-find")), QLineEdit.ActionPosition.LeadingPosition)
        self.find.textChanged.connect(self._search)
        self.find.returnPressed.connect(lambda: self._pick(self.nav.item(0)))
        v.addWidget(self.find)
        self.nav = QListWidget()
        self.nav.setFrameShape(QFrame.Shape.NoFrame)
        self.nav.setStyleSheet("QListWidget{background:transparent;}")
        self.nav.setIconSize(QSize(24, 24))
        self.nav.setSpacing(1)
        self.nav.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.nav.itemClicked.connect(self._pick)
        self.nav.itemActivated.connect(self._pick)
        self.nav.currentItemChanged.connect(lambda i, _: self._pick(i) if i and not self.find.text() else None)
        v.addWidget(self.nav, 1)
        self._list()
        return side

    def _item(self, name, icon, key):
        it = QListWidgetItem(QIcon.fromTheme(icon), name)
        it.setData(KEY, key)
        it.setSizeHint(QSize(0, 40))
        it.setFont(skin.head_font(10.5, skin.QFont.Weight.Medium))
        self.nav.addItem(it)
        return it

    def _list(self):
        self.nav.blockSignals(True)
        self.nav.clear()
        for s in self.sections:
            if s.tabs:
                it = self._item(s.title, s.icon, (s.title, None))
                if s.title == self.here[0]:
                    self.nav.setCurrentItem(it)
        self.nav.blockSignals(False)

    def _search(self, text):
        words = text.lower().split()
        if not words:
            self._list()
            return
        found = []
        for s in self.sections:
            for t in s.tabs:
                if isinstance(t, self.K):
                    n, about, keys, icon = self.panels.describe(t.kcm)
                    hay = (t.title, " ".join((t.title, n)), f"{t.words} {about} {keys} {s.title}")
                else:
                    hay, icon = (t.title, t.title, f"{t.words} {t.about} {s.title}"), t.icon
                # A hit in the name comes before one in the small print.
                rank = next((i for i, h in enumerate(hay) if all(w in (" ".join(hay[:i + 1])).lower() for w in words)), None)
                if rank is not None:
                    found.append((not t.title.lower().startswith(words[0]), rank, t.title, icon or s.icon, (s.title, t.title)))
        self.nav.blockSignals(True)
        self.nav.clear()
        for _, _, name, icon, key in sorted(found, key=lambda f: f[:2]):
            it = self._item(name, icon, key)
            it.setToolTip(f"{key[0]} > {key[1]}")
        if not found:
            it = QListWidgetItem("Nothing found")
            it.setFlags(Qt.ItemFlag.NoItemFlags)
            self.nav.addItem(it)
        self.nav.blockSignals(False)

    def _pick(self, it):
        key = it.data(KEY) if it else None
        if key and not self.go(key[1] or key[0], key[0]):
            self._list()

    # ---- the right side: section, tabs, page
    def _main(self):
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        head = QWidget()
        h = QHBoxLayout(head)
        h.setContentsMargins(24, 18, 24, 6)
        h.setSpacing(14)
        self.back = QPushButton()
        self.back.setIcon(skin.glyph("left", 18))
        self.back.setFixedSize(40, 40)
        self.back.setAutoDefault(False)
        self.back.setAccessibleName("Back")
        self.back.clicked.connect(self.up)
        h.addWidget(self.back)
        self.h_icon = QLabel()
        self.h_icon.setFixedSize(40, 40)
        h.addWidget(self.h_icon)
        tv = QVBoxLayout()
        tv.setSpacing(0)
        self.h_title = QLabel()
        self.h_title.setFont(skin.head_font(16))
        self.h_about = skin.muted("")
        tv.addWidget(self.h_title)
        tv.addWidget(self.h_about)
        h.addLayout(tv, 1)
        v.addWidget(head)
        self.stack = QStackedWidget()
        self.wait = skin.muted("")
        self.wait.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.stack.addWidget(self.wait)
        v.addWidget(self.stack, 1)
        return w

    def section(self, name):
        return next(s for s in self.sections if s.title == name)

    def current(self):
        """The page one is on, or None on the cards of a section."""
        s = self.section(self.here[0])
        return next((t for t in s.tabs if t.title == self.here[1]), None)

    def up(self):
        """From a page to the cards it was behind."""
        if self.here[1] is not None:
            self._open(self.section(self.here[0]), None)

    def step(self, d):
        s = self.section(self.here[0])
        t = self.current()
        at = s.tabs.index(t) if t else -1 if d > 0 else 0
        self._open(s, s.tabs[(at + d) % len(s.tabs)])

    def resolve(self, name, section=None):
        """(section, page) for a page, a section or a panel name. The page is None
        for a section, which then shows its cards, unless it has only one."""
        n = name.lower().removeprefix("systemsettings:").strip("/").removesuffix(".desktop").removesuffix("_x11")
        spots = [(s, t) for s in self.sections for t in s.tabs if section in (None, s.title)]
        for test in (lambda s, t: (t.kcm if isinstance(t, self.K) else getattr(t, "stands_for", "")).lower() == n, lambda s, t: t.title.lower() == n):
            for s, t in spots:
                if test(s, t):
                    return s, t
        from pages import TAKEN, WERE
        if n in TAKEN and TAKEN[n].lower() != n:
            return self.resolve(TAKEN[n], section)
        for s in self.sections:
            if s.title.lower() in (n, WERE.get(n, "").lower()):
                return s, s.tabs[0] if len(s.tabs) == 1 else None
        return next(((s, t) for s, t in spots if t.title.lower().startswith(n)), None)

    def page(self, title):
        s, t = self.resolve(title)
        return self._built(s, t)[0]

    def _built(self, s, t):
        key = (s.title, t and t.title)
        if key not in self.pages:
            if t and isinstance(t, self.K):
                page = self.panels.Panel(self, t.kcm)
                self.stack.addWidget(page)
                self.pages[key] = (page, page)
            else:
                page = t(self) if t else Index(self, s)
                holder = QWidget()
                hv = QVBoxLayout(holder)
                hv.setContentsMargins(24, 14, 24, 24)
                hv.addWidget(page, 1)
                sc = QScrollArea()
                sc.setWidgetResizable(True)
                sc.setFrameShape(QFrame.Shape.NoFrame)
                sc.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
                sc.setWidget(holder)
                if hasattr(page, "top"):        # a picture that stays in sight
                    both = QWidget()
                    bv = QVBoxLayout(both)
                    bv.setContentsMargins(0, 0, 0, 0)
                    bv.setSpacing(0)
                    bv.addWidget(page.top)
                    bv.addWidget(sc, 1)
                    sc = both
                self.stack.addWidget(sc)
                self.pages[key] = (page, sc)
        return self.pages[key]

    def leave(self):
        """Ask about changes that were not applied. False means stay."""
        page = self.pages.get(self.here, (None,))[0]
        if not getattr(page, "dirty", False):
            return True
        B = QMessageBox.StandardButton
        a = QMessageBox.question(self, "Not applied yet", f"Apply the changes to {self.here[1]}?", B.Apply | B.Discard | B.Cancel, B.Apply)
        if a == B.Apply:
            page.save()
        elif a == B.Discard:
            page.reset()
        return a != B.Cancel

    def go(self, name, section=None):
        # "Page#part" also opens a part of the page.
        name, _, part = name.partition("#")
        if not self._go(name, section):
            return False
        page = self.pages.get(self.here, (None,))[0]
        if part and hasattr(page, "at"):
            page.at(part)
        return True

    def _go(self, name, section=None):
        spot = self.resolve(name, section) or self.resolve(name)
        if not spot:
            return False
        return self._open(*spot)

    def _open(self, s, t):
        here = (s.title, t and t.title)
        if here == self.here:
            return True
        if not self.leave():
            return False
        self.here = here
        alone = len(s.tabs) == 1
        self.back.setVisible(t is not None and not alone)
        self.h_icon.setVisible(t is None or alone)
        self.h_icon.setPixmap(QIcon.fromTheme(s.icon).pixmap(QSize(40, 40)))
        self.h_title.setText(s.title if t is None or alone else t.title)
        self.h_about.setText(s.about if t is None else self.panels.describe(t.kcm)[1] or s.about if isinstance(t, self.K) else t.about)
        if t is not None and isinstance(t, self.K) and here not in self.pages:
            # One of Plasma's takes a moment to load: what was clicked is seen first.
            self.wait.setText(f"Opening {t.title}...")
            self.stack.setCurrentWidget(self.wait)
            self._mark(s)
            self.stack.repaint()
            QTimer.singleShot(30, lambda: self.here == here and self._show(s, t))
            return True
        self._mark(s)
        self._show(s, t)
        return True

    def _show(self, s, t):
        page, w = self._built(s, t)
        self.stack.setCurrentWidget(w)
        page.shown()

    def _mark(self, s):
        if not self.find.text():
            self.nav.blockSignals(True)
            for i in range(self.nav.count()):
                if self.nav.item(i).data(KEY) == (s.title, None):
                    self.nav.setCurrentRow(i)
                    self.nav.scrollToItem(self.nav.item(i))
            self.nav.blockSignals(False)

    def dirty(self):
        return bool(getattr(self.pages.get(self.here, (None,))[0], "dirty", False))

    def closeEvent(self, e):
        if self.runner.busy() and QMessageBox.question(self, "Still working", "Something is still running. Close anyway? It will be stopped.") != QMessageBox.StandardButton.Yes:
            e.ignore()
            return
        e.accept() if self.leave() else e.ignore()

    # ---- the strip along the bottom
    def _activity(self):
        PAL = skin.PAL
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        self.grip = Grip(lambda: self.log, self.height, "settings")
        v.addWidget(self.grip)
        self.pulse = skin.Pulse()
        v.addWidget(self.pulse)
        bar = QWidget()
        bar.setObjectName("bar")
        bar.setStyleSheet("QWidget#bar{background:transparent;}")
        h = QHBoxLayout(bar)
        h.setContentsMargins(20, 6, 12, 6)
        self.now = QLabel("Ready")
        self.now.setStyleSheet(f"color:{PAL['muted']};")
        h.addWidget(self.now, 1)
        self.more = QPushButton("Details")
        self.more.setCheckable(True)
        self.more.setAutoDefault(False)
        self.more.toggled.connect(self.details)
        h.addWidget(self.more)
        v.addWidget(bar)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(4000)
        self.log.setFixedHeight(self.grip.kept(190))
        self.log.setFrameShape(QFrame.Shape.NoFrame)
        self.log.setStyleSheet(skin.LOG_STYLE)
        self.log.setPlaceholderText("The commands this window runs, and what they print.")
        self.log.hide()
        self.grip.hide()
        v.addWidget(self.log)
        return w

    def details(self, on):
        self.log.setVisible(on)
        self.grip.setVisible(on)
        self.more.setChecked(on)
        self.more.setText("Hide details" if on else "Details")

    def say(self, text, tone=""):
        self.now.setText(text)
        self.now.setStyleSheet(f"color:{skin.PAL[self.TONE[tone]]};")

    def _started(self, doing):
        self.say(doing)
        self.pulse.run(True)

    def _finished(self, code, says):
        self.pulse.run(False)
        self.say(says, "ok" if code == 0 else "warn" if says.startswith("Cancelled") else "bad")
        page = self.pages.get(self.here, (None,))[0]
        if page and not hasattr(page, "kcm"):
            QTimer.singleShot(400, page.shown)

    def terminal(self, command):
        hold = f"{command}; echo; read -rp 'Press Enter to close. '"
        for prog, args in (("sudosoc-terminal", ["-e", "bash", "-c", hold]), ("konsole", ["-e", "bash", "-c", hold]), ("kgx", ["-e", "bash -c " + shlex.quote(hold)]), ("foot", ["bash", "-c", hold]), ("xterm", ["-e", "bash", "-c", hold])):
            if self.sys.have(prog):
                QProcess.startDetached(prog, args)
                self.say("Continue in the terminal window.", "ok")
                return
        self.say(f"Run this in a terminal:  {command}", "warn")


def index():
    """Every page with its section and the words it can be found by, for the search."""
    import pages
    out = [{"title": s.title, "section": s.about, "icon": s.icon, "words": ""} for s in pages.sections()]
    for s in pages.sections():
        for t in s.tabs:
            mine = not isinstance(t, pages.K)
            if t.title != s.title:
                out.append({"title": t.title, "section": s.title, "icon": t.icon if mine else s.icon, "words": f"{t.words} {t.about}" if mine else t.words})
    print(json.dumps(out))
    return 0


def main():
    if "--index" in sys.argv:
        return index()
    want = next((a for a in sys.argv[1:] if not a.startswith("-")), "")
    app = QApplication(sys.argv[:1])
    if skin.handed_over("settings", want):
        return 0
    app.setApplicationName(APP)
    app.setDesktopFileName("sudosoc-settings")
    skin.dress(app)
    w = Settings()
    skin.listen("settings", w, w.go)
    skin.follow(w, lambda: [w.here[1] or w.here[0]])
    if want and not w.go(want):
        w.find.setText(want)
    w.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
