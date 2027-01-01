#!/usr/bin/env bash
# Runs inside the machine tests/full.sh made, as the ordinary user.
#   inside.sh <group> installed|rebooted
set -uo pipefail
group="$1" when="$2" bad=0
export XDG_RUNTIME_DIR="/tmp/run-$UID" QT_QPA_PLATFORM=offscreen WINEDEBUG=-all
mkdir -p "$XDG_RUNTIME_DIR"; chmod 700 "$XDG_RUNTIME_DIR"
# Output goes to a file and not a pipe: services that KDE and Wine leave behind
# would hold a pipe open, and the test would wait for them for ever.
t() {
    local n="$1" o; shift; o="$(mktemp)"
    if timeout -k 5 600 "$@" >"$o" 2>&1 </dev/null; then echo "  [ok] $n"
    else echo "  [x]  $n (exit $?)"; tail -25 "$o" | sed 's/^/         /'; bad=1; fi
}
has() { local w="$1" o; shift; o="$(mktemp)"; "$@" >"$o" 2>&1; cat "$o"; grep -qF -- "$w" "$o"; }
export -f has

t "sudosoc command answers" sudosoc
case "$group-$when" in
desktop-installed)
    t "Every tab of Settings opens" dbus-run-session -- python3 tests/panels.py
    t "Every theme applies" bash -c 'for f in /usr/share/sudosoc/themes/*.json; do n=$(basename "$f" .json); echo "$n"; dbus-run-session -- sudosoc-theme apply "$n" || exit 1; done; dbus-run-session -- sudosoc-theme apply sudosoc'
    t "Settings and the terminal are built" /usr/lib/sudosoc/build-bridges --check
    t "The update plan reads the news" bash -c 'o=$(sudosoc-update --plan); echo "$o"; ! grep -q "could not be read\|Could not get" <<<"$o"'
    t "The update looks whether the system is whole" bash -c 'o=$(sudosoc-update --check); echo "$o"; grep -q Packages <<<"$o"'
    t "The menu knows the tools" bash -c 'has "$@"' _ "Digital Forensics / Memory" sudosoc-menu tools volatility
    t "The monitor has taken the place of Plasma's" grep -q sudosoc-monitor /usr/local/share/applications/org.kde.plasma-systemmonitor.desktop
    t "Accounts have pictures" bash -c 'n=$(find /usr/local/share/plasma/avatars -name "*.png" | wc -l); echo "$n"; (( n > 100 )) && ! ls /usr/share/plasma/avatars/*Konqi.png'
    t "Only our own welcome opens" bash -c 'pacman -Q plasma-welcome; ! ls /usr/lib/qt6/plugins/kf6/kded/kded_plasma_welcome.so && ! ls /usr/share/applications/org.kde.plasma-welcome.desktop'
    t "The name Konsole leads to our terminal" bash -c 'grep -q sudosoc-terminal "$(type -P konsole)" && grep -q sudosoc-terminal /usr/local/share/applications/org.kde.konsole.desktop'
    # Somebody who may be administrator and has to give a password for it.
    sudo useradd -m -G wheel plain
    t "A look, a clean-up and a restart need no password" sudo -iu plain bash -c 'sudo -n /usr/lib/sudosoc/easy theme sudosoc && sudo -n /usr/lib/sudosoc/easy clean crashes'
    t "Anything else does" bash -c '! sudo -iu plain sudo -n id && ! sudo -iu plain sudo -n /usr/lib/sudosoc/easy theme "../x" && ! sudo -iu plain sudo -n /usr/lib/sudosoc/easy sh -c id && ! sudo -iu plain sudo -n /usr/lib/sudosoc/easy restart "sshd;id"'
    t "History reads what happened" python3 -c 'import json, subprocess, sys; sys.path[:0] = ["/usr/lib/sudosoc/settings", "/usr/lib/sudosoc"]; from pages import happened as h; o = subprocess.run(["sudo", "journalctl", "--no-pager", "-r", "-n", "4000", "-o", "json", "-g", h.FIND], capture_output=True, text=True).stdout; r = [x for x in (h.read(json.loads(l)) for l in o.splitlines()) if x]; print(len(r), r[:2]); assert r'
    t "Defaults names the program that really opens it" python3 -c 'import sys; sys.path[:0] = ["/usr/lib/sudosoc/settings", "/usr/lib/sudosoc"]; from pages import defaults as d; t = d.programs(); bad = [(n, u) for n, _, _, k in d.KINDS for u in [next((u for u in (d.used(x, t) for x in k[:2]) if u), "")] if u and k[0] not in t[u][2]]; print(bad); assert not bad'
    t "Everything is checked at once" bash -c 'o=$(sudosoc-fix all --json </dev/null); echo "$o" | head -c 600; python3 -c "import json,sys; assert json.loads(sys.stdin.read())" <<<"$o"'
    t "Only one program manages the network" bash -c '! systemctl is-enabled systemd-networkd.service && systemctl is-enabled NetworkManager.service'
    t "A browser is there" test -x /usr/bin/firefox
    t "Snapshots explain themselves" sudosoc-snapshot status ;;
desktop-rebooted)
    t "The login screen starts at boot" systemctl is-enabled sddm.service
    t "The login screen draws" test -f /etc/sddm.conf.d/10-sudosoc.conf ;;
windows-installed)
    printf 'from the other side\n' >/tmp/note.txt
    t "A Windows program runs" bash -c 'has "$@"' _ "Microsoft Windows" timeout 300 wine cmd /c ver
    t "The shared folder is made" sudosoc-share setup
    t "A file goes in" sudosoc-share add /tmp/note.txt
    t "A second one does not replace it" bash -c 'sudosoc-share add /tmp/note.txt; test -f "$HOME/Shared/note (2).txt"'
    t "Windows reads it on drive S:" bash -c 'has "$@"' _ "from the other side" timeout 120 wine cmd /c type 'S:\note.txt'
    t "Windows writes there" bash -c "timeout 120 wine cmd /c 'echo hello>S:\\back.txt'; grep -q hello ~/Shared/back.txt"
    t "An .exe has its opener" bash -c 'has "$@"' _ sudosoc-wine-exe xdg-mime query default application/vnd.microsoft.portable-executable ;;
security-installed)
    t "Arsenal knows its tools" python3 -c 'import sys; sys.path.insert(0, "/usr/lib/sudosoc/arsenal"); import store; s = store.Store("/usr/lib/sudosoc/arsenal/catalog.json"); r = [i.name[0] for i in s.search("metasploit")]; print(r, len(s.tools)); assert "Metasploit" in r and "blackarch" in {k for t in s.tools for k in t.src}'
    t "nmap runs" nmap --version
    t "Locked mode" sudo sudosoc-mode locked
    t "Lab mode for an hour" bash -c 'sudo sudosoc-mode lab --for 1h && systemctl is-active sudosoc-mode-back.timer && sudosoc-mode --porcelain | grep until='
    t "Locking ends the hour" bash -c 'sudo sudosoc-mode locked && ! systemctl is-active sudosoc-mode-back.timer && ! sudosoc-mode --porcelain | grep until='
    t "Lab mode" sudo sudosoc-mode lab ;;
security-rebooted)
    t "The firewall is up" systemctl is-active firewalld.service
    t "The mode came back" systemctl is-active sudosoc-mode.service ;;
android-installed)
    t "Waydroid is installed" waydroid --version
    t "The command explains itself" bash -c 'has "$@"' _ "open the full Android screen" sudosoc-android
    t "bindfs is there for the shared folder" bindfs --version ;;
esac
exit $bad
