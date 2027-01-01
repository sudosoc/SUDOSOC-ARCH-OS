import os
import re
import subprocess
from functools import lru_cache
from pathlib import Path

from PyQt6.QtCore import QDate, QLocale, Qt, QTime
from PyQt6.QtWidgets import QComboBox, QCompleter, QHBoxLayout, QLabel, QVBoxLayout

import conf
from parts import Page, button
from sudosoc_skin import head_font, muted

F = "plasma-localerc"
# What can be written in another way than the rest.
PARTS = (("LC_TIME", "Dates and times"), ("LC_NUMERIC", "Numbers"), ("LC_MONETARY", "Money"), ("LC_MEASUREMENT", "Measures"), ("LC_PAPER", "Paper"))


@lru_cache(None)
def own(l):
    q = QLocale(l.split("@")[0].split(".")[0])
    n = q.nativeLanguageName() or l
    t = q.nativeTerritoryName() if "_" in l else ""
    e = QLocale.languageToString(q.language())
    return f"{n[:1].upper()}{n[1:]}" + (f" ({t})" if t else "") + (f"  {e}" if e.lower() not in n.lower() else "")


def translated():
    """The languages the desktop itself has been translated to, on this machine."""
    d = Path("/usr/share/locale")
    l = sorted({p.parent.parent.name for p in d.glob("*/LC_MESSAGES/plasma_applet_org.kde.plasma.notes.mo")} | {"en_US"})
    return sorted(l, key=lambda x: (x != "en_US", x != "ar", own(x).lower()))


def regions():
    try:
        l = [x.split()[0] for x in Path("/usr/share/i18n/SUPPORTED").read_text().splitlines() if x.endswith("UTF-8") and "@" not in x]
    except OSError:
        l = []
    return sorted({x.removesuffix(".UTF-8") for x in l if "_" in x}, key=lambda x: own(x).lower())


def made():
    r = subprocess.run(["locale", "-a"], capture_output=True, text=True).stdout
    return {re.sub(r"\.utf-?8$", "", x, flags=re.I) for x in r.split()}


class Language(Page):
    title, icon, about = "Language", "preferences-desktop-locale", "The language of the desktop, and how dates, numbers and money are written"
    words = "language region format locale arabic english date number currency translation"

    def build(self):
        c = self.card("The desktop speaks", "Menus and panels of the desktop, and every program that has been translated. SUDOSOC's own windows are in English.")
        self.lang = QComboBox()
        self.lang.setMinimumWidth(340)
        self.lang.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)     # or it measures all of them, in every script
        for l in translated():
            self.lang.addItem(own(l), l)
        c.row(self.lang)
        c = self.card("Dates, numbers and money", "The way of a country, whatever the language is.")
        self.land = QComboBox()
        self.land.setMinimumWidth(340)
        self.land.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)     # or it measures all of them, in every script
        self.land.setEditable(True)
        self.land.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        for l in regions():
            self.land.addItem(own(l), l)
        q = self.land.completer()
        q.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
        q.setFilterMode(Qt.MatchFlag.MatchContains)
        self.land.currentIndexChanged.connect(self.sample)
        c.row(self.land)
        h = QHBoxLayout()
        h.setSpacing(34)
        self.shows = {}
        for k, n in (("date", "A date"), ("time", "A time"), ("number", "A number"), ("money", "Money"), ("week", "The week starts on")):
            v = QVBoxLayout()
            v.setSpacing(0)
            t = QLabel("-")
            t.setFont(head_font(13))
            v.addWidget(muted(n, 12))
            v.addWidget(t)
            self.shows[k] = t
            h.addLayout(v)
        h.addStretch(1)
        c.v.addLayout(h)
        c.row(button("Save", self.save, True), button("Keyboard languages", lambda: self.app.go("kcm_keyboard")), button("Date and time", lambda: self.app.go("Date and time")))
        n = muted("A new language is there from the next login.", 12)
        c.add(n)

    def shown(self):
        l = (conf.get(F, "Translations", "LANGUAGE") or os.environ.get("LANGUAGE", "") or os.environ.get("LANG", "en_US")).split(":")[0].split(".")[0]
        self.lang.setCurrentIndex(max(0, self.lang.findData(l), self.lang.findData(l.split("_")[0])))
        r = (conf.get(F, "Formats", "LC_TIME") or conf.get(F, "Formats", "LANG") or os.environ.get("LC_TIME", "") or os.environ.get("LANG", "en_US")).split(".")[0]
        i = self.land.findData(r)
        self.land.setCurrentIndex(i if i >= 0 else max(0, self.land.findData("en_US")))
        self.sample()

    def sample(self, *_):
        l = self.land.currentData()
        if not l:
            return
        q = QLocale(l)
        self.shows["date"].setText(q.toString(QDate.currentDate(), QLocale.FormatType.ShortFormat))
        self.shows["time"].setText(q.toString(QTime.currentTime(), QLocale.FormatType.ShortFormat))
        self.shows["number"].setText(q.toString(1234567.89, "f", 2))
        self.shows["money"].setText(q.toCurrencyString(1250.0))
        self.shows["week"].setText(q.dayName(q.firstDayOfWeek().value))

    def save(self):
        l, r = self.lang.currentData(), self.land.currentData()
        if not r:
            self.app.say("Choose a country from the list.", "warn")
            return
        full = l if "_" in l else {"ar": "ar_EG"}.get(l, "") or next((x for x in regions() if x.startswith(l + "_" + l.upper())), "") or next((x for x in regions() if x.startswith(l + "_")), "en_US")
        conf.put([(F, "Formats", "LANG", f"{full}.UTF-8"), *((F, "Formats", k, f"{r}.UTF-8") for k, _ in PARTS),
                  (F, "Translations", "LANGUAGE", ":".join(dict.fromkeys((l, l.split("_")[0], "en_US"))))])
        need = [x for x in dict.fromkeys((full, r)) if x not in made()]
        if not need:
            self.app.say("Saved. It holds from the next login.", "ok")
            return
        # glibc has to build a language once before anything can use it.
        self.runner.run(["sh", "-c", 'for l in "$@"; do grep -qx "$l.UTF-8 UTF-8 *" /etc/locale.gen || echo "$l.UTF-8 UTF-8" >>/etc/locale.gen; done; locale-gen', "sh", *need],
                        "Preparing the language", "Saved. It holds from the next login.", root=True)
