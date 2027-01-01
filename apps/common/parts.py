"""The pieces the pages are built from."""
from PyQt6.QtCore import QPointF, QRectF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QIcon, QPainter, QPen, QPolygonF
from PyQt6.QtWidgets import (QAbstractItemView, QComboBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QSlider,
                             QPushButton, QSizePolicy, QStyle, QStyledItemDelegate, QVBoxLayout, QWidget)

from sudosoc_skin import PAL, Card, first, glyph, head_font, muted, pane

TONE = {"ok": "success", "warn": "warning", "bad": "error", "off": "muted", "": "text"}


def picture(name, size):
    w = QLabel()
    w.setPixmap(QIcon.fromTheme(name).pixmap(QSize(size, size)))
    w.setFixedSize(size, size)
    return w


def button(text, act, main=False, icon=None):
    b = QPushButton(text)
    b.setDefault(main)
    b.setAutoDefault(False)
    if icon:                            # one of our line glyphs
        b.setIcon(glyph(icon, 18, "#FFFFFF" if main else None))
        b.setIconSize(QSize(18, 18))
    if main:                            # the one thing this card is for
        first(b)
    b.clicked.connect(lambda: act())
    return b


class Page(QWidget):
    """A page knows its name, its picture and what can be found on it."""
    title, icon, about, words = "", "", "", ""

    def __init__(self, app):
        super().__init__()
        self.app, self.runner = app, app.runner
        self.v = QVBoxLayout(self)
        self.v.setContentsMargins(0, 0, 0, 0)
        self.v.setSpacing(16)
        self.before()
        self.build()
        self.v.addStretch(1)

    def before(self):
        """What has to be there before build."""

    def build(self):
        pass

    def shown(self):
        """Called whenever the page comes to the front."""

    def card(self, title="", subtitle=""):
        c = Card(title, subtitle)
        self.v.addWidget(c)
        return c


class Tap(QFrame):
    """Something you can click that is not a button: a plate that lights up."""
    clicked = pyqtSignal()

    def __init__(self, height):
        super().__init__()
        self.setFixedHeight(height)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton and self.rect().contains(e.position().toPoint()):
            self.clicked.emit()

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.clicked.emit()
        else:
            super().keyPressEvent(e)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        hot = self.underMouse() or self.hasFocus()
        f = QColor(PAL["sel" if hot else "surface2"])
        f.setAlphaF(.55 if hot else .5)
        p.setBrush(f)
        p.setPen(QPen(QColor(PAL["line" if hot else "border"]), 1.2))
        p.drawPath(pane(self.width(), self.height(), "button"))
        p.end()


class Tile(Tap):
    """Picture, name, and a line on what it is for."""

    def __init__(self, icon, name, line, act):
        super().__init__(72)
        h = QHBoxLayout(self)
        h.setContentsMargins(14, 8, 12, 8)
        h.setSpacing(12)
        h.addWidget(picture(icon, 40))
        v = QVBoxLayout()
        v.setSpacing(1)
        v.addStretch(1)
        t = QLabel(name)
        t.setFont(head_font(11))
        v.addWidget(t)
        s = muted(line, 12)
        v.addWidget(s)
        v.addStretch(1)
        h.addLayout(v, 1)
        self.clicked.connect(lambda: act())
        self.setAccessibleName(name)


class Status(Tap):
    """One fact about the system: a picture, what it is, how it stands."""

    def __init__(self, icon, name, act):
        super().__init__(92)
        h = QHBoxLayout(self)
        h.setContentsMargins(16, 10, 14, 10)
        h.setSpacing(14)
        h.addWidget(picture(icon, 48))
        v = QVBoxLayout()
        v.setSpacing(0)
        v.addStretch(1)
        v.addWidget(muted(name, 12))
        self.value = QLabel("...")
        self.value.setFont(head_font(13))
        v.addWidget(self.value)
        self.note = muted("", 12)
        v.addWidget(self.note)
        v.addStretch(1)
        h.addLayout(v, 1)
        self.clicked.connect(lambda: act())
        self.setAccessibleName(name)

    def set(self, value, note="", tone=""):
        self.value.setText(value)
        self.value.setStyleSheet(f"color:{PAL[TONE[tone]]};")
        self.note.setText(note)


class Row(QWidget):
    """A check: how it went, what it is, what was found, and the way to fix it."""

    def __init__(self, name):
        super().__init__()
        h = QHBoxLayout(self)
        h.setContentsMargins(0, 5, 0, 5)
        h.setSpacing(14)
        self.dot = Dot()
        h.addWidget(self.dot)
        v = QVBoxLayout()
        v.setSpacing(0)
        t = QLabel(name)
        t.setFont(head_font(11))
        v.addWidget(t)
        self.says = muted("Checking...", 13)
        self.says.setWordWrap(True)
        v.addWidget(self.says)
        h.addLayout(v, 1)
        self.fix = QPushButton()
        self.fix.setAutoDefault(False)
        self.fix.hide()
        h.addWidget(self.fix)
        self._act = None
        self.fix.clicked.connect(lambda: self._act and self._act())
        self.line = h

    def also(self, *buttons):
        """More than one way out of it."""
        for b in buttons:
            self.line.addWidget(b)
        return self

    def set(self, tone, says, fix=None, act=None):
        self.dot.set(tone)
        self.says.setText(says)
        self._act = act
        self.fix.setVisible(bool(fix))
        self.fix.setText(fix or "")


class Dot(QWidget):
    """A tick, a slash or a cross, so the colour is not the only sign."""

    def __init__(self):
        super().__init__()
        self.setFixedSize(26, 26)
        self.tone = "off"

    def set(self, tone):
        self.tone = tone
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        c = QColor(PAL[TONE[self.tone]])
        f = QColor(c)
        f.setAlphaF(.22)
        p.setBrush(f)
        p.setPen(QPen(c, 1.2))
        p.drawPath(pane(26, 26, 6))
        p.setPen(QPen(c, 2.4))
        P = QPointF
        if self.tone == "ok":
            p.drawPolyline(QPolygonF([P(7, 13.5), P(11.5, 18), P(19, 9)]))
        elif self.tone == "bad":
            p.drawLine(P(8.5, 8.5), P(17.5, 17.5))
            p.drawLine(P(17.5, 8.5), P(8.5, 17.5))
        elif self.tone == "warn":
            p.drawLine(P(13, 7), P(13, 14.5))
            p.drawPoint(P(13, 18.8))
        else:
            p.drawLine(P(8.5, 13), P(17.5, 13))
        p.end()


def rule():
    f = QFrame()
    f.setFixedHeight(1)
    f.setStyleSheet(f"background:{PAL['border']};border:none;")
    return f


def grid(widgets, cols, gap=10, fill=False):
    """With fill, the last one takes the room that is left beside it."""
    g = QGridLayout()
    g.setSpacing(gap)
    for i, w in enumerate(widgets):
        g.addWidget(w, i // cols, i % cols, 1, cols - i % cols if fill and i == len(widgets) - 1 else 1)
    for c in range(cols):
        g.setColumnStretch(c, 1)
    return g


def table(rows):
    # Padding with spaces does not work: rich text folds a run of them into one.
    w = QLabel("<table cellpadding='4'>" + "".join(
        f"<tr><td style='color:{PAL['muted']}; padding-right:30px'>{k}</td><td>{v or '-'}</td></tr>" for k, v in rows) + "</table>")
    w.setTextFormat(Qt.TextFormat.RichText)
    w.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    return w


class TileArt(QStyledItemDelegate):
    """Pictures in a grid: round, a name, and the red edge on the
    one that is in use."""

    def __init__(self, size, draw):
        super().__init__()
        self.size, self.draw = size, draw

    def sizeHint(self, *_):
        return QSize(self.size.width() + 14, self.size.height() + 44)

    def paint(self, p, o, ix):
        p.save()
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.size.width(), self.size.height()
        p.translate(o.rect.x() + 6, o.rect.y() + 6)
        clip = pane(w, h, "card")
        p.save()
        p.setClipPath(clip)
        self.draw(p, w, h, ix.data(Qt.ItemDataRole.UserRole))
        p.restore()
        on = bool(o.state & QStyle.StateFlag.State_Selected)
        hot = bool(o.state & QStyle.StateFlag.State_MouseOver)
        p.setPen(QPen(QColor(PAL["line"] if on else PAL["muted"] if hot else PAL["border"]), 2.4 if on else 1.2))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(clip)
        p.setPen(QColor(PAL["text"] if on or hot else PAL["muted"]))
        p.setFont(head_font(10.5))
        p.drawText(QRectF(2, h + 6, w, 24), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, ix.data())
        p.restore()


class Grip(QWidget):
    """The edge above what a window says it is doing: drag it up for more. The
    height is remembered, and a double click gives the usual one back."""

    def __init__(self, what, room, name):
        super().__init__()
        self.what, self.room, self.name, self.from_ = what, room, name, None
        self.setFixedHeight(9)
        self.setCursor(Qt.CursorShape.SizeVerCursor)
        self.setToolTip("Drag to make it taller or shorter")
        self.setAccessibleName("Height of the details")

    def file(self):
        import conf
        return conf.CONFIG / "sudosoc/details"

    def kept(self, usual):
        self.usual = usual
        try:
            return max(80, min(1200, int(dict(l.split("=") for l in self.file().read_text().split())[self.name])))
        except (OSError, ValueError, KeyError):
            return usual

    def to(self, h):
        # No taller than what leaves the page its least room.
        w, l = self.window(), self.what()
        free = l.height() + w.height() - w.minimumSizeHint().height()
        l.setFixedHeight(max(80, min(int(self.room() * .75), free, int(h))))

    def mousePressEvent(self, e):
        self.from_ = (e.globalPosition().y(), self.what().height())

    def mouseMoveEvent(self, e):
        if self.from_:
            self.to(self.from_[1] + self.from_[0] - e.globalPosition().y())

    def mouseReleaseEvent(self, _):
        self.from_ = None
        self.keep()

    def mouseDoubleClickEvent(self, _):
        self.to(self.usual)
        self.keep()

    def keep(self):
        f = self.file()
        try:
            d = dict(l.split("=") for l in f.read_text().split()) if f.exists() else {}
            d[self.name] = str(self.what().height())
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text("\n".join(f"{k}={v}" for k, v in d.items()) + "\n")
        except (OSError, ValueError):
            pass

    def enterEvent(self, e):
        self.update()

    leaveEvent = enterEvent

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(PAL["line" if self.underMouse() else "muted"]))
        p.drawRoundedRect(QRectF(self.width() / 2 - 22, 3, 44, 3), 1.5, 1.5)
        p.end()


class Tiles(QListWidget):
    """A list that lays its tiles out in as many columns as fit, and is
    exactly as tall as that needs - the page scrolls, not the grid."""

    def __init__(self, size, draw):
        super().__init__()
        self.setViewMode(QListWidget.ViewMode.IconMode)
        self.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.setMovement(QListWidget.Movement.Static)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setMouseTracking(True)
        self.setStyleSheet("QListWidget{background:transparent;}")
        self.art = TileArt(size, draw)
        self.setItemDelegate(self.art)

    def put(self, key, label, on=False):
        it = QListWidgetItem(label)
        it.setData(Qt.ItemDataRole.UserRole, key)
        self.addItem(it)
        self.fit()                          # also for those that come after it was shown
        if on:
            self.setCurrentItem(it)

    def picked(self):
        it = self.currentItem()
        return it.data(Qt.ItemDataRole.UserRole) if it else None

    def wheelEvent(self, e):
        e.ignore()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.fit()

    def fit(self):
        s = self.art.sizeHint()
        cols = max(1, (self.viewport().width() - 1) // s.width())
        self.setFixedHeight(s.height() * -(-self.count() // cols) + 6)


class Choices(QGridLayout):
    """Names with a list each. rows: (key, name, ((value, words), ...)); told
    is called with the key and the value that was chosen."""

    def __init__(self, rows, told, cols=1):
        super().__init__()
        self.lists = {}
        self.setHorizontalSpacing(14)
        self.setVerticalSpacing(10)
        for i, (k, name, items) in enumerate(rows):
            b = QComboBox()
            for _, t in items:
                b.addItem(t)
            b.activated.connect(lambda n, k=k, items=items: told(k, items[n][0]))
            self.lists[k] = (b, [v for v, _ in items])
            self.addWidget(QLabel(name), i // cols, i % cols * 3)
            self.addWidget(b, i // cols, i % cols * 3 + 1)
        for c in range(cols):
            self.setColumnMinimumWidth(c * 3 + 2, 18)
        self.setColumnStretch(cols * 3, 1)

    def put(self, state):
        for k, (b, vs) in self.lists.items():
            if state.get(k) in vs:
                b.setCurrentIndex(vs.index(state[k]))


class Slide(QHBoxLayout):
    """A name, a slider and its number; told(value) when it is let go."""

    def __init__(self, name, least, most, told, unit=" px", step=1, wide=280, live=False):
        super().__init__()
        self.setSpacing(14)
        self.bar, self.says = QSlider(Qt.Orientation.Horizontal), QLabel()
        self.bar.setRange(least // step, most // step)
        self.bar.setFixedWidth(wide)
        self.bar.setAccessibleName(name)
        self.step, self.quiet = step, False
        self.bar.valueChanged.connect(lambda v: self.says.setText(f"{v * step}{unit}"))
        if live:                                # on a picture, at every step
            self.bar.valueChanged.connect(lambda v: self.quiet or told(v * step))
        else:
            self.bar.sliderReleased.connect(lambda: told(self.bar.value() * step))
        for w in (QLabel(name), self.bar, self.says):
            self.addWidget(w)
        self.addStretch(1)

    def put(self, v):
        self.quiet = True
        self.bar.setValue(int(v) // self.step)
        self.quiet = False


class Keys(QPushButton):
    """The shortcut that opens the drawer or the menu, and a way to change it."""

    def __init__(self, what, page):
        super().__init__()
        self.what, self.page = what, page
        self.setAutoDefault(False)
        self.setIcon(glyph("keyboard", 18))
        self.clicked.connect(self.ask)

    # The drawer and the menu are asked for theirs; the rest is KDE's to know.
    KNOWN = {"search": ("org.kde.krunner.desktop", "_launch")}

    def put(self):
        import dock
        if self.what in self.KNOWN:
            import keys
            s = keys.find(*self.KNOWN[self.what])
            self.setText("Shortcut:  " + (", ".join(k for k in s["keys"] if k != "Search") if s and s["keys"] else "none"))
        else:
            self.setText("Shortcut:  " + (dock.key(self.what) or "none"))

    def ask(self):
        import dock
        from PyQt6.QtWidgets import QDialog, QDialogButtonBox, QKeySequenceEdit
        d = QDialog(self.window())
        d.setWindowTitle("Shortcut")
        v = QVBoxLayout(d)
        v.setContentsMargins(24, 20, 24, 18)
        v.setSpacing(12)
        v.addWidget(QLabel("Press the keys that should open it."))
        e = QKeySequenceEdit()
        e.setMaximumSequenceLength(1)
        v.addWidget(e)
        v.addWidget(muted("Or one of these, which cannot be pressed here:", 12))
        h, got = QHBoxLayout(), []
        for k, n in (("Meta", "Meta alone"), ("Alt+F1", "Alt+F1"), ("Ctrl+Escape", "Ctrl+Esc"), ("Meta+Space", "Meta+Space")):
            h.addWidget(button(n, lambda k=k: (got.append(k), d.accept())))
        v.addLayout(h)
        b = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        b.accepted.connect(d.accept)
        b.rejected.connect(d.reject)
        v.addWidget(b)
        e.setFocus()
        if not d.exec():
            return
        k = got[0] if got else e.keySequence().toString()
        if not k:
            return
        if self.what in self.KNOWN:
            import keys
            s = keys.find(*self.KNOWN[self.what])
            who = keys.taken(k, s)
            ok = bool(s) and not who and keys.give(s, [k])
            self.page.app.say(f"{k} belongs to: {who['name']}. Give that one other keys first." if who else f"{k} opens it now." if ok else "The desktop did not answer.", "ok" if ok else "warn")
            self.put()
            return
        other = "menu" if self.what == "drawer" else "drawer"
        if dock.key(other) == k:
            self.page.app.say(f"{k} opens the {other} already. Give that one other keys first.", "warn")
            return
        ok = dock.key(self.what, k)
        self.page.app.say(f"{k} opens it now." if ok else "The desktop did not answer.", "ok" if ok else "warn")
        self.put()


def choose_glyph(parent, now=""):
    """One of our glyphs, or a picture of one's own: its name or its path."""
    from pathlib import Path

    from PyQt6.QtWidgets import QDialog, QFileDialog, QLineEdit
    from sudosoc_skin import read_glyphs
    d = QDialog(parent.window())
    d.setWindowTitle("Choose a picture")
    d.resize(640, 560)
    v = QVBoxLayout(d)
    v.setContentsMargins(20, 18, 20, 16)
    v.setSpacing(12)
    find, lst, got = QLineEdit(), QListWidget(), []
    find.setPlaceholderText("Find")
    lst.setViewMode(QListWidget.ViewMode.IconMode)
    lst.setResizeMode(QListWidget.ResizeMode.Adjust)
    lst.setMovement(QListWidget.Movement.Static)
    lst.setIconSize(QSize(34, 34))
    lst.setGridSize(QSize(66, 60))
    for n in read_glyphs():
        it = QListWidgetItem(glyph(n, 34), "")
        it.setData(Qt.ItemDataRole.UserRole, n)
        it.setToolTip(n.replace("-", " "))
        lst.addItem(it)
        if n == now:
            lst.setCurrentItem(it)
    find.textChanged.connect(lambda t: [lst.item(i).setHidden(t.lower() not in lst.item(i).data(Qt.ItemDataRole.UserRole)) for i in range(lst.count())])
    lst.itemClicked.connect(lambda it: (got.append(it.data(Qt.ItemDataRole.UserRole)), d.accept()))

    def file():
        f, _ = QFileDialog.getOpenFileName(d, "Choose a picture", str(Path.home()), "Pictures (*.svg *.png *.jpg *.webp)")
        if f:
            got.append(f)
            d.accept()
    v.addWidget(find)
    v.addWidget(lst, 1)
    h = QHBoxLayout()
    h.addWidget(button("A picture of mine...", file, icon="folder"))
    h.addStretch(1)
    h.addWidget(button("Cancel", d.reject))
    v.addLayout(h)
    return got[0] if d.exec() and got else None


# ------------------------------------------------------- seen before it is done

_wall = {}


def wallpaper(w, h):
    """The picture on the desktop now, cut to this size; kept, because every
    stroke of a slider draws it again."""
    from pathlib import Path
    from PyQt6.QtGui import QImageReader, QPixmap

    import conf
    k = (w, h)
    if k not in _wall:
        f = ""
        try:
            for l in (conf.CONFIG / "plasma-com.sudosoc.desktop-appletsrc").read_text(errors="replace").splitlines():
                if l.startswith("Image="):
                    f = l[6:].strip().removeprefix("file://")
        except OSError:
            pass
        d = Path(f) if f else Path("/usr/share/wallpapers/SUDOSOC-blood-moon")
        if d.is_dir():
            f = str(next(iter(sorted(d.glob("contents/images/*"))), ""))
        r = QImageReader(f)
        r.setScaledSize(r.size().scaled(QSize(w, h), Qt.AspectRatioMode.KeepAspectRatioByExpanding)) if r.size().isValid() else None
        i = r.read()
        _wall[k] = QPixmap.fromImage(i.copy((i.width() - w) // 2, (i.height() - h) // 2, w, h)) if not i.isNull() else QPixmap()
    return _wall[k]


class Sight(QWidget):
    """What it will look like. draw(painter, width, height, state) is the page's."""

    def __init__(self, draw, high=170):
        super().__init__()
        self.draw, self.state = draw, {}
        self.high = high
        self.setMaximumHeight(high)             # smaller where there is no room for it
        self.setMinimumHeight(high // 2)
        self.setAccessibleName("Preview")

    def sizeHint(self):
        return QSize(600, self.high)

    def put(self, state):
        self.state = dict(state)
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        k = self.height() / self.high
        p.scale(k, k)
        w, h = int(self.width() / k), self.high
        shape = pane(w, h, "card")
        p.save()
        p.setClipPath(shape)
        p.fillRect(0, 0, w, h, QColor(PAL["bg"]))
        if self.state:
            self.draw(p, w, h, self.state)
        p.restore()
        p.setPen(QPen(QColor(PAL["rim"] if "rim" in PAL else PAL["border"]), 1.2))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(shape)
        p.end()


class Draft(Page):
    """A page whose changes are tried on a picture first. draft is what is
    chosen, kept what the system has. A page gives read(), write(changed) and
    draw(); the picture stays in sight above the page while it scrolls."""
    high = 170
    beside = ""                                 # a word beside the buttons

    def before(self):
        self.kept, self.draft = {}, {}
        self.sight = self.make_sight()
        self.top = QWidget()
        v = QVBoxLayout(self.top)
        v.setContentsMargins(24, 14, 24, 10)
        v.setSpacing(10)
        v.addLayout(self.around(self.sight))
        h = QHBoxLayout()
        h.setSpacing(10)
        self.note = muted("", 12)
        h.addWidget(self.note, 1)
        self.undo_, self.apply_ = button("Undo", self.reset), button("Apply", self.save, True)
        h.addWidget(self.undo_)
        h.addWidget(self.apply_)
        v.addLayout(h)

    # for the page
    def make_sight(self):
        return Sight(self.draw, self.high)

    def around(self, sight):
        """The row of the picture, and whatever stands beside it."""
        h = QHBoxLayout()
        h.addWidget(sight, 1)
        return h

    def read(self):
        return {}

    def write(self, changed):
        return True

    def draw(self, p, w, h, d):
        pass

    def controls(self, d):
        """Put every control to d."""

    # what the window asks for
    @property
    def dirty(self):
        return self.draft != self.kept

    def shown(self):
        if self.dirty:
            return                              # a draft is not thrown away by looking elsewhere
        s = self.read()
        self.setEnabled(s is not None)
        self.top.setEnabled(s is not None)
        if s is None:
            self.app.say("The desktop did not answer, so there is nothing to change here.", "warn")
            return
        self.kept, self.draft = dict(s), dict(s)
        self.controls(self.draft)
        self.look()

    def try_(self, k, v):
        """One choice, on the picture only."""
        self.draft[k] = v
        self.look()

    def look(self):
        self.sight.put(self.draft)
        n = sum(self.draft.get(k) != self.kept.get(k) for k in self.draft)
        self.apply_.setEnabled(n > 0)
        self.undo_.setEnabled(n > 0)
        self.note.setText(f"{n} {'change' if n == 1 else 'changes'} on the picture, not on the desktop yet" if n else self.beside or "This is how it is now. What you change is shown here first.")

    def save(self):
        ch = {k: v for k, v in self.draft.items() if v != self.kept.get(k)}
        if not ch:
            return
        ok = self.write(ch)
        if ok is None:                          # it is still at work and says so itself
            self.kept = dict(self.draft)
            self.look()
            return
        self.app.say("Applied." if ok else "The desktop did not take it.", "ok" if ok else "warn")
        self.kept = dict(self.draft)
        self.shown()

    def reset(self):
        self.draft = dict(self.kept)
        self.controls(self.draft)
        self.look()
