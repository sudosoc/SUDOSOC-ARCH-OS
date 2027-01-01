#!/usr/bin/env python3
"""
SUDOSOC Arsenal - the one place programs and tools come from.

  sudosoc-arsenal                  the window
  sudosoc-arsenal WORDS            search for them
  sudosoc-arsenal desktop:ID       the page of a program in the menu
  sudosoc-arsenal pkg:NAME         the page of a package
  sudosoc-arsenal appstream://ID   what a link on a web page asks for
  sudosoc-arsenal FILE             a .flatpakref or a package file

Arch, BlackArch, Flathub and the AUR in one list. Something offered in two
places is one entry, and its page says what the difference is.

  store.py   what there is, and where from
  cards.py   the grid
  words.py   every word shown, in English and Arabic
"""
import json
import os
import re
import shutil
import subprocess
import sys
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parent / "common")]
try:
    from PyQt6.QtCore import QProcess, QSize, Qt, QThread, QTimer, QUrl, QUrlQuery
    from PyQt6.QtGui import QDesktopServices, QIcon, QKeySequence, QPixmap, QShortcut
    from PyQt6.QtNetwork import QNetworkAccessManager, QNetworkDiskCache, QNetworkRequest
    from PyQt6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFrame, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem,
                                 QMessageBox, QPlainTextEdit, QPushButton, QScrollArea, QStackedWidget, QTabBar, QVBoxLayout, QWidget)
except ImportError:
    sys.exit("PyQt6 is not installed. Get it with:  sudo pacman -S python-pyqt6")

import sudosoc_skin as skin  # noqa: E402
import store  # noqa: E402
import system  # noqa: E402
from cards import CATEGORY_ICON, Cards, art, label  # noqa: E402
from parts import Grip  # noqa: E402
from sudosoc_skin import PAL, Plate, head_font, muted  # noqa: E402
from words import TR  # noqa: E402

CONFIG = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "sudosoc/arsenal.conf"
CATALOG = next((p for p in (HERE / "catalog.json", Path("/usr/lib/sudosoc/arsenal/catalog.json")) if p.exists()), HERE / "catalog.json")
AUR = "https://aur.archlinux.org/rpc/v5/search/"
KEY = Qt.ItemDataRole.UserRole
# The front page. Names of packages, or of Flathub programs; what is not on
# offer on this machine is left out.
FRONT = (
    ("s_popular", 9, "firefox telegram-desktop com.spotify.Client vlc org.libreoffice.LibreOffice|libreoffice-fresh com.discordapp.Discord steam thunderbird obs-studio com.visualstudio.code|code bitwarden qbittorrent"),
    ("s_attack", 9, "nmap wireshark-qt burpsuite metasploit sqlmap hashcat aircrack-ng ffuf ghidra john hydra nikto"),
    ("s_defend", 6, "suricata zeek yara autopsy volatility3 sleuthkit lynis clamav rkhunter velociraptor"),
    ("s_make", 6, "krita gimp inkscape kdenlive blender audacity"),
    ("s_code", 6, "code neovim docker git-lfs python-pip gdb"),
)


def load_lang():
    try:
        return "ar" if re.search(r"^lang=ar$", CONFIG.read_text(), re.M) else "en"
    except OSError:
        return "en"


LANG = load_lang()


def _(key):
    return TR[key][LANG == "ar"]


def arabic():
    return LANG == "ar"


# Lines worth a second look in a recipe. Many are harmless; none should pass
# unseen.
WATCH = re.compile(
    r"\b(curl|wget|nc|ncat|base64|eval|sudo|crontab|systemctl\s+enable)\b|\bchmod\s+([ugo]*\+\w*s|[2467]\d{3})\b"
    r"|/etc/(passwd|shadow|sudoers|profile)\b|\|\s*(ba|z)?sh\b|\.onion\b|https?://\d|\bSKIP\b", re.I)



def button(text, act, main=False, icon=None):
    b = QPushButton(text)
    b.setDefault(main)
    b.setAutoDefault(False)
    if icon:
        b.setIcon(QIcon.fromTheme(icon))
    b.clicked.connect(lambda: act())
    return b


def scroller(w):
    s = QScrollArea()
    s.setWidgetResizable(True)
    s.setFrameShape(QFrame.Shape.NoFrame)
    s.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    s.verticalScrollBar().setSingleStep(36)
    s.setWidget(w)
    return s


def emptied(layout):
    while layout.count():
        x = layout.takeAt(0)
        if x.widget():
            x.widget().hide()
            x.widget().deleteLater()
        elif x.layout():
            emptied(x.layout())
    return layout


class Read(QThread):
    """All there is, read beside the window so that it never stands still."""

    def run(self):
        self.store = store.Store(CATALOG)


class Arsenal(QWidget):
    def __init__(self, later=False):
        super().__init__()
        self.setWindowTitle("Arsenal")
        self.setWindowIcon(QIcon.fromTheme("sudosoc-arsenal"))
        self.resize(1240, 820)
        self.setMinimumSize(760, 520)
        self.store, self.thread_, self.want = store.Store(CATALOG, not later), None, ""
        self.runner = system.Runner()
        self.runner.started.connect(self._started)
        self.runner.line.connect(lambda t: self.log.appendPlainText(t))
        self.runner.finished.connect(self._finished)
        self.net = QNetworkAccessManager(self)
        cache = QNetworkDiskCache(self.net)
        cache.setCacheDirectory(str(store.CACHE / "pictures"))
        cache.setMaximumCacheSize(80 << 20)
        self.net.setCache(cache)
        self.where, self.past, self.item, self.source, self.aur_hits, self.filter, self.busy_with = "home", [], None, None, [], 0, None
        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(0, 0, 0, 0)
        self.body = None
        self.type = QTimer(self, singleShot=True, interval=180)
        self.type.timeout.connect(self.search)
        self.build()
        QShortcut(QKeySequence.StandardKey.Find, self, lambda: (self.find.setFocus(), self.find.selectAll()))
        QShortcut(QKeySequence("Alt+Left"), self, self.back)
        QShortcut(QKeySequence("Escape"), self, self.back)
        if later:
            self.read(self.catch_up)
        else:
            QTimer.singleShot(200, self.catch_up)

    # ------------------------------------------------------------ the frame
    def build(self):
        text = self.log.toPlainText() if self.body else ""
        if self.body:
            self.body.hide()
            self.body.deleteLater()
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft if arabic() else Qt.LayoutDirection.LeftToRight)
        self.body = QWidget()
        self.root.addWidget(self.body)
        v = QVBoxLayout(self.body)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        h = QHBoxLayout()
        h.setSpacing(0)
        v.addLayout(h, 1)
        h.addWidget(self._side())
        right = QVBoxLayout()
        right.setSpacing(0)
        h.addLayout(right, 1)
        right.addWidget(self._bar())
        self.stack = QStackedWidget()
        right.addWidget(self.stack, 1)
        self.home, self.list, self.page = self._home(), self._list(), self._page()
        for w in (self.home, self.list, self.page):
            self.stack.addWidget(w)
        v.addWidget(self._activity())
        self.log.setPlainText(text)
        self.fill_side()
        self.show_where()

    def _side(self):
        side = QFrame()
        side.setFixedWidth(248)
        side.setObjectName("side")
        edge = "left" if arabic() else "right"
        side.setStyleSheet(f"QFrame#side{{background:transparent;border:none;border-{edge}:1px solid {PAL['border']};}}")
        v = QVBoxLayout(side)
        v.setContentsMargins(12, 16, 12, 12)
        v.setSpacing(14)
        h = QHBoxLayout()
        h.setSpacing(10)
        h.addSpacing(4)
        h.addWidget(skin.Mark(34))
        t = QLabel("Arsenal")
        t.setFont(head_font(16))
        h.addWidget(t, 1)
        v.addLayout(h)
        self.nav = QListWidget()
        self.nav.setFrameShape(QFrame.Shape.NoFrame)
        self.nav.setStyleSheet("QListWidget{background:transparent;}")
        self.nav.setIconSize(QSize(24, 24))
        self.nav.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.nav.verticalScrollBar().setSingleStep(20)
        self.nav.itemClicked.connect(self._pick)
        self.nav.itemActivated.connect(self._pick)
        v.addWidget(self.nav, 1)
        return side

    def fill_side(self):
        self.nav.clear()

        def add(key, name, icon, note=""):
            it = QListWidgetItem(QIcon.fromTheme(icon), name)
            it.setData(KEY, key)
            it.setFont(head_font(10.5))
            it.setSizeHint(QSize(0, 38))
            it.setToolTip(note)
            self.nav.addItem(it)

        def head(name):
            it = QListWidgetItem(name)
            it.setFlags(Qt.ItemFlag.NoItemFlags)
            it.setFont(head_font(9.5))
            it.setForeground(skin.QColor(PAL["muted"]))
            it.setSizeHint(QSize(0, 34))
            it.setTextAlignment(Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignLeading)
            self.nav.addItem(it)
        add("home", _("home"), "sudosoc-arsenal")
        add("installed", _("installed"), "package-new")
        if system.have("sudosoc-settings"):
            add("updates", _("updates"), "system-software-update")
        if any(i.app for i in self.store.items):
            head(_("programs"))
            for k, icon, _c in store.KINDS:
                add(k, _(k), icon)
        if self.store.tools:
            head(_("security"))
            for c in self.store.cats:
                add(c["id"], c["name_ar" if arabic() else "name_en"], CATEGORY_ICON.get(c["id"], "applications-other"))
        self.mark()

    def mark(self):
        for i in range(self.nav.count()):
            if self.nav.item(i).data(KEY) == self.where:
                self.nav.setCurrentRow(i)
                return
        self.nav.setCurrentRow(-1)

    def _bar(self):
        bar = QWidget()
        bar.setObjectName("bar")
        bar.setStyleSheet(f"QWidget#bar{{background:transparent;border-bottom:1px solid {PAL['border']};}}")
        h = QHBoxLayout(bar)
        h.setContentsMargins(20, 14, 20, 14)
        h.setSpacing(10)
        self.b_back = button("", self.back, icon="go-next" if arabic() else "go-previous")
        self.b_back.setToolTip(_("back"))
        self.b_back.setAccessibleName(_("back"))
        self.b_back.setFixedWidth(42)
        h.addWidget(self.b_back)
        self.find = QLineEdit()
        self.find.setPlaceholderText(_("search"))
        self.find.setClearButtonEnabled(True)
        self.find.setMinimumHeight(38)
        self.find.addAction(QIcon.fromTheme("search-symbolic", QIcon.fromTheme("edit-find")), QLineEdit.ActionPosition.LeadingPosition)
        self.find.textEdited.connect(lambda _t: self.type.start())
        self.find.textChanged.connect(lambda t: None if t else self.type.start())
        self.find.returnPressed.connect(self.search)
        h.addWidget(self.find, 1)
        self.b_new = button("", self.renew, icon="view-refresh")
        self.b_new.setToolTip(_("refresh"))
        self.b_new.setAccessibleName(_("refresh"))
        self.b_new.setFixedWidth(42)
        h.addWidget(self.b_new)
        h.addWidget(button(_("lang"), self.flip))
        return bar

    def _activity(self):
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        self.grip = Grip(lambda: self.log, self.height, "arsenal")
        self.grip.hide()
        v.addWidget(self.grip)
        self.pulse = skin.Pulse()
        v.addWidget(self.pulse)
        bar = QWidget()
        bar.setObjectName("foot")
        bar.setStyleSheet(f"QWidget#foot{{background:transparent;}}")
        h = QHBoxLayout(bar)
        h.setContentsMargins(20, 6, 12, 6)
        self.now = muted(_("ready"))
        h.addWidget(self.now, 1)
        self.more = button(_("details"), lambda: self.details(self.log.isHidden()))
        h.addWidget(self.more)
        v.addWidget(bar)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(4000)
        self.log.setFixedHeight(self.grip.kept(170))
        self.log.setFrameShape(QFrame.Shape.NoFrame)
        self.log.setStyleSheet(skin.LOG_STYLE)
        self.log.setLayoutDirection(Qt.LayoutDirection.LeftToRight)      # what commands print is not Arabic
        self.log.hide()
        v.addWidget(self.log)
        return w

    def details(self, on):
        self.log.setVisible(on)
        self.grip.setVisible(on)
        self.more.setText(_("hide_details") if on else _("details"))

    def say(self, text, tone="muted"):
        self.now.setText(text)
        self.now.setStyleSheet(f"color:{PAL[tone]};")

    # ------------------------------------------------------------ the pages
    def _home(self):
        w = QWidget()
        self.hv = QVBoxLayout(w)
        self.hv.setContentsMargins(24, 20, 14, 24)
        self.hv.setSpacing(12)
        return scroller(w)

    def fill_home(self):
        v = emptied(self.hv)
        hero = Plate()
        h = QVBoxLayout(hero)
        h.setContentsMargins(26, 20, 26, 20)
        h.setSpacing(4)
        t = QLabel(_("hero"))
        t.setFont(head_font(21))
        h.addWidget(t)
        s = muted(_("reading") if not self.store.pkgs else _("hero_sub").format(f"{sum(i.app for i in self.store.items):,}", len(self.store.tools), f"{len(self.store.pkgs):,}"))
        s.setWordWrap(True)
        h.addWidget(s)
        holder = QHBoxLayout()
        holder.setContentsMargins(0, 0, 10, 0)
        holder.addWidget(hero)
        v.addLayout(holder)
        if store.flathub() != "yes":
            c = Plate()
            b = QHBoxLayout(c)
            b.setContentsMargins(20, 14, 16, 14)
            b.setSpacing(16)
            tv = QVBoxLayout()
            tv.setSpacing(1)
            a = QLabel(_("fh_title"))
            a.setFont(head_font(11))
            tv.addWidget(a)
            x = muted(_("fh_sub"))
            x.setWordWrap(True)
            tv.addWidget(x)
            b.addLayout(tv, 1)
            b.addWidget(button(_("fh_go"), self.add_flathub, True))
            holder = QHBoxLayout()
            holder.setContentsMargins(0, 0, 10, 0)
            holder.addWidget(c)
            v.addLayout(holder)
        for title, most, names in FRONT:
            rows = [i for i in (next((x for x in map(self.named, n.split("|")) if x), None) for n in names.split()) if i and i.src]
            if len(rows) < 3:
                continue
            t = QLabel(_(title))
            t.setFont(head_font(13))
            t.setContentsMargins(0, 10, 0, 0)
            v.addWidget(t)
            v.addWidget(self.cards(grow=True, most=most, rows=rows))
        v.addStretch(1)

    def named(self, n):
        return self.store.by_flat.get(n) or self.store.by_pkg.get(n) or (self.store.package(n) if n in self.store.pkgs else None)

    def cards(self, grow=False, most=0, rows=()):
        c = Cards(_, arabic, grow, most)
        c.chosen.connect(self.look)
        c.act.connect(self.quick)
        c.put(list(rows))
        return c

    def _list(self):
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(24, 18, 6, 0)
        v.setSpacing(12)
        h = QHBoxLayout()
        self.l_title = QLabel()
        self.l_title.setFont(head_font(16))
        h.addWidget(self.l_title)
        self.l_note = muted("")
        h.addWidget(self.l_note, 1)
        self.l_tabs = QTabBar()
        self.l_tabs.setDrawBase(False)
        self.l_tabs.setFont(head_font(10.5))
        self.l_tabs.currentChanged.connect(self._filtered)
        h.addWidget(self.l_tabs)
        h.addSpacing(20)
        v.addLayout(h)
        self.l_cards = self.cards()
        v.addWidget(self.l_cards, 1)
        self.l_none = QWidget()
        n = QVBoxLayout(self.l_none)
        n.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.l_none_t, self.l_none_s = QLabel(), muted("")
        self.l_none_t.setFont(head_font(16))
        n.addWidget(self.l_none_t, 0, Qt.AlignmentFlag.AlignCenter)
        n.addWidget(self.l_none_s, 0, Qt.AlignmentFlag.AlignCenter)
        v.addWidget(self.l_none, 1)
        return w

    def tabs(self, names):
        self.l_tabs.blockSignals(True)
        while self.l_tabs.count():
            self.l_tabs.removeTab(0)
        for n in names:
            self.l_tabs.addTab(n)
        self.filter = self.filter if self.filter < len(names) else 0
        self.l_tabs.setCurrentIndex(self.filter)
        self.l_tabs.setVisible(bool(names))
        self.l_tabs.blockSignals(False)

    def _filtered(self, i):
        self.filter = i
        self.fill_list()

    def fill_list(self, keep=False):
        w = self.where
        if w == "installed":
            self.tabs([_("f_programs"), _("f_packages")])
            rows = self.store.mine("packages" if self.filter == 1 else "programs")
            self.l_title.setText(_("installed"))
            self.l_note.setText(f"  {len(rows)}")
        elif w.startswith("?"):
            text = w[1:]
            known = self.store.search(text)
            rows = known + [i for i in self.aur_hits if i not in known]
            kinds = [s for s in store.ORDER if any(s in i.src for i in rows)]
            self.tabs([_("f_all")] + [label(s, _) for s in kinds] if len(kinds) > 1 else [])
            if self.filter and self.filter <= len(kinds):
                rows = [i for i in rows if kinds[self.filter - 1] in i.src]
            self.l_title.setText(_("found_one" if len(rows) == 1 else "found").format(len(rows), text))
            self.l_note.setText("")
        else:
            self.tabs([])
            rows = self.store.kind(w)
            name = next((c["name_ar" if arabic() else "name_en"] for c in self.store.cats if c["id"] == w), None) or _(w)
            self.l_title.setText(name)
            self.l_note.setText(f"  {len(rows)}")
        self.l_cards.put(rows, keep)
        self.l_cards.setVisible(bool(rows))
        self.l_none.setVisible(not rows)
        self.l_none_t.setText(_("nothing") if w.startswith("?") else _("empty"))
        self.l_none_s.setText(_("nothing_sub") if w.startswith("?") else "")

    def _page(self):
        w = QWidget()
        self.pv = QVBoxLayout(w)
        self.pv.setContentsMargins(28, 24, 24, 28)
        self.pv.setSpacing(16)
        return scroller(w)

    def fill_page(self):
        it, ar = self.item, arabic()
        v = emptied(self.pv)
        self.page.verticalScrollBar().setValue(0)
        src = self.source = self.source if self.source in it.src else it.best()
        top = QHBoxLayout()
        top.setSpacing(20)
        pic = QLabel()
        pic.setPixmap(art(it, 88, self.devicePixelRatioF()))
        pic.setFixedSize(88, 88)
        pic.setAlignment(Qt.AlignmentFlag.AlignCenter)
        top.addWidget(pic, 0, Qt.AlignmentFlag.AlignTop)
        tv = QVBoxLayout()
        tv.setSpacing(3)
        n = QLabel(it.say("name", ar))
        n.setFont(head_font(21))
        n.setTextFormat(Qt.TextFormat.PlainText)
        tv.addWidget(n)
        a = QLabel(it.say("about", ar))
        a.setWordWrap(True)
        a.setTextFormat(Qt.TextFormat.PlainText)
        tv.addWidget(a)
        if it.by and src != "aur":
            tv.addWidget(muted(it.by))
        tv.addStretch(1)
        top.addLayout(tv, 1)
        acts = QVBoxLayout()
        acts.setSpacing(8)
        self.p_acts = []
        if src and src in it.have:
            if it.app or it.run:
                acts.addWidget(button(_("open"), self.open, True))
            self.p_term = button(_("open_term"), self.terminal, not it.app, "utilities-terminal")
            self.p_term.hide()
            acts.addWidget(self.p_term)
            b = button(_("remove"), lambda: self.remove(it, src))
            self.p_acts.append(b)
            acts.addWidget(b)
        elif src:
            b = button(_("install"), lambda: self.install(it, src), True)
            b.setMinimumWidth(150)
            self.p_acts.append(b)
            acts.addWidget(b)
        for b in self.p_acts:
            b.setEnabled(not self.runner.busy())
        acts.addStretch(1)
        top.addLayout(acts)
        v.addLayout(top)

        card = skin.Card()
        if len(it.src) > 1:
            h = QHBoxLayout()
            h.setSpacing(12)
            h.addWidget(muted(_("from")))
            pick = QComboBox()
            for s in (s for s in store.ORDER if s in it.src):
                pick.addItem(label(s, _) + ("  -  " + _("is_in") if s in it.have else ""), s)
            pick.setCurrentIndex(pick.findData(src))
            pick.activated.connect(lambda i: (setattr(self, "source", pick.itemData(i)), self.fill_page()))
            h.addWidget(pick)
            h.addStretch(1)
            card.v.addLayout(h)
        t = QLabel(_("t_" + src) if src else _("add_ba") if it.tool else _("no_src"))
        t.setWordWrap(True)
        if src in ("aur", None):
            t.setStyleSheet(f"color:{PAL['warning']};")
        card.v.addWidget(t)
        self.p_card, self.p_facts, self.p_table = card, {}, None
        v.addWidget(card)
        self.facts({"from": label(src, _) if src and len(it.src) == 1 else "", "version": it.have.get(src) or it.ver.get(src, ""), "licence": it.licence if len(it.licence) < 60 else "",
                    "keeper": it.by if src == "aur" else "", "votes": it.note if src == "aur" else "", "package": it.src.get(src, "")})
        self.ask_more(it, src)

        if it.shots:
            strip = QWidget()
            sh = QHBoxLayout(strip)
            sh.setContentsMargins(0, 0, 0, 0)
            sh.setSpacing(12)
            sc = QScrollArea()
            sc.setFrameShape(QFrame.Shape.NoFrame)
            sc.setWidgetResizable(True)
            sc.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            sc.setFixedHeight(286)
            sc.setWidget(strip)
            sc.hide()
            for u in it.shots:
                self.shot(u, sh, sc)
            v.addWidget(sc)
        text = it.say("text", ar)
        if text:
            d = QLabel(text)
            d.setWordWrap(True)
            d.setTextFormat(Qt.TextFormat.RichText)
            d.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            d.setMaximumWidth(860)
            v.addWidget(d)
        if it.web:
            h = QHBoxLayout()
            h.addWidget(button(_("website"), lambda: QDesktopServices.openUrl(QUrl(it.web)), icon="internet-web-browser"))
            h.addStretch(1)
            v.addLayout(h)
        v.addStretch(1)

    def facts(self, new):
        self.p_facts.update({k: x for k, x in new.items() if x})
        if self.p_table:
            self.p_table.deleteLater()
        order = ("from", "version", "download", "size", "licence", "commands", "needs", "keeper", "votes", "package")
        self.p_table = QLabel("<table cellpadding='4'>" + "".join(
            f"<tr><td style='color:{PAL['muted']};'>{_(k)}&nbsp;&nbsp;&nbsp;&nbsp;</td><td>{escape(str(self.p_facts[k]))}</td></tr>" for k in order if k in self.p_facts) + "</table>")
        self.p_table.setTextFormat(Qt.TextFormat.RichText)
        self.p_table.setWordWrap(True)
        self.p_table.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.p_card.v.addWidget(self.p_table)

    def ask_more(self, it, src):
        """Size, licence and commands: asked for once the page is up."""
        name = it.src.get(src)

        def on_page(f):
            return lambda code, o: f(o) if self.item is it and self.source == src and self.where == "=" else None
        if src in ("repo", "blackarch", "aur"):
            here = src in it.have

            def got(o):
                kv = {k.strip(): x.strip() for k, _s, x in (r.partition(" : ") for r in o.splitlines())}
                need = [] if kv.get("Depends On") in (None, "None") else kv["Depends On"].split()
                self.facts({"size": kv.get("Installed Size", ""), "download": "" if here else kv.get("Download Size", ""), "licence": kv.get("Licenses", "")[:60],
                            "needs": ", ".join(re.split(r"[<>=]", n)[0] for n in need[:12] if ".so" not in n) + (" ..." if len(need) > 12 else "")})
                if not it.web and kv.get("URL", "").startswith("http"):
                    it.web = kv["URL"]
            system.probe(["env", "LC_ALL=C", "pacman", "-Qi" if here else "-Si", name], on_page(got))
            if here:
                def commands(o):
                    c = [Path(x).name for x in re.findall(r"^\S+ (/usr/bin/\S+[^/\s])$", o, re.M)]
                    c.sort(key=lambda x: (x != name, not name.startswith(x), len(x)))
                    if c:
                        self.facts({"commands": ", ".join(c[:10]) + (" ..." if len(c) > 10 else "")})
                        self.p_cmd = c[0]
                        self.p_term.setVisible(not it.app)
                system.probe(["pacman", "-Ql", name], on_page(commands))
        elif src == "flathub":
            def got(o):
                kv = {k.strip(): x.strip() for k, _s, x in (r.partition(":") for r in o.splitlines())}
                self.facts({"size": kv.get("Installed", "") or kv.get("Installed Size", ""), "download": "" if src in it.have else kv.get("Download", "") or kv.get("Download Size", "")})
            system.probe(["env", "LC_ALL=C", "flatpak", "info", name] if src in it.have else ["env", "LC_ALL=C", "flatpak", "remote-info", "flathub", name], on_page(got))

    def shot(self, url, row, holder):
        r = QNetworkRequest(QUrl(url))
        r.setAttribute(QNetworkRequest.Attribute.CacheLoadControlAttribute, QNetworkRequest.CacheLoadControl.PreferCache)
        r.setTransferTimeout(20000)
        reply = self.net.get(r)

        def done():
            px = QPixmap()
            if px.loadFromData(reply.readAll()):
                try:
                    q = self.devicePixelRatioF()
                    px = px.scaledToHeight(int(264 * q), Qt.TransformationMode.SmoothTransformation)
                    px.setDevicePixelRatio(q)
                    lab = QLabel()
                    lab.setPixmap(px)
                    lab.setStyleSheet(f"border:1px solid {PAL['border']};")
                    lab.setCursor(Qt.CursorShape.PointingHandCursor)
                    lab.mouseReleaseEvent = lambda _e: QDesktopServices.openUrl(QUrl(url))
                    row.addWidget(lab, 0, Qt.AlignmentFlag.AlignLeft)
                    holder.show()
                except RuntimeError:            # the page is gone
                    pass
            reply.deleteLater()
        reply.finished.connect(done)

    # ------------------------------------------------------- getting around
    def _pick(self, it):
        key = it.data(KEY)
        if key == "updates":
            QProcess.startDetached("sudosoc-settings", ["Updates"])
            self.mark()
        elif key:
            self.filter = 0
            self.go(key)

    def go(self, where, item=None, source=None):
        """home, installed, a category, "?words", or "=" for an item's page."""
        if self.where != where or (where == "=" and item is not self.item):
            # Letters typed one after the other are one step, not many.
            if not (where.startswith("?") and self.where.startswith("?")):
                self.past.append((self.where, self.item, self.source, self.filter, self.l_cards.verticalScrollBar().value()))
        self.where, self.item, self.source = where, item, source
        self.show_where()

    def back(self):
        if self.past:
            self.where, self.item, self.source, self.filter, at = self.past.pop()
            self.show_where()
            QTimer.singleShot(0, lambda: self.l_cards.verticalScrollBar().setValue(at))

    def show_where(self, keep=False):
        w = self.where
        if w == "home":
            self.fill_home()
            self.stack.setCurrentWidget(self.home)
        elif w == "=":
            self.fill_page()
            self.stack.setCurrentWidget(self.page)
        else:
            self.stack.setCurrentWidget(self.list)
            self.fill_list(keep)
        text = w[1:] if w.startswith("?") else "" if w != "=" else self.find.text()
        if self.find.text().strip() != text:
            self.find.blockSignals(True)
            self.find.setText(text)
            self.find.blockSignals(False)
        self.b_back.setEnabled(bool(self.past))
        self.mark()

    def search(self):
        self.type.stop()
        text = " ".join(self.find.text().split())
        if not text:
            if self.where.startswith("?"):
                self.back() if self.past else self.go("home")
            return
        if self.where == "?" + text:
            return
        self.aur_hits, self.filter = [], 0
        self.go("?" + text)
        if len(text) >= 3 and self.store.helper:
            QTimer.singleShot(350, lambda: self.ask_aur(text) if self.where == "?" + text else None)

    def ask_aur(self, text):
        self.l_note.setText("   " + _("asking_aur"))
        u = QUrl(AUR + text.split()[0])
        q = QUrlQuery()
        q.addQueryItem("by", "name-desc" if len(text) > 3 else "name")
        u.setQuery(q)
        r = QNetworkRequest(u)
        r.setTransferTimeout(12000)
        reply = self.net.get(r)

        def done():
            data = bytes(reply.readAll())
            reply.deleteLater()
            if self.where != "?" + text:
                return
            try:
                rows = json.loads(data)["results"]
            except (ValueError, KeyError):
                self.l_note.setText("   " + _("aur_off"))
                return
            ws = text.lower().split()
            rows = [x for x in rows if all(w in f"{x['Name']} {x.get('Description') or ''}".lower() for w in ws)]
            rows.sort(key=lambda x: (ws[0] not in x["Name"].lower(), -x.get("NumVotes", 0)))
            self.aur_hits = self.store.aur(rows[:40])
            self.fill_list(True)
        reply.finished.connect(done)

    def look(self, it):
        self.go("=", it)

    def flip(self):
        global LANG
        LANG = "en" if arabic() else "ar"
        try:
            CONFIG.parent.mkdir(parents=True, exist_ok=True)
            CONFIG.write_text(f"lang={LANG}\n")
        except OSError:
            pass
        self.build()

    def read(self, then=None):
        """Read everything again, and go on with what was asked meanwhile."""
        if self.thread_:
            return
        self.pulse.run(True)
        self.thread_ = Read(self)

        def done():
            key = self.item.key if self.item else None
            self.store, self.thread_ = self.thread_.store, None
            self.pulse.run(False)
            self.item = next((i for i in [*self.store.items, *self.store.by_pkg.values()] if i.key == key), None)
            if self.where == "=" and not self.item:
                self.where = "home"
            self.fill_side()
            self.show_where(True)
            want, self.want = self.want, ""
            if want:
                self.asked(want)
            if then:
                then()
        self.thread_.finished.connect(done)
        self.thread_.start()

    def asked(self, want):
        """What a second start, a link or a menu asks for."""
        if self.thread_ and not self.store.pkgs:
            self.want = want
            return
        p = Path(re.sub(r"^file://", "", want))
        if want.startswith("desktop:"):
            i = want[8:]
            it = self.store.desktop(i)
            if it:
                self.look(it)
            else:
                self.say(_("own_wine") if "wine" in i.lower() else _("own_android") if "waydroid" in i.lower() else _("own_none").format(i), "warning")
                if "wine" in i.lower() and system.have("wine"):
                    QProcess.startDetached("wine", ["uninstaller"])
        elif want.startswith("pkg:"):
            it = self.store.package(want[4:]) if want[4:] in self.store.pkgs or want[4:] in self.store.by_pkg else None
            self.look(it) if it else self.find_text(want[4:])
        elif want.startswith(("appstream:", "flatpak+https:")) or want.endswith(".flatpakref"):
            i = re.sub(r"^appstream:/*|\.desktop$|\.flatpakref$", "", want).split("/")[-1]
            it = self.store.by_flat.get(i) or next((x for x in self.store.items if x.key.lower() == "a:" + i.lower()), None)
            self.look(it) if it else self.find_text(i.split(".")[-1])
        elif ".pkg.tar" in p.name and p.exists():
            if QMessageBox.question(self, p.name, _("install") + f"  {p.name}?") == QMessageBox.StandardButton.Yes:
                self.run(["pacman", "-U", "--noconfirm", str(p.resolve())], p.name, "install", True)
        else:
            self.find_text(want)

    def find_text(self, text):
        self.find.setText(text)
        self.search()

    # ----------------------------------------------------------- doing things
    def quick(self, it):
        if it.have:
            self.item, was = it, self.item
            self.open()
            self.item = was if self.where == "=" else None
        else:
            self.install(it, it.best())

    def open(self):
        it = self.item
        if "flathub" in it.have and (self.source or "flathub") == "flathub":
            QProcess.startDetached("flatpak", ["run", it.src["flathub"]])
            return
        for d in (os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":"):
            f = Path(d) / "applications" / it.run
            if it.run and f.exists():
                QProcess.startDetached("gio", ["launch", str(f)])
                return
        self.look(it)

    def terminal(self):
        c = self.p_cmd
        QProcess.startDetached(next((t for t in ("sudosoc-terminal", "konsole") if system.have(t)), "xterm"), ["-e", "bash", "-c", f"{c} --help 2>&1 | head -60; echo; exec bash"])

    def run(self, cmd, name, what, root):
        if self.runner.busy():
            self.say(_("busy"), "warning")
            return
        self.busy_with = (name, what)
        self.runner.run(cmd, _("op_" + what).format(name), _("did_" + what).format(name), root=root)

    def install(self, it, src):
        name = it.say("name", arabic())
        if self.runner.busy():
            self.say(_("busy"), "warning")
        elif src == "flathub":
            self.run(["flatpak", "install", "--system", "-y", "--noninteractive", "flathub", it.src[src]], name, "install", True)
        elif src == "aur":
            if not self.store.helper:
                self.say(_("no_helper"), "warning")
            elif self.reviewed(it.src[src]):
                self.run([self.store.helper, "-S", "--needed", "--noconfirm", "--sudoflags", "-A", it.src[src]], name, "install", False)
        elif src:
            self.run(["pacman", "-S", "--needed", "--noconfirm", it.src[src]], name, "install", True)

    def remove(self, it, src):
        name, pkg = it.say("name", arabic()), it.src[src]
        B = QMessageBox.StandardButton
        if self.runner.busy():
            self.say(_("busy"), "warning")
            return
        if src == "flathub":
            if QMessageBox.question(self, _("rm_title").format(name), _("rm_only")) == B.Yes:
                self.run(["flatpak", "uninstall", "-y", "--noninteractive", pkg], name, "remove", True)
            return
        r = subprocess.run(["pacman", "-Rs", "--print", "--print-format", "%n", pkg], capture_output=True, text=True, env={**os.environ, "LC_ALL": "C"})
        if r.returncode:
            who = sorted(set(re.findall(r"required by (\S+)", r.stdout + r.stderr)))
            QMessageBox.information(self, name, _("rm_need") + "\n\n" + "\n".join(who[:12]))
            return
        others = [x for x in r.stdout.split() if x != pkg]
        text = _("rm_only") + (f"\n\n{_('rm_with')}\n" + ", ".join(others[:30]) + (" ..." if len(others) > 30 else "") if others else "")
        if QMessageBox.question(self, _("rm_title").format(name), text) == B.Yes:
            self.run(["pacman", "-Rs", "--noconfirm", pkg], name, "remove", True)

    def add_flathub(self):
        self.busy_with = None
        self.runner.run(["sh", "-c", "command -v flatpak >/dev/null || pacman -S --needed --noconfirm flatpak || exit 1; "
                         "flatpak remote-add --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo && flatpak update --appstream flathub"],
                        _("fh_doing"), _("fh_done"), root=True, then=self.reindex)

    def renew(self):
        """The newest lists from the network. Nothing is installed or updated:
        pacman's own copy is left alone, because refreshing it without
        updating everything is how Arch systems break."""
        self.busy_with = None
        if store.flathub() == "yes":
            self.runner.run(["flatpak", "update", "--appstream", "flathub"], _("refreshing"), _("refreshed"), root=False, then=self.reindex)
        else:
            self.reindex()

    def catch_up(self):
        """Read the catalogues again if they changed since last time."""
        if not store.indexed()[1]:
            self.reindex()

    def reindex(self):
        self.say(_("reading"))
        self.pulse.run(True)
        p = QProcess(self)
        self.reader = p

        def done(*_a):
            self.pulse.run(False)
            self.say(_("ready"))
            self.read()
        p.finished.connect(done)
        p.start(sys.executable, [str(HERE / "store.py"), "--index"])

    def _started(self, doing):
        self.say(doing, "text")
        self.pulse.run(True)
        self.quiet(True)

    def _finished(self, code, says):
        self.pulse.run(False)
        self.say(says, "success" if code == 0 else "warning" if says.startswith("Cancelled") else "error")
        if code == 0:
            from cards import _pix
            _pix.clear()
            self.read()
        elif not says.startswith("Cancelled"):
            self.details(True)
        self.quiet(False)

    def quiet(self, on):
        """No second action while one is running."""
        for c in self.findChildren(Cards):
            c.setEnabled(not on)
        for b in getattr(self, "p_acts", []):
            try:
                b.setEnabled(not on)
            except RuntimeError:
                pass
        self.b_new.setEnabled(not on)

    def closeEvent(self, e):
        if self.runner.busy() and QMessageBox.question(self, _("still"), _("still_sub")) != QMessageBox.StandardButton.Yes:
            e.ignore()

    def reviewed(self, pkg):
        """Show the script before anything in it runs. Arch does not check what
        is in the AUR; whoever installs it is meant to."""
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            text = subprocess.run([self.store.helper, "-Gp", pkg], capture_output=True, text=True, timeout=40).stdout
        except (OSError, subprocess.TimeoutExpired):
            text = ""
        finally:
            QApplication.restoreOverrideCursor()
        dlg = QDialog(self)
        dlg.setWindowTitle(f"{pkg} - PKGBUILD")
        dlg.resize(820, 640)
        v = QVBoxLayout(dlg)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        v.addWidget(skin.Header(pkg, _("review_sub")))
        b = QVBoxLayout()
        b.setContentsMargins(20, 14, 20, 16)
        b.setSpacing(10)
        v.addLayout(b, 1)
        lines = text.splitlines()
        found = {n for n, x in enumerate(lines, 1) if WATCH.search(x) and not x.lstrip().startswith("#")}
        note = QLabel(_("review_none") if not text else _("review_found").format(len(found)) if found else _("review_clean"))
        note.setWordWrap(True)
        note.setStyleSheet(f"color:{PAL['warning' if found or not text else 'muted']};")
        b.addWidget(note)
        view = QPlainTextEdit("\n".join(f"{n:4}{' >> ' if n in found else '    '}{x}" for n, x in enumerate(lines, 1)))
        view.setReadOnly(True)
        view.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        view.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        view.setStyleSheet(skin.LOG_STYLE.replace(PAL["muted"], PAL["text"]))
        b.addWidget(view, 1)
        read = QCheckBox(_("review_ok"))
        box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        ok = box.button(QDialogButtonBox.StandardButton.Ok)
        ok.setText(_("install"))
        ok.setEnabled(False)
        read.toggled.connect(ok.setEnabled)
        box.accepted.connect(dlg.accept)
        box.rejected.connect(dlg.reject)
        b.addWidget(read)
        b.addWidget(box)
        return dlg.exec() == QDialog.DialogCode.Accepted


def main():
    if not shutil.which("pacman"):
        sys.exit("Arsenal only runs on pacman-based systems.")
    want = " ".join(a for a in sys.argv[1:] if not a.startswith("--"))
    app = QApplication(sys.argv[:1])
    if skin.handed_over("arsenal", want):
        return 0
    app.setApplicationName("Arsenal")
    app.setDesktopFileName("sudosoc-arsenal")
    skin.dress(app)
    w = Arsenal(later=True)
    skin.listen("arsenal", w, w.asked)
    skin.follow(w, lambda: [want] if want else [])
    w.show()
    if want:
        w.asked(want)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
