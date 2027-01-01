#!/usr/bin/env bash
#
# What has to pass before a push. Changes nothing on the system.
#
#     tests/check.sh
#
# Needs python-pillow and python-cairocffi. PyQt6 and shellcheck are used
# when they are there, and named when they are not.
set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.." || exit 1
export PYTHONDONTWRITEBYTECODE=1
bad=0; tmp="$(mktemp -d)"; trap 'rm -r -- "$tmp"' EXIT
t() {  # t "what" command...
    local name="$1" out; shift
    if out="$("$@" 2>&1)"; then printf '  [ok] %s%s\n' "$name" "${out:+ - ${out##*$'\n'}}"
    else printf '  [x]  %s\n%s\n' "$name" "$(sed 's/^/         /' <<<"$out" | tail -n 25)"; bad=$((bad + 1)); fi
}
mapfile -t scripts < <(printf '%s\n' ./*.sh installer/common.sh installer/stages/*.sh tests/*.sh bin/sudosoc bin/sudosoc-doctor bin/sudosoc-snapshot bin/sudosoc-hardware bin/sudosoc-hibernate bin/sudosoc-share bin/everyday-setup bin/build-* apps/*/bridge/build.sh)

parses()  { local f; for f in "${scripts[@]}" bin/*.bash-completion branding/terminal/*.sh; do bash -n "$f" || return 1; done; echo "${#scripts[@]} scripts"; }
t "Shell scripts parse" parses
if command -v shellcheck >/dev/null; then t "Shellcheck finds no errors" shellcheck -S error -x "${scripts[@]}"; else echo "  [ ]  shellcheck is not installed"; fi
t "Python, data and links" python3 tests/static.py
if python3 -c 'import PyQt6.QtSvg' 2>/dev/null; then t "Every account picture is drawn" env QT_QPA_PLATFORM=offscreen python3 branding/avatars/gen.py "$tmp/avatars" 64; fi
t "Hardware, changes and start-up are understood" python3 tests/system.py "$tmp"
t "One measure for everything that draws" python3 tests/form.py
t "The lock screen keeps what was chosen" python3 tests/lock.py "$tmp"
t "Every theme can be drawn" python3 tests/draw.py "$tmp"
if python3 -c 'import PyQt6.QtWidgets' 2>/dev/null; then t "Our windows open, page by page" env QT_QPA_PLATFORM=offscreen python3 tests/settings.py "$tmp"
    t "The terminal and its prompt" env QT_QPA_PLATFORM=offscreen python3 tests/terminal.py "$tmp"
else echo "  [ ]  PyQt6 is not installed"; fi

echo
(( bad )) && { echo "  $bad failed."; exit 1; }
echo "  All good."
