#!/usr/bin/env bash
#
# Runs inside the half-built machine, under arch-chroot, and does what a person
# with a terminal does: makes the user, runs the installer, and then takes away
# the password-less sudo it needed while it worked.
#
#   bash tests/user-inside.sh <loop device> <filesystem uuid>
#
# Its own file so that nothing here has to be written through three layers of
# quotes; tests/user-disk.sh copies it in and calls it.
set -euo pipefail
loop="${1:?which loop device}"
uuid="${2:?which filesystem uuid}"
log=/root/install.log

useradd -m -G wheel,systemd-journal tester
echo "tester:$(cat /root/.pw)" | chpasswd
rm -f /root/.pw
echo 'tester ALL=(ALL) NOPASSWD: ALL' >/etc/sudoers.d/installing
mv /root/sudosoc /home/tester/sudosoc
chown -R tester: /home/tester/sudosoc

ln -sf /usr/share/zoneinfo/UTC /etc/localtime
echo 'en_US.UTF-8 UTF-8' >/etc/locale.gen
locale-gen >/dev/null 2>&1
echo 'LANG=en_US.UTF-8' >/etc/locale.conf
echo sudosoc >/etc/hostname
sed -i 's/^GRUB_TIMEOUT=.*/GRUB_TIMEOUT=3/; s/^#\?GRUB_DEFAULT=.*/GRUB_DEFAULT=saved/' /etc/default/grub
sed -i 's/ autodetect//' /etc/mkinitcpio.conf
pacman -Sy >/dev/null

cd /home/tester/sudosoc
runuser -u tester -- ./install.sh --desktop=kde --browser=firefox --yes \
    --only=base,hardware,desktop,everyday,branding,cursors,settings,hardening,recovery 2>&1 \
    | sed 's/\x1b\[[0-9;]*m//g' | tee "$log" | grep -E '\[ok\]|\[!\]|\[x\]|\[--\]' || true
grep -q 'install finished' "$log" || {
    echo '[x] the installer stopped before the end'; tail -40 "$log"; exit 1; }

# The kernel line. The machine talks to the test over the serial port, and
# Plymouth hands the screen back to plain text the moment it sees a serial
# console - which would mean the boot screen never gets tried at all. The
# installer owns this line, so whatever it left is kept and only what is
# missing is added; anything it should have set and did not is said out loud.
line=$(sed -n 's/^GRUB_CMDLINE_LINUX_DEFAULT="\(.*\)"$/\1/p' /etc/default/grub)
for want in quiet splash; do
    case " $line " in
        *" $want "*) ;;
        *) echo "[!] the installer left no '$want' on the kernel line - adding it for the test"
           line="$line $want" ;;
    esac
done
for want in console=ttyS0,115200 plymouth.ignore-serial-consoles; do
    case " $line " in *" $want "*) ;; *) line="$line $want" ;; esac
done
sed -i "s#^GRUB_CMDLINE_LINUX_DEFAULT=.*#GRUB_CMDLINE_LINUX_DEFAULT=\"$line\"#" /etc/default/grub
echo "[ok] kernel line: $line"
if [[ -x /usr/bin/plymouthd ]]; then echo '[ok] plymouth is installed'
else echo '[!] plymouth is not installed - there will be no boot screen to look at'; fi

systemctl set-default graphical.target >/dev/null
systemctl enable -q sddm.service 2>/dev/null || true
mkinitcpio -P >/dev/null 2>&1 || true
grub-install --target=i386-pc "$loop" >/dev/null 2>&1
grub-mkconfig -o /boot/grub/grub.cfg >/dev/null 2>&1
# Made on a loop device, whose name means nothing in the machine itself.
sed -i "s#root=/dev/loop[0-9a-z]*#root=UUID=$uuid#" /boot/grub/grub.cfg
grep -m1 -o 'root=[^ ]*' /boot/grub/grub.cfg | sed 's/^/[ok] /'

# From here the machine is on its own: no password-less sudo, no autologin.
rm -f /etc/sudoers.d/installing
rm -f /etc/sddm.conf.d/*autologin* 2>/dev/null || true
if grep -rq '^\[Autologin\]' /etc/sddm.conf /etc/sddm.conf.d/ 2>/dev/null; then
    echo '[x] something set up an autologin'; exit 1; fi
if runuser -u tester -- sudo -n true 2>/dev/null; then
    echo '[x] sudo still answers without a password'; exit 1; fi
echo '[ok] sudo asks for a password'
systemctl is-enabled sddm.service | sed 's/^/[ok] sddm is /'
systemctl get-default | sed 's/^/[ok] default target is /'
