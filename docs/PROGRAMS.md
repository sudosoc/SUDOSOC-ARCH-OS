# Programs, the menu and the dock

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

Updates are in **Settings > System > Updates**: Arch and Flathub together, and
the AUR beside them, because those scripts are for you to look at. Once a day a
notice says if anything is waiting. To stop it:
`systemctl --user disable --now sudosoc-updates.timer`.

## The menu

Meta, or the mark at the top left. *Pinned*, *Everything*, one entry for each
of Linux, Windows and Android, and *Settings*, which opens straight at a page.

Right-click a program to pin it, put it on the dock or the desktop, hide it,
rename it, or see its details and remove it. **Change this menu**, at the bottom
left, shows what is hidden, switches entries of the left column off, and sets
the size of the icons and what the menu opens on.

Some entries that did the same job as another are left out of the menu; the
list, and why, is in `branding/menus/hidden.txt`. To bring one back, delete its
file from `/usr/local/share/applications`.

## The dock

The **+** at its end adds a program, a folder or file, or an action: a button
that runs a command, with a list of ready-made ones. Dropping any of them on
the + does the same. **Settings > Desktop > Dock** has all of it in one page:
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

```
 seif  SUDOSOC OS  ~/Projects/argus  main*  12s
❯
```

Who you are, the system, where you are, the git branch (a star means changes not
committed), how long the last command took if that was over five seconds, and
its code if it failed. Over SSH the second plate names the machine, and as root
the arrow is a `#`. The colours follow the theme.

The first terminal after logging in shows the mark and the machine. To stop
that, put `SUDOSOC_GREETING=0` above the SUDOSOC line in `~/.bashrc`.
