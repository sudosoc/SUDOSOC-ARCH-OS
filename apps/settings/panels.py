"""Plasma's settings panels as pages of this window.

bridge/kcm.cpp does the loading. Where it is missing or will not load - it
is compiled by the installer - every panel still opens, in Plasma's own
window instead of this one.
"""
import ctypes
import os
from pathlib import Path

from PyQt6 import sip
from PyQt6.QtCore import QEvent, QProcess, Qt, QTimer
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

try:
    from PyQt6.QtQml import QQmlExpression, qmlContext
    from PyQt6.QtQuickWidgets import QQuickWidget
except ImportError:                 # no qt6-declarative: then no Plasma panels either
    QQuickWidget = None

import sudosoc_skin as skin
import system
from parts import button
from sudosoc_skin import PAL, head_font, muted

LIB = next((p for p in (Path("/usr/lib/sudosoc/libsudosoc-kcm.so"),) if p.exists()), None)
MARK = skin.STATE / "opening-panel"
_told = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_int, ctypes.c_int)
_open = {}


@_told
def _changed(panel, needs, default):
    page = _open.get(panel)
    if page:
        page.changed(bool(needs), bool(default))


def _bridge():
    if not LIB:
        return None
    try:
        lib = ctypes.CDLL(str(LIB))
    except OSError:
        return None
    lib.kcm_load.restype = lib.kcm_widget.restype = ctypes.c_void_p
    lib.kcm_load.argtypes = [ctypes.c_char_p, ctypes.c_void_p, _told]
    lib.kcm_describe.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_int]
    for f in (lib.kcm_widget, lib.kcm_buttons, lib.kcm_reset, lib.kcm_save, lib.kcm_defaults, lib.kcm_close):
        f.argtypes = [ctypes.c_void_p]
    return lib


BRIDGE = _bridge()
X11 = os.environ.get("XDG_SESSION_TYPE") == "x11"


def files():
    """Every panel installed here: name -> plugin file."""
    found = {}
    for d in system.KCMS:
        for f in d.rglob("*.so"):
            found[f.stem] = f
    out = {}
    for name, f in found.items():
        base = name.removesuffix("_x11")
        # Window settings come twice, once for each kind of session.
        if name.endswith("_x11") != X11 and (base if name.endswith("_x11") else name + "_x11") in found:
            continue
        out[base] = f
    return out


FILES = files()


def describe(name):
    """(name, comment, keywords, icon) as the panel gives them."""
    if BRIDGE and name in FILES:
        b = ctypes.create_string_buffer(8192)
        if BRIDGE.kcm_describe(str(FILES[name]).encode(), b, 8192):
            return (b.value.decode(errors="replace").split("\n") + [""] * 4)[:4]
    return [name.removeprefix("kcm_").replace("_", " ").capitalize(), "", "", ""]


# A panel that took the window down with it last time is not trusted inside
# it again: its name is still in the marker file when we start.
def _burnt():
    """Twice, because a window that was closed while it opened leaves the same mark."""
    f = skin.STATE / "panels-outside"
    bad = f.read_text().split() if f.exists() else []
    if MARK.exists():
        bad.append(MARK.read_text().strip())
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("\n".join(sorted(bad)))
        MARK.unlink()
    return {k for k in bad if bad.count(k) > 1}


BURNT = _burnt()


# Two faults in how Plasma's panels lay themselves out here, put right from
# outside. A form keeps the width it was given while it was still empty, so
# long lines run out of their card (Kirigami 6.33); and a number box puts its
# text against its left edge under any style but Breeze.
FORM = """(() => {
    if (typeof __maxTextLabelWidth !== "number" || typeof __assignedWidthForLabels !== "number" || typeof entries !== "object") return;
    let w = 0;
    for (const e of entries) w = Math.max(w, e && e.visible ? e.implicitWidth || 0 : 0);
    Layout.minimumWidth = parent && parent.parent && parent.parent.__collapsed ? 0 : Math.ceil(w + __assignedWidthForLabels);
})()"""
NUMBER = "if (leftPadding < 4) { const w = implicitWidth; leftPadding = 9; implicitWidth = w + 9 }"

# The name of the panel stands over it already, so its own first page does not
# say it again, unless there are buttons beside it. 4 is "no header".
TITLE = "if (typeof globalToolBarStyle === 'number' && (!actions || actions.length === 0)) globalToolBarStyle = 4"


def tidy(w):
    if not QQuickWidget:
        return
    for q in ([w] if isinstance(w, QQuickWidget) else []) + w.findChildren(QQuickWidget):
        todo = [q.rootObject()] if q.rootObject() else []
        while todo:
            i = todo.pop()
            todo += i.childItems()
            kind = i.metaObject().className()
            first = "KCM_QMLTYPE" in kind and not getattr(q, "named", False)
            q.named = first or getattr(q, "named", False)
            code = TITLE if first else FORM if kind.startswith("FormGroup") else NUMBER if kind.startswith("SpinBox") else None
            if code and qmlContext(i):
                e = QQmlExpression(qmlContext(i), i, code)
                e.evaluate()
                if e.hasError() and os.environ.get("SUDOSOC_DEBUG"):
                    print(kind, e.error().toString())


class Panel(QWidget):
    """One of Plasma's panels with Apply, Reset and Defaults under it."""

    def __init__(self, app, kcm):
        super().__init__()
        self.app, self.kcm, self.p, self.dirty, self.touched = app, kcm, None, False, False
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        self.body = QWidget()
        self.bv = QVBoxLayout(self.body)
        self.bv.setContentsMargins(0, 0, 0, 0)
        v.addWidget(self.body, 1)
        self.bar = QWidget()
        h = QHBoxLayout(self.bar)
        h.setContentsMargins(20, 10, 20, 10)
        self.b_def, self.b_reset = button("Defaults", lambda: self.p and BRIDGE.kcm_defaults(self.p)), button("Undo", self.reset)
        self.b_save = button("Apply", self.save, True)
        h.addWidget(self.b_def)
        h.addStretch(1)
        self.note = muted("")
        h.addWidget(self.note)
        h.addWidget(self.b_reset)
        h.addWidget(self.b_save)
        self.bar.hide()
        v.addWidget(self.bar)
        self.changed(False, True)

    def shown(self):
        if self.p or self.bv.count():
            return
        if not BRIDGE or self.kcm in BURNT or self.kcm not in FILES:
            self.outside()
            return
        MARK.parent.mkdir(parents=True, exist_ok=True)
        MARK.write_text(self.kcm)
        self.p = BRIDGE.kcm_load(str(FILES[self.kcm]).encode(), sip.unwrapinstance(self.body), _changed)
        w = BRIDGE.kcm_widget(self.p) if self.p else None
        if not w:
            MARK.unlink(missing_ok=True)
            self.outside()
            return
        _open[self.p] = self
        w = sip.wrapinstance(w, QWidget)
        self.bv.addWidget(w)
        w.show()
        for x in [w, *w.findChildren(QWidget)]:
            x.installEventFilter(self)
        self.look = QTimer(self, singleShot=True, interval=60)
        self.look.timeout.connect(lambda: tidy(self.body))
        for ms in (0, 250, 900, 2500):
            QTimer.singleShot(ms, self.look.start)
        n = BRIDGE.kcm_buttons(self.p)          # 1 help, 2 defaults, 4 apply
        self.b_def.setVisible(bool(n & 2))
        self.b_save.setVisible(bool(n & 4))
        self.b_reset.setVisible(bool(n & 4))
        # Info Center's panels only show things, whatever they claim.
        self.bar.setVisible(bool(n & 6) and "kinfocenter" not in FILES[self.kcm].parts)
        # Still standing after it has drawn itself: it can be trusted.
        QTimer.singleShot(3000, lambda: MARK.unlink(missing_ok=True))

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if self.p:
            self.look.start()

    def eventFilter(self, _, e):
        if e.type() in (QEvent.Type.MouseButtonPress, QEvent.Type.KeyPress, QEvent.Type.Wheel, QEvent.Type.TouchBegin):
            self.touched = True
        return False

    def outside(self):
        box = QWidget()
        v = QVBoxLayout(box)
        v.setAlignment(Qt.AlignmentFlag.AlignCenter)
        t = QLabel("This one opens in its own window")
        t.setFont(head_font(13))
        v.addWidget(t, 0, Qt.AlignmentFlag.AlignCenter)
        v.addWidget(muted("It did not load inside Settings on this system."), 0, Qt.AlignmentFlag.AlignCenter)
        v.addSpacing(10)
        v.addWidget(button("Open it", lambda: QProcess.startDetached("kcmshell6", [FILES[self.kcm].stem if self.kcm in FILES else self.kcm]), True), 0, Qt.AlignmentFlag.AlignCenter)
        self.bv.addWidget(box)

    def changed(self, needs, default):
        # Some panels say they have changes the moment they open. What nobody
        # touched is not a change.
        needs = needs and self.touched
        self.dirty = needs
        self.b_save.setEnabled(needs)
        self.b_reset.setEnabled(needs)
        self.b_def.setEnabled(not default)
        self.note.setText("Not applied yet" if needs else "")
        self.note.setStyleSheet(f"color:{PAL['warning']};")

    def save(self):
        if self.p:
            BRIDGE.kcm_save(self.p)
            self.touched = False
            self.changed(False, False)
            self.app.say("Applied.", "ok")

    def reset(self):
        if self.p:
            BRIDGE.kcm_reset(self.p)
            self.touched = False
            self.changed(False, False)
