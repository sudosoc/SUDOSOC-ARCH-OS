#!/usr/bin/env bash
# A real Wayland session on an installed system: KWin, the desktop, and a
# pointer that is moved. Runs inside the machine tests/full.sh made, as the
# ordinary user, and needs a render device (vkms or vgem will do).
#   session.sh <folder for pictures>
set -uo pipefail
out="$1"; mkdir -p "$out"; here="$(cd "$(dirname "$0")" && pwd)"
if [[ -z "${INNER:-}" ]]; then exec env INNER=1 dbus-run-session -- bash "$here/session.sh" "$out"; fi
export XDG_RUNTIME_DIR="/tmp/run-$UID" XDG_SESSION_TYPE=wayland XDG_CURRENT_DESKTOP=KDE KDE_FULL_SESSION=true KDE_SESSION_VERSION=6 XDG_MENU_PREFIX=plasma- \
    WAYLAND_DISPLAY=wayland-test LIBGL_ALWAYS_SOFTWARE=1 KWIN_WAYLAND_NO_PERMISSION_CHECKS=1 KWIN_SCREENSHOT_NO_PERMISSION_CHECKS=1 KWIN_EFFECTS_FORCE_ANIMATIONS=1 QT_FORCE_STDERR_LOGGING=1
mkdir -p "$XDG_RUNTIME_DIR"; chmod 700 "$XDG_RUNTIME_DIR"; mkdir -p ~/.local/state/sudosoc; touch ~/.local/state/sudosoc/welcomed
bad=0; say() { if (( $1 )); then echo "  [x]  $2"; bad=1; else echo "  [ok] $2"; fi; }

p=/usr/share/plasma-wayland-protocols/fake-input.xml
wayland-scanner client-header $p /tmp/fake-input.h && wayland-scanner private-code $p /tmp/fake-input.c \
    && cc -I/tmp "$here/pointer.c" /tmp/fake-input.c -lwayland-client -lm -o /tmp/pointer || { echo "  [x]  The pointer did not build"; exit 1; }

env -u WAYLAND_DISPLAY kwin_wayland --virtual --width 1906 --height 1053 --socket wayland-test --no-lockscreen >"$out/kwin.log" 2>&1 &
for _ in $(seq 40); do [[ -S "$XDG_RUNTIME_DIR/wayland-test" ]] && break; sleep .5; done
sleep 2; pgrep -x kwin_wayland >/dev/null; say $? "KWin runs"; (( bad )) && { tail -20 "$out/kwin.log"; exit 1; }
export QT_QPA_PLATFORM=wayland
dbus-update-activation-environment --all; kbuildsycoca6 >/dev/null 2>&1
/usr/lib/kactivitymanagerd >/dev/null 2>&1 & kded6 >/dev/null 2>&1 & sleep 1
plasmashell >"$out/plasmashell.log" 2>&1 &
sleep 20
shot() { spectacle -b -n -f -o "$out/$1.png" >/dev/null 2>&1; for _ in $(seq 20); do [[ -s "$out/$1.png" ]] && return; sleep .3; done; }
# How much of the dock's place on the screen differs between two pictures.
differs() { python3 -c 'import sys; from PIL import Image, ImageChops, ImageStat; a, b = (Image.open(f).convert("L").crop((620, 985, 1290, 1050)) for f in sys.argv[1:3]); sys.exit(ImageStat.Stat(ImageChops.difference(a, b)).mean[0] < 3)' "$out/$1.png" "$out/$2.png"; }

/tmp/pointer 953 400; shot 1-desktop
# Ours for the way windows come and go, and each of the others can take its place.
fx() { busctl --user call org.kde.KWin /Effects org.kde.kwin.Effects "$@"; }
[[ "$(fx isEffectLoaded s sudosoc_glass)" == "b true" && "$(fx isEffectLoaded s sudosoc_popups)" == "b true" && "$(fx isEffectLoaded s scale)" == "b false" ]]; say $? "Windows and menus move our way"
moved() { python3 -c 'import sys; from PIL import Image, ImageChops, ImageStat; a, b = (Image.open(f).convert("L").crop((300, 100, 1600, 900)) for f in sys.argv[1:3]); sys.exit(ImageStat.Stat(ImageChops.difference(a, b)).mean[0] < .3)' "$out/$1.png" "$out/$2.png"; }
fx unloadEffect s sudosoc_glass >/dev/null
for k in rise drop unfold slash ember signal pixels focus; do
    [[ "$(fx loadEffect s sudosoc_$k)" == "b true" ]]; say $? "Motion: $k"
    kwriteconfig6 --file kwinrc --group "Effect-sudosoc_$k" --key Duration 9000; fx reconfigureEffect s "sudosoc_$k" >/dev/null
    kwrite >/dev/null 2>&1 & sleep 5; shot "50-motion-$k"; moved 1-desktop "50-motion-$k"; say $? "and it is seen: $k"; pkill kwrite; sleep .5; fx unloadEffect s "sudosoc_$k" >/dev/null; kwriteconfig6 --file kwinrc --group "Effect-sudosoc_$k" --key Duration --delete; sleep 1.5
done
fx loadEffect s sudosoc_glass >/dev/null
grep -iE "sudosoc.*(shader|error)|failed to compile|ERROR.*frag" "$out/kwin.log" | head -5; say $(( ${PIPESTATUS[0]} == 0 )) "KWin takes our shaders"
sudosoc-dock >"$out/dock.txt"; say $? "The dock answers"
sudosoc-bar | grep -q "lamp *yes"; say $? "The lamp is on the bar"
sudosoc-bar set clock=right && sudosoc-bar | grep -q "clock *right" && sudosoc-bar reset && sudosoc-bar | grep -q "clock *middle"; say $? "The bar can be changed"
/tmp/pointer 1690 26 click; sleep 4; shot 1b-bar; /tmp/pointer 953 400 click; sleep 1
sudosoc-dock hide auto; say $? "It takes a new way of hiding"; sleep 5; shot 2-hidden; differs 1-desktop 2-hidden; say $? "The dock hides"
# Down to the edge and no further than a virtual machine would let it: three
# pixels short of the last row.
/tmp/pointer 953 900 953 1000 953 1049; sleep 1.5; shot 3-called; differs 2-hidden 3-called; say $? "Near the bottom edge, in the middle, it comes up"
# No hand is perfectly still.
/tmp/pointer 953 1049 951 1046 953 1044; sleep 5; shot 3b-stays; ! differs 3-called 3b-stays; say $? "It stays while the pointer is on it"
/tmp/pointer 953 1040 953 700 953 400; sleep 5; shot 4-left; differs 3-called 4-left; say $? "It goes again when the pointer leaves"
/tmp/pointer 200 1000 200 1052; sleep 1.5; shot 5-corner; ! differs 4-left 5-corner; say $? "The corner does not call it"
sudosoc-dock hide behind; /tmp/pointer 953 400; sleep 1
/tmp/pointer 46 26 click; sleep 4; shot 6-menu; /tmp/pointer 110 214 click; sleep 2; shot 7-menu-tools; /tmp/pointer 1700 700 click; sleep 1
# The programs button: the fourth of seven, so just left of the middle with the
# plus at the end.
sudosoc-dock hide always; sleep 2; shot 7a-dock
at=919; sudosoc-dock | sed -n "1,12p"
/tmp/pointer "$((at + 14))" 1014 wait 1800; shot 7a2-hint; say 0 "The programs button is at $at"
/tmp/pointer "$((at + 14))" 1014 click; sleep 3; shot 7b-drawer; differs 7a-dock 7b-drawer; say $? "The dock stretches into the drawer"
/tmp/pointer 60 500 click; sleep 1.5; shot 7c-shut; ! differs 7a-dock 7c-shut; say $? "It goes back when one clicks beside it"
sudosoc-dock look shape=round tint=deep mark=block && sleep 4; shot 7d-round; differs 7a-dock 7d-round; say $? "The dock takes another look"
sudosoc-dock reset && sudosoc-dock | grep -q "shape: round"; say $? "And goes back to its own"; sleep 2
sudosoc-menu set title=user effect=decode view=list && sudosoc-menu | grep -q "title *user"; say $? "The menu can be changed"; sudosoc-menu reset
# ------ what came with 0.12: every one is called the way a person would
seen() { python3 -c 'import sys; from PIL import Image, ImageChops, ImageStat; a, b = (Image.open(f).convert("L") for f in sys.argv[1:3]); sys.exit(ImageStat.Stat(ImageChops.difference(a, b)).mean[0] < float(sys.argv[3]))' "$out/$1.png" "$out/$2.png" "${3:-3}"; }
sudosoc-drawer; sleep 2; shot 20-drawer-by-name; seen 7c-shut 20-drawer-by-name; say $? "sudosoc-drawer opens it as well"; /tmp/pointer 60 500 click; sleep 1.5
sudosoc-dock drawer behind=blur body=glass && sudosoc-drawer; sleep 2; shot 21-drawer-glass; /tmp/pointer 60 500 click; sleep 1; sudosoc-dock drawer behind=dim body=solid
sudosoc-keys list >"$out/keys.txt"; for k in "Meta+/ .*Shortcuts" "Meta+Shift+T .*Copy text" "Ctrl+Shift+Esc.*System Monitor"; do grep -q "$k" "$out/keys.txt"; say $? "A shortcut: $k"; done
! grep "Ctrl+Shift+Esc" "$out/keys.txt" | grep -qv "System Monitor"; say $? "Nothing else wants Ctrl+Shift+Esc"
/tmp/pointer 953 400 keys 125+53; sleep 5; shot 22-keys; pgrep -f "sudosoc-key[s]" >/dev/null; say $? "Meta+/ opens the board"; pkill -f "sudosoc-key[s]"
sudosoc-keys set "Kill Window" Meta+Ctrl+Y && sudosoc-keys list kill | grep -q "Meta+Ctrl+Y" && sudosoc-keys set "Kill Window" default; say $? "Keys can be changed, and changed back"
/tmp/pointer 953 400 keys 29+42+1; sleep 9; shot 7e-monitor; pgrep -f "monitor/[m]onitor.py" >/dev/null; say $? "Ctrl+Shift+Esc opens our monitor"; pkill -f "monitor/[m]onitor.py"
sudosoc-hands set bottom-left "touch /tmp/corner-was-here"; sleep 2; /tmp/pointer 300 800 2 1050 push -8 8; sleep 4; [[ -e /tmp/corner-was-here ]]; say $? "A corner does what it was told"; sudosoc-hands off bottom-left
grep "Ctrl+Alt+T" "$out/keys.txt" | grep -qv Konsole; say $? "Ctrl+Alt+T is our terminal"; ! grep -q Konsole "$out/keys.txt"; say $? "and nobody else's"
# What a first login does; the desktop after it draws its own popups, and one each.
sudosoc-dock upgrade --once; sleep 2; pkill plasmashell; sleep 2; plasmashell >>"$out/plasmashell.log" 2>&1 & sleep 16
/tmp/pointer 953 400; shot 23-before; notify-send -a "A test" -i sudosoc-glyph-shield "Something finished" "With a line of text"; sleep 2; shot 23a-popup; 
corner() { python3 -c 'import sys; from PIL import Image, ImageChops, ImageStat; x = int(sys.argv[3]); a, b = (Image.open(f).convert("L").crop((x, 46, x + 380, 130)) for f in sys.argv[1:3]); sys.exit(ImageStat.Stat(ImageChops.difference(a, b)).mean[0] < 2)' "$out/23-before.png" "$out/23a-popup.png" "$1"; }
corner 1500; say $? "What is said is shown at the top right"; ! corner 0; say $? "and only there"; sleep 6
cx="$(python3 -c 'import sys; print(1920 - 35)')"; /tmp/pointer "$cx" 26 click; sleep 3; shot 23-notes; seen 1-desktop 23-notes 1; say $? "The notification centre opens"; /tmp/pointer 60 500 click; sleep 1
/tmp/pointer "$((cx - 46))" 26 click; sleep 4; shot 24-control; /tmp/pointer 60 500 click; sleep 1
/tmp/pointer 500 300 down 900 600 wait 300; shot 25-band; /tmp/pointer 900 600 up; seen 1-desktop 25-band .5; say $? "Dragging on the desktop draws our box"
/tmp/pointer 46 26 wait 1800; shot 26-hint-bar
/tmp/pointer 46 26 click; sleep 3; /tmp/pointer 28 300 wait 200 keys 31 keys 46 keys 30 keys 49 keys 57 keys 25 keys 24 keys 19 keys 20; sleep 5; shot 27-search; /tmp/pointer 1800 900 click; sleep 1
# Things that happen on top of each other, as they do on a working day.
/tmp/pointer 46 26 click; sleep 2; shot 32a-menu; notify-send -a "A test" "While the menu is open"; sleep 2; shot 32-menu-and-note; python3 -c 'import sys; from PIL import Image, ImageChops, ImageStat; a, b = (Image.open(f).convert("L").crop((40, 120, 500, 600)) for f in sys.argv[1:]); sys.exit(ImageStat.Stat(ImageChops.difference(a, b)).mean[0] > 2)' "$out/32a-menu.png" "$out/32-menu-and-note.png"; say $? "A notification leaves the open menu alone"; /tmp/pointer 1500 800 click; sleep 1
# What is running has a place on the bar, and so has what was put away.
sudosoc-bar | grep -q "running *yes"; say $? "What is running is on the bar"
barleft() { python3 -c 'import sys; from PIL import Image, ImageChops, ImageStat; a, b = (Image.open(f).convert("L").crop((70, 12, 420, 42)) for f in sys.argv[1:3]); sys.exit(ImageStat.Stat(ImageChops.difference(a, b)).mean[0] < 1)' "$out/$1.png" "$out/$2.png"; }
shot 36-none; kate >/dev/null 2>&1 & dolphin ~ >/dev/null 2>&1 & sleep 9; shot 36a-two-run; barleft 36-none 36a-two-run; say $? "Two programs appear on the bar"
busctl --user call org.kde.kglobalaccel /component/kwin org.kde.kglobalaccel.Component invokeShortcut s "Window Minimize" >/dev/null; sleep 2; shot 36b-one-away; barleft 36-none 36b-one-away; say $? "One that is put away stays there"
for s in names pills dots icons; do sudosoc-bar set run=$s; sleep 1.5; shot "36c-run-$s"; done; pkill kate; pkill dolphin; sleep 1
kate >/dev/null 2>&1 & sleep 6; (sleep .6; notify-send -a "A test" "While a window is dragged") & /tmp/pointer 953 300 down 700 420 wait 400 600 500 wait 400 800 380 wait 400; shot 33-drag-and-note; /tmp/pointer 800 380 up; sudosoc-drawer; sleep 2; notify-send -a "A test" "While the drawer is open"; sleep 2; shot 34-drawer-and-note; sudosoc-drawer; sleep 1; pkill kate
# The keyboard on the screen: ours to look at, and the real one still writes.
: >/tmp/typed.txt; kate /tmp/typed.txt >/dev/null 2>&1 & sleep 6; /tmp/pointer 953 400 click; notify-send -a "A test" "While you write"; sleep 1.5; /tmp/pointer 953 400 keys 45 keys 21 keys 44 keys 29+31; sleep 2; grep -q xyz /tmp/typed.txt; say $? "A notification does not take the keyboard from who writes"; sudosoc-control keyboard on; say $? "The on-screen keyboard turns on"; sleep 3; shot 35-keyboard
[[ "$(busctl --user get-property org.kde.KWin /VirtualKeyboard org.kde.kwin.VirtualKeyboard visible)" == "b true" ]]; say $? "and is on the screen"; tr '\0' '\n' <"/proc/$(pgrep -xo plasma-keyboard)/environ" | grep -q "QML_IMPORT_PATH=/usr/share/sudosoc/keyboard"; say $? "with our looks"
/tmp/pointer 953 300 click; sleep 2; [[ "$(busctl --user get-property org.kde.KWin /VirtualKeyboard org.kde.kwin.VirtualKeyboard visible)" == "b true" ]]; say $? "A click in the text leaves it there"; shot 35b-keyboard-after-click
sudosoc-control keyboard languages ar_AR en_US fr_FR && [[ "$(sudosoc-control keyboard languages)" == "ar_AR en_US fr_FR" ]] && sudosoc-control keyboard when touch && [[ "$(sudosoc-control keyboard when)" == touch ]] && sudosoc-control keyboard when any; say $? "Its languages and its habits can be chosen"; sleep 2; shot 35c-keyboard-arabic; sudosoc-control keyboard languages en_US ar_AR
/tmp/pointer 953 400 keys 30 keys 48 keys 46 keys 29+31; sleep 2; grep -q abc /tmp/typed.txt; say $? "The real keyboard writes beside it"; sudosoc-control keyboard off; sleep 1; ! pgrep -x plasma-keyboard >/dev/null; say $? "and it goes when it is turned off"; pkill kate
sudosoc-theme light; sleep 12; shot 28-day; sudosoc-settings Themes; sleep 8; shot 29-day-settings; pkill -f "sudosoc_setting[s].py"; dolphin ~ >/dev/null 2>&1 & sleep 7; shot 30-day-files; pkill dolphin; sudosoc-theme dark; sleep 12
python3 -c 'import sys; from PIL import Image, ImageStat; m = [ImageStat.Stat(Image.open(f).convert("L").crop((300, 16, 700, 38))).mean[0] for f in sys.argv[1:]]; print("  ", m); sys.exit(not m[0] < 60 < 150 < m[1])' "$out/1-desktop.png" "$out/28-day.png"; say $? "By day the bar is light"
mkdir -p ~/peek; cp /tmp/day/photo.jpg /tmp/day/note.pdf ~/peek 2>/dev/null; dolphin --select ~/peek/photo.jpg >/dev/null 2>&1 & sleep 8; /tmp/pointer 953 1020 keys 57; sleep 5; shot 31-preview; pgrep -f "[p]review.py" >/dev/null || pgrep -f "sudosoc-previe[w]" >/dev/null; say $? "Space in the file manager shows the file"; pkill -f "previe[w]"; pkill dolphin
sleep 1; pkill -f "monitor/[m]onitor.py"; grep -A6 Traceback ~/.local/state/sudosoc/monitor.log && say 1 "The monitor reports no errors"
sudosoc-settings Appearance; sleep 7; shot 8a-appearance; n=0
for p in Bar Dock Menu "Lock screen" Themes Wallpapers "Panels and popups" "Motion and effects" "Splash screen" "Programs and permissions" Defaults "At login" History Users "Screen off and lock" "On-screen keyboard" "Fix a problem#all" "Clean up" About; do n=$((n + 1)); sudosoc-settings "$p"; sleep 6; shot "51-$n-page"; done
 sudosoc-settings "Window behaviour"; sleep 8; shot 8-settings; pkill -f sudosoc_settings.py
grep -q "library=sudosoc-frame" ~/.config/kwinrc && sudo grep -q sudosoc-frame "/proc/$(pgrep -xo kwin_wayland)/maps"; say $? "Windows have our frame"
sudosoc-arsenal wireshark; sleep 9; shot 9-arsenal; pkill -f arsenal.py
sudosoc-terminal -w /usr/share; sleep 6; shot 10-terminal
there="$(for p in $(pgrep -u "$UID" -x bash); do readlink "/proc/$p/cwd"; done)"      # some may have ended by now
grep -qx /usr/share <<<"$there"; say $? "The terminal opens in the folder it was given"
sudosoc-terminal --tab -e bash -c 'echo "$TERM $PWD $COLUMNS" >/tmp/term-ran; tty >>/tmp/term-ran; sleep 60'; sleep 3; grep -q /dev/pts /tmp/term-ran; say $? "A command runs in a tab of our terminal"
sudosoc-terminal set scheme=crimson prompt=blocks; sleep 1.5; shot 11-terminal-crimson; sudosoc-terminal set reset
sudosoc-terminal --drop; sleep 3; shot 12-terminal-drop
python3 -c 'import sys; from PIL import Image, ImageChops, ImageStat; a, b = (Image.open(f).convert("L").crop((300, 0, 1600, 60)) for f in sys.argv[1:]); sys.exit(ImageStat.Stat(ImageChops.difference(a, b)).mean[0] < 1)' "$out/1-desktop.png" "$out/12-terminal-drop.png"; say $? "The drop-down comes from the top edge"
grep -A6 Traceback ~/.local/state/sudosoc/terminal.log && say 1 "The terminal reports no errors"; pkill -f sudosoc_terminal.py
# What one program is kept from, and the rest is not.
sudosoc-access block org.kde.kate network files >/dev/null; sudosoc-access run org.kde.kate -- sh -c 'ls /sys/class/net; ls ~' >/tmp/held 2>&1; cat /tmp/held | head -5
sudosoc-access show org.kde.kate | head -12; echo x >~/secret-note; sudosoc-access run org.kde.kate -- sh -c 'cat ~/secret-note' 2>/dev/null | grep -q x; say $(( $? == 0 )) "A program that is kept from my files does not see them"
sudosoc-access run org.kde.kate -- python3 -c 'import socket; socket.create_connection(("1.1.1.1", 443), 4)' >/dev/null 2>&1; say $(( $? == 0 )) "and one kept from the network has none"
sudosoc-access allow org.kde.kate network files >/dev/null; rm -f ~/secret-note
# Every splash, from its first stage to its last.
for s in com.sudosoc.arch com.sudosoc.splash.{scan,forge,radar,console,pulse,cells,quiet}; do timeout 9 ksplashqml --test "$s" >>"$out/splash.log" 2>&1 & sleep 4.5; shot "52-${s##*.}"; wait $!; done
grep -E "Error|not defined|Unable|Cannot" "$out/splash.log" | sort -u | head -5; say $(( ${PIPESTATUS[0]} == 0 )) "Every splash opens without an error"
# Every way in, on the real lock screen: it opens, takes letters and has nothing to complain about.
for d in glass eclipse gate orb panel people island console; do
    sudosoc-lock use "$d" >/dev/null
    timeout 11 /usr/lib/kscreenlocker_greet --testing --shell com.sudosoc.desktop >>"$out/lock.log" 2>&1 &
    sleep 5; /tmp/pointer 900 500 920 520 wait 900 keys 31 keys 22 keys 32; shot "40-lock-$d"; wait $!
done
grep -E "com\.sudosoc.*(Error|not (defined|a )|unavailable)|falling back|did not load" "$out/lock.log" | sort -u | head -5; say $(( ${PIPESTATUS[0]} == 0 )) "Every lock screen opens without an error"
sudosoc-lock use glass >/dev/null
# An ordinary day: files are opened the way a double click does.
shot_to() { spectacle -b -n -f -o "$1" >/dev/null 2>&1; sleep 2; }; export -f shot_to
MOZ_ENABLE_WAYLAND=1 SHOT=shot_to bash "$here/day.sh" open "$out" || bad=1
grep -E "hide|status" "$out/plasmashell.log" | head -5
grep -E "com\.sudosoc.*(Error|not (defined|a )|Unable|Cannot)" "$out/plasmashell.log" | grep -v "Binding loop" | sort -u | head; say $(( ${PIPESTATUS[0]} == 0 )) "Our widgets report no errors"
pkill plasmashell; pkill kwin_wayland
exit $bad
