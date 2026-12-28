#!/usr/bin/env bash
#
# The theme engine, the boot splashes, and SUDOSOC Settings.
#
# This runs after branding because it replaces what branding set up with
# something the user can change afterwards: branding puts one look on the
# machine, this puts a chooser in their hands.

step_settings() {
    step "SUDOSOC Settings and themes"

    _settings_deps
    _settings_themes
    _settings_splash
    _settings_plasma
    _settings_tools
    _settings_app
    _settings_first_theme
    _settings_repair_decoration

    ok "Settings installed - open it from the menu or: sudosoc-settings"
}

_settings_deps() {
    log "GUI dependencies..."
    pac_install python-pyqt6 python-pyqt6-sip
}

_settings_themes() {
    log "Theme palettes..."
    run sudo install -d -m 755 /usr/share/sudosoc/themes
    local f count=0
    for f in "$SUDOSOC_ROOT"/themes/*.json; do
        [[ -f "$f" ]] || continue
        run sudo install -m 644 "$f" /usr/share/sudosoc/themes/
        count=$((count + 1))
    done
    ok "$count themes available."
}

_settings_splash() {
    log "Boot splash styles..."
    run sudo install -d -m 755 /usr/share/sudosoc/splash/styles
    local f
    for f in "$SUDOSOC_ROOT"/branding/splash/styles/*.script; do
        [[ -f "$f" ]] || continue
        run sudo install -m 644 "$f" /usr/share/sudosoc/splash/styles/
    done

    # Assets are per theme, so the whole tree goes across rather than a
    # flat copy - a splash drawn in another theme's accent is worse than
    # no splash at all.
    local d name
    for d in "$SUDOSOC_ROOT"/branding/splash/assets/*/; do
        [[ -d "$d" ]] || continue
        name="$(basename "$d")"
        run sudo install -d -m 755 "/usr/share/sudosoc/splash/assets/$name"
        run_sh "sudo install -m 644 '$d'*.png '/usr/share/sudosoc/splash/assets/$name/'"
    done
}

# The Plasma identity: style, window decoration, startup splash, icons and
# wallpaper packages. A colour scheme on its own leaves Breeze's shapes,
# Breeze's icons and Breeze's splash in place - which is most of what you
# actually see.
_settings_plasma() {
    log "Plasma identity..."
    run sudo install -d -m 755 /usr/lib/sudosoc
    run sudo install -m 755 "$SUDOSOC_ROOT/branding/plasma/gen-plasma.py" \
        /usr/lib/sudosoc/gen-plasma.py

    # Wallpapers have to live where the generator expects them before the
    # packages that point at them are built.
    run sudo install -d -m 755 /usr/share/sudosoc/wallpapers
    local wp
    for wp in "$SUDOSOC_ROOT"/branding/wallpapers/*.png; do
        [[ -f "$wp" ]] || continue
        run sudo install -m 644 "$wp" /usr/share/sudosoc/wallpapers/
    done

    # The drawn set is generated here rather than committed: twenty
    # 2560x1440 images is megabytes of binary in a repository to save
    # three seconds of drawing, and a drawing can be re-rendered at
    # whatever resolution the screen turns out to be.
    if [[ "${DRY_RUN:-0}" != "1" ]] && python3 -c "import cairocffi" 2>/dev/null; then
        log "Drawing wallpapers..."
        local tmp
        tmp="$(mktemp -d)"
        if python3 "$SUDOSOC_ROOT/branding/make-wallpapers.py" "$tmp" \
                2560 1440 >/dev/null 2>&1; then
            run_sh "sudo install -m 644 '$tmp'/*.png /usr/share/sudosoc/wallpapers/"
            ok "$(ls "$tmp" | wc -l) wallpapers drawn."
        else
            warn "Could not draw the wallpapers - the supplied ones are still there."
        fi
        rm -rf "$tmp"
    fi
}

_settings_tools() {
    log "Theme and splash commands..."
    run sudo install -m 755 "$SUDOSOC_ROOT/tools/sudosoc-theme" \
        /usr/local/bin/sudosoc-theme
    run sudo install -m 755 "$SUDOSOC_ROOT/tools/build-splash" \
        /usr/local/bin/build-splash
    run sudo install -m 755 "$SUDOSOC_ROOT/tools/doctor.sh" \
        /usr/local/bin/sudosoc-doctor
}

_settings_app() {
    log "Settings application..."
    run sudo install -d -m 755 /usr/lib/sudosoc
    run sudo install -m 644 "$SUDOSOC_ROOT/settings/sudosoc_settings.py" \
        /usr/lib/sudosoc/sudosoc_settings.py

    # Detached, for the same reason Arsenal is: a settings window that
    # holds a terminal open until you close it is not a system app.
    write_root_file /usr/local/bin/sudosoc-settings <<'EOF'
#!/usr/bin/env bash
APP=/usr/lib/sudosoc/sudosoc_settings.py
if [[ "${1:-}" == "--debug" ]]; then shift; exec python3 "$APP" "$@"; fi
log_dir="${XDG_STATE_HOME:-$HOME/.local/state}/sudosoc"; mkdir -p "$log_dir"
log="$log_dir/settings.log"
setsid python3 "$APP" "$@" >>"$log" 2>&1 </dev/null &
pid=$!; disown "$pid" 2>/dev/null || true
sleep 0.6
if ! kill -0 "$pid" 2>/dev/null; then
    echo "Settings exited at once. Last lines of $log:" >&2
    tail -n 15 "$log" >&2; exit 1
fi
EOF
    run sudo chmod 755 /usr/local/bin/sudosoc-settings

    write_root_file /usr/share/applications/sudosoc-settings.desktop <<'EOF'
[Desktop Entry]
Type=Application
Name=SUDOSOC Settings
Name[ar]=إعدادات SUDOSOC
Comment=Themes, security mode, Windows and Android layers, maintenance
Comment[ar]=الثيمات ووضع الأمان وطبقتي ويندوز وأندرويد والصيانة
Exec=sudosoc-settings
Icon=sudosoc
Terminal=false
Categories=Settings;System;
Keywords=sudosoc;theme;security;settings;
EOF
}

_settings_first_theme() {
    [[ "${DRY_RUN:-0}" == "1" ]] && return 0
    local theme="${SUDOSOC_THEME:-blood-moon}"
    log "Applying the $theme theme..."
    /usr/local/bin/sudosoc-theme apply "$theme" >/dev/null 2>&1 \
        || warn "Could not apply the theme - try: sudosoc-theme apply $theme"

    # Output is kept, not discarded. The previous version sent both
    # streams to /dev/null, so when the generator wrote the desktop
    # theme to a directory Plasma does not read, the stage reported
    # success and the panel silently stayed Breeze.
    local sysout
    if ! sysout="$(sudo /usr/local/bin/sudosoc-theme system "$theme" 2>&1)"; then
        warn "Could not update the system surfaces:"
        printf '%s\n' "$sysout" | sed 's/^/      /'
    fi

    # Verify rather than assume. A theme that is not on disk where
    # Plasma looks for it will never appear in the theme list, and the
    # desktop will look untouched with nothing in the log to say why.
    local missing=()
    [[ -d /usr/share/plasma/desktoptheme/sudosoc ]] \
        || missing+=("plasma/desktoptheme/sudosoc")
    [[ -d /usr/share/plasma/look-and-feel/com.sudosoc.arch ]] \
        || missing+=("plasma/look-and-feel/com.sudosoc.arch")
    [[ -d /usr/share/icons/SUDOSOC ]] || missing+=("icons/SUDOSOC")
    if (( ${#missing[@]} )); then
        warn "These did not reach /usr/share - the desktop will look unchanged:"
        local m
        for m in "${missing[@]}"; do warn "    $m"; done
    else
        ok "Plasma style, look-and-feel and icons are installed."
    fi
    return 0
}

# Undo a decoration this installer may have set in an earlier version.
# A machine that already has the broken Aurorae theme selected will not
# fix itself by installing a newer package; the setting has to be put
# back, and the user should not have to find that out from a window they
# cannot close.
_settings_repair_decoration() {
    [[ "${DRY_RUN:-0}" == "1" ]] && return 0
    have_cmd kwriteconfig6 || return 0
    local cur
    cur="$(kreadconfig6 --file kwinrc --group org.kde.kdecoration2 \
           --key theme 2>/dev/null || true)"
    if [[ "$cur" == *aurorae*SUDOSOC* || "$cur" == *SUDOSOC* ]]; then
        log "Putting the window decoration back to Breeze..."
        run kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 \
            --key library org.kde.breeze
        run kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 \
            --key theme Breeze
        run qdbus org.kde.KWin /KWin reconfigure || true
        ok "Window buttons restored."
    fi
    return 0
}
