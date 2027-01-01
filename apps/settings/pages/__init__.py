"""The whole of Settings: sections down the side, and each opens on one page
of cards that shows all there is in it.

A card leads to a page of ours (a class) or to one of Plasma's panels (its
name, and what to call it here). The rule is where somebody would look for it:
everything that changes how the system looks is in Appearance, and nowhere
else; the same holds for the rest. A panel this machine does not have is left
out; one that is installed and not placed below turns up at the end of System,
so nothing can be lost by being forgotten.
"""
from collections import namedtuple

from .about import About
from .access import Access
from .atlogin import AtLogin
from .bar import Bar
from .boot import Boot
from .changes import Changes
from .clean import Clean
from .clock import Clock
from .defaults import Defaults
from .dock import Dock
from .effects import Effects
from .everyday import Everyday
from .hands import Hands
from .happened import Happened
from .health import Health
from .lan import Lan
from .language import Language
from .layers import Android, Windows
from .lockscreen import LockScreen
from .look import Themes, Wallpapers
from .menu_page import Menu
from .others import Others
from .overview import Overview
from .panes import Panes
from .paper import Paper
from .power import Power
from .problem import Problem
from .screenlock import ScreenLock
from .search import Search
from .security import Security
from .shared import Shared
from .signin import SignIn
from .snapshots import Snapshots
from .splash import Splash
from .startup import Startup
from .terminal_page import Terminal
from .touchkeys import TouchKeys
from .updates import Updates
from .users import Users
from .vpn import Vpn

# groups: ((name, tabs), ...), in the order of the page; tabs is all of them in a
# row, and is filled in by sections()
Section = namedtuple("Section", "title icon about groups tabs", defaults=((),))
K = namedtuple("K", "kcm title words", defaults=("",))

SECTIONS = (
    Section("Overview", "sudosoc-app", "How this system stands right now", (("", (Overview,)),)),
    Section("Appearance", "preferences-desktop-theme", "Everything that changes how the system looks", (
        ("The whole look", (Themes, Wallpapers, LockScreen)),
        ("Bar, dock and menu", (Bar, Dock, Menu, Panes)),
        ("Pieces", (K("kcm_icons", "Icons"), K("kcm_cursortheme", "Pointer", "cursor mouse"), K("kcm_fonts", "Fonts", "text size"), Terminal, Others)),
        ("Movement", (Effects, Splash, K("kcm_kwin_effects", "Every effect", "kwin effects list"))),
        ("Single parts of a theme", (K("kcm_colors", "Colours"), K("kcm_style", "Application style"), K("kcm_desktoptheme", "Other panel styles", "plasma style"),
                                     K("kcm_kwindecoration", "Window frames", "decoration titlebar buttons"), K("kcm_fontinst", "Font files", "install font"))))),
    Section("Windows", "preferences-desktop-virtual", "How windows behave, and how to move between them", (
        ("", (K("kcm_kwinoptions", "Window behaviour", "behaviour focus titlebar moving"), K("kcm_kwin_virtualdesktops", "Workspaces", "virtual desktops"), K("kcm_kwintabbox", "Task switcher", "alt tab"),
              Hands, K("kcm_kwinscreenedges", "Screen edges", "tiling maximise drag"), K("kcm_workspace", "Clicks", "feedback single double click"))),
        ("For those who want more", (K("kcm_kwinrules", "Window rules"), K("kcm_kwin_scripts", "Scripts", "kwin"), K("kcm_activities", "Activities"), K("kcm_kwintouchscreen", "Touch gestures"),
                                     K("kcm_kwinxwayland", "Old X11 programs"), K("kcm_qtquicksettings", "Drawing", "rendering qt quick"))))),
    Section("Notifications", "preferences-desktop-notification", "What may interrupt you, and how", (("", (K("kcm_notifications", "Notifications", "do not disturb popups"),)),)),
    Section("Display", "preferences-desktop-display", "Screens, brightness and night light", (
        ("", (K("kcm_kscreen", "Screens", "display resolution scale monitor refresh"), ScreenLock, K("kcm_nightlight", "Night light", "warm blue"), K("kcm_nighttime", "Day and night", "sunrise sunset"))),)),
    Section("Sound", "preferences-desktop-sound", "What you hear, and what hears you", (
        ("", (K("kcm_pulseaudio", "Volume and devices", "sound volume speaker microphone audio"), K("kcm_soundtheme", "System sounds"))),)),
    Section("Network", "preferences-system-network", "Wi-Fi, cable, VPN and what is shared", (
        ("", (K("kcm_networkmanagement", "Connections", "wifi ethernet ip dns"), Vpn, Lan, K("kcm_proxy", "Proxy"))),
        ("Accounts and reach", (K("kcm_kaccounts", "Online accounts"), K("kcm_krdpserver", "Remote desktop", "rdp"), K("kcm_netpref", "Timeouts"))))),
    Section("Devices", "preferences-system-bluetooth", "Bluetooth, printers and what you plug in", (
        ("", (K("kcm_bluetooth", "Bluetooth"), K("kcm_printer_manager", "Printers", "print paper"), Paper)),
        ("When something is plugged in", (K("kcm_device_automounter", "Connect by itself", "automount removable usb"), K("kcm_solid_actions", "When plugged in", "device actions"), K("kcm_bolt", "Thunderbolt"))))),
    Section("Keyboard and mouse", "preferences-desktop-keyboard", "Keys, pointer, touch and pen", (
        ("", (K("kcm_keyboard", "Keyboard", "layout arabic english language"), K("kcm_keys", "Shortcuts", "keys hotkeys"), K("kcm_mouse", "Mouse"), K("kcm_touchpad", "Touchpad"))),
        ("More to hold", (TouchKeys, K("kcm_touchscreen", "Touch screen"), K("kcm_tablet", "Drawing tablet"), K("kcm_gamecontroller", "Controller", "gamepad joystick"))))),
    Section("Programs", "applications-all", "Linux, Windows and Android side by side", (
        ("", (Access, Defaults, K("kcm_filetypes", "File types", "associations open with"), AtLogin, Everyday)),
        ("Other systems", (Windows, Android, Shared)))),
    Section("Search and folders", "system-search", "What is found, and where things are kept", (
        ("", (Search, K("kcm_baloofile", "File search", "index baloo"), K("kcm_plasmasearch", "What is asked", "krunner plugins"), K("kcm_krunnersettings", "Search box", "krunner"),
              K("kcm_webshortcuts", "Web search"), K("kcm_desktoppaths", "Folders", "desktop documents downloads paths"), K("kcm_recentFiles", "Recent files", "recent history privacy"))),)),
    Section("Protection", "preferences-security", "Who and what gets in", (
        ("", (Security, Happened, K("kcm_firewall", "Firewall"), K("kcm_kwallet5", "Passwords", "wallet"))),)),
    Section("Accounts and language", "preferences-system-users", "People, language and time", (
        ("", (Users, Language, Clock)),
        ("Help with reading and writing", (K("kcm_access", "Accessibility", "zoom reader sticky"), K("kcm_spellchecking", "Spelling"), K("kcmspellchecking", "Spelling"))))),
    Section("Power and start", "preferences-system-power-management", "From switching on to going to sleep", (
        ("", (Power, K("kcm_smserver", "Leaving", "session logout restore"))),
        ("Starting", (Boot, Startup, SignIn)))),
    Section("System", "utilities-system-monitor", "Keep it current, whole and recoverable", (
        ("", (Updates, Problem, Clean, Health, About)),
        ("Going back", (Snapshots, K("kcm_kup", "File backup", "backup copy restore external drive kup documents time machine"), Changes)),
        ("Background", (K("kcm_kded", "Services", "daemon"), K("kcm_cron", "Timed tasks", "cron schedule"))))),
    Section("Hardware", "preferences-devices-cpu", "What is inside this machine, and what it can do", (
        ("Processor and memory", (K("kcm_cpu", "Processor", "cpu cores"), K("kcm_memory", "Memory", "ram"), K("kcm_interrupts", "Interrupts"))),
        ("Graphics", (K("kcm_glx", "OpenGL"), K("kcm_vulkan", "Vulkan"), K("kcm_egl", "EGL"), K("kcm_opencl", "OpenCL"), K("kcm_vaapi", "Video decoding", "va-api acceleration"),
                      K("kcm_edid", "Monitor", "edid"), K("kcm_kwinsupportinfo", "Compositor", "kwin support"), K("kcm_wayland", "Wayland"), K("kcm_xserver", "X server"))),
        ("Drives and ports", (K("kcm_disks", "Drive health", "smart"), K("kcm_block_devices", "Partitions", "block devices"), K("kcm_usb", "USB"), K("kcm_pci", "PCI"))),
        ("Sound, network and sensors", (K("kcm_audio_information", "Sound cards"), K("kcm_network", "Network cards"), K("kcm_sensors", "Sensors", "temperature fan"), K("kcm_energyinfo", "Energy", "battery"),
                                        K("kcm_firmware_security", "Firmware security", "bios uefi"))))),
)
# What a section was called up to 0.13, for whoever still asks for it.
WERE = {"look": "Appearance", "desktop": "Windows", "display and sound": "Display", "input": "Keyboard and mouse", "personal": "Accounts and language", "advanced": "System"}
# Plasma still asks for its own by name, and so do its notices and menus.
TAKEN = {"kcm_componentchooser": "Defaults", "kcm_autostart": "At login", "kcm_screenlocker": "Screen off and lock", "kcm_users": "Users", "kcm_regionandlang": "Language", "kcm_powerdevilprofilesconfig": "Power",
         "kcm_sddm": "Signing in", "kcm_animations": "Motion and effects", "kcm_splashscreen": "Splash screen", "kcm_virtualkeyboard": "On-screen keyboard", "kcm_plasmakeyboard": "On-screen keyboard", "kcm_clock": "Date and time", "kcm_updates": "Updates", "kcm_about-distro": "About", "picture": "Users", "login options": "Signing in", "screen lock": "Screen off and lock",
         "sleep and lid": "Power", "motion": "Motion and effects"}
OTHER = "Other"
# Plasma's own front page, its phone panels, what a page of ours does in full
# (clock, updates, about), and the choices a SUDOSOC theme
# makes as one. The last are at the end of Appearance for
# whoever wants a single piece.
NOT_HERE = {"kcm_landingpage", "kcm_wallpaper", "kcm_lookandfeel", "kcm_plasmalogin", "kcm_mobile_hotspot", "kcm_mobile_power", "kcm_mobile_wifi", "kcm_mobile_wired",
            "kcm_cellular_network", "kcm_trash", "kcm_samba", "kwincompositing", "kcm_feedback",
            "kcm_clock", "kcm_updates", "kcm_about-distro",
            # slow to open, or without what our page shows at a glance
            "kcm_componentchooser", "kcm_autostart", "kcm_screenlocker", "kcm_users", "kcm_regionandlang", "kcm_powerdevilprofilesconfig", "kcm_sddm", "kcm_animations", "kcm_splashscreen", "kcm_virtualkeyboard", "kcm_plasmakeyboard"}


def sections():
    """The sections with only what is installed, and what nobody placed at the end
    of System."""
    import panels
    there, used, out = panels.FILES, set(), []

    def keep(tabs):
        used.update(t.kcm for t in tabs if isinstance(t, K))
        return tuple(t for t in tabs if not isinstance(t, K) or t.kcm in there)

    for s in SECTIONS:
        groups = tuple(g for g in ((n, keep(ts)) for n, ts in s.groups) if g[1])
        out.append(s._replace(groups=groups, tabs=tuple(t for _, ts in groups for t in ts)))
    rest = tuple(sorted((K(k, panels.describe(k)[0]) for k in set(there) - used - NOT_HERE), key=lambda k: k.title.lower()))
    if rest:
        i = next(i for i, s in enumerate(out) if s.title == "System")
        out[i] = out[i]._replace(tabs=out[i].tabs + rest, groups=out[i].groups + ((OTHER, rest),))
    return [s for s in out if s.tabs]
