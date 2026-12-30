#!/usr/bin/env bash
# The machine itself: drivers for what is in it, a spare kernel, and the
# things that keep it answering when memory runs short.
#
# sudosoc-hardware decides what is needed; this stage only installs that. In
# a virtual machine the host looks after the real parts, so there it is just
# the spare kernel and the memory.

step_hardware() {
    step "This machine"

    run sudo install -m 755 "$SUDOSOC_ROOT/bin/sudosoc-hardware" /usr/local/bin/sudosoc-hardware
    run sudo install -m 755 "$SUDOSOC_ROOT/bin/sudosoc-hibernate" /usr/local/bin/sudosoc-hibernate
    run sudo install -m 755 "$SUDOSOC_ROOT/bin/sudosoc-startup" /usr/local/bin/sudosoc-startup
    run sudo install -m 755 "$SUDOSOC_ROOT/bin/sudosoc-history" /usr/local/bin/sudosoc-history
    run sudo install -d -m 755 /usr/lib/sudosoc
    run sudo install -m 755 "$SUDOSOC_ROOT/bin/sudosoc-memory-watch" /usr/lib/sudosoc/memory-watch

    # First, so that everything below is written down as well.
    _hardware_history
    HARDWARE_REBOOT_MENU=0
    _hardware_kernel
    _hardware_parts
    _hardware_memory
    _hardware_later
    if [[ "$HARDWARE_REBOOT_MENU" == "1" ]]; then _hardware_boot_menu; fi
    return 0
}

# A second kernel that changes slowly. When an update breaks the first, the
# machine still starts.
_hardware_kernel() {
    local room
    if ! pkg_installed linux-lts; then
        # A full boot partition breaks the kernel that works, too.
        if mountpoint -q /boot; then
            room="$(df -m --output=avail /boot 2>/dev/null | tail -1 | tr -dc 0-9)"
            if (( ${room:-0} < 300 )); then
                warn "/boot has ${room:-0} MB free; a spare kernel needs 300. Left out."
                return 0
            fi
        fi
        log "A spare kernel, for the day an update breaks the usual one..."
        pac_install linux-lts linux-lts-headers
        HARDWARE_REBOOT_MENU=1
    fi
    [[ "${DRY_RUN:-0}" == "1" ]] || pkg_installed linux-lts || return 0
    _hardware_lts_grub
    _hardware_lts_sdboot
}

_hardware_lts_grub() {
    [[ -f /etc/default/grub && -d /etc/grub.d ]] || return 0
    # grub-mkconfig sorts linux-lts above linux and would start it by default.
    if [[ -f /boot/vmlinuz-linux ]] && ! grep -q '^GRUB_TOP_LEVEL=' /etc/default/grub; then
        run_sh "printf '\n# SUDOSOC: the usual kernel first, not the spare one.\nGRUB_TOP_LEVEL=/boot/vmlinuz-linux\n' | sudo tee -a /etc/default/grub >/dev/null"
        HARDWARE_REBOOT_MENU=1
    fi
    [[ -f /etc/grub.d/11_sudosoc ]] || HARDWARE_REBOOT_MENU=1
    write_root_file /etc/grub.d/11_sudosoc <<'EOS'
#!/bin/sh
# SUDOSOC: the spare kernel, one line below the usual one instead of inside
# the list of advanced options. It is the entry GRUB writes itself, renamed.
[ -f /boot/vmlinuz-linux-lts ] && [ -f /boot/vmlinuz-linux ] || exit 0
GRUB_TOP_LEVEL=/boot/vmlinuz-linux-lts GRUB_DISABLE_SUBMENU=false /etc/grub.d/10_linux 2>/dev/null | awk '
    /^menuentry / && !on { on = 1; sub(/^menuentry \x27[^\x27]*\x27/, "menuentry \x27SUDOSOC ARCH OS (spare kernel)\x27"); sub(/gnulinux-simple-/, "sudosoc-spare-") }
    on { print }
    on && /^}/ { exit }'
EOS
    run sudo chmod 755 /etc/grub.d/11_sudosoc
}

_hardware_lts_sdboot() {
    local d e to
    for d in /boot/loader/entries /efi/loader/entries; do
        sudo test -d "$d" 2>/dev/null || continue
        to="$d/sudosoc-spare.conf"
        sudo test -f "$to" && continue
        e="$(sudo grep -lE '^linux[[:space:]]+/vmlinuz-linux$' -r "$d" 2>/dev/null | grep -v fallback | sort | head -1)"
        [[ -n "$e" ]] || continue
        run_sh "sudo sed -E 's|^title.*|title   SUDOSOC ARCH OS (spare kernel)|; s|/vmlinuz-linux\$|/vmlinuz-linux-lts|; s|/initramfs-linux\\.img\$|/initramfs-linux-lts.img|' '$e' | sudo tee '$to' >/dev/null"
        ok "The spare kernel is in the boot menu."
    done
    return 0
}

_hardware_boot_menu() {
    [[ -f /boot/grub/grub.cfg ]] || sudo test -f /boot/grub/grub.cfg 2>/dev/null || return 0
    log "Boot menu..."
    run_sh "sudo grub-mkconfig -o /boot/grub/grub.cfg.new >/dev/null 2>&1 && sudo grep -q menuentry /boot/grub/grub.cfg.new && sudo mv /boot/grub/grub.cfg.new /boot/grub/grub.cfg" \
        || warn "The boot menu could not be written again. The one you had is untouched."
}

_hardware_parts() {
    local name why list=()
    # The binary this stage has just put in place, or the one in the folder on a dry run.
    while IFS=$'\t' read -r name why; do
        list+=("$name"); log "$name - $why"
    done < <(bash "$SUDOSOC_ROOT/bin/sudosoc-hardware" packages)
    (( ${#list[@]} )) || { log "Nothing in this machine needs a driver of its own."; return 0; }
    case " ${list[*]} " in *" intel-ucode "*|*" amd-ucode "*)
        pkg_installed intel-ucode || pkg_installed amd-ucode || HARDWARE_REBOOT_MENU=1 ;;
    esac
    # Two programs for the same job stop each other.
    if pkg_installed tuned-ppd || pkg_installed tlp; then
        mapfile -t list < <(printf '%s\n' "${list[@]}" | grep -vx power-profiles-daemon)
        log "Power is looked after by another program already; that stays."
    fi
    local fresh=0
    [[ " ${list[*]} " == *" nvidia-open-dkms "* ]] && ! pkg_installed nvidia-open-dkms && fresh=1
    pac_install "${list[@]}"
    [[ "${DRY_RUN:-0}" == "1" ]] && return 0

    pkg_installed power-profiles-daemon && enable_service power-profiles-daemon.service
    # Saving by itself when the battery runs low; what you choose in Settings wins.
    if [[ "$(bash "$SUDOSOC_ROOT/bin/sudosoc-hardware" status | sed -n 's/^laptop=//p')" == yes && ! -e /etc/xdg/powerdevilrc ]]; then
        write_root_file /etc/xdg/powerdevilrc <<'EOS'
[BatteryManagement]
BatteryLowLevel=20

[LowBattery][Performance]
PowerProfile=power-saver
EOS
    fi
    pkg_installed switcheroo-control && enable_service switcheroo-control.service
    if pkg_installed nvidia-utils; then
        local s
        # What was on the card comes back after sleep.
        for s in nvidia-suspend nvidia-hibernate nvidia-resume; do
            [[ -f "/usr/lib/systemd/system/$s.service" ]] && enable_service "$s.service"
        done
        if (( fresh )); then
            if sudo dkms status 2>/dev/null | grep -qi 'nvidia.*installed'; then ok "The NVIDIA driver is built. It is used from the next start."
            else warn "The NVIDIA driver was installed but not built. See: sudo dkms status"; fi
        fi
    fi
    if [[ "$(bash "$SUDOSOC_ROOT/bin/sudosoc-hardware" status | sed -n 's/^nvidia=//p')" == old && "${IS_VM:-0}" != 1 ]]; then
        warn "This NVIDIA card is older than the driver in Arch supports. The open nouveau driver stays in use."
    fi
    return 0
}

# When memory runs out, Linux by itself moves pages about until the machine
# stands still for minutes. Part of the memory is kept compressed instead,
# and what is left over is decided early: one program closes, not all.
_hardware_memory() {
    log "Memory..."
    pac_install zram-generator
    if [[ ! -e /etc/systemd/zram-generator.conf ]] || grep -q SUDOSOC /etc/systemd/zram-generator.conf; then
        write_root_file /etc/systemd/zram-generator.conf <<'EOS'
# SUDOSOC: a part of the memory that is kept compressed.
[zram0]
zram-size = min(ram / 2, 8192)
compression-algorithm = zstd
swap-priority = 100
EOS
    else
        log "You have a zram-generator.conf of your own; it stays."
    fi
    write_root_file /etc/sysctl.d/90-sudosoc-memory.conf <<'EOS'
# SUDOSOC: compressed memory is fast, so it may be used early, a page at a time.
vm.swappiness = 150
vm.page-cluster = 0
vm.watermark_scale_factor = 125
EOS
    # The kernel's own compression would do the same work twice.
    write_root_file /etc/tmpfiles.d/sudosoc-memory.conf <<'EOS'
w- /sys/module/zswap/parameters/enabled - - - - N
EOS
    # Only programs can be chosen; never the desktop around them.
    write_root_file /etc/systemd/user/app.slice.d/50-sudosoc.conf <<'EOS'
[Slice]
ManagedOOMMemoryPressure=kill
ManagedOOMMemoryPressureLimit=60%
ManagedOOMSwap=kill
EOS
    write_root_file /etc/systemd/oomd.conf.d/50-sudosoc.conf <<'EOS'
[OOM]
DefaultMemoryPressureDurationSec=20s
SwapUsedLimit=80%
EOS
    enable_service systemd-oomd.service
    write_root_file /etc/systemd/user/sudosoc-memory-watch.service <<'EOS'
[Unit]
Description=Says so when a program was closed because the memory was full
PartOf=graphical-session.target
After=graphical-session.target

[Service]
ExecStart=/usr/lib/sudosoc/memory-watch
Restart=on-failure
RestartSec=30

[Install]
WantedBy=graphical-session.target
EOS
    run sudo systemctl --global enable sudosoc-memory-watch.service || true
}

# What "a minute later" on the Start-up page is made of.
_hardware_later() {
    write_root_file /etc/systemd/system/sudosoc-later@.timer <<'EOS'
[Unit]
Description=Starts %i a minute after the machine did

[Timer]
OnBootSec=60
Unit=%i.service

[Install]
WantedBy=timers.target
EOS
    run sudo install -d -m 755 /usr/lib/systemd/system-sleep
    write_root_file /usr/lib/systemd/system-sleep/sudosoc <<'EOS'
#!/bin/sh
# SUDOSOC: a machine that has come back from hibernating once is known to.
[ "$1" = post ] && [ "$2" = hibernate ] && exec /usr/local/bin/sudosoc-hibernate woke
exit 0
EOS
    run sudo chmod 755 /usr/lib/systemd/system-sleep/sudosoc
}

_hardware_history() {
    log "The book of changes..."
    pac_install git
    run sudo install -d -m 755 /etc/pacman.d/hooks
    write_root_file /etc/pacman.d/hooks/99-sudosoc-history.hook <<'EOS'
[Trigger]
Operation = Install
Operation = Upgrade
Operation = Remove
Type = Package
Target = *

[Action]
Description = Writing down what changed...
When = PostTransaction
Exec = /bin/sh -c '/usr/local/bin/sudosoc-history hook || true'
EOS
    write_root_file /etc/systemd/system/sudosoc-history.service <<'EOS'
[Unit]
Description=Writes down settings that changed under /etc

[Service]
Type=oneshot
ExecStart=/usr/local/bin/sudosoc-history look
Nice=15
IOSchedulingClass=idle
EOS
    write_root_file /etc/systemd/system/sudosoc-history.timer <<'EOS'
[Unit]
Description=Looks for changed settings every hour

[Timer]
OnBootSec=5min
OnUnitActiveSec=1h
AccuracySec=5min

[Install]
WantedBy=timers.target
EOS
    enable_service sudosoc-history.timer
    [[ "${DRY_RUN:-0}" == "1" ]] || sudo /usr/local/bin/sudosoc-history look >/dev/null || warn "The book of changes could not be started."
}
