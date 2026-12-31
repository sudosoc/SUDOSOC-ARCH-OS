#!/usr/bin/env bash
# Security tooling. Two halves, as decided:
#   1. a curated core that is installed now
#   2. the BlackArch repository wired up, so every other tool is one click
#      away inside Arsenal without bloating the system up front

# Installed during setup. Everything else lives in the Arsenal catalogue.
SUDOSOC_CORE_TOOLS=(
    nmap wireshark-qt tcpdump
    sqlmap nikto gobuster
    john hashcat hydra
    binwalk foremost testdisk sleuthkit
    radare2 gdb
    aircrack-ng
    yara lynis rkhunter
    openbsd-netcat socat whois bind
)

step_security() {
    step "Security tooling"

    _security_blackarch_repo
    _security_core_tools
    _security_install_arsenal
}

_security_blackarch_repo() {
    if grep -qE '^\s*\[blackarch\]' /etc/pacman.conf 2>/dev/null; then
        ok "BlackArch repository already added"
        return 0
    fi

    log "Adding the BlackArch repository (installing none of its tools)..."
    if ! ask_yn "Add the BlackArch repository? It gives Arsenal thousands of tools." y; then
        warn "Skipped BlackArch - Arsenal will show official repos and the AUR only."
        return 0
    fi

    [[ "${DRY_RUN:-0}" == "1" ]] && return 0

    local tmp strap sum
    tmp="$(mktemp -d)"; strap="$tmp/strap.sh"

    if ! curl -fsSL -o "$strap" https://blackarch.org/strap.sh; then
        rm -rf "$tmp"
        warn "Could not download strap.sh - skipped BlackArch."
        return 0
    fi

    # BlackArch publishes a SHA-256 on the downloads page (it used to be
    # SHA1, which is also broken for integrity anyway). Pull the published
    # value straight off the page and compare it here, so the user is not
    # asked to eyeball a hash this script cannot even match.
    sum="$(sha256sum "$strap" | cut -d' ' -f1)"

    # The page carries several SHA-256 sums -- the ISO images come first --
    # so take the one that is actually followed by "strap.sh" rather than
    # the first on the page. Tags are stripped and newlines folded away so
    # the pair is found even when the markup splits it across lines.
    local published=""
    published="$(curl -fsSL --max-time 20 https://blackarch.org/downloads.html 2>/dev/null \
        | sed 's/<[^>]*>/ /g' \
        | tr '\n' ' ' \
        | grep -oE '[0-9a-f]{64}[[:space:]]+strap\.sh' \
        | grep -oE '^[0-9a-f]{64}' \
        | head -1 || true)"

    if [[ -n "$published" ]]; then
        if [[ "$sum" == "$published" ]]; then
            ok "strap.sh matches the SHA-256 published by BlackArch"
        else
            err "strap.sh does NOT match the published checksum. Not running it."
            printf '    downloaded: %s\n    published:  %s\n' "$sum" "$published"
            rm -rf "$tmp"
            return 0
        fi
    else
        # Could not read the page; fall back to showing the hash.
        cat <<EOF

  Could not read the published checksum. SHA-256 of the downloaded file:
  $sum

  Open https://blackarch.org/downloads.html and compare it yourself.
  If they differ, do not continue.

EOF
        if ! ask_yn "Does the checksum match? Continue?" n; then
            rm -rf "$tmp"
            warn "Skipped BlackArch at your request."
            return 0
        fi
    fi

    chmod +x "$strap"
    # At its end it asks whether to update the system, on the terminal itself.
    # Without one it does not ask, and the update is the next line here.
    if sudo setsid -w "$strap"; then
        ok "BlackArch repository added"
        run sudo pacman -Syu --noconfirm || true
    else
        warn "strap.sh failed - skipped BlackArch."
    fi
    rm -rf "$tmp"
}

_security_core_tools() {
    log "Installing the core set (${#SUDOSOC_CORE_TOOLS[@]} tools)..."
    smart_install "${SUDOSOC_CORE_TOOLS[@]}"

    # Let the user run captures without sudo.
    if pkg_installed wireshark-qt; then
        run sudo usermod -aG wireshark "$USER" || true
        log "Added to the wireshark group - log out and back in for it to apply."
    fi
}

_security_install_arsenal() {
    [[ "${_ARSENAL_DONE:-0}" == "1" ]] && return 0
    _ARSENAL_DONE=1
    step "SUDOSOC Arsenal"

    log "GUI dependencies..."
    # The catalogue of programs with their pictures, and what reads those.
    pac_install python-pyqt6 python-pyqt6-sip qt6-svg kimageformats libjxl archlinux-appstream-data
    install_identity_code
    install_common_code

    local src="$SUDOSOC_ROOT/apps/arsenal"
    log "Copying Arsenal..."
    run sudo install -d -m 755 /usr/lib/sudosoc/arsenal
    run_sh "sudo install -m 644 '$src'/*.py '$src/catalog.json' /usr/lib/sudosoc/arsenal/"
    local old
    for old in /usr/lib/sudosoc/arsenal.py /usr/lib/sudosoc/catalog.json; do
        [[ -e "$old" ]] && run sudo rm -- "$old"
    done
    install_window_command arsenal /usr/lib/sudosoc/arsenal/arsenal.py

    write_root_file /usr/share/applications/sudosoc-arsenal.desktop <<'EOF'
[Desktop Entry]
Type=Application
Name=Arsenal
Name[ar]=الترسانة
GenericName=Programs and tools
GenericName[ar]=برامج وأدوات
Comment=Find, install and remove programs and security tools
Comment[ar]=دوّر على البرامج وأدوات الأمن ونصّبها وامسحها
Exec=sudosoc-arsenal %u
Icon=sudosoc-arsenal
StartupWMClass=sudosoc-arsenal
Terminal=false
Categories=System;Security;PackageManager;
Keywords=software;store;programs;apps;install;discover;flathub;aur;security;pentest;tools;blackarch;برامج;أدوات;أمن;
MimeType=application/vnd.flatpak.ref;x-scheme-handler/appstream;x-scheme-handler/flatpak+https;
EOF
    _security_one_store
    ok "Arsenal installed - run it from the menu or with: sudosoc-arsenal"
}

# Discover does a part of what Arsenal does, and finds none of the security
# tools. It stays installed, because Plasma's packages ask for it, but it
# leaves the menu, and whatever asks for it gets Arsenal. Everything is under
# /usr/local, so removing these files brings Discover back.
_security_one_store() {
    log "One place for programs..."
    pac_install flatpak || true
    if have_cmd flatpak; then
        # The colours of the theme, for programs that come in a box.
        run sudo flatpak override --filesystem=xdg-config/gtk-3.0:ro --filesystem=xdg-config/gtk-4.0:ro || true
        run_sh "sudo flatpak remote-add --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo" \
            || warn "Flathub could not be added. Arsenal offers it again on its first page."
        # About a minute; without it Flathub's programs appear later.
        run_sh "sudo flatpak update --appstream flathub >/dev/null 2>&1" || true
    fi
    run sudo install -d -m 755 /usr/local/share/applications
    write_root_file /usr/local/bin/plasma-discover <<'EOF'
#!/usr/bin/env bash
# Sends Discover's requests to Arsenal; /usr/bin/plasma-discover is untouched.
for a in "$@"; do case "$a" in *update*|*Update*) exec sudosoc-settings Updates ;; -*) ;; *) exec sudosoc-arsenal "$a" ;; esac; done
exec sudosoc-arsenal
EOF
    run sudo chmod 755 /usr/local/bin/plasma-discover
    local n
    for n in org.kde.discover org.kde.discover.urlhandler org.kde.discover.flatpak org.kde.discover.appstreampreview; do
        write_root_file "/usr/local/share/applications/$n.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=Arsenal
Exec=sudosoc-arsenal %u
Icon=sudosoc-arsenal
NoDisplay=true
EOF
    done
}
