from pathlib import Path

from PyQt6.QtWidgets import QFileDialog

import system
from parts import Page, Row, Tile, button, grid, rule


class Windows(Page):
    title, icon, about = "Windows programs", "wine-windows-app", "Windows programs run beside Linux ones, through Wine"
    words = "wine exe msi winetricks bottles games"

    def build(self):
        c = self.card()
        self.state = c.add(Row("Wine"))
        c.add(rule())
        self.click = c.add(Row("Double-click to run"))
        self.open = button("Run a program...", self.choose, True)
        c.row(self.open)
        run = self.runner.run
        c = self.card("Tools")
        c.v.addLayout(grid([Tile("winecfg", "Wine settings", "Windows version, drives, display", lambda: run(["winecfg"], "Wine settings are open.", "Closed.")),
                            Tile("preferences-desktop-peripherals", "winetricks", "Add missing Windows parts", lambda: run(["winetricks"], "winetricks is open.", "Closed.")),
                            Tile("folder-windows", "Drive C:", "Files Windows programs see", lambda: run(["xdg-open", str(Path.home() / ".wine/drive_c")], "Opening drive C:...", "Drive C: is open."))], 3))

    def choose(self):
        f, _ = QFileDialog.getOpenFileName(self, "Run a Windows program", str(Path.home()), "Windows programs (*.exe *.msi *.EXE *.MSI)")
        if f:
            self.runner.run(["sudosoc-run-exe", f], f"{Path(f).name} is running.", f"{Path(f).name} has closed.")

    def shown(self):
        def wine(c, o):
            self.state.set(*(("ok", o.splitlines()[-1].replace("wine-", "Version ") + ".") if c == 0 and o else ("off", "Not installed:  sudosoc upgrade windows")))
            self.open.setEnabled(c == 0)
        system.probe(["wine", "--version"], wine)
        there = Path("/usr/local/bin/sudosoc-run-exe").exists()
        self.click.set("ok" if there else "off", ".exe and .msi files open from the file manager." if there else "The launcher is not installed.")


class Android(Page):
    title, icon, about = "Android", "waydroid", "Android apps in windows of their own, through Waydroid"
    words = "waydroid apk play store phone"

    def build(self):
        c = self.card()
        self.state = c.add(Row("Waydroid"))
        c.add(rule())
        self.gpu = c.add(Row("Graphics"))
        run = self.runner.run
        self.start, self.stop = button("Start Android", lambda: run(["sudosoc-android", "start"], "Starting Android...", "Android is running."), True), button("Stop", lambda: run(["sudosoc-android", "stop"], "Stopping Android...", "Android has stopped."))
        c.row(self.start, self.stop, button("Install an .apk...", self.install), button("List apps", lambda: (run(["sudosoc-android", "apps"], "Listing apps...", "The list is under Details."), self.app.details(True))))

    def install(self):
        f, _ = QFileDialog.getOpenFileName(self, "Install an Android app", str(Path.home()), "Android apps (*.apk)")
        if f:
            self.runner.run(["waydroid", "app", "install", f], f"Installing {Path(f).name}...", "Installed. Look for it under Android in the menu.")

    def shown(self):
        def st(c, o):
            on = "RUNNING" in o
            self.state.set(*(("off", "Not installed:  sudosoc upgrade android") if c == -1 else ("ok", "Running.") if on else ("off", "Stopped.")))
            self.start.setEnabled(c != -1 and not on)
            self.stop.setEnabled(on)
        system.probe(["waydroid", "status"], st)
        system.probe(["systemd-detect-virt"], lambda c, o: self.gpu.set(*(("warn", "This is a VMware machine. Android installs and runs here, but cannot draw its screen; it needs real hardware.") if o == "vmware" else ("ok", "Nothing known to stop Android drawing here."))))
