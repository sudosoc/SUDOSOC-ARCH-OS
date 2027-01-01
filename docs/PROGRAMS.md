# Programs, the menu and the dock

## Everyday programs

One strong program for each job, all from Arch's own repositories. About 2.7 GB,
with printing, video formats and fonts.

| Job | Program |
|---|---|
| Films and clips | Haruna |
| Music | Strawberry |
| Documents, sheets, slides | LibreOffice |
| Mail and calendar | Thunderbird |
| Calculator | Qalculate |
| Notes | Marknote |
| Pictures | GIMP |
| Recording the screen | OBS Studio |
| Passwords | KeePassXC |
| Another computer's screen | Remmina |
| Torrents | qBittorrent |
| Scanner, camera, clock, phone | Skanpage, Kamoso, KClock, KDE Connect |

A new installation brings them all; `--skip=everyday` leaves them out. A machine
that is updated is asked once, and a job that a program of yours already does is
left to it. **Settings > Programs > Everyday** lists what does each job.

```
sudosoc everyday                    what does each job, and what is missing
sudosoc everyday install [job]      all that is missing, or one
```

**Files open in the right one.** About a thousand kinds have their program, an
`.exe` goes to Windows and an `.apk` to Android. The list is
`/etc/xdg/mimeapps.list` and is made again when programs come or go. What you
choose yourself, by right-click or in *Settings > Programs > File types*, is
kept in your own folder and always wins.

**They follow the theme**, those that draw themselves too: Firefox, Thunderbird,
LibreOffice, GIMP, OBS, KeePassXC and everything made with GTK.
*Settings > Appearance > Other programs* gives any of them its own look back.
LibreOffice is the exception: its colours are in its own options.

## What is in a file

**Space** in the file manager shows it: a picture, a film, pages of a PDF or an
office document, code, a font, or the list of an archive. Left and right go to
the files beside it, Enter opens it. Nothing in the file runs: an office document
is turned into pages in a box with no network and no macros. At the foot is its
fingerprint, and a red line says when a file is not what its name claims.

## One search

The menu and `Alt+Space` look in the same places: programs, your files and what
is written in them, sums, pages of Settings, things to do ("lock", "dark"), and
security tools by what you want to do. *scan ports* finds Nmap, installed or not.
**Settings > Search and folders > Search** says what is looked through. Hidden folders and
vaults never are.

## Words from the screen

`Meta+Shift+T`, then drag a box: the words in it are on the clipboard, Arabic and
English, from a picture, a film or another machine's window. It all happens here.

## Arsenal

The one place programs and security tools come from. It replaces the separate
software centre: Discover stays installed, because Plasma's packages ask for
it, but it leaves the menu and whatever calls it gets Arsenal.

| Comes from | What it is |
|---|---|
| Arch | Built and signed by Arch, updated with the system |
| BlackArch | A repository of security tools |
| Flathub | Programs in a box of their own, apart from the system |
| AUR | A script anyone can publish. You are shown it before it runs |

Something offered in two places is one entry; its page has a list to pick from
and says what the difference is. Left alone, Arsenal takes them in the order of
the table. The search goes through names, descriptions and commands in all of
them, and asks the AUR once you have typed three letters.

The page of a security tool lists the commands it brings. Removing something
first shows what would go with it, and refuses when something else needs it.

```
sudosoc arsenal wireshark
```

The language button turns the window to Arabic and back.

Updates are in **Settings > System > Updates**: everything together, with
the AUR only if you tick it, because those scripts are for you to look at. Once a day a
notice says if anything is waiting. To stop it:
`systemctl --user disable --now sudosoc-updates.timer`.

## The menu

Meta, or the mark at the top left. Tabs down the left: *Pinned*, *Everything*,
**SUDOSOC**, one for each of Linux, Windows and Android, and *Settings*.

SUDOSOC opens into four, and each of those into its own:

| Tab | Inside |
|---|---|
| Offensive | Reconnaissance, OSINT, Web applications, Exploitation, Passwords, Wireless, Internal networks, Social engineering, Reverse engineering, Hardware and radio |
| Defensive | Detection and monitoring, Hardening and audit, Vulnerability scanning, Malware and rootkits, Traffic analysis, Firewall and segmentation, Honeypots, Secrets and encryption |
| Digital Forensics | Memory, Mobile devices, Network, Disk and imaging, Files and recovery, Windows artefacts, Browsers and accounts, Malware analysis, Hidden data |
| Incident Response | Triage and collection, Live response, Log analysis, Timelines, Threat hunting, Threat intelligence, Containment and recovery, Evidence and reporting |

A tool that is installed opens: its window, or a terminal with its short help. One
that is not has an arrow, and leads to its page in Arsenal. *Installed only* leaves
those out. A BlackArch tool we do not list joins the tab its group belongs to.
The list is `apps/common/toolbox.json`; `sudosoc menu tools memory` prints it.

**Change this menu**, at the bottom, makes it yours. *New tab* makes one, *New tab
inside* puts one in another, *Put programs in it* fills it, with programs and
security tools alike. Any tab of ours can be renamed, moved or hidden. *Title* sets
what stands at the top, and how it moves; *Layout* the size and the look. *Start
over* undoes all of it.

Right-click a program to pin it, add it to a tab, put it on the dock or the desktop,
hide it, change its name, icon and command, or open its page in Arsenal.

Some entries that did the same job as another are left out of the menu; the
list, and why, is in `branding/menus/hidden.txt`. To bring one back, delete its
file from `/usr/local/share/applications`.

## Shortcuts

`Meta+/` shows every shortcut on one board, read from KDE each time. Click one and
press other keys. `sudosoc keys list` prints them.

**Settings > Windows > Gestures** has the corners and edges of the screen and the
touchpad in a drawing. Each does something from a list, or a command of yours.
The corners are off until you use them.

## The monitor

`Ctrl+Shift+Esc`, `Meta+Esc`, or `sudosoc monitor`. *Needs a look* on the dashboard lists what is
wrong now, and each line leads to its page. Under *Processes*, amber marks a
program that runs from a temporary folder, from memory alone, whose file was
deleted, or that calls itself part of the kernel and is not; point at it for the
reason. Who owns the connections of other users is only known to root: *Name them
all* asks once.

## The dock

The **+** at its end adds a program, a folder or file, or an action: a button
that runs a command, with a list of ready-made ones. Dropping any of them on
the + does the same. **Settings > Appearance > Dock** has all of it in one page:
order, removal, size, and how it hides:

- **Steps behind windows** - out of the way when a window needs the room
- **Hidden until you ask** - never in the way
- **Always there** - windows stop above it

In the first two, touching the bottom edge of the screen in the middle brings it
up.

```
sudosoc dock                               what is on it
sudosoc dock add firefox ~/Work https://sudosoc.com
sudosoc dock action "Scan my network" "nmap -sn 192.168.1.0/24" --terminal
sudosoc dock hide auto
```

## The terminal

It has a page of its own: [The terminal](TERMINAL.md).
