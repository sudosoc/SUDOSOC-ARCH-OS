"""Every page of the window, in the order and the groups it shows them."""
from .about import About
from .boot import Boot
from .devices import Devices
from .health import Health
from .layers import Android, Windows
from .look import Themes, Wallpapers
from .overview import Overview
from .security import Security
from .updates import Updates

GROUPS = (
    ("", (Overview,)),
    ("Look", (Themes, Wallpapers, Boot)),
    ("Protection", (Security,)),
    ("Software", (Windows, Android, Updates)),
    ("Machine", (Devices, Health, About)),
)
