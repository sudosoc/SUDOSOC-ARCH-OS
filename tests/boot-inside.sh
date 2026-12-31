#!/usr/bin/env bash
# One step for every start of the machine tests/boot.sh makes.
set -uo pipefail
# Line by line: a login prompt on the same line would cut an open one off.
exec > >(while IFS= read -r l; do printf "%s\n" "$l" >/dev/ttyS0; done) 2>&1
mark=/var/lib/boot-step; step="$(cat $mark 2>/dev/null || echo 1)"
t() { local n="$1" o; shift; if o="$("$@" 2>&1)"; then echo "[ok] $n"; else echo "[x]  $n"; echo "$o" | tail -15; fi; }
st() { local s; s="$(sudosoc-hibernate status)"; grep -qx "$1" <<<"$s" || { echo "$s"; return 1; }; }
next() { echo "$1" >$mark; sync; sleep 1; }
for _ in $(seq 60); do systemctl is-system-running 2>/dev/null | grep -q 'running\|degraded' && break; sleep 1; done
echo; echo ":: step $step, kernel $(uname -r)"
case "$step" in
1)
    t "The usual kernel starts, not the spare one" bash -c '! uname -r | grep -q lts'
    t "Part of the memory is compressed" bash -c 'swapon --show=NAME,PRIO --noheadings | tee /dev/stderr | grep -q "zram0 *100"'
    t "The kernel does not do it a second time" grep -qx N /sys/module/zswap/parameters/enabled
    t "Something watches the memory" systemctl is-active systemd-oomd.service
    # A program of the user that takes all there is, beside one that behaves.
    u() { runuser -u tester -- env XDG_RUNTIME_DIR=/run/user/1000 "$@"; }
    u systemd-run --user --slice=app.slice --unit=app-org.good.Quiet-1 --quiet sleep 600
    u systemd-run --user --slice=app.slice --unit=app-org.bad.Hungry-2 --quiet python3 -c 'import os, time
b = []
while True:
    b.append(bytearray(os.urandom(1 << 20)) * 8); time.sleep(.02)'
    for _ in $(seq 90); do sleep 1; journalctl -b --no-pager -o cat | grep -qE "(Killed|Marked) .*Hungry|^Out of memory: Killed process" && break; done; sleep 5
    t "The hungry program is closed" bash -c 'journalctl -b --no-pager -o cat | grep -E "(Killed|Marked) .*Hungry|^Out of memory: Killed process"'
    t "It is really gone" bash -c '! pgrep -f "bytearray[(]os.urandom"'
    t "The other one is not" u systemctl --user is-active app-org.good.Quiet-1.service
    t "Hibernating is off at first" st on=no
    t "It is turned on" sudosoc-hibernate on
    t "It asks for a restart" st ready=restart
    cat /etc/fstab | grep sudosoc-swap; grep CMDLINE_LINUX_DEFAULT /etc/default/grub
    next 2; systemctl reboot ;;
2)
    t "The kernel knows where to look" st ready=yes
    t "A snapshot can be taken beside the file" sudosoc-snapshot setup
    t "It is there" bash -c 'sudosoc-snapshot raw | grep "The first one"'
    next 3; echo "still here" >/run/not-on-disk; before="$(cat /proc/sys/kernel/random/boot_id)"
    echo ":: hibernating"
    sudosoc-hibernate try
    # From here on the machine has been off, or it never comes to this line.
    sleep 8
    echo; echo ":: back, step $step"
    t "What was only in memory is back" grep -q "still here" /run/not-on-disk
    t "It is the same start" test "$before" = "$(cat /proc/sys/kernel/random/boot_id)"
    t "The machine remembers that it can" st tried=worked
    t "It is turned off" sudosoc-hibernate off
    t "Nothing is left of it" bash -c '! grep -q "sudosoc-swap" /etc/fstab && ! grep -q "resume=" /etc/default/grub && ! test -e /.sudosoc-swap && ! swapon --show | grep -q hibernate'
    t "The spare kernel is in the menu" bash -c "grep -A12 'SUDOSOC ARCH OS (spare kernel)' /boot/grub/grub.cfg | tee /dev/stderr | grep -q vmlinuz-linux-lts"
    next 4; grub-reboot 'SUDOSOC ARCH OS (spare kernel)'; sync; systemctl reboot ;;
3)  echo "[x]  The machine started afresh instead of coming back"; st tried=failed; next 4; systemctl reboot ;;
4)
    grub-editenv - unset next_entry        # GRUB cannot write on btrfs, so it would stay
    t "The spare kernel starts" bash -c 'uname -r | grep lts'
    sudosoc-history look "Before the test" >/dev/null
    echo "TESTED=1" >/etc/boot-test.conf
    t "A changed file is noticed" sudosoc-history look
    id="$(sudosoc-history | awk '/boot-test.conf/{print $3" "$4" "$5; exit}' | grep -oE 's[0-9a-f]{12}')"
    t "And taken back" bash -c "sudosoc-history undo $id && ! test -e /etc/boot-test.conf"
    t "Starting can be measured" bash -c 'sudosoc-startup --json | python3 -c "import json,sys; s=json.load(sys.stdin); assert s[\"total\"] > 1 and s[\"rows\"], s"'
    # An update that went wrong, and the way back. The step is written first: it
    # is part of what goes back.
    next 5
    t "A snapshot before the update" sudosoc-snapshot create "Before the update"
    n="$(sudosoc-snapshot raw | grep "Before the update" | cut -f1)"
    echo "a document" >/home/tester/kept.txt
    t "The update breaks something" bash -c 'pacman -Rdd --noconfirm git && ! command -v git && touch /usr/bin/left-behind'
    t "Going back to $n" sudosoc-snapshot restore "$n"
    sync; systemctl reboot ;;
5)
    t "What the update broke is whole again" bash -c 'git --version && pacman -Qk git && ! test -e /usr/bin/left-behind'
    t "Documents did not go back with it" grep -q "a document" /home/tester/kept.txt
    t "After that the usual one again" bash -c '! uname -r | grep -q lts'
    t "No service has failed" bash -c '[[ -z "$(systemctl --failed --no-legend --plain | tee /dev/stderr)" ]]'
    echo ":: finished"; sync; systemctl poweroff ;;
esac
