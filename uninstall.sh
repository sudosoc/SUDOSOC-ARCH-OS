#!/usr/bin/env bash
#
# SUDOSOC ARCH OS - uninstaller
#
# Shows what it would remove and removes nothing. Pass --yes to go ahead.
#
#     ./uninstall.sh              list what is there
#     ./uninstall.sh --yes        remove it
#     ./uninstall.sh --yes --packages   remove the packages too
#
# Packages are left alone unless asked for, and even then the list is
# printed first: Wine, Waydroid and the security tools are ordinary Arch
# packages that you may well want to keep using without SUDOSOC around
# them, and some of them pull in things other software depends on.

set -uo pipefail

APPLY=0
WITH_PACKAGES=0

for arg in "$@"; do
    case "$arg" in
        --yes|-y)    APPLY=1 ;;
        --packages)  WITH_PACKAGES=1 ;;
        --help|-h)
            sed -n '3,15p' "$0" | sed 's/^# \?//'
            exit 0 ;;
        *) echo "Unknown option: $arg" >&2; exit 2 ;;
    esac
done

C_G=$'\033[0;32m'; C_A=$'\033[0;33m'; C_R=$'\033[0;31m'
C_D=$'\033[2m';    C_B=$'\033[1m';    C_N=$'\033[0m'

FOUND=0
REMOVED=0

head()  { printf '\n%s-- %s %s%s\n' "$C_B" "$1" "$(printf '%.0s-' {1..40})" "$C_N"; }
item()  { printf '  %s%s\n' "$C_D" "$1$C_N"; }
act()   { printf '  %s->%s %s\n' "$C_A" "$C_N" "$1"; }
gone()  { printf '  %s[x]%s %s\n' "$C_G" "$C_N" "$1"; }
keep()  { printf '  %s[-]%s %s\n' "$C_D" "$C_N" "$1"; }

# --------------------------------------------------------------------------

# Files SUDOSOC created. A path that is not there is not mentioned, so the
# listing reflects this machine rather than the full catalogue.
FILES=(
    /usr/local/bin/sudosoc
    /usr/share/bash-completion/completions/sudosoc
    /usr/local/bin/sudosoc-arsenal
    /usr/local/bin/sudosoc-android
    /usr/local/bin/sudosoc-run-exe
    /usr/local/bin/sudosoc-mode
    /usr/local/bin/sudosoc-settings
    /usr/local/bin/sudosoc-theme
    /usr/local/bin/build-splash
    /usr/local/bin/sudosoc-doctor
    /usr/local/bin/sudosoc-snapshot
    /usr/local/bin/sudosoc-update
    /usr/local/bin/sudosoc-share
    /usr/local/bin/sudosoc-hardware
    /usr/local/bin/sudosoc-hibernate
    /usr/local/bin/sudosoc-startup
    /usr/local/bin/sudosoc-history
    /etc/grub.d/11_sudosoc
    /etc/systemd/zram-generator.conf
    /etc/sysctl.d/90-sudosoc-memory.conf
    /etc/tmpfiles.d/sudosoc-memory.conf
    /etc/systemd/user/app.slice.d/50-sudosoc.conf
    /etc/systemd/oomd.conf.d/50-sudosoc.conf
    /etc/systemd/user/sudosoc-memory-watch.service
    /etc/systemd/user/graphical-session.target.wants/sudosoc-memory-watch.service
    /etc/systemd/system/sudosoc-later@.timer
    /etc/systemd/system/sudosoc-history.service
    /etc/systemd/system/sudosoc-history.timer
    /etc/systemd/system/timers.target.wants/sudosoc-history.timer
    /usr/lib/systemd/system-sleep/sudosoc
    /etc/pacman.d/hooks/99-sudosoc-history.hook
    /usr/local/bin/sudosoc-dock
    /usr/local/bin/sudosoc-bar
    /usr/local/bin/sudosoc-bar-state
    /usr/local/bin/sudosoc-menu
    /usr/local/bin/sudosoc-monitor
    /usr/share/applications/sudosoc-monitor.desktop
    /usr/local/share/applications/org.kde.plasma-systemmonitor.desktop
    /usr/share/plasma/plasmoids/com.sudosoc.drawer
    /usr/local/bin/konsole
    /usr/local/share/plasma/avatars
    /usr/local/bin/sudosoc-terminal
    /usr/local/bin/sudosoc-scope
    /usr/share/applications/sudosoc-terminal.desktop
    /usr/local/share/applications/org.kde.konsole.desktop
    /usr/local/bin/plasma-discover
    /usr/local/share/applications/org.kde.discover.desktop
    /usr/local/share/applications/org.kde.discover.urlhandler.desktop
    /usr/local/share/applications/org.kde.discover.flatpak.desktop
    /usr/local/share/applications/org.kde.discover.appstreampreview.desktop
    /etc/systemd/user/sudosoc-updates.service
    /etc/systemd/user/sudosoc-updates.timer
    /etc/systemd/user/timers.target.wants/sudosoc-updates.timer
    /usr/share/plasma/plasmoids/com.sudosoc.dockadd
    /usr/share/plasma/plasmoids/com.sudosoc.bar
    /usr/local/bin/sudosoc-open
    /usr/local/bin/sudosoc-inspect
    /usr/local/bin/sudosoc-welcome
    /usr/local/bin/systemsettings
    /usr/local/share/applications/systemsettings.desktop
    /usr/local/share/applications/org.kde.plasma.keyboard.desktop
    /usr/share/applications/sudosoc-welcome.desktop
    /etc/xdg/autostart/sudosoc-welcome.desktop
    /etc/xdg/dolphinrc
    /usr/share/kio/servicemenus/sudosoc-open.desktop
    /usr/share/kio/servicemenus/sudosoc-shared.desktop
    /usr/share/kio/servicemenus/sudosoc-security.desktop
    /usr/share/templates/sudosoc-note.desktop
    /usr/share/templates/sudosoc-python.desktop
    /usr/share/templates/sudosoc-shell.desktop
    /usr/share/templates/sudosoc-incident.desktop
    /etc/pacman.d/hooks/05-sudosoc-snapshot.hook
    /etc/pacman.d/hooks/90-sudosoc-bridges.hook
    /var/lib/sudosoc
    /usr/share/applications/sudosoc-settings.desktop
    /usr/share/plymouth/themes/sudosoc
    /usr/lib/sudosoc
    /usr/share/sudosoc
    /usr/share/applications/sudosoc-arsenal.desktop
    /usr/share/applications/sudosoc-run-exe.desktop
    /usr/share/applications/sudosoc-android-apk.desktop
    /etc/sudosoc
    /usr/share/sddm/themes/sudosoc
    /usr/local/bin/build-grub
    /boot/grub/themes/sudosoc
    /usr/share/plasma/desktoptheme/sudosoc
    /usr/share/plasma/shells/com.sudosoc.desktop
    /usr/share/plasma/look-and-feel/com.sudosoc.arch
    /usr/share/plasma/plasmoids/com.sudosoc.launcher
    /usr/share/aurorae/themes/SUDOSOC
    /usr/share/Kvantum/SUDOSOC
    /usr/share/icons/SUDOSOC
    /usr/share/icons/SUDOSOC-Blade
    /usr/share/icons/hicolor/scalable/apps/sudosoc.svg
    /usr/share/sounds/sudosoc
    /usr/share/fonts/sudosoc
    /etc/sddm.conf.d/10-sudosoc.conf
    /usr/share/plymouth/themes/sudosoc
    /etc/skel/.local/share/color-schemes/SUDOSOC.colors
    /etc/skel/.config/fastfetch
    /etc/systemd/system/sudosoc-mode.service
    /etc/sysctl.d/90-sudosoc-baseline.conf
    /etc/sysctl.d/95-sudosoc-mode.conf
    /etc/audit/rules.d/50-sudosoc-base.rules
    /etc/audit/rules.d/60-sudosoc-mode.rules
    /etc/ssh/sshd_config.d/99-sudosoc.conf
    /etc/modules-load.d/sudosoc-waydroid.conf
    /etc/modprobe.d/sudosoc-binder.conf
    /etc/tmpfiles.d/sudosoc-waydroid.conf
    /var/lib/sudosoc
    /etc/sudoers.d/zz-sudosoc-easy
    /etc/systemd/system/sudosoc-boot-look.service
    /usr/local/bin/sudosoc-access
    /usr/share/plasma/plasmoids/com.sudosoc.running
    /etc/xdg/networkmanagement.notifyrc
    /etc/xdg/kwinrc
    /etc/xdg/ksmserverrc
    /etc/os-release
    /etc/issue
)

# Backed-up originals: restored rather than deleted, so the machine goes
# back to what it was instead of merely losing what SUDOSOC added.
BACKUPS=(
    /etc/default/grub
    /etc/kernel/cmdline
    /etc/audit/auditd.conf
    /etc/pacman.d/mirrorlist
    /etc/mkinitcpio.conf
)

SERVICES=(sudosoc-mode.service)
ZONES=(sudosoc-locked sudosoc-lab)

PACKAGES=(
    wine wine-mono wine-gecko winetricks bottles
    waydroid python-pyclip
    firewalld apparmor audit plymouth
    nmap wireshark-qt masscan rustscan
    python-pyqt6 python-pyqt6-sip
)

# --------------------------------------------------------------------------

# The desktop has to let go of the look before its files disappear.
if [[ -x /usr/local/bin/sudosoc-theme && -d /usr/share/plasma/shells/com.sudosoc.desktop ]]; then
    head "Desktop"
    FOUND=$((FOUND + 1))
    if [[ "$APPLY" == "1" ]]; then
        /usr/local/bin/sudosoc-theme off >/dev/null 2>&1; gone "Plasma's own look and your previous panels are back"
    else
        act "give the desktop back to plain Plasma"
    fi
fi
shopt -s nullglob
FILES+=(/usr/share/kwin/effects/sudosoc_* /usr/share/wallpapers/SUDOSOC-* /usr/share/org.kde.syntax-highlighting/themes/sudosoc-*.theme /usr/share/color-schemes/SUDOSOC-*.colors)
shopt -u nullglob

# It has a file on the disk and a word in the boot menu; only it knows both.
if [[ -s /var/lib/sudosoc/hibernate && -x /usr/local/bin/sudosoc-hibernate ]]; then
    head "Hibernate"
    FOUND=$((FOUND + 1))
    if [[ "$APPLY" == "1" ]]; then sudo /usr/local/bin/sudosoc-hibernate off >/dev/null && gone "its file and boot option"
    else act "remove its file and boot option"; fi
fi

head "Files"
for f in "${FILES[@]}"; do
    [[ -e "$f" ]] || continue
    FOUND=$((FOUND + 1))
    if [[ "$f" == /etc/os-release ]]; then
        grep -q SUDOSOC "$f" 2>/dev/null || { keep "$f (not ours - left alone)"; continue; }
    fi
    if [[ "$f" == /etc/systemd/zram-generator.conf ]]; then
        grep -q SUDOSOC "$f" 2>/dev/null || { keep "$f (not ours - left alone)"; continue; }
    fi
    if [[ "$f" == /etc/issue ]]; then
        grep -q SUDOSOC "$f" 2>/dev/null || { keep "$f (not ours - left alone)"; continue; }
    fi
    if [[ "$APPLY" == "1" ]]; then
        sudo rm -rf -- "$f" && { gone "$f"; REMOVED=$((REMOVED + 1)); } \
            || printf '  %s[!]%s could not remove %s\n' "$C_R" "$C_N" "$f"
    else
        act "remove $f"
    fi
done
(( FOUND )) || item "nothing found"

head "Backed-up originals"
for b in "${BACKUPS[@]}"; do
    [[ -e "${b}.sudosoc-backup" ]] || continue
    FOUND=$((FOUND + 1))
    if [[ "$APPLY" == "1" ]]; then
        if sudo cp -- "${b}.sudosoc-backup" "$b"; then
            sudo rm -f -- "${b}.sudosoc-backup"
            gone "restored $b"
            # Putting mkinitcpio.conf back changes nothing until the
            # initramfs is built from it, and a stale one still carries
            # the plymouth hook.
            if [[ "$b" == /etc/default/grub ]] && command -v grub-mkconfig >/dev/null; then
                sudo grub-mkconfig -o /boot/grub/grub.cfg >/dev/null 2>&1 && gone "regenerated grub.cfg"
            fi
            if [[ "$b" == /etc/mkinitcpio.conf ]]; then
                sudo mkinitcpio -P >/dev/null 2>&1 \
                    && gone "rebuilt the initramfs" \
                    || printf '  %s[!]%s mkinitcpio failed - DO NOT REBOOT until it succeeds\n' "$C_R" "$C_N"
            fi
        else
            printf '  %s[!]%s could not restore %s\n' "$C_R" "$C_N" "$b"
        fi
    else
        act "restore $b from ${b}.sudosoc-backup"
        [[ "$b" == /etc/mkinitcpio.conf ]] && act "rebuild the initramfs"
    fi
done

head "Services"
for s in "${SERVICES[@]}"; do
    systemctl cat "$s" >/dev/null 2>&1 || continue
    FOUND=$((FOUND + 1))
    if [[ "$APPLY" == "1" ]]; then
        sudo systemctl disable --now "$s" >/dev/null 2>&1
        gone "disabled $s"
    else
        act "disable $s"
    fi
done
printf '  %sfirewalld, auditd and apparmor are left enabled - they are not ours to turn off.%s\n' \
    "$C_D" "$C_N"

head "Firewall zones"
if command -v firewall-cmd >/dev/null 2>&1 \
   && systemctl is-active --quiet firewalld 2>/dev/null; then
    current="$(sudo -n firewall-cmd --get-default-zone 2>/dev/null || echo '')"
    for z in "${ZONES[@]}"; do
        sudo -n firewall-cmd --permanent --get-zones 2>/dev/null \
            | tr ' ' '\n' | grep -qx "$z" || continue
        FOUND=$((FOUND + 1))
        if [[ "$APPLY" == "1" ]]; then
            # The default zone has to move first, or firewalld refuses to
            # delete the zone that is still in use.
            [[ "$current" == "$z" ]] && sudo firewall-cmd --set-default-zone=public >/dev/null 2>&1
            sudo firewall-cmd --permanent --delete-zone="$z" >/dev/null 2>&1 \
                && gone "deleted zone $z"
        else
            act "delete zone $z"
            [[ "$current" == "$z" ]] && act "set the default zone back to public"
        fi
    done
    [[ "$APPLY" == "1" ]] && sudo firewall-cmd --reload >/dev/null 2>&1
else
    item "firewalld is not running - nothing to undo"
fi

head "Kernel command line"
if grep -qs "lsm=.*apparmor" /etc/default/grub 2>/dev/null \
   && [[ ! -e /etc/default/grub.sudosoc-backup ]]; then
    FOUND=$((FOUND + 1))
    if [[ "$APPLY" == "1" ]]; then
        sudo sed -i 's/ lsm=landlock,lockdown,yama,integrity,apparmor,bpf//; s/ audit=1 audit_backlog_limit=8192//' \
            /etc/default/grub && gone "removed the SUDOSOC parameters from /etc/default/grub"
        sudo grub-mkconfig -o /boot/grub/grub.cfg >/dev/null 2>&1 \
            && gone "regenerated grub.cfg"
    else
        act "strip lsm= and audit= from /etc/default/grub, then regenerate grub.cfg"
    fi
else
    item "nothing to undo here (or the backup above covers it)"
fi

head "Per-user files"
for d in "$HOME/.config/fastfetch/sudosoc.txt" \
         "$HOME/.config/fastfetch/config.jsonc" \
         "${XDG_STATE_HOME:-$HOME/.local/state}/sudosoc"; do
    [[ -e "$d" ]] || continue
    FOUND=$((FOUND + 1))
    if [[ "$APPLY" == "1" ]]; then
        rm -rf -- "$d" && gone "$d"
    else
        act "remove $d"
    fi
done
printf '  %sYour Wine prefix (~/.wine) and anything installed into it is left alone.%s\n' \
    "$C_D" "$C_N"

head "Packages"
if [[ "$WITH_PACKAGES" != "1" ]]; then
    item "left alone - pass --packages to include them"
    item "they are ordinary Arch packages and stay useful without SUDOSOC"
else
    present=()
    for p in "${PACKAGES[@]}"; do
        pacman -Qq "$p" >/dev/null 2>&1 && present+=("$p")
    done
    if (( ${#present[@]} == 0 )); then
        item "none of them are installed"
    elif [[ "$APPLY" == "1" ]]; then
        printf '  removing: %s\n' "${present[*]}"
        sudo pacman -Rns --noconfirm "${present[@]}" \
            && gone "${#present[@]} packages removed" \
            || printf '  %s[!]%s pacman refused - most likely something still depends on one of them\n' \
                 "$C_R" "$C_N"
    else
        act "remove ${#present[@]} packages: ${present[*]}"
    fi
fi

# --------------------------------------------------------------------------

echo
if [[ "$APPLY" == "1" ]]; then
    printf '%s  Removed %s items.%s\n' "$C_G" "$REMOVED" "$C_N"
    printf '  Reboot to drop the kernel parameters and finish.\n\n'
else
    printf '%s  Nothing was removed.%s\n' "$C_A" "$C_N"
    printf '  To go ahead:            ./uninstall.sh --yes\n'
    printf '  Including the packages: ./uninstall.sh --yes --packages\n\n'
fi
