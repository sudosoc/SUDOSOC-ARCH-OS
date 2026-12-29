import sys
from pathlib import Path

from PyQt6.QtCore import QTimer

from parts import Page, button

HERE = next((p for p in (Path("/usr/lib/sudosoc/terminal"), Path(__file__).resolve().parents[2] / "terminal") if p.is_dir()), None)
if HERE:
    sys.path.append(str(HERE))


class Terminal(Page):
    title, icon, about = "Terminal", "sudosoc-terminal", "Colours, prompt, font and status bar. Open terminals change as you do"
    words = "konsole console shell bash prompt font cursor opacity transparent status bar tabs scan lines"

    def build(self):
        import config
        from panel import Panel
        self.config = config
        c = self.card()
        self.panel = c.add(Panel(wide=True))
        self.late = QTimer(self, singleShot=True, interval=250)
        self.late.timeout.connect(lambda: config.write(self.panel.s))
        self.panel.changed.connect(lambda _: self.late.start())
        c.row(button("Open the terminal", lambda: self.runner.run(["sudosoc-terminal"], "Opening the terminal...", "The terminal is open."), True))

    def shown(self):
        if not self.late.isActive():
            self.panel.refresh(self.config.read())
