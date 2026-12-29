"""Everything about the terminal that can be changed, in one column.

Used twice: at the side of the terminal, where each change shows at once, and
as the Terminal page of Settings.
"""
import json
from pathlib import Path

from PyQt6.QtCore import QPointF, QProcess, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFontMetricsF, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import (QCheckBox, QColorDialog, QComboBox, QFileDialog, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QSizePolicy, QSlider,
                             QVBoxLayout, QWidget)

import config
import terminal as identity
from chrome import mono, poly
from sudosoc_skin import PAL, head_font, muted, plate_path


class Choice(QWidget):
    """A few pictures of which one is chosen. Arrow keys work."""
    picked = pyqtSignal(str)

    def __init__(self, items, cols, height, draw, labels=True):
        super().__init__()
        self.items, self.cols, self.h, self.draw, self.labels = items, cols, height, draw, labels
        self.now, self.hot = "", -1
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        rows = -(-len(items) // cols)
        self.setFixedHeight(rows * (height + (20 if labels else 0) + 8) - 8)

    def set(self, k):
        self.now = k
        self.update()

    def box(self, i):
        w = (self.width() - 8 * (self.cols - 1)) / self.cols
        return QRectF(i % self.cols * (w + 8), i // self.cols * (self.h + (20 if self.labels else 0) + 8), w, self.h)

    def under(self, pos):
        return next((i for i in range(len(self.items)) if self.box(i).adjusted(0, 0, 0, 18 if self.labels else 0).contains(pos)), -1)

    def mouseMoveEvent(self, e):
        self.hot = self.under(e.position())
        self.setToolTip(self.items[self.hot][1] if self.hot >= 0 else "")
        self.update()

    def leaveEvent(self, _):
        self.hot = -1
        self.update()

    def mouseReleaseEvent(self, e):
        i = self.under(e.position())
        if i >= 0:
            self.set(self.items[i][0])
            self.picked.emit(self.now)

    def keyPressEvent(self, e):
        K, ks = Qt.Key, [k for k, _ in self.items]
        d = {K.Key_Right: 1, K.Key_Left: -1, K.Key_Down: self.cols, K.Key_Up: -self.cols}.get(e.key())
        if d is None:
            return super().keyPressEvent(e)
        i = max(0, min(len(ks) - 1, (ks.index(self.now) if self.now in ks else 0) + d))
        self.set(ks[i])
        self.picked.emit(self.now)

    def paintEvent(self, _):
        p = QPainter(self)
        for i, (k, name) in enumerate(self.items):
            b = self.box(i)
            p.save()
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.translate(b.topLeft())
            p.save()
            clip = QPainterPath()
            clip.addPolygon(plate_path(b.width(), b.height(), 8))
            p.setClipPath(clip)
            self.draw(p, b.width(), b.height(), k)
            p.restore()
            on = k == self.now
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(PAL["line" if on else "muted" if i == self.hot else "border"]), 2 if on else 1.2))
            p.drawPolygon(plate_path(b.width(), b.height(), 8, 1 if on else .5))
            if self.labels:
                f = self.font()
                f.setPixelSize(11)
                p.setFont(f)
                p.setPen(QColor(PAL["text" if on else "muted"]))
                p.drawText(QRectF(0, b.height() + 2, b.width(), 17), Qt.AlignmentFlag.AlignCenter, QFontMetricsF(f).elidedText(name, Qt.TextElideMode.ElideRight, b.width()))
            p.restore()
        p.end()


class Panel(QWidget):
    changed = pyqtSignal(dict)

    def __init__(self, wide=False):
        super().__init__()
        self.s, self.wide = config.read(), wide
        self.sync = []
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(18)
        parts = [self._colours(), self._text(), self._prompt(), self._window(), self._bar(), self._start()]
        if wide:
            g = QGridLayout()
            g.setHorizontalSpacing(36)
            for i, side in enumerate((parts[:3], parts[3:])):
                c = QVBoxLayout()
                c.setSpacing(18)
                for x in side:
                    c.addWidget(x)
                c.addStretch(1)
                g.addLayout(c, 0, i)
                g.setColumnStretch(i, 1)
            v.addLayout(g)
        else:
            for x in parts:
                v.addWidget(x)
        g = QGridLayout()
        g.setSpacing(8)
        for i, (text, act) in enumerate((("Surprise me", lambda: self.take(config.surprise(self.s))), ("Back to the start", lambda: self.take(dict(config.DEFAULTS))),
                                         ("Save as a file", self.save_as), ("Use a file", self.use_file))):
            b = QPushButton(text)
            b.setAutoDefault(False)
            b.clicked.connect(lambda _=0, a=act: a())
            g.addWidget(b, i // (4 if wide else 2), i % (4 if wide else 2))
        v.addLayout(g)
        self.note = muted("", 12)
        self.note.setWordWrap(True)
        self.note.hide()
        v.addWidget(self.note)
        v.addStretch(1)
        self.show_now()

    # ---- pieces
    def part(self, title):
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(9)
        t = QLabel(title)
        t.setFont(head_font(12))
        t.setContentsMargins(0, 0, 0, 2)
        v.addWidget(t)
        return w, v

    def put(self, **k):
        self.take(dict(self.s, **k))

    def take(self, s):
        self.s = config.clean(s)
        self.show_now()
        self.changed.emit(self.s)

    def show_now(self):
        for f in self.sync:
            f(self.s)

    def refresh(self, s):
        """The file changed somewhere else."""
        self.s = s
        self.show_now()

    def slide(self, v, key, name, unit=""):
        lo, hi = config.LIMITS[key]
        h = QHBoxLayout()
        a, b = QLabel(name), muted("")
        h.addWidget(a, 1)
        h.addWidget(b)
        s = QSlider(Qt.Orientation.Horizontal)
        s.setRange(int(lo), int(hi))
        s.setAccessibleName(name)
        # The wheel scrolls the column; it should not change what it passes over.
        s.wheelEvent = lambda e: e.ignore()
        s.valueChanged.connect(lambda x: self.put(**{key: x}))
        v.addLayout(h)
        v.addWidget(s)

        def show(st):
            s.blockSignals(True)
            s.setValue(int(st[key]))
            s.blockSignals(False)
            b.setText(f"{st[key]:g}{unit}" if st[key] or key not in ("scanlines",) else "off")
        self.sync.append(show)

    def tick(self, v, key, name):
        b = QCheckBox(name)
        b.toggled.connect(lambda on: self.put(**{key: on}))

        def show(st):
            b.blockSignals(True)
            b.setChecked(bool(st[key]))
            b.blockSignals(False)
        self.sync.append(show)
        v.addWidget(b)
        return b

    def choose(self, v, key, items, cols, h, draw, labels=True):
        c = Choice(items, cols, h, draw, labels)
        c.picked.connect(lambda k: self.put(**{key: k}))
        self.sync.append(lambda st: c.set(st[key]))
        v.addWidget(c)
        return c

    # ---- the parts
    def _colours(self):
        import sudosoc_skin as skin
        w, v = self.part("Colours")
        self.all = {**skin.themes(), **config.own()}
        own = config.own()
        items = [("system", "As the system")] + [(k, t["name"]) for k, t in own.items()] + [(k, t["name"]) for k, t in sorted(self.all.items(), key=lambda x: x[1]["name"]) if k not in own]

        def paint(p, W, H, k):
            t = config.palette(dict(self.s, scheme=k, accent=""))
            c = t["colors"]
            p.fillRect(QRectF(0, 0, W, H), QColor(c["bg"]))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(identity.under_white(c["accent"])))
            p.drawPolygon(poly((0, 9), (W * .34, 9), (W * .34 - 4, 19), (0, 19)))
            p.setBrush(QColor(c["deep"]))
            p.drawPolygon(poly((W * .34 + 1, 9), (W * .74, 9), (W * .74 - 4, 19), (W * .34 - 3, 19)))
            for i, a in enumerate(identity.ansi(t)[1:7]):
                p.fillRect(QRectF(8 + i * (W - 16) / 6, H - 13, (W - 16) / 6 - 2, 5), QColor(a))
        self.choose(v, "scheme", items, 6 if self.wide else 4, 40, paint)
        h = QHBoxLayout()
        h.addWidget(QLabel("Accent"), 1)
        dot, code, clear = QPushButton(), QLineEdit(), QPushButton("Clear")
        for b in (dot, clear):
            b.setAutoDefault(False)
        dot.setFixedWidth(38)
        dot.setAccessibleName("Choose an accent colour")
        code.setPlaceholderText("automatic")
        code.setFixedWidth(104)
        for x in (dot, code, clear):
            h.addWidget(x)
        v.addLayout(h)

        def ask():
            c = QColorDialog.getColor(QColor(self.s["accent"] or config.palette(self.s)["colors"]["accent"]), self, "Accent")
            if c.isValid():
                self.put(accent=c.name())
        dot.clicked.connect(lambda: ask())
        code.editingFinished.connect(lambda: code.text().strip().upper().lstrip("#") != self.s["accent"].lstrip("#") and self.put(accent="#" + code.text().strip().lstrip("#")))
        clear.clicked.connect(lambda: self.put(accent=""))

        def show(st):
            c = config.palette(st)["colors"]["accent"]
            dot.setStyleSheet(f"background:{c};border:1px solid {PAL['border']};min-height:22px;")
            code.setText(st["accent"])
            clear.setEnabled(bool(st["accent"]))
        self.sync.append(show)
        return w

    def _text(self):
        w, v = self.part("Text")
        f = QComboBox()
        fonts = config.monospaced()
        f.addItems(fonts)
        f.setAccessibleName("Font")
        f.wheelEvent = lambda e: e.ignore()
        f.textActivated.connect(lambda t: self.put(font=t))

        def show(st):
            if st["font"] not in fonts:
                fonts.append(st["font"])
                f.addItem(st["font"])
            f.setCurrentText(st["font"])
        self.sync.append(show)
        v.addWidget(f)
        self.slide(v, "size", "Size", " pt")
        self.slide(v, "spacing", "Space between lines", " px")
        return w

    def _prompt(self):
        w, v = self.part("Prompt and cursor")

        def paint(p, W, H, k):
            c = config.palette(self.s)["colors"]
            p.fillRect(QRectF(0, 0, W, H), QColor(c["bg"]))
            draw_prompt(p, k, 12, 10, c, ansi=identity.ansi(config.palette(self.s))[5])
        self.choose(v, "prompt", list(identity.PROMPTS.items()), 1, 46, paint, False)

        def cursor(p, W, H, k):
            c = config.palette(self.s)["colors"]
            p.fillRect(QRectF(0, 0, W, H), QColor(c["bg"]))
            f = mono(14)
            p.setFont(f)
            x = W / 2 - 14
            b = QRectF(x + 18, H / 2 - 9, 9, 18)
            p.setPen(QColor(c["text"]))
            p.drawText(QRectF(x, 0, 40, H), Qt.AlignmentFlag.AlignVCenter, "ls")
            p.fillRect(b if k == "block" else QRectF(b.x(), b.y(), 2, 18) if k == "bar" else QRectF(b.x(), b.bottom() - 2, 9, 2), QColor(c["line"]))
        self.choose(v, "cursor", [("block", "Block"), ("bar", "Bar"), ("underline", "Underline")], 3, 38, cursor)
        self.tick(v, "blink", "The cursor blinks")
        return w

    def _window(self):
        w, v = self.part("Window")
        self.slide(v, "margin", "Space around the text", " px")
        self.slide(v, "opacity", "Opacity", "%")
        self.tick(v, "blur", "Blur what is behind")
        self.slide(v, "scanlines", "Scan lines", "%")
        self.tick(v, "errors", "Shade the commands that failed")
        b = QCheckBox("Hide the tabs while there is only one")
        b.toggled.connect(lambda on: self.put(tabs="several" if on else "always"))

        def show(st):
            b.blockSignals(True)
            b.setChecked(st["tabs"] == "several")
            b.blockSignals(False)
        self.sync.append(show)
        v.addWidget(b)
        return w

    def _bar(self):
        w, v = self.part("Status bar")
        self.tick(v, "bar", "Show it")
        g = QGridLayout()
        g.setVerticalSpacing(6)
        for i, (k, name) in enumerate(config.CHIPS.items()):
            b = QCheckBox(name)
            b.toggled.connect(lambda on, k=k: self.put(chips=[x for x in config.CHIPS if (x == k and on) or (x != k and x in self.s["chips"])]))

            def show(st, b=b, k=k):
                b.blockSignals(True)
                b.setChecked(k in st["chips"])
                b.setEnabled(st["bar"])
                b.blockSignals(False)
            self.sync.append(show)
            g.addWidget(b, i // 2, i % 2)
        v.addLayout(g)
        n = muted("The Locked / Lab switch is always there.", 12)
        n.setWordWrap(True)
        v.addWidget(n)
        return w

    def _start(self):
        w, v = self.part("Opening")
        self.tick(v, "greeting", "Show the machine in the first terminal")
        self.tick(v, "restore", "Reopen my tabs where they were")
        b = QPushButton("Edit saved commands")
        b.setAutoDefault(False)
        b.clicked.connect(lambda: (config.snippets(), QProcess.startDetached("xdg-open", [str(config.SNIPPETS)])))
        v.addWidget(b, 0, Qt.AlignmentFlag.AlignLeft)
        return w

    # ---- files
    def say(self, text):
        self.note.setText(text)
        self.note.show()

    def save_as(self):
        f, _ = QFileDialog.getSaveFileName(self, "Save this look", str(Path.home() / "my-terminal.json"), "Terminal look (*.json);;Konsole colours (*.colorscheme)")
        if not f:
            return
        try:
            Path(f).write_text(identity.colorscheme(config.palette(self.s), Path(f).stem) if f.endswith(".colorscheme") else json.dumps(self.s, indent=2) + "\n")
            self.say(f"Saved in {f}")
        except OSError as e:
            self.say(f"It could not be saved: {e.strerror}.")

    def use_file(self):
        f, _ = QFileDialog.getOpenFileName(self, "Use a look", str(Path.home()), "Terminal look (*.json)")
        if not f:
            return
        try:
            d = json.loads(Path(f).read_text())
            if not isinstance(d, dict) or not set(d) & set(config.DEFAULTS):
                raise ValueError
            self.take(d)
            self.say(f"Using {Path(f).name}.")
        except (OSError, ValueError):
            self.say("That file is not a terminal look.")


def draw_prompt(p, style, x, y, c, ansi):
    """The prompt as prompt.sh draws it, small."""
    f = mono(11, True)
    p.setFont(f)
    m = QFontMetricsF(f)
    say = lambda t, col, at: (p.setPen(QColor(col)), p.drawText(QPointF(at, y + 11), t))
    if style in ("slash", "blocks", "angled"):
        first = True
        for text, bg, ink in (("you", identity.under_white(c["accent"]), "#FFFFFF"), ("SUDOSOC", identity.under_white(c["deep"]), "#FFFFFF"), ("~/work", c["surface2"], c["text"]), ("main", c["surface2"], ansi)):
            w = m.horizontalAdvance(text) + 14
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(bg))
            H = 16
            if style == "slash":
                p.drawPolygon(poly((x + 6, y), (x + w + 6, y), (x + w, y + H), (x, y + H)))
            elif style == "angled":
                p.drawPolygon(poly((x, y), (x + w, y), (x + w + 6, y + H / 2), (x + w, y + H), (x, y + H), (x + (0 if first else 6), y + H / 2)))
            else:
                p.drawRect(QRectF(x, y, w, H))
            say(text, ink, x + (10 if style != "blocks" else 7))
            x, first = x + w, False
        p.setPen(QColor(c["line"]))
        p.drawText(QPointF(12, y + 29), "❯")
    elif style == "minimal":
        for t, col in (("you", c["line"]), (" in ", c["muted"]), ("~/work", c["text"]), (" on ", c["muted"]), ("main", ansi)):
            say(t, col, x)
            x += m.horizontalAdvance(t)
        p.setPen(QColor(c["line"]))
        p.drawText(QPointF(12, y + 29), "❯")
    else:
        y += 8
        for t, col in (("[", c["muted"]), ("you", c["line"]), ("@sudosoc ", c["muted"]), ("work", c["text"]), (" main", ansi), ("]", c["muted"]), ("$", c["line"])):
            say(t, col, x)
            x += m.horizontalAdvance(t)
