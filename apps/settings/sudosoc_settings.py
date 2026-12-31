#!/usr/bin/env python3
"""
SUDOSOC Settings - the one place the system is configured from.

  sudosoc-settings [tab, section, or panel name]

Our own pages and Plasma's panels in one window: sections down the side,
tabs across the top and, where there are many, a second row under them.
Our pages drive the commands a terminal has, so the two
cannot disagree. A second start hands its request to the window that is
already open.

  panels.py   Plasma's panels, loaded into this window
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
                             QPlainTextEdit, QPushButton, QScrollArea, QStackedWidget, QTabBar, QVBoxLayout, QWidget)

import sudosoc_skin as skin  # noqa: E402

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
        self.pages, self.last, self.here = {}, {}, (None, None)       # built pages; last tab of each section; now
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
        side.setStyleSheet(f"QFrame#side{{background:{PAL['bg']};border:none;border-right:1px solid {PAL['border']};}}")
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
        self.nav.setIconSize(QSize(28, 28))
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
        it.setSizeHint(QSize(0, 46))
        it.setFont(skin.head_font(11))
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
        head.setObjectName("head")
        head.setStyleSheet(f"QWidget#head{{background:{skin.PAL['bg']};border-bottom:1px solid {skin.PAL['border']};}}")
        hv = QVBoxLayout(head)
        hv.setContentsMargins(24, 16, 24, 0)
        hv.setSpacing(10)
        h = QHBoxLayout()
        h.setSpacing(14)
        self.h_icon = QLabel()
        self.h_icon.setFixedSize(44, 44)
        h.addWidget(self.h_icon)
        tv = QVBoxLayout()
        tv.setSpacing(0)
        self.h_title = QLabel()
        self.h_title.setFont(skin.head_font(18))
        self.h_about = skin.muted("")
        tv.addWidget(self.h_title)
        tv.addWidget(self.h_about)
        h.addLayout(tv, 1)
        hv.addLayout(h)
        self.tabs = QTabBar()
        self.tabs.setDrawBase(False)
        self.tabs.setExpanding(False)
        self.tabs.setUsesScrollButtons(True)
        self.tabs.setElideMode(Qt.TextElideMode.ElideNone)
        self.tabs.setFont(skin.head_font(10.5))
        self.tabs.currentChanged.connect(self._tab)
        hv.addWidget(self.tabs)
        v.addWidget(head)
        # The second row, for sections whose tabs come in groups.
        P = skin.PAL
        self.subs = QTabBar()
        self.subs.setDrawBase(False)
        self.subs.setExpanding(False)
        self.subs.setUsesScrollButtons(True)
        self.subs.setElideMode(Qt.TextElideMode.ElideNone)
        self.subs.setFont(skin.head_font(10))
        self.subs.setStyleSheet(
            f"QTabBar{{background:transparent;}} QTabBar::tab{{padding:6px 14px;margin:0 6px 0 0;color:{P['muted']};background:transparent;border:1px solid {P['border']};}}"
            f"QTabBar::tab:hover{{color:{P['text']};border-color:{P['muted']};}} QTabBar::tab:selected{{color:{P['seltext']};background:{P['sel']};border-color:{P['sel']};border-left:3px solid {P['line']};}}")
        self.subs.currentChanged.connect(self._sub)
        self.sub_row = QWidget()
        self.sub_row.setObjectName("subrow")
        self.sub_row.setStyleSheet(f"QWidget#subrow{{border-bottom:1px solid {P['border']};}}")
        sv = QHBoxLayout(self.sub_row)
        sv.setContentsMargins(24, 10, 24, 10)
        sv.addWidget(self.subs, 1)
        v.addWidget(self.sub_row)
        self.stack = QStackedWidget()
        v.addWidget(self.stack, 1)
        return w

    def section(self, name):
        return next(s for s in self.sections if s.title == name)

    @staticmethod
    def group(s, t):
        """Which group of its section a tab is in: (its number, its tabs)."""
        return next(((i, ts) for i, (_, ts) in enumerate(s.groups) if t in ts), (0, s.tabs))

    def _tab(self, i):
        s = self.section(self.here[0])
        if s.groups:
            if 0 <= i < len(s.groups):
                name, ts = s.groups[i]
                t = next((t for t in ts if t.title == self.last.get((s.title, name))), ts[0])
                self._try(s, t)
        elif 0 <= i < len(s.tabs):
            self._try(s, s.tabs[i])

    def _sub(self, i):
        s = self.section(self.here[0])
        ts = self.group(s, self.current())[1]
        if 0 <= i < len(ts):
            self._try(s, ts[i])

    def current(self):
        s = self.section(self.here[0])
        return next(t for t in s.tabs if t.title == self.here[1])

    def _try(self, s, t):
        if t.title != self.here[1] and not self.go(t.title, s.title):
            self._rows(s, self.current(), False)        # stayed: put the bars back

    def _rows(self, s, t, fresh):
        """Both rows of tabs, showing where we are."""
        i, ts = self.group(s, t)
        top = [n for n, _ in s.groups] or [x.title for x in s.tabs]
        for bar, names, at in ((self.tabs, top, i if s.groups else ts.index(t)), (self.subs, [x.title for x in ts] if s.groups else [], ts.index(t) if s.groups else -1)):
            bar.blockSignals(True)
            if fresh or [bar.tabText(k) for k in range(bar.count())] != names:
                while bar.count():
                    bar.removeTab(0)
                for n in names:
                    bar.addTab(n)
            bar.setCurrentIndex(at)
            bar.blockSignals(False)
        self.tabs.setVisible(len(top) > 1)
        self.sub_row.setVisible(self.subs.count() > 1)

    def step(self, d):
        s = self.section(self.here[0])
        at = s.tabs.index(self.current())
        self._try(s, s.tabs[(at + d) % len(s.tabs)])

    def resolve(self, name, section=None):
        """(section, tab) for a tab, a section or a panel name."""
        n = name.lower().removeprefix("systemsettings:").strip("/").removesuffix(".desktop").removesuffix("_x11")
        spots = [(s, t) for s in self.sections for t in s.tabs if section in (None, s.title)]
        for test in (lambda s, t: (t.kcm if isinstance(t, self.K) else getattr(t, "stands_for", "")).lower() == n, lambda s, t: t.title.lower() == n):
            for s, t in spots:
                if test(s, t):
                    return s, t
        for s in self.sections:
            for name, ts in s.groups:
                if name.lower() == n:
                    return s, ts[0]
            if s.title.lower() == n and s.tabs:
                last = self.last.get(s.title)
                return s, next((t for t in s.tabs if t.title == last), s.tabs[0])
        return next(((s, t) for s, t in spots if t.title.lower().startswith(n)), None)

    def page(self, title):
        s, t = self.resolve(title)
        return self._built(s, t)[0]

    def _built(self, s, t):
        key = (s.title, t.title)
        if key not in self.pages:
            if isinstance(t, self.K):
                page = self.panels.Panel(self, t.kcm)
                self.stack.addWidget(page)
                self.pages[key] = (page, page)
            else:
                page = t(self)
                holder = QWidget()
                hv = QVBoxLayout(holder)
                hv.setContentsMargins(24, 20, 24, 24)
                hv.addWidget(page, 1)
                sc = QScrollArea()
                sc.setWidgetResizable(True)
                sc.setFrameShape(QFrame.Shape.NoFrame)
                sc.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
                sc.setWidget(holder)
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
        page = self.pages[self.here][0]
        if part and hasattr(page, "at"):
            page.at(part)
        return True

    def _go(self, name, section=None):
        spot = self.resolve(name, section) or self.resolve(name)
        if not spot:
            return False
        s, t = spot
        if (s.title, t.title) == self.here:
            return True
        if not self.leave():
            return False
        fresh = s.title != self.here[0]
        self.here = (s.title, t.title)
        self.last[s.title] = t.title
        if s.groups:
            self.last[(s.title, s.groups[self.group(s, t)[0]][0])] = t.title
        if fresh:
            self.h_icon.setPixmap(QIcon.fromTheme(s.icon).pixmap(QSize(44, 44)))
            self.h_title.setText(s.title)
        self._rows(s, t, fresh)
        self.h_about.setText(s.about if isinstance(t, self.K) else t.about)
        page, w = self._built(s, t)
        self.stack.setCurrentWidget(w)
        page.shown()
        if not self.find.text():
            self.nav.blockSignals(True)
            for i in range(self.nav.count()):
                if self.nav.item(i).data(KEY) == (s.title, None):
                    self.nav.setCurrentRow(i)
                    QTimer.singleShot(120, lambda: self.nav.currentItem() and self.nav.scrollToItem(self.nav.currentItem(), self.nav.ScrollHint.PositionAtCenter))
            self.nav.blockSignals(False)
        return True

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
        self.pulse = skin.Pulse()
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
    skin.follow(w, lambda: [w.here[1]])
    if want and not w.go(want):
        w.find.setText(want)
    w.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
