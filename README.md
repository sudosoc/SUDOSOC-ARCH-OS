# SUDOSOC ARCH OS

One system that runs Linux, Windows and Android software side by side, with a
security toolkit on top and an identity of its own from the boot menu to the
file icons. The desktop is KDE Plasma, and only that: the menu, the bar, the dock
and Settings are built on it.

Guides, the manual and the licence: **[os.sudosoc.com](https://os.sudosoc.com)**

![The desktop](docs/screenshots/desktop.jpg)

| | |
|---|---|
| ![Launcher](docs/screenshots/launcher.jpg) | ![Settings](docs/screenshots/sudosoc-settings.jpg) |
| ![Files](docs/screenshots/files.jpg) | ![Arsenal](docs/screenshots/arsenal.jpg) |
| ![Terminal](docs/screenshots/terminal.jpg) | ![Customising it](docs/screenshots/terminal-customise.jpg) |
| ![Right click](docs/screenshots/menu.jpg) | ![Plasma's panels, in the same window](docs/screenshots/system-settings.jpg) |

## Install

On Arch Linux, as a normal user with `sudo`:

```bash
git clone https://github.com/sudosoc/SUDOSOC-ARCH-OS.git ~/SUDOSOC-ARCH-OS
cd ~/SUDOSOC-ARCH-OS && ./install.sh
```

About 25 GB and 30 to 90 minutes. `./install.sh --dry-run` prints every command
and changes nothing. A fresh system with no user yet, every option, updating and
removing are in [docs/INSTALL.md](docs/INSTALL.md).

## Use

```
sudosoc                    how things stand
sudosoc settings [page]    everything there is to set, in one window
sudosoc update             everything: Arch, Flathub, the AUR and SUDOSOC
sudosoc snapshot           a way back when an update breaks something
sudosoc history            what changed, who did it, and how to take it back
sudosoc hardware           what this machine is made of, and its drivers
sudosoc arsenal [words]    find programs and security tools, install, remove
sudosoc dock               what is on the dock, and how it hides
sudosoc bar                what the top bar shows, and where
sudosoc keys               every shortcut on one board
sudosoc fix <problem>      no sound, no internet, a printer: why, and a way out
sudosoc clean              where the room on the disk went, and what can go
sudosoc menu               the menu, and the security tools in it
sudosoc monitor            everything the machine is doing
sudosoc theme set <id>     change everything on screen at once
sudosoc mode lab|locked    open for testing, or closed for daily use
sudosoc scope set <net>    the targets security tools may be aimed at
sudosoc terminal           the terminal, and how it looks
sudosoc run <file.exe>     a Windows program
sudosoc open <file>        open anything with Linux, Windows or Android
sudosoc everyday           a program for each everyday job
sudosoc vpn add <file>     a private network from the file you were given
sudosoc lan share <folder> a folder for other machines on your network
sudosoc share              one folder all three can see
sudosoc upgrade <part>     one part of the installer again
```

## What this actually is

This is not a new kernel and not a new operating system written from scratch.
It is an Arch Linux system configured so that three application ecosystems run
on it at the same time:

| Layer   | How it runs                               | Honest limits                                                    |
|---------|-------------------------------------------|------------------------------------------------------------------|
| Linux   | Natively                                  | None                                                              |
| Windows | Wine / Proton translating the Win32 API   | Not 100%. Anti-cheat, kernel drivers and some DRM will not run.    |
| Android | Waydroid — a container on the host kernel | Needs a real kernel with binder. Will not work inside WSL.         |

Anything claiming a single OS that runs all three *natively* is wrong: Windows
programs need the NT kernel and a closed-source Win32, Android needs Binder,
ART and SurfaceFlinger. Translation layers are the only honest answer, and they
are good enough that most software just works.

## Documentation

| | |
|---|---|
| [Installing, updating, removing](docs/INSTALL.md) | Requirements, options, logs, after the first restart |
| [Programs, the menu and the dock](docs/PROGRAMS.md) | Arsenal, and making the desktop yours |
| [The terminal](docs/TERMINAL.md) | The status bar, the scope, the journal, keys, making it yours |
| [Updates and the way back](docs/RECOVERY.md) | News first, snapshots, undoing an update |
| [Protection](docs/SECURITY.md) | Arsenal, the two modes, what is hardened and what is not |
| [The look](docs/LOOK.md) | Themes, icons, wallpapers, boot splash, making your own |
| [When something is wrong](docs/TROUBLESHOOTING.md) | Ways out, and the known limits |
| [How it is put together](docs/ARCHITECTURE.md) | The folders, the rules, adding to it |
| [Changes](CHANGELOG.md) | What each version brought |

## Language

Everything in the terminal -- bootstrap, installer, `sudosoc-android`,
`sudosoc doctor` -- is English. The Linux virtual console has no bidirectional
text and no glyph joining, so Arabic renders there as disconnected garbage,
and that console is where most of this runs.

Arsenal is the exception, because it is a real GUI: English by default, with
a language button in the header that switches the whole interface and the
tool descriptions to Arabic. The choice is remembered in
`~/.config/sudosoc/arsenal.conf`.

## Roadmap

1. `archiso` profile so this ships as a bootable ISO rather than a script
2. Arsenal: tool groups, saved sets, export and import
3. ARM64 support

## Licence

MIT.

Bundled work by others: the small glyphs are Material Symbols Sharp by Google
(Apache 2.0); the fonts are Chakra Petch and IBM Plex Sans Arabic (SIL OFL, texts
in `branding/fonts`). SUDOSOC ARCH OS is based on Arch Linux and is not an
official Arch Linux project.
