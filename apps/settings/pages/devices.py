import system
from parts import Page, Tile, grid


class Devices(Page):
    """Plasma has a panel for each of these; this is the way in to them, in
    an order that makes sense, and only the ones this machine has."""
    title, icon, about = "Devices and behaviour", "computer", "Each opens its own panel"
    words = "hardware"
    SETS = (
        ("Screen and sound", (("Display", "Size, scale and layout", "kcm_kscreen", "preferences-desktop-display"), ("Night light", "Warmer after sunset", "kcm_nightlight", "preferences-desktop-display-nightcolor"),
                              ("Sound", "Speakers and microphone", "kcm_pulseaudio", "preferences-desktop-sound"), ("System sounds", "What makes a noise", "kcm_soundtheme", "audio-headphones"))),
        ("Connections", (("Network", "Wi-Fi, cable and VPN", "kcm_networkmanagement", "network-wireless"), ("Bluetooth", "Pair and connect", "kcm_bluetooth", "preferences-system-bluetooth"),
                         ("Printers", "Add and manage", "kcm_printer_manager", "printer"), ("Proxy", "Route web traffic", "kcm_proxy", "preferences-system-network-proxy"))),
        ("Input", (("Keyboard", "Layouts, Arabic and English", "kcm_keyboard", "preferences-desktop-keyboard"), ("Shortcuts", "Keys for everything", "kcm_keys", "preferences-desktop-keyboard-shortcut"),
                   ("Mouse", "Speed and buttons", "kcm_mouse", "preferences-desktop-mouse"), ("Touchpad", "Taps and gestures", "kcm_touchpad", "preferences-desktop-touchpad"), ("Drawing tablet", "Pen and area", "kcm_tablet", "preferences-desktop-tablet"), ("Game controller", "Test and calibrate", "kcm_gamecontroller", "preferences-desktop-gaming"))),
        ("Desktop", (("Window behaviour", "Focus, moving, titles", "kcm_kwinoptions", "preferences-system-windows"), ("Virtual desktops", "How many, and where", "kcm_kwin_virtualdesktops", "preferences-desktop-virtual"),
                     ("Effects", "Animations and blur", "kcm_kwin_effects", "preferences-desktop-effects"), ("Screen edges", "Corners that do things", "kcm_kwinscreenedges", "preferences-desktop-gestures-screenedges"),
                     ("Notifications", "Who may interrupt you", "kcm_notifications", "preferences-desktop-notification"), ("Task switcher", "Alt and Tab", "kcm_kwintabbox", "preferences-system-tabbox"))),
        ("Personal", (("Users", "Accounts and pictures", "kcm_users", "preferences-system-users"), ("Language", "Region and formats", "kcm_regionandlang", "preferences-desktop-locale"),
                      ("Date and time", "Zone and clock", "kcm_clock", "preferences-system-time"), ("Default programs", "What opens what", "kcm_componentchooser", "preferences-desktop-default-applications"),
                      ("Start with the session", "Programs at login", "kcm_autostart", "preferences-system-startup"), ("Screen locking", "When, and how soon", "kcm_screenlocker", "preferences-desktop-screensaver"),
                      ("Power", "Sleep, lid and battery", "kcm_powerdevilprofilesconfig", "preferences-system-power-management"), ("Accessibility", "Easier to see and use", "kcm_access", "preferences-desktop-accessibility"))),
    )

    @classmethod
    def found(cls):
        """(name, line, panel, icon) for each panel that exists here."""
        there = system.kcms()
        return [(t, [m for m in ms if not there or m[2] in there]) for t, ms in cls.SETS]

    def build(self):
        for title, mods in self.found():
            if mods:
                c = self.card(title)
                c.v.addLayout(grid([Tile(i, n, s, lambda k=k, n=n: self.open(k, n)) for n, s, k, i in mods], 3))
        c = self.card()
        c.v.addLayout(grid([Tile("systemsettings", "Everything else", "Opens System Settings", lambda: self.open(None, "System Settings"))], 1))

    def open(self, kcm, name):
        self.app.say(*((f"{name} opens in its own window.", "ok") if system.open_panel(kcm) else ("System Settings is not installed.", "warn")))
