#!/usr/bin/env bash
#
# Builds the disk the automated user sits in front of: Arch on btrfs, laid out
# the way archinstall does it, with the whole desktop road of install.sh run on
# it the way a person runs it. Nothing in the machine helps the test afterwards
# - the login screen, the lock screen and the boot menu have to be reached the
# way anyone else reaches them, through the keyboard.
#
#   sudo tests/user-disk.sh            needs docker and about 25 GB
#
# It leaves $WORK/disk.qcow2 behind. tests/user.sh starts it; this script is
# the only thing that makes it, so changing a journey never builds it again.
set -euo pipefail
cd "$(dirname "$0")/.."
work="${WORK:-/var/tmp/sudosoc-user}"; mkdir -p "$work"
raw="$work/disk.img"; out="$work/disk.qcow2"
pass="${TEST_PASSWORD:-sudosoc-test-1}"
size="${DISK_SIZE:-20G}"

rm -f "$raw" "$out"; truncate -s "$size" "$raw"

# The installer wants a password-less sudo while it works, the same as anyone
# running it with a terminal open. It goes away again before the machine ever
# starts, and the last lines here prove that it did.
docker run --rm --privileged -v /dev:/dev -v "$work:/work" -v "$PWD:/src:ro" \
    -e TEST_PASSWORD="$pass" archlinux:latest bash -euc '
pacman -Sy --noconfirm --needed arch-install-scripts btrfs-progs gptfdisk >/dev/null
sgdisk -n1:0:+2M -t1:ef02 -n2:0:0 -t2:8300 /work/disk.img >/dev/null
loop=$(losetup -fP --show /work/disk.img); trap "cp -f /mnt/root/install.log /work/ 2>/dev/null; umount -R /mnt 2>/dev/null; losetup -d $loop" EXIT
partprobe $loop 2>/dev/null || true; sleep 1
mkfs.btrfs -q -L system ${loop}p2
mount ${loop}p2 /mnt; for s in @ @home @log; do btrfs -q subvolume create /mnt/$s; done; umount /mnt
mount -o subvol=@ ${loop}p2 /mnt; mkdir -p /mnt/home /mnt/var/log
mount -o subvol=@home ${loop}p2 /mnt/home; mount -o subvol=@log ${loop}p2 /mnt/var/log
pacstrap -c /mnt base linux linux-firmware grub btrfs-progs mkinitcpio sudo git python networkmanager >/dev/null
id=$(blkid -s UUID -o value ${loop}p2)
genfstab -U /mnt | grep -v "[[:space:]]swap[[:space:]]" | sed "s#^/dev/loop[0-9a-z]*#UUID=$id#" >/mnt/etc/fstab
[ -e /mnt/etc/pacman.conf ] || cp /etc/pacman.conf /mnt/etc/
grep -q "^Server" /mnt/etc/pacman.d/mirrorlist || cp /etc/pacman.d/mirrorlist /mnt/etc/pacman.d/
cp -r /src /mnt/root/sudosoc
# Through a file, so that a password with characters a shell cares about is
# still the password that gets set. The script inside deletes it.
printf "%s" "$TEST_PASSWORD" >/mnt/root/.pw
cp /src/tests/user-inside.sh /mnt/root/user-inside.sh
arch-chroot /mnt bash /root/user-inside.sh "$loop" "$id"
cp /mnt/root/install.log /work/install.log'

qemu-img convert -f raw -O qcow2 -c "$raw" "$out"
rm -f "$raw"
echo "disk: $out ($(du -h "$out" | cut -f1))"
