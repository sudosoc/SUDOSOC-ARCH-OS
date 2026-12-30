#!/usr/bin/env bash
# The desktop. SUDOSOC OS is built on KDE Plasma and on nothing else: the menu,
# the bar, the dock and Settings are all part of it. --desktop=none leaves the
# desktop out, for a machine that is only used from the command line.

desktop_name() {
    case "$DESKTOP" in
        kde) echo "KDE Plasma" ;;
        *)   echo "none" ;;
    esac
}

# Called before anything is installed. Without the option it is Plasma; a run
# that leaves this stage out goes by what the machine already has.
settle_desktop() {
    if [[ -z "$DESKTOP" ]]; then
        DESKTOP=kde
        if skipped desktop && ! pkg_installed plasma-workspace; then DESKTOP=none; fi
    fi
    case "$DESKTOP" in
        kde|none) ;;
        gnome|hyprland) die "SUDOSOC OS is built on KDE Plasma and does not install $DESKTOP. Leave --desktop out, or use --desktop=none." ;;
        *) die "Unknown desktop: $DESKTOP (kde or none)" ;;
    esac
}

step_desktop() {
    step "Desktop environment"
    [[ "$DESKTOP" == "none" ]] && { log "Skipping the desktop."; return 0; }

    _desktop_kde
    # What lets Arsenal and Waydroid ask for a password with a proper dialog
    # instead of needing a terminal.
    pac_install polkit-kde-agent

    pac_install xdg-desktop-portal xdg-user-dirs
    _desktop_browser
    run xdg-user-dirs-update || true
}

_desktop_browser() {
    case "${BROWSER:-none}" in
        firefox|chromium) pac_install "$BROWSER" ;;
        none) return 0 ;;
        *) warn "Unknown browser: $BROWSER"; return 0 ;;
    esac
    [[ "${DRY_RUN:-0}" == "1" ]] || xdg-settings set default-web-browser "$BROWSER.desktop" 2>/dev/null || true
}

_desktop_kde() {
    log "KDE Plasma..."
    pac_install plasma-meta kde-system-meta konsole dolphin kate ark \
                spectacle okular gwenview sddm
    enable_service sddm.service
    ok "KDE Plasma installed"
}
