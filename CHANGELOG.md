# Changes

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
