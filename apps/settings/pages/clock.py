import os
import re

from PyQt6.QtCore import QDateTime, Qt, QTimer, QTimeZone
from PyQt6.QtWidgets import QCheckBox, QComboBox, QCompleter, QDateTimeEdit, QHBoxLayout, QLabel, QLineEdit

import dock
import system
from parts import Page, Row, button
from sudosoc_skin import head_font, muted


def zones():
    ids = (bytes(z).decode() for z in QTimeZone.availableTimeZoneIds())
    return sorted(z for z in ids if "/" in z and not z.startswith(("Etc/", "SystemV/")))


class Clock(Page):
    """Plasma's own panel sets the time in the same breath as it turns the
    automatic clock off, is refused because that has not stopped yet, and says
    only "Unable to set current time". This one waits."""
    title, icon, about = "Date and time", "preferences-system-time", "The clock, where you are, and how the time is written"
    words = "zone clock timezone ntp 24 hour 12 seconds"
    stands_for = "kcm_clock"

    def build(self):
        c = self.card()
        self.now = QLabel()
        self.now.setFont(head_font(30))
        self.day = muted("")
        c.add(self.now)
        c.add(self.day)
        self.sync = c.add(Row("Set by itself"))
        self.auto = button("Turn on", lambda: self.runner.run(["timedatectl", "set-ntp", "true"], "Setting the clock from the network...", "The clock sets itself now.", root=True), True)
        self.hand = button("Set it by hand", self.by_hand)
        c.row(self.auto, self.hand)
        self.when = QDateTimeEdit()
        self.when.setCalendarPopup(True)
        self.when.setDisplayFormat("d MMMM yyyy   HH:mm")
        self.when.setMinimumWidth(260)
        self.put, self.no = button("Set", self.set_time, True), button("Cancel", lambda: self.manual(False))
        c.row(self.when, self.put, self.no)
        self.manual(False)

        c = self.card("Time zone", "Type a city.")
        self.zones = zones()
        self.zone = QLineEdit()
        self.zone.setMinimumWidth(320)
        q = QCompleter(self.zones, self)
        q.setFilterMode(Qt.MatchFlag.MatchContains)
        q.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.zone.setCompleter(q)
        self.zone.returnPressed.connect(self.set_zone)
        c.row(self.zone, button("Use it", self.set_zone, True))

        self.look = self.card("On the bar")
        self.hours = QComboBox()
        self.hours.addItems(["12-hour", "As the language writes it", "24-hour"])
        self.secs = QCheckBox("Show seconds")
        self.hours.activated.connect(self.on_bar)
        self.secs.clicked.connect(self.on_bar)
        h = QHBoxLayout()
        h.setSpacing(18)
        h.addWidget(self.hours)
        h.addWidget(self.secs)
        h.addStretch(1)
        self.look.v.addLayout(h)
        self.t = QTimer(self, interval=1000)
        self.t.timeout.connect(self.tick)
        self.tick()

    def tick(self):
        n = QDateTime.currentDateTime()
        self.now.setText(n.toString("HH:mm:ss" if self.hours.currentIndex() == 2 else "h:mm:ss AP"))
        self.day.setText(n.toString("dddd, d MMMM yyyy"))

    def hideEvent(self, e):
        self.t.stop()

    def showEvent(self, e):
        self.t.start()

    def manual(self, on):
        for w in (self.when, self.put, self.no):
            w.setVisible(on)
        self.hand.setVisible(not on)

    def by_hand(self):
        self.when.setDateTime(QDateTime.currentDateTime())
        self.manual(True)

    def set_time(self):
        t = self.when.dateTime().toString("yyyy-MM-dd HH:mm:ss")
        # Turning it off is not done when the command returns.
        self.runner.run(["sh", "-c", f"timedatectl set-ntp false; for i in 1 2 3 4 5 6 7 8 9 10; do e=$(timedatectl set-time '{t}' 2>&1) && exit 0; sleep .5; done; echo \"$e\"; exit 1"],
                        "Setting the clock...", "The clock is set. It no longer sets itself.", root=True)
        self.manual(False)

    def set_zone(self):
        z = self.zone.text().strip()
        if z not in self.zones:
            z = next((x for x in self.zones if z and z.lower().replace(" ", "_") in x.lower()), "")
        if not z:
            self.app.say("No city by that name. Try the nearest large one.", "warn")
            return
        self.zone.setText(z)
        self.runner.run(["timedatectl", "set-timezone", z], "Changing the time zone...", f"The clock shows {z.split('/')[-1].replace('_', ' ')} time.", root=True)

    def on_bar(self, *_):
        ok = dock.clock(self.hours.currentIndex(), self.secs.isChecked())
        self.app.say("Changed." if ok else "The desktop did not answer.", "ok" if ok else "warn")

    def shown(self):
        try:
            self.zone.setText(os.readlink("/etc/localtime").split("zoneinfo/")[-1])
        except OSError:
            pass

        def got(code, o):
            kv = dict(re.findall(r"^(\w+)=(.*)$", o, re.M))
            on = kv.get("NTP") == "yes"
            self.auto.setVisible(not on)
            if code:
                self.sync.set("warn", "The system did not answer.")
            elif not on:
                self.sync.set("warn", "Off. The clock drifts, and a clock that is far off breaks secure sites and updates.")
            else:
                self.sync.set("ok", "On, and in step with the network." if kv.get("NTPSynchronized") == "yes" else "On. Waiting for an answer from the network.")
        system.probe(["timedatectl", "show"], got)
        c = dock.clock()
        self.look.setVisible(bool(c))
        if c:
            self.hours.setCurrentIndex(c[0])
            self.secs.setChecked(c[1])
