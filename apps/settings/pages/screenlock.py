import subprocess

from PyQt6.QtWidgets import QCheckBox, QComboBox, QGridLayout, QLabel

import conf
from parts import Page, button
from sudosoc_skin import head_font, muted

F = "powerdevilrc"
TIMES = (0, 1, 2, 3, 5, 10, 15, 20, 30, 45, 60, 120, 180)
GRACE = ((0, "at once"), (5, "after 5 seconds"), (30, "after 30 seconds"), (60, "after a minute"), (300, "after 5 minutes"))


def minutes(n):
    return "never" if not n else "1 minute" if n == 1 else f"{n} minutes" if n < 60 else "1 hour" if n == 60 else f"{n // 60} hours"


class Minutes(QComboBox):
    """A list of times; one that somebody set elsewhere joins it."""

    def __init__(self, told, name):
        super().__init__()
        self.setAccessibleName(name)
        for n in TIMES:
            self.addItem(minutes(n), n)
        self.activated.connect(lambda _: told(self.currentData()))

    def put(self, n):
        i = self.findData(n)
        if i < 0:
            self.addItem(minutes(n), n)
            i = self.count() - 1
        self.setCurrentIndex(i)


def battery():
    from pathlib import Path
    return any(Path("/sys/class/power_supply").glob("BAT*"))


def tell_power():
    """The one that looks after sleep reads its file again."""
    for m in ("reparseConfiguration", "refreshStatus"):
        subprocess.run(["busctl", "--user", "call", "org.kde.Solid.PowerManagement", "/org/kde/Solid/PowerManagement", "org.kde.Solid.PowerManagement", m], capture_output=True)


def profiles():
    return (("AC", "Plugged in"), ("Battery", "On battery")) if battery() else (("AC", "This machine"),)


class ScreenLock(Page):
    title, icon, about = "Screen off and lock", "preferences-desktop-screensaver", "When the screen dims, goes dark and asks for the password"
    words = "screen lock timeout password dim turn off idle blank sleep screensaver locking"

    def build(self):
        c = self.card("When nobody touches it")
        g = QGridLayout()
        g.setHorizontalSpacing(18)
        g.setVerticalSpacing(12)
        for i, (_, n) in enumerate(profiles()):
            t = QLabel(n)
            t.setFont(head_font(11))
            g.addWidget(t, 0, i + 1)
        self.off, self.dim = {}, {}
        for r, (name, box, keys, first) in enumerate((("The screen dims after", self.dim, ("DimDisplayWhenIdle", "DimDisplayIdleTimeoutSec"), 5), ("It goes dark after", self.off, ("TurnOffDisplayWhenIdle", "TurnOffDisplayIdleTimeoutSec"), 10)), 1):
            g.addWidget(QLabel(name), r, 0)
            for i, (p, n) in enumerate(profiles()):
                b = Minutes(lambda v, p=p, keys=keys: self.idle(p, keys, v), f"{name}, {n}")
                box[p] = (b, keys, first if p == "AC" else first // 2 or 1)
                g.addWidget(b, r, i + 1)
        g.addWidget(QLabel("It locks after"), 3, 0)
        self.lock = Minutes(self.locks, "It locks after")
        g.addWidget(self.lock, 3, 1)
        g.setColumnStretch(len(profiles()) + 1, 1)
        c.v.addLayout(g)
        c = self.card("The password")
        self.grace = QComboBox()
        for v, n in GRACE:
            self.grace.addItem(n, v)
        self.grace.activated.connect(lambda _: self.keep(LockGrace=self.grace.currentData()))
        c.row(QLabel("Once locked, it asks for the password"), self.grace)
        self.wake = QCheckBox("Lock when it wakes from sleep")
        self.wake.clicked.connect(lambda on: self.keep(LockOnResume="true" if on else "false"))
        self.start = QCheckBox("Lock right after signing in, for a machine that signs in by itself")
        self.start.clicked.connect(lambda on: self.keep(LockOnStart="true" if on else "false"))
        for w in (self.wake, self.start):
            c.add(w)
        n = muted("Lock it yourself at any time with Meta+L.", 12)
        c.add(n)
        c.row(button("How the lock screen looks", lambda: self.app.go("Lock screen")), button("Sleep, lid and power button", lambda: self.app.go("Power")))

    def shown(self):
        for box in (self.dim, self.off):
            for p, (b, (on, sec), first) in box.items():
                b.put(round(int(conf.get(F, p, "Display", sec, default=str(first * 60)) or 0) / 60) if conf.yes(conf.get(F, p, "Display", on, default="true")) else 0)
        self.lock.put(int(conf.get("kscreenlockerrc", "Daemon", "Timeout", default="5") or 0) if conf.yes(conf.get("kscreenlockerrc", "Daemon", "Autolock", default="true")) else 0)
        g = int(conf.get("kscreenlockerrc", "Daemon", "LockGrace", default="5") or 0)
        self.grace.setCurrentIndex(min(range(len(GRACE)), key=lambda i: abs(GRACE[i][0] - g)))
        self.wake.setChecked(conf.yes(conf.get("kscreenlockerrc", "Daemon", "LockOnResume", default="true")))
        self.start.setChecked(conf.yes(conf.get("kscreenlockerrc", "Daemon", "LockOnStart", default="false")))

    def idle(self, p, keys, v):
        conf.put([(F, p, "Display", keys[0], "true" if v else "false")] + ([(F, p, "Display", keys[1], v * 60)] if v else []))
        tell_power()
        self.app.say("Changed.", "ok")

    def locks(self, v):
        self.keep(Autolock="true" if v else "false", **({"Timeout": v} if v else {}))

    def keep(self, **k):
        conf.put([("kscreenlockerrc", "Daemon", a, b) for a, b in k.items()])
        subprocess.run(["busctl", "--user", "call", "org.freedesktop.ScreenSaver", "/ScreenSaver", "org.kde.screensaver", "configure"], capture_output=True)
        self.app.say("Changed.", "ok")
