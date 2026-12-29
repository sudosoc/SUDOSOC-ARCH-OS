import os
import shutil
import subprocess
from pathlib import Path

from PyQt6.QtCore import QPointF, QRectF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QImage, QImageReader, QPainter, QPainterPath, QPen, QPixmap
from PyQt6.QtWidgets import QDialog, QDialogButtonBox, QFileDialog, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QSlider, QVBoxLayout, QWidget

import system
from parts import Page, button
from sudosoc_skin import PAL, head_font, muted

OURS, PLASMA = Path("/usr/local/share/plasma/avatars"), Path("/usr/share/plasma/avatars")
FACE = Path.home() / ".face"
FIRST = ("Operators", "People", "Animals", "Egypt", "Space", "Robots", "Pixel", "Places", "Things", "Patterns", "Plants")


def packs():
    """{name: [files]}: ours in their order, any other folder after them, then Plasma's photographs."""
    out = {d.name: sorted(d.glob("*.png")) for d in sorted(OURS.glob("*/"), key=lambda d: (FIRST.index(d.name) if d.name in FIRST else 99, d.name))} if OURS.is_dir() else {}
    out["Photographs"] = sorted((PLASMA / "photos").glob("*.png"))
    return {k: v for k, v in out.items() if v}


def round_(pix, size):
    """A square picture as the circle it will be seen in."""
    out = QPixmap(size, size)
    out.fill(Qt.GlobalColor.transparent)
    p = QPainter(out)
    p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
    c = QPainterPath()
    c.addEllipse(QRectF(0, 0, size, size))
    p.setClipPath(c)
    p.drawPixmap(QRectF(0, 0, size, size), pix, QRectF(pix.rect()))
    p.end()
    return out


class Faces(QWidget):
    """Round pictures in as many columns as fit."""
    chosen, taken = pyqtSignal(str), pyqtSignal(str)
    SIZE, GAP = 92, 16

    def __init__(self):
        super().__init__()
        self.files, self.pix, self.now, self.hot = [], [], -1, -1
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setAccessibleName("Pictures")

    def put(self, files):
        r = self.devicePixelRatioF()
        self.files, self.now, self.hot = files, -1, -1
        self.pix = [round_(QPixmap(str(f)), int(self.SIZE * r)) for f in files]
        self.fit()
        self.update()

    def cols(self):
        return max(1, (self.width() + self.GAP) // (self.SIZE + self.GAP))

    def fit(self):
        self.setFixedHeight(max(1, -(-len(self.files) // self.cols())) * (self.SIZE + 34))

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.fit()

    def box(self, i):
        n = self.cols()
        return QRectF(i % n * (self.SIZE + self.GAP) + 3, i // n * (self.SIZE + 34) + 3, self.SIZE, self.SIZE)

    def under(self, pos):
        return next((i for i in range(len(self.files)) if self.box(i).contains(pos)), -1)

    def pick(self, i):
        if 0 <= i < len(self.files):
            self.now = i
            self.update()
            self.chosen.emit(str(self.files[i]))

    def mouseMoveEvent(self, e):
        i = self.under(e.position())
        if i != self.hot:
            self.hot = i
            self.setCursor(Qt.CursorShape.PointingHandCursor if i >= 0 else Qt.CursorShape.ArrowCursor)
            self.update()

    def leaveEvent(self, _):
        self.hot = -1
        self.update()

    def mousePressEvent(self, e):
        self.pick(self.under(e.position()))

    def mouseDoubleClickEvent(self, e):
        i = self.under(e.position())
        if i >= 0:
            self.taken.emit(str(self.files[i]))

    def keyPressEvent(self, e):
        d = {Qt.Key.Key_Right: 1, Qt.Key.Key_Left: -1, Qt.Key.Key_Down: self.cols(), Qt.Key.Key_Up: -self.cols()}.get(e.key())
        if d:
            self.pick(max(0, min(len(self.files) - 1, self.now + d)))
        elif e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and self.now >= 0:
            self.taken.emit(str(self.files[self.now]))
        else:
            super().keyPressEvent(e)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        p.setFont(head_font(9))
        for i, f in enumerate(self.files):
            b = self.box(i)
            p.drawPixmap(b, self.pix[i], QRectF(self.pix[i].rect()))
            if i in (self.now, self.hot):
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.setPen(QPen(QColor(PAL["line" if i == self.now else "muted"]), 3 if i == self.now else 2))
                p.drawEllipse(b)
            p.setPen(QColor(PAL["text" if i in (self.now, self.hot) else "muted"]))
            p.drawText(QRectF(b.x() - 8, b.bottom() + 5, b.width() + 16, 20), Qt.AlignmentFlag.AlignHCenter, f.stem)
        p.end()


class Crop(QDialog):
    """Which part of a photograph is seen: drag it, and zoom."""
    SIDE = 320

    def __init__(self, image, parent):
        super().__init__(parent)
        self.setWindowTitle("Your picture")
        self.image, self.pix = image, QPixmap.fromImage(image)
        self.low = self.SIDE / min(image.width(), image.height())
        self.k, self.mid, self.grab = self.low, QPointF(image.width() / 2, image.height() / 2), None
        v = QVBoxLayout(self)
        v.setContentsMargins(20, 20, 20, 16)
        v.setSpacing(12)
        self.view = QLabel()
        self.view.setFixedSize(self.SIDE, self.SIDE)
        self.view.setCursor(Qt.CursorShape.OpenHandCursor)
        self.view.installEventFilter(self)
        v.addWidget(self.view, 0, Qt.AlignmentFlag.AlignHCenter)
        self.zoom = QSlider(Qt.Orientation.Horizontal)
        self.zoom.setRange(100, 500)
        self.zoom.setAccessibleName("Zoom")
        self.zoom.valueChanged.connect(self.show_)
        v.addWidget(self.zoom)
        v.addWidget(muted("Drag the picture to place it.", 12))
        b = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        b.button(QDialogButtonBox.StandardButton.Ok).setText("Use it")
        b.accepted.connect(self.accept)
        b.rejected.connect(self.reject)
        v.addWidget(b)
        self.show_()

    def part(self):
        """The square of the photograph that is inside the circle."""
        self.k = self.low * self.zoom.value() / 100
        s = self.SIDE / self.k
        w, h = self.image.width(), self.image.height()
        self.mid = QPointF(max(s / 2, min(w - s / 2, self.mid.x())), max(s / 2, min(h - s / 2, self.mid.y())))
        return QRectF(self.mid.x() - s / 2, self.mid.y() - s / 2, s, s)

    def result(self, size=512):
        out = QImage(size, size, QImage.Format.Format_RGB32)
        out.fill(QColor("#14161A"))
        p = QPainter(out)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.drawImage(QRectF(0, 0, size, size), self.image, self.part())
        p.end()
        return out

    def show_(self, *_):
        out = QPixmap(self.SIDE, self.SIDE)
        p = QPainter(out)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        p.drawPixmap(QRectF(0, 0, self.SIDE, self.SIDE), self.pix, self.part())
        dim, k = QPainterPath(), QColor(PAL["bg"])
        dim.addRect(QRectF(0, 0, self.SIDE, self.SIDE))
        dim.addEllipse(QRectF(1, 1, self.SIDE - 2, self.SIDE - 2))
        k.setAlphaF(.72)
        p.fillPath(dim, k)
        p.setPen(QPen(QColor(PAL["line"]), 2))
        p.drawEllipse(QRectF(1, 1, self.SIDE - 2, self.SIDE - 2))
        p.end()
        self.view.setPixmap(out)

    def eventFilter(self, _o, e):
        t = e.type()
        if t == e.Type.MouseButtonPress:
            self.grab = e.position()
        elif t == e.Type.MouseMove and self.grab is not None:
            d = e.position() - self.grab
            self.grab = e.position()
            self.mid -= d / self.k
            self.show_()
        elif t == e.Type.MouseButtonRelease:
            self.grab = None
        elif t == e.Type.Wheel:
            self.zoom.setValue(self.zoom.value() + (12 if e.angleDelta().y() > 0 else -12))
        else:
            return False
        return True


def account(*call):
    r = subprocess.run(["busctl", "--system", *call[:1], "org.freedesktop.Accounts", f"/org/freedesktop/Accounts/User{os.getuid()}", "org.freedesktop.Accounts.User", *call[1:]], capture_output=True, text=True)
    return r.returncode, r.stdout.strip()


def current():
    f = account("get-property", "IconFile")[1].removeprefix("s ").strip('"') if system.have("busctl") else ""
    return next((x for x in (f, str(FACE)) if x and os.path.isfile(x) and os.access(x, os.R_OK)), "")


def use(image):
    """Make it the account's picture: for the login screen through the accounts
    service, and as ~/.face for whatever reads that. A sentence if it failed."""
    if not image.save(str(FACE), "PNG"):
        return "It could not be saved in your home folder."
    FACE.chmod(0o644)
    icon = FACE.with_name(".face.icon")
    if icon.is_symlink() or not icon.exists():
        icon.unlink(missing_ok=True)
        icon.symlink_to(FACE.name)
    else:
        shutil.copy(FACE, icon)
    if system.have("busctl") and account("call", "SetIconFile", "s", str(FACE))[0]:
        return "The lock screen and the menu have it; the login screen did not take it."
    return ""


class Picture(Page):
    title, icon, about = "Picture", "user-identity", "The picture beside your name, at login, on the lock screen and in the menu"
    words = "avatar face photo user account profile image"

    def build(self):
        c = self.card()
        h = QHBoxLayout()
        h.setSpacing(24)
        self.big = QLabel()
        self.big.setFixedSize(132, 132)
        h.addWidget(self.big)
        v = QVBoxLayout()
        v.setSpacing(6)
        name = QLabel(os.environ.get("USER", ""))
        name.setFont(head_font(17))
        self.says = muted("")
        v.addStretch(1)
        v.addWidget(name)
        v.addWidget(self.says)
        row = QHBoxLayout()
        row.setSpacing(10)
        self.go = button("Use this picture", self.take, True)
        for b in (self.go, button("A photo of mine", self.photo, icon="folder-pictures")):
            row.addWidget(b)
        row.addStretch(1)
        v.addSpacing(6)
        v.addLayout(row)
        v.addStretch(1)
        h.addLayout(v, 1)
        c.v.addLayout(h)
        self.want, self.packs = "", packs()
        c = self.card("Choose one", f"{sum(map(len, self.packs.values()))} pictures in {len(self.packs)} packs. Double-click to use one at once.")
        self.tabs, bar, line = {}, QVBoxLayout(), None
        bar.setSpacing(8)
        for i, k in enumerate(self.packs):
            if i % 6 == 0:
                line = QHBoxLayout()
                line.setSpacing(8)
                bar.addLayout(line)
            b = QPushButton(k)
            b.setCheckable(True)
            b.setAutoExclusive(True)
            b.clicked.connect(lambda _=0, k=k: self.open(k))
            self.tabs[k] = b
            line.addWidget(b, 1)
        c.v.addLayout(bar)
        self.faces = c.add(Faces())
        self.faces.chosen.connect(self.look)
        self.faces.taken.connect(lambda f: (self.look(f), self.take()))
        if self.packs:
            self.open(next(iter(self.packs)))

    def open(self, k):
        self.tabs[k].setChecked(True)
        self.faces.put(self.packs[k])

    def shown(self):
        self.want = ""
        self.look(current(), False)

    def look(self, f, new=True):
        if new:
            self.want = f
        pix = QPixmap()
        pix.loadFromData(Path(f).read_bytes()) if f else None
        r = self.devicePixelRatioF()
        if pix.isNull():
            self.big.setPixmap(self.letter(int(132 * r), r))
        else:
            side = min(pix.width(), pix.height())
            p = round_(pix.copy((pix.width() - side) // 2, (pix.height() - side) // 2, side, side), int(132 * r))
            p.setDevicePixelRatio(r)
            self.big.setPixmap(p)
        self.says.setText(f"{Path(f).stem}, not used yet" if new else "Your picture now" if f else "No picture yet")
        self.go.setEnabled(bool(self.want))

    def letter(self, n, r):
        """Until there is a picture: the first letter of the name."""
        out = QPixmap(n, n)
        out.fill(Qt.GlobalColor.transparent)
        p = QPainter(out)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor(PAL["border"]), 2 * r))
        p.setBrush(QColor(PAL["deep"]))
        p.drawEllipse(QRectF(r, r, n - 2 * r, n - 2 * r))
        f = head_font(36)
        f.setPixelSize(int(58 * r))
        p.setFont(f)
        p.setPen(QColor(PAL["text"]))
        p.drawText(QRectF(0, 0, n, n), Qt.AlignmentFlag.AlignCenter, (os.environ.get("USER") or "?")[0].upper())
        p.end()
        out.setDevicePixelRatio(r)
        return out

    def give(self, image):
        bad = use(image)
        self.app.say(bad or "This is your picture now.", "warn" if bad else "ok")
        self.shown()

    def take(self):
        if self.want:
            self.give(QImage(self.want))

    def photo(self):
        f, _ = QFileDialog.getOpenFileName(self, "A photo of yours", str(Path.home() / "Pictures" if (Path.home() / "Pictures").is_dir() else Path.home()), "Pictures (*.png *.jpg *.jpeg *.webp *.bmp *.avif *.heic)")
        if not f:
            return
        rd = QImageReader(f)
        rd.setAutoTransform(True)               # a phone's photo says which way is up
        size = rd.size()
        if size.isValid() and max(size.width(), size.height()) > 3000:
            rd.setScaledSize(size.scaled(QSize(3000, 3000), Qt.AspectRatioMode.KeepAspectRatio))
        i = rd.read()
        if i.isNull():
            self.app.say("That file could not be read as a picture.", "warn")
            return
        d = Crop(i, self)
        if d.exec() == QDialog.DialogCode.Accepted:
            self.give(d.result())
