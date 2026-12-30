#!/usr/bin/env bash
#
# What only a machine that really starts can show: which kernel the boot menu
# picks, the spare one, hibernating and coming back, snapshots beside the
# hibernation file, and a program that eats the memory being closed.
#
#   sudo tests/boot.sh            needs /dev/kvm, qemu, docker, 15 GB
#
# It makes a disk with Arch on btrfs, the way archinstall lays it out, runs the
# hardware and recovery stages on it, and starts it five times. A script inside
# does the work and reports over the serial line.
set -euo pipefail
cd "$(dirname "$0")/.."
work="${WORK:-/var/tmp/sudosoc-boot}"; mkdir -p "$work"; disk="$work/disk.img"
rm -f "$disk"; truncate -s 14G "$disk"

docker run --rm --privileged -v /dev:/dev -v "$work:/work" -v "$PWD:/src:ro" archlinux:latest bash -euc '
pacman -Sy --noconfirm --needed arch-install-scripts btrfs-progs gptfdisk >/dev/null
sgdisk -n1:0:+2M -t1:ef02 -n2:0:0 -t2:8300 /work/disk.img >/dev/null
loop=$(losetup -fP --show /work/disk.img); trap "umount -R /mnt 2>/dev/null; losetup -d $loop" EXIT
partprobe $loop 2>/dev/null || true; sleep 1
mkfs.btrfs -q -L system ${loop}p2
mount ${loop}p2 /mnt; for s in @ @home @log; do btrfs -q subvolume create /mnt/$s; done; umount /mnt
mount -o subvol=@ ${loop}p2 /mnt; mkdir -p /mnt/home /mnt/var/log
mount -o subvol=@home ${loop}p2 /mnt/home; mount -o subvol=@log ${loop}p2 /mnt/var/log
pacstrap -c /mnt base linux grub btrfs-progs mkinitcpio sudo git python >/dev/null
id=$(blkid -s UUID -o value ${loop}p2)
genfstab -U /mnt | sed "s#^/dev/loop[0-9a-z]*#UUID=$id#" >/mnt/etc/fstab
[ -e /mnt/etc/pacman.conf ] || cp /etc/pacman.conf /mnt/etc/; grep -q "^Server" /mnt/etc/pacman.d/mirrorlist || cp /etc/pacman.d/mirrorlist /mnt/etc/pacman.d/
cp -r /src /mnt/root/sudosoc
arch-chroot /mnt bash -euc "
useradd -m -G wheel,systemd-journal tester; echo \"tester ALL=(ALL) NOPASSWD: ALL\" >/etc/sudoers.d/tester
mkdir -p /var/lib/systemd/linger; touch /var/lib/systemd/linger/tester
mv /root/sudosoc /home/tester/sudosoc; chown -R tester: /home/tester/sudosoc
sed -i \"s/^GRUB_CMDLINE_LINUX_DEFAULT=.*/GRUB_CMDLINE_LINUX_DEFAULT=\\\"console=ttyS0 loglevel=4\\\"/; s/^GRUB_TIMEOUT=.*/GRUB_TIMEOUT=1/; s/^#\\?GRUB_DEFAULT=.*/GRUB_DEFAULT=saved/\" /etc/default/grub
sed -i \"s/ autodetect//\" /etc/mkinitcpio.conf; mkinitcpio -P >/dev/null 2>&1 || true
grub-install --target=i386-pc $loop >/dev/null 2>&1
grub-mkconfig -o /boot/grub/grub.cfg >/dev/null 2>&1
pacman -Sy >/dev/null
cd /home/tester/sudosoc; runuser -u tester -- ./install.sh --only=hardware,recovery --yes 2>&1 | sed \"s/\\x1b\\[[0-9;]*m//g\" | grep -E \"\\[ok\\]|\\[!\\]|\\[x\\]|\\[--\\]\"
install -m 755 tests/boot-inside.sh /usr/local/bin/boot-inside
printf \"[Unit]\nDescription=The test\nAfter=multi-user.target user@1000.service\n[Service]\nType=simple\nExecStart=/usr/local/bin/boot-inside\nStandardOutput=tty\nStandardError=tty\nTTYPath=/dev/ttyS0\n[Install]\nWantedBy=multi-user.target\n\" >/etc/systemd/system/boot-inside.service
# Made on a loop device, whose name means nothing in the machine itself.
sed -i \"s#root=/dev/loop[0-9a-z]*#root=UUID=$(blkid -s UUID -o value ${loop}p2)#\" /boot/grub/grub.cfg; grep -m1 -o \"root=[^ ]*\" /boot/grub/grub.cfg
systemctl enable -q boot-inside.service; systemctl mask -q serial-getty@ttyS0.service
"'

start() { timeout 300 qemu-system-x86_64 -machine q35,accel=kvm -cpu host -smp 2 -m 2048 -drive "file=$disk,if=virtio,format=raw" -display none -serial "file:$work/$1.log" -no-reboot -nic none || true
          sed 's/\x1b\[[0-9;?]*[A-Za-z]//g; s/\r//g' "$work/$1.log" | grep -aE '^(\[ok\]|\[x\]|::)' || { echo "Start $1 said nothing. The end of it:"; tail -c 3000 "$work/$1.log"; exit 1; }; }
for n in 1 2 3 4 5; do echo "== start $n"; start "$n"; done
cat "$work"/*.log | tr -d '\r' >"$work/all.txt"
if grep -aq '^\[x\]' "$work/all.txt" || ! grep -aq '^:: finished' "$work/all.txt"; then echo "boot: something is wrong"; exit 1; fi
echo "boot: all good"
