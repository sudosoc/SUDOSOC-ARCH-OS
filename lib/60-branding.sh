#!/usr/bin/env bash
# Branding: system identity, wallpapers and the terminal look.
# Everything here is cosmetic - nothing in this file can break a boot.

step_branding() {
    step "$(t 'Branding' 'الهوية البصرية')"

    _branding_os_release
    _branding_assets
    _branding_fastfetch
    _branding_kde_colors

    ok "$(t 'Branding applied' 'الهوية اتطبّقت')"
}

_branding_os_release() {
    log "$(t 'System identity...' 'اسم النظام…')"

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
    log "$(t 'Logo and wallpapers...' 'الشعار والخلفيات…')"
    local src="$SUDOSOC_ROOT/branding"
    [[ -d "$src" ]] || { warn "$(t 'No branding directory - skipped.' 'مفيش مجلد branding — اتخطّينا.')"; return 0; }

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
                log "$(t 'On KDE: pick the wallpaper from /usr/share/sudosoc/wallpapers by hand.' 'في KDE: اختار الخلفية من /usr/share/sudosoc/wallpapers يدوياً.')"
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
    { "type": "os",     "key": "النظام  " },
    { "type": "kernel", "key": "النواة  " },
    { "type": "de",     "key": "الواجهة " },
    { "type": "cpu",    "key": "المعالج " },
    { "type": "gpu",    "key": "الرسوميات" },
    { "type": "memory", "key": "الذاكرة " },
    { "type": "disk",   "key": "القرص   " },
    { "type": "uptime", "key": "التشغيل " },
    "break",
    "colors"
  ]
}
EOF
}

_branding_kde_colors() {
    [[ "${DESKTOP:-}" == "kde" ]] || return 0
    [[ "${DRY_RUN:-0}" == "1" ]] && return 0

    log "$(t 'KDE colours...' 'ألوان KDE…')"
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
    log "$(t 'Enable it in: System Settings > Colors > SUDOSOC' 'فعّل الثيم من: System Settings > Colors > SUDOSOC')"
}
