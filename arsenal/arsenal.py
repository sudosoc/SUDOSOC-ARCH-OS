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
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

try:
    from PyQt6.QtCore import Qt, QProcess, QProcessEnvironment, pyqtSignal, QTimer
    from PyQt6.QtGui import QFont, QIcon
    from PyQt6.QtWidgets import (
        QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
        QLabel, QLineEdit, QPushButton, QScrollArea, QFrame, QListWidget,
        QListWidgetItem, QPlainTextEdit, QSplitter, QMessageBox, QSizePolicy,
    )
except ImportError:
    sys.stderr.write(
        "PyQt6 مش متنصّب.\n"
        "نصّبه بـ:  sudo pacman -S python-pyqt6\n"
    )
    sys.exit(1)

APP_DIR = Path(__file__).resolve().parent
CATALOG_PATHS = [
    APP_DIR / "catalog.json",
    Path("/usr/lib/sudosoc/catalog.json"),
]
ASKPASS_PATHS = [
    Path("/usr/lib/sudosoc/sudosoc-askpass"),
    APP_DIR / "askpass.py",
]
LOGO_PATHS = [
    Path("/usr/lib/sudosoc/logo.svg"),
    APP_DIR / "logo.svg",
]

# ----------------------------------------------------------------- palette --
BLACK = "#0A0A0A"
PANEL = "#141414"
RAISED = "#1A1A1A"
BORDER = "#242424"
OFFWHITE = "#E8E6E3"
LIGHTGRAY = "#8A8A8A"
NAVY = "#2A5894"
BLOOD = "#8B1A26"
GREEN = "#6A9955"

SOURCE_COLOURS = {
    "repo": NAVY,
    "aur": "#7A5C1E",
    "blackarch": BLOOD,
    "missing": "#3A3A3A",
}
SOURCE_LABELS = {
    "repo": "رسمي",
    "aur": "AUR",
    "blackarch": "BlackArch",
    "missing": "غير متاح",
}

STYLE = f"""
QMainWindow, QWidget {{ background: {BLACK}; color: {OFFWHITE};
    font-family: "Noto Sans", "Segoe UI", sans-serif; font-size: 13px; }}
QLineEdit {{ background: {PANEL}; border: 1px solid {BORDER};
    border-radius: 8px; padding: 9px 12px; color: {OFFWHITE}; font-size: 14px; }}
QLineEdit:focus {{ border: 1px solid {NAVY}; }}
QListWidget {{ background: {PANEL}; border: 1px solid {BORDER};
    border-radius: 8px; padding: 6px; outline: none; }}
QListWidget::item {{ padding: 9px 12px; border-radius: 6px; color: {LIGHTGRAY}; }}
QListWidget::item:selected {{ background: {NAVY}; color: {OFFWHITE}; }}
QListWidget::item:hover:!selected {{ background: {RAISED}; color: {OFFWHITE}; }}
QPushButton {{ background: {RAISED}; border: 1px solid {BORDER};
    border-radius: 6px; padding: 6px 14px; color: {OFFWHITE}; }}
QPushButton:hover {{ border: 1px solid {NAVY}; }}
QPushButton:disabled {{ color: #4A4A4A; border-color: #1C1C1C; }}
QPushButton#install {{ background: {NAVY}; border-color: {NAVY}; }}
QPushButton#remove  {{ background: {BLOOD}; border-color: {BLOOD}; }}
QPlainTextEdit {{ background: {PANEL}; border: 1px solid {BORDER};
    border-radius: 8px; color: {LIGHTGRAY};
    font-family: "JetBrains Mono", "DejaVu Sans Mono", monospace; font-size: 12px; }}
QScrollArea {{ border: none; }}
QScrollBar:vertical {{ background: {BLACK}; width: 10px; margin: 0; }}
QScrollBar::handle:vertical {{ background: {BORDER}; border-radius: 5px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: {NAVY}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
QSplitter::handle {{ background: {BORDER}; height: 1px; }}
"""


# -------------------------------------------------------------------- data --
@dataclass
class Tool:
    pkg: str
    name: str
    category: str
    desc: str
    tags: list[str] = field(default_factory=list)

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
                    desc=t.get("desc", ""), tags=t.get("tags", []),
                )
                for t in data.get("tools", [])
            ]
            return data.get("categories", []), tools
    return [], []


# ------------------------------------------------------------------ widgets --
class ToolCard(QFrame):
    action = pyqtSignal(object, str)      # (Tool, "install" | "remove")

    def __init__(self, tool: Tool) -> None:
        super().__init__()
        self.tool = tool
        self.setStyleSheet(
            f"QFrame {{ background: {PANEL}; border: 1px solid {BORDER};"
            f" border-radius: 10px; }}"
            f"QFrame:hover {{ border: 1px solid #303030; }}"
        )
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
        f = QFont(); f.setBold(True); f.setPointSize(11)
        title.setFont(f)
        title.setStyleSheet(f"color: {OFFWHITE}; border: none;")
        header.addWidget(title)

        badge = QLabel(SOURCE_LABELS.get(tool.source, tool.source))
        badge.setStyleSheet(
            f"background: {SOURCE_COLOURS.get(tool.source, BORDER)};"
            f" color: {OFFWHITE}; border-radius: 4px; padding: 1px 7px;"
            f" font-size: 10px; border: none;"
        )
        header.addWidget(badge)

        if tool.installed:
            # U+200E keeps the version number from being mirrored by the
            # right-to-left paragraph around it.
            state = QLabel(f"متنصّب \u200e{tool.version}".strip())
            state.setStyleSheet(
                f"color: {GREEN}; font-size: 10px; border: none;")
            header.addWidget(state)

        header.addStretch()
        text.addLayout(header)

        pkg_label = QLabel(tool.pkg)
        pkg_label.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        pkg_label.setStyleSheet(
            f"color: {LIGHTGRAY}; font-size: 10px; border: none;"
            f" font-family: monospace;")
        text.addWidget(pkg_label)

        if tool.desc:
            desc = QLabel(tool.desc)
            desc.setWordWrap(True)
            desc.setStyleSheet(f"color: {LIGHTGRAY}; border: none;")
            text.addWidget(desc)

        root.addLayout(text, 1)

        self.button = QPushButton()
        self.button.setFixedWidth(96)
        if tool.installed:
            self.button.setText("امسح")
            self.button.setObjectName("remove")
            self.button.clicked.connect(lambda: self.action.emit(self.tool, "remove"))
        elif tool.source == "missing":
            self.button.setText("غير متاح")
            self.button.setEnabled(False)
        else:
            self.button.setText("نصّب")
            self.button.setObjectName("install")
            self.button.clicked.connect(lambda: self.action.emit(self.tool, "install"))
        root.addWidget(self.button, 0, Qt.AlignmentFlag.AlignVCenter)


class Arsenal(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("SUDOSOC Arsenal")
        self.resize(1120, 760)
        self.setStyleSheet(STYLE)

        for logo in LOGO_PATHS:
            if logo.is_file():
                self.setWindowIcon(QIcon(str(logo)))
                break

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
        outer.setContentsMargins(16, 14, 16, 14)
        outer.setSpacing(12)

        outer.addLayout(self._build_header())

        splitter = QSplitter(Qt.Orientation.Vertical)

        body = QWidget()
        body_layout = QHBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(12)

        self.category_list = QListWidget()
        self.category_list.setFixedWidth(220)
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
        self.log.setMinimumHeight(110)
        # Command output is Latin and must not be mirrored by the RTL window.
        self.log.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        splitter.addWidget(self.log)
        splitter.setSizes([560, 170])

        outer.addWidget(splitter, 1)

        self.status = QLabel()
        self.status.setStyleSheet(f"color: {LIGHTGRAY}; font-size: 11px;")
        outer.addWidget(self.status)

    def _build_header(self) -> QHBoxLayout:
        header = QHBoxLayout()
        header.setSpacing(10)

        title = QLabel("ARSENAL")
        f = QFont(); f.setBold(True); f.setPointSize(16)
        title.setFont(f)
        title.setStyleSheet(f"color: {BLOOD};")
        header.addWidget(title)

        sub = QLabel("أدوات الأمن")
        sub.setStyleSheet(f"color: {LIGHTGRAY};")
        header.addWidget(sub)
        header.addSpacing(16)

        self.search = QLineEdit()
        self.search.setPlaceholderText("ابحث بالاسم أو الحزمة… (اكتب 3 حروف للبحث في كل المستودعات)")
        self.search.textChanged.connect(self._on_search)
        header.addWidget(self.search, 1)

        self.update_btn = QPushButton("حدّث النظام")
        self.update_btn.clicked.connect(self._system_update)
        header.addWidget(self.update_btn)

        self.refresh_btn = QPushButton("تحديث القائمة")
        self.refresh_btn.clicked.connect(self._refresh_index)
        header.addWidget(self.refresh_btn)

        return header

    def _populate_categories(self) -> None:
        self.category_list.clear()
        counts = {}
        for t in self.tools:
            counts[t.category] = counts.get(t.category, 0) + 1
        installed = sum(1 for t in self.tools if t.installed)

        entries = [
            ("__all__", f"كل الأدوات ({len(self.tools)})"),
            ("__installed__", f"المتنصّب ({installed})"),
        ]
        for cat in self.categories:
            n = counts.get(cat["id"], 0)
            if n:
                entries.append((cat["id"], f"{cat.get('name_ar', cat['id'])} ({n})"))

        for key, label in entries:
            item = QListWidgetItem(label)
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
                         desc=f"من مستودع {repo}")))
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
            empty = QLabel("مفيش نتائج.")
            empty.setStyleSheet(f"color: {LIGHTGRAY}; padding: 30px;")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.card_layout.insertWidget(self.card_layout.count() - 1, empty)

        ba = "متاح" if self.index.has_blackarch() else "غير مضاف"
        helper = self.index.aur_helper or "مفيش"
        self.status.setText(
            f"معروض {len(tools)} · متنصّب {len(self.index.installed)} حزمة · "
            f"BlackArch: {ba} · مساعد AUR: {helper}"
        )

    def _on_search(self) -> None:
        if hasattr(self, "_search_timer"):
            self._search_timer.stop()
        self._search_timer = QTimer(self)
        self._search_timer.setSingleShot(True)
        self._search_timer.timeout.connect(self._render)
        self._search_timer.start(220)

    # ------------------------------------------------------------ commands --
    def _log_banner(self) -> None:
        self.log.appendPlainText("SUDOSOC Arsenal جاهز.")
        if not self.index.has_blackarch():
            self.log.appendPlainText(
                "ملاحظة: مستودع BlackArch مش مضاف — أدواته مش هتظهر في البحث.")
        if not self.index.aur_helper:
            self.log.appendPlainText(
                "ملاحظة: مفيش مساعد AUR (yay/paru) — حزم الـ AUR مش هتتنصّب.")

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
            QMessageBox.information(self, "مشغول", "فيه عملية شغالة دلوقتي. استنى لحد ما تخلص.")
            return

        if action == "remove":
            confirm = QMessageBox.question(
                self, "تأكيد المسح",
                f"امسح {tool.name} ({tool.pkg})؟\nالاعتماديات اللي مش محتاجها حد هتتمسح معاه.",
            )
            if confirm != QMessageBox.StandardButton.Yes:
                return
            cmd = ["sudo", "-A", "--", "pacman", "-Rns", "--noconfirm", tool.pkg]
        elif tool.source == "aur":
            helper = self.index.aur_helper
            if not helper:
                QMessageBox.warning(self, "مفيش مساعد AUR",
                                    "نصّب yay أو paru الأول عشان تقدر تنصّب حزم الـ AUR.")
                return
            cmd = [helper, "-S", "--needed", "--noconfirm",
                   "--sudoflags", "-A", tool.pkg]
        else:
            cmd = ["sudo", "-A", "--", "pacman", "-S", "--needed", "--noconfirm", tool.pkg]

        self._run(cmd, f"{'مسح' if action == 'remove' else 'تنصيب'} {tool.pkg}")

    def _system_update(self) -> None:
        if self.process is not None:
            return
        self._run(["sudo", "-A", "--", "pacman", "-Syu", "--noconfirm"], "تحديث النظام")

    def _run(self, cmd: list[str], label: str) -> None:
        askpass = self._askpass()
        if not askpass:
            QMessageBox.critical(
                self, "ناقص askpass",
                "مش لاقي أداة طلب كلمة السر.\n"
                "شغّل الأمر ده من التيرمنال بدل الواجهة.")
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
            lambda _e: self.log.appendPlainText("فشل تشغيل الأمر."))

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
            self.log.appendPlainText(f"✔ {label} — تمام")
        else:
            self.log.appendPlainText(f"✘ {label} — فشل (كود {code})")
            self.log.appendPlainText(
                "لو دي حزمة AUR، جرّبها من التيرمنال — ساعات بتحتاج تأكيد مفتاح PGP.")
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
        sys.stderr.write("Arsenal بيشتغل على أنظمة pacman بس.\n")
        return 1
    app = QApplication(sys.argv)
    app.setApplicationName("SUDOSOC Arsenal")
    app.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    window = Arsenal()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
