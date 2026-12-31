import importlib.machinery
import importlib.util
import json
import shutil
from pathlib import Path

from PyQt6.QtCore import QProcess, QRectF, QSize, Qt, QUrl, pyqtSlot, QObject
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
CARDS = (("card", "The way in", (("blade", "The slash, at the left"), ("split", "The slash, at the right"), ("centre", "A plate in the middle"), ("corner", "Small, in the corner"), ("strip", "A strip along the foot"), ("console", "A console"), ("bare", "Only the password"))),
         ("tint", "Over the picture", (("", "The dark of the theme"), ("red", "Dark red"), ("blue", "Dark blue"), ("black", "Black"))))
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
    words = "lock login sddm clock widgets weather calendar music password screen greeter design wallpaper picture"

    def build(self):
        self.t, self.look, self.at, self.own = tool(), None, -1, False
        c = self.card("Ready designs", "Start from one of these, then change what you like below.")
        self.ready = c.add(Tiles(QSize(226, 128), self.paint))
        self.ready.itemClicked.connect(lambda _: self.use())
        self.gone = button("Forget this one", self.forget, icon="trash")
        c.row(button("Keep mine under a name...", self.keep, icon="pin"), self.gone)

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

        c = self.card("Signing in, and the picture")
        self.how = Choices(CARDS, lambda k, v: self.change(**{k: v}), 2)
        c.v.addLayout(self.how)
        self.dim = Slide("Darker", 0, 90, lambda v: self.change(dim=v), " %")
        c.v.addLayout(self.dim)
        self.shade = QCheckBox("Darker towards the foot, so that words there can be read")
        self.shade.clicked.connect(lambda on: self.change(shade=on))
        c.add(self.shade)
        c.row(button("Another picture...", self.picture, icon="image"), button("The picture of the theme", lambda: self.behind("theme"), icon="undo"))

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
    def paint(self, p, w, h, key):
        l = self.all[key]["look"]
        if not getattr(self, "wall", None):
            f = next(iter(sorted(Path("/usr/share/wallpapers/SUDOSOC-blood-moon/contents").glob("screenshot.*"))), None)
            self.wall = QPixmap(str(f)).scaled(w, h, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation) if f else QPixmap(w, h)
        p.drawPixmap(0, 0, self.wall)
        t = QColor({"red": "#3E080C", "blue": "#0B1A30", "black": "#000000"}.get(l["tint"], PAL["bg"]))
        t.setAlphaF(min(.9, l["dim"] / 100 + .1))
        p.fillRect(0, 0, w, h, t)
        ink, line, plate = QColor("#F4F1EA"), QColor(PAL["line"]), QColor(8, 9, 11, 225)
        for q in l["pieces"]:
            k, s, st = q["k"], q["s"], q.get("style", "")
            bw, bh = {"clock": (56 * s, 26 * s), "date": (40, 6), "calendar": (34, 30), "weather": (38, 12), "media": (44, 12), "text": (34, 6), "logo": (24, 8)}.get(k, (16, 5))
            if k == "clock" and st in ("stacked", "analog", "words"):
                bw, bh = 34 * s, 40 * s
            x, y = 6 + (w - 12 - bw) * q["x"], 6 + (h - 12 - bh) * q["y"]
            if k == "clock" and st == "analog":
                p.setPen(ink)
                p.drawEllipse(QRectF(x, y, bw, bw))
                p.drawLine(int(x + bw / 2), int(y + bw / 2), int(x + bw / 2), int(y + 6))
            elif k == "clock":
                f = head_font(1)
                f.setPixelSize(max(8, int(bh / (2 if st in ("stacked", "words") else 1))))
                p.setFont(f)
                p.setPen(ink)
                p.drawText(QRectF(x - 20, y, bw + 40, bh), int(Qt.AlignmentFlag.AlignCenter), {"stacked": "10\n41", "slash": "10 / 41", "words": "ten\nforty", "binary": "::::", "mono": "10:41:07"}.get(st, "10:41"))
            elif k in ("calendar", "weather", "media"):
                p.fillRect(QRectF(x, y, bw, bh), plate)
                p.fillRect(QRectF(x + 3, y + 3, bw * .5, 2), ink)
            else:
                p.fillRect(QRectF(x, y + bh / 2, bw, 2), ink if k != "logo" else line)
        c = l["card"]
        r = {"blade": (0, 0, .34, 1), "split": (.66, 0, .34, 1), "centre": (.33, .3, .34, .46), "corner": (.05, .58, .3, .34), "strip": (0, .8, 1, .2), "console": (.2, .3, .6, .4), "bare": (.36, .82, .28, .001)}[c]
        p.fillRect(QRectF(r[0] * w, r[1] * h, r[2] * w, r[3] * h), plate)
        fx, fy, fw = (r[0] + r[2] / 2) * w, (r[1] + r[3] * .62) * h, min(60, r[2] * w * .7)
        p.setPen(line)
        p.drawRect(QRectF(fx - fw / 2, fy, fw, 8))
        if c in ("blade", "split"):
            x = (r[0] + r[2]) * w if c == "blade" else r[0] * w
            p.drawLine(int(x), 0, int(x) + (-14 if c == "blade" else 14), h)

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
        self.dim.put(l["dim"])
        self.shade.setChecked(l["shade"])
        if self.view:
            if self.view.source().isEmpty():
                self.view.setSource(QUrl.fromLocalFile(str(SCENE / "Preview.qml")))
            o = self.view.rootObject()
            if o:
                o.setProperty("wall", self.behind_())
                o.setProperty("json", json.dumps(l))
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
            self.app.say("Changed. You see it the next time it locks.", "ok")
        self.show_()

    def weather(self):
        if self.city.text().strip():
            self.runner.run(["sudosoc-lock", "weather", self.city.text().strip()], "Looking it up...", "The weather is there. Add the weather piece to see it.")
