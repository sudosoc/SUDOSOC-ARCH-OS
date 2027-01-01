import hashlib
import json
from pathlib import Path

from PyQt6.QtCore import QProcess, QSize, Qt, QTimer, QUrl
from PyQt6.QtGui import QColor, QPixmap
from PyQt6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

import conf
from parts import Draft, Tiles, button
from sudosoc_skin import PAL, muted

try:
    from PyQt6.QtQuickWidgets import QQuickWidget
except ImportError:
    QQuickWidget = None
PLACE = Path("/usr/share/plasma/look-and-feel")
FIRST, OURS, NONE = "com.sudosoc.arch", "com.sudosoc.splash.", "None"


def everyone():
    """{package: (name, what it is, its file)}: ours first, then those of others."""
    first = PLACE / FIRST / "contents/splash/Splash.qml"
    out = {FIRST: ("Eclipse", "A ring that closes as the desktop comes together", first)} if first.exists() else {}
    for d in sorted([*PLACE.glob("*"), *(Path.home() / ".local/share/plasma/look-and-feel").glob("*")], key=lambda d: (not d.name.startswith(OURS), d.name)):
        f = d / "contents/splash/Splash.qml"
        if f.exists() and d.name not in out:
            try:
                k = json.loads((d / "metadata.json").read_text())["KPlugin"]
                out[d.name] = (k["Name"].removeprefix("SUDOSOC "), k.get("Description", "") if d.name.startswith(OURS) else "From outside", f)
            except (OSError, ValueError, KeyError):
                continue
    return out


class Stage(QWidget):
    """The splash itself, small, going from its first stage to its last."""

    def __init__(self):
        super().__init__()
        self.setFixedSize(480, 270)
        self.view, self.at = None, 0
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        if QQuickWidget:
            self.view = QQuickWidget()
            self.view.setResizeMode(QQuickWidget.ResizeMode.SizeRootObjectToView)
            self.view.setClearColor(QColor(PAL["bg"]))
            v.addWidget(self.view)
        self.beat = QTimer(self, interval=620)
        self.beat.timeout.connect(self.next)
        self.files = {}

    def put(self, d):
        k = d.get("splash")
        if not self.view or k == self.property("shown"):
            return
        self.setProperty("shown", k)
        self.again()

    def again(self):
        f = self.files.get(self.property("shown"))
        self.at = 0
        self.view.setSource(QUrl())
        if f:
            self.view.setSource(QUrl.fromLocalFile(str(f)))
            self.beat.start()

    def next(self):
        self.at += 1
        o = self.view.rootObject()
        if o and self.at <= 6:
            o.setProperty("stage", self.at)
        elif self.at > 9:
            self.again()

    def hideEvent(self, e):
        super().hideEvent(e)
        self.beat.stop()

    def showEvent(self, e):
        super().showEvent(e)
        if self.view and self.property("shown"):
            self.beat.start()


class Splash(Draft):
    title, icon, about = "Splash screen", "preferences-system-splash", "What moves between the login and the desktop"
    words = "ksplash loading screen start animation scan hand fingerprint radar boot"

    def make_sight(self):
        self.all = everyone()
        s = Stage()
        s.files = {k: f for k, (_, _, f) in self.all.items()}
        return s

    def around(self, sight):
        h = QHBoxLayout()
        h.setSpacing(18)
        h.addWidget(sight)
        v = QVBoxLayout()
        v.setSpacing(12)
        self.says = muted("", 13)
        self.says.setWordWrap(True)
        v.addWidget(self.says)
        v.addWidget(button("From the start", sight.again, icon="play"))
        v.addWidget(button("See it on the whole screen", self.whole, icon="resize"))
        v.addWidget(button("The splash while it boots", lambda: self.app.go("Boot and login"), icon="power"))
        v.addStretch(1)
        h.addLayout(v, 1)
        return h

    def build(self):
        self.queue, self.pics, self.press = [], {}, None
        c = self.card("Choose one", "The one while the machine boots, before the login, is under Boot and login.")
        self.list = c.add(Tiles(QSize(226, 128), self.paint))
        for k, (n, _, _) in self.all.items():
            self.list.put(k, n)
        self.list.put(NONE, "None")
        self.list.itemClicked.connect(lambda _: self.try_("splash", self.list.picked()))

    def read(self):
        k = conf.get("ksplashrc", "KSplash", "Theme") or FIRST
        return {"splash": NONE if k == NONE or conf.get("ksplashrc", "KSplash", "Engine") == "none" else k if k in self.all else FIRST}

    def controls(self, d):
        self.list.setCurrentItem(next((self.list.item(i) for i in range(self.list.count()) if self.list.item(i).data(Qt.ItemDataRole.UserRole) == d["splash"]), None))

    def look(self):
        super().look()
        k = self.draft.get("splash")
        self.says.setText(self.all[k][1] if k in self.all else "The desktop appears without anything before it.")

    def write(self, ch):
        k = ch["splash"]
        conf.put([("ksplashrc", "KSplash", "Theme", k), ("ksplashrc", "KSplash", "Engine", "none" if k == NONE else "KSplashQML")])
        return True

    def whole(self):
        k = self.draft.get("splash")
        if k in self.all:
            QProcess.startDetached("ksplashqml", ["--test", "--window", k])

    # ---- the small pictures: each is the splash itself, at its fourth stage
    def file(self, k):
        f = self.all[k][2]
        return Path.home() / ".cache/sudosoc/splash" / (hashlib.sha1(f"{k}{f.stat().st_mtime}{PAL}".encode()).hexdigest()[:20] + ".png")

    def paint(self, p, w, h, k):
        p.fillRect(0, 0, w, h, QColor(PAL["bg"]))
        if k == NONE:
            return
        if k not in self.pics:
            if self.file(k).exists():
                self.pics[k] = QPixmap(str(self.file(k)))
            elif QQuickWidget and k not in self.queue:
                self.queue.append(k)
                QTimer.singleShot(0, self.print_)
        if k in self.pics:
            p.setRenderHint(p.RenderHint.SmoothPixmapTransform)
            p.drawPixmap(0, 0, w, h, self.pics[k])

    def print_(self):
        if self.press or not self.queue or not self.isVisible():
            return
        k = self.queue[0]
        w = self.press = QQuickWidget()
        w.setResizeMode(QQuickWidget.ResizeMode.SizeRootObjectToView)
        w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
        w.setAttribute(Qt.WidgetAttribute.WA_QuitOnClose, False)
        w.resize(452, 256)
        w.setSource(QUrl.fromLocalFile(str(self.all[k][2])))
        w.show()
        if w.rootObject():
            w.rootObject().setProperty("stage", 4)

        def done():
            m = QPixmap.fromImage(w.grabFramebuffer())
            self.pics[k] = m
            if not m.isNull():
                self.file(k).parent.mkdir(parents=True, exist_ok=True)
                m.save(str(self.file(k)))
            self.queue.remove(k)
            w.deleteLater()
            self.press = None
            self.list.viewport().update()
            QTimer.singleShot(50, self.print_)
        QTimer.singleShot(900, w.grabFramebuffer)
        QTimer.singleShot(1500, done)
