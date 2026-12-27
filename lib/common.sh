#!/usr/bin/env bash
# SUDOSOC ARCH OS — shared helpers for every installer module.
# Sourced by install.sh; not meant to be executed on its own.

# ---------------------------------------------------------------- palette ---
# Brand colours as 24-bit terminal escapes.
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
ok()   { printf '%s[%s]%s %s✔%s %s\n' "$C_LIGHTGRAY" "$(_stamp)" "$C_RESET" "$C_GREEN" "$C_RESET" "$*"; }
warn() { printf '%s[%s]%s %s!%s %s\n' "$C_LIGHTGRAY" "$(_stamp)" "$C_RESET" "$C_AMBER" "$C_RESET" "$*" >&2; }
err()  { printf '%s[%s]%s %s✘%s %s\n' "$C_LIGHTGRAY" "$(_stamp)" "$C_RESET" "$C_BLOOD" "$C_RESET" "$*" >&2; }
die()  { err "$*"; exit 1; }

step() {
    printf '\n%s%s%s\n' "$C_NAVY$C_BOLD" "── $* ───────────────────────────────────────────" "$C_RESET"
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
    printf '  %sARCH OS%s  %s— Linux, Windows and Android on one system%s\n\n' \
        "$C_OFFWHITE$C_BOLD" "$C_RESET" "$C_LIGHTGRAY" "$C_RESET"
}

# ------------------------------------------------------------- execution ---
# run <cmd...>  — echo the command, then run it unless DRY_RUN=1.
run() {
    printf '    %s$ %s%s\n' "$C_DIM" "$*" "$C_RESET"
    [[ "${DRY_RUN:-0}" == "1" ]] && return 0
    "$@"
}

# run_sh <string> — same, for a command that genuinely needs a shell.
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
            y|yes|ن|نعم|ا|اه) return 0 ;;
            n|no|لا)          return 1 ;;
            *) warn "اكتب y أو n." ;;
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
            printf '  %s%d)%s %s %s(افتراضي)%s\n' "$C_NAVY" "$((i+1))" "$C_RESET" "$label" "$C_LIGHTGRAY" "$C_RESET"
        else
            printf '  %s%d)%s %s\n' "$C_NAVY" "$((i+1))" "$C_RESET" "$label"
        fi
    done

    while true; do
        printf '%s?%s اختار رقم %s[1-%d]%s ' "$C_NAVY" "$C_RESET" "$C_LIGHTGRAY" "${#opts[@]}" "$C_RESET"
        read -r reply </dev/tty || reply=""
        [[ -z "$reply" ]] && { printf -v "$__out" '%s' "$default_key"; return 0; }
        if [[ "$reply" =~ ^[0-9]+$ ]] && (( reply >= 1 && reply <= ${#opts[@]} )); then
            printf -v "$__out" '%s' "${opts[$((reply-1))]%%:*}"
            return 0
        fi
        warn "رقم غير صحيح."
    done
}

# --------------------------------------------------------------- packages ---
pkg_installed() { pacman -Qq "$1" >/dev/null 2>&1; }

# In which repo does a package live? Prints: repo | aur | missing
pkg_source() {
    if pacman -Si "$1" >/dev/null 2>&1; then echo repo
    elif have_cmd "${AUR_HELPER:-}" && "${AUR_HELPER}" -Si "$1" >/dev/null 2>&1; then echo aur
    else echo missing
    fi
}

# pac_install <pkg...> — official repos, skips what is already there.
pac_install() {
    local want=() p
    for p in "$@"; do pkg_installed "$p" || want+=("$p"); done
    (( ${#want[@]} == 0 )) && { log "كله متنصّب بالفعل: $*"; return 0; }
    run sudo pacman -S --needed --noconfirm "${want[@]}"
}

# aur_install <pkg...> — AUR / BlackArch via the detected helper.
aur_install() {
    local want=() p
    [[ -z "${AUR_HELPER:-}" ]] && { warn "مفيش AUR helper — اتخطّينا: $*"; return 0; }
    for p in "$@"; do pkg_installed "$p" || want+=("$p"); done
    (( ${#want[@]} == 0 )) && { log "كله متنصّب بالفعل: $*"; return 0; }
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
            *)    warn "مش لاقي الحزمة: $p" ;;
        esac
    done
    (( ${#repo_pkgs[@]} )) && run sudo pacman -S --needed --noconfirm "${repo_pkgs[@]}"
    (( ${#aur_pkgs[@]} ))  && aur_install "${aur_pkgs[@]}"
    return 0
}

enable_service() {
    run sudo systemctl enable "$1" || warn "ماقدرتش أفعّل الخدمة: $1"
}

# Write a root-owned file from stdin.
write_root_file() {
    local path="$1"
    printf '    %s> %s%s\n' "$C_DIM" "$path" "$C_RESET"
    if [[ "${DRY_RUN:-0}" == "1" ]]; then cat >/dev/null; return 0; fi
    sudo install -d -m 755 "$(dirname "$path")"
    sudo tee "$path" >/dev/null
}

export -f log ok warn err die step run run_sh have_cmd 2>/dev/null || true
