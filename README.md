# SUDOSOC ARCH OS

One system that runs Linux, Windows and Android software side by side, with a
security toolkit on top.

Short name: **SUDOSOC OS**. Base: **Arch Linux**.

---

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

## Language

Everything in the terminal -- bootstrap, installer, `sudosoc-android`,
`doctor.sh` -- is English. The Linux virtual console has no bidirectional
text and no glyph joining, so Arabic renders there as disconnected garbage,
and that console is where most of this runs.

Arsenal is the exception, because it is a real GUI: English by default, with
a language button in the header that switches the whole interface and the
tool descriptions to Arabic. The choice is remembered in
`~/.config/sudosoc/arsenal.conf`.

## Requirements

- Arch Linux, already installed and booting
- A normal user account with `sudo`
- ~25 GB free on `/`
- x86_64 (ARM works for Linux and Android; Wine on ARM is a different story)
- A kernel with binder. The stock `linux` and `linux-zen` kernels ship
  `rust_binder`; anything else gets `binder_linux-dkms` installed automatically.

Not supported: WSL (no real kernel access, so Waydroid cannot run), and VMs
without nested virtualisation.

## Install

### On a fresh Arch install with no user account yet

`install.sh` refuses to run as root, because `makepkg` will not build AUR
packages as root. Run the bootstrap once as root first — it installs sudo and
git, adds the VM guest tools when you are in a virtual machine, creates a
wheel user and clones the project into its home:

```bash
curl -sL https://raw.githubusercontent.com/sudosoc/SUDOSOC-ARCH-OS/main/bootstrap.sh | bash
passwd sudosoc
su - sudosoc
cd ~/SUDOSOC-ARCH-OS && ./install.sh
```

### If you already have a user with sudo

```bash
git clone https://github.com/sudosoc/SUDOSOC-ARCH-OS.git
cd SUDOSOC-ARCH-OS
chmod +x install.sh
./install.sh
```

See every command without changing anything:

```bash
./install.sh --dry-run
```

Non-interactive:

```bash
./install.sh --desktop=kde --android=gapps --yes
```

### Options

| Option | Values |
|---|---|
| `--desktop=` | `kde` (default) · `gnome` · `hyprland` · `none` |
| `--android=` | `gapps` · `vanilla` · `none` |
| `--skip=` | comma list of `base,desktop,windows,android,security,hardening,branding` |
| `--only=` | run only these stages, e.g. `--only=security` to redo one part |
| `--restart` | ignore what an earlier run finished and do every stage again |
| `--yes` | accept the default for every prompt |
| `--dry-run` | print commands, change nothing |

### If a run is interrupted

Each stage that finishes is recorded, so running `./install.sh` again carries
on from where it stopped rather than starting at the top — useful when a
download dies an hour in. `--only=` always runs what it names whatever was
recorded, since naming a stage is a clear instruction to do it now. `--restart`
forgets the record and does everything again.

### Logs

Every run is written to `~/.local/state/sudosoc/install-<timestamp>.log` and
appended to `/var/log/sudosoc-install.log`, colour codes stripped. The log is
closed even when a run fails part way, which is the run whose log you want.

### Mirrors

`reflector` ranks the twenty fastest HTTPS mirrors by measured rate before
anything is downloaded, with your original list kept at
`/etc/pacman.d/mirrorlist.sudosoc-backup`. It is deliberately not filtered by
country: Egypt has very few Arch mirrors of its own, and the nearest mirror is
often not the fastest.

## Uninstalling

```
./tools/uninstall.sh                    list what is there, remove nothing
./tools/uninstall.sh --yes              remove it
./tools/uninstall.sh --yes --packages   remove the packages too
```

It removes nothing unless asked. Files SUDOSOC created are deleted, originals
it backed up are restored rather than merely abandoned, the firewall zones go
and the default zone moves back to `public`, and the kernel parameters come
off the boot loader.

Packages stay unless you pass `--packages`, and that is the default on purpose:
Wine, Waydroid, nmap and the rest are ordinary Arch packages that remain useful
without SUDOSOC around them, and some have other things depending on them. Your
Wine prefix and everything installed into it is never touched.

`firewalld`, `auditd` and `apparmor` are left enabled. They are not ours to
turn off — you may well have wanted them anyway.

## After installing

Reboot. The binder module and the new user groups both need it.

```bash
sudosoc-android start          # bring the Android layer up
sudosoc-arsenal                # the security tool manager
sudosoc-run-exe program.exe    # or just double-click the .exe
```

Double-clicking an `.apk` installs it into the Android layer; double-clicking an
`.exe` or `.msi` runs it under Wine.

### Play Store

If you chose the GAPPS image, Play Store refuses to sign in until the device is
registered with Google — once, by hand:

```bash
sudosoc-android register       # prints the Android ID
```

Paste it at <https://google.com/android/uncertified>, wait 10–20 minutes, then
`sudosoc-android restart`.

## When something does not work

```bash
bash tools/doctor.sh
```

Prints a short status for every layer -- Wayland session, binder devices,
the Waydroid container and its properties, Wine, Arsenal, the BlackArch
repo -- picks out the last real errors, and writes a full report (journal,
Android logcat, dmesg, LXC config) to a file in /tmp you can share.

## SUDOSOC Arsenal

A single window for every security tool on the system.

- A curated catalogue of ~97 tools across 10 categories, described in both
  English and Arabic — the window opens in English and the header button
  switches it, with the choice remembered
- Type three characters and the search reaches past the catalogue into **every
  enabled repository**, BlackArch included
- Install, update and remove without a terminal — a graphical password prompt
  feeds `sudo` directly and nothing is stored
- Package sources are resolved live from `pacman`, so an entry never breaks when
  a tool moves between the official repos, the AUR and BlackArch

BlackArch is wired up as a repository but none of its thousands of packages are
installed up front. The installer downloads `strap.sh`, computes its SHA-256,
scrapes the sum BlackArch publishes for that same file, and refuses to run the
script unless the two match.

## Hardening — two modes

A security workstation pulls in two directions. Day to day you want it shut:
nothing listening, profiles enforcing, kernel knobs tight. Working a target you
need the opposite — a listener to catch a reverse shell, forwarding for a pivot,
`ptrace` for a debugger, and no profile silently blocking a tool.

Rather than pick one and live with the wrong half, the system has both:

```
sudosoc-mode            show where things stand
sudosoc-mode locked     daily driver
sudosoc-mode lab        working a target
```

| | `locked` | `lab` |
|---|---|---|
| Firewall | all inbound rejected | inbound allowed from private ranges only |
| AppArmor | enforcing | complain — logs, never blocks (see below) |
| Tool services | stopped | started (`postgresql` by default) |
| auditd | base rules | base rules plus `ptrace` and `mount` |
| `ptrace_scope` | 1 | 0 |
| `ip_forward` | 0 | 1 |
| `rp_filter` | 1 | 0 — asymmetric routing for MITM work |
| `perf_event_paranoid` | 3 | 1 |

The lab zone opens `10/8`, `172.16/12`, `192.168/16` and `169.254/16` as
firewalld *sources*. firewalld matches a source before an interface, so lab
traffic lands in the permissive zone and anything arriving from a public
address still hits the rejecting one. Lab mode is not an open host.

`sudosoc-mode.service` re-applies the stored mode at boot, so a reboot never
quietly leaves you in the wrong posture.

A handful of profiles stay enforcing in lab mode, and that is fine. The files
under `/etc/apparmor.d/lxc/` are fragments meant to be pulled into another
profile rather than standalone ones, so `aa-complain` will not rewrite them.
What they confine is LXC containers — Waydroid — not anything started from a
shell, so leaving them alone costs nothing and forcing them into complain mode
would only weaken the Android container's isolation. The switch names them and
says so rather than reporting a clean sweep it did not make.

What the switch is allowed to touch lives in `/etc/sudosoc/mode.conf`.

### What is deliberately not hardened

`kernel.unprivileged_userns_clone` is left alone, and that is a decision rather
than an oversight. Chrome's sandbox, Flatpak, bubblewrap and Steam all need
unprivileged user namespaces. Locked mode is the mode you live in, so switching
that off would break everyday software while costing an attacker very little.
Set `HARDEN_USERNS=1` in `/etc/sudosoc/mode.conf` if you would rather have the
restriction and can do without those.

`execve` auditing is on in both modes — it is the record that makes an incident
reconstructable afterwards. To stop it filling the disk the installer caps the
audit log at 50 MB across 8 files and sets `max_log_file_action = ROTATE`.

### AppArmor needs a reboot

AppArmor does not come up on Arch unless the kernel is told to load it. The
installer appends

```
lsm=landlock,lockdown,yama,integrity,apparmor,bpf audit=1 audit_backlog_limit=8192
```

to GRUB or systemd-boot — backing the file up first, and skipping if the
parameter is already there — so AppArmor is inert until the next reboot. The
deprecated `apparmor=1 security=apparmor` pair is deliberately not used; it
interferes with `lsm=`.

Check it took with:

```
cat /sys/kernel/security/lsm
aa-status
```

## Layout

```
bootstrap.sh                root-side first step: sudo, git, guest tools, user
install.sh                  orchestrator; parses options, asks, runs the modules
lib/
  common.sh                 logging, prompts, package helpers
  00-preflight.sh           environment checks — refuses to run where it would break
  10-base.sh                repos, multilib, build tools, AUR helper
  20-desktop.sh             KDE / GNOME / Hyprland
  30-windows.sh             Wine, Bottles, Proton-GE, .exe association
  40-android.sh             binder, Waydroid, ARM translation, .apk association
  50-security.sh            BlackArch repo, core tools, Arsenal
  55-hardening.sh           firewall, AppArmor, auditd, sysctl, lab/locked modes
  60-branding.sh            system name, terminal, boot splash hook
  66-settings.sh            the desktop, login, boot menu and Settings
  67-cursors.sh             the pointer
  70-finalize.sh            verification and the closing summary
tools/
  doctor.sh                 one-command diagnostics
  uninstall.sh              lists what it would remove; removes only with --yes
  sudosoc-theme             changes the look, all of it or one session
  build-splash, build-grub  draw the boot splash and the boot menu
arsenal/                    the tool manager, its catalogue, the password prompt
settings/                   SUDOSOC Settings, and the skin our windows share
themes/                     one JSON palette per theme
branding/
  identity/                 core.py holds the colours, the corner and the mark;
                            gen_*.py turn a palette into menus, icons, frames
  shell/                    login, lock, power, startup, launcher, panel layout
  boot/                     splash styles and the GRUB drawing
  cursors/ sounds/ fonts/ terminal/ wallpapers/
```

Each module is a function (`step_base`, `step_windows`, …) sourced by
`install.sh`. Adding a stage means dropping in `lib/NN-name.sh` and calling it.

## Look

![Desktop](docs/screenshots/files.jpg)

| | |
|---|---|
| ![Boot menu](docs/screenshots/grub.jpg) | ![Login](docs/screenshots/login.jpg) |
| ![Launcher](docs/screenshots/launcher.jpg) | ![Terminal](docs/screenshots/terminal.jpg) |

Three rules, applied to every surface:

- **Plate** - dark and flat, with two opposite corners cut.
- **Slash** - the red stroke of the mark. It means "this one is active".
- **Depth** - dark blue lies under a selection; it is never a second accent.

Everything is generated from one palette by `branding/identity`, so a theme
changes menus, buttons, icons, window frames, login, lock, power, splash and
boot menu together.

```
sudosoc-theme list
sudosoc-theme set arctic      # system files, then this session
sudosoc-theme off             # plain Plasma and your old panels again
```

The desktop is a status bar along the top and a dock that moves out of the way.
Its menu sorts programs by where they came from: Linux, Windows or Android. It
is its own Plasma shell package (`com.sudosoc.desktop`), so the panel layout you
had before is not modified - `off` brings it back.

### If something does not draw

| Where | Way out |
|---|---|
| Desktop | `sudosoc-theme off`, then log out |
| Login screen | Ctrl+Alt+F3, log in, `sudo rm /etc/sddm.conf.d/10-sudosoc.conf` |
| Boot menu | `sudo cp /etc/default/grub.sudosoc-backup /etc/default/grub && sudo grub-mkconfig -o /boot/grub/grub.cfg` |

The installer loads the login theme off screen before selecting it, and keeps
the old boot menu unless the new one is generated without errors.

### Boot splash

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

## Known limits

### Android does not render under VMware

Verified on a VMware Workstation guest with 3D acceleration on. Everything up
to the display works: binder is set up, the container starts, the session
reports RUNNING and gets an IP. Then the window stays black and SystemUI
aborts with `drawRenderNode called on a context with no surface!`.

The cause is in Waydroid's Android image, not in this setup. Inside the
container:

```
I MESA    : Using gralloc0 CrOS API
W EGL-MAIN: failed to get driver name for fd -1
W EGL-MAIN: MESA-LOADER: failed to retrieve device information
```

Mesa sees `/dev/dri/renderD128`, which is present in the container and world
readable, and rejects it: the image's Mesa and minigbm are built for Intel and
AMD and carry no `vmwgfx` driver. There is also no `libEGL_swiftshader.so` in
the image's vendor EGL directory, so there is no software fallback to fall
back to.

Two things that look like fixes and are not:

- `ro.hardware.egl` / `ro.hardware.gralloc` in `waydroid_base.prop` are
  overwritten by Waydroid's own GPU probe at session start. The file said
  `swiftshader`; `getprop` inside the container returned `mesa`.
- `persist.waydroid.multi_windows=true` together with `waydroid show-full-ui`
  is its own bug: in multi-window mode there is no full-screen display
  surface, so SystemUI aborts with the same message for a different reason.

Android works on real hardware with Intel or AMD graphics, and in QEMU/KVM
with virgl. The installer says so when it detects a VMware guest rather than
setting properties that go nowhere.

### Everything else

- Wine will not run anti-cheat games, kernel-level drivers, or some DRM.
- Waydroid runs one Android instance. It keeps running in the background after
  you close an app and costs RAM and battery until stopped.
- Play Store apps that are ARM-only need the translation layer the installer
  adds; a few still misbehave.
- Quiet-mode and some Waydroid features behave differently per kernel.
- Tested on x86_64 Arch. Other bases are not supported by this script.

## Roadmap

1. `archiso` profile so this ships as a bootable ISO rather than a script
2. Arsenal: tool groups, saved sets, export and import
3. A first-run setup wizard
4. ARM64 support

## Licence

MIT.

Bundled work by others: the small glyphs are Material Symbols Sharp by Google
(Apache 2.0); the fonts are Chakra Petch and IBM Plex Sans Arabic (SIL OFL, texts
in `branding/fonts`). SUDOSOC ARCH OS is based on Arch Linux and is not an
official Arch Linux project.
