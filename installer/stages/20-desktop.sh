#!/usr/bin/env bash
# Desktop environment. KDE Plasma is the default; GNOME and Hyprland are
# offered because the three behave very differently and the choice is
# genuinely the user's.

step_desktop() {
    step "Desktop environment"

    if [[ -z "${DESKTOP:-}" ]]; then
        cat <<'EN'

  How the three differ:

  KDE Plasma  Deepest theming, so the SUDOSOC look applies fully.
          Navigation close to Windows. Heavier on RAM (~800MB).

  GNOME       Simpler and cleaner; Waydroid integration is well tested here.
          Less customisable without extensions.

  Hyprland    Tiling compositor, very light and distinctive.
          Needs more setup time and is jarring coming from Windows.

EN
        ask_choice DESKTOP "Choose a desktop:" \
            "kde:KDE Plasma" \
            "gnome:GNOME" \
            "hyprland:Hyprland" \
            "none:No desktop (command line only)"
    fi

    case "$DESKTOP" in
        kde)      _desktop_kde ;;
        gnome)    _desktop_gnome ;;
        hyprland) _desktop_hyprland ;;
        none)     log "Skipping the desktop."; return 0 ;;
        *)        die "Unknown desktop: $DESKTOP" ;;
    esac

    # A polkit agent is what lets Arsenal and Waydroid ask for a password
    # with a proper dialog instead of needing a terminal.
    case "$DESKTOP" in
        kde)      pac_install polkit-kde-agent ;;
        gnome)    pac_install polkit-gnome ;;
        hyprland) pac_install polkit-kde-agent ;;
    esac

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

_desktop_gnome() {
    log "GNOME..."
    pac_install gnome gnome-tweaks nautilus gnome-terminal gdm
    enable_service gdm.service
    ok "GNOME installed"
}

_desktop_hyprland() {
    log "Hyprland..."
    pac_install hyprland waybar wofi kitty dolphin thunar \
                xdg-desktop-portal-hyprland qt5-wayland qt6-wayland \
                grim slurp swaybg mako sddm
    enable_service sddm.service
    warn "Hyprland needs manual keybind and monitor setup in ~/.config/hypr/."
    ok "Hyprland installed"
}
