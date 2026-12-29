#!/usr/bin/env bash
# A way back: snapshots before upgrades, updates that read the news first.
#
# The commands are always installed. Turning snapshots on copies the system
# (or, on btrfs, marks it), so that is asked for here or in Settings and
# never done silently.

step_recovery() {
    step "Recovery"
    local fs; fs="$(findmnt -no FSTYPE / 2>/dev/null || echo unknown)"
    run sudo install -d -m 755 /var/lib/sudosoc
    run sudo install -m 755 "$SUDOSOC_ROOT/bin/sudosoc-snapshot" /usr/local/bin/sudosoc-snapshot
    run sudo install -m 755 "$SUDOSOC_ROOT/bin/sudosoc-update" /usr/local/bin/sudosoc-update
    pac_install pacman-contrib fakeroot python || true
    if [[ "$fs" == "btrfs" && "$(findmnt -no FSROOT / 2>/dev/null)" != "/" ]]; then
        log "btrfs: snapshots are instant and take no room until files change."
        pac_install btrfs-progs rsync
        if have_cmd grub-mkconfig; then
            pac_install grub-btrfs || warn "Snapshots will not be listed in the boot menu."
        fi
    else
        log "$fs: snapshots are copies, made by Timeshift."
        pac_install timeshift rsync
    fi
    if [[ "${DRY_RUN:-0}" == "1" ]]; then return 0; fi
    if grep -q '^mode=.' /var/lib/sudosoc/snapshots 2>/dev/null; then
        ok "Snapshots are already on."
    elif [[ "${ASSUME_YES:-0}" != "1" ]] && ask_yn "Turn on a snapshot before every update? The first can take several minutes." y; then
        sudo sudosoc-snapshot setup || warn "Not turned on. Settings > System > Snapshots says why."
    else
        log "Turn snapshots on later:  sudosoc snapshot setup"
    fi
}
