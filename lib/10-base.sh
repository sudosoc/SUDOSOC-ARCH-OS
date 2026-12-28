#!/usr/bin/env bash
# Base system: repos, build tools, an AUR helper, and the everyday userland.

step_base() {
    step "$(t 'Base system and repositories' 'الأساس والمستودعات')"

    if [[ "$MULTILIB_ON" == "0" ]]; then
        log "$(t 'Enabling multilib...' 'بفعّل multilib…')"
        run_sh "sudo sed -i '/^#\\[multilib\\]/,/^#Include = .*mirrorlist/ s/^#//' /etc/pacman.conf"
        grep -qE '^\s*\[multilib\]' /etc/pacman.conf 2>/dev/null \
            || warn "$(t 'Could not enable multilib automatically - do it by hand in /etc/pacman.conf' \
                        'ماقدرتش أفعّل multilib تلقائياً — فعّله يدوياً في /etc/pacman.conf')"
    fi

    # Parallel downloads and colour make a long install far less painful.
    grep -qE '^\s*ParallelDownloads' /etc/pacman.conf 2>/dev/null \
        || run_sh "sudo sed -i 's/^#ParallelDownloads.*/ParallelDownloads = 10/' /etc/pacman.conf"
    grep -qE '^\s*Color' /etc/pacman.conf 2>/dev/null \
        || run_sh "sudo sed -i 's/^#Color/Color/' /etc/pacman.conf"

    log "$(t 'Refreshing package databases...' 'بحدّث قواعد الحزم…')"
    run sudo pacman -Syu --noconfirm

    log "$(t 'Build tools and essentials...' 'أدوات البناء والأساسيات…')"
    pac_install base-devel git curl wget rsync unzip p7zip \
                python python-pip python-requests \
                pipewire pipewire-pulse pipewire-alsa wireplumber \
                networkmanager bluez bluez-utils \
                fastfetch htop ripgrep fd bat eza jq \
                linux-headers dkms

    enable_service NetworkManager.service
    enable_service bluetooth.service

    _base_guest_tools
    detect_or_install_aur_helper
}

# Inside a VM, the guest tools are what give you a resizable screen and a
# shared clipboard. Without them the desktop is stuck at a tiny resolution.
_base_guest_tools() {
    [[ "${IS_VM:-0}" == "1" ]] || return 0

    case "${VIRT_TYPE:-}" in
        vmware)
            log "$(t 'VMware guest tools...' 'أدوات ضيف VMware…')"
            # gtkmm3 is what open-vm-tools needs for clipboard and drag-drop.
            # xf86-video-vmware is gone from the repos; modesetting handles it.
            pac_install open-vm-tools gtkmm3 mesa
            enable_service vmtoolsd.service
            enable_service vmware-vmblock-fuse.service
            ;;
        oracle)
            log "$(t 'VirtualBox guest tools...' 'أدوات ضيف VirtualBox…')"
            pac_install virtualbox-guest-utils
            enable_service vboxservice.service
            ;;
        kvm|qemu)
            log "$(t 'QEMU/KVM guest tools...' 'أدوات ضيف QEMU/KVM…')"
            pac_install spice-vdagent qemu-guest-agent mesa
            enable_service spice-vdagentd.service
            ;;
        *)
            log "$(t "Unknown hypervisor (${VIRT_TYPE:-?}) - skipping guest tools." \
                   "بيئة وهمية غير معروفة (${VIRT_TYPE:-?}) — اتخطّينا أدوات الضيف.")"
            ;;
    esac
}

detect_or_install_aur_helper() {
    step "$(t 'AUR helper' 'مساعد الـ AUR')"

    local h
    for h in yay paru; do
        if have_cmd "$h"; then
            AUR_HELPER="$h"; export AUR_HELPER
            ok "$(t "Already present: $h" "موجود بالفعل: $h")"
            return 0
        fi
    done

    log "$(t 'No AUR helper found - building yay from source.' 'مفيش مساعد AUR — هبني yay من المصدر.')"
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
    ) || { rm -rf "$tmp"; die "$(t 'Building yay failed.' 'فشل بناء yay.')"; }
    rm -rf "$tmp"

    have_cmd yay || die "$(t 'yay was built but is not on PATH.' 'yay اتبنى بس مش موجود في الـ PATH.')"
    AUR_HELPER=yay; export AUR_HELPER
    ok "$(t 'yay is ready' 'yay جاهز')"
}
