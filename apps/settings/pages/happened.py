import json
import re
from datetime import date, datetime, timedelta

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget

import system
from parts import Dot, Page, button, rule
from sudosoc_skin import PAL, head_font, muted

ALL = (("", "Everything"), ("in", "Signing in"), ("no", "Wrong passwords"), ("root", "As administrator"), ("wall", "Kept out"), ("usb", "Plugged in"), ("mode", "Lab and locked"))
FIND = ("authentication failure|Failed password|Accepted (password|publickey)|New session|COMMAND=|apparmor=\"DENIED\"|New USB device found|usb [0-9.-]+: Product:|FINAL_REJECT|filter_IN_.*_REJECT|sudosoc-mode\\[|sudosoc-mode: |"
        "authenticated as unix-user|password changed for|new user: name|delete user|maximum authentication attempts|temporarily locked")
FEW = 40


def read(line):
    """(kind, tone, what, more) of one line of the journal, or None."""
    m = line.get("MESSAGE", "")
    if isinstance(m, list):                     # bytes that are not text
        m = bytes(m).decode(errors="replace")
    who = line.get("SYSLOG_IDENTIFIER") or line.get("_COMM") or ""
    if "authentication failure" in m or "Failed password" in m:
        u = re.search(r"(?:\buser=|for (?:invalid user )?)([\w.-]+)", m)
        far = re.search(r"(?:from |rhost=)([\d.:a-f]+\w)", m)
        where = {"sudo": "for a change to the system", "kscreenlocker_greet": "on the lock screen", "kde": "on the lock screen", "sddm-helper": "at the login screen", "sshd": "over the network", "sshd-session": "over the network", "su": "in a terminal"}.get(who, f"in {who}")
        return "no", "bad" if far else "warn", f"Wrong password {where}", (u[1] if u else "") + (f", from {far[1]}" if far else "")
    if "maximum authentication attempts" in m or "temporarily locked" in m:
        return "no", "bad", "Too many wrong passwords", m[:120]
    if "Accepted " in m:
        a = re.search(r"for (\S+) from (\S+)", m)
        return "in", "warn", "Signed in over the network", f"{a[1]}, from {a[2]}" if a else m[:120]
    if who == "systemd-logind" and "New session" in m:
        u = re.search(r"of user '?([\w.-]+)'?", m)
        # The login screen and services have sessions as well.
        if not u or u[1] in ("sddm", "root") or "class 'manager" in m or "class 'background" in m:
            return None
        return "in", "ok", "Signed in", u[1]
    if "COMMAND=" in m:
        c = m.split("COMMAND=", 1)[1]
        if c.startswith(("/usr/lib/sudosoc/easy", "/usr/bin/true")) or "list" == c:
            return None
        return "root", "off", "Done as administrator", f"{m.split(' :')[0].strip()}: {c[:140]}"
    if "authenticated as unix-user" in m:
        u, a = re.search(r"unix-user:([\w.-]+)", m), re.search(r"for action ([\w.-]+)", m)
        return "root", "off", "Allowed with the password", f"{u[1] if u else ''}: {a[1] if a else ''}"
    if "DENIED" in m:
        a, n, o = re.search(r'profile="([^"]+)"', m), re.search(r' name="([^"]+)"', m), re.search(r'operation="([^"]+)"', m)
        if o and o[1] == "capable":
            c = re.search(r'capname="([^"]+)"', m)
            return "wall", "warn", "A program was stopped", f"{a[1].split('/')[-1] if a else '?'} asked for a right of the administrator" + (f": {c[1].replace('_', ' ')}" if c else "")
        return "wall", "warn", "A program was stopped", f"{a[1].split('/')[-1] if a else '?'} wanted to {({'open': 'open', 'exec': 'start', 'connect': 'connect to', 'mknod': 'make', 'unlink': 'delete'}).get(o[1] if o else '', o[1] if o else 'use')} {n[1] if n else 'something'}"
    if "REJECT" in m:
        s, d = re.search(r"SRC=(\S+)", m), re.search(r"DPT=(\d+)", m)
        return "wall", "ok", "The firewall turned someone away", f"{s[1] if s else '?'}" + (f", port {d[1]}" if d else "")
    if "Product:" in m:
        return "usb", "off", "Something was plugged in", m.split("Product:", 1)[1].strip()
    if who.startswith("sudosoc-mode"):
        return "mode", "warn" if "lab" in m.lower() else "ok", m[:120], ""
    if "password changed for" in m:
        return "root", "warn", "A password was changed", m.rsplit("for ", 1)[-1]
    if "new user: name" in m or "delete user" in m:
        return "root", "warn", "An account was added" if "new user" in m else "An account was deleted", re.sub(r".*name=([\w.-]+).*|.*delete user '([^']+)'.*", r"\1\2", m)
    return None


def day(t):
    d = datetime.fromtimestamp(t).date()
    return "Today" if d == date.today() else "Yesterday" if d == date.today() - timedelta(days=1) else f"{d:%A %d %B}"


class Happened(Page):
    title, icon, about = "History", "view-history", "Who signed in, what was refused, what was done as administrator, and what was plugged in"
    words = "history log security events login failed password sudo usb denied blocked firewall apparmor audit intrusion"

    def build(self):
        c = self.card()
        self.sum = QHBoxLayout()
        self.sum.setSpacing(26)
        self.counts = {}
        for k, n in ALL[1:]:
            v = QVBoxLayout()
            v.setSpacing(0)
            t = QLabel("-")
            t.setFont(head_font(21))
            v.addWidget(t)
            v.addWidget(muted(n, 12))
            self.counts[k] = t
            self.sum.addLayout(v)
        self.sum.addStretch(1)
        c.v.addLayout(self.sum)
        c = self.list = self.card()
        h = QHBoxLayout()
        h.setSpacing(8)
        self.kind, self.tabs, self.many, self.rows_ = "", {}, FEW, []
        for k, n in ALL:
            b = QPushButton(n)
            b.setCheckable(True)
            b.setAutoExclusive(True)
            b.setAutoDefault(False)
            b.setChecked(not k)
            b.clicked.connect(lambda _=0, k=k: self.only(k))
            self.tabs[k] = b
            h.addWidget(b)
        h.addStretch(1)
        c.v.addLayout(h)
        h = QHBoxLayout()
        self.find = QLineEdit()
        self.find.setPlaceholderText("Find a name, an address, a command")
        self.find.textChanged.connect(lambda: self.draw())
        self.since = QComboBox()
        for n, v in (("The last day", "-24h"), ("The last week", "-7d"), ("The last month", "-30d")):
            self.since.addItem(n, v)
        self.since.setCurrentIndex(1)
        self.since.activated.connect(lambda: self.shown())
        h.addWidget(self.find, 1)
        h.addWidget(self.since)
        h.addWidget(button("Look again", self.shown))
        c.v.addLayout(h)
        self.box = QVBoxLayout()
        self.box.setSpacing(0)
        c.v.addLayout(self.box)
        self.more = button("Show more", self.longer)
        c.row(self.more)

    def only(self, k):
        self.kind, self.many = k, FEW
        self.draw()

    def longer(self):
        self.many += FEW * 2
        self.draw()

    def shown(self):
        if not self.rows_:
            self.note("Reading the journal...")
        system.probe(["journalctl", "--since", self.since.currentData(), "--no-pager", "-r", "-n", "6000", "-o", "json", "--output-fields=MESSAGE,SYSLOG_IDENTIFIER,_COMM,__REALTIME_TIMESTAMP", "-g", FIND], self.fill, 60000)

    def fill(self, c, o):
        rows, last = [], None
        for l in o.splitlines():
            try:
                e = json.loads(l)
            except ValueError:
                continue
            r = read(e)
            if not r:
                continue
            t = int(e.get("__REALTIME_TIMESTAMP", 0)) / 1e6
            # The same thing many times in a row is one line with a number.
            if last and last["r"][0] == r[0] and last["r"][2:] == r[2:] and abs(last["t"] - t) < 600:
                last["n"] += 1
                continue
            last = {"t": t, "r": r, "n": 1}
            rows.append(last)
        self.rows_, self.asked = rows, c
        for k, t in self.counts.items():
            n = sum(x["n"] for x in rows if x["r"][0] == k)
            t.setText(str(n))
            t.setStyleSheet(f"color:{PAL['error' if k == 'no' and n else 'text']}")
        self.draw()

    def clear(self):
        while self.box.count():
            w = self.box.takeAt(0).widget()
            if w:
                w.deleteLater()

    def note(self, s):
        self.clear()
        w = muted(s)
        w.setWordWrap(True)
        self.box.addWidget(w)
        self.more.hide()

    def draw(self):
        f = self.find.text().lower()
        l = [x for x in self.rows_ if (not self.kind or x["r"][0] == self.kind) and (not f or f in (x["r"][2] + " " + x["r"][3]).lower())]
        if not l:
            # An empty list has a reason, and not every reason is a good one.
            self.note("Nothing like that in this time." if self.rows_ else
                      "Nothing happened in this time." if self.asked in (0, 1) else
                      "The journal did not answer. This account may not be allowed to read it: it has to be in the group wheel.")
            return
        self.clear()
        seen = ""
        for x in l[:self.many]:
            d = day(x["t"])
            if d != seen:
                seen = d
                t = QLabel(d)
                t.setFont(head_font(11))
                t.setStyleSheet(f"color:{PAL['muted']};padding-top:12px;padding-bottom:4px")
                self.box.addWidget(t)
            else:
                self.box.addWidget(rule())
            w = QWidget()
            h = QHBoxLayout(w)
            h.setContentsMargins(0, 7, 0, 7)
            h.setSpacing(14)
            dot = Dot()
            dot.set(x["r"][1])
            h.addWidget(dot)
            v = QVBoxLayout()
            v.setSpacing(0)
            v.addWidget(QLabel(x["r"][2] + (f", {x['n']} times" if x["n"] > 1 else "")))
            if x["r"][3]:
                s = muted(x["r"][3], 12)
                s.setTextFormat(Qt.TextFormat.PlainText)
                s.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
                s.setWordWrap(True)
                v.addWidget(s)
            h.addLayout(v, 1)
            h.addWidget(muted(f"{datetime.fromtimestamp(x['t']):%H:%M}", 12))
            self.box.addWidget(w)
        self.more.setVisible(len(l) > self.many)
