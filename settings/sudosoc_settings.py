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

from PyQt6.QtCore import Qt, QProcess, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QPainter
from PyQt6.QtWidgets import (
    QApplication, QComboBox, QFrame, QHBoxLayout, QLabel, QListWidget,
    QListWidgetItem, QMessageBox, QPlainTextEdit, QPushButton, QScrollArea,
    QSizePolicy, QStackedWidget, QVBoxLayout, QWidget,
)

APP = "SUDOSOC Settings"
STATE = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state")) / "sudosoc"
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "sudosoc"
THEME_DIRS = [Path("/usr/share/sudosoc/themes"),
              Path.home() / ".local/share/sudosoc/themes"]
SPLASH_DIR = Path("/usr/share/sudosoc/splash/styles")
ASKPASS = "/usr/lib/sudosoc/sudosoc-askpass"

# Fallback palette for the window itself before a theme is read.
PAL = {"bg": "#0A0A0A", "surface": "#141414", "surface2": "#1C1C1C",
       "border": "#2A2A2A", "text": "#E8E6E3", "muted": "#8A8A8A",
       "accent": "#C21F2E", "success": "#6A9955", "warning": "#BF922A",
       "error": "#C21F2E"}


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


def load_themes():
    found = {}
    for d in THEME_DIRS:
        if not d.is_dir():
            continue
        for f in sorted(d.glob("*.json")):
            try:
                t = json.loads(f.read_text())
            except (json.JSONDecodeError, OSError):
                continue
            if "id" in t and "colors" in t:
                found[t["id"]] = t
    return found


def current_theme():
    f = STATE / "theme"
    return f.read_text().strip() if f.exists() else ""


def read_pal():
    """Dress the window in whatever theme is selected."""
    themes = load_themes()
    t = themes.get(current_theme())
    if t:
        PAL.update({k: v for k, v in t["colors"].items() if k in PAL})
    return PAL


# ------------------------------------------------------------ small bits

class Card(QFrame):
    def __init__(self, title="", subtitle=""):
        super().__init__()
        self.setObjectName("card")
        self.v = QVBoxLayout(self)
        self.v.setContentsMargins(18, 16, 18, 16)
        self.v.setSpacing(10)
        if title:
            t = QLabel(title)
            t.setObjectName("cardTitle")
            self.v.addWidget(t)
        if subtitle:
            s = QLabel(subtitle)
            s.setObjectName("muted")
            s.setWordWrap(True)
            self.v.addWidget(s)

    def add(self, w):
        self.v.addWidget(w)
        return w

    def row(self, *widgets):
        h = QHBoxLayout()
        h.setSpacing(8)
        for w in widgets:
            h.addWidget(w)
        h.addStretch(1)
        self.v.addLayout(h)
        return h


class Swatches(QWidget):
    """A theme's palette as a strip, so a name is not the only thing to
    choose from."""

    def __init__(self, colors, h=26):
        super().__init__()
        self.colors = colors
        self.setFixedHeight(h)
        self.setSizePolicy(QSizePolicy.Policy.Expanding,
                           QSizePolicy.Policy.Fixed)

    def paintEvent(self, _):
        keys = ["bg", "surface", "border", "muted", "text", "accent",
                "accent2", "success", "warning", "error"]
        keys = [k for k in keys if k in self.colors]
        if not keys:
            return
        p = QPainter(self)
        w = self.width() / len(keys)
        for i, k in enumerate(keys):
            p.fillRect(int(i * w), 0, int(w) + 1, self.height(),
                       QColor(self.colors[k]))
        p.end()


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
        v.setSpacing(14)

        themes = load_themes()
        cur = current_theme()

        c = Card("Theme",
                 "One palette drives the desktop, the terminal, the login "
                 "screen and the boot splash together.")
        self.list = QListWidget()
        self.list.setObjectName("themeList")
        self.list.setSpacing(2)
        # Tall enough to compare several palettes at once: a list showing
        # one and a half of nine makes choosing a theme a scrolling chore.
        self.list.setMinimumHeight(360)
        for tid in sorted(themes):
            t = themes[tid]
            item = QListWidgetItem()
            item.setData(Qt.ItemDataRole.UserRole, tid)
            w = QWidget()
            # The row widget sits on top of the item, so without this it
            # paints over the selection highlight and there is no way to
            # see which theme is in use.
            w.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
            w.setStyleSheet("background: transparent;")
            row = QVBoxLayout(w)
            row.setContentsMargins(10, 8, 10, 8)
            row.setSpacing(4)
            head = QLabel(
                f"<b>{t['name']}</b>  <span style='color:{PAL['muted']}'>"
                f"{'dark' if t.get('dark', True) else 'light'}</span>")
            row.addWidget(head)
            d = QLabel(t.get("description", ""))
            d.setObjectName("muted")
            d.setWordWrap(True)
            row.addWidget(d)
            row.addWidget(Swatches(t["colors"]))
            item.setSizeHint(w.sizeHint())
            self.list.addItem(item)
            self.list.setItemWidget(item, w)
            if tid == cur:
                self.list.setCurrentItem(item)
        c.add(self.list)

        apply_btn = QPushButton("Apply to this session")
        apply_btn.setObjectName("primary")
        apply_btn.clicked.connect(self.apply_theme)
        sys_btn = QPushButton("Also apply to login and boot screens")
        sys_btn.clicked.connect(self.apply_system)
        c.row(apply_btn, sys_btn)
        v.addWidget(c)

        s = Card("Boot splash",
                 "Changing this rebuilds the initramfs, which takes a minute.")
        self.splash = QComboBox()
        styles = sorted(p.stem for p in SPLASH_DIR.glob("*.script")) \
            if SPLASH_DIR.is_dir() else []
        self.splash.addItems(styles or ["(none installed)"])
        picked = Path("/usr/share/sudosoc/splash-style")
        if picked.exists():
            i = self.splash.findText(picked.read_text().strip())
            if i >= 0:
                self.splash.setCurrentIndex(i)
        s.add(self.splash)
        b = QPushButton("Set boot splash")
        b.clicked.connect(self.apply_splash)
        b.setEnabled(bool(styles))
        s.row(b)
        v.addWidget(s)
        v.addStretch(1)

    def picked_theme(self):
        it = self.list.currentItem()
        return it.data(Qt.ItemDataRole.UserRole) if it else None

    def apply_theme(self):
        t = self.picked_theme()
        if t:
            self.runner.run(["sudosoc-theme", "apply", t])

    def apply_system(self):
        t = self.picked_theme()
        if t:
            self.runner.run(["sudosoc-theme", "system", t], privileged=True)

    def apply_splash(self):
        style = self.splash.currentText()
        if style.startswith("("):
            return
        self.runner.run(["build-splash", style], privileged=True)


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
        self.state.setObjectName("big")
        c.add(self.state)
        lab = QPushButton("Switch to lab")
        lab.clicked.connect(lambda: self.set_mode("lab"))
        lock = QPushButton("Switch to locked")
        lock.setObjectName("primary")
        lock.clicked.connect(lambda: self.set_mode("locked"))
        c.row(lock, lab)
        v.addWidget(c)

        d = Card("What is running now")
        self.detail = QLabel("...")
        self.detail.setObjectName("mono")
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
        self.detail.setText("<br>".join(
            f"<span style='color:{PAL['muted']}'>{k:<12}</span> {val}"
            for k, val in rows) or "(nothing to report)")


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
        upd.setObjectName("primary")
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
        self.info.setObjectName("mono")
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
            ("theme", current_theme() or "-"),
            ("packages", run_out(["bash", "-c", "pacman -Qq | wc -l"])),
        ]
        self.info.setText("<br>".join(
            f"<span style='color:{PAL['muted']}'>{k:<10}</span> {v or '-'}"
            for k, v in rows))


# ------------------------------------------------------------------ shell

class Settings(QWidget):
    def __init__(self):
        super().__init__()
        read_pal()
        self.setWindowTitle(APP)
        self.resize(1000, 720)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        head = QWidget()
        head.setObjectName("header")
        h = QHBoxLayout(head)
        h.setContentsMargins(20, 14, 20, 14)
        title = QLabel("SUDOSOC")
        title.setObjectName("brand")
        sub = QLabel("Settings")
        sub.setObjectName("muted")
        h.addWidget(title)
        h.addWidget(sub)
        h.addStretch(1)
        root.addWidget(head)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)

        self.nav = QListWidget()
        self.nav.setObjectName("nav")
        self.nav.setFixedWidth(190)
        self.stack = QStackedWidget()

        self.log = QPlainTextEdit()
        self.log.setObjectName("log")
        self.log.setReadOnly(True)
        self.log.setFixedHeight(112)
        self.log.setPlainText("SUDOSOC Settings ready.")
        self.runner = Runner(self.log)

        for name, page in (("Appearance", AppearancePage(self.runner)),
                           ("Security",   SecurityPage(self.runner)),
                           ("Layers",     LayersPage(self.runner)),
                           ("System",     SystemPage(self.runner))):
            self.nav.addItem(QListWidgetItem(name))
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.Shape.NoFrame)
            holder = QWidget()
            hv = QVBoxLayout(holder)
            hv.setContentsMargins(20, 18, 20, 18)
            hv.addWidget(page)
            scroll.setWidget(holder)
            self.stack.addWidget(scroll)

        self.nav.currentRowChanged.connect(self.stack.setCurrentIndex)
        self.nav.setCurrentRow(0)

        body.addWidget(self.nav)
        body.addWidget(self.stack, 1)
        root.addLayout(body, 1)
        root.addWidget(self.log)

        self.setStyleSheet(self.qss())

    def qss(self):
        p = PAL
        return f"""
        QWidget {{ background: {p['bg']}; color: {p['text']};
                   font-size: 13px; }}
        /* Labels inherit the QWidget background otherwise, which paints a
           lighter band across every card they sit on. */
        QLabel {{ background: transparent; }}
        #header {{ background: {p['surface']};
                   border-bottom: 1px solid {p['border']}; }}
        #brand  {{ font-size: 18px; font-weight: 700;
                   letter-spacing: 3px; color: {p['accent']}; }}
        #muted  {{ color: {p['muted']}; }}
        #big    {{ font-size: 22px; }}
        #mono   {{ font-family: monospace; }}
        #nav    {{ background: {p['surface']}; border: none;
                   border-right: 1px solid {p['border']}; outline: none; }}
        #nav::item {{ padding: 12px 18px; }}
        #nav::item:selected {{ background: {p['bg']};
                               border-left: 3px solid {p['accent']};
                               color: {p['text']}; }}
        #card   {{ background: {p['surface']};
                   border: 1px solid {p['border']}; border-radius: 10px; }}
        #cardTitle {{ font-size: 15px; font-weight: 600; }}
        #themeList {{ background: {p['bg']};
                      border: 1px solid {p['border']}; border-radius: 8px;
                      outline: none; }}
        #themeList::item {{ border-bottom: 1px solid {p['border']}; }}
        #themeList::item:selected {{ background: {p['surface2']};
                                     border-left: 4px solid {p['accent']}; }}
        #themeList::item:hover {{ background: {p['surface']}; }}
        #log    {{ background: {p['bg']}; color: {p['muted']};
                   border: none; border-top: 1px solid {p['border']};
                   font-family: monospace; font-size: 12px; padding: 8px; }}
        QPushButton {{ background: {p['surface2']}; color: {p['text']};
                       border: 1px solid {p['border']}; border-radius: 6px;
                       padding: 8px 16px; }}
        QPushButton:hover    {{ border-color: {p['accent']}; }}
        QPushButton:disabled {{ color: {p['muted']}; }}
        QPushButton#primary  {{ background: {p['accent']}; color: #FFFFFF;
                                border: none; font-weight: 600; }}
        QComboBox {{ background: {p['bg']}; border: 1px solid {p['border']};
                     border-radius: 6px; padding: 7px 10px; }}
        QScrollArea {{ border: none; }}
        """


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP)
    w = Settings()
    w.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
