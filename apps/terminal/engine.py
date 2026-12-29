"""Konsole's terminal as a widget of ours. See bridge/term.cpp."""
import ctypes
import os
from pathlib import Path

import config
from PyQt6 import sip
from PyQt6.QtCore import QTimer, pyqtSignal
from PyQt6.QtWidgets import QVBoxLayout, QWidget

LIB = next((p for p in (os.environ.get("SUDOSOC_TERM_LIB", ""), "/usr/lib/sudosoc/libsudosoc-term.so") if p and Path(p).exists()), None)
TELL = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_int, ctypes.c_char_p)
KEEP = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_int, ctypes.c_int)
CLOSED, FOLDER, TITLE, ACTIVITY, ASKED = range(5)
P, I, S = ctypes.c_void_p, ctypes.c_int, ctypes.c_char_p


def ready():
    if not LIB:
        return None
    if not hasattr(ready, "lib"):
        lib = ctypes.CDLL(LIB)
        for name, res, args in (("term_new", P, [P, TELL, KEEP]), ("term_widget", P, [P]), ("term_start", None, [P, S, S]), ("term_profile", I, [P, S]),
                                ("term_type", None, [P, S]), ("term_pid", I, [P]), ("term_front", I, [P]), ("term_front_name", I, [P, S, I]),
                                ("term_folder", I, [P, S, I]), ("term_watch", None, [P, I]), ("term_do", I, [P, S]), ("term_adopt", None, [P, TELL]),
                                ("term_close", None, [P]), ("term_blur", None, [P, I]), ("term_drop", I, [P, I, I])):
            f = getattr(lib, name)
            f.restype, f.argtypes = res, args
        ready.lib = lib
    return ready.lib


def drop(window, w, h):
    return bool(ready().term_drop(sip.unwrapinstance(window), w, h))


def blur(window, on):
    ready().term_blur(sip.unwrapinstance(window), int(on))


class Terminal(QWidget):
    """One shell. keep(key, modifiers) says which keys the window wants."""
    started, ended = pyqtSignal(), pyqtSignal()
    folder_changed = pyqtSignal(str)
    title_changed = pyqtSignal(str)
    active = pyqtSignal()
    asked = pyqtSignal(str)                 # something in the menu that is the window's to do

    def __init__(self, keep, profile, folder="", args=()):
        super().__init__()
        self.lib = ready()
        self.title, self.now = "", ""
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        # Held here: ctypes does not keep a callback alive by itself.
        self._tell, self._keep = TELL(self._told), KEEP(lambda k, m: int(bool(keep(k, m))))
        self.part = self.lib.term_new(sip.unwrapinstance(self), self._tell, self._keep)
        if not self.part:
            raise RuntimeError("Konsole's component did not load")
        self.view = sip.wrapinstance(self.lib.term_widget(self.part), QWidget)
        v.addWidget(self.view)
        self.setFocusProxy(self.view)
        self.lib.term_adopt(self.part, self._tell)
        self.first = folder if folder and os.path.isdir(folder) else os.path.expanduser("~")
        self.pid = 0
        if args:
            self.set(profile)
            self.lib.term_start(self.part, self.first.encode(), b"".join(a.encode() + b"\0" for a in args) + b"\0")
        else:
            # Konsole starts the shell by itself when it knows its size, which
            # is the right moment: earlier, the first prompt is drawn twice.
            # Where it starts, it takes from the profile it has then.
            self._begin_in(profile)

    def _begin_in(self, profile):
        base, name = config.KONSOLE / f"{profile}.profile", f"sudosoc-start-{os.getpid()}-{id(self):x}"
        f = base.with_name(name + ".profile")
        f.write_text(base.read_text().replace(f"Name={profile}\n", f"Name={name}\nDirectory={self.first}\n", 1))
        self.set(name)
        f.unlink()
        self.wanted = profile

    def showEvent(self, e):
        super().showEvent(e)
        if not self.pid:
            QTimer.singleShot(0, self._look)

    def _look(self, tries=0):
        """Has it started?"""
        if sip.isdeleted(self) or self.pid or not self.part:
            return
        self.pid = max(0, self.lib.term_pid(self.part))
        if self.pid:
            self.set(self.wanted)
            self.started.emit()
        elif tries < 200:
            QTimer.singleShot(15, lambda: self._look(tries + 1))

    def _told(self, _part, what, text):
        # Called from inside Konsole, sometimes while it is taking things
        # down: only note it, and act when it has finished.
        s = (text or b"").decode(errors="replace")
        if what == CLOSED:
            self.part = None
            QTimer.singleShot(0, lambda: None if sip.isdeleted(self) else self.ended.emit())
        elif what == FOLDER:
            self.folder_changed.emit(s)
        elif what == TITLE:
            self.title = s
            self.title_changed.emit(s)
        elif what == ACTIVITY:
            self.active.emit()
        elif what == ASKED:
            QTimer.singleShot(0, lambda: None if sip.isdeleted(self) else self.asked.emit(s))

    def set(self, profile):
        self.wanted = profile
        # Until the shell runs, the profile that says where it starts stays.
        if self.part and profile != self.now and (self.pid or not self.now):
            self.now = profile
            self.lib.term_profile(self.part, profile.encode())

    def type(self, text):
        if self.part:
            self.lib.term_type(self.part, text.encode())

    def do(self, name):
        return bool(self.part and self.lib.term_do(self.part, name.encode()))

    def watch(self, on):
        if self.part:
            self.lib.term_watch(self.part, int(on))

    def _text(self, f):
        b = ctypes.create_string_buffer(8192)
        return b.value.decode(errors="replace") if self.part and f(self.part, b, len(b)) else ""

    def folder(self):
        # Konsole asks only now and then, so a split just after a "cd" would
        # open in the old place. A root shell does not tell; Konsole's guess then.
        try:
            return os.readlink(f"/proc/{self.pid}/cwd").removesuffix(" (deleted)") if self.pid else self.first
        except OSError:
            pass
        return (self._text(self.lib.term_folder) if self.pid else "") or self.first

    def running(self):
        """The program in front, or "" when the shell is waiting."""
        return self._text(self.lib.term_front_name) if self.pid and self.part and self.lib.term_front(self.part) > 0 else ""

    def close_shell(self):
        if self.part:
            self.lib.term_close(self.part)
