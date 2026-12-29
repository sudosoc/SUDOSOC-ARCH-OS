#!/usr/bin/env bash
# Preflight - refuse to run anywhere this installer would break things.

step_preflight() {
    step "Environment checks"

    if [[ $EUID -eq 0 ]]; then
        err "Do not run this as root - makepkg refuses to build AUR packages as root."
        cat <<'EN'

  No ordinary user yet? Run the bootstrap first:

  curl -sL https://raw.githubusercontent.com/sudosoc/SUDOSOC-ARCH-OS/main/bootstrap.sh | bash

EN
        exit 1
    fi

    [[ -f /etc/arch-release ]] || die "This is not Arch Linux. The installer is built on pacman and the AUR."
    ok "Arch Linux"

    have_cmd sudo || die "sudo is not installed."
    log "Checking sudo rights..."
    sudo -v || die "sudo rights are required."
    ok "sudo works"

    # Keep sudo alive for the whole run so long builds do not stall on a prompt.
    if [[ "${DRY_RUN:-0}" != "1" ]]; then
        ( while true; do sudo -n true; sleep 50; kill -0 "$$" 2>/dev/null || exit; done ) 2>/dev/null &
        SUDO_KEEPALIVE_PID=$!
        trap 'kill "$SUDO_KEEPALIVE_PID" 2>/dev/null || true' EXIT
    fi

    if grep -qiE 'microsoft|wsl' /proc/version 2>/dev/null; then
        warn "Running under WSL. Waydroid will not work here - it needs real kernel access."
        warn "Everything else (Wine, desktop, tools) still works."
        WSL_DETECTED=1
    else
        WSL_DETECTED=0
    fi

    # Waydroid is an LXC container on the running kernel, not a virtual
    # machine, so nested virtualisation has nothing to do with it. What
    # actually bites inside a VM is graphics: with no 3D acceleration the
    # Android surface has to be rendered in software.
    VIRT_TYPE="none"
    IS_VM=0
    if systemd-detect-virt --quiet 2>/dev/null; then
        VIRT_TYPE="$(systemd-detect-virt 2>/dev/null || echo unknown)"
        IS_VM=1
        log "Virtual machine: $VIRT_TYPE"
        skipped android || { warn "Enable 3D acceleration in the VM settings, or Waydroid renders in software and crawls."
        warn "Log in to a Wayland session, not X11 - Waydroid needs Wayland."; }
    fi
    export VIRT_TYPE IS_VM

    log "Testing the connection..."
    # One site being down for a moment is not the same as having no internet.
    local site try up=""
    for try in 1 2 3; do
        for site in https://archlinux.org https://geo.mirror.pkgbuild.com https://github.com; do
            if timeout 15 curl -fsS -o /dev/null "$site" 2>/dev/null; then up=1; break 2; fi
        done
        if (( try < 3 )); then sleep 5; fi
    done
    [[ -n "$up" ]] || die "No internet connection: neither archlinux.org, its mirror nor github.com answers."
    ok "Connection works"

    local avail_gb
    avail_gb=$(df -BG --output=avail / 2>/dev/null | tail -1 | tr -dc '0-9' || true)
    avail_gb="${avail_gb:-0}"
    if (( avail_gb < 25 )); then
        warn "Only ${avail_gb}GB free on /. A full install needs at least 25GB."
        ask_yn "Continue anyway?" n \
            || die "Stopped at your request."
    else
        ok "Free space: ${avail_gb}GB"
    fi

    # The single most common reason Waydroid fails on Arch.
    KERNEL_RELEASE="$(uname -r)"
    log "Kernel: $KERNEL_RELEASE"
    # Three different states, and they are not the same thing. A module file
    # on disk is not a loaded driver, and a loaded driver is not a mounted
    # binderfs -- reporting "ready" off modinfo alone was simply wrong.
    if grep -qw binder /proc/filesystems 2>/dev/null; then
        if mountpoint -q /dev/binderfs 2>/dev/null; then
            BINDER_STATE="ready"
            ok "binder registered and binderfs mounted"
        else
            BINDER_STATE="needs-mount"
            log "binder is in the kernel; binderfs will be mounted during install"
        fi
    elif modinfo rust_binder >/dev/null 2>&1 || modinfo binder_linux >/dev/null 2>&1; then
        BINDER_STATE="needs-modprobe"
        log "binder module present but not loaded; the installer will load it"
    else
        BINDER_STATE="needs-dkms"
        skipped android || warn "This kernel has no binder. binder_linux-dkms will be built from the AUR."
    fi
    export BINDER_STATE WSL_DETECTED KERNEL_RELEASE

    if grep -qE '^\s*\[multilib\]' /etc/pacman.conf 2>/dev/null; then
        MULTILIB_ON=1
        ok "multilib repository is enabled"
    else
        MULTILIB_ON=0
        log "multilib is off - enabling it for 32-bit Wine"
    fi
    export MULTILIB_ON
}
