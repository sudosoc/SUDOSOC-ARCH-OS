import grp
import os
import pwd
import re

from PyQt6.QtCore import QEvent, Qt
from PyQt6.QtWidgets import QCheckBox, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QVBoxLayout, QWidget

from parts import Page, button, rule
from sudosoc_skin import PAL, head_font, muted

from .picture import Chooser, current, show_face, use


def people():
    l = [u for u in pwd.getpwall() if 1000 <= u.pw_uid < 60000 and not u.pw_shell.endswith(("nologin", "false"))]
    return sorted(l, key=lambda u: (u.pw_uid != os.getuid(), u.pw_name))


def admins():
    try:
        return set(grp.getgrnam("wheel").gr_mem)
    except KeyError:
        return set()


def full(u):
    return u.pw_gecos.split(",")[0]


class Ask(QDialog):
    """A new password, twice, and what is wrong with it before it is sent."""

    def __init__(self, parent, title, new=False):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(440)
        v = QVBoxLayout(self)
        v.setContentsMargins(24, 20, 24, 18)
        v.setSpacing(12)
        f = QFormLayout()
        f.setSpacing(10)
        self.name, self.full, self.admin = QLineEdit(), QLineEdit(), QCheckBox("May change the system (administrator)")
        if new:
            f.addRow("Name", self.full)
            f.addRow("Short name, for signing in", self.name)
            self.full.textEdited.connect(lambda t: self.name.setText(re.sub(r"[^a-z0-9_-]", "", t.split(" ")[0].lower())[:30]))
        self.a, self.b = QLineEdit(), QLineEdit()
        for w, n in ((self.a, "New password"), (self.b, "Once more")):
            w.setEchoMode(QLineEdit.EchoMode.Password)
            f.addRow(n, w)
        v.addLayout(f)
        if new:
            v.addWidget(self.admin)
        self.why = muted("")
        self.why.setWordWrap(True)
        v.addWidget(self.why)
        self.new = new
        self.box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        self.box.accepted.connect(self.accept)
        self.box.rejected.connect(self.reject)
        v.addWidget(self.box)
        for w in (self.name, self.full, self.a, self.b):
            w.textChanged.connect(self.check)
        self.check()
        (self.full if new else self.a).setFocus()

    def check(self, *_):
        a, n = self.a.text(), self.name.text()
        bad = ("Give it a short name: small letters and figures, a letter first." if self.new and not re.fullmatch(r"[a-z][a-z0-9_-]{0,30}", n) else
               f"{n} is there already." if self.new and n in {u.pw_name for u in pwd.getpwall()} else
               "Eight characters or more." if len(a) < 8 else "A colon or a new line cannot be in it." if "\n" in a else "The two are not the same." if a != self.b.text() else "")
        self.why.setText(bad)
        self.box.button(QDialogButtonBox.StandardButton.Ok).setEnabled(not bad)


class Users(Page):
    title, icon, about = "Users", "preferences-system-users", "Who uses this machine, with their picture, name and password"
    words = "account password picture avatar face photo profile name administrator add delete user"

    def build(self):
        c = self.card()
        h = QHBoxLayout()
        h.setSpacing(24)
        self.big = QLabel()
        self.big.setFixedSize(120, 120)
        self.big.setCursor(Qt.CursorShape.PointingHandCursor)
        self.big.setToolTip("Choose another picture")
        self.big.setAccessibleName("Your picture. Choose another")
        self.big.installEventFilter(self)
        h.addWidget(self.big)
        v = QVBoxLayout()
        v.setSpacing(8)
        v.addStretch(1)
        row = QHBoxLayout()
        self.name = QLineEdit()
        self.name.setFont(head_font(13))
        self.name.setPlaceholderText("Your name, as it is shown")
        self.name.setMaximumWidth(340)
        self.name.returnPressed.connect(self.rename)
        self.keep = button("Save", self.rename, True)
        self.name.textEdited.connect(lambda: self.keep.setVisible(True))
        row.addWidget(self.name, 1)
        row.addWidget(self.keep)
        row.addStretch(1)
        v.addLayout(row)
        self.says = muted("")
        v.addWidget(self.says)
        row = QHBoxLayout()
        row.setSpacing(10)
        for b in (button("Change picture", self.picture, icon="image"), button("Change password", lambda: self.password(pwd.getpwuid(os.getuid())), icon="key")):
            row.addWidget(b)
        row.addStretch(1)
        v.addLayout(row)
        v.addStretch(1)
        h.addLayout(v, 1)
        c.v.addLayout(h)
        self.others = self.card("Others", "Everyone has a folder, programs and a look of their own.")
        self.rows = QVBoxLayout()
        self.others.v.addLayout(self.rows)
        self.others.row(button("Add someone...", self.add, True), button("Signing in", lambda: self.app.go("Signing in")))

    def eventFilter(self, o, e):
        if o is self.big and e.type() == QEvent.Type.MouseButtonRelease:
            self.picture()
            return True
        return False

    def shown(self):
        me, boss = pwd.getpwuid(os.getuid()), admins()
        show_face(self.big, current(), 120, full(me) or me.pw_name)
        self.name.setText(full(me))
        self.keep.setVisible(False)
        self.says.setText(f"{me.pw_name}, {'administrator' if me.pw_name in boss else 'ordinary account'}. {me.pw_dir}")
        while self.rows.count():
            w = self.rows.takeAt(0).widget()
            if w:
                w.deleteLater()
        rest = [u for u in people() if u.pw_uid != me.pw_uid]
        if not rest:
            self.rows.addWidget(muted("Only you."))
        for u in rest:
            if self.rows.count():
                self.rows.addWidget(rule())
            w = QWidget()
            h = QHBoxLayout(w)
            h.setContentsMargins(0, 6, 0, 6)
            h.setSpacing(14)
            pic = QLabel()
            pic.setFixedSize(44, 44)
            show_face(pic, f"/var/lib/AccountsService/icons/{u.pw_name}", 44, full(u) or u.pw_name)
            h.addWidget(pic)
            v = QVBoxLayout()
            v.setSpacing(0)
            t = QLabel(full(u) or u.pw_name)
            t.setFont(head_font(11))
            v.addWidget(t)
            v.addWidget(muted(f"{u.pw_name}, {'administrator' if u.pw_name in boss else 'ordinary account'}", 12))
            h.addLayout(v, 1)
            on = u.pw_name in boss
            h.addWidget(button("Make ordinary" if on else "Make administrator", lambda u=u, on=on: self.runner.run(["gpasswd", "-d" if on else "-a", u.pw_name, "wheel"], "Changing it...", "Changed, from their next login.", root=True)))
            h.addWidget(button("Password", lambda u=u: self.password(u)))
            b = button("Delete", lambda u=u: self.delete(u))
            b.setStyleSheet(f"color:{PAL['error']}")
            h.addWidget(b)
            self.rows.addWidget(w)

    def picture(self):
        d = Chooser(self.window(), current())
        if d.exec() and d.image:
            bad = use(d.image)
            self.app.say(bad or "This is your picture now, everywhere.", "warn" if bad else "ok")
            self.shown()

    def rename(self):
        n = self.name.text().strip().replace(":", "").replace(",", "")
        self.runner.run(["busctl", "--system", "call", "org.freedesktop.Accounts", f"/org/freedesktop/Accounts/User{os.getuid()}", "org.freedesktop.Accounts.User", "SetRealName", "s", n], "Saving the name...", "This is your name now.")

    def password(self, u):
        d = Ask(self.window(), f"Password of {full(u) or u.pw_name}")
        if d.exec():
            # Through standard input: on a command line everybody could read it.
            self.runner.run(["chpasswd"], f"Changing the password of {u.pw_name}", "The password is changed." + (" The password store may ask for the old one once." if u.pw_uid == os.getuid() else ""), root=True, stdin=f"{u.pw_name}:{d.a.text()}\n")

    def add(self):
        d = Ask(self.window(), "Add someone", True)
        if not d.exec():
            return
        n, name = d.name.text(), d.full.text().replace(":", "").replace(",", "").strip()
        script = 'useradd -m -s /bin/bash -c "$2" "$1" && { [ "$3" = yes ] && gpasswd -a "$1" wheel >/dev/null; chpasswd || { userdel -r "$1"; exit 1; }; }'
        self.runner.run(["sh", "-c", script, "sh", n, name, "yes" if d.admin.isChecked() else "no"], f"Adding {name or n}", f"{name or n} can sign in now.", root=True, stdin=f"{n}:{d.a.text()}\n")

    def delete(self, u):
        if u.pw_name in admins() and len(admins()) < 2:
            self.app.say("That is the only administrator.", "warn")
            return
        B = QMessageBox.StandardButton
        a = QMessageBox(QMessageBox.Icon.Warning, "Delete an account", f"Delete {full(u) or u.pw_name}?\n\nTheir files are in {u.pw_dir}.", B.Cancel, self)
        keep, gone = a.addButton("Delete, and keep the files", QMessageBox.ButtonRole.AcceptRole), a.addButton("Delete with every file", QMessageBox.ButtonRole.DestructiveRole)
        a.exec()
        if a.clickedButton() in (keep, gone):
            self.runner.run(["userdel", *(["-r"] if a.clickedButton() is gone else []), u.pw_name], f"Deleting {u.pw_name}", "Deleted.", root=True)
