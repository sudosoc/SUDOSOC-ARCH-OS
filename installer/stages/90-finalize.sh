#!/usr/bin/env bash
# Final checks and the closing summary. Nothing here installs anything; it
# reports what actually ended up on the system so the summary is true.

step_finalize() {
    step "Final checks"

    local -a good=() bad=() other=()
    local stage=""                     # whose work the next checks look at

    _check() {
        local label="$1"; shift
        if "$@" >/dev/null 2>&1; then good+=("$label")
        elif [[ -n "$stage" ]] && skipped "$stage"; then other+=("$label")
        else bad+=("$label"); fi
    }

    stage=hardware
    _check "spare kernel"         pkg_installed linux-lts
    _check "memory protection"    bash -c 'systemctl is-enabled systemd-oomd.service && pacman -Qq zram-generator && test -f /etc/systemd/zram-generator.conf'
    _check "book of changes"      test -d /var/lib/sudosoc/history/etc.git
    if [[ "${IS_VM:-0}" != "1" ]] && bash "$SUDOSOC_ROOT/bin/sudosoc-hardware" packages | grep -q '^nvidia-open-dkms'; then
        _check "NVIDIA driver built"  bash -c 'sudo dkms status | grep -qi "nvidia.*installed"'
    fi

    stage=everyday
    if [[ "${DESKTOP:-kde}" != "none" && "$(cat /var/lib/sudosoc/everyday 2>/dev/null)" != "later" ]]; then
        _check "a program for every job" bash -c '[[ -z "$(sudosoc-everyday packages)" ]]'
        _check "file types"              grep -q sudosoc-filetypes /etc/xdg/mimeapps.list
        _check "printing"                systemctl is-enabled cups.socket
    fi

    stage=windows
    _check "Wine"                                    have_cmd wine
    _check "winetricks"                              have_cmd winetricks
    _check "double-click .exe" test -x /usr/local/bin/sudosoc-run-exe

    stage=android
    if [[ "${ANDROID:-none}" != "none" && "${WSL_DETECTED:-0}" != "1" ]]; then
        _check "Waydroid"                                      have_cmd waydroid
        _check "sudosoc-android command" test -x /usr/local/bin/sudosoc-android
        _check "Android image"             test -f /var/lib/waydroid/waydroid.cfg
    fi

    stage=security
    _check "Arsenal"                           test -x /usr/local/bin/sudosoc-arsenal

    if ! skipped hardening; then
        _check "firewalld"                     systemctl is-enabled firewalld.service
        _check "auditd"                        systemctl is-enabled auditd.service
        _check "AppArmor package"              have_cmd aa-status
        _check "sudosoc-mode command" test -x /usr/local/bin/sudosoc-mode
        _check "mode applied at boot"          systemctl is-enabled sudosoc-mode.service
        # Passes once the boot loader carries it, whether or not this
        # kernel was booted with it yet - the reboot is in the summary.
        _check "AppArmor on the kernel line" bash -c \
            'grep -q apparmor /proc/cmdline ||
             grep -rqs apparmor /etc/default/grub /boot/loader/entries \
                                /efi/loader/entries /etc/kernel/cmdline'
    fi

    stage=base
    _check "AUR helper"      have_cmd "${AUR_HELPER:-yay}"
    stage=security
    _check "nmap"                              have_cmd nmap
    _check "Wireshark"                         have_cmd wireshark

    stage=base
    if [[ "${IS_VM:-0}" == "1" && "${VIRT_TYPE:-}" == "vmware" ]]; then
        _check "VMware guest tools" systemctl is-enabled vmtoolsd.service
    fi

    stage=""
    if ! skipped settings; then
        _check "sudosoc-settings"  test -x /usr/local/bin/sudosoc-settings
        _check "sudosoc command"   test -x /usr/local/bin/sudosoc
        if pkg_installed systemsettings; then _check "Plasma panels inside Settings" test -f /usr/lib/sudosoc/libsudosoc-kcm.so; fi
        _check "sudosoc-theme"     test -x /usr/local/bin/sudosoc-theme
        _check "themes installed"  bash -c \
            'ls /usr/share/sudosoc/themes/*.json >/dev/null 2>&1'
        if pkg_installed plasma-workspace; then
            _check "panels and popups" test -f /usr/share/plasma/desktoptheme/sudosoc/widgets/panel-background.svg
            _check "window frames"     test -f /usr/share/aurorae/themes/SUDOSOC/decoration.svg
            _check "menus and buttons" test -f /usr/share/Kvantum/SUDOSOC/SUDOSOC.svg
            _check "icons"             test -f /usr/share/icons/SUDOSOC/index.theme
            _check "lock and power screens" test -f /usr/share/plasma/shells/com.sudosoc.desktop/contents/lockscreen/LockScreen.qml
        fi
        have_cmd sddm && _check "login screen" test -f /etc/sddm.conf.d/10-sudosoc.conf
        have_cmd plymouth-set-default-theme && _check "boot splash" test -f /usr/share/plymouth/themes/sudosoc/sudosoc.script
        [[ -d /boot/grub ]] && _check "boot menu" sudo test -f /boot/grub/themes/sudosoc/theme.txt
    fi

    if ! skipped cursors; then
        _check "cursor theme" test -f /usr/share/icons/SUDOSOC-Blade/cursors/left_ptr
    fi

    if ! skipped recovery; then
        _check "snapshots and safe updates" bash -c 'test -x /usr/local/bin/sudosoc-snapshot && test -x /usr/local/bin/sudosoc-update && command -v checkupdates'
    fi

    stage=desktop
    [[ "${DESKTOP:-none}" != "none" ]] && _check "display manager" \
        systemctl is-enabled display-manager.service

    echo
    local item
    for item in "${good[@]}"; do
        printf '  %s[ok]%s %s\n' "$C_GREEN" "$C_RESET" "$item"
    done
    if (( ${#other[@]} )); then
        local names; printf -v names '%s, ' "${other[@]}"
        printf '  %s[  ] not here, and not part of this run: %s%s\n' "$C_LIGHTGRAY" "${names%, }" "$C_RESET"
    fi
    for item in "${bad[@]}"; do
        printf '  %s[--]%s %s\n' "$C_BLOOD" "$C_RESET" "$item"
    done

    echo
    if (( ${#bad[@]} )); then
        warn "${#bad[@]} checks did not pass. Scroll up for the reason on each."
    else
        ok "All checks passed"
    fi

    # sudosoc update says how it ended itself.
    [[ "${SUDOSOC_UPDATING:-0}" == "1" ]] || _finalize_summary
}

_finalize_summary() {
    printf '\n%s%s%s\n' "$C_NAVY$C_BOLD" "----------------------------------------------" "$C_RESET"
    printf '  %s%s%s\n' "$C_OFFWHITE$C_BOLD" \
        "SUDOSOC ARCH OS - install finished" "$C_RESET"
    printf '%s%s%s\n\n' "$C_NAVY$C_BOLD" "----------------------------------------------" "$C_RESET"

    cat <<EOF
  ${C_OFFWHITE}Choices:${C_RESET}
desktop       ${DESKTOP:-none}
android       ${ANDROID:-none}
tools         core set + Arsenal

  ${C_OFFWHITE}New commands:${C_RESET}
${C_LIGHTGRAY}sudosoc${C_RESET}                how things stand, and every command below
${C_LIGHTGRAY}sudosoc settings${C_RESET}       look, protection, updates, system health
${C_LIGHTGRAY}sudosoc monitor${C_RESET}        everything the machine is doing
${C_LIGHTGRAY}sudosoc arsenal${C_RESET}        security tool manager
${C_LIGHTGRAY}sudosoc mode${C_RESET}           switch between lab and locked
${C_LIGHTGRAY}sudosoc theme${C_RESET}          change the look from a terminal
${C_LIGHTGRAY}sudosoc run <file>${C_RESET}     run a Windows program
${C_LIGHTGRAY}sudosoc android${C_RESET}        control the Android layer
${C_LIGHTGRAY}sudosoc update${C_RESET}         update everything, SUDOSOC too, and check it
${C_LIGHTGRAY}sudosoc snapshot${C_RESET}       a way back
${C_LIGHTGRAY}sudosoc upgrade <part>${C_RESET} one part of the installer again

  ${C_OFFWHITE}How to run things:${C_RESET}
Windows program   double-click the .exe
Android app       double-click the .apk, or use Play Store
Security tool     open Arsenal

  ${C_AMBER}Important:${C_RESET}
${C_LIGHTGRAY}-${C_RESET} Reboot now, so that everything new is in use.
EOF
    if [[ "${ANDROID:-none}" != "none" ]]; then
        printf '%s-%s After the reboot:  sudosoc android start\n' "$C_LIGHTGRAY" "$C_RESET"
    fi
    echo

    if [[ "${ANDROID:-}" == "gapps" ]]; then
        printf '    %s-%s %s\n\n' "$C_LIGHTGRAY" "$C_RESET" \
            "And register the device with Google:  sudosoc-android register"
    fi
}
