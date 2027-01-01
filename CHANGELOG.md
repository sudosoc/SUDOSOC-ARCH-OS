# Changes

## 0.15.0 - 2027-01-01

**See it first.** A page that changes how something looks has a picture of it at
the top, at its true size. What you choose goes to the picture; Apply puts it on
the desktop, and Undo puts the picture back.

**Added**
- **Bar**: what is running has a place on it, and so has a window that was put
  away. Pictures, names, plates or dots; every window, or only those put away.
- **Motion and effects**: nine ways for a window to come and go that are ours
  (Glass, Rise, Drop, Unfold, Slash, Ember, Signal, Pixels, Focus), how menus
  appear, and one slider for the speed of everything.
- **Splash screen**: seven new ones between the login and the desktop, among them
  a hand that is scanned, a radar and a heartbeat.
- **Panels and popups**: what they are made of, their corners and their edge.
- **Lock screen**: a picture of its own, 24 new shapes for its pieces, and eight
  ways for a letter of the password to arrive.
- **Programs and permissions**: what each program may reach, every program that may
  reach one thing, and a switch to take it away.
- **Connections in the control centre**: cable and Wi-Fi in one list, with the
  password asked for in its place.
- **On-screen keyboard**: 38 languages, a key that goes through those you chose, and
  the glass of the lock screen.
- **Fix a problem** checks everything at once, knows seven more problems and takes
  your own words. **Clean up** shows the disk as a ring and removes what you tick in
  one go. **About** says what is in the machine and what is new.
- Pages of ours in place of slow ones: Defaults, At login, Users, Language, Power,
  Screen off and lock, Signing in.

**Changed**
- Themes, day and night, a snapshot, old downloads and a service that hangs no
  longer ask for the password. Everything else that changes the system does, once.
- A theme changes in about a second. The boot image follows in the background.
- The programs button stands in the middle of the dock and carries the mark.
- Only what At login lists starts at login; what was open last time does not.
- The lock's settings are with Display. The account's picture is chosen by clicking
  it in Users, and is the same everywhere.
- Notifications fill the height of the screen. Details, at the foot of Settings and
  Arsenal, can be dragged taller.
- The terminal no longer writes LAB beside the folder.

**Fixed**
- "Wired connection deactivated" again and again: two programs managed the network.
- Day and night sometimes did nothing, or stopped half-way.
- The bar could not be lower than 44 pixels.
- The Arch logo in place of our splash at boot, on machines that start from one
  file and on those with NVIDIA.
- History was empty, and the chooser of default programs had no programs.
- Health says why a service failed, and starting it again works or says why not.
- The keyboard on the screen went away when a field was clicked with the mouse.

## 0.14.0 - 2027-01-01

**One look.** The bar, the dock, the menus, the popups, the windows, Settings,
Arsenal, the monitor and the terminal are made of the same glass as the lock
screen. There is one measure for all of it: three corners, one scale of words,
three speeds, and red for what is on or chosen.

**Added**
- A window frame of our own, round at all four corners, with glass in its title.
  It is built on the machine and replaces a slower one made of pictures.
- The bar floats, as the dock does. `sudosoc bar set float=no` puts it back.
- The keyboard on the screen has the looks of the one on the lock screen, in
  English and Arabic. Its tile is in the control centre, or `sudosoc-control
  keyboard on`. It is off until asked for.
- Kate and KWrite show code in the colours of the theme, by day and by night.
- An update that makes our windows slower to open, or that brings a size, a
  corner or a speed of its own, no longer passes the tests.

**Changed**
- The boot menu lies on a pane of glass, and the disk's password box is the one
  of the lock screen. Folders have round corners. GTK windows are round too.
- Settings opens each section on one page of cards instead of rows of tabs.
  Everything that changes how the system looks is in Appearance; Display, Sound,
  Devices and Notifications have places of their own; Advanced is gone, and what
  was in it stands where one would look for it.
- A page that takes a moment says so at once instead of standing still.
- Arsenal opens at once and reads its lists beside the window.
- By day the shadows are lighter.

**Fixed**
- A notification closed the menu that was open and took the keyboard from the
  program one was writing in. It no longer touches either.
- The window of the shortcuts had nothing behind its list, so the picture on the
  desktop shone through the words.
- A grey mark stood in the corner of the button that Enter presses.
- The file manager cut short the line that counts its files.
- A panel was shut out of Settings for good when the window was closed while the
  panel opened. It now takes two real failures.

## 0.13.0 - 2026-12-31

**Added**
- The lock and login screens are of frosted glass, with eight ways to type the
  password: frosted, eclipse, the gate, orb, panel, people, island and console.
- A glass keyboard that comes by itself, or a pad of figures for who signs in
  with figures alone. It can be set to come only when asked.
- The glass answers what is typed: from the key on the screen, or from one fixed
  place for the real keyboard, so that it does not say which key it was. Lighting
  the key as well is a choice.

**Changed**
- The twelve designs are new, and Settings shows each as it really looks. A
  design chosen before is replaced by the first of them; the picture stays.
- The way out is part of the picture: the glass clears when the password is right.

## 0.12.0 - 2026-12-31

**Added**
- A control centre and a notification centre on the bar, in place of a row of
  small icons.
- Settings > System > Fix a problem: finds why there is no sound, no internet, no
  printer and so on, step by step, and asks before each repair. `sudosoc fix`.
- Settings > System > Clean up: where the room on the disk went, and what can go,
  each with what you would notice. `sudosoc clean`.
- Space in the file manager shows what is in a file. Nothing in it runs.
- One search for programs, files and what is in them, Settings, actions and
  security tools by what you want to do.
- Meta+Shift+T copies words out of anything on the screen, Arabic and English.
- Meta+/ shows every shortcut on one board, each a click from being another.
- Settings > Desktop > Gestures: corners, edges and touchpad, each with an action
  or a command of yours.
- The welcome asks for the network and your picture, and copies files from a
  Windows on the same computer.
- Settings > Look > Lock screen: twelve designs, ten kinds of pieces to place by
  hand, and the login screen to match.
- 138 line icons of our own, in the system's menus, trays and power buttons too.
- The programs button can stand anywhere on the dock, with a picture, keys and a
  background of your choice.
- Popups of our own, also for files being copied, with pause and stop.
- Our windows that are open follow a change of theme by themselves.
- Every theme has a day half, with four wallpapers made for it. Every button says what it does when pointed at.

**Changed**
- One system monitor: ours. Ctrl+Shift+Esc opens it, and Plasma's is gone.
- The box drawn on the desktop with the mouse is ours, in the colours of the theme.

**Fixed**
- *Switch user* and the on-screen keyboard of the lock screen did nothing.
- By day some icons stayed white, and parts of the desktop stayed dark.

## 0.11.0 - 2026-12-31

**Added**
- [os.sudosoc.com](https://os.sudosoc.com): the guides, a manual of every command,
  hardware, changes and the licence, made from this repository (`site/build.py`).
- How to put the system on an external disk, in docs/INSTALL.md.
- A program for each everyday job: video, music, office, mail, notes, pictures,
  recording, passwords, remote screens, torrents, scanning. A machine that is
  updated is asked first. `sudosoc everyday`.
- About a thousand kinds of file open in the right program. Your own choices win.
- Firefox, Thunderbird, LibreOffice, GIMP, OBS, KeePassXC and GTK programs follow
  the theme. Settings > Look > Other programs gives one its own look back.
- Settings > Network: VPN from a file, folders shared with other machines,
  printers and scanners. Each opens its door in the firewall and shuts it again.
- Settings > System > File backup: your own files on an external disk.
- A test that lives through an ordinary day, which every release has to pass.

**Fixed**
- On a fresh Arch the download mirrors were not ranked by speed: the program that
  does it could not be installed right after multilib was turned on.
- KDE's own Welcome Center opened next to ours on the first start.
- Adding BlackArch stopped the installer to ask about an update it does anyway.
- Going back to a snapshot in the same second it was taken was refused.

## 0.10.0 - 2026-12-30

**Added**
- The installer looks at the machine and brings what it needs: the processor's
  corrections, NVIDIA's driver for GTX 16, RTX 20 and newer, sound firmware,
  firmware updates, power modes, and ASUS laptop controls. `sudosoc hardware`.
- A spare kernel (linux-lts), one line below the usual one in the boot menu.
- Memory that is kept compressed, and a program that is closed, by name, before
  a full memory brings the whole machine to a stop.
- Settings > Power: power modes, the battery, and hibernating. It is off until
  you turn it on, and is tried once to see that the machine comes back.
- Settings > Start-up: how long starting takes, what takes it, and what can wait
  a minute or stay off.
- Settings > What changed: every program that came, went or was updated and every
  changed file under /etc, with who did it and the way back, file by file if you like. Files that hold
  passwords or keys are never copied. `sudosoc history`.
- A program can be started on the stronger of two graphics cards, once from its
  right-click menu or always.

**Fixed**
- Snapshots on a disk that is not btrfs could be refused for want of room when
  there was enough: an old copy of the code sat below the new one.

**Removed**
- GNOME and Hyprland from the installer. SUDOSOC OS is built on KDE Plasma, and
  the other two never had the menu, the bar or the dock. A machine that has one
  of them keeps it.

## 0.9.0 - 2026-12-29

**Added**
- A SUDOSOC tab in the menu: Offensive, Defensive, Digital Forensics and
  Incident Response, with 35 tabs inside them down to the tools. What is not
  installed is there too, one click from its page in Arsenal.
- The menu is yours: tabs and tabs inside tabs, their names, pictures, order and
  contents; a title that is the logo, your name or your words, with six motions;
  cards or pictures, and any size. `sudosoc menu` and Settings > Desktop > Menu.
- A button on the dock, and `Meta+A`, that stretch it into every program, in
  folders. Drag one program onto another to make a folder.
- The dock's shape, colour, place, spacing and marks can be changed, and so can
  the name, picture and command of anything on it.
- System Monitor: a dashboard, and pages for processes, processor, memory, disks,
  network, services, security and the journal. It marks programs that run from a
  temporary folder, from memory alone, or whose file is gone.
- Sixteen wallpapers in two new sets, Cyber and Neon and colour.

**Changed**
- Arsenal has a new picture: a blade and a wrench out of the case that holds the
  rest. Buttons and menus use line drawings of one family instead of small
  pictures that looked like emoji.
- System Monitor takes the place of Plasma's, `Meta+Esc` included, and the menu's
  own editor that of the KDE Menu Editor.

**Removed**
- The nexus and moonrise wallpapers. A desktop that shows one of them gets the
  theme's own.

**Fixed**
- "All settings" no longer lists itself among the settings in the menu.

## 0.8.0 - 2026-12-29

**Added**
- `sudosoc update` brings everything up to date in one go: Arch, Flathub, the
  AUR and SUDOSOC. It shows what is waiting, asks whether you want a snapshot,
  and at the end checks that the system is whole. `sudosoc upgrade` is the same.
- A lamp on the top bar: Locked or Lab, and how long Lab has left. It opens to
  the switch, the scope, your address, updates and the machine's load.
  Middle-click switches.
- Settings > Desktop > Bar, and `sudosoc bar`: height, hiding, where the clock
  stands, and which pieces are shown.
- 134 pictures for accounts, in eleven packs, and Settings > Personal > Picture
  to choose one or to place a photo of your own.

**Changed**
- Konsole and the terminal are one. Its entry, its command, and the terminal
  panels in Dolphin and Kate all follow what you set for ours.
- `sudosoc upgrade <part>` runs one part of the installer again.
- KDE's mascot is no longer among the account pictures.

**Fixed**
- Updating SUDOSOC did not renew `sudosoc-mode`, so `--for` could be missing.
- The installer gave up when archlinux.org alone did not answer. It now asks
  three sites, three times.
- The hardening stage no longer overwrites a `mode.conf` you have edited.

## 0.7.0 - 2026-12-29

**Added**
- SUDOSOC Terminal: Konsole's engine in a window of our own, with tabs, splits,
  find, a command list, a terminal that drops from the top (`Meta+Enter`) and a
  column that changes all of it. See docs/TERMINAL.md.
- Its status bar switches between Locked and Lab, and shows the scope, the git
  branch, the last commands, how the last one went, and your VPN address.
- Five shapes for the prompt, and five colour schemes for the terminal alone.
- `sudosoc scope`: while one is set, security tools aimed elsewhere do not start.
- A journal of commands for whoever has to write the report. Off until you start it.
- `sudosoc mode lab --for 2h`: lab that ends by itself, also after a restart.
- A command that is not installed says which package has it, and `Ctrl+R` searches
  a history that is long and shared by all terminals.

**Changed**
- Programs that need a terminal open ours, and it takes Konsole's place on the dock.
- What is compiled between our windows and KDE is built again by pacman when Qt or
  KDE change, and Health checks that it still loads.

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
