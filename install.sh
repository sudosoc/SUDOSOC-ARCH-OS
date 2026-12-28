#!/usr/bin/env bash
#
# SUDOSOC ARCH OS - installer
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
SUDOSOC_VERSION="0.2.0"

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
ONLY=""
export DESKTOP ANDROID ASSUME_YES DRY_RUN

usage() {
    cat <<EOF
SUDOSOC ARCH OS installer v$SUDOSOC_VERSION

  ./install.sh [options]

Options:
  --desktop=kde|gnome|hyprland|none   pick the desktop without being asked
  --android=gapps|vanilla|none        pick the Android image without being asked
  --skip=a,b,c                        skip stages: base desktop windows
                                      android security branding
  --only=a,b,c                        run ONLY these stages (plus preflight),
                                      e.g. --only=security to redo one part
  --lang=en|ar                        force the output language
                                      (defaults to English on a bare TTY,
                                      which cannot render Arabic)
  --yes                               accept the default for every prompt
  --dry-run                           print every command, change nothing
  --help                              show this

Examples:
  ./install.sh --desktop=kde --android=gapps --yes
  ./install.sh --dry-run
EOF
}

for arg in "$@"; do
    case "$arg" in
        --desktop=*) DESKTOP="${arg#*=}" ;;
        --android=*) ANDROID="${arg#*=}" ;;
        --skip=*)    SKIP="${arg#*=}" ;;
        --only=*)    ONLY="${arg#*=}" ;;
        --lang=*)    SUDOSOC_LANG="${arg#*=}"; export SUDOSOC_LANG ;;
        --yes|-y)    ASSUME_YES=1 ;;
        --dry-run)   DRY_RUN=1 ;;
        --help|-h)   usage; exit 0 ;;
        *)           echo "Unknown option: $arg" >&2; usage; exit 2 ;;
    esac
done

case "$SUDOSOC_LANG" in ar|en) ;; *) SUDOSOC_LANG=en ;; esac

# --only wins over --skip: naming the stages you want is clearer than
# listing every one you do not.
skipped() {
    if [[ -n "$ONLY" ]]; then
        [[ ",$ONLY," == *",$1,"* ]] && return 1 || return 0
    fi
    [[ ",$SKIP," == *",$1,"* ]]
}

_plan_line() {
    # _plan_line <stage> <english> <arabic>
    if skipped "$1"; then
        printf '  %s-%s (%s) %s\n' "$C_LIGHTGRAY" "$C_RESET" "$(t skipped 'اتخطّت')" "$(t "$2" "$3")"
    else
        printf '  %s-%s %s\n' "$C_LIGHTGRAY" "$C_RESET" "$(t "$2" "$3")"
    fi
}

main() {
    banner
    printf '  %s%s%s %s\n' "$C_LIGHTGRAY" "$(t version الإصدار)" "$C_RESET" "$SUDOSOC_VERSION"
    [[ "$DRY_RUN" == "1" ]] && warn "$(t 'Dry run - nothing will actually change.' \
                                        'وضع التجربة — مفيش حاجة هتتغيّر فعلياً.')"

    step_preflight

    # Ask everything up front, then run without stopping again.
    if ! skipped desktop && [[ -z "$DESKTOP" ]]; then
        ask_choice DESKTOP "$(t 'Choose a desktop:' 'اختار الواجهة:')" \
            "kde:$(t 'KDE Plasma - default, deepest theming' 'KDE Plasma — الافتراضية، أعمق تخصيص')" \
            "gnome:$(t 'GNOME - simpler and cleaner' 'GNOME — أبسط وأنضف')" \
            "hyprland:$(t 'Hyprland - light and distinctive, more setup' 'Hyprland — خفيف ومميز، تظبيط أطول')" \
            "none:$(t 'No desktop' 'من غير واجهة')"
    fi

    skipped android || ask_android

    printf '\n%s%s%s\n' "$C_OFFWHITE$C_BOLD" "$(t 'What will happen:' 'هيتعمل إيه:')" "$C_RESET"
    _plan_line base "System update, multilib, AUR helper" "تحديث النظام، multilib، ومساعد AUR"
    _plan_line desktop  "Desktop: ${DESKTOP:--}" "الواجهة: ${DESKTOP:--}"
    _plan_line windows  "Windows layer: Wine + Bottles + Proton-GE" "طبقة ويندوز: Wine + Bottles + Proton-GE"
    _plan_line android  "Android layer: Waydroid (${ANDROID:-none})" "طبقة أندرويد: Waydroid (${ANDROID:-none})"
    _plan_line security "Security tools + the Arsenal manager" "أدوات الأمن + واجهة Arsenal"
    _plan_line branding "SUDOSOC branding" "هوية SUDOSOC"

    printf '\n%s%s%s\n\n' "$C_AMBER" \
        "$(t 'This downloads several gigabytes and takes 30-90 minutes.' \
             'ده هيحمّل عدة جيجابايت وممكن ياخد من ٣٠ لـ ٩٠ دقيقة.')" "$C_RESET"

    if [[ "$DRY_RUN" != "1" ]]; then
        ask_yn "$(t 'Start?' 'أبدأ؟')" y || die "$(t 'Stopped at your request.' 'اتوقف بناءً على طلبك.')"
    fi

    local started
    started="$(date +%s)"

    if skipped base; then
        for _h in yay paru; do
            have_cmd "$_h" && { AUR_HELPER="$_h"; export AUR_HELPER; break; }
        done
    else
        step_base
    fi
    skipped desktop  || step_desktop
    skipped windows  || step_windows
    skipped android  || step_android
    skipped security || step_security
    skipped branding || step_branding
    step_finalize

    local mins=$(( ($(date +%s) - started) / 60 ))
    ok "$(t "Finished in ${mins} minutes." "خلص في ${mins} دقيقة.")"
}

main "$@"
