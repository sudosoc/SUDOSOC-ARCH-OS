#!/usr/bin/env bash
#
# SUDOSOC ARCH OS — doctor
#
# Collects everything needed to work out why a layer is not running.
# Prints a short summary you can screenshot, and writes the full detail to
# a file you can share.
#
#   bash tools/doctor.sh
#
set -uo pipefail

OUT="${TMPDIR:-/tmp}/sudosoc-doctor-$(date +%Y%m%d-%H%M%S).txt"

C_RESET=$'\033[0m'; C_BOLD=$'\033[1m'
C_GRAY=$'\033[38;2;138;138;138m'; C_BLOOD=$'\033[38;2;139;26;38m'
C_NAVY=$'\033[38;2;42;88;148m'; C_GREEN=$'\033[38;2;106;153;85m'
C_AMBER=$'\033[38;2;191;146;42m'; C_WHITE=$'\033[38;2;232;230;227m'

hdr() { printf '\n%s== %s %s\n' "$C_NAVY$C_BOLD" "$1" "$C_RESET"; }
yes_() { printf '  %s[ok]%s %s\n' "$C_GREEN" "$C_RESET" "$*"; }
no_()  { printf '  %s[--]%s %s\n' "$C_BLOOD" "$C_RESET" "$*"; }
inf()  { printf '  %s%s%s\n' "$C_GRAY" "$*" "$C_RESET"; }

# Everything also goes to the report file, in full.
{
    echo "SUDOSOC doctor  $(date -Is)"
    echo "kernel:   $(uname -r)  $(uname -m)"
    echo "os:       $(grep -m1 PRETTY_NAME /etc/os-release 2>/dev/null)"
    echo "virt:     $(systemd-detect-virt 2>/dev/null)"
    echo "session:  TYPE=${XDG_SESSION_TYPE:-?} WAYLAND=${WAYLAND_DISPLAY:-none} DISPLAY=${DISPLAY:-none}"
} >"$OUT"

printf '%s%sSUDOSOC OS - doctor%s\n' "$C_WHITE" "$C_BOLD" "$C_RESET"

# ------------------------------------------------------------------ system --
hdr "System"
inf "kernel   $(uname -r) $(uname -m)"
inf "virt     $(systemd-detect-virt 2>/dev/null || echo none)"
inf "session  ${XDG_SESSION_TYPE:-unknown}  (wayland=${WAYLAND_DISPLAY:-none})"
if [[ "${XDG_SESSION_TYPE:-}" == "wayland" ]]; then
    yes_ "running on Wayland"
else
    no_ "NOT on Wayland - Waydroid needs a Wayland session"
fi

# ------------------------------------------------------------------ binder --
hdr "Binder"
{ echo; echo "=== binder ==="; } >>"$OUT"
# What actually matters, in order. The Rust binder driver creates no
# /dev/binder* nodes by design, so their absence is not a fault.
if grep -qw binder /proc/filesystems 2>/dev/null; then
    yes_ "binder filesystem registered in the kernel"
else
    no_ "binder NOT registered - load rust_binder or binder_linux"
fi
if mountpoint -q /dev/binderfs 2>/dev/null; then
    yes_ "/dev/binderfs mounted"
    inf "  $(ls /dev/binderfs 2>/dev/null | tr '\n' ' ')"
    [[ -e /dev/binderfs/binder-control ]] \
        && yes_ "binder-control present" || no_ "binder-control MISSING"
else
    no_ "/dev/binderfs not mounted - mount -t binder none /dev/binderfs"
fi
for d in /dev/binder /dev/hwbinder /dev/vndbinder; do
    [[ -e "$d" ]] && inf "$d present (legacy node)"
done
if grep -q '/dev/binderfs' /etc/fstab 2>/dev/null; then
    yes_ "fstab mounts binderfs at boot"
else
    no_ "fstab has no binderfs entry - it will not survive a reboot"
fi
{ grep -w binder /proc/filesystems; ls -l /dev/binder* 2>&1; ls -l /dev/binderfs 2>&1
  mount | grep -i binder; lsmod | grep -i binder; grep binderfs /etc/fstab; } >>"$OUT" 2>&1
mod="$(lsmod 2>/dev/null | grep -iE '^(binder_linux|rust_binder)' | awk '{print $1}' | head -1)"
[[ -n "$mod" ]] && yes_ "module loaded: $mod" || inf "no binder module listed (may be built in)"

# ---------------------------------------------------------------- waydroid --
hdr "Waydroid"
{ echo; echo "=== waydroid ==="; } >>"$OUT"
if command -v waydroid >/dev/null 2>&1; then
    yes_ "waydroid $(waydroid --version 2>/dev/null | head -1)"
else
    no_ "waydroid not installed"
fi
if systemctl is-active --quiet waydroid-container.service 2>/dev/null; then
    yes_ "container service running"
else
    no_ "container service not running"
fi
[[ -f /var/lib/waydroid/waydroid.cfg ]] && yes_ "image initialised" || no_ "no image (waydroid init never ran)"

inf "status:"
waydroid status 2>/dev/null | sed 's/^/    /' | head -8 || inf "    (waydroid not available)"
{ waydroid status; } >>"$OUT" 2>&1

# Read the persistent file: `waydroid prop get` only reflects a running
# session, so it reports nothing useful when the session is stopped.
BASE_PROP=/var/lib/waydroid/waydroid_base.prop
inf "persistent properties ($BASE_PROP):"
if [[ -r "$BASE_PROP" ]]; then
    for p in ro.hardware.gralloc ro.hardware.egl persist.waydroid.multi_windows; do
        v="$(grep -m1 "^${p}=" "$BASE_PROP" 2>/dev/null | cut -d= -f2-)"
        inf "    $p = ${v:-<unset>}"
    done
    cat "$BASE_PROP" >>"$OUT" 2>&1
else
    no_ "no waydroid_base.prop - nothing is set persistently"
fi

# --------------------------------------------------------------------- logs --
hdr "Last errors"
{ echo; echo "=== journal: waydroid-container ==="; } >>"$OUT"
sudo journalctl -u waydroid-container.service -n 200 --no-pager >>"$OUT" 2>&1

{ echo; echo "=== waydroid log (android logcat) ==="; } >>"$OUT"
timeout 15 sudo waydroid log >>"$OUT" 2>&1

{ echo; echo "=== dmesg (binder/waydroid/lxc) ==="; } >>"$OUT"
sudo dmesg 2>/dev/null | grep -iE 'binder|waydroid|lxc|apparmor|denied' | tail -60 >>"$OUT" 2>&1

{ echo; echo "=== lxc config ==="; } >>"$OUT"
cat /var/lib/waydroid/lxc/waydroid/config >>"$OUT" 2>&1

# The few lines that usually say what actually went wrong.
inf "most recent failures:"
grep -iE 'error|fatal|denied|failed|cannot|no such' "$OUT" 2>/dev/null \
    | grep -viE 'trying again|failed to get service' \
    | tail -12 | sed 's/^/    /'

# -------------------------------------------------------------- other bits --
hdr "Other layers"
command -v wine >/dev/null 2>&1 && yes_ "wine $(wine --version 2>/dev/null)" || no_ "wine missing"
command -v sudosoc-arsenal >/dev/null 2>&1 && yes_ "arsenal present" || no_ "arsenal missing"
grep -qE '^\s*\[blackarch\]' /etc/pacman.conf 2>/dev/null \
    && yes_ "blackarch repo added" || inf "blackarch repo not added"

{ echo; echo "=== packages ==="; pacman -Q waydroid python-pyqt6 wine 2>&1; } >>"$OUT"

printf '\n%s%sFull report:%s %s\n' "$C_WHITE" "$C_BOLD" "$C_RESET" "$OUT"
printf '%sShare it with:%s  cat %s\n\n' "$C_GRAY" "$C_RESET" "$OUT"
