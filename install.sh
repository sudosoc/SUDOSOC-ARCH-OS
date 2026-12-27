#!/usr/bin/env bash
#
# SUDOSOC ARCH OS — installer
#
# Turns a clean Arch Linux system into one that runs Linux, Windows and
# Android software side by side, with a security toolkit on top.
#
# Run as a normal user with sudo rights:
#     ./install.sh
#
set -euo pipefail

SUDOSOC_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export SUDOSOC_ROOT
SUDOSOC_VERSION="0.1.0"

# shellcheck source=lib/common.sh
source "$SUDOSOC_ROOT/lib/common.sh"
for module in 00-preflight 10-base 20-desktop 30-windows 40-android 50-security 60-branding 70-finalize; do
    # shellcheck disable=SC1090
    source "$SUDOSOC_ROOT/lib/${module}.sh"
done

DESKTOP=""
ANDROID=""
ASSUME_YES=0
DRY_RUN=0
SKIP=""
export DESKTOP ANDROID ASSUME_YES DRY_RUN

usage() {
    cat <<EOF
SUDOSOC ARCH OS installer v$SUDOSOC_VERSION

  ./install.sh [options]

Options:
  --desktop=kde|gnome|hyprland|none   اختار الواجهة من غير سؤال
  --android=gapps|vanilla|none        اختار نسخة أندرويد من غير سؤال
  --skip=a,b,c                        اتخطّى مراحل: desktop windows android
                                      security branding
  --yes                               وافق على كل سؤال (الافتراضي في كل اختيار)
  --dry-run                           اعرض كل الأوامر من غير ما تنفّذ حاجة
  --help                              اعرض الرسالة دي

مثال:
  ./install.sh --desktop=kde --android=gapps --yes
  ./install.sh --dry-run
EOF
}

for arg in "$@"; do
    case "$arg" in
        --desktop=*) DESKTOP="${arg#*=}" ;;
        --android=*) ANDROID="${arg#*=}" ;;
        --skip=*)    SKIP="${arg#*=}" ;;
        --yes|-y)    ASSUME_YES=1 ;;
        --dry-run)   DRY_RUN=1 ;;
        --help|-h)   usage; exit 0 ;;
        *)           echo "خيار غير معروف: $arg" >&2; usage; exit 2 ;;
    esac
done

skipped() { [[ ",$SKIP," == *",$1,"* ]]; }

main() {
    banner
    printf '  %sالإصدار%s %s\n' "$C_LIGHTGRAY" "$C_RESET" "$SUDOSOC_VERSION"
    [[ "$DRY_RUN" == "1" ]] && warn "وضع التجربة — مفيش حاجة هتتغيّر فعلياً."

    step_preflight

    # Ask everything up front, then run without stopping again.
    if ! skipped desktop && [[ -z "$DESKTOP" ]]; then
        ask_choice DESKTOP "اختار الواجهة:" \
            "kde:KDE Plasma — الافتراضية، أعمق تخصيص" \
            "gnome:GNOME — أبسط وأنضف" \
            "hyprland:Hyprland — خفيف ومميز، تظبيط أطول" \
            "none:من غير واجهة"
    fi

    if ! skipped android && [[ -z "$ANDROID" ]]; then
        : # 40-android.sh asks, with the pros and cons of each image
    fi

    cat <<EOF

${C_OFFWHITE}${C_BOLD}هيتعمل إيه:${C_RESET}
  ${C_LIGHTGRAY}·${C_RESET} تحديث النظام، multilib، ومساعد AUR
  $(skipped desktop  && echo "${C_LIGHTGRAY}·${C_RESET} (اتخطّت) الواجهة" || echo "${C_LIGHTGRAY}·${C_RESET} الواجهة: ${DESKTOP:-هتختارها}")
  $(skipped windows  && echo "${C_LIGHTGRAY}·${C_RESET} (اتخطّت) طبقة ويندوز" || echo "${C_LIGHTGRAY}·${C_RESET} طبقة ويندوز: Wine + Bottles + Proton-GE")
  $(skipped android  && echo "${C_LIGHTGRAY}·${C_RESET} (اتخطّت) طبقة أندرويد" || echo "${C_LIGHTGRAY}·${C_RESET} طبقة أندرويد: Waydroid (${ANDROID:-هتختارها})")
  $(skipped security && echo "${C_LIGHTGRAY}·${C_RESET} (اتخطّت) أدوات الأمن" || echo "${C_LIGHTGRAY}·${C_RESET} أدوات الأمن + واجهة Arsenal")
  $(skipped branding && echo "${C_LIGHTGRAY}·${C_RESET} (اتخطّت) الهوية" || echo "${C_LIGHTGRAY}·${C_RESET} هوية SUDOSOC")

${C_AMBER}ده هيحمّل عدة جيجابايت وممكن ياخد من ٣٠ لـ ٩٠ دقيقة.${C_RESET}

EOF

    if [[ "$DRY_RUN" != "1" ]]; then
        ask_yn "أبدأ؟" y || die "اتوقف بناءً على طلبك."
    fi

    local started
    started="$(date +%s)"

    step_base
    skipped desktop  || step_desktop
    skipped windows  || step_windows
    skipped android  || step_android
    skipped security || step_security
    skipped branding || step_branding
    step_finalize

    local mins=$(( ($(date +%s) - started) / 60 ))
    ok "خلص في ${mins} دقيقة."
}

main "$@"
