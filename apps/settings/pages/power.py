import re
import shutil

from PyQt6.QtWidgets import QMessageBox

import system
from parts import Choices, Page, Row, button, rule

MODES = (("power-saver", "Saving", "Quiet and cool. The battery lasts longest."), ("balanced", "Balanced", "Fast when there is work, quiet when there is not."),
         ("performance", "Full power", "Nothing is held back. Louder, warmer, and the battery empties faster."))


class Power(Page):
    title, icon, about = "Power", "preferences-system-power-management", "How hard this machine works, and leaving it with everything open"
    words = "battery performance saver balanced hibernate sleep nvidia graphics asus rog fans profile laptop"

    def build(self):
        c = self.card("Power mode")
        self.mode = Choices((("mode", "Mode", tuple((k, n) for k, n, _ in MODES)),), self.set_mode)
        c.v.addLayout(self.mode)
        self.now = c.add(Row("Now"))
        c.add(rule())
        self.battery = c.add(Row("Battery"))
        c.row(button("Sleep, lid and screen", lambda: self.app.go("kcm_powerdevilprofilesconfig")))

        c = self.card("Hibernate", "Everything that is open is written to the disk and the machine switches off. The next start brings it all back, with no battery used meanwhile.")
        self.hib = c.add(Row("On this machine"))
        self.on = button("Turn on", self.turn_on, True)
        self.try_ = button("Try it now", self.try_it, True)
        self.off = button("Turn off", self.turn_off)
        c.row(self.on, self.try_, self.off)

        self.gpu = self.card("Graphics cards", "Right-click a program in the menu to start it once on the stronger card, or choose it for good under Name, icon and command.")
        self.card_ = self.gpu.add(Row("NVIDIA"))
        self.gpu.hide()

        self.asus = self.card("ASUS")
        self.rog = self.asus.add(Row("Fans, lights and charging"))
        self.asus.hide()

    # ------------------------------------------------------------- the mode
    def set_mode(self, _, v):
        self.runner.run(["powerprofilesctl", "set", v], "Changing the mode...", dict((k, a) for k, _, a in MODES)[v], then=None)

    def shown(self):
        def mode(c, o):
            box = self.mode.lists["mode"][0]
            box.setEnabled(c == 0)
            if c:
                self.now.set("off", "This machine has no modes to choose from. In a virtual machine the computer around it decides." if system.have("powerprofilesctl") else "Not installed:  sudosoc upgrade hardware")
                return
            self.mode.put({"mode": o})
            self.now.set("ok", dict((k, a) for k, _, a in MODES).get(o, o))
        system.probe(["powerprofilesctl", "get"], mode)

        def bat(c, o):
            n, s = re.search(r"percentage:\s+(\d+)%", o), re.search(r"state:\s+(\S+)", o)
            if c or not n or "power supply:         no" in o and "battery" not in o:
                self.battery.set("off", "None.")
                return
            left, wear = re.search(r"time to (empty|full):\s+(.+)", o), re.search(r"capacity:\s+([\d.]+)%", o)
            says = f"{n[1]}%, {s[1].replace('-', ' ') if s else ''}"
            if left:
                says += f", {left[2]} until {left[1]}"
            if wear:
                says += f". It still holds {float(wear[1]):.0f}% of what it held when new"
            self.battery.set("ok" if int(n[1]) > 20 else "warn", says + ".")
        system.probe(["sh", "-c", 'b=$(upower -e | grep -m1 battery_) && upower -i "$b"'], bat)
        system.probe(["sudosoc-hibernate", "status"], self.hibernate)

        def hw(c, o):
            kv = dict(re.findall(r"^(\w+)=(.*)$", o, re.M))
            nv = kv.get("nvidia", "no")
            self.gpu.setVisible(nv != "no")
            if nv == "old":
                self.card_.set("off", "Older than the driver in Arch supports. The open nouveau driver draws, more slowly.")
            elif kv.get("nvidia_running") == "yes":
                self.card_.set("ok", "Its own driver is in use." + (" The other card draws the desktop, and programs you choose run on this one." if kv.get("two_cards") == "yes" else ""))
            elif nv == "new":
                self.card_.set("warn", "Its driver is not in use. Restart if it was only just installed.", None if shutil.which("nvidia-smi") else "Install it", lambda: self.app.terminal("sudosoc upgrade hardware"))
            self.asus.setVisible(kv.get("asus") == "yes")
            if kv.get("asus") == "yes":
                tool = system.have("rog-control-center")
                self.rog.set("ok" if tool else "off", "ROG Control Center has them all." if tool else "ROG Control Center has them all. It is in Arsenal.", "Open" if tool else "Show it",
                             lambda: self.runner.run(["sh", "-c", "setsid rog-control-center >/dev/null 2>&1 &"] if tool else ["sudosoc-arsenal", "pkg:rog-control-center"], "Opening...", "Open."))
        system.probe(["sudosoc-hardware", "status"], hw)

    # -------------------------------------------------------------- hibernate
    def hibernate(self, c, o):
        kv = dict(re.findall(r"^(\w+)=(.*)$", o, re.M))
        on, ready, tried = kv.get("on") == "yes", kv.get("ready") == "yes", kv.get("tried")
        self.need = kv.get("need_gb", "?")
        self.on.setVisible(not on and kv.get("own") != "yes")
        self.on.setEnabled(c == 0 and not kv.get("why_not"))
        self.off.setVisible(on)
        self.try_.setVisible(on and ready and tried != "worked")
        if c:
            self.hib.set("off", "Not installed:  sudosoc upgrade hardware")
        elif kv.get("own") == "yes":
            self.hib.set("ok", "You have set it up yourself. It is in the menu, beside Shut down.")
        elif kv.get("why_not") and not on:
            self.hib.set("off", f"Not possible: {kv['why_not']}.")
        elif not on:
            self.hib.set("off", f"Off. It takes {self.need} GB of the disk, as much as the memory; {kv.get('free_gb')} GB are free.")
        elif not ready:
            self.hib.set("warn", "Prepared. Restart once, then come back here to try it.")
        elif tried == "worked":
            self.hib.set("ok", "On, and this machine has come back from it. Hibernate is in the menu, beside Shut down.")
        elif tried == "failed":
            self.hib.set("bad", "The machine started afresh instead of coming back. Its firmware or a driver does not manage it, so do not rely on it.", "Turn it off", self.turn_off)
        else:
            self.hib.set("warn", "On, but not tried. Not every machine comes back, so find out before you need it.")

    def turn_on(self):
        if QMessageBox.question(self, "Hibernate", f"This makes a file of {self.need} GB, rebuilds the boot image and changes the boot menu. It takes a few minutes, and a restart after it.\n\nGo on?") == QMessageBox.StandardButton.Yes:
            self.runner.run(["sudosoc-hibernate", "on"], "Preparing. Do not switch off...", "Prepared. Restart once, then try it.", root=True)

    def try_it(self):
        if QMessageBox.question(self, "Try it", "Save your work first: if this machine cannot do it, what is open is lost.\n\nIt switches off now. Turn it on again, and see whether this window is still here.") == QMessageBox.StandardButton.Yes:
            self.runner.run(["sudosoc-hibernate", "try"], "Switching off...", "Welcome back.", root=True)

    def turn_off(self):
        self.runner.run(["sudosoc-hibernate", "off"], "Giving the room back...", "Off. The room is free again.", root=True)
