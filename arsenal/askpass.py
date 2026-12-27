#!/usr/bin/env python3
"""SUDOSOC askpass — a graphical password prompt for sudo.

sudo runs this when SUDO_ASKPASS points at it and it is invoked with -A.
The password is written to stdout and goes straight into sudo's stdin;
nothing is stored, logged or kept in a variable past the call.
"""
import sys

try:
    from PyQt6.QtWidgets import (
        QApplication, QDialog, QVBoxLayout, QLabel, QLineEdit, QDialogButtonBox,
    )
    from PyQt6.QtCore import Qt
except ImportError:
    sys.stderr.write("PyQt6 is required for the graphical password prompt.\n")
    sys.exit(1)

STYLE = """
QDialog { background: #0A0A0A; }
QLabel  { color: #E8E6E3; font-size: 13px; }
QLineEdit {
    background: #141414; color: #E8E6E3;
    border: 1px solid #242424; border-radius: 6px;
    padding: 8px; font-size: 13px;
}
QLineEdit:focus { border: 1px solid #2A5894; }
QPushButton {
    background: #1A1A1A; color: #E8E6E3;
    border: 1px solid #242424; border-radius: 6px;
    padding: 6px 18px;
}
QPushButton:hover   { border: 1px solid #2A5894; }
QPushButton:default { background: #2A5894; border: 1px solid #2A5894; }
"""


def main() -> int:
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLE)

    prompt = sys.argv[1] if len(sys.argv) > 1 else "كلمة سر المستخدم:"

    dlg = QDialog()
    dlg.setWindowTitle("SUDOSOC Arsenal")
    dlg.setMinimumWidth(380)
    dlg.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)

    layout = QVBoxLayout(dlg)
    layout.setContentsMargins(20, 20, 20, 16)
    layout.setSpacing(12)

    layout.addWidget(QLabel(prompt))

    field = QLineEdit()
    field.setEchoMode(QLineEdit.EchoMode.Password)
    layout.addWidget(field)

    buttons = QDialogButtonBox(
        QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
    )
    buttons.accepted.connect(dlg.accept)
    buttons.rejected.connect(dlg.reject)
    layout.addWidget(buttons)

    field.returnPressed.connect(dlg.accept)
    field.setFocus()

    if dlg.exec() != QDialog.DialogCode.Accepted:
        return 1

    sys.stdout.write(field.text() + "\n")
    sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
