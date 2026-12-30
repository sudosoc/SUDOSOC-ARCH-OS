# Updates and the way back

Arch moves every day. Most updates are uneventful; now and then one needs a
step by hand, and now and then one breaks something. This is what stands
between that and a lost evening.

## Updating

**Settings > System > Updates**, the Update button on the lamp in the top bar, or:

```
sudosoc update             look, ask, update, check
sudosoc update --plan      only show what is waiting
sudosoc update --check     only look whether the system is whole
```

`sudosoc upgrade` is the same command. It covers the packages of Arch and
BlackArch, Flathub, what you built from the AUR, and SUDOSOC itself, in this order:

1. Shows what is waiting, and the Arch news published since your last full
   update. An entry marked `!!` may need something from you first. When the site
   does not answer it says so instead of pretending there was no news.
2. Asks whether to go on, whether you want a snapshot, and whether to build the
   AUR packages.
3. Renews the keyring, then updates every package together. Arch does not
   support updating a part.
4. Updates SUDOSOC last, so that it is fitted to the libraries that just came.
5. Checks the system: packages missing something they need, services that
   stopped, a boot image for every kernel, room on the disk, and whether a
   restart is due. What it finds comes with the command that solves it.

For a script: `--yes --snapshot` or `--yes --no-snapshot`. With news to read it
stops with code 3, unless `--news-read` is given.

Packages from the AUR are scripts written by anyone. Arsenal shows the script
before it runs and marks the lines worth reading; the install button stays off
until you say you have read it. A script with no marks is not proven safe.

## Snapshots

They are off until you turn them on, because the first one can take several
minutes and needs room:

```
sudosoc snapshot setup
```

| Your disk | How | Time | Room |
|---|---|---|---|
| btrfs with a subvolume for `/` (what archinstall makes) | marks the system as it is | a second | only what changes later |
| ext4 and the rest | copies it, with Timeshift | minutes the first time | about the size of `/` without your files, once |

From then on one is taken before every package operation, whether it was started
from Settings, Arsenal or `pacman` itself, unless there is one less than an
hour old. The newest five automatic ones are kept. Those you make yourself stay
until you delete them.

```
sudosoc snapshot create "before the new driver"
sudosoc snapshot list
sudosoc snapshot restore <name>       then restart
```

**Your files are not in it.** `/home` is left alone in both directions: going
back does not undo your work, and a snapshot is not a backup of it.

### When the desktop does not come up

Ctrl+Alt+F3, log in, `sudosoc snapshot list`, then `restore` and `reboot`. On
btrfs with GRUB, `grub-btrfs` also lists the snapshots in the boot menu.

### What has been tried

Taking, breaking, restoring and mounting again as a restart would, on real btrfs
and ext4 file systems, including a separate `/boot` and a nested subvolume.
Starting a snapshot from the GRUB menu has not been tried yet.

## A spare kernel

The boot menu has a second line, *SUDOSOC ARCH OS (spare kernel)*. It is Arch's
long-term kernel, which changes slowly. When an update of the usual one leaves
you with a machine that does not start, choose it, and put things right from
there. It is left out when `/boot` is a partition with less than 300 MB free.

## What changed

**Settings > System > What changed**, or `sudosoc history`, lists every program
that came, went or was updated, and every file under `/etc` that is not as it
was: when, who did it, and the lines that differ.

```
sudosoc history               the last changes
sudosoc history show ID       everything about one of them
sudosoc history undo ID       put it back
```

- Files are looked at after every installation and once an hour. A change that is
  found by the hour has no name beside it: nothing recorded who made it.
- Only files that everybody may read are kept, so passwords, keys and saved
  networks are never copied. A change to one of those does not appear here.
- Updates are not taken back one by one, because programs stop fitting each
  other. The list sends you to the snapshots instead.
- A file that was changed again later stays as it is until the later change is
  taken back.

## Hibernating

**Settings > Power and start > Power**. It is off until you turn it on, because
it takes as much room on the disk as the machine has memory. After a restart,
try it once from the same page: not every machine comes back, and the page
remembers whether yours did. It needs btrfs, ext4 or xfs, GRUB or systemd-boot,
and no Secure Boot.
