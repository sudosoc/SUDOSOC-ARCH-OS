#!/usr/bin/env bash
# Preflight — refuse to run anywhere this installer would break things.

step_preflight() {
    step "فحص البيئة"

    if [[ $EUID -eq 0 ]]; then
        err "متشغّلش السكربت كـ root — بناء حزم الـ AUR بيرفض الـ root."
        cat <<'HOWTO'

  لو لسه معندكش مستخدم عادي، اعمل واحد من الـ root:

      pacman -Sy --needed --noconfirm sudo git
      useradd -m -G wheel -s /bin/bash sudosoc
      passwd sudosoc
      sed -i 's/^# *%wheel ALL=(ALL:ALL) ALL/%wheel ALL=(ALL:ALL) ALL/' /etc/sudoers
      su - sudosoc

  وبعدين شغّل السكربت من المستخدم ده.

HOWTO
        exit 1
    fi

    [[ -f /etc/arch-release ]] || die "ده مش نظام Arch. السكربت ده متبني على pacman و AUR."
    ok "نظام Arch"

    have_cmd sudo || die "sudo مش متنصّب."
    log "بتأكد من صلاحيات sudo…"
    sudo -v || die "محتاج صلاحيات sudo."
    ok "sudo شغال"

    # Keep sudo alive for the whole run so long builds do not stall on a prompt.
    if [[ "${DRY_RUN:-0}" != "1" ]]; then
        ( while true; do sudo -n true; sleep 50; kill -0 "$$" 2>/dev/null || exit; done ) 2>/dev/null &
        SUDO_KEEPALIVE_PID=$!
        trap 'kill "$SUDO_KEEPALIVE_PID" 2>/dev/null || true' EXIT
    fi

    if grep -qiE 'microsoft|wsl' /proc/version 2>/dev/null; then
        warn "إنت جوه WSL. Waydroid مش هيشتغل هنا — محتاج وصول حقيقي للنواة."
        warn "باقي الحاجات (Wine، الواجهة، الأدوات) هتشتغل عادي."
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
        log "بيئة وهمية: $VIRT_TYPE"
        warn "جوه VM فعّل 3D acceleration في إعدادات الجهاز، وإلا Waydroid هيرسم برمجياً وهيبقى بطيء."
        warn "وخلّي جلسة الدخول Wayland مش X11 — Waydroid محتاج Wayland."
    fi
    export VIRT_TYPE IS_VM

    # Network
    log "بختبر الاتصال…"
    if ! timeout 10 curl -fsS -o /dev/null https://archlinux.org 2>/dev/null; then
        die "مفيش اتصال بالإنترنت (أو archlinux.org مش راضي يرد)."
    fi
    ok "الاتصال شغال"

    # Disk space on /
    local avail_gb
    avail_gb=$(df -BG --output=avail / 2>/dev/null | tail -1 | tr -dc '0-9' || true)
    avail_gb="${avail_gb:-0}"
    if (( avail_gb < 25 )); then
        warn "المساحة الفاضية على / هي ${avail_gb}GB. التثبيت الكامل محتاج 25GB على الأقل."
        ask_yn "أكمّل برضه؟" n || die "اتوقف بناءً على طلبك."
    else
        ok "المساحة الفاضية: ${avail_gb}GB"
    fi

    # Kernel + binder (the single most common reason Waydroid fails on Arch)
    KERNEL_RELEASE="$(uname -r)"
    log "النواة: $KERNEL_RELEASE"
    if modinfo rust_binder >/dev/null 2>&1; then
        BINDER_STATE="builtin"; ok "النواة فيها rust_binder — Waydroid هيشتغل من غير DKMS"
    elif modinfo binder_linux >/dev/null 2>&1; then
        BINDER_STATE="builtin"; ok "النواة فيها binder_linux"
    else
        BINDER_STATE="needs-dkms"
        warn "النواة دي مفيهاش binder. هنركّب binder_linux-dkms من الـ AUR."
    fi
    export BINDER_STATE WSL_DETECTED KERNEL_RELEASE

    # multilib is required for 32-bit Wine
    if grep -qE '^\s*\[multilib\]' /etc/pacman.conf 2>/dev/null; then
        MULTILIB_ON=1; ok "مستودع multilib مفعّل"
    else
        MULTILIB_ON=0; log "مستودع multilib مش مفعّل — هنفعّله عشان Wine بـ 32-bit"
    fi
    export MULTILIB_ON
}
