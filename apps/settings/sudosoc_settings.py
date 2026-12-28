#!/usr/bin/env python3
"""
SUDOSOC Settings - the one place the system is configured from.

  sudosoc-settings [page]

Everything here drives the same commands a terminal has: sudosoc-mode,
sudosoc-theme, build-splash, sudosoc-android. The window is a face on those
and not a second implementation, so the two cannot disagree.

  system.py   asking the machine and telling it, never waiting
  parts.py    cards, tiles, rows
  pages/      one file per page
"""
import shlex
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parent / "common")]

from PyQt6.QtCore import QProcess, QRectF, QSize, Qt, QTimer  # noqa: E402
from PyQt6.QtGui import QColor, QIcon, QKeySequence, QPainter, QShortcut  # noqa: E402
from PyQt6.QtWidgets import (QApplication, QFrame, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QPlainTextEdit,  # noqa: E402
                             QPushButton, QScrollArea, QStackedWidget, QVBoxLayout, QWidget)

import sudosoc_skin as skin  # noqa: E402
import system  # noqa: E402
from pages import GROUPS  # noqa: E402
from pages.devices import Devices  # noqa: E402
from parts import TONE, picture  # noqa: E402
from sudosoc_skin import PAL, Mark, head_font, muted  # noqa: E402

APP = "SUDOSOC Settings"
KEY = Qt.ItemDataRole.UserRole


class Pulse(QWidget):
    """A red slash that travels while something is running."""

    def __init__(self):
        super().__init__()
        self.setFixedHeight(3)
        self.at, self.t = 0, QTimer(self)
        self.t.setInterval(30)
        self.t.timeout.connect(self.step)

    def run(self, on):
        self.t.start() if on else self.t.stop()
        self.update()

    def step(self):
        self.at = (self.at + .012) % 1.25
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(PAL["border"]) if self.t.isActive() else QColor(PAL["surface2"]))
        if self.t.isActive():
            w = self.width()
            p.fillRect(QRectF((self.at - .25) * w, 0, w * .25, 3), QColor(PAL["line"]))
        p.end()


class Settings(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP)
        self.setWindowIcon(QIcon.fromTheme("sudosoc-settings"))
        self.resize(1180, 800)
        self.setMinimumSize(860, 560)
        self.runner = system.Runner()
        self.pages = {}
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        body = QHBoxLayout()
        body.setSpacing(0)
        root.addLayout(body, 1)
        body.addWidget(self._side())
        self.stack = QStackedWidget()
        body.addWidget(self.stack, 1)
        root.addWidget(self._activity())
        self.runner.started.connect(self._started)
        self.runner.line.connect(self.log.appendPlainText)
        self.runner.finished.connect(self._finished)
        QShortcut(QKeySequence.StandardKey.Find, self, self.find.setFocus)
        self.go("Overview")
        self.nav.setFocus()

    # ---- the left column
    def _side(self):
        side = QFrame()
        side.setFixedWidth(248)
        side.setStyleSheet(f"QFrame#side{{background:{PAL['bg']};border:none;border-right:1px solid {PAL['border']};}}")
        side.setObjectName("side")
        v = QVBoxLayout(side)
        v.setContentsMargins(12, 16, 12, 12)
        v.setSpacing(12)
        h = QHBoxLayout()
        h.setSpacing(10)
        h.addSpacing(4)
        h.addWidget(Mark(34))
        t = QLabel("Settings")
        t.setFont(head_font(16))
        h.addWidget(t, 1)
        v.addLayout(h)
        self.find = QLineEdit()
        self.find.setPlaceholderText("Find a setting")
        self.find.setClearButtonEnabled(True)
        self.find.addAction(QIcon.fromTheme("search-symbolic", QIcon.fromTheme("edit-find")), QLineEdit.ActionPosition.LeadingPosition)
        self.find.textChanged.connect(self._search)
        self.find.returnPressed.connect(lambda: self._pick(self.nav.currentItem() or next((self.nav.item(i) for i in range(self.nav.count()) if self.nav.item(i).data(KEY)), None)))
        v.addWidget(self.find)
        self.nav = QListWidget()
        self.nav.setFrameShape(QFrame.Shape.NoFrame)
        self.nav.setStyleSheet("QListWidget{background:transparent;}")
        self.nav.setIconSize(QSize(26, 26))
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
        it.setSizeHint(QSize(0, 42))
        it.setFont(head_font(11))
        self.nav.addItem(it)
        return it

    def _heading(self, text):
        it = QListWidgetItem(text.upper())
        it.setFlags(Qt.ItemFlag.NoItemFlags)
        it.setSizeHint(QSize(0, 30))
        it.setTextAlignment(Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignLeft)
        it.setFont(head_font(8.5))
        it.setForeground(QColor(PAL["muted"]))
        self.nav.addItem(it)

    def _list(self):
        self.nav.blockSignals(True)
        self.nav.clear()
        for group, pages in GROUPS:
            if group:
                self._heading(group)
            for P in pages:
                it = self._item(P.title, P.icon, ("page", P.title))
                if self.stack_title() == P.title:
                    self.nav.setCurrentItem(it)
        self.nav.blockSignals(False)

    def stack_title(self):
        return getattr(self, "here", "")

    def _search(self, text):
        words = text.lower().split()
        if not words:
            self._list()
            return
        self.nav.blockSignals(True)
        self.nav.clear()
        hit = lambda *s: all(w in " ".join(s).lower() for w in words)
        for _, pages in GROUPS:
            for P in pages:
                if hit(P.title, P.about, P.words):
                    self._item(P.title, P.icon, ("page", P.title))
        for _, mods in Devices.found():
            for n, s, k, i in mods:
                if hit(n, s):
                    self._item(n, i, ("panel", k, n))
        if not self.nav.count():
            self._heading("Nothing found")
        self.nav.blockSignals(False)

    def _pick(self, it):
        key = it.data(KEY) if it else None
        if not key:
            return
        if key[0] == "panel":
            system.open_panel(key[1])
            self.say(f"{key[2]} opens in its own window.", "ok")
        else:
            self.go(key[1])

    # ---- pages are built the first time they are wanted
    def page(self, title):
        return self.pages[title][0]

    def go(self, title):
        P = next((p for _, ps in GROUPS for p in ps if p.title == title), None)
        if not P:
            return
        self.here = title
        if title not in self.pages:
            page = P(self)
            head = QWidget()
            h = QHBoxLayout(head)
            h.setContentsMargins(0, 0, 0, 4)
            h.setSpacing(16)
            h.addWidget(picture(P.icon, 52))
            v = QVBoxLayout()
            v.setSpacing(0)
            t = QLabel(P.title)
            t.setFont(head_font(20))
            v.addWidget(t)
            v.addWidget(muted(P.about))
            h.addLayout(v, 1)
            holder = QWidget()
            hv = QVBoxLayout(holder)
            hv.setContentsMargins(30, 24, 30, 24)
            hv.setSpacing(16)
            hv.addWidget(head)
            hv.addWidget(page, 1)
            sc = QScrollArea()
            sc.setWidgetResizable(True)
            sc.setFrameShape(QFrame.Shape.NoFrame)
            sc.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            sc.setWidget(holder)
            self.stack.addWidget(sc)
            self.pages[title] = (page, sc)
        page, sc = self.pages[title]
        self.stack.setCurrentWidget(sc)
        page.shown()
        if not self.find.text():
            for i in range(self.nav.count()):
                if self.nav.item(i).data(KEY) == ("page", title):
                    self.nav.blockSignals(True)
                    self.nav.setCurrentRow(i)
                    self.nav.blockSignals(False)

    # ---- the strip along the bottom
    def _activity(self):
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        self.pulse = Pulse()
        v.addWidget(self.pulse)
        bar = QWidget()
        bar.setObjectName("bar")
        bar.setStyleSheet(f"QWidget#bar{{background:{PAL['bg']};}}")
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
        self.log.setFixedHeight(190)
        self.log.setFrameShape(QFrame.Shape.NoFrame)
        self.log.setStyleSheet(skin.LOG_STYLE)
        self.log.setPlaceholderText("The commands this window runs, and what they print.")
        self.log.hide()
        v.addWidget(self.log)
        return w

    def details(self, on):
        self.log.setVisible(on)
        self.more.setChecked(on)
        self.more.setText("Hide details" if on else "Details")

    def say(self, text, tone=""):
        self.now.setText(text)
        self.now.setStyleSheet(f"color:{PAL[TONE[tone]]};")

    def _started(self, doing):
        self.say(doing)
        self.pulse.run(True)

    def _finished(self, code, says):
        self.pulse.run(False)
        self.say(says, "ok" if code == 0 else "warn" if says.startswith("Cancelled") else "bad")
        if self.here in self.pages:
            QTimer.singleShot(400, self.page(self.here).shown)

    def terminal(self, command):
        hold = f"{command}; echo; read -rp 'Press Enter to close. '"
        for prog, args in (("konsole", ["-e", "bash", "-c", hold]), ("kgx", ["-e", "bash -c " + shlex.quote(hold)]), ("foot", ["bash", "-c", hold]), ("xterm", ["-e", "bash", "-c", hold])):
            if system.have(prog):
                QProcess.startDetached(prog, args)
                self.say("Continue in the terminal window.", "ok")
                return
        self.say(f"Run this in a terminal:  {command}", "warn")


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP)
    app.setDesktopFileName("sudosoc-settings")
    skin.dress(app)
    w = Settings()
    if len(sys.argv) > 1:
        want = sys.argv[1].lower()
        for _, ps in GROUPS:
            for p in ps:
                if want in p.title.lower():
                    w.go(p.title)
                    break
    w.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
