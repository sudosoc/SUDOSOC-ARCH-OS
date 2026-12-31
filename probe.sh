pacman -Syu --noconfirm --needed kwin python-dbus python-gobject wayland plasma-wayland-protocols gcc kconfig dbus libxkbcommon mesa qt6-tools >/dev/null 2>&1
useradd -m t; cd /w; install -m755 bin/sudosoc-hands /usr/local/bin/; install -D -m755 apps/search/runner.py /usr/lib/sudosoc/search/runner.py; cp apps/common/toolbox.json /usr/lib/sudosoc/; mkdir -p /usr/lib/sudosoc/arsenal; cp apps/arsenal/catalog.json /usr/lib/sudosoc/arsenal/
printf '[D-BUS Service]\nName=com.sudosoc.search\nExec=/usr/bin/python3 /usr/lib/sudosoc/search/runner.py\n' >/usr/share/dbus-1/services/com.sudosoc.search.service
mkdir -p /usr/share/kwin/scripts/sudosoc_hands; cp -r branding/shell/hands/* /usr/share/kwin/scripts/sudosoc_hands/
chmod 666 /dev/dri/* ; cat >/tmp/in.sh <<'I'
export XDG_RUNTIME_DIR=/tmp/r XDG_SESSION_TYPE=wayland XDG_CURRENT_DESKTOP=KDE LIBGL_ALWAYS_SOFTWARE=1 KWIN_WAYLAND_NO_PERMISSION_CHECKS=1 QT_FORCE_STDERR_LOGGING=1 QT_LOGGING_RULES="kwin_scripting.debug=true;qml.debug=true;js.debug=true;kwin_core.debug=false"
mkdir -p $XDG_RUNTIME_DIR; chmod 700 $XDG_RUNTIME_DIR; cd /tmp
p=/usr/share/plasma-wayland-protocols/fake-input.xml
wayland-scanner client-header $p /tmp/fake-input.h; wayland-scanner private-code $p /tmp/fake-input.c; cc -I/tmp /w/tests/pointer.c /tmp/fake-input.c -lwayland-client -lm -o /tmp/pointer
kwin_wayland --virtual --width 1906 --height 1053 --socket wayland-test --no-lockscreen >/tmp/kwin.log 2>&1 & sleep 6
export WAYLAND_DISPLAY=wayland-test; dbus-update-activation-environment --all
sudosoc-hands set bottom-left "touch /tmp/corner"; sleep 3; cat ~/.config/kwinrc
busctl --user call org.kde.KWin /Scripting org.kde.kwin.Scripting isScriptLoaded s sudosoc_hands
busctl --user call com.sudosoc.search /runner com.sudosoc.hands Do s bottom-left; sleep 2; ls -la /tmp/corner; rm -f /tmp/corner
timeout 14 dbus-monitor --session "interface='com.sudosoc.hands'" >/tmp/mon & 
/tmp/pointer 300 800 2 1050 push -8 8; sleep 3; ls -la /tmp/corner; echo "== A: push"; rm -f /tmp/corner
/tmp/pointer 300 800 0 1052 0 1052 0 1052 wait 400 0 1052 push -2 2 wait 300 push -2 2; sleep 3; ls -la /tmp/corner; echo "== B"
cat /tmp/mon; echo ==; grep -v "^$" /tmp/kwin.log | tail -40
I
runuser -u t -- env HOME=/home/t dbus-run-session -- bash /tmp/in.sh
