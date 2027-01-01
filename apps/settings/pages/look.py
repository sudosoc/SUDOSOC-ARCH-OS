from pathlib import Path

from PyQt6.QtCore import QProcess, QRectF, QSize, Qt
from PyQt6.QtGui import QColor, QFont, QImageReader, QPen, QPixmap
from PyQt6.QtWidgets import QFileDialog, QMessageBox

import conf
import sudosoc_skin as skin
from parts import Choices, Draft, Tiles, button
from sudosoc_skin import PAL, glyph, head_font, pane

WALLS = Path("/usr/share/wallpapers")
pictures = {}


def scaled(f, w, h):
    """A picture cut to this size; kept, because it is drawn again and again."""
    k = (str(f), w, h)
    if k not in pictures:
        r = QImageReader(str(f))
        r.setAutoTransform(True)
        if r.size().isValid():
            r.setScaledSize(r.size().scaled(QSize(w, h), Qt.AspectRatioMode.KeepAspectRatioByExpanding))
        i = r.read()
        pictures[k] = QPixmap() if i.isNull() else QPixmap.fromImage(i.copy((i.width() - w) // 2, (i.height() - h) // 2, w, h))
        while len(pictures) > 12:
            pictures.pop(next(iter(pictures)))
    return pictures[k]


def ours(name):
    """The file of one of our pictures."""
    d = WALLS / f"SUDOSOC-{name}"
    return next(iter(sorted((d / "contents/images").glob("*"))), None) if d.is_dir() else Path(name)


def desk(p, w, h, c, pic, window=True):
    """A desktop, small: its picture, the bar, the dock and a window, in the colours c."""
    col = lambda k, a=1.0: (lambda q: (q.setAlphaF(a), q)[1])(QColor(c[k]))
    p.drawPixmap(0, 0, pic) if not pic.isNull() else p.fillRect(0, 0, w, h, col("bg"))

    def plate(x, y, a, b, r, fill, line="border", o=.82):
        p.save()
        p.translate(x, y)
        p.setBrush(col(fill, o))
        p.setPen(QPen(col(line), 1))
        p.drawPath(pane(int(a), int(b), r))
        p.restore()
    plate(5, 5, w - 10, 17, 5, "bg")
    f = QFont(head_font(9.5))
    f.setPixelSize(9)
    p.setFont(f)
    p.setPen(col("text"))
    p.drawText(QRectF(0, 5, w, 17), Qt.AlignmentFlag.AlignCenter, "10:42")
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(col("success"))
    p.drawRect(QRectF(w - 62, 9, 3, 9))
    p.setBrush(col("text"))
    for i in range(3):
        p.drawEllipse(QRectF(w - 46 + i * 12, 11, 5, 5))
    dw = 190
    plate((w - dw) / 2, h - 30, dw, 25, 8, "bg")
    p.setPen(Qt.PenStyle.NoPen)
    for i, k in enumerate(("accent", "link", "surface2", "line", "muted", "warning", "text")):
        p.setBrush(col(k))
        p.drawRoundedRect(QRectF((w - dw) / 2 + 13 + i * 24.5, h - 25, 15, 15), 4, 4)
    if not window:
        return
    W, H = min(w * .46, 330), h - 74
    x, y = w * .07, 33
    plate(x, y, W, H, 8, "bg", "line", .9)
    plate(x + 8, y + 8, W * .26, H - 16, 5, "surface", "border", .9)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(col("sel"))
    p.drawRoundedRect(QRectF(x + 12, y + 14, W * .26 - 8, 11), 3, 3)
    for i in range(4):
        p.setBrush(col("muted", .8))
        p.drawRoundedRect(QRectF(x + 17, y + 32 + i * 12, W * (.17 - .02 * (i % 3)), 3), 1, 1)
    p.setPen(col("text"))
    f.setPixelSize(13)
    p.setFont(f)
    p.drawText(QRectF(x + W * .33, y + 8, W * .6, 18), Qt.AlignmentFlag.AlignVCenter, "Settings")
    p.setPen(Qt.PenStyle.NoPen)
    for i, k in enumerate(("text", "muted", "muted")):
        p.setBrush(col(k))
        p.drawRoundedRect(QRectF(x + W * .33, y + 32 + i * 10, W * (.52 - .09 * i), 3), 1, 1)
    f.setPixelSize(9)
    p.setFont(f)
    for i, (k, t, n) in enumerate((("accent", "#FFFFFF", "Apply"), ("surface2", c["text"], "Undo"))):
        plate(x + W * .33 + i * 58, y + H - 30, 52, 19, 5, k, "line" if not i else "border", 1)
        p.setPen(QColor(t))
        p.drawText(QRectF(x + W * .33 + i * 58, y + H - 30, 52, 19), Qt.AlignmentFlag.AlignCenter, n)
    # a menu, open
    x2 = w * .62
    plate(x2, 40, 128, h - 92, 7, "surface", "border", .92)
    for i, n in enumerate(("Open", "Copy", "Rename", "Share")):
        if 48 + i * 19 > h - 74:
            break
        if i == 1:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(col("sel"))
            p.drawRoundedRect(QRectF(x2 + 4, 46 + i * 19, 120, 17), 4, 4)
        p.setPen(col("seltext" if i == 1 else "text"))
        p.drawText(QRectF(x2 + 14, 46 + i * 19, 100, 17), Qt.AlignmentFlag.AlignVCenter, n)


class Themes(Draft):
    title, icon, about = "Themes", "preferences-desktop-theme", "One choice changes windows, menus, icons, terminal, login and boot together"
    words = "theme colours colors dark light appearance look plasma"
    high = 210

    def build(self):
        self.all = skin.themes()
        self.lists = []
        for dark, title, about in ((True, "By night", ""), (False, "By day", "Each is the other half of one above: the same colours, on paper.")):
            c = self.card(title, about)
            t = c.add(Tiles(QSize(226, 128), self.paint))
            for tid, x in sorted(self.all.items(), key=lambda x: (x[0] not in ("sudosoc", "daylight"), x[1]["name"])):
                if x["dark"] == dark:
                    t.put(tid, x["name"])
            t.itemClicked.connect(lambda _, me=t: self.try_("theme", me.picked()))
            t.itemDoubleClicked.connect(lambda _: self.save())
            self.lists.append(t)
        c = self.card("Plain Plasma", "Puts back Plasma's own look and the panels you had before. Login and boot stay as they are.")
        c.row(button("Go back to plain Plasma", self.off))

    def read(self):
        return {"theme": skin.current() or "sudosoc"}

    def controls(self, d):
        for t in self.lists:
            t.setCurrentItem(next((t.item(i) for i in range(t.count()) if t.item(i).data(Qt.ItemDataRole.UserRole) == d["theme"]), None))

    def look(self):
        self.controls(self.draft)
        super().look()
        if self.dirty:
            self.note.setText(f"{self.all[self.draft['theme']]['name']}: {self.all[self.draft['theme']].get('description', '')}")

    def draw(self, p, w, h, d):
        t = self.all.get(d["theme"])
        if t:
            desk(p, w, h, t["colors"], scaled(ours(t.get("desktop", t.get("wallpaper", "blood-moon"))), w, h))

    def write(self, ch):
        name = self.all[ch["theme"]]["name"]
        self.runner.run(["sudosoc-theme", "set", ch["theme"]], f"Changing to {name}...", f"{name} is in use. Programs that were open follow when you open them again.")

    def paint(self, p, w, h, tid):
        """A small desktop in the theme's own colours."""
        c = {k: QColor(x) for k, x in self.all[tid]["colors"].items()}
        p.fillRect(0, 0, w, h, c["bg"])
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(c["accent"])
        p.drawEllipse(QRectF(w * .56, h * .16, h * .74, h * .74))
        p.fillRect(QRectF(0, h * .74, w, h), c["deep"])
        p.fillRect(QRectF(0, 0, w, 9), c["surface"])
        p.fillRect(QRectF(16, 24, w * .52, h * .52), c["surface"])
        p.fillRect(QRectF(16, 24, w * .52, 11), c["surface2"])
        p.fillRect(QRectF(16 + w * .52 - 13, 27, 8, 5), c["line"])
        p.fillRect(QRectF(22, 42, w * .30, 8), c["deep"])
        p.fillRect(QRectF(22, 42, 2, 8), c["line"])
        for i, k in enumerate(("text", "muted", "border")):
            p.fillRect(QRectF(28, 55 + i * 9, w * (.34 - i * .07), 3), c[k])
        p.fillRect(QRectF(w * .30, h - 17, w * .40, 12), c["surface"])
        for i, k in enumerate(("accent", "deep", "line", "border", "muted")):
            p.fillRect(QRectF(w * .33 + i * 14, h - 14, 8, 7), c[k])

    def off(self):
        if QMessageBox.question(self, "Plain Plasma", "Put back Plasma's own look and your previous panels?") == QMessageBox.StandardButton.Yes:
            self.runner.run(["sudosoc-theme", "off"], "Putting Plasma's own look back...", "Plain Plasma is back.")


class Wallpapers(Draft):
    title, icon, about = "Wallpapers", "preferences-desktop-wallpaper", "The picture on the desktop, on the lock screen, or on both"
    words = "wallpaper background picture desktop image lock screen"
    high = 210
    SETS = (("With the mark", "crest reactor smoke silk skyline orbit mesh vault cubes hive plates spectrum shell stillness"),
            ("By day", "porcelain morning contour draft"),
            ("Cyber", "threat-map operator hexdump fingerprint radar bastion circuit rain ghost tunnel"),
            ("Neon and colour", "neon-city neon-grid swarm streams girih blueprint"), ("Landscapes", "blood-moon eclipse deep-blue red-line still-water ash"))

    def build(self):
        self.thumbs, self.lists = {}, []
        have = {d.name.removeprefix("SUDOSOC-") for d in WALLS.glob("SUDOSOC-*")} if WALLS.is_dir() else set()
        sets = [(t, [k for k in ks.split() if k in have]) for t, ks in self.SETS]
        rest = sorted(have - {k for _, ks in sets for k in ks})
        c = self.card("Where it goes")
        self.on = "both"
        self.place = Choices((("on", "What I choose is for", (("both", "the desktop and the lock screen"), ("desktop", "the desktop"), ("lock", "the lock screen"))),), lambda _k, v: setattr(self, "on", v))
        c.v.addLayout(self.place)
        c.row(button("A picture of my own...", self.own, icon="image"), button("The theme's, on the lock screen", lambda: self.try_("lock", "theme"), icon="undo"), button("Slideshow and more", lambda: QProcess.startDetached("kcmshell6", ["kcm_wallpaper"])))
        for title, keys in sets + [("More", rest)]:
            if not keys:
                continue
            c = self.card(title)
            t = c.add(Tiles(QSize(226, 128), self.paint))
            for k in keys:
                t.put(k, k.replace("-", " ").capitalize())
            t.itemClicked.connect(lambda _, me=t: self.use(me.picked()))
            self.lists.append(t)

    def paint(self, p, w, h, key):
        if key not in self.thumbs:
            f = next(iter(sorted((WALLS / f"SUDOSOC-{key}/contents").glob("screenshot.*"))), None)
            self.thumbs[key] = QPixmap(str(f)).scaled(w, h, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation) if f else QPixmap()
        p.drawPixmap(0, 0, self.thumbs[key])

    def read(self):
        name = lambda f: f.removeprefix("file://").rstrip("/").removeprefix(str(WALLS) + "/SUDOSOC-").split("/contents/")[0]
        at = "theme"
        try:
            at = name((conf.CONFIG / "sudosoc/lock/picture").read_text().strip()) or "theme"
        except OSError:
            pass
        now = ""
        try:
            for l in (conf.CONFIG / "plasma-com.sudosoc.desktop-appletsrc").read_text(errors="replace").splitlines():
                if l.startswith("Image="):
                    now = name(l[6:].strip())
        except OSError:
            pass
        return {"desktop": now or "blood-moon", "lock": at}

    def controls(self, d):
        for t in self.lists:
            t.setCurrentItem(next((t.item(i) for i in range(t.count()) if t.item(i).data(Qt.ItemDataRole.UserRole) in (d["desktop"] if self.on != "lock" else d["lock"],)), None))

    def use(self, k):
        for x in ("desktop", "lock"):
            if self.on in (x, "both"):
                self.draft[x] = k
        self.controls(self.draft)
        self.look()

    def theirs(self):
        """What the theme puts on the lock screen."""
        return skin.themes().get(skin.current(), {}).get("wallpaper", "blood-moon")

    def draw(self, p, w, h, d):
        """Both screens, side by side."""
        gap, W = 12, (w - 12) // 2
        desk(p, W, h, PAL, scaled(ours(d["desktop"]), W, h), False)
        p.fillRect(W, 0, gap, h, QColor(PAL["bg"]))
        p.translate(W + gap, 0)
        p.setClipRect(0, 0, W, h)
        pic = scaled(ours(self.theirs() if d["lock"] == "theme" else d["lock"]), W, h)
        p.drawPixmap(0, 0, pic)
        p.fillRect(0, 0, W, h, QColor(0, 0, 0, 50))
        f = QFont(head_font(9.5))
        for px, y, t in ((44, .10, "10:42"), (13, .36, "Friday, 1 January")):
            f.setPixelSize(px)
            p.setFont(f)
            p.setPen(QColor("#F4F1EA"))
            p.drawText(QRectF(0, h * y, W, px * 1.3), Qt.AlignmentFlag.AlignCenter, t)
        p.setPen(QPen(QColor(255, 255, 255, 70), 1))
        p.setBrush(QColor(20, 22, 26, 150))
        p.drawRoundedRect(QRectF(W / 2 - 75, h * .68, 150, 26), 9, 9)
        glyph("lock", 12, "#F4F1EA").paint(p, int(W / 2 - 66), int(h * .68 + 7), 12, 12)

    def write(self, ch):
        run = []
        if "desktop" in ch and ch.get("lock") == ch["desktop"]:
            run = [(ch["desktop"], "both")]
        else:
            run = [(v, k) for k, v in ch.items()]
        words = "The picture is there." if "lock" not in ch else "The picture is there; the lock screen shows it the next time."
        one = lambda v, k: ["sudosoc-lock", "picture", "theme"] if v == "theme" else ["sudosoc-theme", "wallpaper", v, k]
        then = (lambda *_: self.runner.run(one(*run[1]), "Changing the picture...", words)) if len(run) > 1 else None
        self.runner.run(one(*run[0]), "Changing the picture...", words, then=then)

    def own(self):
        f, _ = QFileDialog.getOpenFileName(self, "Choose a picture", str(Path.home()), "Pictures (*.png *.jpg *.jpeg *.webp)")
        if f:
            self.use(f)
