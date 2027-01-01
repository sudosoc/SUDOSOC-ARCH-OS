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

from parts import Choices, Draft, Slide, Tiles, button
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
          ("echo", "When you type on the real one", (("fog", "Only the glass behind moves (safest)"), ("key", "The key lights up as well"), ("off", "Nothing moves"))),
          ("beads", "A letter of the password", (("drop", "Drops in"), ("fall", "Falls from above and bounces"), ("spark", "Lands with sparks"), ("slash", "Is cut in as a stroke"), ("bars", "Stands up as a bar"), ("decode", "Flickers, then is a dot"), ("ring", "A ring closes on it"), ("wave", "Sends a wave through the rest"))))
NAMES = {"clock": "Clock", "date": "Date", "calendar": "Calendar", "weather": "Weather", "media": "What is playing", "battery": "Battery", "network": "Network", "status": "Locked or Lab", "text": "Words of mine", "logo": "The mark"}
GLYPH = {"clock": "clock", "date": "calendar", "calendar": "calendar", "weather": "partly", "media": "music", "battery": "battery", "network": "wifi", "status": "shield", "text": "text", "logo": "mark"}
STYLES = {"big": "Large", "thin": "Thin figures", "stacked": "One over the other", "slash": "With the slash", "analog": "A watch face", "words": "In words", "binary": "Binary", "mono": "Like a console", "line": "On one line", "chip": "On a small plate", "month": "A month", "week": "This week", "ring": "In a ring", "flip": "Leaves that turn", "dots": "Made of dots", "number": "Large, with the slash", "page": "A page of a calendar", "cell": "A battery that empties", "bars": "Ten strokes", "cover": "With a large cover", "dot": "With a lamp", "lamp": "The lamp alone",
          "card": "On a plate", "days": "With the next days", "plain": "Without a plate", "small": "Small", "head": "Strong", "light": "Light", "body": "Plain", "mark": "The sign alone", "word": "Mark and name"}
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


class Shown(QWidget):
    """The lock screen itself, small, as the picture at the top of its page."""

    def __init__(self, page):
        super().__init__()
        self.page, self.view = page, None
        self.setFixedSize(560, 315)
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        if QQuickWidget and (SCENE / "Scene.qml").exists():
            self.view = QQuickWidget()
            self.view.setResizeMode(QQuickWidget.ResizeMode.SizeRootObjectToView)
            self.view.setClearColor(QColor(PAL["bg"]))
            self.hand = Hand(page)
            self.view.rootContext().setContextProperty("hand", self.hand)
            v.addWidget(self.view)
        else:
            v.addWidget(muted("The preview needs Qt Quick.", 12))

    def root(self):
        return self.view and self.view.rootObject()

    def put(self, d):
        if not self.view or not d:
            return
        if self.view.source().isEmpty():
            self.view.setSource(QUrl.fromLocalFile(str(SCENE / "Preview.qml")))
        o = self.view.rootObject()
        if o:
            o.setProperty("wall", where(d["picture"]))
            o.setProperty("json", json.dumps(dict(d["look"], typing=d["typing"])))


def where(f):
    """The address of a picture, from its file, its folder or "theme"."""
    f = Path(f) if f and f != "theme" else wall_of_theme()
    if f.is_dir():
        f = next(iter(sorted((f / "contents/images").glob("*"))), f)
    return QUrl.fromLocalFile(str(f)).toString()


def wall_of_theme():
    import sudosoc_skin
    try:
        n = json.loads(Path(f"/usr/share/sudosoc/themes/{sudosoc_skin.current()}.json").read_text()).get("wallpaper", "blood-moon")
    except (OSError, ValueError):
        n = "blood-moon"
    return Path(f"/usr/share/wallpapers/SUDOSOC-{n}")


class LockScreen(Draft):
    title, icon, about = "Lock screen", "preferences-desktop-screensaver", "What it shows, where each thing stands, and how you sign in"
    words = "lock login sddm clock widgets weather calendar music password screen greeter design wallpaper picture keyboard keypad pin glass blur frost typing"

    def make_sight(self):
        self.t, self.at = tool(), -1
        return Shown(self)

    def around(self, sight):
        h = QHBoxLayout()
        h.setSpacing(18)
        h.addWidget(sight)
        v = QVBoxLayout()
        v.setSpacing(12)
        n = muted("Drag anything to where you want it; it falls into place on the edges and the middle. Click it to change it.", 12)
        n.setWordWrap(True)
        v.addWidget(n)
        self.add_ = QComboBox()
        self.add_.addItem("Add something...")
        for k, x in NAMES.items():
            self.add_.addItem(x, k)
        self.add_.activated.connect(self.add)
        v.addWidget(self.add_)
        self.wait = QCheckBox("As it waits, before a touch")
        self.wait.clicked.connect(lambda on: sight.root() and sight.root().setProperty("waiting", on))
        v.addWidget(self.wait)
        v.addWidget(button("Another picture...", self.picture, icon="image"))
        v.addWidget(button("The picture of the theme", lambda: self.try_("picture", "theme"), icon="undo"))
        self.test = button("Try what is applied", lambda: QProcess.startDetached("sudosoc-lock", ["test"]), icon="eye")
        v.addWidget(self.test)
        v.addStretch(1)
        h.addLayout(v, 1)
        return h

    def build(self):
        self.small, self.queue, self.busy, self.press = {}, [], False, None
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
        self.size = Slide("Size", 30, 250, lambda x: self.set(s=x / 100), " %", step=5, live=True)
        v.addLayout(self.size)
        self.words_ = QLineEdit()
        self.words_.setMaxLength(160)
        self.words_.setPlaceholderText("What it says")
        self.words_.textEdited.connect(lambda t: self.set(text=t))
        v.addWidget(self.words_)
        self.hide_ = QCheckBox("Step aside while the password is typed")
        self.hide_.clicked.connect(lambda on: self.set(hide=on))
        v.addWidget(self.hide_)
        h = QHBoxLayout()
        h.addWidget(button("Take it away", self.drop, icon="trash"))
        h.addStretch(1)
        v.addLayout(h)
        w.add(self.edit)

        c = self.card("Ready designs", "Start from one of these, then change what you like below.")
        self.ready = c.add(Tiles(QSize(272, 153), self.paint))
        self.ready.itemClicked.connect(lambda _: self.use())
        self.gone = button("Forget this one", self.forget, icon="trash")
        c.row(button("Keep mine under a name...", self.keep, icon="pin"), self.gone)

        c = self.card("The way in", "What you see where the password is typed.")
        self.how = Choices(CARDS, lambda k, v: self.change(**{k: v}), 1)
        c.v.addLayout(self.how)
        self.frost = Slide("Frosted", 0, 100, lambda v: self.change(frost=v), " %", step=5, live=True)
        c.v.addLayout(self.frost)
        self.dim = Slide("Darker", 0, 90, lambda v: self.change(dim=v), " %", live=True)
        c.v.addLayout(self.dim)
        self.grey = QCheckBox("The picture loses its colour while you sign in")
        self.grey.clicked.connect(lambda on: self.change(grey=on))
        c.add(self.grey)
        self.shade = QCheckBox("Darker towards the foot, so that words there can be read")
        self.shade.clicked.connect(lambda on: self.change(shade=on))
        c.add(self.shade)
        c.add(muted("Its picture can be another than the desktop's: choose one above, or under Wallpapers.", 12))

        c = self.card("Typing", "The glass moves with every letter, so you know that it arrived. A letter of the real keyboard always moves it from the same place: nobody can read from it which one it was.")
        self.keys = Choices(TYPING, self.type, 1)
        c.v.addLayout(self.keys)
        c.add(muted("\u201cGoes by your password\u201d: after you get in, one word is kept, figures or letters, and nothing else of it. A pad on the screen does tell others that the password is figures alone; choose \u201cAlways letters\u201d if that matters to you.", 12))

        c = self.card("Weather", "For the weather piece. Once an hour the place is sent to open-meteo.com, and nothing else; without a place, nothing is asked.")
        self.city = QLineEdit()
        self.city.setPlaceholderText("City")
        self.city.setFixedWidth(260)
        self.city.returnPressed.connect(self.weather)
        c.row(self.city, button("Use it", self.weather), button("Turn it off", lambda: self.runner.run(["sudosoc-lock", "weather", "off"], "Turning it off...", "Off. No place is kept.")))

        c = self.card("The login screen", "The one before anybody has signed in. It has no music, weather or battery to show; the rest is the same.")
        c.row(button("Make it look like what is applied", lambda: self.runner.run(["sudosoc-lock", "login"], "Changing it...", "It looks like this from the next start."), True),
              button("As it came", lambda: self.runner.run(["sudosoc-lock", "login", "reset"], "Changing it...", "The login screen is as it came.")))
        n = muted("When it locks, and after how long:  Display > Screen off and lock.", 12)
        c.add(n)

    # ------------------------------------------------------------- pictures
    # Each design is drawn once by the lock screen itself, small, and kept.
    def paint(self, p, w, h, key):
        f = self.drawing(key)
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

    def drawing(self, key):
        """Named after everything it depends on, so that a new theme or a new
        version draws it again."""
        s = SCENE / "Scene.qml"
        t = f"{json.dumps(self.all[key]['look'], sort_keys=True)}{where(self.draft.get("picture"))}{PAL}{s.stat().st_mtime if s.exists() else 0}"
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
        o.setProperty("wall", where(self.draft.get("picture")))
        o.setProperty("json", json.dumps(dict(self.all[key]["look"], typing={"board": "button"})))   # the shape, without the keyboard over it
        # The glass is some frames behind the picture, and the hand must not wait for it.
        QTimer.singleShot(150, self.press.grabFramebuffer)
        QTimer.singleShot(420, lambda: self.drawn(key))

    def drawn(self, key):
        m = QPixmap.fromImage(self.press.grabFramebuffer())
        self.small[key] = m
        if key in self.all and not m.isNull():
            f = self.drawing(key)
            f.parent.mkdir(parents=True, exist_ok=True)
            for old in sorted(f.parent.glob("*.png"), key=lambda x: x.stat().st_mtime)[:-60]:
                old.unlink(missing_ok=True)
            m.save(str(f))
        self.queue = [k for k in self.queue if k != key]
        self.busy = False
        self.ready.viewport().update()
        QTimer.singleShot(250, self.draw)

    # ------------------------------------------------------------- changing
    def read(self):
        try:
            f = self.t.PICTURE.read_text().strip()
        except OSError:
            f = "theme"
        return {"look": self.t.current(), "typing": self.t.typing(), "picture": f or "theme"}

    def write(self, ch):
        self.t.put(self.draft["look"], **self.draft["typing"])
        return self.t.picture(ch["picture"]) if "picture" in ch else True

    @property
    def now(self):
        return self.draft["look"]

    def fill(self):
        self.all = {l["id"]: dict(l, look=self.t.clean(l["look"])) for l in self.t.ready() + self.t.mine()}
        self.ready.clear()
        for k, l in self.all.items():
            self.ready.put(k, l["name"], l["look"] == self.now)
        self.gone.setVisible(any(l["look"] == self.now and k.startswith("my-") for k, l in self.all.items()))

    def controls(self, d):
        l = d["look"]
        self.how.put(l)
        self.keys.put(d["typing"])
        self.frost.put(l["frost"])
        self.grey.setChecked(l["grey"])
        self.dim.put(l["dim"])
        self.shade.setChecked(l["shade"])
        self.fill()
        self.pick(self.at)

    def put(self):
        """A new look, on the picture."""
        self.draft["look"] = self.t.clean(json.loads(json.dumps(self.now)))
        self.look()

    def change(self, **k):
        self.draft["look"] = dict(self.now, **k)
        self.put()

    def type(self, k, v):
        self.try_("typing", dict(self.draft["typing"], **{k: v}))

    def use(self):
        k = self.ready.picked()
        if k:
            self.draft["look"], self.at = json.loads(json.dumps(self.all[k]["look"])), -1
            self.put()
            self.controls(self.draft)

    def pieces(self):
        """Of the draft, and no longer shared with what is in use."""
        self.draft["look"] = json.loads(json.dumps(self.now))
        return self.now["pieces"]

    def pick(self, i):
        l = self.now["pieces"]
        self.at = i if 0 <= i < len(l) else -1
        self.edit.setVisible(self.at >= 0)
        self.what.setText(NAMES[l[self.at]["k"]] if self.at >= 0 else "Click something in the picture.")
        self.piece.setVisible(self.at >= 0)
        if self.sight.root():
            self.sight.root().setProperty("chosen", self.at)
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
            self.pieces()[self.at].update(k)
            self.put()

    def moved(self, i, x, y):
        self.at = i
        self.pieces()[i].update(x=x, y=y)
        self.put()

    def add(self, i):
        k = self.add_.itemData(i)
        self.add_.setCurrentIndex(0)
        if k:
            self.pieces().append({"k": k, "x": .5, "y": .3, "s": 1, "style": self.t.KINDS[k][0]})
            self.put()
            self.pick(len(self.now["pieces"]) - 1)

    def drop(self):
        if self.at >= 0:
            self.pieces().pop(self.at)
            self.put()
            self.pick(-1)

    def keep(self):
        n, ok = QInputDialog.getText(self, "Keep it", "Its name:")
        if ok and n.strip():
            self.t.save(n.strip()[:40], self.now)
            self.fill()

    def forget(self):
        k = self.ready.picked()
        if k and QMessageBox.question(self, "Forget it", f"Forget {self.all[k]['name']}? The lock screen stays as it is.") == QMessageBox.StandardButton.Yes:
            self.runner.run(["sudosoc-lock", "forget", k], "Forgetting it...", "Forgotten.")

    def picture(self):
        f, _ = QFileDialog.getOpenFileName(self, "Choose a picture", str(Path.home()), "Pictures (*.png *.jpg *.jpeg *.webp)")
        if f:
            self.try_("picture", f)

    def weather(self):
        if self.city.text().strip():
            self.runner.run(["sudosoc-lock", "weather", self.city.text().strip()], "Looking it up...", "The weather is there. Add the weather piece to see it.")
