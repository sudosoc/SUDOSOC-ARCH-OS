from pathlib import Path

from PyQt6.QtCore import QPointF, QRectF, QSize, Qt
from PyQt6.QtGui import QColor, QPen, QPolygonF

import system
from parts import Page, Row, Tiles, button, rule
from sudosoc_skin import PAL, Mark

STYLES = Path("/usr/lib/sudosoc/boot/styles")


class Boot(Page):
    title, icon, about = "Boot and login", "preferences-system-splash", "What you see from power on to the desktop"
    words = "boot splash grub plymouth login sddm startup"
    NAMES = {"eclipse": "Eclipse", "slash": "Slash", "console": "Console"}

    def build(self):
        self.mark = Mark(54).pixmap()
        c = self.card("Boot splash", "Setting it rebuilds the boot image, which takes a minute. If that fails, the old one is put back.")
        self.list = c.add(Tiles(QSize(226, 128), self.paint))
        now = system.read("/usr/share/sudosoc/splash-style", "eclipse")
        for f in sorted(STYLES.glob("*.script"), key=lambda f: f.stem != "eclipse") if STYLES.is_dir() else ():
            if f.stem not in ("common", "end"):
                self.list.put(f.stem, self.NAMES.get(f.stem, f.stem.capitalize()), f.stem == now)
        b = button("Use this splash", self.use, True)
        b.setEnabled(self.list.count() > 0)
        c.row(b)
        c = self.card("Screens on the way in")
        self.rows = {}
        for k, n in (("grub", "Boot menu"), ("splash", "Boot splash"), ("login", "Login screen")):
            if self.rows:
                c.add(rule())
            self.rows[k] = c.add(Row(n))

    def paint(self, p, w, h, key):
        p.fillRect(0, 0, w, h, QColor("#08090B"))
        m = self.mark
        cx, line = w / 2, QColor(PAL["line"])
        if key == "console":
            p.setPen(QPen(QColor(PAL["text"]), 3))
            p.drawPolyline(QPolygonF([QPointF(24, 34), QPointF(34, 42), QPointF(24, 50)]))
            p.fillRect(QRectF(42, 36, 8, 14), line)
        elif not m.isNull():
            s = 46
            if key == "eclipse":
                p.setPen(QPen(QColor(PAL["border"]), 1.4))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawEllipse(QPointF(cx, h * .42), 40, 40)
                p.setPen(QPen(line, 3))
                p.drawArc(QRectF(cx - 40, h * .42 - 40, 80, 80), 90 * 16, -230 * 16)
            p.drawPixmap(QRectF(cx - s / 2, h * .42 - s / 2 - 2, s, s).toRect(), m)
        p.fillRect(QRectF(24 if key == "console" else cx - 34, h - 22, 178 if key == "console" else 68, 2), QColor(PAL["border"]))
        p.fillRect(QRectF(24 if key == "console" else cx - 34, h - 22, 110 if key == "console" else 44, 2), line)

    def use(self):
        k = self.list.picked()
        if k:
            self.runner.run(["splash", k], "Setting it...", "Set. The boot image is built in the background; you will see it at the next start.", root="easy", then=None)

    def shown(self):
        ok = lambda k, good, bad, yes, fix=None: self.rows[k].set("ok" if yes else "warn", good if yes else bad, None if yes else fix, None if yes else self.redo)
        ok("login", "The SUDOSOC login screen is selected.", "Another login theme is selected.", Path("/etc/sddm.conf.d/10-sudosoc.conf").exists())
        ok("splash", "The splash is installed: " + system.read("/usr/share/sudosoc/splash-style", "eclipse").capitalize() + ".", "No splash has been drawn yet.", Path("/usr/share/plymouth/themes/sudosoc/sudosoc.script").exists(), "Draw it")
        g = system.read("/etc/default/grub")
        if not g:
            self.rows["grub"].set("off", "GRUB is not this machine's boot loader, so there is no menu to draw.")
        else:
            ok("grub", "The SUDOSOC boot menu is on.", "The boot menu has no SUDOSOC drawing.", "themes/sudosoc" in g, "Draw it")

    def redo(self):
        import sudosoc_skin as skin
        self.runner.run(["sudosoc-theme", "system", skin.current() or "sudosoc", "--now"], "Drawing the boot and login screens. Do not switch off...", "Done. You will see them at the next start.", root=True)
