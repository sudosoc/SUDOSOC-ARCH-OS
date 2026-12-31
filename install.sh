#!/usr/bin/env bash
#
# SUDOSOC ARCH OS - installer
#
# Turns a clean Arch Linux system into one that runs Linux, Windows and
# Android software side by side, with a security toolkit on top.
#
# Run as a normal user with sudo rights:
#     ./install.sh
#
set -euo pipefail

SUDOSOC_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export SUDOSOC_ROOT
# Not set in every kind of session, and more than one stage uses it.
USER="${USER:-$(id -un)}"; export USER
SUDOSOC_VERSION="$(cat "$SUDOSOC_ROOT/VERSION")"

# shellcheck source=installer/common.sh
source "$SUDOSOC_ROOT/installer/common.sh"
for _stage in "$SUDOSOC_ROOT"/installer/stages/*.sh; do
    # shellcheck disable=SC1090
    source "$_stage"
done

DESKTOP=""
ANDROID=""
BROWSER=""
ASSUME_YES=0
DRY_RUN=0
SKIP=""
ONLY=""
RESTART=0
export DESKTOP ANDROID BROWSER ASSUME_YES DRY_RUN

usage() {
    cat <<EOF
SUDOSOC ARCH OS installer v$SUDOSOC_VERSION

  ./install.sh [options]

Options:
  --desktop=kde|none                  KDE Plasma (default), or no desktop
  --android=gapps|vanilla|none        pick the Android image without being asked
  --browser=firefox|chromium|none     pick the browser without being asked
  --skip=a,b,c                        skip stages: base hardware desktop everyday windows
                                      android security hardening branding settings cursors
                                      recovery
  --only=a,b,c                        run ONLY these stages (plus preflight),
                                      e.g. --only=security to redo one part
  --restart                           ignore what an earlier run finished
                                      and do every stage again
  --yes                               accept the default for every prompt
  --dry-run                           print every command, change nothing
  --help                              show this

Examples:
  ./install.sh --android=gapps --yes
  ./install.sh --dry-run
EOF
}

for arg in "$@"; do
    case "$arg" in
        --desktop=*) DESKTOP="${arg#*=}" ;;
        --android=*) ANDROID="${arg#*=}" ;;
        --browser=*) BROWSER="${arg#*=}" ;;
        --skip=*)    SKIP="${arg#*=}" ;;
        --only=*)    ONLY="${arg#*=}" ;;
        --restart)   RESTART=1 ;;
        --yes|-y)    ASSUME_YES=1 ;;
        --dry-run)   DRY_RUN=1 ;;
        --help|-h)   usage; exit 0 ;;
        *)           echo "Unknown option: $arg" >&2; usage; exit 2 ;;
    esac
done

# --only wins over --skip: naming the stages you want is clearer than
# listing every one you do not.
skipped() {
    if [[ -n "$ONLY" ]]; then
        [[ ",$ONLY," == *",$1,"* ]] && return 1 || return 0
    fi
    [[ ",$SKIP," == *",$1,"* ]]
}

_plan_line() {
    # _plan_line <stage> <label>
    if skipped "$1"; then
        printf '  %s-%s (%s) %s\n' "$C_LIGHTGRAY" "$C_RESET" "skipped" "$2"
    else
        printf '  %s-%s %s\n' "$C_LIGHTGRAY" "$C_RESET" "$2"
    fi
}

# A stage that finished on an earlier run is not repeated, so an install cut
# short by a dropped connection picks up where it stopped instead of starting
# from the top. --only always runs what it names: asking for a stage by name
# is a clear instruction to do it now, whatever happened before.
run_stage() {
    local name="$1"; shift
    skipped "$name" && return 0
    if [[ -z "$ONLY" && "$RESTART" != "1" ]] && stage_done "$name"; then
        log "Finished on an earlier run, skipping: $name"
        return 0
    fi
    "$@"
    [[ "$DRY_RUN" == "1" ]] || mark_stage "$name"
}

# An update names the parts it knew when it was written. What has been added
# since belongs to it as well, so that is decided here, by the new version.
if [[ "${SUDOSOC_UPDATING:-0}" == "1" && -n "$ONLY" ]]; then
    for _s in hardware everyday; do [[ ",$ONLY," == *",$_s,"* ]] || ONLY+=",$_s"; done
fi

main() {
    settle_desktop
    start_logging
    [[ "${SUDOSOC_UPDATING:-0}" == "1" ]] || banner
    printf '  %s%s%s %s\n' "$C_LIGHTGRAY" "version" "$C_RESET" "$SUDOSOC_VERSION"
    [[ "$DRY_RUN" == "1" ]] && warn "Dry run - nothing will actually change."

    step_preflight

    if [[ "$RESTART" == "1" ]]; then
        clear_stages
        log "Starting over - earlier progress discarded."
    elif [[ -z "$ONLY" ]] && (( $(stages_done_count) > 0 )); then
        log "Picking up where an earlier run stopped ($(stages_done_count) stages already done)."
        log "To do everything again: ./install.sh --restart"
    fi

    # Ask everything up front, then run without stopping again.
    if ! skipped desktop && [[ -z "$BROWSER" && "$DESKTOP" != "none" ]]; then
        ask_choice BROWSER "Choose a browser:" \
            "firefox:Firefox - default, and the one most security add-ons are made for" \
            "chromium:Chromium" \
            "none:None"
    fi

    skipped android || ask_android

    printf '\n%s%s%s\n' "$C_OFFWHITE$C_BOLD" "What will happen:" "$C_RESET"
    _plan_line base      "System update, multilib, AUR helper"
    _plan_line hardware  "Drivers for this machine, a spare kernel, memory"
    _plan_line desktop   "Desktop: $(desktop_name), browser: ${BROWSER:-none}"
    _plan_line everyday  "A program for every job: video, office, mail, printing"
    _plan_line windows   "Windows layer: Wine + Bottles + Proton-GE"
    _plan_line android   "Android layer: Waydroid (${ANDROID:-none})"
    _plan_line security  "Security tools + the Arsenal manager"
    _plan_line hardening "Hardening: firewall, AppArmor, auditd, two modes"
    _plan_line branding  "System name, terminal and boot splash hook"
    _plan_line settings  "The SUDOSOC desktop, login, boot and Settings"
    _plan_line cursors   "SUDOSOC cursor theme"
    _plan_line recovery  "Snapshots, and updates that read the news first"

    printf '\n%s%s%s\n\n' "$C_AMBER" \
        "This downloads several gigabytes and takes 30-90 minutes." "$C_RESET"

    if [[ "$DRY_RUN" != "1" ]]; then
        ask_yn "Start?" y || die "Stopped at your request."
    fi

    local started
    started="$(date +%s)"

    # Later stages need the AUR helper, so find it whenever base is not
    # about to run - whether it was skipped or already done.
    if skipped base || { [[ -z "$ONLY" && "$RESTART" != "1" ]] && stage_done base; }; then
        for _h in yay paru; do
            have_cmd "$_h" && { AUR_HELPER="$_h"; export AUR_HELPER; break; }
        done
    fi

    run_stage base      step_base
    run_stage hardware  step_hardware
    run_stage desktop   step_desktop
    run_stage everyday  step_everyday
    run_stage windows   step_windows
    run_stage android   step_android
    run_stage security  step_security
    run_stage hardening step_hardening
    run_stage branding  step_branding
    run_stage cursors   step_cursors
    run_stage settings  step_settings
    run_stage recovery  step_recovery
    step_finalize

    local mins=$(( ($(date +%s) - started) / 60 ))
    ok "Finished in ${mins} minutes."
    finish_logging
}

main "$@"
