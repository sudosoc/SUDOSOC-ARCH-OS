#!/usr/bin/env bash
# Branding: system identity, wallpapers and the terminal look.
# Everything here is cosmetic - nothing in this file can break a boot.

step_branding() {
    step "Branding"

    _branding_os_release
    _branding_terminal
    _branding_plymouth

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

# fastfetch, the shell prompt, and their defaults for accounts made later.
_branding_terminal() {
    log "Terminal..."
    local src="$SUDOSOC_ROOT/branding/terminal"
    run sudo install -d -m 755 /usr/share/sudosoc
    run sudo install -m 644 "$src/mark.ansi" "$src/prompt.sh" "$src/shell.sh" /usr/share/sudosoc/
    pac_install fastfetch ttf-jetbrains-mono || true

    if [[ "${DRY_RUN:-0}" == "1" ]]; then
        log "Would set the fastfetch layout and add the prompt to ~/.bashrc"
        return 0
    fi
    mkdir -p "$HOME/.config/fastfetch"
    local cfg="$HOME/.config/fastfetch/config.jsonc"
    # Only a file this installer wrote is replaced without keeping a copy.
    if [[ -f "$cfg" ]] && ! grep -q sudosoc "$cfg"; then
        cp -n "$cfg" "$cfg.sudosoc-backup"
    fi
    install -m 644 "$src/fastfetch.jsonc" "$cfg"

    local line='[ -r /usr/share/sudosoc/prompt.sh ] && . /usr/share/sudosoc/prompt.sh'
    grep -qF "$line" "$HOME/.bashrc" 2>/dev/null \
        || printf '\n# SUDOSOC prompt - delete this line to go back to the plain one\n%s\n' "$line" >>"$HOME/.bashrc"

    run sudo install -d -m 755 /etc/skel/.config/fastfetch
    run sudo install -m 644 "$src/fastfetch.jsonc" /etc/skel/.config/fastfetch/config.jsonc
    grep -qF "$line" /etc/skel/.bashrc 2>/dev/null \
        || printf '%s\n' "$line" | sudo tee -a /etc/skel/.bashrc >/dev/null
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
    log "Boot splash hook..."
    pkg_installed plymouth || pac_install plymouth
    have_cmd plymouth-set-default-theme || {
        warn "Plymouth is unavailable - boot splash skipped."
        return 0
    }
    _plymouth_hook || return 0
    # The drawing itself comes from the settings stage, in the theme's
    # colours; this stage only makes sure there is something to show it.
    kernel_cmdline_add "quiet splash" "splash" || true
    ok "The boot splash will be drawn by the settings stage."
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
