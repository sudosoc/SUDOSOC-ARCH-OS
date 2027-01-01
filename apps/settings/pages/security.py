from datetime import datetime

from PyQt6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout

import system
from parts import Page, Row, Tile, button, grid, picture, rule
from sudosoc_skin import PAL, head_font, muted


class Security(Page):
    title, icon, about = "Mode", "preferences-security", "Two postures: closed for daily use, open for lab work"
    words = "firewall apparmor audit mode lab locked ssh hardening protection"

    def build(self):
        c = self.card()
        h = QHBoxLayout()
        h.setSpacing(18)
        h.addWidget(picture("preferences-security", 64))
        v = QVBoxLayout()
        v.setSpacing(2)
        self.mode = QLabel("...")
        self.mode.setFont(head_font(21))
        v.addWidget(self.mode)
        self.says = muted("")
        self.says.setWordWrap(True)
        v.addWidget(self.says)
        h.addLayout(v, 1)
        c.v.addLayout(h)
        self.lock, self.lab, self.two = button("Switch to locked", lambda: self.set("locked"), True), button("Switch to lab", lambda: self.set("lab")), button("Lab for two hours", lambda: self.set("lab", "--for", "2h"))
        c.row(self.lock, self.lab, self.two)

        c = self.card("What is protecting this system")
        self.rows = {}
        for k, n in (("firewall", "Firewall"), ("apparmor", "AppArmor - limits what a program can touch"), ("auditd", "Audit log - records security events"), ("ptrace", "Process isolation"), ("sshd", "Remote login (SSH)")):
            if self.rows:
                c.add(rule())
            self.rows[k] = c.add(Row(n))
        c = self.card("Tools")
        c.v.addLayout(grid([Tile("sudosoc-arsenal", "Arsenal", "Browse and install security tools", lambda: self.runner.run(["sudosoc-arsenal"], "Opening Arsenal...", "Arsenal is open.")),
                            Tile("firewall-config", "Firewall", "Rules, zones and services", self.firewall),
                            Tile("preferences-desktop-screensaver", "Screen off and lock", "When, and how soon", lambda: self.app.go("Screen off and lock"))], 3))

    def firewall(self):
        if system.have("firewall-config"):
            self.runner.run(["firewall-config"], "The firewall window is open.", "Closed.")
        else:
            self.app.say("The firewall window is not installed: sudo pacman -S firewall-config", "warn")

    def set(self, m, *how):
        easy = m == "locked"                    # to lock is always allowed; to open asks
        self.runner.run(["locked"] if easy else ["sudosoc-mode", m, *how], f"Switching to {m}...", f"The system is in {m} mode.", root="easy" if easy else True)

    def shown(self):
        system.probe(["sudosoc-mode", "--porcelain"], self.fill)

    def fill(self, code, out):
        kv = dict(x.split("=", 1) for x in out.splitlines() if "=" in x)
        m = kv.get("mode", "")
        name, says, tone = {"locked": ("Locked", "Nothing gets in. Programs are held to their profiles, and tool services are off.", "success"),
                            "lab": ("Lab", "Private networks can reach this machine, and profiles only warn. Switch back when you finish.", "warning")}.get(
            m, ("Not set up", "The hardening stage has not been run:  sudosoc upgrade hardening", "muted"))
        self.mode.setText(name)
        self.mode.setStyleSheet(f"color:{PAL[tone]};")
        if m == "lab" and kv.get("until", "").isdigit():
            says = f"Private networks can reach this machine, and profiles only warn. It locks itself at {datetime.fromtimestamp(int(kv['until'])):%H:%M}."
        self.says.setText(says)
        self.lock.setEnabled(m == "lab")
        self.lab.setEnabled(m == "locked")
        self.two.setEnabled(m in ("lab", "locked"))
        r = self.rows
        start = lambda s, n: lambda: self.runner.run(["systemctl", "enable", "--now", s], f"Starting {n}...", f"{n} is running.", root=True)
        z = kv.get("firewall", "")
        r["firewall"].set(*(("ok", f"On. Zone: {z}." if z not in ("", "unknown") else "On.") if z else ("bad", "Not running.", "Turn on", start("firewalld", "The firewall"))))
        e, w = kv.get("apparmor_enforced", ""), kv.get("apparmor_complaining", "")
        r["apparmor"].set("ok" if kv.get("apparmor") == "active" else "warn", ("Active" + (f": {e} profiles enforced, {w or 0} only warning." if e else ".")) if kv.get("apparmor") == "active" else "Not active. It needs the kernel setting from the hardening stage and a restart.")
        n = kv.get("audit_rules", "")
        r["auditd"].set(*(("ok", "Recording" + (f" with {n} rules." if n else ".")) if kv.get("auditd") == "running" else ("warn", "Not recording.", "Turn on", start("auditd", "The audit log"))))
        p = kv.get("ptrace_scope", "")
        r["ptrace"].set("ok" if p in ("1", "2", "3") else "warn", {"0": "Off: any program can read another's memory. Normal in lab mode.", "1": "On: a program can only inspect the ones it started.", "2": "Strict: only the administrator can inspect programs.", "3": "Strictest: nobody can, until a restart."}.get(p, "Unknown."))
        s = kv.get("sshd", "")
        r["sshd"].set(*(("warn", "On. Others with a password or key can log in over the network.") if s == "active" else ("ok", "Off.")))
