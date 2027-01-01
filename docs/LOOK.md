# The look

Three rules, applied to every surface, from the boot menu to the last window:

- **Glass** - one material. What lies on the desktop is a frosted pane with a light
  edge, it floats, and the gap around it is the same everywhere.
- **Slash** - red means "on" or "chosen", and nothing else. The stroke of the mark
  stands beside what is active.
- **Measure** - three corners (window, card, button), one scale of words, three
  speeds. They are `FORM` in `branding/identity/core.py`; a surface takes its
  numbers from there, and `tests/form.py` refuses one that brings its own.

Everything is generated from one palette by `branding/identity`, so a theme
changes menus, buttons, icons, window frames, login, lock, power, splash and
boot menu together.

```
sudosoc-theme list
sudosoc-theme set arctic      # system files, then this session
sudosoc-theme light           # by day; dark goes back
sudosoc-theme off             # plain Plasma and your old panels again
```

The desktop is a status bar along the top and a dock that moves out of the way.
Its menu sorts programs by where they came from: Linux, Windows or Android. It
is its own Plasma shell package (`com.sudosoc.desktop`), so the panel layout you
had before is not modified - `off` brings it back.

Every theme has a day half and a night half that belong together. By day the
icons, the mark and the glass change with the rest.

## The lock and login screens

The password is typed behind frosted glass, and there are eight ways to do it:
frosted, eclipse (each letter is a spark on a ring), the gate, orb, panel, people,
island and console. **Settings > Appearance > Lock screen** has twelve designs made of
them. Any of them is a start:
drag the pieces about - clock, date, weather, what is playing, battery, a line of
your own and more - give each a style, a size and a colour, put your own picture
behind, and keep it under a name. The login screen can be made to look like it.

```
sudosoc lock use console        a ready design, or one of yours
sudosoc lock save mine
sudosoc lock login              the login screen too
sudosoc lock keyboard button    no keyboard on the screen until you ask for it
sudosoc lock keys letters       never the pad of figures
sudosoc lock echo key           light up the key as well
sudosoc lock letters spark      how a letter of the password arrives
sudosoc lock picture ash        a picture of its own; "theme" goes back
```

The keyboard on the screen comes by itself: letters, or a pad when your password
is figures alone. To know that, one word is kept after you got in, "letters" or
"numbers", for each person. The pad tells whoever stands there that the password
is figures; `sudosoc lock keys letters` hides that.

The glass moves with every letter, so you know that it arrived. A key pressed on
the screen starts the wave where it is. A letter of the real keyboard always
starts it at the same place, so the screen does not say which one it was; `echo
key` gives that up to light the key. Without graphics the glass is plain plates.

The keyboard of the desktop looks the same and writes into any program. **Control
centre > Keyboard** turns it on, or `sudosoc control keyboard on`. **Settings >
Keyboard and mouse > On-screen keyboard** has its languages, which the key with the
globe goes through, and whether it comes with every click or only with a touch.

## See it first

Themes, Wallpapers, Lock screen, Bar, Dock, Menu, Panels and popups, Motion and
effects, and Splash screen have a picture at the top. What you choose changes the
picture; **Apply** changes the desktop and **Undo** the picture. What is *on* the
dock, and pieces you drag there, change at once.

## Motion

**Settings > Appearance > Motion and effects**: how windows come and go, how menus
appear, what happens to a window that is put away, and how fast all of it is. The
effects are KWin's own kind and live in `branding/motion`; KWin needs a graphics
driver with 3D for those that are drawn.

## Splash screens

One is shown while the machine boots (**Power and start > Boot and login**), and
another between the login and the desktop (**Appearance > Splash screen**). The
second kind is in `branding/shell/splashes`: one file each, which Plasma tells how
far it is, from 1 to 6.

## The top bar

At its right end are two centres. The first has the switches of every day as
tiles: network, Bluetooth, protection, sound, light, power. Click one to switch
it, its arrow to choose, and the pencil to say which there are. The second keeps
what programs told you, by program, with the month and *Do not disturb*, for an
hour or until you say. It keeps quiet by itself while you share the screen.

The lamp says how open the machine is: green and Locked, or amber and Lab with
the time it has left. Click it for the switch, the scope, your address, updates
and the machine's load; middle-click switches at once. **Settings > Appearance >
Bar**, or:

```
sudosoc bar                             how it is
sudosoc bar show address scope load     pieces beside the lamp
sudosoc bar hide word                   only the light
sudosoc bar set clock=right height=30 stay=auto
sudosoc bar show running                what is open, and what was put away
sudosoc bar set run=pills only=away     how it looks, and which windows
sudosoc bar reset
```

## The dock

**Settings > Appearance > Dock** has all of it: what is on it, the name, picture and
command of each, its shape, colour, place and size, how running programs are
marked, and what stands beside them. The button with the mark, or `Meta+A`,
stretches the dock into every program, sorted into folders by what they are for.
The button itself can stand anywhere among the programs: drag it. Its picture,
its keys and what is behind the open drawer - dimmed, blurred, glass - are on the
same page. Drag one onto another to make a folder, or out of a folder to let it go;
right-click for the rest.

```
sudosoc dock look shape=round tint=ink mark=block
sudosoc dock drawer motion=rise icon=72
sudosoc dock show trash
sudosoc dock reset
```

## Account pictures

**Settings > Accounts and language > Picture** has eleven packs, and places a photo of your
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
| By day | porcelain, morning, contour, draft |
| Landscapes | blood-moon, eclipse, deep-blue, red-line, still-water, ash |
| Cyber | threat-map, operator, hexdump, fingerprint, radar, bastion, circuit, rain, ghost, tunnel |
| Neon and colour | neon-city, neon-grid, swarm, streams, girih, blueprint |

All are drawn at 3840 x 2160 by the code in `branding/wallpapers/src`: `make-set.py`
makes the first set, `cyber-set.py` the cyber and neon ones, `day-set.py` those for the day.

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
