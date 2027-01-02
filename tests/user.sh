#!/usr/bin/env bash
#
# Starts the disk tests/user-disk.sh made and walks one journey on it, as a
# person with a keyboard, a mouse and a pair of eyes - and nothing inside the
# machine.
#
#   tests/user.sh tests/journeys/login-lock.yml        needs /dev/kvm and qemu
#
# The machine writes its own console to $WORK/console.log, and that log is kept
# whether the journey passes or fails. The disk itself is never written to: the
# machine runs on a layer over it, so the next journey starts from the same
# place.
set -euo pipefail
cd "$(dirname "$0")/.."
journey="${1:?which journey}"
work="${WORK:-/var/tmp/sudosoc-user}"
base="$work/disk.qcow2"; [[ -f "$base" ]] || { echo "user: no $base - run tests/user-disk.sh"; exit 2; }
pics="${PICTURES:-$PWD/pictures}"; mkdir -p "$pics"
run="$work/run.qcow2"; sock="$work/qmp.sock"; log="$work/console.log"
export TEST_PASSWORD="${TEST_PASSWORD:-sudosoc-test-1}"

rm -f "$run" "$sock" "$log"
qemu-img create -q -f qcow2 -b "$base" -F qcow2 "$run" >/dev/null

qemu-system-x86_64 \
    -machine q35,accel=kvm -cpu host -smp "${SMP:-3}" -m "${MEM:-4096}" \
    -drive "file=$run,if=virtio,format=qcow2" \
    -vga none -device virtio-vga,xres=1920,yres=1080 \
    -device qemu-xhci -device usb-tablet \
    -netdev user,id=n0 -device virtio-net-pci,netdev=n0 \
    -display none -serial "file:$log" \
    -qmp "unix:$sock,server=on,wait=off" &
vm=$!
trap 'kill '"$vm"' 2>/dev/null || true; cp -f "$log" "$pics/console.log" 2>/dev/null || true' EXIT

bad=0
timeout "${JOURNEY_TIMEOUT:-900}" python3 tests/drive.py \
    --qmp "$sock" --journey "$journey" --pictures "$pics" || bad=$?

cp -f "$log" "$pics/console.log" 2>/dev/null || true
echo "== the machine's own log: $pics/console.log ($(wc -l <"$log" 2>/dev/null || echo 0) lines)"
grep -aiE '(^|[^a-z])(error|failed|fatal|segfault|oops)' "$log" 2>/dev/null | tail -20 || true
(( bad )) && echo "user: the journey did not finish" || echo "user: all good"
exit $bad
