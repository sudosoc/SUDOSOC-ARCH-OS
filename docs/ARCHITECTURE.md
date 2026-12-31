# How it is put together

```
install.sh  uninstall.sh  bootstrap.sh     the three ways in
VERSION  CHANGELOG.md
installer/
  common.sh             logging, prompts, package helpers, backups
  stages/NN-name.sh     one file per stage, sourced in order
bin/                    commands: sudosoc, sudosoc-theme, sudosoc-doctor,
                        sudosoc-update, sudosoc-snapshot, sudosoc-share,
                        sudosoc-scope, sudosoc-everyday, sudosoc-filetypes, sudosoc-vpn,
                        sudosoc-lan, build-splash, build-grub, build-bridges
apps/
  arsenal/              the store: store.py knows what there is and where from,
                        cards.py draws the grid, words.py has both languages
  settings/             Settings: pages/ is one file per page, panels.py and bridge/ bring Plasma's panels in
  terminal/             the terminal: engine.py and bridge/ are Konsole's part,
                        chrome.py the bars, panel.py what can be changed
  monitor/              System Monitor: sample.py reads the machine, draw.py has the
                        dials and graphs, monitor.py the pages
  welcome/              the first minutes
  common/               what our windows share: the skin; system.py, which asks
                        and tells the machine; parts.py, cards and rows; the
                        password prompt, the dock, the bar, the menu, toolbox.json, Open with, Inspect
branding/
  identity/             core.py holds the colours, the corner and the mark;
                        art.py draws the icons; gen_*.py turn a palette into files
  shell/                login, lock, power, startup, launcher, drawer, top bar, panel layout
  looks/                what makes Firefox and Thunderbird read our colours
  avatars/              account pictures: packs.py draws them, gen.py makes the files
  menus/                right click entries and the Create New templates
  boot/ cursors/ fonts/ sounds/ terminal/ wallpapers/
themes/                 one JSON palette per theme
tests/                  check.sh before a push; full.sh installs it all in a container
docs/
site/              os.sudosoc.com, made from docs/ and what the commands say of themselves
```

## Rules the code keeps

- **One source for the look.** Shapes and colours come from
  `branding/identity`. A window, an icon or a boot screen never has a colour of
  its own.
- **Windows are faces on commands.** Settings runs `sudosoc-theme`,
  `sudosoc-mode` and the rest. Anything it can do, a terminal can.
- **Look before selecting.** Nothing is made the default - login theme, boot
  menu, desktop - until it is known to load.
- **Back up, then edit.** A system file is copied to `*.sudosoc-backup` before
  the first change, and `uninstall.sh` puts it back.
- **Say what happened.** A step reports what it found afterwards, not what it
  tried.

## Adding a stage

Put `installer/stages/NN-name.sh` in place with a `step_name` function, add a
`run_stage name step_name` line and a `_plan_line` in `install.sh`, a check in
`90-finalize.sh`, and the files it creates to `uninstall.sh`.

## Adding a page to Settings

Add a class to `apps/settings/pages` with `title`, `icon`, `about` and `words`
(what the search should find it by), fill it in `build()`, ask the machine in
`shown()` with `system.probe`, and put it in a section in `pages/__init__.py`,
where a Plasma panel is one `K("kcm_name", "Title")`. A section with more tabs
than a row can show takes groups instead. Never call
`subprocess` from a page: the window would stop while it waits.

## Tests

`tests/check.sh` takes a minute and changes nothing: scripts parse, every icon
name and link leads somewhere, every theme draws, every window of ours opens.

`tests/full.sh <group>` installs on a clean Arch in a container, restarts it and
looks again: every tab of Settings, every theme, a real Windows program writing
to the shared folder, both protection modes. GitHub runs it on changes and every
Monday, because Arch moves even when this project does not. It also starts a real Wayland session on a
pretend graphics card, moves the pointer, and keeps the pictures. A container has
no boot menu and no Android, so those are still checked by hand.

`tests/day.sh` is an ordinary day, part of the `desktop` group: a real file of
each kind opens in the program it should, a page comes out of a pretend printer,
VPN files go in, a folder is shared and shut again. Nothing is released unless
it passes.

`tests/boot.sh` makes a disk with Arch on btrfs and starts it five times in a
virtual machine: which kernel comes up, the spare one, a full memory, hibernating
and coming back, and a broken update undone from a snapshot. It needs `/dev/kvm`, and runs with the full installs.

## Where things end up

| What | Where |
|---|---|
| Commands | `/usr/local/bin` |
| Code | `/usr/lib/sudosoc` |
| Palettes, pictures, version | `/usr/share/sudosoc` |
| Generated look | `/usr/share/{icons,Kvantum,aurorae,plasma,sddm,plymouth,wallpapers}` |
| Per user | `~/.config`, `~/.local/state/sudosoc` |
