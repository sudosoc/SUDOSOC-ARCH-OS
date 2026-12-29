# The look

Three rules, applied to every surface:

- **Plate** - dark and flat, with two opposite corners cut.
- **Slash** - the red stroke of the mark. It means "this one is active".
- **Depth** - dark blue lies under a selection; it is never a second accent.

Everything is generated from one palette by `branding/identity`, so a theme
changes menus, buttons, icons, window frames, login, lock, power, splash and
boot menu together.

```
sudosoc-theme list
sudosoc-theme set arctic      # system files, then this session
sudosoc-theme off             # plain Plasma and your old panels again
```

The desktop is a status bar along the top and a dock that moves out of the way.
Its menu sorts programs by where they came from: Linux, Windows or Android. It
is its own Plasma shell package (`com.sudosoc.desktop`), so the panel layout you
had before is not modified - `off` brings it back.

## The top bar

The lamp says how open the machine is: green and Locked, or amber and Lab with
the time it has left. Click it for the switch, the scope, your address, updates
and the machine's load; middle-click switches at once. **Settings > Desktop >
Bar**, or:

```
sudosoc bar                             how it is
sudosoc bar show address scope load     pieces beside the lamp
sudosoc bar hide word                   only the light
sudosoc bar set clock=right height=30 stay=auto
sudosoc bar reset
```

## The dock

**Settings > Desktop > Dock** has all of it: what is on it, the name, picture and
command of each, its shape, colour, place and size, how running programs are
marked, and what stands beside them. The button with nine squares, or `Meta+A`,
stretches the dock into every program, sorted into folders by what they are for.
Drag one onto another to make a folder, or out of a folder to let it go;
right-click for the rest.

```
sudosoc dock look shape=round tint=ink mark=block
sudosoc dock drawer motion=rise icon=72
sudosoc dock show trash
sudosoc dock reset
```

## Account pictures

**Settings > Personal > Picture** has eleven packs, and places a photo of your
own in the circle. The pictures are drawn by `branding/avatars`; `packs.py` has
one line for each. A folder of PNG files put in `/usr/local/share/plasma/avatars`
becomes a pack of its own.

## Icons

Every icon is a drawing of the thing it stands for: a printer is a printer.
They share materials instead of a tile - the silver of the mark, blood red,
dark blue, charcoal, paper. The drawings are functions in
`branding/identity/art.py`, about a hundred and twenty of them, and the tables
at the end of that file say which names each one answers to. To add one, write
the function, add its names, and run `tests/check.sh`.

| Folder | Holds | Sizes |
|---|---|---|
| `apps`, `preferences` | the drawings | all |
| `devices` | the drawings | 24 px and up |
| `places` | folders, each with its subject in front | 24 px and up |
| `mimetypes` | a sheet with its type written on it | all |
| `symbolic` | one-colour glyphs for toolbars and the tray | all |

Programs with a logo of their own (Firefox, Wireshark, Krita...) keep it.

## Wallpapers

| Set | Pictures |
|---|---|
| With the mark | crest, reactor, smoke, silk, skyline, orbit, mesh, vault, cubes, hive, plates, spectrum, shell, stillness |
| Landscapes | blood-moon, eclipse, deep-blue, red-line, still-water, ash |
| Cyber | threat-map, operator, hexdump, fingerprint, radar, bastion, circuit, rain, ghost, tunnel |
| Neon and colour | neon-city, neon-grid, swarm, streams, girih, blueprint |

All are drawn at 3840 x 2160 by the code in `branding/wallpapers/src`: `make-set.py`
makes the first set, `cyber-set.py` the cyber and neon ones.

## Settings, and the right click menu

There is one Settings window. Its sections are on the left and each has tabs
along the top. Where there are many, as in Hardware and Advanced, the tabs are
groups and a second row under them has the pages. Plasma's own panels open inside it as tabs next to ours, and
anything that asks for System Settings lands there. A panel that ever takes the
window down is remembered and opened on its own from then on. To get Plasma's
window by itself: `/usr/bin/systemsettings`.

Date and time is ours, because Plasma's panel tries to set the clock before the
automatic one has let go of it, and fails with "Unable to set current time".

The desktop menu holds Change Wallpaper, Change Theme, Settings and Arsenal next
to the usual entries. In the file manager, *Create New* offers a script, a
Python file, a Markdown note and a finding report, and *Security* checks a file:
what it really is, its hashes, and what is written inside it. Deleting is red.
Which entries appear is yours to change in the file manager's settings; the
theme sets them once and does not touch them again.

## Boot splash

Three styles - `eclipse`, `slash`, `console` - with a password prompt for an
encrypted disk. This is the only part of the installer that can stop a machine
booting, because it edits `HOOKS` in `/etc/mkinitcpio.conf` and rebuilds the
initramfs. It backs the file up first, checks the edit landed, and if
`mkinitcpio` fails it restores the original and rebuilds again. If that second
rebuild fails too it says so loudly and tells you not to reboot.

## Palette

| Role | Hex |
|---|---|
| Black | `#0A0B0D` |
| Dark grey | `#1B1E23` |
| Light charcoal | `#3A3F47` |
| Dark blood red | `#A3141F` |
| Dark blue | `#16305A` |
| Off-white | `#E6E2DA` |

A theme of your own is a JSON file in `~/.local/share/sudosoc/themes`; copy one
from `themes/` and change the colours. The root half of `sudosoc-theme` reads
`/usr/share/sudosoc/themes`, so put it there as well for login and boot.
