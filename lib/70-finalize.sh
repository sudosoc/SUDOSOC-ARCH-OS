#!/usr/bin/env bash
# Final checks and the closing summary. Nothing here installs anything; it
# reports what actually ended up on the system so the summary is true.

step_finalize() {
    step "$(t 'Final checks' 'الفحص النهائي')"

    local -a good=() bad=()

    _check() {
        local label="$1"; shift
        if "$@" >/dev/null 2>&1; then good+=("$label"); else bad+=("$label"); fi
    }

    _check "Wine"                                    have_cmd wine
    _check "winetricks"                              have_cmd winetricks
    _check "$(t 'double-click .exe' 'تشغيل exe بدبل كليك')" test -x /usr/local/bin/sudosoc-run-exe

    if [[ "${ANDROID:-none}" != "none" && "${WSL_DETECTED:-0}" != "1" ]]; then
        _check "Waydroid"                                      have_cmd waydroid
        _check "$(t 'sudosoc-android command' 'أمر sudosoc-android')" test -x /usr/local/bin/sudosoc-android
        _check "$(t 'Android image' 'صورة أندرويد')"             test -f /var/lib/waydroid/waydroid.cfg
    fi

    _check "Arsenal"                           test -x /usr/local/bin/sudosoc-arsenal
    _check "$(t 'AUR helper' 'مساعد AUR')"      have_cmd "${AUR_HELPER:-yay}"
    _check "nmap"                              have_cmd nmap
    _check "Wireshark"                         have_cmd wireshark

    if [[ "${IS_VM:-0}" == "1" && "${VIRT_TYPE:-}" == "vmware" ]]; then
        _check "$(t 'VMware guest tools' 'أدوات ضيف VMware')" systemctl is-enabled vmtoolsd.service
    fi

    [[ "${DESKTOP:-none}" != "none" ]] && _check "$(t 'display manager' 'مدير الدخول')" \
        bash -c 'systemctl is-enabled sddm.service || systemctl is-enabled gdm.service'

    echo
    local item
    for item in "${good[@]}"; do
        printf '  %s[ok]%s %s\n' "$C_GREEN" "$C_RESET" "$item"
    done
    for item in "${bad[@]}"; do
        printf '  %s[--]%s %s\n' "$C_BLOOD" "$C_RESET" "$item"
    done

    echo
    if (( ${#bad[@]} )); then
        warn "$(t "${#bad[@]} checks did not pass. Scroll up for the reason on each." \
                 "${#bad[@]} حاجة مااتظبطتش. شوف السجل فوق لتفاصيل كل واحدة.")"
    else
        ok "$(t 'All checks passed' 'كل الفحوصات عدّت')"
    fi

    _finalize_summary
}

_finalize_summary() {
    printf '\n%s%s%s\n' "$C_NAVY$C_BOLD" "----------------------------------------------" "$C_RESET"
    printf '  %s%s%s\n' "$C_OFFWHITE$C_BOLD" \
        "$(t 'SUDOSOC ARCH OS - install finished' 'SUDOSOC ARCH OS — خلص التثبيت')" "$C_RESET"
    printf '%s%s%s\n\n' "$C_NAVY$C_BOLD" "----------------------------------------------" "$C_RESET"

    if is_ar; then
        cat <<EOF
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
    else
        cat <<EOF
  ${C_OFFWHITE}Choices:${C_RESET}
    desktop       ${DESKTOP:-none}
    android       ${ANDROID:-none}
    tools         core set + Arsenal

  ${C_OFFWHITE}New commands:${C_RESET}
    ${C_LIGHTGRAY}sudosoc-arsenal${C_RESET}        security tool manager
    ${C_LIGHTGRAY}sudosoc-android${C_RESET}        control the Android layer
    ${C_LIGHTGRAY}sudosoc-run-exe <file>${C_RESET} run a Windows program

  ${C_OFFWHITE}How to run things:${C_RESET}
    Windows program   double-click the .exe
    Android app       double-click the .apk, or use Play Store
    Security tool     open Arsenal

  ${C_AMBER}Important:${C_RESET}
    ${C_LIGHTGRAY}-${C_RESET} Reboot now - binder and the new group memberships
      both need it.
    ${C_LIGHTGRAY}-${C_RESET} After the reboot:  sudosoc-android start

EOF
    fi

    if [[ "${ANDROID:-}" == "gapps" ]]; then
        printf '    %s-%s %s\n\n' "$C_LIGHTGRAY" "$C_RESET" \
            "$(t 'And register the device with Google:  sudosoc-android register' \
                 'وسجّل الجهاز عند جوجل:  sudosoc-android register')"
    fi
}
