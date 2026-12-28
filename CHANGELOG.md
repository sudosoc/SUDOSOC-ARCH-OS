# Changes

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
