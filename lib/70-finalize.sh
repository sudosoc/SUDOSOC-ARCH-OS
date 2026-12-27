#!/usr/bin/env bash
# Final checks and the closing summary. Nothing here installs anything; it
# reports what actually ended up on the system so the summary is true.

step_finalize() {
    step "الفحص النهائي"

    local -a good=() bad=()

    _check() {
        local label="$1"; shift
        if "$@" >/dev/null 2>&1; then good+=("$label"); else bad+=("$label"); fi
    }

    _check "Wine"              have_cmd wine
    _check "winetricks"        have_cmd winetricks
    _check "تشغيل exe بدبل كليك" test -x /usr/local/bin/sudosoc-run-exe

    if [[ "${ANDROID:-none}" != "none" && "${WSL_DETECTED:-0}" != "1" ]]; then
        _check "Waydroid"          have_cmd waydroid
        _check "أمر sudosoc-android" test -x /usr/local/bin/sudosoc-android
        _check "صورة أندرويد"       test -f /var/lib/waydroid/waydroid.cfg
    fi

    _check "Arsenal"           test -x /usr/local/bin/sudosoc-arsenal
    _check "مساعد AUR"         have_cmd "${AUR_HELPER:-yay}"
    _check "nmap"              have_cmd nmap
    _check "Wireshark"         have_cmd wireshark

    [[ "${DESKTOP:-none}" != "none" ]] && _check "مدير الدخول" \
        bash -c 'systemctl is-enabled sddm.service || systemctl is-enabled gdm.service'

    echo
    local item
    for item in "${good[@]}"; do
        printf '  %s✔%s %s\n' "$C_GREEN" "$C_RESET" "$item"
    done
    for item in "${bad[@]}"; do
        printf '  %s✘%s %s\n' "$C_BLOOD" "$C_RESET" "$item"
    done

    echo
    if (( ${#bad[@]} )); then
        warn "${#bad[@]} حاجة مااتظبطتش. شوف السجل فوق لتفاصيل كل واحدة."
    else
        ok "كل الفحوصات عدّت"
    fi

    _finalize_summary
}

_finalize_summary() {
    cat <<EOF

${C_NAVY}${C_BOLD}──────────────────────────────────────────────${C_RESET}
  ${C_OFFWHITE}${C_BOLD}SUDOSOC ARCH OS — خلص التثبيت${C_RESET}
${C_NAVY}${C_BOLD}──────────────────────────────────────────────${C_RESET}

  ${C_OFFWHITE}الاختيارات:${C_RESET}
    الواجهة       ${DESKTOP:-—}
    أندرويد       ${ANDROID:-—}
    الأدوات       أساسية + Arsenal

  ${C_OFFWHITE}الأوامر اللي بقت عندك:${C_RESET}
    ${C_LIGHTGRAY}sudosoc-arsenal${C_RESET}        واجهة أدوات الأمن
    ${C_LIGHTGRAY}sudosoc-android${C_RESET}        تحكّم في طبقة أندرويد
    ${C_LIGHTGRAY}sudosoc-run-exe <file>${C_RESET} شغّل برنامج ويندوز

  ${C_OFFWHITE}إزاي تشغّل حاجة:${C_RESET}
    برنامج ويندوز   دبل كليك على الـ .exe
    تطبيق أندرويد   دبل كليك على الـ .apk، أو من Play Store
    أداة أمن        افتح Arsenal

  ${C_AMBER}مهم:${C_RESET}
    ${C_LIGHTGRAY}·${C_RESET} اعمل restart للجهاز دلوقتي — binder ومجموعات المستخدم
      محتاجين إعادة تشغيل.
    ${C_LIGHTGRAY}·${C_RESET} بعد الريستارت:  sudosoc-android start

EOF

    if [[ "${ANDROID:-}" == "gapps" ]]; then
        printf '    %s·%s وسجّل الجهاز عند جوجل:  sudosoc-android register\n\n' \
            "$C_LIGHTGRAY" "$C_RESET"
    fi
}
