#!/usr/bin/env python3
"""SUDOSOC askpass — a graphical password prompt for sudo.

sudo runs this when SUDO_ASKPASS points at it and it is invoked with -A.
The password is written to stdout and goes straight into sudo's stdin;
nothing is stored, logged or kept in a variable past the call.
"""
import getpass
import sys

try:
    from PyQt6.QtWidgets import (
        QApplication, QDialog, QVBoxLayout, QLabel, QLineEdit, QDialogButtonBox,
    )
    from PyQt6.QtCore import Qt
except ImportError:
    sys.stderr.write("PyQt6 is required for the graphical password prompt.\n")
    sys.exit(1)

from pathlib import Path  # noqa: E402

for _d in (Path("/usr/lib/sudosoc"), Path(__file__).resolve().parent):
    if (_d / "sudosoc_skin.py").exists():
        sys.path.insert(0, str(_d))
        break
import sudosoc_skin as skin  # noqa: E402


def main() -> int:
    app = QApplication(sys.argv)
    skin.dress(app)

    asked = sys.argv[1] if len(sys.argv) > 1 else ""
    prompt = f"Password for {getpass.getuser()}" if not asked or asked.startswith("[sudo]") else asked

    dlg = QDialog()
    dlg.setWindowTitle("Administrator access")
    dlg.setMinimumWidth(380)
    dlg.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)

    layout = QVBoxLayout(dlg)
    layout.setContentsMargins(0, 0, 0, 18)
    layout.setSpacing(12)
    layout.addWidget(skin.Header("Administrator access", "This change affects the whole system"))

    inner = QVBoxLayout()
    inner.setContentsMargins(22, 6, 22, 0)
    layout.addLayout(inner)
    inner.addWidget(QLabel(prompt))

    field = QLineEdit()
    field.setEchoMode(QLineEdit.EchoMode.Password)
    inner.addWidget(field)

    buttons = QDialogButtonBox(
        QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
    )
    ok = buttons.button(QDialogButtonBox.StandardButton.Ok)
    ok.setText("Continue")
    # An empty answer makes sudo give up with a message about no password
    # being provided, so it cannot be sent.
    ok.setEnabled(False)
    field.textChanged.connect(lambda t: ok.setEnabled(bool(t)))
    buttons.accepted.connect(dlg.accept)
    buttons.rejected.connect(dlg.reject)
    inner.addWidget(buttons)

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
