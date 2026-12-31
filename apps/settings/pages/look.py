from pathlib import Path

from PyQt6.QtCore import QProcess, QRectF, QSize, Qt
from PyQt6.QtGui import QColor, QPixmap
from PyQt6.QtWidgets import QFileDialog, QMessageBox

import sudosoc_skin as skin
from parts import Page, Tiles, button

WALLS = Path("/usr/share/wallpapers")


class Themes(Page):
    title, icon, about = "Themes", "preferences-desktop-theme", "One choice changes windows, menus, icons, terminal, login and boot together"
    words = "theme colours colors dark light appearance look plasma"

    def build(self):
        self.all, cur = skin.themes(), skin.current()
        self.lists = []
        for dark, title, about in ((True, "By night", ""), (False, "By day", "Each is the other half of one above: the same colours, on paper.")):
            c = self.card(title, about)
            t = c.add(Tiles(QSize(226, 128), self.paint))
            for tid, x in sorted(self.all.items(), key=lambda x: (x[0] not in ("sudosoc", "daylight"), x[1]["name"])):
                if x["dark"] == dark:
                    t.put(tid, x["name"], tid == cur)
            t.itemClicked.connect(lambda _, me=t: self.only(me))
            t.itemDoubleClicked.connect(lambda _: self.use())
            c.row(button("Use this theme", self.use, True))
            self.lists.append(t)
        self.list = next((t for t in self.lists if t.picked()), self.lists[0])

        c = self.card("Plain Plasma", "Puts back Plasma's own look and the panels you had before. Login and boot stay as they are.")
        c.row(button("Go back to plain Plasma", self.off))

    def only(self, me):
        self.list = me
        for t in self.lists:
            if t is not me:
                t.setCurrentItem(None)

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

    def use(self):
        t = self.list.picked()
        if not t:
            return
        name = self.all[t]["name"]
        # The shared files first, then this session, which reads them.
        self.runner.run(["sudosoc-theme", "system", t], f"Drawing the {name} theme. This takes about a minute...", root=True,
                        then=lambda: self.runner.run(["sudosoc-theme", "apply", t], f"Applying {name}...", f"{name} is in use. Programs that were open follow when you open them again."))

    def off(self):
        if QMessageBox.question(self, "Plain Plasma", "Put back Plasma's own look and your previous panels?") == QMessageBox.StandardButton.Yes:
            self.runner.run(["sudosoc-theme", "off"], "Putting Plasma's own look back...", "Plain Plasma is back.")


class Wallpapers(Page):
    title, icon, about = "Wallpapers", "preferences-desktop-wallpaper", "Click a picture to use it"
    words = "wallpaper background picture desktop image"
    SETS = (("With the mark", "crest reactor smoke silk skyline orbit mesh vault cubes hive plates spectrum shell stillness"),
            ("By day", "porcelain morning contour draft"),
            ("Cyber", "threat-map operator hexdump fingerprint radar bastion circuit rain ghost tunnel"),
            ("Neon and colour", "neon-city neon-grid swarm streams girih blueprint"), ("Landscapes", "blood-moon eclipse deep-blue red-line still-water ash"))

    def build(self):
        self.thumbs, self.lists = {}, []
        have = {d.name.removeprefix("SUDOSOC-") for d in WALLS.glob("SUDOSOC-*")} if WALLS.is_dir() else set()
        sets = [(t, [k for k in ks.split() if k in have]) for t, ks in self.SETS]
        rest = sorted(have - {k for _, ks in sets for k in ks})
        for title, keys in sets + [("More", rest)]:
            if not keys:
                continue
            c = self.card(title)
            t = c.add(Tiles(QSize(226, 128), self.paint))
            for k in keys:
                t.put(k, k.replace("-", " ").capitalize())
            t.itemClicked.connect(lambda _, me=t: self.use(me))
            self.lists.append(t)
        c = self.card("Your own picture")
        c.row(button("Choose a picture...", self.own), button("Slideshow and more", lambda: QProcess.startDetached("kcmshell6", ["kcm_wallpaper"])))

    def paint(self, p, w, h, key):
        if key not in self.thumbs:
            f = next(iter(sorted((WALLS / f"SUDOSOC-{key}/contents").glob("screenshot.*"))), None)
            self.thumbs[key] = QPixmap(str(f)).scaled(w, h, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation) if f else QPixmap()
        p.drawPixmap(0, 0, self.thumbs[key])

    def use(self, which):
        for t in self.lists:
            if t is not which:
                t.setCurrentItem(None)
        k = which.picked()
        self.runner.run(["sudosoc-theme", "wallpaper", k], "Changing the wallpaper...", f"{k.replace('-', ' ').capitalize()} is on your desktop.")

    def own(self):
        f, _ = QFileDialog.getOpenFileName(self, "Choose a picture", str(Path.home()), "Pictures (*.png *.jpg *.jpeg *.webp)")
        if f:
            self.runner.run(["plasma-apply-wallpaperimage", f], "Changing the wallpaper...", "Your picture is on the desktop.")
