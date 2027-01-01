#!/usr/bin/env bash
# SUDOSOC ARCH OS - shared helpers for every installer module.
# Sourced by install.sh; not meant to be executed on its own.

# ---------------------------------------------------------------- palette ---
C_RESET=$'\033[0m'
C_BOLD=$'\033[1m'
C_DIM=$'\033[2m'
C_OFFWHITE=$'\033[38;2;232;230;227m'
C_LIGHTGRAY=$'\033[38;2;138;138;138m'
C_BLOOD=$'\033[38;2;139;26;38m'
C_NAVY=$'\033[38;2;42;88;148m'
C_GREEN=$'\033[38;2;106;153;85m'
C_AMBER=$'\033[38;2;191;146;42m'

# --------------------------------------------------------------- logging ---
_stamp() { date '+%H:%M:%S'; }

log()  { printf '%s[%s]%s %s\n'      "$C_LIGHTGRAY" "$(_stamp)" "$C_RESET" "$*"; }
# ASCII markers only: the Linux console font has no guaranteed glyphs for
# check marks, and a missing glyph shows as a box in the middle of a log.
ok()   { printf '%s[%s]%s %s[ok]%s %s\n' "$C_LIGHTGRAY" "$(_stamp)" "$C_RESET" "$C_GREEN" "$C_RESET" "$*"; }
warn() { printf '%s[%s]%s %s[!]%s  %s\n' "$C_LIGHTGRAY" "$(_stamp)" "$C_RESET" "$C_AMBER" "$C_RESET" "$*" >&2; }
err()  { printf '%s[%s]%s %s[x]%s  %s\n' "$C_LIGHTGRAY" "$(_stamp)" "$C_RESET" "$C_BLOOD" "$C_RESET" "$*" >&2; }
die()  { err "$*"; exit 1; }

step() {
    printf '\n%s%s%s\n' "$C_NAVY$C_BOLD" "-- $* ---------------------------------------------" "$C_RESET"
}

banner() {
    printf '%s' "$C_BLOOD$C_BOLD"
    cat <<'ASCII'
   ____  _   _ ____   ___  ____   ___   ____
  / ___|| | | |  _ \ / _ \/ ___| / _ \ / ___|
  \___ \| | | | | | | | | \___ \| | | | |
   ___) | |_| | |_| | |_| |___) | |_| | |___
  |____/ \___/|____/ \___/|____/ \___/ \____|
ASCII
    printf '%s' "$C_RESET"
    printf '  %sARCH OS%s  %s- Linux, Windows and Android on one system%s\n\n' \
        "$C_OFFWHITE$C_BOLD" "$C_RESET" "$C_LIGHTGRAY" "$C_RESET"
}

# ------------------------------------------------------------- execution ---
# run <cmd...>  - echo the command, then run it unless DRY_RUN=1.
run() {
    printf '    %s$ %s%s\n' "$C_DIM" "$*" "$C_RESET"
    [[ "${DRY_RUN:-0}" == "1" ]] && return 0
    "$@"
}

# run_sh <string> - same, for a command that genuinely needs a shell.
run_sh() {
    printf '    %s$ %s%s\n' "$C_DIM" "$1" "$C_RESET"
    [[ "${DRY_RUN:-0}" == "1" ]] && return 0
    bash -c "$1"
}

have_cmd() { command -v "$1" >/dev/null 2>&1; }

# ---------------------------------------------------------------- prompts ---
# ask_yn <question> <default y|n>
ask_yn() {
    local q="$1" def="${2:-y}" reply hint
    [[ "${ASSUME_YES:-0}" == "1" ]] && return 0
    [[ "$def" == "y" ]] && hint="[Y/n]" || hint="[y/N]"
    while true; do
        printf '%s?%s %s %s%s%s ' "$C_NAVY" "$C_RESET" "$q" "$C_LIGHTGRAY" "$hint" "$C_RESET"
        read -r reply </dev/tty || reply=""
        reply="${reply:-$def}"
        case "${reply,,}" in
            # Arabic answers are accepted as input; all output is English.
            y|yes|ن|نعم|ا|اه) return 0 ;;
            n|no|لا)          return 1 ;;
            *) warn "Type y or n." ;;
        esac
    done
}

# ask_choice <varname> <prompt> <key:label>...
# Writes the chosen key into the named variable. First option is the default.
ask_choice() {
    local __out="$1" prompt="$2"; shift 2
    local opts=("$@") i key label reply
    local default_key="${opts[0]%%:*}"

    if [[ "${ASSUME_YES:-0}" == "1" ]]; then
        printf -v "$__out" '%s' "$default_key"
        return 0
    fi

    printf '\n%s%s%s\n' "$C_OFFWHITE$C_BOLD" "$prompt" "$C_RESET"
    for i in "${!opts[@]}"; do
        key="${opts[$i]%%:*}"; label="${opts[$i]#*:}"
        if (( i == 0 )); then
            printf '  %s%d)%s %s %s(%s)%s\n' "$C_NAVY" "$((i+1))" "$C_RESET" "$label" \
                "$C_LIGHTGRAY" "default" "$C_RESET"
        else
            printf '  %s%d)%s %s\n' "$C_NAVY" "$((i+1))" "$C_RESET" "$label"
        fi
    done

    while true; do
        printf '%s?%s %s %s[1-%d]%s ' "$C_NAVY" "$C_RESET" \
            "Pick a number" "$C_LIGHTGRAY" "${#opts[@]}" "$C_RESET"
        read -r reply </dev/tty || reply=""
        [[ -z "$reply" ]] && { printf -v "$__out" '%s' "$default_key"; return 0; }
        if [[ "$reply" =~ ^[0-9]+$ ]] && (( reply >= 1 && reply <= ${#opts[@]} )); then
            printf -v "$__out" '%s' "${opts[$((reply-1))]%%:*}"
            return 0
        fi
        warn "Not a valid number."
    done
}

# --------------------------------------------------------------- packages ---
pkg_installed() { pacman -Qq "$1" >/dev/null 2>&1; }

# Does this package exist at all? Prints: repo | aur | missing
pkg_source() {
    if pacman -Si "$1" >/dev/null 2>&1; then echo repo
    elif [[ -n "${AUR_HELPER:-}" ]] && have_cmd "$AUR_HELPER" && "$AUR_HELPER" -Si "$1" >/dev/null 2>&1; then echo aur
    else echo missing
    fi
}

# Drop packages that no longer exist, so one renamed or removed package
# cannot abort the whole install. Prints the survivors.
_filter_existing() {
    local p out=()
    for p in "$@"; do
        if pacman -Si "$p" >/dev/null 2>&1; then
            out+=("$p")
        else
            warn "Not in the repositories, skipped: $p"
        fi
    done
    printf '%s\n' "${out[@]:-}"
}

# pac_install <pkg...> - official repos, skips what is already there.
pac_install() {
    local want=() p
    for p in "$@"; do pkg_installed "$p" || want+=("$p"); done
    if (( ${#want[@]} == 0 )); then
        log "Already installed: $*"
        return 0
    fi
    if [[ "${DRY_RUN:-0}" != "1" ]]; then
        mapfile -t want < <(_filter_existing "${want[@]}")
        want=("${want[@]/#/}")
        [[ -z "${want[0]:-}" ]] && return 0
    fi
    run sudo pacman -S --needed --noconfirm "${want[@]}" \
        || warn "pacman failed for: ${want[*]}"
    return 0
}

# aur_install <pkg...> - AUR / BlackArch via the detected helper.
aur_install() {
    local want=() p
    [[ -z "${AUR_HELPER:-}" ]] && {
        warn "No AUR helper, skipped: $*"; return 1; }
    for p in "$@"; do pkg_installed "$p" || want+=("$p"); done
    if (( ${#want[@]} == 0 )); then
        log "Already installed: $*"
        return 0
    fi
    run "$AUR_HELPER" -S --needed --noconfirm "${want[@]}"
}

# Install, trying the official repos first and falling back to the AUR.
smart_install() {
    local p repo_pkgs=() aur_pkgs=()
    for p in "$@"; do
        pkg_installed "$p" && continue
        case "$(pkg_source "$p")" in
            repo) repo_pkgs+=("$p") ;;
            aur)  aur_pkgs+=("$p") ;;
            *)    warn "Package not found: $p" ;;
        esac
    done
    if (( ${#repo_pkgs[@]} )); then
        run sudo pacman -S --needed --noconfirm "${repo_pkgs[@]}" \
            || warn "pacman failed for: ${repo_pkgs[*]}"
    fi
    (( ${#aur_pkgs[@]} )) && { aur_install "${aur_pkgs[@]}" || true; }
    return 0
}

enable_service() {
    run sudo systemctl enable "$1" \
        || warn "Could not enable service: $1"
    return 0
}

# One hand on the network. archinstall can leave systemd-networkd (and iwd) in
# charge, and NetworkManager beside them takes the same cable, loses it and takes
# it again all day; the service that waits for networkd fails at every start.
# Someone who wrote rules of his own for networkd means it, and is left alone.
one_network_manager() {
    systemctl is-enabled --quiet NetworkManager.service 2>/dev/null || return 0
    local u found=0 own
    for u in systemd-networkd.service systemd-networkd.socket systemd-networkd-wait-online.service dhcpcd.service iwd.service; do
        systemctl is-enabled --quiet "$u" 2>/dev/null && found=1
    done
    (( found )) || return 0
    own="$(find /etc/systemd/network -type f ! -name '20-ethernet.network' ! -name '20-wlan.network' ! -name '20-wwan.network' ! -name '20-wired.network' ! -name '20-wireless.network' 2>/dev/null | head -n1)"
    if [[ -n "$own" ]]; then
        warn "systemd-networkd and NetworkManager are both on, and $own is yours. Turn one of them off, or they take the network from each other."
        return 0
    fi
    log "Two programs manage the network. NetworkManager stays."
    for u in systemd-networkd-wait-online.service systemd-networkd.socket systemd-networkd-varlink.socket systemd-networkd.service dhcpcd.service iwd.service; do
        systemctl is-enabled --quiet "$u" 2>/dev/null || systemctl is-active --quiet "$u" 2>/dev/null || continue
        run sudo systemctl disable --now "$u" || true
    done
    run sudo systemctl reset-failed systemd-networkd-wait-online.service 2>/dev/null || true
    return 0
}

# Write a root-owned file from stdin.
write_root_file() {
    local path="$1"
    printf '    %s> %s%s\n' "$C_DIM" "$path" "$C_RESET"
    if [[ "${DRY_RUN:-0}" == "1" ]]; then cat >/dev/null; return 0; fi
    sudo install -d -m 755 "$(dirname "$path")"
    sudo tee "$path" >/dev/null
}

# ---------------------------------------------------------------------------
# Install log and resume state
#
# Both live under the user's state directory, so none of this needs root to
# work. A copy of the log is handed to /var/log at the end for the sake of
# anyone looking at the machine rather than at your home directory.
# ---------------------------------------------------------------------------

SUDOSOC_STATE_DIR="${XDG_STATE_HOME:-$HOME/.local/state}/sudosoc"
SUDOSOC_STAGES_FILE="$SUDOSOC_STATE_DIR/stages-done"
SUDOSOC_SYS_LOG="/var/log/sudosoc-install.log"
SUDOSOC_LOG=""

start_logging() {
    [[ "${DRY_RUN:-0}" == "1" ]] && return 0
    mkdir -p "$SUDOSOC_STATE_DIR" 2>/dev/null || return 0
    SUDOSOC_LOG="$SUDOSOC_STATE_DIR/install-$(date +%Y%m%d-%H%M%S).log"
    : >"$SUDOSOC_LOG" 2>/dev/null || { SUDOSOC_LOG=""; return 0; }

    # Colour stays on the terminal and is stripped from the file: escape
    # codes make a log that is unpleasant to read and awkward to grep.
    exec > >(tee >(sed -u 's/\x1b\[[0-9;]*[a-zA-Z]//g' >>"$SUDOSOC_LOG")) 2>&1

    # A run that dies part way is exactly the run whose log matters, so
    # close it on the way out however the script ends.
    trap finish_logging EXIT
}

SUDOSOC_LOG_CLOSED=0

finish_logging() {
    [[ -z "$SUDOSOC_LOG" || "$SUDOSOC_LOG_CLOSED" == "1" ]] && return 0
    SUDOSOC_LOG_CLOSED=1
    # tee runs in its own process; without this the shell can exit out from
    # under it and lose the closing lines.
    sleep 0.3
    local copied=0
    if sudo tee -a "$SUDOSOC_SYS_LOG" <"$SUDOSOC_LOG" >/dev/null 2>&1; then
        copied=1
        sudo chmod 640 "$SUDOSOC_SYS_LOG" 2>/dev/null
    fi
    printf '\n  %sLog:%s %s\n' "$C_LIGHTGRAY" "$C_RESET" "$SUDOSOC_LOG"
    # Go by whether the copy worked, not by whether this user can read the
    # result: the file is root-owned 0640, so -r is false for the very
    # person who just wrote it.
    [[ "$copied" == "1" ]] && \
        printf '  %s    %s %s\n' "$C_LIGHTGRAY" "$C_RESET" "$SUDOSOC_SYS_LOG"
    return 0
}

stage_done() {
    [[ -r "$SUDOSOC_STAGES_FILE" ]] && grep -qx "$1" "$SUDOSOC_STAGES_FILE" 2>/dev/null
}

mark_stage() {
    mkdir -p "$SUDOSOC_STATE_DIR" 2>/dev/null || return 0
    stage_done "$1" || echo "$1" >>"$SUDOSOC_STAGES_FILE" 2>/dev/null
    return 0
}

clear_stages() {
    : >"$SUDOSOC_STAGES_FILE" 2>/dev/null || true
    return 0
}

stages_done_count() {
    [[ -r "$SUDOSOC_STAGES_FILE" ]] && grep -c . "$SUDOSOC_STAGES_FILE" 2>/dev/null || echo 0
}

# ---------------------------------------------------------------------------
# Kernel command line
#
# Both the hardening stage (lsm= for AppArmor) and branding (splash for
# Plymouth) have to put parameters in front of the kernel, and getting the
# boot loader wrong is the one mistake here that costs you a working
# machine. One implementation, backed up before it writes, idempotent, and
# honest when it cannot tell what the boot loader is.
# ---------------------------------------------------------------------------

# kernel_cmdline_add "<params>" "<marker>"
#   params  what to append
#   marker  a string that is already there if this was done before
kernel_cmdline_add() {
    local params="$1" marker="$2"

    if [[ -r /proc/cmdline ]] && grep -qw -- "$marker" /proc/cmdline; then
        ok "Already on the kernel command line: $marker"
        return 0
    fi

    # A unified kernel image carries its options inside, whatever starts it.
    if grep -qsE '^[a-z_]+_uki=' /etc/mkinitcpio.d/*.preset; then _cmdline_uki_add "$params" "$marker"; fi
    if [[ -f /etc/default/grub ]] && have_cmd grub-mkconfig; then
        _cmdline_grub_add "$params" "$marker"
    elif have_cmd bootctl && sudo bootctl is-installed >/dev/null 2>&1; then
        _cmdline_sdboot_add "$params" "$marker"
    else
        warn "Could not tell which boot loader this is."
        warn "Add this to the kernel command line by hand, then reboot:"
        printf '    %s%s%s\n' "$C_DIM" "$params" "$C_RESET"
        return 1
    fi
}

_cmdline_grub_add() {
    local params="$1" marker="$2"
    if grep -qE -- "^GRUB_CMDLINE_LINUX(_DEFAULT)?=.*$marker" /etc/default/grub 2>/dev/null; then
        ok "GRUB already carries: $marker"
        return 0
    fi
    run sudo cp -n /etc/default/grub /etc/default/grub.sudosoc-backup || true
    run_sh "sudo sed -i 's|^\\(GRUB_CMDLINE_LINUX_DEFAULT=\"[^\"]*\\)\"|\\1 $params\"|' /etc/default/grub"
    run_sh "sudo sed -i \"s|^\\(GRUB_CMDLINE_LINUX_DEFAULT='[^']*\\)'|\\1 $params'|\" /etc/default/grub"
    if ! grep -qE -- "^GRUB_CMDLINE_LINUX(_DEFAULT)?=.*$marker" /etc/default/grub 2>/dev/null; then
        warn "The GRUB edit did not take - leaving /etc/default/grub alone."
        return 1
    fi
    run sudo grub-mkconfig -o /boot/grub/grub.cfg || {
        warn "grub-mkconfig failed - restoring the file it had."
        run sudo cp /etc/default/grub.sudosoc-backup /etc/default/grub
        return 1
    }
    ok "GRUB updated - takes effect after the next reboot."
}

_cmdline_uki_add() {
    local params="$1" marker="$2" f=/etc/kernel/cmdline
    [[ -s "$f" ]] || run_sh "tr ' ' '\\n' </proc/cmdline | grep -vE '^(BOOT_IMAGE|initrd)=' | tr '\\n' ' ' | sed 's/ *\$/\\n/' | sudo tee '$f' >/dev/null"
    if grep -q -- "$marker" "$f" 2>/dev/null; then return 0; fi
    run sudo cp -n "$f" "$f.sudosoc-backup" || true
    run_sh "sudo sed -i '1s|\$| $params|' '$f'"
    run sudo mkinitcpio -P || warn "The kernel image was not rebuilt. Run: sudo mkinitcpio -P"
}

_cmdline_sdboot_add() {
    local params="$1" marker="$2" entry changed=0
    shopt -s nullglob
    for entry in /boot/loader/entries/*.conf /efi/loader/entries/*.conf; do
        grep -q '^options' "$entry" 2>/dev/null || continue
        grep -q -- "$marker" "$entry" 2>/dev/null && continue
        run sudo cp -n "$entry" "${entry}.sudosoc-backup" || true
        run_sh "sudo sed -i 's|^options \\(.*\\)\$|options \\1 $params|' '$entry'"
        changed=$((changed + 1))
    done
    shopt -u nullglob

    if [[ -f /etc/kernel/cmdline ]] && ! grep -q -- "$marker" /etc/kernel/cmdline; then
        run sudo cp -n /etc/kernel/cmdline /etc/kernel/cmdline.sudosoc-backup || true
        run_sh "sudo sed -i 's|\$| $params|' /etc/kernel/cmdline"
        changed=$((changed + 1))
    fi

    if [[ "$changed" -gt 0 ]]; then
        ok "systemd-boot updated ($changed entries) - takes effect after a reboot."
    else
        warn "No systemd-boot entry could be updated. Add by hand and reboot:"
        printf '    %s%s%s\n' "$C_DIM" "$params" "$C_RESET"
        return 1
    fi
}

# What our windows share, and the password prompt.
install_common_code() {
    run sudo install -d -m 755 /usr/lib/sudosoc
    run_sh "sudo install -m 755 '$SUDOSOC_ROOT'/apps/common/*.py /usr/lib/sudosoc/"
    run sudo install -m 644 "$SUDOSOC_ROOT/apps/common/toolbox.json" /usr/lib/sudosoc/toolbox.json
    run sudo install -m 755 "$SUDOSOC_ROOT/apps/common/askpass.py" /usr/lib/sudosoc/sudosoc-askpass
}

# install_window_command NAME FILE [WORDS] - a command that starts one of our windows.
# Detached: a window should not hold the terminal it was started from, nor go
# when that closes. What it prints goes to a log; --debug keeps it in front, and
# so does a first word listed in WORDS, for what a program only has to answer.
install_window_command() {
    write_root_file "/usr/local/bin/sudosoc-$1" <<EOS
#!/usr/bin/env bash
APP=$2 NAME=$1 WORDS=" ${3:-} -h --help "
EOS
    [[ "${DRY_RUN:-0}" == "1" ]] && return 0
    sudo tee -a "/usr/local/bin/sudosoc-$1" >/dev/null <<'EOS'
if [[ "${1:-}" == "--debug" ]]; then shift; exec python3 "$APP" "$@"; fi
if [[ -n "${1:-}" && "$WORDS" == *" $1 "* ]]; then exec python3 "$APP" "$@"; fi
log_dir="${XDG_STATE_HOME:-$HOME/.local/state}/sudosoc"; mkdir -p "$log_dir"
log="$log_dir/$NAME.log"
setsid python3 "$APP" "$@" >>"$log" 2>&1 </dev/null &
pid=$!; disown "$pid" 2>/dev/null || true
sleep 0.6
# Exiting at once is also what it does after handing what you asked for to a
# window that is already open; only a failure is worth a word.
if ! kill -0 "$pid" 2>/dev/null && ! wait "$pid"; then
    echo "It exited at once. Last lines of $log:" >&2
    tail -n 15 "$log" >&2; exit 1
fi
EOS
    run sudo chmod 755 "/usr/local/bin/sudosoc-$1"
}

# ---------------------------------------------------------------------------
# The identity: the drawing code, the palettes and what our own windows share.
# Two stages need it - Arsenal and the settings stage - and either can be run
# alone, so it is installed by whichever comes first.
# ---------------------------------------------------------------------------
install_identity_code() {
    [[ "${_IDENTITY_DONE:-0}" == "1" ]] && return 0
    local b="$SUDOSOC_ROOT/branding" f
    run sudo install -d -m 755 /usr/lib/sudosoc/identity/icons /usr/lib/sudosoc/boot/styles \
        /usr/share/sudosoc/themes /usr/share/sudosoc/wallpapers
    run_sh "sudo install -m 644 '$b'/identity/*.py /usr/lib/sudosoc/identity/"
    run sudo install -m 644 "$b"/identity/icons/*.json /usr/lib/sudosoc/identity/icons/
    run sudo install -m 644 "$b"/boot/make-boot.py /usr/lib/sudosoc/boot/
    run sudo install -m 644 "$b"/boot/styles/*.script /usr/lib/sudosoc/boot/styles/
    run sudo install -m 644 "$SUDOSOC_ROOT/apps/common/sudosoc_skin.py" /usr/lib/sudosoc/
    run sudo install -d -m 755 /usr/lib/sudosoc/looks
    run_sh "sudo install -m 644 '$b'/looks/* /usr/lib/sudosoc/looks/"
    [[ ! -d /usr/share/sudosoc/shell ]] || run sudo rm -r -- /usr/share/sudosoc/shell
    run sudo cp -rT "$b/shell" /usr/share/sudosoc/shell
    # Palettes that no longer ship must not linger in the list.
    run_sh "sudo find /usr/share/sudosoc/themes -maxdepth 1 -name '*.json' -delete"
    run_sh "sudo install -m 644 '$SUDOSOC_ROOT'/themes/*.json /usr/share/sudosoc/themes/"
    run_sh "sudo install -m 644 '$b'/wallpapers/*.jpg /usr/share/sudosoc/wallpapers/"

    run sudo install -d -m 755 /usr/share/fonts/sudosoc
    run_sh "sudo install -m 644 '$b'/fonts/* /usr/share/fonts/sudosoc/"
    run sudo fc-cache -f || true

    # The mark, for anything that asks for an icon called "sudosoc".
    run sudo install -d -m 755 /usr/share/icons/hicolor/scalable/apps
    if [[ "${DRY_RUN:-0}" != "1" ]]; then
        python3 - "$b/identity" <<'PY' | sudo tee /usr/share/icons/hicolor/scalable/apps/sudosoc.svg /usr/share/sudosoc/logo.svg >/dev/null
import sys
sys.path.insert(0, sys.argv[1])
from core import load, mark_svg
print(mark_svg(load()["colors"], 256), end="")
PY
    fi
    # What is installed, and where it came from: "sudosoc version" and
    # "sudosoc upgrade" read these.
    run_sh "printf '%s\\n' '$SUDOSOC_VERSION' | sudo tee /usr/share/sudosoc/version >/dev/null"
    run sudo install -m 644 "$SUDOSOC_ROOT/CHANGELOG.md" /usr/share/sudosoc/CHANGELOG.md
    run_sh "printf '%s\\n' '$SUDOSOC_ROOT' | sudo tee /usr/share/sudosoc/source >/dev/null"
    run sudo install -d -m 755 /usr/share/sudosoc/templates
    run_sh "sudo install -m 644 '$SUDOSOC_ROOT'/branding/menus/templates/files/* /usr/share/sudosoc/templates/"
    _IDENTITY_DONE=1
}
