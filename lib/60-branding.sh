#!/usr/bin/env bash
# Branding: system identity, wallpapers and the terminal look.
# Everything here is cosmetic - nothing in this file can break a boot.

step_branding() {
    step "Branding"

    _branding_os_release
    _branding_assets
    _branding_fastfetch
    _branding_kde_colors
    _branding_sddm
    _branding_plymouth
    _branding_skel

    ok "Branding applied"
}

_branding_os_release() {
    log "System identity..."

    # /usr/lib/os-release belongs to the arch package and gets overwritten on
    # update. /etc/os-release takes priority and survives, so write there.
    write_root_file /etc/os-release <<'EOF'
NAME="SUDOSOC OS"
PRETTY_NAME="SUDOSOC ARCH OS"
ID=sudosoc
ID_LIKE=arch
BUILD_ID=rolling
ANSI_COLOR="38;2;139;26;38"
HOME_URL="https://sudosoc.com"
LOGO=sudosoc
EOF

    write_root_file /etc/issue <<'EOF'

  SUDOSOC ARCH OS  \r \m
  \n  ·  \l

EOF
}

_branding_assets() {
    log "Logo and wallpapers..."
    local src="$SUDOSOC_ROOT/branding"
    [[ -d "$src" ]] || { warn "No branding directory - skipped."; return 0; }

    run sudo install -d -m 755 /usr/share/sudosoc/wallpapers
    run sudo install -d -m 755 /usr/share/icons/hicolor/scalable/apps

    if [[ -f "$SUDOSOC_ROOT/arsenal/logo.svg" ]]; then
        run sudo install -m 644 "$SUDOSOC_ROOT/arsenal/logo.svg" \
            /usr/share/icons/hicolor/scalable/apps/sudosoc.svg
    fi

    local wp
    shopt -s nullglob
    for wp in "$src"/wallpapers/*.png "$src"/wallpapers/*.svg; do
        run sudo install -m 644 "$wp" /usr/share/sudosoc/wallpapers/
    done
    shopt -u nullglob

    # Set the first wallpaper on the current desktop, best effort.
    # pipefail is on, and find fails when the directory is not there yet
    # (dry runs, or an install that skipped the copy) - that is not an error.
    local first
    first="$(find /usr/share/sudosoc/wallpapers -maxdepth 1 -name '*.png' 2>/dev/null | sort | head -1 || true)"
    if [[ -n "$first" && "${DRY_RUN:-0}" != "1" ]]; then
        case "${DESKTOP:-}" in
            gnome)
                gsettings set org.gnome.desktop.background picture-uri "file://$first" 2>/dev/null || true
                gsettings set org.gnome.desktop.background picture-uri-dark "file://$first" 2>/dev/null || true
                gsettings set org.gnome.desktop.background picture-options 'zoom' 2>/dev/null || true
                ;;
            hyprland)
                mkdir -p "$HOME/.config/hypr"
                grep -q 'swaybg' "$HOME/.config/hypr/hyprland.conf" 2>/dev/null \
                    || echo "exec-once = swaybg -i $first -m fill" >>"$HOME/.config/hypr/hyprland.conf"
                ;;
            kde)
                log "On KDE: pick the wallpaper from /usr/share/sudosoc/wallpapers by hand."
                ;;
        esac
    fi
}

_branding_fastfetch() {
    have_cmd fastfetch || return 0
    [[ "${DRY_RUN:-0}" == "1" ]] && return 0

    log "fastfetch..."
    mkdir -p "$HOME/.config/fastfetch"

    cat >"$HOME/.config/fastfetch/sudosoc.txt" <<'ASCII'
${c1}   ____  _   _ ____   ___  ____   ___   ____
${c1}  / ___|| | | |  _ \ / _ \/ ___| / _ \ / ___|
${c1}  \___ \| | | | | | | | | \___ \| | | | |
${c1}   ___) | |_| | |_| | |_| |___) | |_| | |___
${c1}  |____/ \___/|____/ \___/|____/ \___/ \____|
${c2}            A R C H   O S
ASCII

    cat >"$HOME/.config/fastfetch/config.jsonc" <<'EOF'
{
  "$schema": "https://github.com/fastfetch-cli/fastfetch/raw/dev/doc/json_schema.json",
  "logo": {
    "source": "~/.config/fastfetch/sudosoc.txt",
    "type": "file",
    "color": { "1": "31", "2": "34" },
    "padding": { "top": 1, "right": 3 }
  },
  "display": { "separator": "  " },
  "modules": [
    "break",
    { "type": "os",     "key": "os      " },
    { "type": "kernel", "key": "kernel  " },
    { "type": "de",     "key": "desktop " },
    { "type": "cpu",    "key": "cpu     " },
    { "type": "gpu",    "key": "gpu     " },
    { "type": "memory", "key": "memory  " },
    { "type": "disk",   "key": "disk    " },
    { "type": "uptime", "key": "uptime  " },
    "break",
    "colors"
  ]
}
EOF
}

_branding_kde_colors() {
    [[ "${DESKTOP:-}" == "kde" ]] || return 0
    [[ "${DRY_RUN:-0}" == "1" ]] && return 0

    log "KDE colours..."
    mkdir -p "$HOME/.local/share/color-schemes"
    cat >"$HOME/.local/share/color-schemes/SUDOSOC.colors" <<'EOF'
[General]
Name=SUDOSOC
ColorScheme=SUDOSOC
shadeSortColumn=true

[Colors:Window]
BackgroundNormal=10,10,10
BackgroundAlternate=20,20,20
ForegroundNormal=232,230,227
ForegroundInactive=138,138,138
ForegroundActive=42,88,148
ForegroundLink=42,88,148
ForegroundNegative=139,26,38
ForegroundPositive=106,153,85

[Colors:View]
BackgroundNormal=10,10,10
BackgroundAlternate=20,20,20
ForegroundNormal=232,230,227
ForegroundInactive=138,138,138
DecorationFocus=42,88,148
DecorationHover=42,88,148

[Colors:Button]
BackgroundNormal=26,26,26
BackgroundAlternate=36,36,36
ForegroundNormal=232,230,227
DecorationFocus=42,88,148
DecorationHover=42,88,148

[Colors:Selection]
BackgroundNormal=42,88,148
BackgroundAlternate=42,88,148
ForegroundNormal=232,230,227

[Colors:Tooltip]
BackgroundNormal=20,20,20
ForegroundNormal=232,230,227

[Colors:Complementary]
BackgroundNormal=10,10,10
ForegroundNormal=232,230,227

[WM]
activeBackground=20,20,20
activeForeground=232,230,227
inactiveBackground=10,10,10
inactiveForeground=138,138,138
EOF
    log "Enable it in: System Settings > Colors > SUDOSOC"
}

# ---------------------------------------------------------------------------
# Login screen
# ---------------------------------------------------------------------------

_branding_sddm() {
    local src="$SUDOSOC_ROOT/branding/sddm/sudosoc"
    [[ -d "$src" ]] || return 0
    have_cmd sddm || { log "SDDM is not installed - skipping the login theme."; return 0; }

    log "SDDM theme..."
    run sudo install -d -m 755 /usr/share/sddm/themes/sudosoc
    local f
    for f in "$src"/*; do
        [[ -f "$f" ]] || continue
        run sudo install -m 644 "$f" /usr/share/sddm/themes/sudosoc/
    done

    # A theme whose QML will not load leaves a black screen and a greeter
    # that reports it started, which is a miserable thing to debug from a
    # TTY. If the toolkit's own linter is here, ask it first, and leave the
    # stock greeter in place rather than enable something that cannot draw.
    # The Qt version in the theme's metadata decides which greeter binary
    # SDDM runs. Enabling a theme whose greeter is not installed is how you
    # end up staring at a black screen, so check for it first.
    local qtver greeter
    qtver="$(sed -n 's/^QtVersion=//p' "$src/metadata.desktop" | head -1)"
    qtver="${qtver:-5}"
    greeter="/usr/bin/sddm-greeter-qt${qtver}"
    [[ "$qtver" == "5" ]] && greeter="/usr/bin/sddm-greeter"
    if [[ ! -x "$greeter" ]]; then
        warn "The theme asks for $greeter, which is not installed."
        warn "Leaving SDDM on its current theme."
        return 0
    fi
    log "Greeter for this theme: $greeter"

    local linter=""
    for linter in /usr/lib/qt6/bin/qmllint qmllint qmllint-qt6; do
        have_cmd "$linter" || [[ -x "$linter" ]] || continue
        log "Checking the theme loads..."
        if "$linter" "$src/Main.qml" >/dev/null 2>&1; then
            ok "The theme's QML is valid."
        else
            warn "The login theme did not pass $linter - leaving SDDM on its"
            warn "current theme rather than handing you a black screen."
            "$linter" "$src/Main.qml" 2>&1 | grep -i error | head -5
            return 0
        fi
        break
    done

    # A drop-in rather than /etc/sddm.conf: the package owns that file and
    # an update can replace it, taking the theme choice with it.
    # Nothing but the theme. An earlier version of this also set
    # GreeterEnvironment here, which was a guess with no reason behind it:
    # that key replaces SDDM's own default environment rather than adding
    # to it, and the distribution puts things there that decide which
    # greeter binary runs. Setting it sent SDDM to the X11 greeter instead
    # of the Wayland one and the screen stayed black. A theme file has no
    # business touching that.
    write_root_file /etc/sddm.conf.d/10-sudosoc.conf <<'EOF'
[Theme]
Current=sudosoc
EOF
    ok "Login screen set to the SUDOSOC theme."
    # A greeter that will not draw leaves you with no way in from the
    # desktop, so the way out belongs on screen now, not in a wiki page.
    log "If the login screen ever fails to appear, switch to a TTY with"
    log "Ctrl+Alt+F2 and run: sudo rm /etc/sddm.conf.d/10-sudosoc.conf"
}

# ---------------------------------------------------------------------------
# Boot splash
#
# This is the one part of the whole installer that can stop the machine
# booting, because it rebuilds the initramfs. Everything below is written
# around that: back up first, verify the edit, rebuild, and if the rebuild
# fails put the original back and rebuild again before returning.
# ---------------------------------------------------------------------------

_branding_plymouth() {
    local src="$SUDOSOC_ROOT/branding/plymouth/sudosoc"
    [[ -d "$src" ]] || return 0

    log "Boot splash..."
    pkg_installed plymouth || pac_install plymouth
    have_cmd plymouth-set-default-theme || {
        warn "Plymouth is unavailable - boot splash skipped."
        return 0
    }

    run sudo install -d -m 755 /usr/share/plymouth/themes/sudosoc
    local f
    for f in "$src"/*; do
        [[ -f "$f" ]] || continue
        run sudo install -m 644 "$f" /usr/share/plymouth/themes/sudosoc/
    done

    _plymouth_hook || return 0
    run sudo plymouth-set-default-theme sudosoc || warn "Could not select the theme."
    kernel_cmdline_add "splash" "splash" || true
    ok "Boot splash installed - you will see it from the next boot."
}

_plymouth_hook() {
    local conf=/etc/mkinitcpio.conf

    [[ -f "$conf" ]] || { warn "No $conf - boot splash skipped."; return 1; }

    if grep -qE '^HOOKS=.*\bplymouth\b' "$conf"; then
        ok "The plymouth hook is already in mkinitcpio.conf."
        return 0
    fi

    if [[ "${DRY_RUN:-0}" == "1" ]]; then
        printf '    %s$ add the plymouth hook to %s and run mkinitcpio -P%s\n' \
            "$C_DIM" "$conf" "$C_RESET"
        return 0
    fi

    run sudo cp -n "$conf" "${conf}.sudosoc-backup"

    # plymouth goes directly after whichever of udev or systemd this system
    # uses to set up devices; anywhere else and it has no screen to draw on.
    if grep -qE '^HOOKS=.*\bsystemd\b' "$conf"; then
        run_sh "sudo sed -i -E 's/^(HOOKS=.*)\\bsystemd\\b/\\1systemd plymouth/' '$conf'"
    elif grep -qE '^HOOKS=.*\budev\b' "$conf"; then
        run_sh "sudo sed -i -E 's/^(HOOKS=.*)\\budev\\b/\\1udev plymouth/' '$conf'"
    else
        warn "HOOKS has neither udev nor systemd - leaving mkinitcpio.conf alone."
        return 1
    fi

    if ! grep -qE '^HOOKS=.*\bplymouth\b' "$conf"; then
        warn "The edit did not take - restoring mkinitcpio.conf."
        run sudo cp "${conf}.sudosoc-backup" "$conf"
        return 1
    fi

    log "Rebuilding the initramfs..."
    if sudo mkinitcpio -P; then
        ok "initramfs rebuilt with the plymouth hook."
        return 0
    fi

    # A broken initramfs is an unbootable machine, so this is not something
    # to warn about and carry on from.
    err "mkinitcpio failed. Putting back the configuration you had."
    run sudo cp "${conf}.sudosoc-backup" "$conf"
    if sudo mkinitcpio -P; then
        warn "Restored and rebuilt. The boot splash was not installed, and"
        warn "your system boots exactly as it did before."
    else
        err "The rebuild failed as well. DO NOT REBOOT yet."
        err "Fix it first:  sudo mkinitcpio -P   and read what it says."
    fi
    return 1
}

# ---------------------------------------------------------------------------
# Defaults for accounts made later
# ---------------------------------------------------------------------------

_branding_skel() {
    [[ "${DRY_RUN:-0}" == "1" ]] && return 0
    log "Defaults for new accounts..."

    local f
    for f in "$HOME/.local/share/color-schemes/SUDOSOC.colors"; do
        [[ -f "$f" ]] || continue
        run sudo install -d -m 755 /etc/skel/.local/share/color-schemes
        run sudo install -m 644 "$f" /etc/skel/.local/share/color-schemes/
    done

    for f in "$HOME/.config/fastfetch/config.jsonc" \
             "$HOME/.config/fastfetch/sudosoc.txt"; do
        [[ -f "$f" ]] || continue
        run sudo install -d -m 755 /etc/skel/.config/fastfetch
        run sudo install -m 644 "$f" /etc/skel/.config/fastfetch/
    done
    return 0
}
