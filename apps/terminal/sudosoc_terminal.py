#!/usr/bin/env python3
"""
SUDOSOC Terminal - Konsole's engine in a window of our own.

  sudosoc-terminal                    a new window, in this folder
  sudosoc-terminal -e COMMAND ...     a new window that runs a command  [--hold]
  sudosoc-terminal -w FOLDER          a new window in a folder
  sudosoc-terminal --tab              a tab in the window that is open
  sudosoc-terminal --drop             the terminal that comes down from the top
  sudosoc-terminal set KEY=VALUE ...  change how it looks: prompt=slash size=12
  sudosoc-terminal get [KEY]          how it looks now, and what can be set

  engine.py   the terminal itself (bridge/ is the C++ it needs)
  chrome.py   the tabs and the status bar
  panel.py    the Customise column, which Settings shows too
  config.py   what was chosen, and the files that carry it out

Every window is in one process: a second start asks the first for a window.
"""
import json
import os
import pwd
import shlex
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parent / "common")]

from PyQt6.QtCore import QFileSystemWatcher, QPoint, QProcess, QSize, Qt, QTimer  # noqa: E402
from PyQt6.QtGui import QColor, QGuiApplication, QIcon, QKeySequence, QPainter, QPainterPath, QShortcut  # noqa: E402
from PyQt6.QtNetwork import QAbstractSocket, QLocalServer, QNetworkInterface  # noqa: E402
from PyQt6.QtWidgets import (QApplication, QFrame, QHBoxLayout, QInputDialog, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMenu, QMessageBox,  # noqa: E402
                             QScrollArea, QScrollBar, QSplitter, QStackedWidget, QVBoxLayout, QWidget)

import sudosoc_skin as skin  # noqa: E402
import config  # noqa: E402
import engine  # noqa: E402
import system  # noqa: E402
import terminal as identity  # noqa: E402
from chrome import Scan, Status, Tabs, load_now  # noqa: E402

NAME = "SUDOSOC Terminal"
TABS = skin.STATE / "terminal-tabs.json"
KEY = Qt.ItemDataRole.UserRole
HOME = str(Path.home())


def short(folder):
    return "~" + folder[len(HOME):] if folder == HOME or folder.startswith(HOME + "/") else folder


class Pane(QFrame):
    """One terminal, and what its shell last said about itself."""

    def __init__(self, tab, folder="", args=()):
        super().__init__()
        self.tab, self.facts, self.past, self.seen = tab, {}, [], None
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        self.edge = QFrame()
        self.edge.setFixedHeight(2)
        v.addWidget(self.edge)
        self.term = engine.Terminal(tab.win.keep, tab.win.app.profile, folder, args)
        v.addWidget(self.term, 1)
        self.setFocusProxy(self.term)
        self.scan = Scan(self)
        self.note = None
        self.term.started.connect(self.begun)
        self.term.ended.connect(lambda: tab.gone(self))
        self.term.folder_changed.connect(lambda _: tab.win.refresh())
        self.term.title_changed.connect(lambda _: tab.win.refresh())
        self.term.asked.connect(lambda w: {"split-view-left-right": tab.win.right, "split-view-top-bottom": tab.win.down, "edit-current-profile": lambda: tab.win.customise(True),
                                           "close-session": tab.win.close_pane}[w]())
        self.term.active.connect(lambda: tab.stirred(self))

    def begun(self):
        self.note = self.tab.win.app.run / str(self.term.pid)
        self.tab.win.app.watch(self)
        self.tab.win.refresh()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.scan.setGeometry(0, 2, self.width(), self.height() - 2)
        self.scan.raise_()

    def hear(self):
        """Read what prompt.sh wrote. True if a command has just finished."""
        try:
            r = self.note.read_text(errors="replace").split("\n")
        except OSError:
            return False
        if r[0] == "run" and len(r) >= 3 and r[2].isdigit():
            self.facts["since"] = int(r[2])
            return False
        if r[0] != "idle" or len(r) < 7 or not r[1].isdigit():
            return False                # caught between emptying and writing
        new = self.seen is not None and r[1] != self.seen
        self.seen = r[1]
        self.facts.update(since=None, branch=r[4], dirty=bool(r[5]))
        if new:
            self.facts.update(code=int(r[2]), took=int(r[3]) / 1e6, command=r[6])
            self.past = (self.past + [(int(r[2]), int(r[3]) / 1e6, r[6])])[-14:]
        return new


class Tab(QWidget):
    """One tab: a terminal, or several side by side."""

    def __init__(self, win, folder="", args=()):
        super().__init__()
        self.win, self.name, self.stir = win, "", False
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        self.root = self._splitter(Qt.Orientation.Horizontal)
        v.addWidget(self.root)
        self.panes = []
        self.focus = self._add(self.root, 0, folder, args)

    def _splitter(self, way):
        s = QSplitter(way)
        s.setHandleWidth(2)
        s.setChildrenCollapsible(False)
        return s

    def _add(self, where, at, folder, args=()):
        p = Pane(self, folder, args)
        self.panes.append(p)
        where.insertWidget(at, p)
        return p

    def split(self, way):
        old = self.focus
        par, at = old.parentWidget(), old.parentWidget().indexOf(old)
        if par.count() == 1:
            par.setOrientation(way)
        elif par.orientation() != way:
            sizes = par.sizes()
            s = self._splitter(way)
            par.insertWidget(at, s)
            s.addWidget(old)
            par.setSizes(sizes)
            par, at = s, 0
        room = par.sizes()
        new = self._add(par, at + 1, old.term.folder())
        half = room[at] // 2
        par.setSizes(room[:at] + [half, room[at] - half] + room[at + 1:])
        self.focus = new
        self.mark()
        new.setFocus()

    def gone(self, pane):
        """Its shell has ended."""
        if pane not in self.panes:
            return
        self.panes.remove(pane)
        self.win.app.forget(pane)
        par = pane.parentWidget()
        pane.setParent(None)
        pane.deleteLater()
        while isinstance(par, QSplitter) and par is not self.root and par.count() <= 1:
            up = par.parentWidget()
            if par.count() == 1:
                sizes, at = up.sizes(), up.indexOf(par)
                up.insertWidget(at, par.widget(0))
                par.setParent(None)
                up.setSizes(sizes)
            else:
                par.setParent(None)
            par.deleteLater()
            par = up
        if not self.panes:
            self.win.drop_tab(self)
            return
        if self.focus is pane:
            self.focus = self.panes[-1]
            self.focus.setFocus()
        self.mark()
        self.win.refresh()

    def mark(self):
        """With several terminals, a red edge on the one that is typed into."""
        c, many = self.win.app.pal["colors"], len(self.panes) > 1
        bar = (f"QScrollBar:vertical{{background:{c['bg']};width:9px;margin:0;border:none;}} QScrollBar::handle:vertical{{background:{c['border']};min-height:36px;margin:2px 2px 2px 3px;}}"
               f"QScrollBar::handle:vertical:hover{{background:{c['line']};}} QScrollBar::add-line,QScrollBar::sub-line,QScrollBar::add-page,QScrollBar::sub-page{{background:none;height:0;border:none;}}")
        for p in self.panes:
            for s in p.term.view.findChildren(QScrollBar):
                if s.styleSheet() != bar:
                    s.setStyleSheet(bar)
            p.edge.setVisible(many)
            p.edge.setStyleSheet(f"background:{c['line'] if p is self.focus else c['surface2']};border:none;")
        for s in self.findChildren(QSplitter):
            s.setStyleSheet(f"QSplitter::handle{{background:{c['border']};}}")

    def stirred(self, _pane):
        # A shell that redraws its line because the window changed is no news.
        if self.win.tab() is not self and not self.stir and time.monotonic() > self.win.still:
            self.stir = True
            self.win.refresh()

    def beside(self, dx, dy):
        """The nearest pane in a direction."""
        here = self.focus.mapTo(self, self.focus.rect().center())
        best = None
        for p in self.panes:
            d = p.mapTo(self, p.rect().center()) - here
            along = d.x() * dx + d.y() * dy
            if p is not self.focus and along > 0:
                far = along + 3 * abs(d.x() * dy + d.y() * dx)
                best = min(best or (far, p), (far, p), key=lambda b: b[0])
        if best:
            best[1].setFocus()

    def title(self):
        run = self.focus.term.running()
        return self.name or run or (Path(self.focus.term.folder()).name if self.focus.term.folder() != HOME else "~") or "/"

    def state(self):
        if any(p.term.running() for p in self.panes):
            return "run"
        return "new" if self.stir else "bad" if self.focus.facts.get("code") else ""


class Commands(QFrame):
    """Type to find anything the terminal can do, or a saved command."""

    def __init__(self, win):
        super().__init__(win)
        self.win = win
        P = skin.PAL
        self.setObjectName("commands")
        self.setStyleSheet(f"QFrame#commands{{background:{P['surface']};border:1px solid {P['border']};border-top:2px solid {P['line']};}} QListWidget{{background:transparent;}}")
        v = QVBoxLayout(self)
        v.setContentsMargins(12, 12, 12, 12)
        v.setSpacing(8)
        self.line, self.list = QLineEdit(), QListWidget()
        self.line.setPlaceholderText("What do you want to do?")
        self.line.setClearButtonEnabled(True)
        self.list.setFrameShape(QFrame.Shape.NoFrame)
        self.list.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        v.addWidget(self.line)
        v.addWidget(self.list)
        self.line.textChanged.connect(self.sift)
        self.line.installEventFilter(self)
        self.list.itemClicked.connect(self.use)
        self.hide()

    def open(self):
        self.acts = self.win.commands()
        self.line.clear()
        self.sift("")
        w = min(620, self.win.width() - 40)
        self.setGeometry((self.win.width() - w) // 2, 46, w, min(430, self.win.height() - 110))
        self.show()
        self.raise_()
        self.line.setFocus()

    def sift(self, text):
        words = text.lower().split()
        self.list.clear()
        for i, (name, note, _) in enumerate(self.acts):
            hay = f"{name} {note}".lower()
            if all(w in hay for w in words):
                it = QListWidgetItem()
                it.setData(KEY, i)
                it.setSizeHint(QSize(0, 34))
                row = QWidget()
                row.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
                h = QHBoxLayout(row)
                h.setContentsMargins(10, 0, 10, 0)
                h.addWidget(QLabel(name), 1)
                n = skin.muted(note, 12)
                n.setMaximumWidth(320)
                h.addWidget(n)
                self.list.addItem(it)
                self.list.setItemWidget(it, row)
        self.list.setCurrentRow(0)

    def use(self, it):
        self.shut()
        if it:
            self.acts[it.data(KEY)][2]()

    def shut(self):
        self.hide()
        if self.win.tab():
            self.win.tab().focus.setFocus()

    def eventFilter(self, _o, e):
        if e.type() == e.Type.KeyPress:
            k = e.key()
            if k == Qt.Key.Key_Escape:
                self.shut()
            elif k in (Qt.Key.Key_Down, Qt.Key.Key_Up):
                n = self.list.count()
                if n:
                    self.list.setCurrentRow((self.list.currentRow() + (1 if k == Qt.Key.Key_Down else -1)) % n)
            elif k in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                self.use(self.list.currentItem())
            else:
                return False
            return True
        if e.type() == e.Type.FocusOut and self.isVisible():
            QTimer.singleShot(0, lambda: self.isVisible() and not self.line.hasFocus() and self.hide())
        return False


class Corner(QWidget):
    """A lower corner of the terminal that comes down from the top. It hangs from
    the edge of the screen and has no frame, so its roundness is cut out here."""

    def __init__(self, window, right):
        super().__init__(window)
        self.right, self.r = right, skin.FORM["rw"]
        self.setFixedSize(self.r, self.r)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def paintEvent(self, _):
        p, r = QPainter(self), self.r
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self.right:
            p.translate(r, 0)
            p.scale(-1, 1)
        cut = QPainterPath()
        cut.moveTo(0, 0)
        cut.arcTo(0, -r, 2 * r, 2 * r, 180, 90)
        cut.lineTo(0, r)
        cut.closeSubpath()
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationOut)
        p.fillPath(cut, QColor("#000000"))
        p.end()


class Window(QWidget):
    def __init__(self, app, tabs, drop=False):
        """tabs: [(folder, arguments, name)]"""
        super().__init__()
        self.app, self.is_drop, self.closing = app, drop, False
        self.still = 0                      # until when output elsewhere means nothing
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowIcon(QIcon.fromTheme("sudosoc-terminal"))
        self.setWindowTitle(NAME)
        self.resize(1080, 680)
        self.setMinimumSize(420, 220)
        self._keys()
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        self.bar, self.status, self.stack = Tabs(), Status(), QStackedWidget()
        v.addWidget(self.bar)
        mid = QHBoxLayout()
        mid.setSpacing(0)
        mid.addWidget(self.stack, 1)
        self.side = None
        self.mid = mid
        v.addLayout(mid, 1)
        v.addWidget(self.status)
        self.bar.picked.connect(self.pick)
        self.bar.closed.connect(lambda i: self.close_tab(self.stack.widget(i)))
        self.bar.renamed.connect(self.rename)
        self.bar.moved.connect(self.move_tab)
        self.bar.tool.connect(lambda t: {"plus": self.new_tab, "right": self.right, "down": self.down, "find": self.find, "command": self.palette_, "tune": self.customise}[t]())
        self.bar.menu.connect(self.tab_menu)
        self.status.act.connect(self.chip)
        self.said = QLabel(self)
        self.said.hide()
        self.corners = [Corner(self, r) for r in (False, True)] if drop else []
        self.said_t = QTimer(self, singleShot=True, interval=3600)
        self.said_t.timeout.connect(self.said.hide)
        self.box = Commands(self)
        self.dress()
        for folder, args, name in tabs:
            self.new_tab(folder, args, name)
        self.pick(0)

    # ---- keys
    def _keys(self):
        C = "Ctrl+Shift+"
        self.keymap = [
            (C + "T", "New tab", lambda: self.new_tab()), (C + "N", "New window", lambda: self.app.window(folder=self.folder())),
            (C + "W", "Close this terminal", self.close_pane), (C + "R", "Split to the right", self.right), (C + "D", "Split downwards", self.down),
            (C + "Left", "Go to the terminal on the left", lambda: self.tab().beside(-1, 0)), (C + "Right", "Go to the terminal on the right", lambda: self.tab().beside(1, 0)),
            (C + "Up", "Go to the terminal above", lambda: self.tab().beside(0, -1)), (C + "Down", "Go to the terminal below", lambda: self.tab().beside(0, 1)),
            ("Ctrl+Tab", "Next tab", lambda: self.step(1)), (C + "Tab", "Previous tab", lambda: self.step(-1)),
            (C + "C", "Copy", lambda: self.do("edit_copy")), (C + "V", "Paste", lambda: self.do("edit_paste")), (C + "A", "Select everything", lambda: self.do("select-all")),
            (C + "F", "Find", self.find), (C + "K", "Clear, with the history", lambda: self.do("clear-history-and-reset")),
            ("Ctrl++", "Larger text", lambda: self.app.change(size=self.app.s["size"] + 1)), ("Ctrl+-", "Smaller text", lambda: self.app.change(size=self.app.s["size"] - 1)),
            ("Ctrl+0", "Text back to its size", lambda: self.app.change(size=config.DEFAULTS["size"])),
            (C + "P", "Commands", self.palette_), ("Ctrl+,", "Customise", self.customise), ("F11", "Full screen", self.full)]
        self.wanted = set()
        for keys, _, act in self.keymap + [("Ctrl+=", "", lambda: self.app.change(size=self.app.s["size"] + 1))] + [(f"Alt+{i}", "", lambda i=i: self.pick(i - 1)) for i in range(1, 10)]:
            q = QKeySequence(keys)
            QShortcut(q, self, act)
            self.wanted.add((q[0].key().value, q[0].keyboardModifiers().value))
        self.wanted.add((Qt.Key.Key_Backtab.value, (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier).value))

    def keep(self, key, mods):
        return (key, mods & ~Qt.KeyboardModifier.KeypadModifier.value) in self.wanted

    # ---- tabs
    def tab(self):
        return self.stack.currentWidget()

    def all(self):
        return [self.stack.widget(i) for i in range(self.stack.count())]

    def folder(self):
        return self.tab().focus.term.folder() if self.tab() else HOME

    def new_tab(self, folder=None, args=(), name=""):
        t = Tab(self, folder if folder is not None else self.folder(), args)
        t.name = name or (Path((shlex.split(args[2], comments=False) if args[:2] == ["bash", "-c"] and args[2:] and "'" not in args[2] else list(args))[0]).name if args else "")
        i = self.stack.insertWidget(self.stack.currentIndex() + 1, t)
        t.mark()
        self.pick(i)

    def pick(self, i):
        if 0 <= i < self.stack.count():
            self.stack.setCurrentIndex(i)
            t = self.tab()
            t.stir = False
            self.still = time.monotonic() + 1.5
            for x in self.all():
                for p in x.panes:
                    p.term.watch(x is not t)
            t.focus.setFocus()
            self.refresh()

    def step(self, d):
        self.pick((self.stack.currentIndex() + d) % self.stack.count())

    def move_tab(self, a, b):
        t, here = self.stack.widget(a), self.tab()
        self.stack.removeWidget(t)
        self.stack.insertWidget(b, t)
        self.stack.setCurrentWidget(here)
        self.refresh()

    def rename(self, i, name):
        t = self.stack.widget(i)
        if t:
            t.name = "" if name == t.title() and not t.name else name
            t.focus.setFocus()
            self.refresh()

    def drop_tab(self, t):
        """All its terminals have ended."""
        self.stack.removeWidget(t)
        t.deleteLater()
        if not self.stack.count():
            self.closing = True
            self.close()
            return
        self.pick(self.stack.currentIndex())

    def busy(self, panes):
        return [p.term.running() for p in panes if p.term.running()]

    def sure(self, panes, what):
        run = self.busy(panes)
        if not run:
            return True
        names = ", ".join(dict.fromkeys(run))
        return QMessageBox.question(self, "Still running", f"{names} is still running and will be stopped. Close {what}?") == QMessageBox.StandardButton.Yes

    def close_tab(self, t):
        if t and self.sure(t.panes, "the tab"):
            for p in list(t.panes):
                p.term.close_shell()

    def close_pane(self):
        p = self.tab().focus
        if self.sure([p], "it"):
            p.term.close_shell()

    def right(self):
        self.tab().split(Qt.Orientation.Horizontal)
        self.refresh()

    def down(self):
        self.tab().split(Qt.Orientation.Vertical)
        self.refresh()

    def do(self, name):
        self.tab().focus.term.do(name)

    def find(self):
        self.do("edit_find")

    def full(self):
        self.showNormal() if self.isFullScreen() else self.showFullScreen()

    def tab_menu(self, i, at):
        t, m = self.stack.widget(i), QMenu(self)
        for name, act in (("Rename", lambda: self.bar.rename(i)), ("Another like it", lambda: self.new_tab(t.focus.term.folder())), ("Move to a window of its own", lambda: self.app.window(folder=t.focus.term.folder()) if self.sure(t.panes, "it here") and not self._shut(t) else None),
                          ("Close the others", lambda: [self.close_tab(x) for x in self.all() if x is not t]), ("Close", lambda: self.close_tab(t))):
            if name == "Close the others" and self.stack.count() < 2 or name.startswith("Move"):
                continue
            m.addAction(name).triggered.connect(lambda _=0, a=act: a())
        m.exec(at)

    # ---- what is shown around the terminal
    def dress(self):
        c, s = self.app.pal["colors"], self.app.s
        self.bar.colours(c)
        self.status.colours(c)
        self.status.setVisible(s["bar"])
        self.status.set(chips=s["chips"], recording=self.app.journal())
        self.said.setStyleSheet(f"background:{c['surface2']};color:{c['text']};border:1px solid {c['border']};border-left:3px solid {c['line']};padding:9px 16px;")
        self.still = time.monotonic() + 1.5
        for t in self.all():
            t.mark()
            for p in t.panes:
                p.term.set(self.app.profile)
                p.scan.much, p.scan.glow = s["scanlines"], c["line"]
                p.scan.setVisible(s["scanlines"] > 0)
                p.scan.update()
        if self.isVisible():
            engine.blur(self, s["blur"] and s["opacity"] < 100)
        self.refresh()

    def showEvent(self, e):
        super().showEvent(e)
        self.dress()

    def refresh(self):
        t = self.tab()
        if not t or self.closing:
            return
        self.bar.setVisible(self.app.s["tabs"] == "always" or self.stack.count() > 1)
        self.bar.show_tabs([{"text": x.title(), "state": x.state(), "tip": short(x.focus.term.folder())} for x in self.all()], self.stack.currentIndex())
        p = t.focus
        folder, run = short(p.term.folder()), p.term.running()
        self.setWindowTitle(f"{run} - {folder}" if run else f"{os.environ.get('USER', 'user')}: {folder}")
        f = dict(self.app.facts, **p.facts, folder=folder if len(folder) < 44 else "..." + folder[-40:], program=run)
        self.status.set(facts=f, past=p.past, mode=self.app.mode, going=self.app.going, until=self.app.until)

    def say(self, text, tone="line"):
        c = self.app.pal["colors"]
        self.said.setStyleSheet(self.said.styleSheet().rsplit("border-left", 1)[0] + f"border-left:3px solid {c[tone]};padding:9px 16px;")
        self.said.setText(text)
        self.said.adjustSize()
        self.said.move((self.width() - self.said.width()) // 2, self.height() - self.said.height() - (46 if self.status.isVisible() else 16))
        self.said.show()
        self.said.raise_()
        self.said_t.start()

    # ---- the status bar
    def type(self, command, enter=False):
        """Put a command at the prompt; it runs only when asked to."""
        p = self.tab().focus
        if p.term.running():
            self.say(f"{p.term.running()} is running here. Try when it has finished.", "warning")
            return
        p.term.type(command + ("\n" if enter else ""))
        p.setFocus()

    def chip(self, key):
        p = self.tab().focus
        if key in ("locked", "lab"):
            self.app.switch(key, self)
        elif key == "ends":
            m = QMenu(self)
            for name, how in (("Lab for one hour", "1h"), ("Lab for two hours", "2h"), ("Lab for four hours", "4h"), ("Lab until I switch back", "")):
                m.addAction(name).triggered.connect(lambda _=0, h=how: self.app.switch("lab", self, h))
            m.exec(self.status.mapToGlobal(QPoint(90, -m.sizeHint().height())))
        elif key == "mode":
            QProcess.startDetached("sudosoc-settings", ["Mode"])
        elif key == "record":
            self.journal()
        elif key == "scope":
            self.scope()
        elif key == "git":
            self.type(" git status", True)
        elif key == "folder":
            QProcess.startDetached("xdg-open", [p.term.folder()])
        elif key == "pulse":
            m = QMenu(self)
            for code, _, cmd in reversed(p.past):
                if cmd:
                    m.addAction(("" if code == 0 else f"[{code}]  ") + (cmd if len(cmd) < 70 else cmd[:67] + "...").replace("&", "&&")).triggered.connect(lambda _=0, c=cmd: self.type(c))
            if m.actions():
                h = m.sizeHint()
                at = next((s[0] for s in self.status.spots if s[1] == "pulse"), None)
                m.exec(self.status.mapToGlobal(QPoint(int(at.x()) if at else 0, -h.height())))
        elif key == "address" and self.app.facts.get("address"):
            QGuiApplication.clipboard().setText(self.app.facts["address"])
            self.say(f"{self.app.facts['address']} is copied.", "success")
        elif key == "load":
            QProcess.startDetached("sudosoc-monitor", [])
        elif key in ("menu", "clock", "kernel"):
            self.customise(True)

    def scope(self):
        now = " ".join(self.app.facts.get("scope") or [])
        text, ok = QInputDialog.getText(self, "Scope", "The targets you have permission for: networks, addresses or domains.\nTools aimed anywhere else do not start. Leave it empty for no scope.", text=now)
        if ok:
            r = subprocess.run(["sudosoc-scope", *(["set", *text.split()] if text.strip() else ["off"])], capture_output=True, text=True)
            self.app.look_around()
            self.say((r.stdout if r.returncode == 0 else r.stderr).strip().split("\n")[0], "success" if r.returncode == 0 else "error")

    def journal(self):
        f = skin.STATE / "journal"
        if f.exists():
            f.unlink()
            self.say(f"The journal is closed. It is in {short(str(config.JOURNAL))}", "success")
        else:
            f.parent.mkdir(parents=True, exist_ok=True)
            f.touch()
            self.say("Every command is written down from now on, with its time, folder and result. Passwords typed in a command are too.", "warning")
        for w in self.app.windows:
            w.dress()

    # ---- the rest
    def customise(self, show=None):
        want = show if show is not None else not (self.side and self.side.isVisible())
        if want and not self.side:
            from panel import Panel
            self.panel = Panel()
            self.panel.changed.connect(self.app.take)
            hold = QWidget()
            h = QVBoxLayout(hold)
            h.setContentsMargins(18, 16, 18, 18)
            h.addWidget(self.panel)
            self.side = QScrollArea()
            self.side.setObjectName("side")
            self.side.setFixedWidth(352)
            self.side.setWidgetResizable(True)
            self.side.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            self.side.setFrameShape(QFrame.Shape.NoFrame)
            self.side.setAutoFillBackground(True)
            self.side.setStyleSheet(f"QScrollArea#side{{border-left:1px solid {skin.PAL['border']};}}")
            self.side.setWidget(hold)
            self.mid.addWidget(self.side)
        if self.side:
            if want and self.width() < 900 and not self.isMaximized() and not self.is_drop:
                self.resize(self.width() + 352, self.height())
            self.side.setVisible(want)
        self.bar.on = {"tune"} if want else set()
        self.bar.update()
        if not want:
            self.tab().focus.setFocus()

    def palette_(self):
        self.box.shut() if self.box.isVisible() else self.box.open()

    def commands(self):
        """[(name, small print, what it does)]"""
        a = self.app
        out = [(n, "saved: " + c, lambda c=c: self.type(c)) for n, c in config.snippets()]
        out += [(n, k, f) for k, n, f in self.keymap if n != "Commands"]
        if a.mode:
            out.append(("Lab for two hours", "then it locks itself", lambda: a.switch("lab", self, "2h")))
            out.append(("Switch to lab", "private networks can reach this machine", lambda: a.switch("lab", self)) if a.mode == "locked" else ("Switch to locked", "nothing gets in", lambda: a.switch("locked", self)))
        out += [("Set the scope", "tools aimed anywhere else do not start", self.scope),
                ("Stop the journal" if a.journal() else "Start the journal", "write every command down", self.journal),
                ("Open the journals", "", lambda: (config.JOURNAL.mkdir(parents=True, exist_ok=True), QProcess.startDetached("xdg-open", [str(config.JOURNAL)]))),
                ("Save what is on the screen", "to a file", lambda: self.do("file_save_as")),
                ("Edit saved commands", "", lambda: QProcess.startDetached("xdg-open", [str(config.SNIPPETS)])),
                ("Rename the tab", "", lambda: self.bar.rename(self.stack.currentIndex()))]
        out += [(f"Prompt: {n}", "", lambda k=k: a.change(prompt=k)) for k, n in identity.PROMPTS.items()]
        out += [("Colours: as the system", "", lambda: a.change(scheme="system", accent=""))]
        out += [(f"Colours: {t['name']}", "", lambda k=k: a.change(scheme=k, accent="")) for k, t in {**config.own(), **skin.themes()}.items()]
        return out

    def changeEvent(self, e):
        super().changeEvent(e)
        if e.type() == e.Type.ActivationChange and self.isActiveWindow() and not self.box.isVisible() and self.tab() and not self.focusWidget():
            self.tab().focus.setFocus()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.still = time.monotonic() + 1.5
        for c in self.corners:
            c.move(self.width() - c.r if c.right else 0, self.height() - c.r)
            c.raise_()

    def closeEvent(self, e):
        panes = [p for t in self.all() for p in t.panes]
        if not self.closing and not self.sure(panes, "the window"):
            e.ignore()
            return
        self.app.closed(self)
        self.closing = True
        for p in panes:
            self.app.forget(p)
            p.term.blockSignals(True)
            p.term.close_shell()
        e.accept()


class App:
    """What the windows share."""

    def __init__(self, qt):
        self.qt, self.windows, self.drop, self.going = qt, [], None, ""
        self.run = config.RUN
        self.until = 0
        self.mode, self.facts, self.cpu = "", {"kernel": os.uname().release.split("-")[0]}, None
        self.panes = {}
        self.s = config.read()
        self.run.mkdir(parents=True, exist_ok=True)
        for f in self.run.iterdir():        # left by shells that are gone
            if f.name.isdigit() and not Path("/proc", f.name).exists():
                f.unlink(missing_ok=True)
        os.environ["SUDOSOC_TERMINAL"] = "1"
        os.environ["COLORTERM"] = "truecolor"
        if not os.environ.get("SHELL"):     # Konsole would complain in every tab
            os.environ["SHELL"] = pwd.getpwuid(os.getuid()).pw_shell or "/bin/bash"
        config.write(self.s)
        self.recolour()
        self.runner = system.Runner()
        self.runner.finished.connect(self._switched)
        self.eyes = QFileSystemWatcher()
        self.eyes.fileChanged.connect(self._file)
        self.eyes.directoryChanged.connect(self._folder)
        for d in (config.CONFIG.parent, skin.STATE, self.run, config.MODE.parent):
            if d.is_dir():
                self.eyes.addPath(str(d))
        self.stamp = config.CONFIG.stat().st_mtime_ns
        self.theme = skin.current()
        self.save = QTimer(singleShot=True, interval=250)
        self.save.timeout.connect(self._save)
        self.soon = QTimer(singleShot=True, interval=60)
        self.soon.timeout.connect(self.look_around)
        self.clock = QTimer(interval=1000)
        self.clock.timeout.connect(self._second)
        self.beat = 0
        self.clock.start()
        qt.focusChanged.connect(self._focus)
        self.look_around()

    # ---- settings
    def recolour(self):
        self.pal = config.palette(self.s)
        self.profile = config.konsole(self.pal, self.s)
        config.tell_shells(self.pal)
        config.share(self.s)

    def take(self, s):
        """A new set of choices, from a panel or a key: shown now, written shortly."""
        self.s = config.clean(s)
        self.recolour()
        for w in self.windows:
            w.dress()
            if w.side and w.panel.s != self.s:
                w.panel.refresh(self.s)
        self.save.start()

    def change(self, **k):
        self.take(dict(self.s, **k))

    def _save(self):
        config.write(self.s)
        self.stamp = config.CONFIG.stat().st_mtime_ns

    # ---- things that change by themselves
    def watch(self, pane):
        self.panes[str(pane.note)] = pane
        if pane.note.exists():
            self.eyes.addPath(str(pane.note))
            pane.hear()

    def forget(self, pane):
        if not pane.note:
            return
        self.eyes.removePath(str(pane.note))
        self.panes.pop(str(pane.note), None)
        pane.note.unlink(missing_ok=True)

    def _folder(self, d):
        if d == str(self.run):
            for f, p in self.panes.items():
                if f not in self.eyes.files() and Path(f).exists():
                    self.eyes.addPath(f)
                    self._file(f)
        else:
            self.soon.start()

    def _file(self, f):
        p = self.panes.get(f)
        if not p:
            self.soon.start()
            return
        if p.hear() and p.facts["took"] >= 20 and not p.window().isActiveWindow():
            ok = p.facts["code"] == 0
            subprocess.Popen(["notify-send", "-a", NAME, "-i", "sudosoc-terminal", "Finished" if ok else f"Failed with code {p.facts['code']}", (p.facts["command"] or "A command")[:120]],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) if system.have("notify-send") else None
        # Konsole notices the return to the prompt a moment after the shell says so.
        QTimer.singleShot(40, p.tab.win.refresh)

    def look_around(self):
        """The mode, the scope, the theme, and choices made in Settings."""
        was, self.mode = self.mode, system.read(config.MODE) if config.MODE.exists() else ""
        until = system.read(config.MODE.with_name("mode-until"))
        self.until = int(until) if until.isdigit() else 0
        if was == "lab" and self.mode == "locked" and not self.going and self.windows:
            self.windows[-1].say("The time for lab is over. Locked again.", "success")
        self.facts["scope"] = system.read(skin.STATE / "scope").split()
        for f in (config.MODE, skin.STATE / "scope", skin.STATE / "theme"):
            if f.exists() and str(f) not in self.eyes.files():
                self.eyes.addPath(str(f))
        fresh = False
        try:
            n = config.CONFIG.stat().st_mtime_ns
        except OSError:
            n = self.stamp
        if n != self.stamp and not self.save.isActive():
            self.stamp, self.s, fresh = n, config.read(), True
        if skin.current() != self.theme:
            self.theme, fresh = skin.current(), True
        if fresh:
            self.recolour()
        for w in self.windows:
            if fresh:
                w.dress()
                if w.side:
                    w.panel.refresh(self.s)
            w.status.set(recording=self.journal())
            w.refresh()

    def _second(self):
        if self.beat % 5 == 0:
            self._address()
        if self.beat % 2 == 0 and "load" in self.s["chips"]:
            self.facts["load"], self.cpu = load_now(self.cpu)
        self.beat += 1
        for w in self.windows:
            if w.isVisible() and not w.isMinimized():
                w.refresh()

    def _address(self):
        """A VPN's address if there is one: on an engagement it is the one a target sees."""
        best = None
        F = QNetworkInterface.InterfaceFlag
        for i in QNetworkInterface.allInterfaces():
            if not i.flags() & F.IsUp or i.flags() & F.IsLoopBack or i.name().startswith(("docker", "br-", "veth", "virbr", "waydroid", "vmnet")):
                continue
            for a in i.addressEntries():
                if a.ip().protocol() == QAbstractSocket.NetworkLayerProtocol.IPv4Protocol:
                    vpn = i.name().startswith(("tun", "tap", "wg", "ppp", "tailscale", "proton", "nordlynx", "mullvad"))
                    if best is None or vpn and not best[1]:
                        best = (a.ip().toString(), i.name() if vpn else "")
        self.facts["address"], self.facts["vpn"] = best or ("", "")

    def journal(self):
        return (skin.STATE / "journal").exists()

    def _focus(self, _old, new):
        while new and not isinstance(new, Pane):
            new = new.parentWidget()
        if new and new.tab.focus is not new:
            new.tab.focus = new
            new.tab.mark()
            new.tab.win.refresh()

    # ---- lab and locked
    def switch(self, mode, win, ends=None):
        if mode == self.mode and ends is None or self.going:
            return
        self.asked = win
        if self.runner.run(["locked"] if mode == "locked" else ["sudosoc-mode", mode, *(["--for", ends] if ends else [])], f"Switching to {mode}", "lab" if mode == "lab" else "locked", root="easy" if mode == "locked" else True):
            self.going = mode
            win.refresh()

    def _switched(self, code, says):
        self.look_around()
        self.going = ""
        self.look_around()
        if self.asked in self.windows:
            if code == 0:
                self.asked.say("Locked. Nothing gets in." if says == "locked" else "Lab. Private networks can reach this machine; " + (f"it locks itself at {time.strftime('%H:%M', time.localtime(self.until))}." if self.until else "switch back when you finish."), "success" if says == "locked" else "warning")
            else:
                self.asked.say(says.replace("Details has the reason.", "Try it in a tab: sudo sudosoc-mode"), "error")

    # ---- windows
    def window(self, folder="", args=(), tabs=None, drop=False):
        w = Window(self, tabs or [(folder, args, "")], drop)
        self.windows.append(w)
        if drop:
            g = QGuiApplication.primaryScreen().availableGeometry()
            size = int(g.width() * .74), int(g.height() * .52)
            if not engine.drop(w, *size):
                w.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
                w.setGeometry(g.x() + (g.width() - size[0]) // 2, g.y(), *size)
        w.show()
        w.activateWindow()
        w.tab().focus.setFocus()
        return w

    def closed(self, w):
        if w is self.drop:
            self.drop = None
        elif self.s["restore"] and len([x for x in self.windows if not x.is_drop]) == 1:
            TABS.parent.mkdir(parents=True, exist_ok=True)
            TABS.write_text(json.dumps([[t.focus.term.folder(), t.name] for t in w.all()]))
        if w in self.windows:
            self.windows.remove(w)
        # The drop-down may be out of sight with something running in it, which
        # Qt would not count as a window that is still open.
        if not self.windows:
            QTimer.singleShot(0, self.qt.quit)

    def remembered(self):
        if not self.s["restore"]:
            return None
        try:
            return [(str(f), (), str(n)) for f, n in json.loads(TABS.read_text())][:20] or None
        except (OSError, ValueError, TypeError):
            return None

    def ask(self, r, first=False):
        """A request from a command line: {"folder", "args", "tab", "drop", "customise"}."""
        folder, args = r.get("folder") or HOME, r.get("args") or []
        if r.get("drop"):
            if self.drop:
                if self.drop.isVisible():
                    self.drop.hide()
                else:
                    self.drop.show()
                    self.drop.activateWindow()
                    self.drop.tab().focus.setFocus()
            else:
                self.drop = self.window(folder=folder, drop=True)
            return
        last = next((w for w in reversed(self.windows) if not w.is_drop), None)
        if last and (r.get("tab") or r.get("customise") and not args):
            if not r.get("customise"):
                last.new_tab(folder, args)
            last.showNormal() if last.isMinimized() else last.show()
            last.raise_()
            last.activateWindow()
        else:
            plain = not args and folder == HOME
            last = self.window(folder, args, self.remembered() if first and plain else None)
        if r.get("customise"):
            last.customise(True)

    def listen(self):
        full = f"sudosoc-terminal-{os.getuid()}"
        QLocalServer.removeServer(full)
        self.server = QLocalServer()
        self.server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)

        def asked():
            c = self.server.nextPendingConnection()

            def got():
                token, _, want = bytes(c.readAll()).decode(errors="replace").partition("\n")
                if token:
                    os.environ["XDG_ACTIVATION_TOKEN"] = token
                try:
                    self.ask(json.loads(want))
                except ValueError:
                    pass
            c.readyRead.connect(got)
            if c.bytesAvailable():
                got()
        self.server.newConnection.connect(asked)
        self.server.listen(full)


def request(a):
    """The command line, as a request."""
    r, hold = {"folder": os.getcwd()}, False
    while a:
        x = a.pop(0)
        if x in ("-e", "-x", "--"):
            r["args"], a = a, []
        elif x in ("-w", "--workdir", "--working-directory") and a:
            r["folder"] = os.path.abspath(os.path.expanduser(a.pop(0)))
        elif x.startswith(("--workdir=", "--working-directory=")):
            r["folder"] = os.path.abspath(os.path.expanduser(x.split("=", 1)[1]))
        elif x in ("--hold", "--noclose"):
            hold = True
        elif x in ("--tab", "--new-tab"):
            r["tab"] = True
        elif x == "--drop":
            r["drop"], r["folder"] = True, HOME
        elif x in ("-p", "--profile", "--layout", "--tabs-from-file", "-T", "--title", "--geometry") and a:
            a.pop(0)                    # what Konsole and xterm take; nothing here to do with it
        elif x == "--customise":
            r["customise"] = True
        elif os.path.isdir(x):
            r["folder"] = os.path.abspath(x)
    args = r.get("args")
    if args and (hold or len(args) == 1 and " " in args[0]):
        line = args[0] if len(args) == 1 else shlex.join(args)
        r["args"] = ["bash", "-c", line + ("; echo; read -rp 'Press Enter to close. '" if hold else "")]
    return r


def settings(a):
    """The "set" and "get" of the command line."""
    s = config.read()
    if a[0] == "get":
        for k in [a[1]] if len(a) > 1 and a[1] in s else s:
            can = config.CHOICES.get(k) or (list(config.CHIPS) if k == "chips" else [f"{config.LIMITS[k][0]} to {config.LIMITS[k][1]}"] if k in config.LIMITS else [])
            v = " ".join(s[k]) if isinstance(s[k], list) else {True: "yes", False: "no"}.get(s[k]) if isinstance(s[k], bool) else s[k]
            print(v if len(a) > 1 else f"  {k:10} {v!s:18} {', '.join(can)}".rstrip())
        return 0
    if a[0] == "sync":
        config.share(s)
        return 0
    if len(a) > 1 and a[1] == "reset":
        config.write(config.DEFAULTS)
        return 0
    for x in a[1:]:
        k, eq, v = x.partition("=")
        if k not in s or not eq:
            print(f"There is no setting called {k}. See: sudosoc-terminal get" if k not in s else f"Write it as {k}=VALUE", file=sys.stderr)
            return 2
        was = config.DEFAULTS[k]
        try:
            new = v.lower() in ("yes", "on", "true", "1") if isinstance(was, bool) else float(v) if isinstance(was, int) else v.replace(",", " ").split() if isinstance(was, list) else v
        except ValueError:
            new = None
        got = config.clean({k: new})[k]
        if new is None or got != new and not isinstance(was, (bool, list)):
            print(f"{k} cannot be {v}. See: sudosoc-terminal get", file=sys.stderr)
            return 2
        s[k] = got
    config.write(s)
    return 0


def main():
    a = sys.argv[1:]
    if a and a[0] in ("-h", "--help", "help"):
        print(__doc__.strip().split("\n\n  engine.py")[0])
        return 0
    if a and a[0] in ("set", "get", "sync"):
        return settings(a)
    r = request(a)
    if not engine.ready():
        # The bridge was not built: Konsole itself, rather than nothing.
        print("The terminal's bridge is missing, so this is plain Konsole. To build it: ./install.sh --only=settings", file=sys.stderr)
        os.execv("/usr/bin/konsole", ["konsole", "--workdir", r["folder"]] + (["-e", *r["args"]] if r.get("args") else []))
    qt = QApplication(sys.argv[:1])
    if skin.handed_over("terminal", json.dumps(r)):
        return 0
    qt.setQuitOnLastWindowClosed(False)
    qt.setApplicationName(NAME)
    qt.setDesktopFileName("sudosoc-terminal")
    skin.dress(qt)
    app = App(qt)
    app.listen()
    app.ask(r, first=True)
    return qt.exec()


if __name__ == "__main__":
    sys.exit(main())
