import hashlib
import importlib.machinery
import importlib.util
import json
import os
import shutil
from pathlib import Path

from PyQt6.QtCore import QProcess, QRectF, QSize, Qt, QTimer, QUrl, pyqtSlot, QObject
from PyQt6.QtGui import QColor, QPixmap
from PyQt6.QtWidgets import QCheckBox, QComboBox, QFileDialog, QHBoxLayout, QInputDialog, QLabel, QLineEdit, QMessageBox, QVBoxLayout, QWidget

from parts import Choices, Page, Slide, Tiles, button
from sudosoc_skin import PAL, head_font, muted

try:
    from PyQt6.QtQuickWidgets import QQuickWidget
except ImportError:
    QQuickWidget = None


def tool():
    """sudosoc-lock is a command and the module behind it."""
    p = shutil.which("sudosoc-lock") or str(Path(__file__).resolve().parents[3] / "bin/sudosoc-lock")
    s = importlib.util.spec_from_loader("sudosoc_lock", importlib.machinery.SourceFileLoader("sudosoc_lock", p))
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


SCENE = Path("/usr/share/plasma/shells/com.sudosoc.desktop/contents/lockscreen")
CARDS = (("card", "Its shape", (("glass", "Frosted glass, in the middle"), ("eclipse", "Eclipse: letters are sparks on a ring"), ("gate", "The gate: two leaves and the slash"), ("orb", "Orb: a ball of light that answers"), ("panel", "Panel: one pane from the top"), ("people", "People: everyone in a row"), ("island", "Island: one drop of glass"), ("console", "Console: a terminal on glass"))),
         ("tint", "Over the picture", (("", "The colour of the theme"), ("red", "Dark red"), ("blue", "Dark blue"), ("black", "Black"))))
TYPING = (("board", "Keyboard on the screen", (("auto", "Comes by itself"), ("button", "Only when its button is pressed"))),
          ("pad", "What it shows", (("auto", "Goes by your password"), ("letters", "Always letters"), ("numbers", "Always a pad of figures"))),
          ("echo", "When you type on the real one", (("fog", "Only the glass behind moves (safest)"), ("key", "The key lights up as well"), ("off", "Nothing moves"))))
NAMES = {"clock": "Clock", "date": "Date", "calendar": "Calendar", "weather": "Weather", "media": "What is playing", "battery": "Battery", "network": "Network", "status": "Locked or Lab", "text": "Words of mine", "logo": "The mark"}
GLYPH = {"clock": "clock", "date": "calendar", "calendar": "calendar", "weather": "partly", "media": "music", "battery": "battery", "network": "wifi", "status": "shield", "text": "text", "logo": "mark"}
STYLES = {"big": "Large figures", "thin": "Thin figures", "stacked": "One over the other", "slash": "With the slash", "analog": "A watch face", "words": "In words", "binary": "Binary", "mono": "Like a console", "line": "On one line", "chip": "On a plate", "month": "A month",
          "card": "On a plate", "days": "With the next days", "plain": "Without a plate", "small": "Small", "head": "Strong", "light": "Light", "body": "Plain", "mark": "The mark alone", "word": "Mark and name"}
INKS = (("", "Of the theme"), ("white", "White"), ("red", "Red"), ("blue", "Blue"), ("grey", "Grey"))


class Hand(QObject):
    def __init__(self, page):
        super().__init__(page)
        self.page = page

    @pyqtSlot(int, float, float)
    def moved(self, at, x, y):
        self.page.moved(at, x, y)

    @pyqtSlot(int)
    def picked(self, at):
        self.page.pick(at)


class LockScreen(Page):
    title, icon, about = "Lock screen", "preferences-desktop-screensaver", "What it shows, where each thing stands, and how you sign in"
    words = "lock login sddm clock widgets weather calendar music password screen greeter design wallpaper picture keyboard keypad pin glass blur frost typing"

    def build(self):
        self.t, self.look, self.at = tool(), None, -1
        self.small, self.queue, self.busy, self.press = {}, [], False, None
        c = self.card("Ready designs", "Start from one of these, then change what you like below.")
        self.ready = c.add(Tiles(QSize(272, 153), self.paint))
        self.ready.itemClicked.connect(lambda _: self.use())
        self.gone = button("Forget this one", self.forget, icon="trash")
        c.row(button("Keep mine under a name...", self.keep, icon="pin"), self.gone)

        c = self.card("The way in", "What you see where the password is typed.")
        self.how = Choices(CARDS, lambda k, v: self.change(**{k: v}), 1)
        c.v.addLayout(self.how)
        self.frost = Slide("Frosted", 0, 100, lambda v: self.change(frost=v), " %", step=5)
        c.v.addLayout(self.frost)
        self.dim = Slide("Darker", 0, 90, lambda v: self.change(dim=v), " %")
        c.v.addLayout(self.dim)
        self.grey = QCheckBox("The picture loses its colour while you sign in")
        self.grey.clicked.connect(lambda on: self.change(grey=on))
        c.add(self.grey)
        self.shade = QCheckBox("Darker towards the foot, so that words there can be read")
        self.shade.clicked.connect(lambda on: self.change(shade=on))
        c.add(self.shade)
        c.row(button("Another picture...", self.picture, icon="image"), button("The picture of the theme", lambda: self.behind("theme"), icon="undo"))

        c = self.card("Typing", "The glass moves with every letter, so you know that it arrived. A letter of the real keyboard always moves it from the same place: nobody can read from it which one it was.")
        self.keys = Choices(TYPING, self.type, 1)
        c.v.addLayout(self.keys)
        c.add(muted("\u201cGoes by your password\u201d: after you get in, one word is kept, figures or letters, and nothing else of it. A pad on the screen does tell others that the password is figures alone; choose \u201cAlways letters\u201d if that matters to you.", 12))

        c = self.card("Arrange it", "Drag anything to where you want it. It falls into place on the edges and the middle.")
        self.view = None
        if QQuickWidget and (SCENE / "Scene.qml").exists():
            self.view = QQuickWidget()
            self.view.setResizeMode(QQuickWidget.ResizeMode.SizeRootObjectToView)
            self.view.setFixedSize(880, 495)
            self.view.setClearColor(QColor(PAL["bg"]))
            self.hand = Hand(self)
            self.view.rootContext().setContextProperty("hand", self.hand)
            c.add(self.view)
        self.wait = QCheckBox("As it waits, before anybody touches it")
        self.wait.clicked.connect(lambda on: self.view and self.view.rootObject() and self.view.rootObject().setProperty("waiting", on))
        c.add(self.wait)
        self.add_ = QComboBox()
        self.add_.addItem("Add something...")
        for k, n in NAMES.items():
            self.add_.addItem(n, k)
        self.add_.activated.connect(self.add)
        c.row(self.add_, button("Try it", lambda: QProcess.startDetached("sudosoc-lock", ["test"]), icon="eye"))

        w = self.piece = self.card("Chosen piece", "")
        self.what = QLabel("Click something in the picture.")
        self.what.setFont(head_font(13))
        w.add(self.what)
        self.edit = QWidget()
        v = QVBoxLayout(self.edit)
        v.setContentsMargins(0, 0, 0, 0)
        h = QHBoxLayout()
        self.style_, self.ink = QComboBox(), QComboBox()
        for k, n in INKS:
            self.ink.addItem(n, k)
        self.style_.activated.connect(lambda i: self.set(style=self.style_.itemData(i)))
        self.ink.activated.connect(lambda i: self.set(ink=self.ink.itemData(i)))
        for a, b in (("Style", self.style_), ("Colour", self.ink)):
            h.addWidget(QLabel(a))
            h.addWidget(b)
        h.addStretch(1)
        v.addLayout(h)
        self.size = Slide("Size", 30, 250, lambda x: self.set(s=x / 100), " %", step=5)
        v.addLayout(self.size)
        self.words_ = QLineEdit()
        self.words_.setMaxLength(160)
        self.words_.setPlaceholderText("What it says")
        self.words_.editingFinished.connect(lambda: self.words_.isModified() and self.set(text=self.words_.text()))
        v.addWidget(self.words_)
        self.hide_ = QCheckBox("Step aside while the password is typed")
        self.hide_.clicked.connect(lambda on: self.set(hide=on))
        v.addWidget(self.hide_)
        h = QHBoxLayout()
        h.addWidget(button("Take it away", self.drop, icon="trash"))
        h.addStretch(1)
        v.addLayout(h)
        w.add(self.edit)

        c = self.card("Weather", "For the weather piece. Once an hour the place is sent to open-meteo.com, and nothing else; without a place, nothing is asked.")
        self.city = QLineEdit()
        self.city.setPlaceholderText("City")
        self.city.setFixedWidth(260)
        self.city.returnPressed.connect(self.weather)
        c.row(self.city, button("Use it", self.weather), button("Turn it off", lambda: self.runner.run(["sudosoc-lock", "weather", "off"], "Turning it off...", "Off. No place is kept.")))

        c = self.card("The login screen", "The one before anybody has signed in. It has no music, weather or battery to show; the rest is the same.")
        c.row(button("Make it look like this", lambda: self.runner.run(["sudosoc-lock", "login"], "Changing it...", "It looks like this from the next start."), True),
              button("As it came", lambda: self.runner.run(["sudosoc-lock", "login", "reset"], "Changing it...", "The login screen is as it came.")))
        n = muted("When it locks, and after how long:  Protection > Screen lock.", 12)
        c.add(n)

    # ------------------------------------------------------------- pictures
    # Each design is drawn once by the lock screen itself, small, and kept.
    def paint(self, p, w, h, key):
        f = self.kept(key)
        if key not in self.small and f.exists():
            self.small[key] = QPixmap(str(f))
        m = self.small.get(key)
        if m is None:
            p.fillRect(0, 0, w, h, QColor(PAL["surface"]))
            if key not in self.queue:
                self.queue.append(key)
                QTimer.singleShot(0, self.draw)
            return
        p.setRenderHint(p.RenderHint.SmoothPixmapTransform)
        p.drawPixmap(QRectF(0, 0, w, h), m, QRectF(m.rect()))

    def kept(self, key):
        """Named after everything it depends on, so that a new theme or a new
        version draws it again."""
        s = SCENE / "Scene.qml"
        t = f"{json.dumps(self.all[key]['look'], sort_keys=True)}{self.behind_()}{PAL}{s.stat().st_mtime if s.exists() else 0}"
        return Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "sudosoc/lock" / (hashlib.sha1(t.encode()).hexdigest()[:20] + ".png")

    def draw(self):
        if self.busy or not self.queue or not self.isVisible() or not (QQuickWidget and (SCENE / "Preview.qml").exists()):
            return
        self.busy = True
        if not self.press:
            self.press = QQuickWidget()
            self.press.setResizeMode(QQuickWidget.ResizeMode.SizeRootObjectToView)
            self.press.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
            self.press.setAttribute(Qt.WidgetAttribute.WA_QuitOnClose, False)
            self.press.resize(544, 306)
            self.press.setSource(QUrl.fromLocalFile(str(SCENE / "Preview.qml")))
            self.press.show()
        o, key = self.press.rootObject(), self.queue[0]
        if not o or key not in self.all:
            self.queue.pop(0)
            self.busy = False
            return
        o.setProperty("wall", self.behind_())
        o.setProperty("json", json.dumps(dict(self.all[key]["look"], typing={"board": "button"})))   # the shape, without the keyboard over it
        # The glass is some frames behind the picture, and the hand must not wait for it.
        QTimer.singleShot(150, self.press.grabFramebuffer)
        QTimer.singleShot(420, lambda: self.drawn(key))

    def drawn(self, key):
        m = QPixmap.fromImage(self.press.grabFramebuffer())
        self.small[key] = m
        if key in self.all and not m.isNull():
            f = self.kept(key)
            f.parent.mkdir(parents=True, exist_ok=True)
            for old in sorted(f.parent.glob("*.png"), key=lambda x: x.stat().st_mtime)[:-60]:
                old.unlink(missing_ok=True)
            m.save(str(f))
        self.queue = [k for k in self.queue if k != key]
        self.busy = False
        self.ready.viewport().update()
        QTimer.singleShot(250, self.draw)

    # ------------------------------------------------------------- changing
    def shown(self):
        self.look = self.t.current()
        self.fill()
        self.show_()

    def fill(self):
        self.all = {l["id"]: dict(l, look=self.t.clean(l["look"])) for l in self.t.ready() + self.t.mine()}
        self.ready.clear()
        for k, l in self.all.items():
            self.ready.put(k, l["name"], l["look"] == self.look)
        self.gone.setVisible(any(l["look"] == self.look and k.startswith("my-") for k, l in self.all.items()))

    def show_(self):
        l = self.look
        self.how.put(l)
        self.keys.put(self.t.typing())
        self.frost.put(l["frost"])
        self.grey.setChecked(l["grey"])
        self.dim.put(l["dim"])
        self.shade.setChecked(l["shade"])
        if self.view:
            if self.view.source().isEmpty():
                self.view.setSource(QUrl.fromLocalFile(str(SCENE / "Preview.qml")))
            o = self.view.rootObject()
            if o:
                o.setProperty("wall", self.behind_())
                o.setProperty("json", json.dumps(dict(l, typing=self.t.typing())))
        self.pick(self.at)

    def behind_(self):
        try:
            f = Path(self.t.PICTURE.read_text().strip())
        except OSError:
            f = Path("/usr/share/wallpapers/SUDOSOC-blood-moon")
        if f.is_dir():
            f = next(iter(sorted((f / "contents/images").glob("*"))), f)
        return QUrl.fromLocalFile(str(f)).toString()

    def put(self, say=True):
        self.t.put(self.look)
        self.look = self.t.current()
        self.show_()
        self.fill()
        if say:
            self.app.say("Changed. You see it the next time it locks.", "ok")

    def change(self, **k):
        self.look.update(k)
        self.put()

    def type(self, k, v):
        self.t.put(self.look, **{k: v})
        self.show_()
        self.app.say("Changed. You see it the next time it locks.", "ok")

    def use(self):
        k = self.ready.picked()
        if k:
            self.look, self.at = json.loads(json.dumps(self.all[k]["look"])), -1
            self.put()

    def pick(self, i):
        l = self.look["pieces"]
        self.at = i if 0 <= i < len(l) else -1
        self.edit.setVisible(self.at >= 0)
        self.what.setText(NAMES[l[self.at]["k"]] if self.at >= 0 else "Click something in the picture.")
        if self.view and self.view.rootObject():
            self.view.rootObject().setProperty("chosen", self.at)
        if self.at < 0:
            return
        q = l[self.at]
        self.style_.clear()
        for s in self.t.KINDS[q["k"]]:
            self.style_.addItem(STYLES[s], s)
        self.style_.setCurrentIndex(max(0, self.style_.findData(q.get("style"))))
        self.ink.setCurrentIndex(max(0, self.ink.findData(q.get("ink", ""))))
        self.size.put(round(q["s"] * 100))
        self.words_.setVisible(q["k"] == "text")
        self.words_.setText(q.get("text", ""))
        self.hide_.setChecked(bool(q.get("hide")))

    def set(self, **k):
        if self.at >= 0:
            self.look["pieces"][self.at].update(k)
            self.put()

    def moved(self, i, x, y):
        self.at = i
        self.look["pieces"][i].update(x=x, y=y)
        self.put()

    def add(self, i):
        k = self.add_.itemData(i)
        self.add_.setCurrentIndex(0)
        if k:
            self.look["pieces"].append({"k": k, "x": .5, "y": .3, "s": 1, "style": self.t.KINDS[k][0]})
            self.at = len(self.look["pieces"]) - 1
            self.put()

    def drop(self):
        if self.at >= 0:
            self.look["pieces"].pop(self.at)
            self.at = -1
            self.put()

    def keep(self):
        n, ok = QInputDialog.getText(self, "Keep it", "Its name:")
        if ok and n.strip():
            self.t.save(n.strip()[:40], self.look)
            self.fill()

    def forget(self):
        k = self.ready.picked()
        if k and QMessageBox.question(self, "Forget it", f"Forget {self.all[k]['name']}? The lock screen stays as it is.") == QMessageBox.StandardButton.Yes:
            self.runner.run(["sudosoc-lock", "forget", k], "Forgetting it...", "Forgotten.")

    def picture(self):
        f, _ = QFileDialog.getOpenFileName(self, "Choose a picture", str(Path.home()), "Pictures (*.png *.jpg *.jpeg *.webp)")
        if f:
            self.behind(f)

    def behind(self, f):
        if self.t.picture(f):
            self.small = {}
            self.app.say("Changed. You see it the next time it locks.", "ok")
        self.show_()

    def weather(self):
        if self.city.text().strip():
            self.runner.run(["sudosoc-lock", "weather", self.city.text().strip()], "Looking it up...", "The weather is there. Add the weather piece to see it.")
