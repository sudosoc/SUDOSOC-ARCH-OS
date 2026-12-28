# How it is put together

```
install.sh  uninstall.sh  bootstrap.sh     the three ways in
VERSION  CHANGELOG.md
installer/
  common.sh             logging, prompts, package helpers, backups
  stages/NN-name.sh     one file per stage, sourced in order
bin/                    commands: sudosoc, sudosoc-theme, sudosoc-doctor,
                        build-splash, build-grub
apps/
  arsenal/              the tool manager and its catalogue
  settings/             SUDOSOC Settings: system.py asks and tells the machine,
                        parts.py is cards and rows, pages/ is one file per page
  common/               what our windows share: the skin, the password prompt
branding/
  identity/             core.py holds the colours, the corner and the mark;
                        art.py draws the icons; gen_*.py turn a palette into files
  shell/                login, lock, power, startup, launcher, panel layout
  boot/ cursors/ fonts/ sounds/ terminal/ wallpapers/
themes/                 one JSON palette per theme
tests/                  what has to pass before a push
docs/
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
`shown()` with `system.probe`, and list it in `pages/__init__.py`. Never call
`subprocess` from a page: the window would stop while it waits.

## Where things end up

| What | Where |
|---|---|
| Commands | `/usr/local/bin` |
| Code | `/usr/lib/sudosoc` |
| Palettes, pictures, version | `/usr/share/sudosoc` |
| Generated look | `/usr/share/{icons,Kvantum,aurorae,plasma,sddm,plymouth,wallpapers}` |
| Per user | `~/.config`, `~/.local/state/sudosoc` |
