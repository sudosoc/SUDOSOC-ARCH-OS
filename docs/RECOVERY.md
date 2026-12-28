# Updates and the way back

Arch moves every day. Most updates are uneventful; now and then one needs a
step by hand, and now and then one breaks something. This is what stands
between that and a lost evening.

## Updating

**Settings > System > Updates**, or:

```
sudosoc update --plan      what is waiting, and what Arch says about it
sudosoc update             do it
```

It works in this order:

1. Reads the Arch news published since your last full update. If there is any,
   it is shown, and nothing is installed until you say you have read it
   (`--news-read`). With no answer from the site it says so instead of
   pretending there was no news.
2. Lists what will change, and points out the parts that need a restart.
3. Takes a snapshot, if snapshots are on.
4. Updates everything together. Arch does not support updating a part.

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
