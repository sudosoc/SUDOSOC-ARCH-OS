"""The whole of Settings: sections down the side, tabs across the top.

A tab is either a page of ours (a class) or one of Plasma's panels (its
name, and what to call it here). A panel this machine does not have is left
out; one that is installed and not placed below turns up under Advanced, so
nothing can be lost by being forgotten.
"""
from collections import namedtuple

from .about import About
from .boot import Boot
from .health import Health
from .layers import Android, Windows
from .look import Themes, Wallpapers
from .overview import Overview
from .security import Security
from .shared import Shared
from .snapshots import Snapshots
from .updates import Updates

Section = namedtuple("Section", "title icon about tabs")
K = namedtuple("K", "kcm title words", defaults=("",))

SECTIONS = (
    Section("Overview", "sudosoc-app", "How this system stands right now", (Overview,)),
    Section("Look", "preferences-desktop-theme", "Themes, pictures, icons and motion", (
        Themes, Wallpapers, K("kcm_icons", "Icons"), K("kcm_cursortheme", "Pointer", "cursor mouse"), K("kcm_fonts", "Fonts", "text size"),
        K("kcm_animations", "Motion", "animation speed"), K("kcm_kwin_effects", "Effects", "blur wobbly"))),
    Section("Desktop", "preferences-desktop-virtual", "Windows, screens and what may interrupt you", (
        K("kcm_kwinoptions", "Windows behaviour", "focus titlebar moving"), K("kcm_kwin_virtualdesktops", "Virtual desktops"), K("kcm_kwinscreenedges", "Screen edges", "hot corners"),
        K("kcm_kwintabbox", "Task switcher", "alt tab"), K("kcm_notifications", "Notifications", "do not disturb popups"), K("kcm_plasmasearch", "Search", "krunner"),
        K("kcm_workspace", "Clicks and feedback", "single double click"), K("kcm_activities", "Activities"))),
    Section("Display and sound", "preferences-desktop-display", "What you see and what you hear", (
        K("kcm_kscreen", "Display", "resolution scale monitor refresh"), K("kcm_nightlight", "Night light", "warm blue"), K("kcm_pulseaudio", "Sound", "volume speaker microphone audio"),
        K("kcm_soundtheme", "System sounds"))),
    Section("Network", "preferences-system-network", "Wi-Fi, cable, Bluetooth and your other devices", (
        K("kcm_networkmanagement", "Connections", "wifi ethernet vpn ip dns"), K("kcm_bluetooth", "Bluetooth"), K("kcm_proxy", "Proxy"), K("kcm_kdeconnect", "Phone", "kde connect"),
        K("kcm_kaccounts", "Online accounts"))),
    Section("Input", "preferences-desktop-keyboard", "Keyboard, mouse, touch and pen", (
        K("kcm_keyboard", "Keyboard", "layout arabic english language"), K("kcm_keys", "Shortcuts", "keys hotkeys"), K("kcm_mouse", "Mouse"), K("kcm_touchpad", "Touchpad"),
        K("kcm_tablet", "Drawing tablet"), K("kcm_touchscreen", "Touch screen"), K("kcm_gamecontroller", "Controller", "gamepad joystick"), K("kcm_virtualkeyboard", "On-screen keyboard"))),
    Section("Programs", "applications-all", "Linux, Windows and Android side by side", (
        Windows, Android, Shared, K("kcm_componentchooser", "Defaults", "default browser mail"), K("kcm_filetypes", "File types", "associations open with"), K("kcm_autostart", "At login", "autostart startup"))),
    Section("Protection", "preferences-security", "Who and what gets in", (
        Security, K("kcm_screenlocker", "Screen lock", "password timeout"), K("kcm_firewall", "Firewall"), K("kcm_kwallet5", "Passwords", "wallet"), K("kcm_recentFiles", "History", "recent files privacy"))),
    Section("Personal", "preferences-system-users", "People, language and time", (
        K("kcm_users", "Users", "account picture password"), K("kcm_regionandlang", "Language", "region format"), K("kcm_clock", "Date and time", "zone clock"),
        K("kcm_access", "Accessibility", "zoom reader sticky"), K("kcm_spellchecking", "Spelling"), K("kcmspellchecking", "Spelling"))),
    Section("Power and start", "preferences-system-power-management", "From switching on to going to sleep", (
        K("kcm_powerdevilprofilesconfig", "Power", "sleep battery lid suspend"), Boot, K("kcm_smserver", "Leaving", "session logout restore"), K("kcm_sddm", "Login options", "automatic login"))),
    Section("System", "utilities-system-monitor", "Keep it current, whole and recoverable", (Updates, Snapshots, Health, About)),
)
# Plasma's own front page, its phone panels, and the choices a SUDOSOC theme
# makes as one. The last are under Advanced for whoever wants a single piece.
NOT_HERE = {"kcm_landingpage", "kcm_wallpaper", "kcm_lookandfeel", "kcm_plasmalogin", "kcm_mobile_hotspot", "kcm_mobile_power", "kcm_mobile_wifi", "kcm_mobile_wired",
            "kcm_cellular_network", "kcm_trash", "kwincompositing", "kcm_feedback"}


def sections():
    """The sections with only what is installed, and Advanced at the end."""
    import panels
    there, used, out = panels.FILES, set(), []
    for s in SECTIONS:
        used |= {t.kcm for t in s.tabs if isinstance(t, K)}
        out.append(s._replace(tabs=tuple(t for t in s.tabs if not isinstance(t, K) or t.kcm in there)))
    rest = sorted((K(k, panels.describe(k)[0]) for k in set(there) - used - NOT_HERE), key=lambda k: k.title.lower())
    if rest:
        out.append(Section("Advanced", "systemsettings", "Everything else Plasma has a panel for", tuple(rest)))
    return out
