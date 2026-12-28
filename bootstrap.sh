#!/usr/bin/env bash
#
# SUDOSOC ARCH OS - root-side bootstrap
#
# install.sh refuses to run as root, because makepkg will not build AUR
# packages as root. On a fresh Arch install there is often no other account
# yet. This script is the missing first step: run it ONCE as root.
#
#   curl -sL https://raw.githubusercontent.com/sudosoc/SUDOSOC-ARCH-OS/main/bootstrap.sh | bash
#
# It installs sudo and git, adds the guest tools when running in a virtual
# machine (so the screen resizes and the clipboard is shared), creates a user
# in the wheel group, and clones the project into that user's home.
#
# English only on purpose: this always runs on a bare Linux console, which
# has no bidi and no glyph joining, so Arabic comes out as garbage there.
#
set -uo pipefail

USERNAME="${SUDOSOC_USER:-sudosoc}"
REPO="https://github.com/sudosoc/SUDOSOC-ARCH-OS.git"

C_RESET=$'\033[0m'; C_BOLD=$'\033[1m'
C_GRAY=$'\033[38;2;138;138;138m'; C_BLOOD=$'\033[38;2;139;26;38m'
C_NAVY=$'\033[38;2;42;88;148m'; C_GREEN=$'\033[38;2;106;153;85m'
C_AMBER=$'\033[38;2;191;146;42m'; C_WHITE=$'\033[38;2;232;230;227m'

log()  { printf '%s::%s %s\n'  "$C_NAVY"  "$C_RESET" "$*"; }
ok()   { printf '%s ok%s %s\n' "$C_GREEN" "$C_RESET" "$*"; }
warn() { printf '%s  !%s %s\n' "$C_AMBER" "$C_RESET" "$*" >&2; }
die()  { printf '%s  x%s %s\n' "$C_BLOOD" "$C_RESET" "$*" >&2; exit 1; }

printf '\n%s%sSUDOSOC ARCH OS - bootstrap%s\n\n' "$C_WHITE" "$C_BOLD" "$C_RESET"

[[ $EUID -eq 0 ]] || die "Run this as root."
[[ -f /etc/arch-release ]] || die "This is not Arch Linux."

# Install only what actually exists, so one renamed package cannot stop us.
install_if_present() {
    local p want=()
    for p in "$@"; do
        if pacman -Si "$p" >/dev/null 2>&1; then
            want+=("$p")
        else
            warn "not in the repositories, skipped: $p"
        fi
    done
    (( ${#want[@]} )) || return 0
    pacman -S --needed --noconfirm "${want[@]}" >/dev/null \
        || { warn "pacman failed for: ${want[*]}"; return 1; }
    return 0
}

# ---------------------------------------------------------------- packages --
log "Refreshing package databases and installing the essentials..."
pacman -Sy --noconfirm >/dev/null || die "Could not refresh the databases. Check the network."
install_if_present sudo git curl base-devel || die "Could not install the essentials."
ok "sudo and git are ready"

# ------------------------------------------------------------- guest tools --
# Without these a VM desktop is stuck at a tiny resolution and the host
# clipboard never reaches the guest.
VIRT="$(systemd-detect-virt 2>/dev/null || echo none)"
if [[ "$VIRT" != "none" ]]; then
    log "Virtual machine: $VIRT - installing guest tools..."
    case "$VIRT" in
        vmware)
            # gtkmm3 is what open-vm-tools needs for clipboard and drag-drop.
            # xf86-video-vmware was dropped from the repos; modesetting covers it.
            install_if_present open-vm-tools gtkmm3 mesa
            systemctl enable --now vmtoolsd.service 2>/dev/null || true
            systemctl enable --now vmware-vmblock-fuse.service 2>/dev/null || true
            ok "open-vm-tools running - clipboard and resize will work in a desktop session"
            ;;
        oracle)
            install_if_present virtualbox-guest-utils
            systemctl enable --now vboxservice.service 2>/dev/null || true
            ok "VirtualBox guest tools ready"
            ;;
        kvm|qemu)
            install_if_present spice-vdagent qemu-guest-agent mesa
            systemctl enable --now spice-vdagentd.service 2>/dev/null || true
            ok "QEMU guest tools ready"
            ;;
        *)  warn "Unknown hypervisor - skipped guest tools." ;;
    esac
fi

# -------------------------------------------------------------------- user --
if id -u "$USERNAME" >/dev/null 2>&1; then
    ok "user $USERNAME already exists"
else
    log "Creating the user $USERNAME..."
    useradd -m -G wheel -s /bin/bash "$USERNAME" || die "useradd failed."
    ok "user $USERNAME created"
fi

# An account that already existed may not be in wheel, and -G is only applied
# at creation time. Without this, sudo fails on the account we just told the
# user to switch to.
if id -nG "$USERNAME" | tr ' ' '\n' | grep -qx wheel; then
    ok "$USERNAME is in the wheel group"
else
    usermod -aG wheel "$USERNAME" || die "Could not add $USERNAME to wheel."
    ok "$USERNAME added to the wheel group"
fi

# A passwordless account cannot use sudo at all, so say so now rather than
# letting install.sh fail on its first command.
if passwd -S "$USERNAME" 2>/dev/null | awk '{print $2}' | grep -qE '^(NP|L)$'; then
    NEEDS_PASSWORD=1
else
    NEEDS_PASSWORD=0
fi

# wheel must be able to use sudo, or install.sh stops at the first command.
if grep -qE '^\s*%wheel\s+ALL=\(ALL:ALL\)\s+ALL' /etc/sudoers; then
    ok "wheel already has sudo"
else
    cp /etc/sudoers /etc/sudoers.sudosoc.bak
    sed -i 's/^#\s*%wheel ALL=(ALL:ALL) ALL/%wheel ALL=(ALL:ALL) ALL/' /etc/sudoers
    if visudo -c >/dev/null 2>&1; then
        ok "wheel enabled in sudoers (backup: /etc/sudoers.sudosoc.bak)"
    else
        mv /etc/sudoers.sudosoc.bak /etc/sudoers
        die "The sudoers edit did not validate - reverted. Enable wheel by hand with visudo."
    fi
fi

# -------------------------------------------------------------------- repo --
HOME_DIR="$(getent passwd "$USERNAME" | cut -d: -f6)"
PROJECT="$HOME_DIR/SUDOSOC-ARCH-OS"

if [[ -d "$PROJECT/.git" ]]; then
    log "Project already here - updating..."
    sudo -u "$USERNAME" git -C "$PROJECT" pull --ff-only >/dev/null 2>&1 \
        || warn "Could not update - continuing with the copy on disk."
else
    log "Cloning the project..."
    sudo -u "$USERNAME" git clone --depth 1 "$REPO" "$PROJECT" >/dev/null 2>&1 \
        || die "Clone failed. Check the network."
fi
chmod +x "$PROJECT/install.sh" 2>/dev/null || true
ok "project is at $PROJECT"

# ------------------------------------------------------------------ finish --
cat <<EOF

${C_NAVY}${C_BOLD}------------------------------------------${C_RESET}
  ${C_WHITE}${C_BOLD}Bootstrap finished${C_RESET}
${C_NAVY}${C_BOLD}------------------------------------------${C_RESET}

  ${C_AMBER}One thing left for you:${C_RESET} set a password for the user.
  sudo cannot work on an account with no password.

      ${C_GRAY}passwd $USERNAME${C_RESET}

  Then:

      ${C_GRAY}su - $USERNAME${C_RESET}
      ${C_GRAY}cd ~/SUDOSOC-ARCH-OS && ./install.sh${C_RESET}

EOF

if [[ "$VIRT" == "vmware" ]]; then
    printf '  %sNote:%s host-to-guest clipboard starts working once you are in a\n' "$C_AMBER" "$C_RESET"
    printf '  graphical session. On this console you still have to type by hand.\n\n'
fi
