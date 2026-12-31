#!/usr/bin/env bash
# A program for every everyday job, printing, codecs and fonts. The list is in
# bin/sudosoc-everyday, which is also the command that shows it afterwards.
#
# A new machine gets them all. One that is being updated is asked once, because
# it is a large download and its owner has long had programs of their own.

_everyday_wanted() {
    [[ "${SUDOSOC_UPDATING:-0}" == "1" ]] || return 0
    case "$(cat /var/lib/sudosoc/everyday 2>/dev/null)" in yes) return 0 ;; later) return 1 ;; esac
    local n; n="$(grep -c . <<<"$1")"
    (( n )) || return 0
    # The rest of an update runs with every answer given beforehand. Not this one.
    if [[ -t 0 ]]; then
        printf '\n  This version brings a program for every everyday job: video, office, mail,\n  notes, printing and the rest. A job yours already do is left to them.\n\n'
        ASSUME_YES=0 ask_yn "Get them now? $n packages, up to 2.7 GB on the disk." y && return 0
        sudo mkdir -p /var/lib/sudosoc; echo later | sudo tee /var/lib/sudosoc/everyday >/dev/null
    fi
    log "Not now. They are in Settings > Programs > Everyday, or:  sudosoc everyday install"
    return 1
}

step_everyday() {
    step "Everyday programs"
    if [[ "${DESKTOP:-kde}" == "none" ]]; then log "No desktop, so none of these."; return 0; fi

    run sudo install -d -m 755 /usr/lib/sudosoc
    run sudo install -m 755 "$SUDOSOC_ROOT/bin/sudosoc-everyday" /usr/local/bin/sudosoc-everyday
    run sudo install -m 755 "$SUDOSOC_ROOT/bin/sudosoc-filetypes" /usr/local/bin/sudosoc-filetypes
    run sudo install -m 755 "$SUDOSOC_ROOT/bin/sudosoc-lan" /usr/local/bin/sudosoc-lan
    run sudo install -m 755 "$SUDOSOC_ROOT/bin/sudosoc-vpn" /usr/local/bin/sudosoc-vpn
    run sudo install -m 755 "$SUDOSOC_ROOT/bin/everyday-setup" /usr/lib/sudosoc/everyday-setup
    write_root_file /usr/share/applications/sudosoc-vpn.desktop <<'EOS'
[Desktop Entry]
Type=Application
Name=Add this VPN
Exec=sudosoc-vpn ask %f
Icon=network-vpn
NoDisplay=true
MimeType=application/x-openvpn-profile;application/x-wireguard-profile;
EOS
    write_root_file /usr/share/mime/packages/sudosoc.xml <<'EOS'
<?xml version="1.0" encoding="UTF-8"?>
<mime-info xmlns="http://www.freedesktop.org/standards/shared-mime-info">
  <mime-type type="application/x-openvpn-profile">
    <comment>OpenVPN profile</comment>
    <glob pattern="*.ovpn"/>
  </mime-type>
  <mime-type type="application/x-wireguard-profile">
    <comment>WireGuard profile</comment>
    <magic priority="60"><match type="string" value="[Interface]" offset="0:256"><match type="string" value="PrivateKey" offset="0:1024"/></match></magic>
    <sub-class-of type="text/plain"/>
  </mime-type>
</mime-info>
EOS
    have_cmd update-mime-database && { run sudo update-mime-database /usr/share/mime || true; }

    # A program that comes or goes later changes what opens a file, and may be
    # one that draws itself.
    run sudo install -d -m 755 /etc/pacman.d/hooks
    write_root_file /etc/pacman.d/hooks/92-sudosoc-programs.hook <<'EOS'
[Trigger]
Operation = Install
Operation = Upgrade
Operation = Remove
Type = Path
Target = usr/share/applications/*.desktop

[Action]
Description = Which program opens what...
When = PostTransaction
Exec = /bin/sh -c '/usr/local/bin/sudosoc-filetypes write >/dev/null 2>&1; [ ! -x /usr/local/bin/sudosoc-theme ] || /usr/local/bin/sudosoc-theme place >/dev/null 2>&1; true'
EOS

    # Its side bar in the blue of the system. What you set in it wins.
    [[ -e /etc/xdg/strawberry/strawberry.conf ]] || write_root_file /etc/xdg/strawberry/strawberry.conf <<'EOS'
[Appearance]
tabbar_system_color=true
tabbar_gradient=false
EOS

    local list; list="$(python3 "$SUDOSOC_ROOT/bin/sudosoc-everyday" packages)" || list=""
    if ! _everyday_wanted "$list"; then
        [[ "${DRY_RUN:-0}" == "1" ]] || sudo /usr/lib/sudosoc/everyday-setup
        return 0
    fi
    local -a pk; mapfile -t pk < <(grep . <<<"$list" || true)
    if (( ${#pk[@]} )); then
        pac_install "${pk[@]}" || warn "Some of them are missing. Try again later:  sudosoc everyday install"
    fi
    if [[ "${DRY_RUN:-0}" != "1" ]]; then
        sudo mkdir -p /var/lib/sudosoc; echo yes | sudo tee /var/lib/sudosoc/everyday >/dev/null
        sudo /usr/lib/sudosoc/everyday-setup
    fi
    ok "A program for every job. Settings > Programs > Everyday lists them."
}
