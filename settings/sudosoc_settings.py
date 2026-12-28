#!/usr/bin/env python3
"""
SUDOSOC Settings - the one place the system is configured from.

Everything here drives the same command-line tools the system already
has: sudosoc-mode, sudosoc-theme, build-splash, sudosoc-android. The
window is a face on those, not a second implementation of them, so what
you set here and what you set in a terminal cannot disagree.
"""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from PyQt6.QtCore import QRectF, QSize, Qt, QProcess, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap
from PyQt6.QtWidgets import (
    QAbstractItemView, QApplication, QComboBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QListWidget,
    QListWidgetItem, QMessageBox, QPlainTextEdit, QPushButton, QScrollArea,
    QSizePolicy, QStackedWidget, QStyledItemDelegate, QStyle, QToolButton, QVBoxLayout, QWidget,
)

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sudosoc_skin as skin  # noqa: E402
from sudosoc_skin import Card, Header, PAL, head_font, muted, plate_path  # noqa: E402

APP = "SUDOSOC Settings"
BOOT_STYLES = Path("/usr/lib/sudosoc/boot/styles")
WALLS = Path("/usr/share/wallpapers")
ASKPASS = "/usr/lib/sudosoc/sudosoc-askpass"


# --------------------------------------------------------------- helpers

def run_out(cmd, timeout=8):
    """Run something and return its output, or '' if it could not run."""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return (r.stdout or "").strip()
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
        return ""


def have(cmd):
    return shutil.which(cmd) is not None


# ------------------------------------------------------------ small bits

class TileArt(QStyledItemDelegate):
    """Pictures in a grid: a cut plate, a name, and the red edge on the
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
        poly = plate_path(w, h, 12)
        clip = QPainterPath()
        clip.addPolygon(poly)
        p.save()
        p.setClipPath(clip)
        self.draw(p, w, h, ix.data(Qt.ItemDataRole.UserRole))
        p.restore()
        on = bool(o.state & QStyle.StateFlag.State_Selected)
        hot = bool(o.state & QStyle.StateFlag.State_MouseOver)
        p.setPen(QPen(QColor(PAL["line"] if on else PAL["muted"] if hot else PAL["border"]), 2.4 if on else 1.2))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPolygon(poly)
        p.setPen(QColor(PAL["text"] if on or hot else PAL["muted"]))
        p.setFont(head_font(10.5))
        p.drawText(QRectF(2, h + 6, w, 24), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, ix.data())
        p.restore()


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
        if on:
            self.setCurrentItem(it)

    def picked(self):
        it = self.currentItem()
        return it.data(Qt.ItemDataRole.UserRole) if it else None

    def resizeEvent(self, e):
        super().resizeEvent(e)
        s = self.art.sizeHint()
        cols = max(1, (self.viewport().width() - 1) // s.width())
        self.setFixedHeight(s.height() * -(-self.count() // cols) + 6)


def table(rows):
    """Label and value in two columns. Padding with spaces does not work
    here: rich text folds a run of them into one."""
    return "<table cellpadding='3'>" + "".join(
        f"<tr><td style='color:{PAL['muted']}; padding-right:26px'>{k}</td><td>{v or '-'}</td></tr>" for k, v in rows) + "</table>" if rows else ""


class Runner(QWidget):
    """Runs a command and streams it into a log pane. Privileged commands
    go through sudo -A so the password is asked for graphically and never
    passes through this process."""

    finished = pyqtSignal(int)

    def __init__(self, log):
        super().__init__()
        self.log = log
        self.proc = None

    def busy(self):
        return self.proc is not None and \
            self.proc.state() != QProcess.ProcessState.NotRunning

    def run(self, args, privileged=False):
        if self.busy():
            self.log.appendPlainText("Still busy - wait for the last one.")
            return
        if privileged:
            if Path(ASKPASS).exists():
                env = os.environ.copy()
                env["SUDO_ASKPASS"] = ASKPASS
                args = ["sudo", "-A"] + args
            else:
                args = ["pkexec"] + args if have("pkexec") else ["sudo"] + args
        self.log.appendPlainText("$ " + " ".join(args))
        self.proc = QProcess(self)
        if privileged and Path(ASKPASS).exists():
            pe = self.proc.processEnvironment()
            pe.insert("SUDO_ASKPASS", ASKPASS)
            self.proc.setProcessEnvironment(pe)
        self.proc.setProcessChannelMode(
            QProcess.ProcessChannelMode.MergedChannels)
        self.proc.readyReadStandardOutput.connect(self._read)
        self.proc.finished.connect(self._done)
        self.proc.start(args[0], args[1:])

    def _read(self):
        data = bytes(self.proc.readAllStandardOutput()).decode(errors="replace")
        for line in data.splitlines():
            self.log.appendPlainText("  " + line)

    def _done(self, code, _status):
        self.log.appendPlainText(
            "  done." if code == 0 else f"  failed ({code}).")
        self.log.appendPlainText("")
        self.finished.emit(code)


# ------------------------------------------------------------------ pages

class AppearancePage(QWidget):
    def __init__(self, runner):
        super().__init__()
        self.runner = runner
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(16)
        self.all, cur = skin.themes(), skin.current()

        c = Card("Theme", "Changes everything at once: windows, menus, icons, terminal, login and boot.")
        self.list = c.add(Tiles(QSize(196, 112), self.paint_theme))
        for tid, t in sorted(self.all.items(), key=lambda x: (x[0] != "sudosoc", x[0])):
            self.list.put(tid, t["name"], tid == cur)
        a = QPushButton("Apply theme")
        a.setDefault(True)
        a.clicked.connect(self.apply_theme)
        b = QPushButton("Back to plain Plasma")
        b.clicked.connect(self.off)
        c.row(a, b)
        v.addWidget(c)

        self.thumbs = {}
        c = Card("Wallpaper")
        self.walls = c.add(Tiles(QSize(196, 112), self.paint_wall))
        for d in sorted(WALLS.glob("SUDOSOC-*")) if WALLS.is_dir() else ():
            key = d.name.removeprefix("SUDOSOC-")
            self.walls.put(key, key.replace("-", " ").capitalize())
        self.walls.itemClicked.connect(lambda _: self.runner.run(["sudosoc-theme", "wallpaper", self.walls.picked()]))
        v.addWidget(c)

        c = Card("Boot splash", "What you see before the login screen. Setting it rebuilds the initramfs, which takes a minute.")
        self.splash = QComboBox()
        self.splash.setMinimumWidth(320)
        words = {"eclipse": "Eclipse - a ring closes around the mark", "slash": "Slash - the red stroke is drawn as it loads",
                 "console": "Console - a thin line and a cursor"}
        for f in sorted(BOOT_STYLES.glob("*.script")) if BOOT_STYLES.is_dir() else ():
            if f.stem not in ("common", "end"):
                self.splash.addItem(words.get(f.stem, f.stem), f.stem)
        now = Path("/usr/share/sudosoc/splash-style")
        self.splash.setCurrentIndex(max(0, self.splash.findData(now.read_text().strip() if now.exists() else "eclipse")))
        b = QPushButton("Set boot splash")
        b.setEnabled(self.splash.count() > 0)
        b.clicked.connect(lambda: self.runner.run(["build-splash", self.splash.currentData()], privileged=True))
        c.row(self.splash, b)
        v.addWidget(c)
        v.addStretch(1)

    def paint_theme(self, p, w, h, tid):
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

    def paint_wall(self, p, w, h, key):
        if key not in self.thumbs:
            f = next(iter(sorted((WALLS / f"SUDOSOC-{key}/contents").glob("screenshot.*"))), None)
            self.thumbs[key] = QPixmap(str(f)).scaled(w, h, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                                                      Qt.TransformationMode.SmoothTransformation) if f else QPixmap()
        p.drawPixmap(0, 0, self.thumbs[key])

    def apply_theme(self):
        t = self.list.picked()
        if not t:
            return
        # The shared files first, then this session, which reads them.
        def then(code):
            self.runner.finished.disconnect(then)
            if code == 0:
                self.runner.run(["sudosoc-theme", "apply", t])
        self.runner.finished.connect(then)
        self.runner.run(["sudosoc-theme", "system", t], privileged=True)

    def off(self):
        if QMessageBox.question(self, "Back to plain Plasma", "Put back Plasma's own look and your previous panels?\n"
                                "Login and boot screens stay as they are.") == QMessageBox.StandardButton.Yes:
            self.runner.run(["sudosoc-theme", "off"])


class DevicePage(QWidget):
    """The rest of the system. Plasma already has a panel for each of
    these, so this is a way in to them, not a second copy."""
    MODULES = [("Display", "kcm_kscreen", "video-display"), ("Sound", "kcm_pulseaudio", "audio-volume-high"),
               ("Network", "kcm_networkmanagement", "network-wireless-100"), ("Bluetooth", "kcm_bluetooth", "network-bluetooth"),
               ("Power", "kcm_powerdevilprofilesconfig", "battery-100"), ("Keyboard", "kcm_keyboard", "input-keyboard"),
               ("Mouse", "kcm_mouse", "input-mouse"), ("Touchpad", "kcm_touchpad", "input-touchpad"),
               ("Shortcuts", "kcm_keys", "configure-shortcuts"), ("Notifications", "kcm_notifications", "notifications"),
               ("Screen locking", "kcm_screenlocker", "system-lock-screen"), ("Language", "kcm_regionandlang", "preferences-desktop-locale"),
               ("Date and time", "kcm_clock", "clock"), ("Users", "kcm_users", "system-users"),
               ("Default apps", "kcm_componentchooser", "preferences-desktop-default-applications"), ("Startup", "kcm_autostart", "media-playback-start"),
               ("Printers", "kcm_printer_manager", "printer"), ("Window effects", "kcm_kwin_effects", "preferences-desktop-effects"),
               ("Fonts", "kcm_fonts", "preferences-desktop-font"), ("System sounds", "kcm_soundtheme", "preferences-desktop-notification-bell")]

    def __init__(self, runner):
        super().__init__()
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        c = Card("Devices and behaviour", "Each opens its own panel.")
        g = QGridLayout()
        g.setSpacing(8)
        for i, (name, kcm, icon) in enumerate(self.MODULES):
            b = QToolButton()
            b.setText(name)
            b.setIcon(QIcon.fromTheme(icon))
            b.setIconSize(QSize(28, 28))
            b.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            b.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            b.setFixedHeight(84)
            b.clicked.connect(lambda _, k=kcm: self.open(k))
            g.addWidget(b, i // 5, i % 5)
        c.v.addLayout(g)
        full = QPushButton("All system settings")
        full.clicked.connect(lambda: self.open(None))
        c.row(full)
        v.addWidget(c)
        v.addStretch(1)
        self.runner = runner

    def open(self, kcm):
        for prog in ("systemsettings", "kcmshell6"):
            if have(prog):
                QProcess.startDetached(prog, [kcm] if kcm else [])
                return
        self.runner.log.appendPlainText("System Settings is not installed.")


class SecurityPage(QWidget):
    def __init__(self, runner):
        super().__init__()
        self.runner = runner
        v = QVBoxLayout(self)
        v.setSpacing(14)

        c = Card("Mode",
                 "locked is the daily driver. lab opens inbound traffic from "
                 "private networks and stops profiles blocking your tools.")
        self.state = QLabel("...")
        self.state.setFont(head_font(20))
        c.add(self.state)
        lab = QPushButton("Switch to lab")
        lab.clicked.connect(lambda: self.set_mode("lab"))
        lock = QPushButton("Switch to locked")
        lock.setDefault(True)
        lock.clicked.connect(lambda: self.set_mode("locked"))
        c.row(lock, lab)
        v.addWidget(c)

        d = Card("What is running now")
        self.detail = QLabel("...")
        self.detail.setStyleSheet(f"font-family:'{skin.MONO}';")
        self.detail.setTextFormat(Qt.TextFormat.RichText)
        d.add(self.detail)
        r = QPushButton("Refresh")
        r.clicked.connect(self.refresh)
        d.row(r)
        v.addWidget(d)
        v.addStretch(1)

        self.runner.finished.connect(lambda _: QTimer.singleShot(500, self.refresh))
        self.refresh()

    def set_mode(self, mode):
        self.runner.run(["sudosoc-mode", mode], privileged=True)

    # What each key is called on screen. Anything sudosoc-mode reports
    # that is not listed is simply not shown, so adding a key there does
    # not require a change here to avoid breaking this page.
    LABELS = [
        ("firewall", "firewall"), ("lab_sources", "lab zone"),
        ("apparmor", "apparmor"), ("apparmor_enforced", "enforcing"),
        ("apparmor_complaining", "complaining"),
        ("auditd", "auditd"), ("audit_rules", "audit rules"),
        ("ptrace_scope", "ptrace"), ("ip_forward", "forwarding"),
        ("sshd", "sshd"),
    ]

    def refresh(self):
        if not have("sudosoc-mode"):
            self.state.setText("sudosoc-mode is not installed")
            self.detail.setText("")
            return
        # key=value rather than the printed table: the table pads labels to
        # a column, so a label one character longer leaves a single space
        # and a whitespace split quietly loses the row.
        out = run_out(["sudosoc-mode", "--porcelain"])
        kv = {}
        for line in out.splitlines():
            if "=" in line:
                k, v = line.split("=", 1)
                kv[k.strip()] = v.strip()
        mode = kv.get("mode", "unknown")
        rows = [(label, kv[key]) for key, label in self.LABELS
                if kv.get(key)]
        if not kv.get("privileged", "1") == "1":
            rows.append(("note", "some values need root"))
        colour = PAL["success"] if mode == "locked" else PAL["warning"]
        self.state.setText(
            f"<span style='color:{colour}'><b>{mode}</b></span>")
        self.detail.setText(table(rows) or "Nothing to report.")


class LayersPage(QWidget):
    def __init__(self, runner):
        super().__init__()
        self.runner = runner
        v = QVBoxLayout(self)
        v.setSpacing(14)

        a = Card("Android",
                 "Waydroid runs Android in a container on this kernel.")
        self.android_state = QLabel("...")
        a.add(self.android_state)
        start = QPushButton("Start")
        start.clicked.connect(lambda: self.runner.run(["sudosoc-android", "start"]))
        stop = QPushButton("Stop")
        stop.clicked.connect(lambda: self.runner.run(["sudosoc-android", "stop"]))
        apps = QPushButton("App list")
        apps.clicked.connect(lambda: self.runner.run(["sudosoc-android", "apps"]))
        a.row(start, stop, apps)
        v.addWidget(a)

        w = Card("Windows",
                 "Wine runs Windows programs directly. Double-clicking an "
                 ".exe goes through sudosoc-run-exe.")
        self.wine_state = QLabel("...")
        w.add(self.wine_state)
        cfg = QPushButton("Wine configuration")
        cfg.clicked.connect(lambda: self.runner.run(["winecfg"]))
        tricks = QPushButton("winetricks")
        tricks.clicked.connect(lambda: self.runner.run(["winetricks"]))
        w.row(cfg, tricks)
        v.addWidget(w)
        v.addStretch(1)
        self.refresh()

    def refresh(self):
        if have("waydroid"):
            st = run_out(["waydroid", "status"])
            running = "RUNNING" in st.upper()
            c = PAL["success"] if running else PAL["muted"]
            self.android_state.setText(
                f"<span style='color:{c}'>"
                f"{'session running' if running else 'not running'}</span>")
        else:
            self.android_state.setText(
                f"<span style='color:{PAL['muted']}'>Waydroid is not "
                f"installed</span>")

        if have("wine"):
            ver = run_out(["wine", "--version"]) or "installed"
            self.wine_state.setText(
                f"<span style='color:{PAL['success']}'>{ver}</span>")
        else:
            self.wine_state.setText(
                f"<span style='color:{PAL['muted']}'>Wine is not "
                f"installed</span>")


class SystemPage(QWidget):
    def __init__(self, runner):
        super().__init__()
        self.runner = runner
        v = QVBoxLayout(self)
        v.setSpacing(14)

        u = Card("Updates")
        self.pending = QLabel("...")
        u.add(self.pending)
        chk = QPushButton("Check")
        chk.clicked.connect(self.check_updates)
        upd = QPushButton("Update everything")
        upd.setDefault(True)
        upd.clicked.connect(self.do_update)
        u.row(chk, upd)
        v.addWidget(u)

        m = Card("Maintenance")
        mir = QPushButton("Re-rank mirrors")
        mir.clicked.connect(lambda: self.runner.run(
            ["reflector", "--latest", "40", "--sort", "rate", "--number", "20",
             "--protocol", "https", "--save", "/etc/pacman.d/mirrorlist"],
            privileged=True))
        doc = QPushButton("Run diagnostics")
        doc.clicked.connect(lambda: self.runner.run(["sudosoc-doctor"]))
        orphan = QPushButton("Remove orphan packages")
        orphan.clicked.connect(self.remove_orphans)
        m.row(mir, doc, orphan)
        v.addWidget(m)

        i = Card("This system")
        self.info = QLabel("...")
        self.info.setStyleSheet(f"font-family:'{skin.MONO}';")
        self.info.setTextFormat(Qt.TextFormat.RichText)
        i.add(self.info)
        v.addWidget(i)
        v.addStretch(1)

        self.refresh_info()
        self.check_updates()

    def check_updates(self):
        if not have("checkupdates") and not have("pacman"):
            self.pending.setText("pacman is not available")
            return
        out = run_out(["checkupdates"], timeout=25) if have("checkupdates") else ""
        n = len([l for l in out.splitlines() if l.strip()])
        if out:
            self.pending.setText(
                f"<span style='color:{PAL['warning']}'>{n} packages have "
                f"updates</span>")
        else:
            self.pending.setText(
                f"<span style='color:{PAL['success']}'>up to date</span>"
                if have("checkupdates")
                else "install pacman-contrib for an update count")

    def do_update(self):
        self.runner.run(["pacman", "-Syu", "--noconfirm"], privileged=True)

    def remove_orphans(self):
        orphans = run_out(["pacman", "-Qtdq"])
        names = [o for o in orphans.split() if o]
        if not names:
            self.runner.log.appendPlainText("No orphan packages.\n")
            return
        # Removing packages is not something to do because a button was
        # nearby, so the list is shown and agreed to first.
        ok = QMessageBox.question(
            self, "Remove orphans",
            f"{len(names)} packages are not required by anything:\n\n"
            + ", ".join(names[:40]) + ("..." if len(names) > 40 else "")
            + "\n\nRemove them?")
        if ok == QMessageBox.StandardButton.Yes:
            self.runner.run(["pacman", "-Rns", "--noconfirm"] + names,
                            privileged=True)

    def refresh_info(self):
        rows = [
            ("kernel", run_out(["uname", "-r"])),
            ("desktop", os.environ.get("XDG_CURRENT_DESKTOP", "-")),
            ("session", os.environ.get("XDG_SESSION_TYPE", "-")),
            ("theme", skin.current() or "-"),
            ("packages", run_out(["bash", "-c", "pacman -Qq | wc -l"])),
        ]
        self.info.setText(table(rows))


# ------------------------------------------------------------------ shell

class Settings(QWidget):
    PAGES = (("Appearance", "preferences-desktop-theme", AppearancePage), ("Security", "security-high", SecurityPage),
             ("Windows and Android", "applications-all", LayersPage), ("Devices", "computer", DevicePage), ("System", "configure", SystemPage))

    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP)
        self.setWindowIcon(QIcon.fromTheme("sudosoc-settings"))
        self.resize(1080, 780)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        head = Header("Settings", "Look, security, layers and upkeep")
        head.h.addStretch(1)
        root.addWidget(head)

        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setFixedHeight(96)
        self.log.setFrameShape(QFrame.Shape.NoFrame)
        self.log.setStyleSheet(skin.LOG_STYLE)
        self.log.setPlaceholderText("What each button runs is shown here.")
        self.runner = Runner(self.log)

        self.nav = QListWidget()
        self.nav.setFixedWidth(216)
        self.nav.setFrameShape(QFrame.Shape.NoFrame)
        self.nav.setIconSize(QSize(20, 20))
        self.nav.setSpacing(1)
        self.nav.setFont(head_font(11))
        self.stack = QStackedWidget()
        for name, icon, page in self.PAGES:
            it = QListWidgetItem(QIcon.fromTheme(icon), name)
            it.setSizeHint(QSize(0, 42))
            self.nav.addItem(it)
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.Shape.NoFrame)
            holder = QWidget()
            hv = QVBoxLayout(holder)
            hv.setContentsMargins(22, 20, 22, 20)
            hv.addWidget(page(self.runner))
            scroll.setWidget(holder)
            self.stack.addWidget(scroll)
        self.nav.currentRowChanged.connect(self.stack.setCurrentIndex)
        self.nav.setCurrentRow(0)
        body = QHBoxLayout()
        body.setSpacing(0)
        body.addWidget(self.nav)
        body.addWidget(self.stack, 1)
        root.addLayout(body, 1)
        root.addWidget(self.log)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP)
    app.setDesktopFileName("sudosoc-settings")
    skin.dress(app)
    w = Settings()
    w.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
