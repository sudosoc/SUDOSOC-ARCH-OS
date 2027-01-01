import conf
import system
from parts import Choices, Page, button
from PyQt6.QtCore import QLocale, Qt
from PyQt6.QtWidgets import QCheckBox, QGridLayout, QLabel, QListWidget, QListWidgetItem
from sudosoc_skin import muted

# What Qt has a board for.
BOARDS = ("ar_AR bg_BG cs_CZ da_DK de_DE el_GR en_GB en_US es_ES es_MX et_EE fa_FA fi_FI fr_CA fr_FR he_IL hi_IN hr_HR hu_HU id_ID it_IT lv_LV ms_MY nb_NO nl_NL pl_PL pt_BR pt_PT ro_RO ru_RU sk_SK sl_SI sq_AL sr_SP "
          "sv_SE tr_TR uk_UA vi_VN").split()
OWN = {"ar_AR": "Arabic", "fa_FA": "Persian", "sr_SP": "Serbian", "en_US": "English, American", "en_GB": "English, British", "es_MX": "Spanish, Latin America", "fr_CA": "French, Canada", "pt_BR": "Portuguese, Brazil"}
KEY = Qt.ItemDataRole.UserRole
WHEN = (("when", "It comes up", (("any", "with every field I click or touch"), ("touch", "only when I touch a field"), ("never", "only when I ask for it"))),)


def name(k):
    return OWN.get(k) or QLocale.languageToString(QLocale(k).language())


class TouchKeys(Page):
    title, icon, about = "On-screen keyboard", "input-keyboard-virtual", "The keyboard of glass: when it comes, and the languages on it"
    words = "virtual touch keyboard osk languages arabic english globe switch sound vibration"

    def build(self):
        c = self.card("The keyboard", "The one of the lock screen, for every program.")
        self.on = QCheckBox("Use the keyboard on the screen")
        self.on.clicked.connect(lambda on: self.runner.run(["sudosoc-control", "keyboard", "on" if on else "off"], "Changing it...", "It is on. Click a field and it comes." if on else "It is off."))
        c.add(self.on)
        self.none = c.add(muted("", 12))
        self.when = Choices(WHEN, lambda _k, v: self.runner.run(["sudosoc-control", "keyboard", "when", v], "Changing it...", "Changed."))
        c.v.addLayout(self.when)
        c = self.card("Languages", "Choose two or three. The key with the globe goes from one to the next; hold it to see all of them. Drag to change their order.")
        g = QGridLayout()
        g.setHorizontalSpacing(16)
        g.addWidget(QLabel("On the keyboard"), 0, 0)
        g.addWidget(QLabel("All of them"), 0, 1)
        self.mine, self.all = QListWidget(), QListWidget()
        for l in (self.mine, self.all):
            l.setFixedHeight(300)
        self.mine.setDragDropMode(QListWidget.DragDropMode.InternalMove)
        self.mine.model().rowsMoved.connect(lambda *_: self.keep())
        self.mine.itemDoubleClicked.connect(lambda _: self.take())
        self.all.itemDoubleClicked.connect(lambda _: self.give())
        for k in sorted(BOARDS, key=name):
            self.item(self.all, k)
        g.addWidget(self.mine, 1, 0)
        g.addWidget(self.all, 1, 1)
        c.v.addLayout(g)
        c.row(button("Add", self.give, icon="plus"), button("Take off", self.take, icon="trash"))
        c = self.card("When a key is pressed")
        self.sound, self.shake, self.wide = QCheckBox("It makes a small sound"), QCheckBox("The machine shakes, if it can"), QCheckBox("The keyboard is as wide as the screen")
        for b, k in ((self.sound, "soundEnabled"), (self.shake, "vibrationEnabled"), (self.wide, "panelFillScreenWidth")):
            b.clicked.connect(lambda on, k=k: self.put(k, str(on).lower()))
            c.add(b)

    def item(self, to, k):
        it = QListWidgetItem(name(k))
        it.setData(KEY, k)
        to.addItem(it)

    def languages(self):
        return [self.mine.item(i).data(KEY) for i in range(self.mine.count())]

    def give(self):
        it = self.all.currentItem()
        if it and it.data(KEY) not in self.languages():
            self.item(self.mine, it.data(KEY))
            self.keep()

    def take(self):
        if self.mine.currentRow() >= 0 and self.mine.count() > 1:
            self.mine.takeItem(self.mine.currentRow())
            self.keep()

    def keep(self):
        system.probe(["sudosoc-control", "keyboard", "languages", *self.languages()], lambda c, _o: self.app.say("The keyboard has these languages now." if c == 0 else "It was not taken.", "ok" if c == 0 else "warn"))

    def put(self, k, v):
        system.probe(["kwriteconfig6", "--notify", "--file", "plasmakeyboardrc", "--group", "General", "--key", k, v], lambda c, _o: self.app.say("Changed." if c == 0 else "It was not taken.", "ok" if c == 0 else "warn"))

    def shown(self):
        import shutil
        there = bool(shutil.which("plasma-keyboard"))
        self.on.setEnabled(there)
        self.none.setVisible(not there)
        self.none.setText("The package plasma-keyboard is not on this system.")
        self.on.setChecked(conf.yes(conf.get("kwinrc", "Wayland", "VirtualKeyboardEnabled")))
        self.when.put({"when": {"0": "never", "1": "touch"}.get(conf.get("kwinrc", "Wayland", "VirtualKeyboardMode"), "any")})
        want = [x for x in (conf.get("plasmakeyboardrc", "General", "enabledLocales") or "en_US,ar_AR").split(",") if x]
        if want != self.languages():
            self.mine.clear()
            for k in want:
                self.item(self.mine, k)
        for b, k, d in ((self.sound, "soundEnabled", "true"), (self.shake, "vibrationEnabled", "true"), (self.wide, "panelFillScreenWidth", "false")):
            b.setChecked(conf.yes(conf.get("plasmakeyboardrc", "General", k, default=d)))
