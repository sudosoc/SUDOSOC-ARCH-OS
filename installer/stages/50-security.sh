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
    if sudo "$strap"; then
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
    step "SUDOSOC Arsenal"

    log "GUI dependencies..."
    pac_install python-pyqt6 python-pyqt6-sip qt6-svg
    install_identity_code

    local src="$SUDOSOC_ROOT/apps/arsenal"
    [[ -d "$src" ]] || { warn "No apps/arsenal directory - skipped."; return 0; }

    log "Copying Arsenal..."
    run sudo install -d -m 755 /usr/lib/sudosoc
    run sudo install -m 644 "$src/arsenal.py"   /usr/lib/sudosoc/arsenal.py
    run sudo install -m 644 "$src/catalog.json" /usr/lib/sudosoc/catalog.json
    run sudo install -m 755 "$SUDOSOC_ROOT/apps/common/askpass.py" /usr/lib/sudosoc/sudosoc-askpass

    write_root_file /usr/local/bin/sudosoc-arsenal <<'EOF'
#!/usr/bin/env bash
# SUDOSOC OS - launch Arsenal.
#
# Detached by default: a desktop application should not hold the terminal
# you started it from, and closing that terminal should not take the window
# with it. Output goes to a log instead of the screen. Pass --debug to keep
# it in the foreground when you need to see a traceback.
set -uo pipefail

APP=/usr/lib/sudosoc/arsenal.py

if [[ "${1:-}" == "--debug" ]]; then
    shift
    exec python3 "$APP" "$@"
fi

log_dir="${XDG_STATE_HOME:-$HOME/.local/state}/sudosoc"
mkdir -p "$log_dir"
log="$log_dir/arsenal.log"

setsid python3 "$APP" "$@" >>"$log" 2>&1 </dev/null &
pid=$!
disown "$pid" 2>/dev/null || true

# If it dies immediately, say so rather than exiting silently on a failure.
sleep 0.6
if ! kill -0 "$pid" 2>/dev/null; then
    echo "Arsenal exited at once. Last lines of $log:" >&2
    tail -n 15 "$log" >&2
    exit 1
fi
EOF
    run sudo chmod 755 /usr/local/bin/sudosoc-arsenal

    write_root_file /usr/share/applications/sudosoc-arsenal.desktop <<'EOF'
[Desktop Entry]
Type=Application
Name=SUDOSOC Arsenal
Name[ar]=ترسانة SUDOSOC
Comment=Browse, install and remove security tools
Comment[ar]=تصفّح وثبّت وامسح أدوات الأمن
Exec=/usr/local/bin/sudosoc-arsenal
Icon=sudosoc-arsenal
StartupWMClass=sudosoc-arsenal
Terminal=false
Categories=System;Security;PackageManager;
Keywords=security;pentest;tools;blackarch;أدوات;أمن;
EOF

    ok "Arsenal installed - run it from the menu or with: sudosoc-arsenal"
}
