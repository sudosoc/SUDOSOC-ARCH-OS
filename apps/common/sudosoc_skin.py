"""
What SUDOSOC's own windows share: the palette, the plate and the header.

Buttons, fields and lists are left to the system style, which already
draws them the SUDOSOC way; without it (outside Plasma, say) Qt's Fusion is
dressed in the same colours.
"""
import os
import sys
from pathlib import Path

from PyQt6.QtCore import QEvent, QObject, QPointF, QRectF, Qt, QTimer
from PyQt6.QtGui import QColor, QFont, QIcon, QPainter, QPalette, QPen
from PyQt6.QtNetwork import QLocalServer, QLocalSocket
from PyQt6.QtWidgets import QAbstractButton, QAbstractSlider, QComboBox, QFrame, QHBoxLayout, QLabel, QSizePolicy, QStyleFactory, QToolTip, QVBoxLayout, QWidget

STATE = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state")) / "sudosoc"
THEME_DIRS = [Path("/usr/share/sudosoc/themes"), Path.home() / ".local/share/sudosoc/themes",
              Path(__file__).resolve().parents[1].parent / "themes"]
for _d in (Path("/usr/lib/sudosoc/identity"), Path(__file__).resolve().parents[1].parent / "branding/identity"):
    if _d.is_dir():
        sys.path.insert(0, str(_d))
        break
from core import DEFAULT, FORM, load  # noqa: E402

HEAD, BODY, MONO = "Chakra Petch", "IBM Plex Sans Arabic", "JetBrains Mono"


def themes():
    out = {}
    for d in reversed(THEME_DIRS):
        for f in sorted(d.glob("*.json")) if d.is_dir() else ():
            try:
                t = load(f)
                out[t["id"]] = t
            except (OSError, ValueError, KeyError):
                continue
    return out


def current():
    f = STATE / "theme"
    return f.read_text().strip() if f.exists() else ""


def palette():
    t = themes().get(current()) or themes().get("sudosoc")
    return dict(t["colors"]) if t else dict(DEFAULT, line="#CA2C38", deep="#16305A", hot="#D21F2A", onhover="#FFFFFF", sel="#5A1216", seltext="#FFFFFF", rim="#4A4E56", near="#353A42")


PAL = palette()


def head_font(size, weight=QFont.Weight.DemiBold):
    f = QFont(HEAD)
    f.setPointSizeF(size)
    f.setWeight(weight)
    return f


def dress(app):
    """Colours for Qt, and the system style where it is installed."""
    if "kvantum" in (k.lower() for k in QStyleFactory.keys()) and Path("/usr/share/Kvantum/SUDOSOC").is_dir():
        app.setStyle("kvantum")
    else:
        app.setStyle("Fusion")
        p, R, c = QPalette(), QPalette.ColorRole, PAL
        for r, k in ((R.Window, "surface"), (R.WindowText, "text"), (R.Base, "bg"), (R.AlternateBase, "surface"), (R.Text, "text"),
                     (R.Button, "surface2"), (R.ButtonText, "text"), (R.Highlight, "sel"), (R.PlaceholderText, "muted"),
                     (R.ToolTipBase, "bg"), (R.ToolTipText, "text"), (R.Link, "link")):
            p.setColor(r, QColor(c[k]))
        p.setColor(R.HighlightedText, QColor(c["seltext"]))
        app.setPalette(p)
    f = QFont(BODY)
    f.setPointSizeF(10.5)
    app.setFont(f)
    app.hints = Hints(app)
    app.installEventFilter(app.hints)


class Hints(QObject):
    """Every button says what it is for when the pointer rests on it, whether or
    not whoever made it thought of that: its name is the least it can say."""

    def eventFilter(self, w, e):
        if e.type() == QEvent.Type.ToolTip and isinstance(w, (QAbstractButton, QComboBox, QAbstractSlider)) and not w.toolTip():
            says = w.accessibleDescription() or w.accessibleName() or (w.text().replace("&", "") if isinstance(w, QAbstractButton) else "")
            if says:
                QToolTip.showText(e.globalPos(), says, w)
                return True
        return False


GLYPHS = {}


def read_glyphs():
    if not GLYPHS:
        import re
        f = next((p for p in (Path("/usr/share/sudosoc/shell/common/glyphs.js"), Path(__file__).resolve().parents[1].parent / "branding/shell/common/glyphs.js") if p.exists()), None)
        GLYPHS.update(re.findall(r'"([\w-]+)": "([^"]*)"', f.read_text()) if f else {"": ""})
    return GLYPHS


def glyph_svg(name, color, hot, weight=1.9):
    """The shapes of a glyph, on its 24 grid, for a drawing of ours."""
    read_glyphs()
    a, b, fill, red = (GLYPHS.get(name, "").split("|") + ["", "", ""])[:4]
    st = f'fill="none" stroke-width="{weight}" stroke-linecap="square" stroke-miterlimit="8"'
    parts = (fill, f'fill="{color}" fill-rule="evenodd"'), (red, f'fill="{hot}"'), (a, f'stroke="{color}" {st}'), (b, f'stroke="{hot}" {st}')
    return "".join(f'<path d="{d}" {how}/>' for d, how in parts if d.strip())


def glyph(name, size=18, color=None, weight=1.9, hot=None):
    """One of the line glyphs of branding/shell/common/glyphs.js, as an icon."""
    from PyQt6.QtCore import QByteArray
    from PyQt6.QtGui import QPixmap
    from PyQt6.QtSvg import QSvgRenderer
    out = QIcon()
    for mode, c in ((QIcon.Mode.Normal, color or PAL["text"]), (QIcon.Mode.Disabled, PAL["muted"])):
        # On white, no red.
        h = c if mode == QIcon.Mode.Disabled or str(c).upper() == "#FFFFFF" else hot or PAL.get("line", c)
        r = QSvgRenderer(QByteArray(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">{glyph_svg(name, c, h, weight)}</svg>'.encode()))
        for k in (1, 2):
            px = QPixmap(size * k, size * k)
            px.fill(Qt.GlobalColor.transparent)
            p = QPainter(px)
            r.render(p)
            p.end()
            px.setDevicePixelRatio(k)
            out.addPixmap(px, mode)
    return out


def pane(w, h, size="button", o=.5):
    """The outline of a surface: round, with one of the three corners there are.
    A number is for what is too small to have one of them."""
    from PyQt6.QtGui import QPainterPath
    k = FORM[{"window": "rw", "card": "rc", "button": "rb"}[size]] if isinstance(size, str) else size
    k = min(k, w / 2, h / 2)
    p = QPainterPath()
    p.addRoundedRect(QRectF(o, o, w - 2 * o, h - 2 * o), k, k)
    return p


def slash(p, x, y, h=18, color=None):
    """The stroke of the mark, at the left of the one that is chosen."""
    p.setPen(QPen(QColor(color or PAL["line"]), 3.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.drawLine(QPointF(x + h * .15, y + 2), QPointF(x - h * .15, y + h - 2))


class Plate(QFrame):
    """A card."""

    def __init__(self, size="card", fill="surface2", line="border", parent=None):
        super().__init__(parent)
        self.size_, self.fill, self.line, self.mix = size, fill, line, .55

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        f = QColor(PAL[self.fill])
        f.setAlphaF(self.mix)
        p.setBrush(f)
        e = QColor(PAL[self.line])
        e.setAlphaF(.7)
        p.setPen(QPen(e, 1))
        p.drawPath(pane(self.width(), self.height(), self.size_))
        p.end()


class Card(Plate):
    def __init__(self, title="", subtitle=""):
        super().__init__()
        self.v = QVBoxLayout(self)
        self.v.setContentsMargins(22, 18, 22, 18)
        self.v.setSpacing(10)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        if title:
            self.title = QLabel(title)
            self.title.setFont(head_font(13))
            self.v.addWidget(self.title)
        if subtitle:
            s = muted(subtitle)
            s.setWordWrap(True)
            self.v.addWidget(s)

    def add(self, w):
        if isinstance(w, QLabel) and len(w.text()) > 60:
            w.setWordWrap(True)                 # or the card is as wide as the sentence
        self.v.addWidget(w)
        return w

    def row(self, *widgets):
        h = QHBoxLayout()
        h.setSpacing(8)
        for w in widgets:
            h.addWidget(w)
        h.addStretch(1)
        self.v.addLayout(h)
        return h


def muted(text="", size=None):
    w = QLabel(text)
    w.setStyleSheet(f"color:{PAL['muted']};" + (f"font-size:{size}px;" if size else ""))
    return w


def first(b):
    """The button that a card or a question is for: in the colour of the theme."""
    b.setMinimumHeight(type(b)("x").sizeHint().height())
    b.setStyleSheet(f"QPushButton{{background:{PAL['accent']};color:#FFFFFF;border:1px solid {PAL['line']};border-radius:{FORM['rb']}px;padding:0 22px;}}"
                    f"QPushButton:hover,QPushButton:focus{{background:{PAL['hot']};}}QPushButton:pressed{{background:{PAL['accent']};}}"
                    f"QPushButton:disabled{{background:{PAL['surface2']};color:{PAL['muted']};border-color:{PAL['border']};}}")


class Mark(QLabel):
    def __init__(self, h=34):
        super().__init__()
        self.setFixedSize(h, h)
        for f in (Path("/usr/share/sudosoc/logo.svg"), Path("/usr/share/icons/hicolor/scalable/apps/sudosoc.svg")):
            if f.exists():
                r = self.devicePixelRatioF()
                px = QIcon(str(f)).pixmap(int(h * r), int(h * r))
                px.setDevicePixelRatio(1)
                self.setPixmap(px.scaled(h, h, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
                break


class Header(QWidget):
    """Mark, name, and whatever the window puts on the right."""

    def __init__(self, title, subtitle=""):
        super().__init__()
        self.h = QHBoxLayout(self)
        self.h.setContentsMargins(22, 14, 22, 14)
        self.h.setSpacing(12)
        self.h.addWidget(Mark(36))
        v = QVBoxLayout()
        v.setSpacing(0)
        t = QLabel(title)
        t.setFont(head_font(16))
        v.addWidget(t)
        if subtitle:
            v.addWidget(muted(subtitle, 12))
        self.h.addLayout(v)
        self.h.setStretch(1, 1)

    def paintEvent(self, _):
        p = QPainter(self)
        e = QColor(PAL["border"])
        e.setAlphaF(.6)
        p.fillRect(0, self.height() - 1, self.width(), 1, e)
        p.end()


LOG_STYLE = f"QPlainTextEdit {{ font-family:'{MONO}'; font-size:12px; color:{PAL['muted']}; }}"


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


# ---------------------------------------------- one window of each program

def handed_over(name, want):
    """If a window of this program is open, give it the request; True then."""
    s = QLocalSocket()
    s.connectToServer(f"sudosoc-{name}-{os.getuid()}")
    if not s.waitForConnected(300):
        return False
    s.write((os.environ.get("XDG_ACTIVATION_TOKEN", "") + "\n" + (want or ".")).encode())
    s.waitForBytesWritten(500)
    return True


def listen(name, window, go):
    """Take requests from later starts: go(what was asked for)."""
    full = f"sudosoc-{name}-{os.getuid()}"
    QLocalServer.removeServer(full)
    server = QLocalServer(window)
    server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)

    def asked():
        c = server.nextPendingConnection()

        def got():
            token, _, want = bytes(c.readAll()).decode(errors="replace").partition("\n")
            if token:
                os.environ["XDG_ACTIVATION_TOKEN"] = token
            if want.strip(" .\n"):
                go(want.strip())
            window.showNormal() if window.isMinimized() else window.show()
            window.raise_()
            window.activateWindow()
        c.readyRead.connect(got)
    server.newConnection.connect(asked)
    server.listen(full)


def follow(window, args):
    """When the theme changes, begin again in the new colours, in the same
    place: args() is what the program would be started with to come back here.
    Nothing that is still at work, or not yet applied, is cut off for it."""
    from PyQt6.QtCore import QFileSystemWatcher
    from PyQt6.QtWidgets import QApplication
    STATE.mkdir(parents=True, exist_ok=True)
    eye, wait = QFileSystemWatcher([str(STATE)], window), QTimer(window)
    wait.setInterval(900)

    def look():
        if palette() == PAL:
            wait.stop()
            return
        run = getattr(window, "runner", None)
        if (run and run.busy()) or getattr(window, "dirty", lambda: False)() or QApplication.activeModalWidget():
            return
        wait.stop()
        os.execv(sys.executable, [sys.executable, sys.argv[0], *args()])
    wait.timeout.connect(look)

    def told(_=""):
        if (STATE / "theme").exists():
            eye.addPath(str(STATE / "theme"))       # a file that is replaced is forgotten
        wait.start()
    eye.directoryChanged.connect(told)
    eye.fileChanged.connect(told)
    told()
