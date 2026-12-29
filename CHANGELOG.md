# Changes

## 0.6.0 - 2026-12-29

**Added**
- Arsenal is now the one store: programs and security tools from Arch,
  BlackArch, Flathub and the AUR, with pictures, descriptions and a choice of
  source. It takes over from Discover, which could not find most of the tools.
- The menu can be changed: pin, hide, icon size, which entries it has. It has a
  Settings entry, and right-clicking a program adds it to the dock or the
  desktop, or opens its page in Arsenal.
- The dock can be changed: a + at its end, a page in Settings and `sudosoc dock`
  add programs, folders, links and actions, and choose how it hides. A strip at
  the bottom edge, in the middle, brings it up.
- Hardware in Settings, with everything Info Center had.
- One notice a day when updates are waiting, Flathub and the AUR included.
- Health says when nothing accelerates the drawing, and why animations are off.

**Changed**
- Advanced is sorted into groups with a second row of tabs.
- The prompt shows who you are and the system, on plates in the theme's colours,
  and says when a command failed or took long.
- Scroll bars are wider, with a track, and light up under the pointer.
- Entries that did the same job as another left the menu; see hidden.txt.

**Fixed**
- Drop-down lists had no arrow and were too tall.
- Rows ran out of their card in some of Plasma's panels.
- "Unable to set current time" when choosing a time zone.

## 0.5.0 - 2026-12-28

**Added**
- One Settings window. SUDOSOC Settings and Plasma's System Settings are now the
  same thing: sections, each with tabs, and one search over all of it.
- Snapshots before every package operation, and a way back. See docs/RECOVERY.md.
- `sudosoc update`: the Arch news first, then a snapshot, then everything.
- Arsenal shows the script of an AUR package before running it.
- Welcome, for the first time you log in.
- The installer asks for a browser.
- One folder for Linux, Windows and Android, and one *Open with* for the three.
- Inspect: what a file really is, before opening it.
- `tests/full.sh`: a full install on a clean Arch, run on GitHub every week.

**Changed**
- The right click menus: our entries on the desktop, Create New templates, a
  Security group, denser rows, and red for what deletes.

## 0.4.0 - 2026-12-28

**Added**
- Icons drawn per subject: about 120 drawings covering the programs, settings
  pages, devices, folders and file types Plasma asks for.
- Fourteen 4K wallpapers with the mark, and two supplied artworks.
- SUDOSOC Settings rebuilt: an overview, eleven pages in groups, search, and a
  System health page that finds problems and fixes them.
- `sudosoc`, one command for everything, with completion and `sudosoc upgrade`.
- `tests/check.sh`, run on every push.

**Changed**
- The project folder: `installer/`, `apps/`, `bin/`, `branding/`, `docs/`.
- An installer run of some stages no longer reports the others as failures.
- The password prompt cannot be sent empty, and cancelling says so in words.

**Fixed**
- The login screen hid its password box on any screen but 1920x1080.
- The boot menu fell back to 640x480 on unusual screen sizes.
- Settings froze at start while it asked for updates.
- The prompt showed boxes on the bare console.

## 0.3.0 - 2026-12-28

- A new identity on every surface, generated from one palette.

## 0.2.0 and earlier

- The installer, the Windows and Android layers, Arsenal, hardening with lab and
  locked modes, and the first themes.
