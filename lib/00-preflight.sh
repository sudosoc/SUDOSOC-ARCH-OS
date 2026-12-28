#!/usr/bin/env bash
# Preflight - refuse to run anywhere this installer would break things.

step_preflight() {
    step "$(t 'Environment checks' 'فحص البيئة')"

    if [[ $EUID -eq 0 ]]; then
        err "$(t 'Do not run this as root - makepkg refuses to build AUR packages as root.' \
               'متشغّلش السكربت كـ root — بناء حزم الـ AUR بيرفض الـ root.')"
        if is_ar; then
            cat <<'AR'

  لو لسه معندكش مستخدم عادي، شغّل التجهيز الأولي:

      curl -sL https://raw.githubusercontent.com/sudosoc/SUDOSOC-ARCH-OS/main/bootstrap.sh | bash

AR
        else
            cat <<'EN'

  No ordinary user yet? Run the bootstrap first:

      curl -sL https://raw.githubusercontent.com/sudosoc/SUDOSOC-ARCH-OS/main/bootstrap.sh | bash

EN
        fi
        exit 1
    fi

    [[ -f /etc/arch-release ]] || die "$(t 'This is not Arch Linux. The installer is built on pacman and the AUR.' \
                                           'ده مش نظام Arch. السكربت ده متبني على pacman و AUR.')"
    ok "$(t 'Arch Linux' 'نظام Arch')"

    have_cmd sudo || die "$(t 'sudo is not installed.' 'sudo مش متنصّب.')"
    log "$(t 'Checking sudo rights...' 'بتأكد من صلاحيات sudo…')"
    sudo -v || die "$(t 'sudo rights are required.' 'محتاج صلاحيات sudo.')"
    ok "$(t 'sudo works' 'sudo شغال')"

    # Keep sudo alive for the whole run so long builds do not stall on a prompt.
    if [[ "${DRY_RUN:-0}" != "1" ]]; then
        ( while true; do sudo -n true; sleep 50; kill -0 "$$" 2>/dev/null || exit; done ) 2>/dev/null &
        SUDO_KEEPALIVE_PID=$!
        trap 'kill "$SUDO_KEEPALIVE_PID" 2>/dev/null || true' EXIT
    fi

    if grep -qiE 'microsoft|wsl' /proc/version 2>/dev/null; then
        warn "$(t 'Running under WSL. Waydroid will not work here - it needs real kernel access.' \
                 'إنت جوه WSL. Waydroid مش هيشتغل هنا — محتاج وصول حقيقي للنواة.')"
        warn "$(t 'Everything else (Wine, desktop, tools) still works.' \
                 'باقي الحاجات (Wine، الواجهة، الأدوات) هتشتغل عادي.')"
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
        log "$(t "Virtual machine: $VIRT_TYPE" "بيئة وهمية: $VIRT_TYPE")"
        warn "$(t 'Enable 3D acceleration in the VM settings, or Waydroid renders in software and crawls.' \
                 'فعّل 3D acceleration في إعدادات الجهاز الوهمي، وإلا Waydroid هيرسم برمجياً وهيبقى بطيء.')"
        warn "$(t 'Log in to a Wayland session, not X11 - Waydroid needs Wayland.' \
                 'وخلّي جلسة الدخول Wayland مش X11 — Waydroid محتاج Wayland.')"
    fi
    export VIRT_TYPE IS_VM

    log "$(t 'Testing the connection...' 'بختبر الاتصال…')"
    if ! timeout 15 curl -fsS -o /dev/null https://archlinux.org 2>/dev/null; then
        die "$(t 'No internet connection (or archlinux.org is not answering).' \
                'مفيش اتصال بالإنترنت (أو archlinux.org مش راضي يرد).')"
    fi
    ok "$(t 'Connection works' 'الاتصال شغال')"

    local avail_gb
    avail_gb=$(df -BG --output=avail / 2>/dev/null | tail -1 | tr -dc '0-9' || true)
    avail_gb="${avail_gb:-0}"
    if (( avail_gb < 25 )); then
        warn "$(t "Only ${avail_gb}GB free on /. A full install needs at least 25GB." \
                 "المساحة الفاضية على / هي ${avail_gb}GB. التثبيت الكامل محتاج 25GB على الأقل.")"
        ask_yn "$(t 'Continue anyway?' 'أكمّل برضه؟')" n \
            || die "$(t 'Stopped at your request.' 'اتوقف بناءً على طلبك.')"
    else
        ok "$(t "Free space: ${avail_gb}GB" "المساحة الفاضية: ${avail_gb}GB")"
    fi

    # The single most common reason Waydroid fails on Arch.
    KERNEL_RELEASE="$(uname -r)"
    log "$(t "Kernel: $KERNEL_RELEASE" "النواة: $KERNEL_RELEASE")"
    # Three different states, and they are not the same thing. A module file
    # on disk is not a loaded driver, and a loaded driver is not a mounted
    # binderfs -- reporting "ready" off modinfo alone was simply wrong.
    if grep -qw binder /proc/filesystems 2>/dev/null; then
        if mountpoint -q /dev/binderfs 2>/dev/null; then
            BINDER_STATE="ready"
            ok "$(t 'binder registered and binderfs mounted' \
                   'binder مسجّل و binderfs متركّب')"
        else
            BINDER_STATE="needs-mount"
            log "$(t 'binder is in the kernel; binderfs will be mounted during install' \
                   'binder موجود في النواة؛ هنركّب binderfs أثناء التثبيت')"
        fi
    elif modinfo rust_binder >/dev/null 2>&1 || modinfo binder_linux >/dev/null 2>&1; then
        BINDER_STATE="needs-modprobe"
        log "$(t 'binder module present but not loaded; the installer will load it' \
               'موديول binder موجود بس مش محمّل؛ المثبّت هيحمّله')"
    else
        BINDER_STATE="needs-dkms"
        warn "$(t 'This kernel has no binder. binder_linux-dkms will be built from the AUR.' \
                 'النواة دي مفيهاش binder. هنركّب binder_linux-dkms من الـ AUR.')"
    fi
    export BINDER_STATE WSL_DETECTED KERNEL_RELEASE

    if grep -qE '^\s*\[multilib\]' /etc/pacman.conf 2>/dev/null; then
        MULTILIB_ON=1
        ok "$(t 'multilib repository is enabled' 'مستودع multilib مفعّل')"
    else
        MULTILIB_ON=0
        log "$(t 'multilib is off - enabling it for 32-bit Wine' \
               'مستودع multilib مش مفعّل — هنفعّله عشان Wine بـ 32-bit')"
    fi
    export MULTILIB_ON
}
