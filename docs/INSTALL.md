# Installing, updating, removing

## Requirements

- Arch Linux, already installed and booting
- A normal user account with `sudo`
- ~25 GB free on `/`
- KDE Plasma is the desktop and the installer brings it. GNOME, Hyprland and
  others are not supported; one that is already there is left alone.
- x86_64. ARM machines are not supported.
- A kernel with binder. The stock `linux` and `linux-zen` kernels ship
  `rust_binder`; anything else gets `binder_linux-dkms` installed automatically.

Under WSL the Android layer is skipped: there is no real kernel to run it on.
Under VMware it installs but does not draw; see
[Known limits](TROUBLESHOOTING.md#known-limits).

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

### On an external disk

A way to try it on a real machine and leave the system inside alone. There is
no SUDOSOC ISO yet, so Arch goes on the disk first and SUDOSOC on top of it. You
need the disk, which is wiped, and a USB stick of 2 GB or more for the Arch installer.

1. If Windows uses BitLocker, have its recovery key at hand before changing
   anything in the firmware: turning Secure Boot off can make Windows ask for it.
2. Write the [Arch ISO](https://archlinux.org/download/) to the stick, turn Secure
   Boot off, and start the machine from the stick.
3. Run `lsblk -o NAME,SIZE,MODEL,TRAN` and find the external disk: its last column
   says `usb`. Remember its name and size.
4. Run `archinstall`. Choose **that disk only**, btrfs, the GRUB boot loader, and
   yes to installing it to the removable location: then the disk starts by itself
   and nothing is written to the one inside. Add a user who may use sudo, and
   NetworkManager for the network. No desktop is needed.
5. Before confirming, read the disk name once more. What is on it is gone after this.
6. Start from the external disk with the boot key of your machine, log in, and
   carry on below.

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
./install.sh --android=gapps --yes
```

### Options

| Option | Values |
|---|---|
| `--desktop=` | `kde` (default) · `none` for a machine without a desktop |
| `--android=` | `gapps` · `vanilla` · `none` |
| `--browser=` | `firefox` (default) · `chromium` · `none` |
| `--skip=` | comma list of `base,hardware,desktop,everyday,windows,android,security,hardening,branding,settings,cursors,recovery` |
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

## Updating

Everything, SUDOSOC included ([how](RECOVERY.md)):

```
sudosoc update
```

One part of the installer again, for instance to add the security tools later:

```
sudosoc upgrade security
```

SUDOSOC is updated by pulling the project folder. It only moves forward:
if you changed files in the folder, git refuses and nothing is overwritten.

## Uninstalling

```
./uninstall.sh                    list what is there, remove nothing
./uninstall.sh --yes              remove it
./uninstall.sh --yes --packages   remove the packages too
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

The first login asks a few things: clock and keyboard, network, a look, your
picture, how closed the system is, and whether to copy your files from a Windows
on the same computer, which is opened for reading only. Every page can be
skipped, and *Settings > System > About* opens it again.

Reboot. The binder module and the new user groups both need it.

The first time you log in, Welcome asks for the time zone, the keyboard, a look,
the protection mode, a browser and whether you want snapshots. It shows what it
is about to do before doing it, and can be opened again with `sudosoc welcome`.

```bash
sudosoc-android start          # bring the Android layer up
sudosoc-arsenal                # programs and security tools
sudosoc-run-exe program.exe    # or just double-click the .exe
```

Double-clicking an `.apk` installs it into the Android layer; double-clicking an
`.exe` or `.msi` runs it under Wine.

### Printers and scanners

Printing is on, and starts when something is printed. A printer on a cable is
found by itself. For one on the network, turn on *Look for printers on the
network* in **Settings > Devices > Print and scan**: it opens one door in the
firewall, to your own network only. Printers since about 2015 need no driver.

### VPN

Double-click the `.ovpn` file you were given, or add it, or WireGuard's `.conf`,
in **Settings > Network > VPN**. It stays off until you switch it on, after a
restart as well.

```
sudosoc vpn add work.ovpn
sudosoc vpn on work
```

### A folder for other machines

**Settings > Network > File sharing**. Nothing is shared until you share a
folder; the service and its door in the firewall open with the first and shut
with the last. Only private addresses are let in, always with a password, which
is not the one you log in with. Others may read, and write only if you say so.

```
sudosoc lan share ~/Pictures
sudosoc lan password
```

### Copies of your own files

Snapshots keep the system and leave your documents out. For those, **Settings >
System > File backup** copies folders to an external disk whenever it is plugged
in, keeps older versions, and brings single files back.

### One folder for all three

`sudosoc share setup` makes `~/Shared`. Windows programs see it as drive `S:`,
Android as Internal storage > Shared, connected each time Android starts.
`sudosoc open <file>`, or *Open with Linux, Windows or Android* in the right
click menu, picks a side for a file.

### Play Store

If you chose the GAPPS image, Play Store refuses to sign in until the device is
registered with Google — once, by hand:

```bash
sudosoc-android register       # prints the Android ID
```

Paste it at <https://google.com/android/uncertified>, wait 10–20 minutes, then
`sudosoc-android restart`.
