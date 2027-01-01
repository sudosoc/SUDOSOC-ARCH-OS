#!/usr/bin/env python3
"""SUDOSOC askpass - a graphical password prompt for sudo.

sudo runs this when SUDO_ASKPASS points at it and it is invoked with -A.
The password is written to stdout and goes straight into sudo's stdin;
nothing is stored, logged or kept in a variable past the call.

sudo says "try again" where nobody sees it, and runs this a second time. So a
second time for the same sudo is told from a first one, and says why it is there.
"""
import getpass
import json
import os
import subprocess
import sys
from pathlib import Path

try:
    from PyQt6.QtCore import QEvent, QObject, Qt
    from PyQt6.QtWidgets import QApplication, QDialog, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout
except ImportError:
    sys.stderr.write("PyQt6 is required for the graphical password prompt.\n")
    sys.exit(1)

for _d in (Path("/usr/lib/sudosoc"), Path(__file__).resolve().parent):
    if (_d / "sudosoc_skin.py").exists():
        sys.path.insert(0, str(_d))
        break
import sudosoc_skin as skin  # noqa: E402


def again():
    """How often this same sudo has asked already."""
    run = Path(os.environ.get("XDG_RUNTIME_DIR") or "/nonexistent")
    try:
        born = Path(f"/proc/{os.getppid()}/stat").read_text().rsplit(")", 1)[1].split()[19]
        f = run / "sudosoc-asked"
        who = f"{os.getppid()}-{born}"
        last, n = (f.read_text().split() + ["", "0"])[:2] if f.exists() else ("", "0")
        n = int(n) + 1 if last == who else 0
        f.write_text(f"{who} {n}")
        return n
    except (OSError, ValueError, IndexError):
        return 0


def layout():
    """The language the keyboard writes in, if there is more than one."""
    def ask(m):
        r = subprocess.run(["busctl", "--user", "--json=short", "call", "org.kde.keyboard", "/Layouts", "org.kde.KeyboardLayouts", m], capture_output=True, text=True, timeout=1)
        return json.loads(r.stdout)["data"][0]
    try:
        every = ask("getLayoutsList")
        return every[ask("getLayout")][2] if len(every) > 1 else ""
    except (OSError, ValueError, KeyError, IndexError, subprocess.TimeoutExpired):
        return ""


class Keys(QObject):
    """Caps Lock can only be told from what it does to a letter."""

    def __init__(self, tell):
        super().__init__()
        self.tell = tell

    def eventFilter(self, o, e):
        if e.type() == QEvent.Type.KeyPress and e.text().isalpha() and e.text().lower() != e.text().upper():
            shift = bool(e.modifiers() & Qt.KeyboardModifier.ShiftModifier)
            self.tell(e.text().isupper() != shift)
        return False


def main() -> int:
    app = QApplication(sys.argv)
    skin.dress(app)
    asked = sys.argv[1] if len(sys.argv) > 1 else ""
    prompt = f"Password for {getpass.getuser()}" if not asked or asked.startswith("[sudo]") else asked
    tries, why = again(), os.environ.get("SUDOSOC_ASKS_FOR", "").strip().rstrip(".")

    dlg = QDialog()
    dlg.setWindowTitle("Administrator access")
    dlg.setMinimumWidth(420)
    dlg.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
    v = QVBoxLayout(dlg)
    v.setContentsMargins(0, 0, 0, 18)
    v.setSpacing(12)
    v.addWidget(skin.Header("Administrator access", why or "This change affects the whole system"))
    inner = QVBoxLayout()
    inner.setContentsMargins(22, 6, 22, 0)
    inner.setSpacing(10)
    v.addLayout(inner)
    if tries:
        wrong = QLabel("That was not the right password. Try again.")
        wrong.setStyleSheet(f"color:{skin.PAL['error']}")
        inner.addWidget(wrong)
    lang = layout()
    top = QHBoxLayout()
    top.addWidget(QLabel(prompt), 1)
    if lang:
        top.addWidget(skin.muted(lang) if hasattr(skin, "muted") else QLabel(lang))
    inner.addLayout(top)

    field = QLineEdit()
    field.setEchoMode(QLineEdit.EchoMode.Password)
    field.setAccessibleName(prompt)
    inner.addWidget(field)
    caps = QLabel("Caps Lock is on")
    caps.setStyleSheet(f"color:{skin.PAL['warning']}")
    caps.setVisible(False)
    inner.addWidget(caps)
    keys = Keys(caps.setVisible)
    field.installEventFilter(keys)

    row = QHBoxLayout()
    show = QPushButton("Show")
    show.setCheckable(True)
    show.setAutoDefault(False)
    show.toggled.connect(lambda on: (field.setEchoMode(QLineEdit.EchoMode.Normal if on else QLineEdit.EchoMode.Password), show.setText("Hide" if on else "Show"), field.setFocus()))
    cancel, ok = QPushButton("Cancel"), QPushButton("Continue")
    cancel.setAutoDefault(False)
    ok.setDefault(True)
    skin.first(ok)
    # An empty answer makes sudo give up with a message about no password
    # being provided, so it cannot be sent.
    ok.setEnabled(False)
    field.textChanged.connect(lambda t: ok.setEnabled(bool(t)))
    ok.clicked.connect(dlg.accept)
    cancel.clicked.connect(dlg.reject)
    row.addWidget(show)
    row.addStretch(1)
    row.addWidget(cancel)
    row.addWidget(ok)
    inner.addLayout(row)

    field.setFocus()
    dlg.show()
    dlg.raise_()
    dlg.activateWindow()
    if dlg.exec() != QDialog.DialogCode.Accepted:
        return 1
    sys.stdout.write(field.text() + "\n")
    sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
