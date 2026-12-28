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
    step "$(t 'Security tooling' 'أدوات الأمن')"

    _security_blackarch_repo
    _security_core_tools
    _security_install_arsenal
}

_security_blackarch_repo() {
    if grep -qE '^\s*\[blackarch\]' /etc/pacman.conf 2>/dev/null; then
        ok "$(t 'BlackArch repository already added' 'مستودع BlackArch مضاف بالفعل')"
        return 0
    fi

    log "$(t 'Adding the BlackArch repository (installing none of its tools)...' \
           'بضيف مستودع BlackArch (من غير ما ننصّب أي أداة منه)…')"
    if ! ask_yn "$(t 'Add the BlackArch repository? It gives Arsenal thousands of tools.' \
                    'أضيف مستودع BlackArch؟ ده بيفتحلك آلاف الأدوات جوه Arsenal.')" y; then
        warn "$(t 'Skipped BlackArch - Arsenal will show official repos and the AUR only.' \
                 'اتخطّينا BlackArch — Arsenal هيعرض أدوات المستودعات الرسمية والـ AUR بس.')"
        return 0
    fi

    [[ "${DRY_RUN:-0}" == "1" ]] && return 0

    local tmp strap sum
    tmp="$(mktemp -d)"; strap="$tmp/strap.sh"

    if ! curl -fsSL -o "$strap" https://blackarch.org/strap.sh; then
        rm -rf "$tmp"
        warn "$(t 'Could not download strap.sh - skipped BlackArch.' \
                 'ماقدرتش أنزّل strap.sh — اتخطّينا BlackArch.')"
        return 0
    fi

    # BlackArch publishes a SHA-256 on the downloads page (it used to be
    # SHA1, which is also broken for integrity anyway). Pull the published
    # value straight off the page and compare it here, so the user is not
    # asked to eyeball a hash this script cannot even match.
    sum="$(sha256sum "$strap" | cut -d' ' -f1)"
    local published=""
    published="$(curl -fsSL --max-time 20 https://blackarch.org/downloads.html 2>/dev/null \
        | grep -oE '\b[0-9a-f]{64}\b' | head -1 || true)"

    if [[ -n "$published" ]]; then
        if [[ "$sum" == "$published" ]]; then
            ok "$(t 'strap.sh matches the SHA-256 published by BlackArch' \
                   'بصمة strap.sh مطابقة للـ SHA-256 المنشور من BlackArch')"
        else
            err "$(t 'strap.sh does NOT match the published checksum. Not running it.' \
                   'بصمة strap.sh مش مطابقة للمنشور. مش هشغّله.')"
            printf '    downloaded: %s\n    published:  %s\n' "$sum" "$published"
            rm -rf "$tmp"
            return 0
        fi
    else
        # Could not read the page; fall back to showing the hash.
        if is_ar; then
            cat <<EOF

  ماقدرتش أقرأ البصمة المنشورة من الموقع. بصمة الملف اللي نزل (SHA-256):
      $sum

  افتح https://blackarch.org/downloads.html وقارنها بنفسك.
  لو مختلفة، متكملش.

EOF
        else
            cat <<EOF

  Could not read the published checksum. SHA-256 of the downloaded file:
      $sum

  Open https://blackarch.org/downloads.html and compare it yourself.
  If they differ, do not continue.

EOF
        fi
        if ! ask_yn "$(t 'Does the checksum match? Continue?' 'البصمة مطابقة؟ أكمّل التثبيت؟')" n; then
            rm -rf "$tmp"
            warn "$(t 'Skipped BlackArch at your request.' 'اتخطّينا BlackArch بناءً على طلبك.')"
            return 0
        fi
    fi

    chmod +x "$strap"
    if sudo "$strap"; then
        ok "$(t 'BlackArch repository added' 'مستودع BlackArch اتضاف')"
        run sudo pacman -Syu --noconfirm || true
    else
        warn "$(t 'strap.sh failed - skipped BlackArch.' 'strap.sh فشل — اتخطّينا BlackArch.')"
    fi
    rm -rf "$tmp"
}

_security_core_tools() {
    log "$(t "Installing the core set (${#SUDOSOC_CORE_TOOLS[@]} tools)..." \
           "بنصّب المجموعة الأساسية (${#SUDOSOC_CORE_TOOLS[@]} أداة)…")"
    smart_install "${SUDOSOC_CORE_TOOLS[@]}"

    # Let the user run captures without sudo.
    if pkg_installed wireshark-qt; then
        run sudo usermod -aG wireshark "$USER" || true
        log "$(t 'Added to the wireshark group - log out and back in for it to apply.' \
               'اتضفت لمجموعة wireshark — محتاج تسجّل خروج ودخول عشان تشتغل.')"
    fi
}

_security_install_arsenal() {
    step "SUDOSOC Arsenal"

    log "$(t 'GUI dependencies...' 'متطلبات الواجهة…')"
    pac_install python-pyqt6 python-pyqt6-sip

    local src="$SUDOSOC_ROOT/arsenal"
    [[ -d "$src" ]] || { warn "$(t 'No arsenal directory - skipped.' 'مش لاقي مجلد arsenal — اتخطّينا.')"; return 0; }

    log "$(t 'Copying Arsenal...' 'بنسخ Arsenal…')"
    run sudo install -d -m 755 /usr/lib/sudosoc
    run sudo install -m 644 "$src/arsenal.py"   /usr/lib/sudosoc/arsenal.py
    run sudo install -m 644 "$src/catalog.json" /usr/lib/sudosoc/catalog.json
    run sudo install -m 755 "$src/askpass.py"   /usr/lib/sudosoc/sudosoc-askpass
    run sudo install -m 644 "$src/logo.svg"     /usr/lib/sudosoc/logo.svg

    write_root_file /usr/local/bin/sudosoc-arsenal <<'EOF'
#!/usr/bin/env bash
exec python3 /usr/lib/sudosoc/arsenal.py "$@"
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
Icon=/usr/lib/sudosoc/logo.svg
Terminal=false
Categories=System;Security;PackageManager;
Keywords=security;pentest;tools;blackarch;أدوات;أمن;
EOF

    ok "$(t 'Arsenal installed - run it from the menu or with: sudosoc-arsenal' \
           'Arsenal متنصّب — شغّله من القائمة أو بـ: sudosoc-arsenal')"
}
