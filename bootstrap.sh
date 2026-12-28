#!/usr/bin/env bash
#
# SUDOSOC ARCH OS — root-side bootstrap
#
# install.sh refuses to run as root, because building AUR packages as root is
# not allowed. On a fresh Arch install there is often no other account yet.
# This script is the missing first step: run it ONCE as root and it prepares
# everything install.sh needs.
#
#   curl -sL https://raw.githubusercontent.com/sudosoc/SUDOSOC-ARCH-OS/main/bootstrap.sh | bash
#
# It installs sudo and git, adds the guest tools when running in a virtual
# machine (so the screen resizes and the clipboard is shared), creates a user
# in the wheel group, and clones the project into that user's home.
#
set -euo pipefail

USERNAME="${SUDOSOC_USER:-sudosoc}"
REPO="https://github.com/sudosoc/SUDOSOC-ARCH-OS.git"

C_RESET=$'\033[0m'; C_BOLD=$'\033[1m'
C_GRAY=$'\033[38;2;138;138;138m'; C_BLOOD=$'\033[38;2;139;26;38m'
C_NAVY=$'\033[38;2;42;88;148m'; C_GREEN=$'\033[38;2;106;153;85m'
C_AMBER=$'\033[38;2;191;146;42m'; C_WHITE=$'\033[38;2;232;230;227m'

log()  { printf '%s::%s %s\n' "$C_NAVY" "$C_RESET" "$*"; }
ok()   { printf '%s ✔%s %s\n' "$C_GREEN" "$C_RESET" "$*"; }
warn() { printf '%s !%s %s\n' "$C_AMBER" "$C_RESET" "$*" >&2; }
die()  { printf '%s ✘%s %s\n' "$C_BLOOD" "$C_RESET" "$*" >&2; exit 1; }

printf '\n%s%sSUDOSOC ARCH OS — تجهيز أولي%s\n\n' "$C_WHITE" "$C_BOLD" "$C_RESET"

[[ $EUID -eq 0 ]] || die "شغّل السكربت ده كـ root."
[[ -f /etc/arch-release ]] || die "ده مش نظام Arch."

# ---------------------------------------------------------------- packages --
log "بحدّث قواعد الحزم وبنصّب الأساسيات…"
pacman -Sy --needed --noconfirm sudo git curl base-devel >/dev/null
ok "sudo و git جاهزين"

# ------------------------------------------------------------- guest tools --
# Without these a VM desktop is stuck at a tiny resolution and the host
# clipboard does not reach the guest.
VIRT="$(systemd-detect-virt 2>/dev/null || echo none)"
if [[ "$VIRT" != "none" ]]; then
    log "بيئة وهمية: $VIRT — بنصّب أدوات الضيف…"
    case "$VIRT" in
        vmware)
            pacman -S --needed --noconfirm open-vm-tools xf86-video-vmware >/dev/null
            systemctl enable --now vmtoolsd.service 2>/dev/null || true
            systemctl enable --now vmware-vmblock-fuse.service 2>/dev/null || true
            ok "open-vm-tools شغّال — الحافظة وتغيير المقاس هيشتغلوا"
            ;;
        oracle)
            pacman -S --needed --noconfirm virtualbox-guest-utils >/dev/null
            systemctl enable --now vboxservice.service 2>/dev/null || true
            ok "أدوات VirtualBox جاهزة"
            ;;
        kvm|qemu)
            pacman -S --needed --noconfirm spice-vdagent qemu-guest-agent >/dev/null
            systemctl enable --now spice-vdagentd.service 2>/dev/null || true
            ok "أدوات QEMU جاهزة"
            ;;
        *)  warn "بيئة وهمية غير معروفة — اتخطّينا أدوات الضيف." ;;
    esac
fi

# -------------------------------------------------------------------- user --
if id -u "$USERNAME" >/dev/null 2>&1; then
    ok "المستخدم $USERNAME موجود بالفعل"
else
    log "بعمل المستخدم $USERNAME…"
    useradd -m -G wheel -s /bin/bash "$USERNAME"
    ok "المستخدم $USERNAME اتعمل"
fi

# wheel must be able to use sudo, or install.sh stops at the first command.
if grep -qE '^\s*%wheel\s+ALL=\(ALL:ALL\)\s+ALL' /etc/sudoers; then
    ok "مجموعة wheel ليها sudo"
else
    cp /etc/sudoers /etc/sudoers.sudosoc.bak
    sed -i 's/^#\s*%wheel ALL=(ALL:ALL) ALL/%wheel ALL=(ALL:ALL) ALL/' /etc/sudoers
    if visudo -c >/dev/null 2>&1; then
        ok "wheel اتفعّلت في sudoers (نسخة احتياطية: /etc/sudoers.sudosoc.bak)"
    else
        mv /etc/sudoers.sudosoc.bak /etc/sudoers
        die "تعديل sudoers طلع غلط — رجّعت النسخة القديمة. فعّل wheel يدوياً بـ visudo."
    fi
fi

# -------------------------------------------------------------------- repo --
HOME_DIR="$(getent passwd "$USERNAME" | cut -d: -f6)"
PROJECT="$HOME_DIR/SUDOSOC-ARCH-OS"

if [[ -d "$PROJECT/.git" ]]; then
    log "المشروع موجود — بحدّثه…"
    sudo -u "$USERNAME" git -C "$PROJECT" pull --ff-only 2>/dev/null || warn "ماقدرتش أحدّث — كمّل بالنسخة الموجودة."
else
    log "بنزّل المشروع…"
    sudo -u "$USERNAME" git clone --depth 1 "$REPO" "$PROJECT" >/dev/null 2>&1 \
        || die "فشل تنزيل المشروع. اتأكد من الاتصال بالإنترنت."
fi
chmod +x "$PROJECT/install.sh"
ok "المشروع في $PROJECT"

# ------------------------------------------------------------------ finish --
cat <<EOF

${C_NAVY}${C_BOLD}──────────────────────────────────────────${C_RESET}
  ${C_WHITE}${C_BOLD}التجهيز خلص${C_RESET}
${C_NAVY}${C_BOLD}──────────────────────────────────────────${C_RESET}

  ${C_AMBER}فاضل حاجة واحدة منك:${C_RESET} حطّ كلمة سر للمستخدم.

      ${C_GRAY}passwd $USERNAME${C_RESET}

  وبعدين:

      ${C_GRAY}su - $USERNAME${C_RESET}
      ${C_GRAY}cd ~/SUDOSOC-ARCH-OS && ./install.sh${C_RESET}

EOF

if [[ "$VIRT" == "vmware" ]]; then
    printf '  %sملاحظة:%s الحافظة بين الويندوز والـ VM هتشتغل بعد إعادة التشغيل أو\n' "$C_AMBER" "$C_RESET"
    printf '  بعد ما تدخل جلسة رسومية. دلوقتي ممكن تحتاج تكتب الأوامر بإيدك.\n\n'
fi
