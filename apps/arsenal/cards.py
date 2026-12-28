"""The grid of programs: one painted view instead of thousands of widgets."""
from pathlib import Path

from PyQt6.QtCore import QAbstractListModel, QEvent, QModelIndex, QPointF, QRect, QRectF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QIcon, QPainter, QPen, QPixmap, QPolygonF
from PyQt6.QtWidgets import QAbstractItemView, QFrame, QListView, QStyle, QStyledItemDelegate

from sudosoc_skin import BODY, PAL, head_font, plate_path

ITEM = Qt.ItemDataRole.UserRole
SRC = {"repo": PAL["deep"], "aur": "#7A5C1E", "blackarch": PAL["accent"], "flathub": "#3F4A3A"}
HIGH, ART = 96, 48
CATEGORY_ICON = {
    "recon": "preferences-desktop-search", "web": "internet-web-browser", "network": "preferences-system-network", "wireless": "network-wireless", "exploit": "tools-report-bug",
    "passwords": "preferences-desktop-cryptography", "forensics": "drive-harddisk", "reverse": "utilities-terminal", "defense": "preferences-security", "hardware": "preferences-devices-cpu",
}
_pix = {}


def art(it, size, ratio=1.0):
    """The picture of an item: its own, the theme's, or that of its kind."""
    key = (it.key, size, ratio)
    if key not in _pix:
        px, n = QPixmap(), int(size * ratio)
        # What is installed shows the icon the menu shows.
        for name in ([it.run.removesuffix(".desktop")] if it.have or not it.icon else []) + [v for v in it.src.values()]:
            if QIcon.hasThemeIcon(name):
                px = QIcon.fromTheme(name).pixmap(QSize(n, n))
                break
        if px.isNull() and it.icon and Path(it.icon).exists():
            px = QPixmap(it.icon)
        if px.isNull():
            px = QIcon.fromTheme("sudosoc-open" if it.app else next((CATEGORY_ICON[k] for k in it.kinds if k in CATEGORY_ICON), "utilities-terminal") if it.tool else "package-new").pixmap(QSize(n, n))
        if not px.isNull():
            px = px.scaled(n, n, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            px.setDevicePixelRatio(ratio)
        _pix[key] = px
    return _pix[key]


class Rows(QAbstractListModel):
    def __init__(self):
        super().__init__()
        self.rows = []

    def rowCount(self, _=QModelIndex()):
        return len(self.rows)

    def data(self, ix, role=Qt.ItemDataRole.DisplayRole):
        if not ix.isValid():
            return None
        it = self.rows[ix.row()]
        return it if role == ITEM else it.name[0] if role in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.AccessibleTextRole) else None

    def put(self, rows):
        self.beginResetModel()
        self.rows = rows
        self.endResetModel()


class Paint(QStyledItemDelegate):
    def __init__(self, view, words, arabic):
        super().__init__(view)
        self.view, self.w, self.ar = view, words, arabic

    def sizeHint(self, *_):
        return self.view.cell

    def button(self, box, it):
        """Where the button of a card is, and what it says."""
        if it.have:
            text = self.w("open") if it.app else ""
        else:
            text = self.w("install") if it.src else ""
        if not text:
            return None, ""
        w, h = 84, 32
        x = box.left() + 14 if self.ar() else box.right() - w - 13
        return QRect(x, box.center().y() - h // 2 + 1, w, h), text

    def paint(self, p, o, ix):
        it, ar = ix.data(ITEM), self.ar()
        box = o.rect.adjusted(0, 0, -10, -10)
        p.save()
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        hot = bool(o.state & QStyle.StateFlag.State_MouseOver)
        cur = bool(o.state & QStyle.StateFlag.State_HasFocus)
        p.translate(box.topLeft())
        f = QColor(PAL["surface2"])
        f.setAlphaF(.95 if hot else .5)
        p.setBrush(f)
        p.setPen(QPen(QColor(PAL["line"] if cur else PAL["muted"] if hot else PAL["border"]), 1))
        p.drawPolygon(plate_path(box.width(), box.height(), 12))
        p.setPen(QPen(QColor(PAL["line"]), 1.6))
        p.drawLine(QPointF(.5, 12), QPointF(12, .5))
        p.drawLine(QPointF(box.width() - 12, box.height() - .5), QPointF(box.width() - .5, box.height() - 12))
        p.translate(-box.topLeft())
        W, x0 = box.width(), box.left()
        flip = (lambda x, w: x0 + W - (x - x0) - w) if ar else (lambda x, w: x)
        px = art(it, ART, self.view.devicePixelRatioF())
        dw, dh = px.width() / px.devicePixelRatio(), px.height() / px.devicePixelRatio()
        p.drawPixmap(QPointF(flip(x0 + 16, ART) + (ART - dw) / 2, box.center().y() - dh / 2), px)
        b, text = self.button(box, it)
        left, room = x0 + 78, W - 78 - (108 if b else 16)
        side = Qt.AlignmentFlag.AlignRight if ar else Qt.AlignmentFlag.AlignLeft
        side |= Qt.AlignmentFlag.AlignAbsolute
        p.setFont(head_font(11.5))
        m = p.fontMetrics()
        p.setPen(QColor(PAL["text"]))
        p.drawText(QRect(int(flip(left, room)), box.top() + 10, room, 22), side | Qt.AlignmentFlag.AlignVCenter, m.elidedText(it.say("name", ar), Qt.TextElideMode.ElideRight, room))
        small = QFont(BODY)
        small.setPixelSize(12)
        p.setFont(small)
        m = p.fontMetrics()
        p.setPen(QColor(PAL["muted"]))
        about = it.say("about", ar) or ", ".join(it.src.values())
        p.drawText(QRect(int(flip(left, room)), box.top() + 32, room, 18), side | Qt.AlignmentFlag.AlignVCenter, m.elidedText(about, Qt.TextElideMode.ElideRight, room))
        # where it comes from
        small.setPixelSize(11)
        small.setWeight(QFont.Weight.DemiBold)
        p.setFont(small)
        m, x = p.fontMetrics(), left
        if it.have:
            t = self.w("is_in")
            w = m.horizontalAdvance(t) + 20
            r = QRectF(flip(x, w), box.top() + 55, w, 19)
            p.setPen(QPen(QColor(PAL["success"]), 1.8))
            tx = r.right() - 12 if ar else r.left() + 1
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPolyline(QPolygonF([QPointF(tx, r.center().y()), QPointF(tx + 4, r.center().y() + 4), QPointF(tx + 11, r.center().y() - 5)]))
            p.drawText(r.adjusted(0 if ar else 16, 0, -16 if ar else 0, 0), side | Qt.AlignmentFlag.AlignVCenter, t)
            x += w + 8
        for s in (s for s in ("repo", "blackarch", "flathub", "aur") if s in it.src):
            t = label(s, self.w)
            w = m.horizontalAdvance(t) + 14
            if x + w > left + room:
                break
            r = QRectF(flip(x, w), box.top() + 55, w, 19)
            p.fillRect(r, QColor(SRC[s]))
            p.setPen(QColor("#FFFFFF"))
            p.drawText(r, Qt.AlignmentFlag.AlignCenter, t)
            x += w + 6
        if b:
            on = self.view.over == (ix.row(), True)
            main = not it.have
            p.translate(b.topLeft())
            p.setBrush(QColor(PAL["accent"] if on else PAL["surface2"]))
            p.setPen(QPen(QColor(PAL["line"] if main or on else PAL["border"]), 1))
            p.drawPolygon(plate_path(b.width(), b.height(), 7))
            p.translate(-b.topLeft())
            p.setPen(QColor("#FFFFFF" if on else PAL["text"] if self.view.isEnabled() else PAL["muted"]))
            small.setPixelSize(13)
            p.setFont(small)
            p.drawText(b, Qt.AlignmentFlag.AlignCenter, text)
        p.restore()


def label(source, words):
    return {"repo": words("repo"), "aur": "AUR", "blackarch": "BlackArch", "flathub": "Flathub"}[source]


class Cards(QListView):
    """Cards in as many columns as fit. With grow it is as tall as its
    content and whatever holds it scrolls."""
    chosen = pyqtSignal(object)
    act = pyqtSignal(object)

    def __init__(self, words, arabic, grow=False, most=0):
        super().__init__()
        self.grow, self.most, self.over, self.all = grow, most, None, []
        self.cell = QSize(360, HIGH + 10)
        self.m = Rows()
        self.setModel(self.m)
        self.d = Paint(self, words, arabic)
        self.setItemDelegate(self.d)
        self.setViewMode(QListView.ViewMode.IconMode)
        self.setResizeMode(QListView.ResizeMode.Adjust)
        self.setMovement(QListView.Movement.Static)
        self.setUniformItemSizes(True)
        self.setLayoutMode(QListView.LayoutMode.Batched)
        self.setBatchSize(400)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.verticalScrollBar().setSingleStep(36)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff if grow else Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        self.setStyleSheet("QListView{background:transparent;}")
        self.setMouseTracking(True)
        self.activated.connect(lambda ix: self.chosen.emit(ix.data(ITEM)))

    def put(self, rows, keep=False):
        at = self.verticalScrollBar().value()
        self.all = rows
        self.over = None
        self.fit()
        if keep:
            self.verticalScrollBar().setValue(at)
        else:
            self.scrollToTop()

    def fit(self):
        w = self.viewport().width() - 2
        cols = max(1, w // 330)
        self.cell = QSize(w // cols, HIGH + 10)
        rows = self.all
        if self.grow and self.most:
            rows = rows[:max(cols, self.most // cols * cols)]
        if rows != self.m.rows:
            self.m.put(rows)
        self.setGridSize(self.cell)
        if not self.grow:
            # A track with nowhere to go is only a grey stripe. The width it
            # takes is kept, or the columns would jump as it comes and goes.
            tall = self.cell.height() * -(-len(rows) // cols) > self.viewport().height()
            self.verticalScrollBar().setStyleSheet("" if tall else "QScrollBar{background:transparent;border:none;} QScrollBar::handle,QScrollBar::groove,QScrollBar::add-page,QScrollBar::sub-page{background:transparent;border:none;} QScrollBar::add-line,QScrollBar::sub-line{width:0;height:0;border:none;background:transparent;}")
        if self.grow:
            self.setFixedHeight(self.cell.height() * -(-len(rows) // cols) + 2)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.fit()

    def wheelEvent(self, e):
        e.ignore() if self.grow else super().wheelEvent(e)

    def _spot(self, e):
        """(row, on its button) under the pointer."""
        ix = self.indexAt(e.position().toPoint())
        if not ix.isValid():
            return None
        b, _ = self.d.button(self.visualRect(ix).adjusted(0, 0, -10, -10), ix.data(ITEM))
        return ix.row(), bool(b and b.contains(e.position().toPoint()))

    def mouseMoveEvent(self, e):
        spot = self._spot(e)
        if spot != self.over:
            self.over = spot
            self.viewport().setCursor(Qt.CursorShape.PointingHandCursor if spot else Qt.CursorShape.ArrowCursor)
            self.viewport().update()
        super().mouseMoveEvent(e)

    def viewportEvent(self, e):
        if e.type() == QEvent.Type.Leave:
            self.over = None
            self.viewport().update()
        return super().viewportEvent(e)

    def mouseReleaseEvent(self, e):
        spot = self._spot(e)
        if spot and e.button() == Qt.MouseButton.LeftButton:
            it = self.m.rows[spot[0]]
            (self.act if spot[1] and self.isEnabled() else self.chosen).emit(it)
        super().mouseReleaseEvent(e)
