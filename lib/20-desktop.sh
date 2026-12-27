#!/usr/bin/env bash
# Desktop environment. KDE Plasma is the default; GNOME and Hyprland are
# offered because the three behave very differently and the choice is
# genuinely the user's.

step_desktop() {
    step "واجهة المستخدم"

    if [[ -z "${DESKTOP:-}" ]]; then
        cat <<'INFO'

  الفرق بين التلاتة:

  KDE Plasma  أعمق واحدة في التخصيص، فشكل SUDOSOC بيتطبّق عليها بالكامل.
              التنقّل فيها قريب من ويندوز. أتقل شوية في الرام (~800MB).

  GNOME       أبسط وأنضف، وتكامل Waydroid متجرّب عليها كتير.
              تخصيص أقل من غير إضافات.

  Hyprland    tiling compositor، خفيف جداً وشكله مميز.
              محتاج وقت تظبيط أطول ومش مريح لو إنت جاي من ويندوز.

INFO
        ask_choice DESKTOP "اختار الواجهة:" \
            "kde:KDE Plasma" \
            "gnome:GNOME" \
            "hyprland:Hyprland" \
            "none:من غير واجهة (سطر أوامر بس)"
    fi

    case "$DESKTOP" in
        kde)      _desktop_kde ;;
        gnome)    _desktop_gnome ;;
        hyprland) _desktop_hyprland ;;
        none)     log "اتخطّينا تثبيت الواجهة."; return 0 ;;
        *)        die "اختيار واجهة غير معروف: $DESKTOP" ;;
    esac

    # A polkit agent is what lets Arsenal and Waydroid ask for a password
    # with a proper dialog instead of needing a terminal.
    case "$DESKTOP" in
        kde)      pac_install polkit-kde-agent ;;
        gnome)    pac_install polkit-gnome ;;
        hyprland) pac_install polkit-kde-agent ;;
    esac

    pac_install xdg-desktop-portal xdg-user-dirs
    run xdg-user-dirs-update || true
}

_desktop_kde() {
    log "KDE Plasma…"
    pac_install plasma-meta kde-system-meta konsole dolphin kate ark \
                spectacle okular gwenview sddm
    enable_service sddm.service
    ok "KDE Plasma جاهزة"
}

_desktop_gnome() {
    log "GNOME…"
    pac_install gnome gnome-tweaks nautilus gnome-terminal gdm
    enable_service gdm.service
    ok "GNOME جاهزة"
}

_desktop_hyprland() {
    log "Hyprland…"
    pac_install hyprland waybar wofi kitty dolphin thunar \
                xdg-desktop-portal-hyprland qt5-wayland qt6-wayland \
                grim slurp swaybg mako sddm
    enable_service sddm.service
    warn "Hyprland محتاج تظبيط يدوي للـ keybinds والـ monitors في ~/.config/hypr/."
    ok "Hyprland جاهزة"
}
