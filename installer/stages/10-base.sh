#!/usr/bin/env bash
# Base system: repos, build tools, an AUR helper, and the everyday userland.

step_base() {
    step "Base system and repositories"

    if [[ "$MULTILIB_ON" == "0" ]]; then
        log "Enabling multilib..."
        run_sh "sudo sed -i '/^#\\[multilib\\]/,/^#Include = .*mirrorlist/ s/^#//' /etc/pacman.conf"
        # Some images ship a pacman.conf without the commented-out lines.
        grep -qE '^\s*\[multilib\]' /etc/pacman.conf 2>/dev/null \
            || run_sh "printf '\n[multilib]\nInclude = /etc/pacman.d/mirrorlist\n' | sudo tee -a /etc/pacman.conf >/dev/null"
        [[ "${DRY_RUN:-0}" == "1" ]] || grep -qE '^\s*\[multilib\]' /etc/pacman.conf 2>/dev/null \
            || warn "Could not enable multilib automatically - do it by hand in /etc/pacman.conf"
    fi

    # Parallel downloads and colour make a long install far less painful.
    grep -qE '^\s*ParallelDownloads' /etc/pacman.conf 2>/dev/null \
        || run_sh "sudo sed -i 's/^#ParallelDownloads.*/ParallelDownloads = 10/' /etc/pacman.conf"
    grep -qE '^\s*Color' /etc/pacman.conf 2>/dev/null \
        || run_sh "sudo sed -i 's/^#Color/Color/' /etc/pacman.conf"

    _base_mirrors

    log "Refreshing package databases..."
    run sudo pacman -Syu --noconfirm

    log "Build tools and essentials..."
    pac_install base-devel git curl wget rsync unzip 7zip less \
                python python-pip python-requests \
                pipewire pipewire-pulse pipewire-alsa wireplumber \
                networkmanager bluez bluez-utils \
                fastfetch htop ripgrep fd bat eza jq \
                linux-headers dkms

    enable_service NetworkManager.service
    enable_service bluetooth.service
    one_network_manager

    _base_guest_tools
    detect_or_install_aur_helper
}

# Several gigabytes come down over the next hour, so a minute spent picking
# mirrors pays for itself. Ranked by measured rate rather than by country:
# the nearest mirror is often not the fastest, and Egypt has very few Arch
# mirrors of its own, so a country filter here would narrow the list to
# almost nothing.
_base_mirrors() {
    log "Ranking download mirrors..."

    # multilib may have been turned on a moment ago, and pacman installs nothing
    # while the list of a repository is missing. The full update comes right after.
    if ! pkg_installed reflector; then
        run sudo pacman -Sy
        pac_install reflector
    fi
    have_cmd reflector || { warn "reflector is unavailable - mirrors left alone."; return 0; }

    run sudo cp -n /etc/pacman.d/mirrorlist /etc/pacman.d/mirrorlist.sudosoc-backup \
        || true

    if run sudo reflector --latest 40 --sort rate --number 20 \
            --protocol https --age 12 \
            --save /etc/pacman.d/mirrorlist; then
        ok "Mirrors ranked by speed (the old list is at mirrorlist.sudosoc-backup)."
    else
        warn "reflector failed - restoring the mirror list you had."
        run sudo cp /etc/pacman.d/mirrorlist.sudosoc-backup /etc/pacman.d/mirrorlist \
            || warn "Could not restore it either - check /etc/pacman.d/mirrorlist."
    fi
}

# Inside a VM, the guest tools are what give you a resizable screen and a
# shared clipboard. Without them the desktop is stuck at a tiny resolution.
_base_guest_tools() {
    [[ "${IS_VM:-0}" == "1" ]] || return 0

    case "${VIRT_TYPE:-}" in
        vmware)
            log "VMware guest tools..."
            # gtkmm3 is what open-vm-tools needs for clipboard and drag-drop.
            # xf86-video-vmware is gone from the repos; modesetting handles it.
            pac_install open-vm-tools gtkmm3 mesa
            enable_service vmtoolsd.service
            enable_service vmware-vmblock-fuse.service
            ;;
        oracle)
            log "VirtualBox guest tools..."
            pac_install virtualbox-guest-utils
            enable_service vboxservice.service
            ;;
        kvm|qemu)
            log "QEMU/KVM guest tools..."
            pac_install spice-vdagent qemu-guest-agent mesa
            enable_service spice-vdagentd.service
            ;;
        *)
            log "Unknown hypervisor (${VIRT_TYPE:-?}) - skipping guest tools."
            ;;
    esac
}

detect_or_install_aur_helper() {
    step "AUR helper"

    local h
    for h in yay paru; do
        if have_cmd "$h"; then
            AUR_HELPER="$h"; export AUR_HELPER
            ok "Already present: $h"
            return 0
        fi
    done

    log "No AUR helper found - building yay from source."
    if [[ "${DRY_RUN:-0}" == "1" ]]; then
        AUR_HELPER=yay; export AUR_HELPER; return 0
    fi

    local tmp
    tmp="$(mktemp -d)"
    (
        cd "$tmp"
        git clone --depth 1 https://aur.archlinux.org/yay-bin.git
        cd yay-bin
        makepkg -si --noconfirm
    ) || { rm -rf "$tmp"; die "Building yay failed."; }
    rm -rf "$tmp"

    have_cmd yay || die "yay was built but is not on PATH."
    AUR_HELPER=yay; export AUR_HELPER
    ok "yay is ready"
}
