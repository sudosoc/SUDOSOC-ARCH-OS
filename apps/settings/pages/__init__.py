"""The whole of Settings: sections down the side, tabs across the top.

A tab is either a page of ours (a class) or one of Plasma's panels (its
name, and what to call it here). Where a section holds more than a row can
show, its tabs are sorted into groups: the first row picks the group, the
second the page. A panel this machine does not have is left out; one that is
installed and not placed below turns up under Advanced > Other, so nothing
can be lost by being forgotten.
"""
from collections import namedtuple

from .about import About
from .bar import Bar
from .boot import Boot
from .changes import Changes
from .clean import Clean
from .clock import Clock
from .dock import Dock
from .everyday import Everyday
from .hands import Hands
from .health import Health
from .lan import Lan
from .layers import Android, Windows
from .lockscreen import LockScreen
from .look import Themes, Wallpapers
from .menu_page import Menu
from .others import Others
from .overview import Overview
from .paper import Paper
from .picture import Picture
from .power import Power
from .problem import Problem
from .search import Search
from .security import Security
from .shared import Shared
from .snapshots import Snapshots
from .startup import Startup
from .terminal_page import Terminal
from .updates import Updates
from .vpn import Vpn

# groups: ((name, tabs), ...) or nothing; tabs is always all of them in a row
Section = namedtuple("Section", "title icon about tabs groups", defaults=((),))
K = namedtuple("K", "kcm title words", defaults=("",))

SECTIONS = (
    Section("Overview", "sudosoc-app", "How this system stands right now", (Overview,)),
    Section("Look", "preferences-desktop-theme", "Themes, pictures, icons and motion", (
        Themes, Wallpapers, LockScreen, Terminal, Others, K("kcm_icons", "Icons"), K("kcm_cursortheme", "Pointer", "cursor mouse"), K("kcm_fonts", "Fonts", "text size"),
        K("kcm_animations", "Motion", "animation speed"), K("kcm_kwin_effects", "Effects", "blur wobbly"))),
    Section("Desktop", "preferences-desktop-virtual", "Windows, screens and what may interrupt you", (
        Menu, Bar, Dock, K("kcm_kwinoptions", "Window behaviour", "behaviour focus titlebar moving"), K("kcm_kwin_virtualdesktops", "Workspaces", "virtual desktops"), Hands,
        K("kcm_kwintabbox", "Task switcher", "alt tab"), K("kcm_notifications", "Notifications", "do not disturb popups"), Search,
        K("kcm_workspace", "Clicks", "feedback single double click"), K("kcm_activities", "Activities"))),
    Section("Display and sound", "preferences-desktop-display", "What you see and what you hear", (
        K("kcm_kscreen", "Display", "resolution scale monitor refresh"), K("kcm_nightlight", "Night light", "warm blue"), K("kcm_pulseaudio", "Sound", "volume speaker microphone audio"),
        K("kcm_soundtheme", "System sounds"))),
    Section("Network", "preferences-system-network", "Wi-Fi, cable, Bluetooth and your other devices", (
        K("kcm_networkmanagement", "Connections", "wifi ethernet ip dns"), Vpn, K("kcm_bluetooth", "Bluetooth"), Lan, Paper, K("kcm_printer_manager", "Printers", "print paper"),
        K("kcm_kaccounts", "Online accounts"), K("kcm_proxy", "Proxy"))),
    Section("Input", "preferences-desktop-keyboard", "Keyboard, mouse, touch and pen", (
        K("kcm_keyboard", "Keyboard", "layout arabic english language"), K("kcm_keys", "Shortcuts", "keys hotkeys"), K("kcm_mouse", "Mouse"), K("kcm_touchpad", "Touchpad"),
        K("kcm_tablet", "Drawing tablet"), K("kcm_touchscreen", "Touch screen"), K("kcm_gamecontroller", "Controller", "gamepad joystick"), K("kcm_virtualkeyboard", "On-screen keyboard"))),
    Section("Programs", "applications-all", "Linux, Windows and Android side by side", (
        Everyday, Windows, Android, Shared, K("kcm_componentchooser", "Defaults", "default browser mail"), K("kcm_filetypes", "File types", "associations open with"), K("kcm_autostart", "At login", "autostart startup"))),
    Section("Protection", "preferences-security", "Who and what gets in", (
        Security, K("kcm_screenlocker", "Screen lock", "password timeout"), K("kcm_firewall", "Firewall"), K("kcm_kwallet5", "Passwords", "wallet"), K("kcm_recentFiles", "History", "recent files privacy"))),
    Section("Personal", "preferences-system-users", "People, language and time", (
        K("kcm_users", "Users", "account password"), Picture, K("kcm_regionandlang", "Language", "region format"), Clock,
        K("kcm_access", "Accessibility", "zoom reader sticky"), K("kcm_spellchecking", "Spelling"), K("kcmspellchecking", "Spelling"))),
    Section("Power and start", "preferences-system-power-management", "From switching on to going to sleep", (
        Power, K("kcm_powerdevilprofilesconfig", "Sleep and lid", "suspend screen dim brightness"), Startup, Boot, K("kcm_smserver", "Leaving", "session logout restore"), K("kcm_sddm", "Login options", "automatic login"))),
    Section("System", "utilities-system-monitor", "Keep it current, whole and recoverable", (Problem, Updates, Clean, Snapshots, K("kcm_kup", "File backup", "backup copy restore external drive kup documents time machine"), Changes, Health, About)),
    Section("Hardware", "preferences-devices-cpu", "What is inside this machine, and what it can do", (), (
        ("Processor and memory", (K("kcm_cpu", "Processor", "cpu cores"), K("kcm_memory", "Memory", "ram"), K("kcm_interrupts", "Interrupts"))),
        ("Graphics", (K("kcm_glx", "OpenGL"), K("kcm_vulkan", "Vulkan"), K("kcm_egl", "EGL"), K("kcm_opencl", "OpenCL"), K("kcm_vaapi", "Video decoding", "va-api acceleration"),
                      K("kcm_edid", "Monitor", "edid"), K("kcm_kwinsupportinfo", "Compositor", "kwin support"), K("kcm_wayland", "Wayland"), K("kcm_xserver", "X server"))),
        ("Drives", (K("kcm_disks", "Drive health", "smart"), K("kcm_block_devices", "Partitions", "block devices"), K("kcm_device_automounter", "Connect by itself", "automount removable usb"),
                    K("kcm_solid_actions", "When plugged in", "device actions"))),
        ("Ports", (K("kcm_usb", "USB"), K("kcm_pci", "PCI"), K("kcm_bolt", "Thunderbolt"))),
        ("Sound and network", (K("kcm_audio_information", "Sound cards"), K("kcm_network", "Network cards"))),
        ("Sensors and power", (K("kcm_sensors", "Sensors", "temperature fan"), K("kcm_energyinfo", "Energy", "battery"))),
        ("Firmware", (K("kcm_firmware_security", "Firmware security", "bios uefi"),)))),
    Section("Advanced", "systemsettings", "The rest of what Plasma can change", (), (
        ("Single pieces of the look", (K("kcm_style", "Application style"), K("kcm_desktoptheme", "Panels and popups", "plasma style"), K("kcm_colors", "Colours"),
                                       K("kcm_kwindecoration", "Window frames", "decoration titlebar buttons"), K("kcm_splashscreen", "Splash screen"), K("kcm_nighttime", "Day and night"), K("kcm_fontinst", "Font files", "install font"))),
        ("Window manager", (K("kcm_kwinrules", "Window rules"), K("kcm_kwin_scripts", "Scripts", "kwin"), K("kcm_kwinscreenedges", "Screen edges", "tiling maximise drag"), K("kcm_kwinxwayland", "Old X11 programs"), K("kcm_kwintouchscreen", "Touch gestures"), K("kcm_qtquicksettings", "Drawing", "rendering qt quick"))),
        ("Search and folders", (K("kcm_baloofile", "File search", "index baloo"), K("kcm_plasmasearch", "What is asked", "krunner plugins"), K("kcm_krunnersettings", "Search box", "krunner"), K("kcm_webshortcuts", "Web search"), K("kcm_desktoppaths", "Folders", "desktop documents downloads paths"))),
        ("Background", (K("kcm_kded", "Services", "daemon"), K("kcm_cron", "Timed tasks", "cron schedule"), K("kcm_netpref", "Timeouts"))),
        ("Sharing", (K("kcm_krdpserver", "Remote desktop", "rdp"),)))),
)
OTHER = "Other"
# Plasma's own front page, its phone panels, what a page of ours does in full
# (clock, updates, about), and the choices a SUDOSOC theme
# makes as one. The last are under Advanced for whoever wants a single piece.
NOT_HERE = {"kcm_landingpage", "kcm_wallpaper", "kcm_lookandfeel", "kcm_plasmalogin", "kcm_mobile_hotspot", "kcm_mobile_power", "kcm_mobile_wifi", "kcm_mobile_wired",
            "kcm_cellular_network", "kcm_trash", "kcm_samba", "kwincompositing", "kcm_feedback",
            "kcm_clock", "kcm_updates", "kcm_about-distro"}


def sections():
    """The sections with only what is installed, and what nobody placed at the end."""
    import panels
    there, used, out = panels.FILES, set(), []

    def keep(tabs):
        used.update(t.kcm for t in tabs if isinstance(t, K))
        return tuple(t for t in tabs if not isinstance(t, K) or t.kcm in there)

    for s in SECTIONS:
        groups = tuple(g for g in ((n, keep(ts)) for n, ts in s.groups) if g[1])
        out.append(s._replace(tabs=keep(s.tabs) + tuple(t for _, ts in groups for t in ts), groups=groups))
    rest = tuple(sorted((K(k, panels.describe(k)[0]) for k in set(there) - used - NOT_HERE), key=lambda k: k.title.lower()))
    if rest:
        last = out[-1]
        out[-1] = last._replace(tabs=last.tabs + rest, groups=last.groups + ((OTHER, rest),))
    return [s for s in out if s.tabs]
