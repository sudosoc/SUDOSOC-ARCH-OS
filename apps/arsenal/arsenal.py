#!/usr/bin/env python3
"""SUDOSOC Arsenal — one window for every security tool on the system.

Browse a curated catalogue, search every enabled repository (BlackArch
included), and install, update or remove tools without touching a terminal.

Package sources are resolved live from pacman rather than hard-coded, so a
tool moving between the official repos, the AUR and BlackArch never turns
into a broken entry.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

try:
    from PyQt6.QtCore import Qt, QProcess, QProcessEnvironment, QSize, pyqtSignal, QTimer
    from PyQt6.QtGui import QFont, QIcon
    from PyQt6.QtWidgets import (
        QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
        QLabel, QLineEdit, QPushButton, QScrollArea, QFrame, QListWidget,
        QListWidgetItem, QPlainTextEdit, QSplitter, QMessageBox, QSizePolicy,
        QCheckBox, QDialog, QDialogButtonBox,
    )
except ImportError:
    sys.stderr.write(
        "PyQt6 is not installed.\n"
        "Install it with:  sudo pacman -S python-pyqt6\n"
    )
    sys.exit(1)

for _d in (Path(__file__).resolve().parent, Path(__file__).resolve().parent.parent / "common"):
    if (_d / "sudosoc_skin.py").exists():
        sys.path.insert(0, str(_d))
        break
import sudosoc_skin as skin  # noqa: E402
from sudosoc_skin import PAL, Plate, head_font  # noqa: E402

# Interface language. English is the default; the user flips it with the
# button in the header and the choice is remembered per user.
CONFIG_DIR = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "sudosoc"
CONFIG_FILE = CONFIG_DIR / "arsenal.conf"

TR = {
    "subtitle":      ("Security tools", "أدوات الأمن"),
    "search":        ("Search by name or package... (3 letters searches every repository)",
                      "ابحث بالاسم أو الحزمة… (اكتب 3 حروف للبحث في كل المستودعات)"),
    "update_system": ("Update system", "حدّث النظام"),
    "refresh":       ("Refresh list", "تحديث القائمة"),
    "all_tools":     ("All tools", "كل الأدوات"),
    "installed":     ("Installed", "المتنصّب"),
    "install":       ("Install", "نصّب"),
    "remove":        ("Remove", "امسح"),
    "unavailable":   ("Unavailable", "غير متاح"),
    "is_installed":  ("installed", "متنصّب"),
    "no_results":    ("No results.", "مفيش نتائج."),
    "from_repo":     ("from the {} repository", "من مستودع {}"),
    "ready":         ("SUDOSOC Arsenal ready.", "SUDOSOC Arsenal جاهز."),
    "no_blackarch":  ("Note: the BlackArch repository is not added - its tools will not appear.",
                      "ملاحظة: مستودع BlackArch مش مضاف — أدواته مش هتظهر في البحث."),
    "no_helper":     ("Note: no AUR helper (yay/paru) - AUR packages cannot be installed.",
                      "ملاحظة: مفيش مساعد AUR (yay/paru) — حزم الـ AUR مش هتتنصّب."),
    "busy_title":    ("Busy", "مشغول"),
    "busy_body":     ("Something is running. Wait for it to finish.",
                      "فيه عملية شغالة دلوقتي. استنى لحد ما تخلص."),
    "review_sub":    ("This script comes from the AUR and runs on your machine",
                      "السكريبت ده جاي من الـ AUR وهيشتغل على جهازك"),
    "review_none":   ("The script could not be downloaded, so there is nothing to read. Cancel unless you know this package.",
                      "السكريبت منزلش، فمفيش حاجة تتقري. الغي إلا لو عارف الحزمة دي."),
    "review_found":  ("{} lines are worth reading first. They are marked with >>. Many honest packages have some.",
                      "فيه {} سطر يستاهلوا القراية الأول، متعلّم عليهم بـ >>. حزم سليمة كتير فيها منهم."),
    "review_clean":  ("Nothing unusual was spotted. That is not proof that it is safe.",
                      "مفيش حاجة غريبة ظهرت. ده مش دليل إنه آمن."),
    "review_ok":     ("I have read it", "قريته"),
    "review_go":     ("Install", "نصّب"),
    "confirm_title": ("Confirm removal", "تأكيد المسح"),
    "confirm_body":  ("Remove {} ({})?\nDependencies nothing else needs go with it.",
                      "امسح {} ({})؟\nالاعتماديات اللي مش محتاجها حد هتتمسح معاه."),
    "no_helper_t":   ("No AUR helper", "مفيش مساعد AUR"),
    "no_helper_b":   ("Install yay or paru first to install AUR packages.",
                      "نصّب yay أو paru الأول عشان تقدر تنصّب حزم الـ AUR."),
    "askpass_t":     ("Password prompt missing", "ناقص askpass"),
    "askpass_b":     ("Cannot find the password helper.\nRun the command from a terminal instead.",
                      "مش لاقي أداة طلب كلمة السر.\nشغّل الأمر ده من التيرمنال بدل الواجهة."),
    "op_install":    ("Installing {}", "تنصيب {}"),
    "op_remove":     ("Removing {}", "مسح {}"),
    "op_update":     ("System update", "تحديث النظام"),
    "done":          ("done", "تمام"),
    "failed":        ("failed (code {})", "فشل (كود {})"),
    "aur_hint":      ("If that was an AUR package, try it in a terminal - it may need a PGP key confirmed.",
                      "لو دي حزمة AUR، جرّبها من التيرمنال — ساعات بتحتاج تأكيد مفتاح PGP."),
    "status":        ("showing {} | {} packages installed | BlackArch: {} | AUR helper: {}",
                      "معروض {} · متنصّب {} حزمة · BlackArch: {} · مساعد AUR: {}"),
    "available":     ("available", "متاح"),
    "not_added":     ("not added", "غير مضاف"),
    "none":          ("none", "مفيش"),
    "repo":          ("official", "رسمي"),
    "cmd_failed":    ("Could not run the command.", "فشل تشغيل الأمر."),
    "lang_btn":      ("العربية", "English"),
}


def load_lang() -> str:
    try:
        for line in CONFIG_FILE.read_text(encoding="utf-8").splitlines():
            if line.startswith("lang="):
                v = line.split("=", 1)[1].strip()
                if v in ("en", "ar"):
                    return v
    except OSError:
        pass
    return "en"


def save_lang(lang: str) -> None:
    try:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        CONFIG_FILE.write_text(f"lang={lang}\n", encoding="utf-8")
    except OSError:
        pass


LANG = load_lang()


def _(key: str) -> str:
    return TR[key][1 if LANG == "ar" else 0]


# Lines worth a second look in a recipe. Many are harmless; none should pass
# unseen.
WATCH = re.compile(
    r"\b(curl|wget|nc|ncat|base64|eval|sudo|crontab|systemctl\s+enable)\b|\bchmod\s+([ugo]*\+\w*s|[2467]\d{3})\b"
    r"|/etc/(passwd|shadow|sudoers|profile)\b|\|\s*(ba|z)?sh\b|\.onion\b|https?://\d|\bSKIP\b", re.I)

CATEGORY_ICON = {
    "__all__": "applications-all", "__installed__": "package-new", "recon": "preferences-desktop-search", "web": "internet-web-browser",
    "network": "preferences-system-network", "wireless": "network-wireless", "exploit": "tools-report-bug", "passwords": "preferences-desktop-cryptography",
    "forensics": "drive-harddisk", "reverse": "kate", "defense": "preferences-security", "hardware": "preferences-devices-cpu",
}

APP_DIR = Path(__file__).resolve().parent
CATALOG_PATHS = [
    APP_DIR / "catalog.json",
    Path("/usr/lib/sudosoc/catalog.json"),
]
ASKPASS_PATHS = [
    Path("/usr/lib/sudosoc/sudosoc-askpass"),
    APP_DIR.parent / "common/askpass.py",
]
# ----------------------------------------------------------------- palette --
OFFWHITE, LIGHTGRAY, GREEN, BORDER = PAL["text"], PAL["muted"], PAL["success"], PAL["border"]
SOURCE_COLOURS = {"repo": PAL["deep"], "aur": "#7A5C1E", "blackarch": PAL["accent"], "missing": PAL["border"]}


def source_label(src: str) -> str:
    if src == "repo":
        return _("repo")
    if src == "missing":
        return _("unavailable")
    return {"aur": "AUR", "blackarch": "BlackArch"}.get(src, src)


# -------------------------------------------------------------------- data --
@dataclass
class Tool:
    pkg: str
    name: str
    category: str
    desc_en: str = ""
    desc_ar: str = ""
    tags: list[str] = field(default_factory=list)

    @property
    def desc(self) -> str:
        return (self.desc_ar if LANG == "ar" else self.desc_en) or self.desc_en or self.desc_ar

    source: str = "missing"
    installed: bool = False
    version: str = ""


class PackageIndex:
    """One-shot snapshot of what pacman knows, so the UI never blocks."""

    def __init__(self) -> None:
        self.installed: dict[str, str] = {}
        self.available: dict[str, str] = {}   # pkg -> repo name
        self.aur_helper: str | None = None
        self.refresh()

    @staticmethod
    def _run(cmd: list[str]) -> str:
        try:
            out = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            return out.stdout
        except (OSError, subprocess.SubprocessError):
            return ""

    def refresh(self) -> None:
        self.installed.clear()
        self.available.clear()

        for line in self._run(["pacman", "-Q"]).splitlines():
            parts = line.split()
            if len(parts) >= 2:
                self.installed[parts[0]] = parts[1]

        # "repo name version [installed]" for every package in every repo.
        for line in self._run(["pacman", "-Sl"]).splitlines():
            parts = line.split()
            if len(parts) >= 2:
                self.available[parts[1]] = parts[0]

        for helper in ("yay", "paru"):
            if shutil.which(helper):
                self.aur_helper = helper
                break

    def classify(self, pkg: str) -> str:
        repo = self.available.get(pkg)
        if repo == "blackarch":
            return "blackarch"
        if repo:
            return "repo"
        if pkg in self.installed:
            return "aur"          # installed but no repo offers it
        return "aur" if self.aur_helper else "missing"

    def decorate(self, tool: Tool) -> Tool:
        tool.installed = tool.pkg in self.installed
        tool.version = self.installed.get(tool.pkg, "")
        tool.source = self.classify(tool.pkg)
        return tool

    def has_blackarch(self) -> bool:
        return "blackarch" in set(self.available.values())


def load_catalog() -> tuple[list[dict], list[Tool]]:
    for path in CATALOG_PATHS:
        if path.is_file():
            data = json.loads(path.read_text(encoding="utf-8"))
            tools = [
                Tool(
                    pkg=t["pkg"], name=t.get("name", t["pkg"]),
                    category=t.get("category", "other"),
                    desc_en=t.get("desc_en", ""), desc_ar=t.get("desc_ar", ""),
                    tags=t.get("tags", []),
                )
                for t in data.get("tools", [])
            ]
            return data.get("categories", []), tools
    return [], []


# ------------------------------------------------------------------ widgets --
class ToolCard(Plate):
    action = pyqtSignal(object, str)      # (Tool, "install" | "remove")

    def __init__(self, tool: Tool) -> None:
        super().__init__(12)
        self.tool = tool
        # Minimum (not Fixed): the description wraps, so the height has to
        # grow with the text instead of being pinned to one line.
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        self.setMinimumHeight(76)

        root = QHBoxLayout(self)
        root.setContentsMargins(16, 12, 16, 12)
        root.setSpacing(14)

        text = QVBoxLayout()
        text.setSpacing(3)

        header = QHBoxLayout()
        header.setSpacing(8)

        title = QLabel(tool.name)
        title.setFont(head_font(12.5))
        title.setStyleSheet(f"color: {OFFWHITE}; border: none;")
        header.addWidget(title)

        badge = QLabel(source_label(tool.source))
        badge.setStyleSheet(
            f"background: {SOURCE_COLOURS.get(tool.source, BORDER)};"
            f" color: {OFFWHITE}; padding: 1px 8px;"
            f" font-size: 11px; font-weight: 600; border: none;"
        )
        header.addWidget(badge)

        if tool.installed:
            # U+200E keeps the version number from being mirrored by the
            # right-to-left paragraph around it.
            state = QLabel(f"{_('is_installed')} \u200e{tool.version}".strip())
            state.setStyleSheet(
                f"color: {GREEN}; font-size: 12px; border: none;")
            header.addWidget(state)

        header.addStretch()
        text.addLayout(header)

        pkg_label = QLabel(tool.pkg)
        pkg_label.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        pkg_label.setStyleSheet(
            f"color: {LIGHTGRAY}; font-size: 12px; border: none;"
            f" font-family: '{skin.MONO}';")
        text.addWidget(pkg_label)

        if tool.desc:
            desc = QLabel(tool.desc)
            desc.setWordWrap(True)
            desc.setStyleSheet(f"color: {LIGHTGRAY}; border: none;")
            text.addWidget(desc)

        root.addLayout(text, 1)

        self.button = QPushButton()
        self.button.setFixedWidth(116)
        if tool.installed:
            self.button.setText(_("remove"))
            self.button.clicked.connect(lambda: self.action.emit(self.tool, "remove"))
        elif tool.source == "missing":
            self.button.setText(_("unavailable"))
            self.button.setEnabled(False)
        else:
            self.button.setText(_("install"))
            self.button.setDefault(True)
            self.button.clicked.connect(lambda: self.action.emit(self.tool, "install"))
        root.addWidget(self.button, 0, Qt.AlignmentFlag.AlignVCenter)


class Arsenal(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("SUDOSOC Arsenal")
        self.resize(1120, 760)

        self.setWindowIcon(QIcon.fromTheme("sudosoc-arsenal"))

        self.index = PackageIndex()
        self.categories, self.tools = load_catalog()
        for t in self.tools:
            self.index.decorate(t)

        self.process: QProcess | None = None
        self.cards: list[ToolCard] = []

        self._build_ui()
        self._populate_categories()
        self._render()
        self._log_banner()

    # ------------------------------------------------------------- layout --
    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        outer = QVBoxLayout(central)
        outer.setContentsMargins(0, 0, 0, 10)
        outer.setSpacing(10)

        outer.addWidget(self._build_header())

        splitter = QSplitter(Qt.Orientation.Vertical)

        body = QWidget()
        body_layout = QHBoxLayout(body)
        body_layout.setContentsMargins(12, 0, 6, 0)
        body_layout.setSpacing(12)

        self.category_list = QListWidget()
        self.category_list.setFixedWidth(256)
        self.category_list.setIconSize(QSize(24, 24))
        self.category_list.setFrameShape(QFrame.Shape.NoFrame)
        self.category_list.currentRowChanged.connect(lambda _: self._render())
        body_layout.addWidget(self.category_list)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.card_host = QWidget()
        self.card_layout = QVBoxLayout(self.card_host)
        self.card_layout.setContentsMargins(0, 0, 8, 0)
        self.card_layout.setSpacing(8)
        self.card_layout.addStretch()
        self.scroll.setWidget(self.card_host)
        body_layout.addWidget(self.scroll, 1)

        splitter.addWidget(body)

        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMinimumHeight(80)
        self.log.setFrameShape(QFrame.Shape.NoFrame)
        self.log.setStyleSheet(skin.LOG_STYLE)
        # Command output is Latin and must not be mirrored by the RTL window.
        self.log.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        splitter.addWidget(self.log)
        splitter.setSizes([640, 110])

        outer.addWidget(splitter, 1)

        self.status = QLabel()
        self.status.setStyleSheet(f"color: {LIGHTGRAY}; font-size: 12px; padding: 0 22px;")
        outer.addWidget(self.status)

    def _build_header(self) -> QWidget:
        bar = skin.Header("Arsenal", _("subtitle"))
        header = bar.h
        header.addSpacing(18)

        self.search = QLineEdit()
        self.search.setPlaceholderText(_("search"))
        self.search.textChanged.connect(self._on_search)
        header.addWidget(self.search, 1)

        self.update_btn = QPushButton(_("update_system"))
        self.update_btn.clicked.connect(self._system_update)
        header.addWidget(self.update_btn)

        self.refresh_btn = QPushButton(_("refresh"))
        self.refresh_btn.clicked.connect(self._refresh_index)
        header.addWidget(self.refresh_btn)

        self.lang_btn = QPushButton(_("lang_btn"))
        self.lang_btn.setToolTip("English / العربية")
        self.lang_btn.setMinimumWidth(84)
        self.lang_btn.clicked.connect(self._toggle_language)
        header.addWidget(self.lang_btn)

        return bar

    def _toggle_language(self) -> None:
        """Flip the interface language and rebuild the window in place."""
        global LANG
        LANG = "ar" if LANG == "en" else "en"
        save_lang(LANG)

        app = QApplication.instance()
        if app is not None:
            app.setLayoutDirection(
                Qt.LayoutDirection.RightToLeft if LANG == "ar"
                else Qt.LayoutDirection.LeftToRight)

        # Keep what the user was looking at across the rebuild.
        row, query = self.category_list.currentRow(), self.search.text()
        log = self.log.toPlainText()

        self._build_ui()
        self._populate_categories()
        if 0 <= row < self.category_list.count():
            self.category_list.setCurrentRow(row)
        self.search.setText(query)
        self.log.setPlainText(log)
        self._render()

    def _populate_categories(self) -> None:
        self.category_list.clear()
        counts = {}
        for t in self.tools:
            counts[t.category] = counts.get(t.category, 0) + 1
        installed = sum(1 for t in self.tools if t.installed)

        entries = [
            ("__all__", f"{_('all_tools')} ({len(self.tools)})"),
            ("__installed__", f"{_('installed')} ({installed})"),
        ]
        key = "name_ar" if LANG == "ar" else "name_en"
        for cat in self.categories:
            n = counts.get(cat["id"], 0)
            if n:
                entries.append((cat["id"], f"{cat.get(key, cat['id'])} ({n})"))

        for key, label in entries:
            item = QListWidgetItem(QIcon.fromTheme(CATEGORY_ICON.get(key, "applications-other")), label)
            item.setData(Qt.ItemDataRole.UserRole, key)
            self.category_list.addItem(item)
        self.category_list.setCurrentRow(0)

    # ------------------------------------------------------------ rendering --
    def _current_category(self) -> str:
        item = self.category_list.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item else "__all__"

    def _visible_tools(self) -> list[Tool]:
        query = self.search.text().strip().lower()
        cat = self._current_category()

        if query and len(query) >= 3:
            known = {t.pkg for t in self.tools}
            results = [
                t for t in self.tools
                if query in t.pkg.lower() or query in t.name.lower()
                or query in t.desc.lower()
                or any(query in tag.lower() for tag in t.tags)
            ]
            # Reach past the catalogue into every enabled repository.
            extra = []
            for pkg, repo in self.index.available.items():
                if len(extra) >= 120:
                    break
                if pkg in known or query not in pkg.lower():
                    continue
                extra.append(self.index.decorate(
                    Tool(pkg=pkg, name=pkg, category="__repo__",
                         desc_en=_("from_repo").format(repo),
                         desc_ar=_("from_repo").format(repo))))
            return results + sorted(extra, key=lambda t: t.pkg)

        pool = self.tools
        if cat == "__installed__":
            pool = [t for t in pool if t.installed]
        elif cat != "__all__":
            pool = [t for t in pool if t.category == cat]
        if query:
            pool = [t for t in pool if query in t.pkg.lower() or query in t.name.lower()]
        return pool

    def _render(self) -> None:
        while self.card_layout.count() > 1:
            item = self.card_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.cards.clear()

        tools = self._visible_tools()
        for tool in tools:
            card = ToolCard(tool)
            card.action.connect(self._on_action)
            self.card_layout.insertWidget(self.card_layout.count() - 1, card)
            self.cards.append(card)

        if not tools:
            empty = QLabel(_("no_results"))
            empty.setStyleSheet(f"color: {LIGHTGRAY}; padding: 30px;")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.card_layout.insertWidget(self.card_layout.count() - 1, empty)

        ba = _("available") if self.index.has_blackarch() else _("not_added")
        helper = self.index.aur_helper or _("none")
        self.status.setText(_("status").format(
            len(tools), len(self.index.installed), ba, helper))

    def _on_search(self) -> None:
        if hasattr(self, "_search_timer"):
            self._search_timer.stop()
        self._search_timer = QTimer(self)
        self._search_timer.setSingleShot(True)
        self._search_timer.timeout.connect(self._render)
        self._search_timer.start(220)

    # ------------------------------------------------------------ commands --
    def _log_banner(self) -> None:
        self.log.appendPlainText(_("ready"))
        if not self.index.has_blackarch():
            self.log.appendPlainText(_("no_blackarch"))
        if not self.index.aur_helper:
            self.log.appendPlainText(_("no_helper"))

    def _askpass(self) -> str | None:
        for path in ASKPASS_PATHS:
            if path.is_file() and os.access(path, os.X_OK):
                return str(path)
        return None

    def _busy(self, busy: bool) -> None:
        self.update_btn.setEnabled(not busy)
        self.refresh_btn.setEnabled(not busy)
        for card in self.cards:
            card.button.setEnabled(not busy and card.tool.source != "missing")

    def _on_action(self, tool: Tool, action: str) -> None:
        if self.process is not None:
            QMessageBox.information(self, _("busy_title"), _("busy_body"))
            return

        if action == "remove":
            confirm = QMessageBox.question(
                self, _("confirm_title"),
                _("confirm_body").format(tool.name, tool.pkg),
            )
            if confirm != QMessageBox.StandardButton.Yes:
                return
            cmd = ["sudo", "-A", "--", "pacman", "-Rns", "--noconfirm", tool.pkg]
        elif tool.source == "aur":
            helper = self.index.aur_helper
            if not helper:
                QMessageBox.warning(self, _("no_helper_t"), _("no_helper_b"))
                return
            if not self._reviewed(helper, tool):
                return
            cmd = [helper, "-S", "--needed", "--noconfirm",
                   "--sudoflags", "-A", tool.pkg]
        else:
            cmd = ["sudo", "-A", "--", "pacman", "-S", "--needed", "--noconfirm", tool.pkg]

        label = (_("op_remove") if action == "remove" else _("op_install")).format(tool.pkg)
        self._run(cmd, label)

    def _system_update(self) -> None:
        if self.process is not None:
            return
        # One place updates the system: it reads the news and takes a snapshot.
        QProcess.startDetached("sudosoc-settings", ["Updates"])

    def _reviewed(self, helper: str, tool: Tool) -> bool:
        """Show the recipe before anything in it runs.

        An AUR package is a script written by anyone. Arch does not check it;
        whoever installs it is meant to."""
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            text = subprocess.run([helper, "-Gp", tool.pkg], capture_output=True, text=True, timeout=40).stdout
        except (OSError, subprocess.TimeoutExpired):
            text = ""
        finally:
            QApplication.restoreOverrideCursor()
        dlg = QDialog(self)
        dlg.setWindowTitle(f"{tool.pkg} - PKGBUILD")
        dlg.resize(820, 640)
        v = QVBoxLayout(dlg)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        v.addWidget(skin.Header(tool.pkg, _("review_sub")))
        b = QVBoxLayout()
        b.setContentsMargins(20, 14, 20, 16)
        b.setSpacing(10)
        v.addLayout(b, 1)
        found = [(n, line.strip()) for n, line in enumerate(text.splitlines(), 1) if WATCH.search(line) and not line.lstrip().startswith("#")]
        note = QLabel(_("review_none") if not text else _("review_found").format(len(found)) if found else _("review_clean"))
        note.setWordWrap(True)
        note.setStyleSheet(f"color:{skin.PAL['warning' if found or not text else 'muted']};")
        b.addWidget(note)
        view = QPlainTextEdit("\n".join(f"{n:4}{' >> ' if any(n == f for f, _l in found) else '    '}{x}" for n, x in enumerate(text.splitlines(), 1)))
        view.setReadOnly(True)
        view.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        view.setStyleSheet(skin.LOG_STYLE.replace(skin.PAL["muted"], skin.PAL["text"]))
        b.addWidget(view, 1)
        read = QCheckBox(_("review_ok"))
        box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        ok = box.button(QDialogButtonBox.StandardButton.Ok)
        ok.setText(_("review_go"))
        ok.setEnabled(False)
        read.toggled.connect(ok.setEnabled)
        box.accepted.connect(dlg.accept)
        box.rejected.connect(dlg.reject)
        b.addWidget(read)
        b.addWidget(box)
        return dlg.exec() == QDialog.DialogCode.Accepted

    def _run(self, cmd: list[str], label: str) -> None:
        askpass = self._askpass()
        if not askpass:
            QMessageBox.critical(self, _("askpass_t"), _("askpass_b"))
            return

        self.log.appendPlainText(f"\n── {label} ───────────────")
        self.log.appendPlainText("$ " + " ".join(cmd))

        env = QProcessEnvironment.systemEnvironment()
        env.insert("SUDO_ASKPASS", askpass)
        env.insert("LC_ALL", "C")

        self.process = QProcess(self)
        self.process.setProcessEnvironment(env)
        self.process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.process.readyReadStandardOutput.connect(self._drain)
        self.process.finished.connect(lambda code, _s: self._finished(code, label))
        self.process.errorOccurred.connect(
            lambda _e: self.log.appendPlainText(_("cmd_failed")))

        self._busy(True)
        self.process.start(cmd[0], cmd[1:])

    def _drain(self) -> None:
        if not self.process:
            return
        chunk = bytes(self.process.readAllStandardOutput()).decode("utf-8", "replace")
        for line in chunk.splitlines():
            if line.strip():
                self.log.appendPlainText(line.rstrip())
        self.log.verticalScrollBar().setValue(self.log.verticalScrollBar().maximum())

    def _finished(self, code: int, label: str) -> None:
        self.process = None
        if code == 0:
            self.log.appendPlainText(f"[ok] {label} - {_('done')}")
        else:
            self.log.appendPlainText(f"[x]  {label} - {_('failed').format(code)}")
            self.log.appendPlainText(_("aur_hint"))
        self._refresh_index()

    def _refresh_index(self) -> None:
        self.index.refresh()
        for tool in self.tools:
            self.index.decorate(tool)
        row = self.category_list.currentRow()
        self._populate_categories()
        if 0 <= row < self.category_list.count():
            self.category_list.setCurrentRow(row)
        self._render()
        self._busy(False)


def main() -> int:
    if not shutil.which("pacman"):
        sys.stderr.write("Arsenal only runs on pacman-based systems.\n")
        return 1
    app = QApplication(sys.argv)
    app.setApplicationName("SUDOSOC Arsenal")
    app.setDesktopFileName("sudosoc-arsenal")
    skin.dress(app)
    app.setLayoutDirection(
        Qt.LayoutDirection.RightToLeft if LANG == "ar"
        else Qt.LayoutDirection.LeftToRight)
    window = Arsenal()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
