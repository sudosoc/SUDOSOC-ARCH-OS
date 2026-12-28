#!/usr/bin/env bash
# SUDOSOC ARCH OS - shared helpers for every installer module.
# Sourced by install.sh; not meant to be executed on its own.

# ------------------------------------------------------------- language ---
# The Linux virtual console cannot shape Arabic: it has no bidi and no
# glyph joining, so Arabic text comes out as disconnected garbage. Since
# the installer runs on a bare TTY long before any desktop exists, detect
# that and fall back to English. Override with SUDOSOC_LANG=ar|en.
_detect_lang() {
    case "${SUDOSOC_LANG:-}" in ar|en) echo "$SUDOSOC_LANG"; return ;; esac
    case "${TERM:-}" in
        linux|vt100|vt102|vt220|dumb|"") echo en; return ;;
    esac
    # A graphical terminal can render Arabic; a bare console cannot.
    if [[ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]]; then echo ar; else echo en; fi
}
SUDOSOC_LANG="$(_detect_lang)"
export SUDOSOC_LANG

# t <english> <arabic> - pick the string for the current console.
t() { if [[ "$SUDOSOC_LANG" == "ar" ]]; then printf '%s' "$2"; else printf '%s' "$1"; fi; }

# is_ar - for picking between two heredocs.
is_ar() { [[ "$SUDOSOC_LANG" == "ar" ]]; }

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
            y|yes|ن|نعم|ا|اه) return 0 ;;
            n|no|لا)          return 1 ;;
            *) warn "$(t 'Type y or n.' 'اكتب y أو n.')" ;;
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
                "$C_LIGHTGRAY" "$(t default افتراضي)" "$C_RESET"
        else
            printf '  %s%d)%s %s\n' "$C_NAVY" "$((i+1))" "$C_RESET" "$label"
        fi
    done

    while true; do
        printf '%s?%s %s %s[1-%d]%s ' "$C_NAVY" "$C_RESET" \
            "$(t 'Pick a number' 'اختار رقم')" "$C_LIGHTGRAY" "${#opts[@]}" "$C_RESET"
        read -r reply </dev/tty || reply=""
        [[ -z "$reply" ]] && { printf -v "$__out" '%s' "$default_key"; return 0; }
        if [[ "$reply" =~ ^[0-9]+$ ]] && (( reply >= 1 && reply <= ${#opts[@]} )); then
            printf -v "$__out" '%s' "${opts[$((reply-1))]%%:*}"
            return 0
        fi
        warn "$(t 'Not a valid number.' 'رقم غير صحيح.')"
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
            warn "$(t "Not in the repositories, skipped: $p" "مش موجودة في المستودعات، اتخطّيناها: $p")"
        fi
    done
    printf '%s\n' "${out[@]:-}"
}

# pac_install <pkg...> - official repos, skips what is already there.
pac_install() {
    local want=() p
    for p in "$@"; do pkg_installed "$p" || want+=("$p"); done
    if (( ${#want[@]} == 0 )); then
        log "$(t "Already installed: $*" "كله متنصّب بالفعل: $*")"
        return 0
    fi
    if [[ "${DRY_RUN:-0}" != "1" ]]; then
        mapfile -t want < <(_filter_existing "${want[@]}")
        want=("${want[@]/#/}")
        [[ -z "${want[0]:-}" ]] && return 0
    fi
    run sudo pacman -S --needed --noconfirm "${want[@]}" \
        || warn "$(t "pacman failed for: ${want[*]}" "pacman فشل مع: ${want[*]}")"
    return 0
}

# aur_install <pkg...> - AUR / BlackArch via the detected helper.
aur_install() {
    local want=() p
    [[ -z "${AUR_HELPER:-}" ]] && {
        warn "$(t "No AUR helper, skipped: $*" "مفيش AUR helper — اتخطّينا: $*")"; return 1; }
    for p in "$@"; do pkg_installed "$p" || want+=("$p"); done
    if (( ${#want[@]} == 0 )); then
        log "$(t "Already installed: $*" "كله متنصّب بالفعل: $*")"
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
            *)    warn "$(t "Package not found: $p" "مش لاقي الحزمة: $p")" ;;
        esac
    done
    if (( ${#repo_pkgs[@]} )); then
        run sudo pacman -S --needed --noconfirm "${repo_pkgs[@]}" \
            || warn "$(t "pacman failed for: ${repo_pkgs[*]}" "pacman فشل مع: ${repo_pkgs[*]}")"
    fi
    (( ${#aur_pkgs[@]} )) && { aur_install "${aur_pkgs[@]}" || true; }
    return 0
}

enable_service() {
    run sudo systemctl enable "$1" \
        || warn "$(t "Could not enable service: $1" "ماقدرتش أفعّل الخدمة: $1")"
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
