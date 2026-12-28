#!/usr/bin/env bash
# The Windows layer: Wine, Bottles, Proton-GE and winetricks, plus the
# desktop plumbing that makes double-clicking a .exe behave like Windows.

step_windows() {
    step "$(t 'Windows layer' 'طبقة ويندوز')"

    log "$(t 'Wine and its libraries...' 'Wine ومكتباته…')"
    pac_install wine wine-mono wine-gecko winetricks \
                lib32-mesa lib32-vulkan-icd-loader vulkan-icd-loader \
                lib32-libpulse lib32-alsa-plugins \
                lib32-gnutls lib32-gst-plugins-base-libs \
                gnu-free-fonts ttf-liberation

    log "$(t 'Bottles (isolated Windows prefixes)...' 'Bottles (إدارة بيئات ويندوز معزولة)…')"
    if [[ "$(pkg_source bottles)" == "repo" ]]; then
        pac_install bottles
    elif have_cmd flatpak || [[ "$(pkg_source flatpak)" == "repo" ]]; then
        pac_install flatpak
        run flatpak remote-add --if-not-exists flathub \
            https://dl.flathub.org/repo/flathub.flatpakrepo || true
        run flatpak install -y --noninteractive flathub com.usebottles.bottles || true
    else
        warn "$(t 'Could not install Bottles. Later: flatpak install flathub com.usebottles.bottles' \
                 'ماقدرتش أنصّب Bottles. نصّبه بعدين بـ: flatpak install flathub com.usebottles.bottles')"
    fi

    log "$(t 'Steam and Proton-GE...' 'Steam و Proton-GE…')"
    smart_install steam protonup-qt

    _windows_exe_association
    _windows_helper_script

    ok "$(t 'Windows layer ready' 'طبقة ويندوز جاهزة')"
    log "$(t 'For a game that needs Proton-GE: open ProtonUp-Qt and fetch the latest build.' \
           'لو لعبة محتاجة Proton-GE: افتح ProtonUp-Qt ونزّل أحدث إصدار.')"
}

# Associate .exe / .msi with Wine so a double-click just runs them.
_windows_exe_association() {
    log "$(t 'Associating exe and msi with Wine...' 'بربط ملفات exe و msi بـ Wine…')"

    local app_dir="$HOME/.local/share/applications"
    local mime_dir="$HOME/.local/share/mime/packages"
    [[ "${DRY_RUN:-0}" == "1" ]] && return 0

    mkdir -p "$app_dir" "$mime_dir"

    cat >"$app_dir/sudosoc-wine-exe.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=Run with Wine (SUDOSOC)
Name[ar]=تشغيل ببرنامج Wine
Comment=Run a Windows program
Exec=/usr/local/bin/sudosoc-run-exe %f
Icon=wine
Terminal=false
NoDisplay=true
MimeType=application/x-ms-dos-executable;application/x-msi;application/x-ms-shortcut;application/vnd.microsoft.portable-executable;
Categories=Utility;
EOF

    cat >"$mime_dir/sudosoc-windows.xml" <<'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<mime-info xmlns="http://www.freedesktop.org/standards/shared-mime-info">
  <mime-type type="application/vnd.microsoft.portable-executable">
    <comment>Windows program</comment>
    <comment xml:lang="ar">برنامج ويندوز</comment>
    <glob pattern="*.exe"/>
  </mime-type>
</mime-info>
EOF

    update-mime-database "$HOME/.local/share/mime" >/dev/null 2>&1 || true
    update-desktop-database "$app_dir" >/dev/null 2>&1 || true

    local m
    for m in application/x-ms-dos-executable application/x-msi \
             application/vnd.microsoft.portable-executable; do
        xdg-mime default sudosoc-wine-exe.desktop "$m" 2>/dev/null || true
    done
}

# A small wrapper so every Windows program starts from its own directory
# (installers break otherwise) and logs somewhere findable.
_windows_helper_script() {
    write_root_file /usr/local/bin/sudosoc-run-exe <<'EOF'
#!/usr/bin/env bash
# SUDOSOC OS - run a Windows executable under Wine.
set -uo pipefail

target="${1:-}"
[[ -z "$target" ]] && { echo "usage: sudosoc-run-exe <file.exe|file.msi>" >&2; exit 2; }
[[ -f "$target" ]] || { echo "File not found: $target" >&2; exit 1; }

log_dir="${XDG_STATE_HOME:-$HOME/.local/state}/sudosoc"
mkdir -p "$log_dir"
log_file="$log_dir/wine-$(date +%Y%m%d).log"

# Many installers look for their data files next to themselves.
cd "$(dirname "$target")" || exit 1

case "${target,,}" in
    *.msi) exec wine msiexec /i "$(basename "$target")" >>"$log_file" 2>&1 ;;
    *)     exec wine "$(basename "$target")"           >>"$log_file" 2>&1 ;;
esac
EOF
    run sudo chmod 755 /usr/local/bin/sudosoc-run-exe
}
