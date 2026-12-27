#!/usr/bin/env bash
# Base system: repos, build tools, an AUR helper, and the everyday userland.

step_base() {
    step "الأساس والمستودعات"

    if [[ "$MULTILIB_ON" == "0" ]]; then
        log "بفعّل multilib…"
        run_sh "sudo sed -i '/^#\\[multilib\\]/,/^#Include = .*mirrorlist/ s/^#//' /etc/pacman.conf"
        grep -qE '^\s*\[multilib\]' /etc/pacman.conf 2>/dev/null || warn "ماقدرتش أفعّل multilib تلقائياً — فعّله يدوياً في /etc/pacman.conf"
    fi

    # Parallel downloads and colour make a long install far less painful.
    grep -qE '^\s*ParallelDownloads' /etc/pacman.conf 2>/dev/null \
        || run_sh "sudo sed -i 's/^#ParallelDownloads.*/ParallelDownloads = 10/' /etc/pacman.conf"
    grep -qE '^\s*Color' /etc/pacman.conf 2>/dev/null \
        || run_sh "sudo sed -i 's/^#Color/Color/' /etc/pacman.conf"

    log "بحدّث قواعد الحزم…"
    run sudo pacman -Syu --noconfirm

    log "أدوات البناء والأساسيات…"
    pac_install base-devel git curl wget rsync unzip p7zip \
                python python-pip python-requests \
                pipewire pipewire-pulse pipewire-alsa wireplumber \
                networkmanager bluez bluez-utils \
                fastfetch htop ripgrep fd bat eza jq \
                linux-headers dkms

    enable_service NetworkManager.service
    enable_service bluetooth.service

    detect_or_install_aur_helper
}

detect_or_install_aur_helper() {
    step "مساعد الـ AUR"

    local h
    for h in yay paru; do
        if have_cmd "$h"; then
            AUR_HELPER="$h"; export AUR_HELPER
            ok "موجود بالفعل: $h"
            return 0
        fi
    done

    log "مفيش مساعد AUR — هبني yay من المصدر."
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
    ) || { rm -rf "$tmp"; die "فشل بناء yay."; }
    rm -rf "$tmp"

    have_cmd yay || die "yay اتبنى بس مش موجود في الـ PATH."
    AUR_HELPER=yay; export AUR_HELPER
    ok "yay جاهز"
}
