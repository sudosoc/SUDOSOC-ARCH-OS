#!/usr/bin/env bash
#
# The look, and SUDOSOC Settings.
#
# Everything on screen is generated from one palette by the code in
# branding/identity. This stage installs that code, runs it into
# /usr/share, and then points this account at the result. Nothing is
# selected until it is known to be on disk.

step_settings() {
    step "The SUDOSOC desktop"

    _settings_deps
    _settings_clear_old
    install_identity_code
    _settings_tools
    _settings_wallpapers
    _settings_sounds
    _settings_app
    _settings_bridges
    _settings_panels
    _settings_terminal
    _settings_monitor
    _settings_layers
    _settings_pictures
    _settings_extras
    _settings_arsenal
    _settings_one_of_each
    _settings_apply
    # By now every program has its entry: ours, Windows' and Android's.
    if have_cmd sudosoc-filetypes && [[ "${DRY_RUN:-0}" != "1" ]]; then sudo sudosoc-filetypes write || true; fi

    ok "Settings installed - open it from the menu or: sudosoc-settings"
}

_settings_deps() {
    log "What the desktop is drawn with..."
    pac_install python-pyqt6 python-pyqt6-sip python-cairocffi python-pillow \
                qt6-svg qt6-declarative ttf-jetbrains-mono noto-fonts
    # Counting updates and finding fast mirrors, for the Updates page.
    pac_install pacman-contrib fakeroot reflector || true
    if [[ "${DESKTOP:-}" == "kde" ]] || pkg_installed plasma-workspace; then
        # kvantum draws menus and buttons, aurorae draws window frames.
        pac_install kvantum aurorae kdeplasma-addons
    fi
}

# What earlier versions of this stage put somewhere else, or put in the
# wrong place, and would otherwise sit beside the new files for ever.
_settings_clear_old() {
    local p
    for p in /usr/share/desktoptheme/sudosoc /usr/share/look-and-feel/com.sudosoc.arch \
             /usr/share/sudosoc/splash /usr/share/sudosoc/plymouth-palette.script \
             /usr/lib/sudosoc/gen-plasma.py /usr/lib/sudosoc/logo.svg \
             /usr/lib/sudosoc/sudosoc_settings.py /usr/lib/sudosoc/settings /usr/lib/sudosoc/libsudosoc-kcm.so \
             /usr/share/icons/SUDOSOC /usr/share/sddm/themes/sudosoc; do
        [[ -e "$p" ]] || continue
        run sudo rm -r -- "$p"
    done
    # Styles were renamed; an old name would stop the splash being drawn.
    local style=/usr/share/sudosoc/splash-style
    if [[ -f "$style" && ! -f "$SUDOSOC_ROOT/branding/boot/styles/$(cat "$style").script" ]]; then
        run sudo rm -- "$style"
    fi
    return 0
}

_settings_tools() {
    log "Commands..."
    run sudo install -m 755 "$SUDOSOC_ROOT/bin/sudosoc-theme" /usr/local/bin/sudosoc-theme
    run sudo install -m 755 "$SUDOSOC_ROOT/bin/build-splash" /usr/lib/sudosoc/build-splash
    run sudo install -m 755 "$SUDOSOC_ROOT/bin/build-grub" /usr/lib/sudosoc/build-grub
    run sudo install -m 755 "$SUDOSOC_ROOT/bin/boot-look" /usr/lib/sudosoc/boot-look
    write_root_file /etc/systemd/system/sudosoc-boot-look.service <<'EOS'
[Unit]
Description=The splash and the boot menu, in the colours of the theme
[Service]
Type=exec
ExecStart=/usr/lib/sudosoc/boot-look settle
Nice=15
IOSchedulingClass=idle
EOS
    _settings_easy
    run sudo ln -sf /usr/lib/sudosoc/build-splash /usr/local/bin/build-splash
    run sudo ln -sf /usr/lib/sudosoc/build-grub /usr/local/bin/build-grub
    run sudo install -m 755 "$SUDOSOC_ROOT/bin/sudosoc-doctor" /usr/local/bin/sudosoc-doctor
    run sudo install -m 755 "$SUDOSOC_ROOT/bin/sudosoc" /usr/local/bin/sudosoc
    run sudo install -d -m 755 /usr/share/bash-completion/completions
    run sudo install -m 644 "$SUDOSOC_ROOT/bin/sudosoc.bash-completion" /usr/share/bash-completion/completions/sudosoc
}

# What goes without the password: one file with a fixed list in it, and a rule
# that names that file. Checked before it is put in place, because a mistake in
# sudoers is the end of sudo.
_settings_easy() {
    run sudo install -m 755 -o root -g root "$SUDOSOC_ROOT/bin/sudosoc-easy" /usr/lib/sudosoc/easy
    [[ "${DRY_RUN:-0}" == "1" ]] && return 0
    local tmp; tmp="$(mktemp)"
    printf '%s\n' '# SUDOSOC OS: what /usr/lib/sudosoc/easy lists needs no password. Delete this file to be asked again.' \
        '%wheel ALL=(root) NOPASSWD: /usr/lib/sudosoc/easy' >"$tmp"
    if sudo visudo -cqf "$tmp"; then
        sudo install -m 440 -o root -g root "$tmp" /etc/sudoers.d/zz-sudosoc-easy
    else
        warn "The rule for what needs no password is not right, so it is left out."
    fi
    rm -f -- "$tmp"
}

# The C++ between our windows and KDE. Its source stays on the machine, and
# pacman builds it again when Qt or KDE change under it.
_settings_bridges() {
    local k to=/usr/lib/sudosoc/bridge
    for k in kcm:settings term:terminal glass:glass peek:preview frame:frame; do
        run sudo install -d -m 755 "$to/${k%:*}"
        run_sh "sudo install -m 644 '$SUDOSOC_ROOT'/apps/${k#*:}/bridge/* '$to/${k%:*}/'"
    done
    run sudo install -m 755 "$SUDOSOC_ROOT/bin/build-bridges" /usr/lib/sudosoc/build-bridges
    run sudo install -d -m 755 /etc/pacman.d/hooks
    write_root_file /etc/pacman.d/hooks/90-sudosoc-bridges.hook <<'EOS'
[Trigger]
Operation = Upgrade
Type = Package
Target = qt6-base
Target = kcmutils
Target = kparts
Target = kxmlgui
Target = konsole
Target = layer-shell-qt
Target = kio
Target = dolphin
Target = kdecoration

[Action]
Description = Fitting Settings, the terminal, the preview and the window frames to the new Qt and KDE...
When = PostTransaction
Exec = /bin/sh -c '/usr/lib/sudosoc/build-bridges || true'
EOS
}

_settings_wallpapers() {
    log "Wallpapers..."
    if [[ "${DRY_RUN:-0}" == "1" ]]; then
        log "Would install $(find "$SUDOSOC_ROOT/branding/wallpapers" -name '*.jpg' | wc -l) wallpapers."
        return 0
    fi
    # An earlier version left packages that point at pictures no longer shipped.
    sudo install -d -m 755 /usr/share/wallpapers
    sudo find /usr/share/wallpapers -maxdepth 1 -name 'SUDOSOC-*' -exec rm -r -- {} +
    local f id name dir tmp size
    tmp="$(mktemp -d)"
    for f in "$SUDOSOC_ROOT"/branding/wallpapers/*.jpg; do
        id="$(basename "$f" .jpg)"
        name="${id//-/ }"; name="SUDOSOC ${name^}"
        dir="/usr/share/wallpapers/SUDOSOC-$id"
        sudo install -d -m 755 "$dir/contents/images"
        # Plasma picks a picture by the size in its name, so it has to be true.
        size="$(python3 -c 'import sys; from PIL import Image; i=Image.open(sys.argv[1]); print("%dx%d" % i.size); i.thumbnail((640,360)); i.save(sys.argv[2], quality=88)' \
            "$f" "$tmp/s.jpg")" || { warn "Skipped $id: the picture could not be read."; continue; }
        sudo install -m 644 "$f" "$dir/contents/images/$size.jpg"
        sudo install -m 644 "$tmp/s.jpg" "$dir/contents/screenshot.jpg"
        printf '{"KPlugin":{"Id":"SUDOSOC-%s","Name":"%s","License":"CC-BY-SA-4.0","Authors":[{"Name":"SUDOSOC"}]}}\n' \
            "$id" "$name" | sudo tee "$dir/metadata.json" >/dev/null
    done
    rm -r -- "$tmp"
    ok "Wallpapers installed."
}

_settings_sounds() {
    log "System sounds..."
    run sudo install -d -m 755 /usr/share/sounds/sudosoc/stereo
    run_sh "sudo install -m 644 '$SUDOSOC_ROOT'/branding/sounds/stereo/*.oga /usr/share/sounds/sudosoc/stereo/"
    run sudo install -m 644 "$SUDOSOC_ROOT/branding/sounds/index.theme" /usr/share/sounds/sudosoc/
}

_settings_app() {
    log "Settings application..."
    run sudo install -d -m 755 /usr/lib/sudosoc/settings/pages
    run_sh "sudo install -m 644 '$SUDOSOC_ROOT'/apps/settings/*.py /usr/lib/sudosoc/settings/"
    run_sh "sudo install -m 644 '$SUDOSOC_ROOT'/apps/settings/pages/*.py /usr/lib/sudosoc/settings/pages/"
    install_common_code

    install_window_command settings /usr/lib/sudosoc/settings/sudosoc_settings.py

    write_root_file /usr/share/applications/sudosoc-settings.desktop <<'EOS'
[Desktop Entry]
Type=Application
Name=Settings
Name[ar]=الإعدادات
Comment=Look, protection, Windows and Android, updates and system health
Comment[ar]=الثيمات ووضع الأمان وطبقتي ويندوز وأندرويد والصيانة
Exec=sudosoc-settings
Icon=sudosoc-settings
StartupWMClass=sudosoc-settings
Terminal=false
Categories=Settings;System;
Keywords=sudosoc;theme;security;settings;wallpaper;update;health;
Actions=themes;health;updates;

[Desktop Action themes]
Name=Themes
Name[ar]=الثيمات
Exec=sudosoc-settings Themes
Icon=preferences-desktop-theme

[Desktop Action health]
Name=System health
Name[ar]=صحة النظام
Exec=sudosoc-settings Health
Icon=utilities-system-monitor

[Desktop Action updates]
Name=Updates
Name[ar]=التحديثات
Exec=sudosoc-settings Updates
Icon=system-software-update
EOS
}

# Plasma's panels inside our window. Compiled here, against the Qt and KDE
# this machine has; without it the panels open in windows of their own.
_settings_panels() {
    pkg_installed systemsettings || return 0
    log "Bringing Plasma's settings panels into Settings..."
    pac_install gcc kcmutils
    if [[ "${DRY_RUN:-0}" == "1" ]]; then return 0; fi
    if sudo /usr/lib/sudosoc/build-bridges kcm; then
        ok "Every Plasma panel opens inside Settings."
    else
        warn "The panels could not be built in, so they open in their own windows."
    fi

    # Programs that ask for System Settings get the one Settings there is.
    # /usr/local comes first in both searches, so nothing of Plasma's is
    # replaced and removing these two files undoes it.
    write_root_file /usr/local/bin/systemsettings <<'EOS'
#!/usr/bin/env bash
# Sends "systemsettings [panel]" to SUDOSOC Settings.
for a in "$@"; do case "$a" in -*) exec /usr/bin/systemsettings "$@" ;; esac; done
[[ -x /usr/local/bin/sudosoc-settings ]] || exec /usr/bin/systemsettings "$@"
exec /usr/local/bin/sudosoc-settings "${1#systemsettings://}"
EOS
    run sudo chmod 755 /usr/local/bin/systemsettings
    run sudo install -d -m 755 /usr/local/share/applications
    # the small bar of the file manager cuts its own words short
    [[ -e /etc/xdg/dolphinrc ]] || write_root_file /etc/xdg/dolphinrc <<'EOS'
[General]
ShowStatusBar=FullWidth
EOS
    # Every connection that came or went had a popup of its own. The bar shows how
    # it stands; what failed still speaks up.
    write_root_file /etc/xdg/networkmanagement.notifyrc <<'EOS'
[Event/ConnectionActivated]
Action=
[Event/ConnectionDeactivated]
Action=
[Event/ConnectionAdded]
Action=
[Event/ConnectionRemoved]
Action=
[Event/ConnectionUpdated]
Action=
[Event/NoLongerConnected]
Action=
EOS
    # Plasma's on-screen keyboard, with the looks of ours (gen_shell.py)
    write_root_file /usr/local/share/applications/org.kde.plasma.keyboard.desktop <<'EOS'
[Desktop Entry]
Type=Application
Name=SUDOSOC Keyboard
Comment=A keyboard on the screen
Icon=input-keyboard-virtual
Exec=env QML_IMPORT_PATH=/usr/share/sudosoc/keyboard plasma-keyboard
X-KDE-Wayland-VirtualKeyboard=true
NoDisplay=true
EOS
    write_root_file /usr/local/share/applications/systemsettings.desktop <<'EOS'
[Desktop Entry]
Type=Application
Name=System Settings
Exec=/usr/local/bin/systemsettings %u
Icon=sudosoc-settings
NoDisplay=true
MimeType=x-scheme-handler/systemsettings;
EOS
}

# Our terminal: Konsole's engine in a window of our own. Compiled here like the
# bridge above; without it the command opens Konsole, so there is always one.
_settings_terminal() {
    log "SUDOSOC Terminal..."
    local lib=/usr/lib/sudosoc/terminal built=0
    pac_install konsole kparts gcc qt6-base fzf bash-completion pkgfile
    run sudo install -d -m 755 "$lib/schemes"
    run_sh "sudo install -m 644 '$SUDOSOC_ROOT'/apps/terminal/*.py '$lib/'"
    run_sh "sudo install -m 644 '$SUDOSOC_ROOT'/apps/terminal/schemes/*.json '$lib/schemes/'"
    run sudo install -m 755 "$SUDOSOC_ROOT/bin/sudosoc-scope" /usr/local/bin/sudosoc-scope
    # The prompt tells the status bar what happened, so the two go together.
    run sudo install -m 644 "$SUDOSOC_ROOT/branding/terminal/prompt.sh" "$SUDOSOC_ROOT/branding/terminal/shell.sh" /usr/share/sudosoc/
    # Which package has a command that is missing. The list is fetched now, in
    # the background, and once a day after that.
    enable_service pkgfile-update.timer
    [[ "${DRY_RUN:-0}" == "1" ]] || (sudo pkgfile --update >/dev/null 2>&1 &)
    install_window_command terminal "$lib/sudosoc_terminal.py" "set get sync help"
    write_root_file /usr/share/applications/sudosoc-terminal.desktop <<'EOS'
[Desktop Entry]
Type=Application
Name=Terminal
Name[ar]=الطرفية
Comment=Tabs, splits and a status bar that knows the mode, the scope and how the last command went
Comment[ar]=تبويبات وتقسيم وشريط حالة يعرف الوضع والنطاق ونتيجة آخر أمر
Exec=sudosoc-terminal
Icon=sudosoc-terminal
StartupWMClass=sudosoc-terminal
Terminal=false
Categories=System;TerminalEmulator;
Keywords=terminal;console;shell;command;bash;konsole;prompt;
X-KDE-Shortcuts=Ctrl+Alt+T
X-TerminalArgExec=-e
X-TerminalArgDir=--workdir=
X-TerminalArgHold=--hold
Actions=drop;tab;customise;

[Desktop Action drop]
Name=Drop down from the top
Name[ar]=انزل من فوق
Exec=sudosoc-terminal --drop
Icon=sudosoc-terminal
X-KDE-Shortcuts=Meta+Return

[Desktop Action tab]
Name=New tab
Name[ar]=تبويب جديد
Exec=sudosoc-terminal --tab
Icon=tab-new

[Desktop Action customise]
Name=Customise
Name[ar]=تخصيص
Exec=sudosoc-terminal --customise
Icon=preferences-desktop-theme
EOS
    [[ "${DRY_RUN:-0}" == "1" ]] && return 0
    if sudo /usr/lib/sudosoc/build-bridges term; then
        built=1
    else
        warn "The terminal could not be built, so sudosoc-terminal opens Konsole."
    fi

    # The one other programs open when they need a terminal.
    if have_cmd kwriteconfig6; then
        kwriteconfig6 --file kdeglobals --group General --key TerminalApplication sudosoc-terminal || true
        kwriteconfig6 --file kdeglobals --group General --key TerminalService sudosoc-terminal.desktop || true
    fi
    mkdir -p "$HOME/.config"
    printf 'sudosoc-terminal.desktop\n' >"$HOME/.config/xdg-terminals.list"

    # One terminal, whatever name it is asked for by. Konsole stays installed,
    # because it is the engine, but its name and its entry lead to ours.
    if (( built )); then
        write_root_file /usr/local/share/applications/org.kde.konsole.desktop <<'EOS'
[Desktop Entry]
Type=Application
Name=Terminal
Name[ar]=الطرفية
Exec=sudosoc-terminal
Icon=sudosoc-terminal
StartupWMClass=sudosoc-terminal
NoDisplay=true
X-SUDOSOC-Hidden=true
EOS
        write_root_file /usr/local/bin/konsole <<'EOS'
#!/bin/sh
# Konsole is the engine of SUDOSOC Terminal, so this name opens the same
# window. Konsole itself:  /usr/bin/konsole
exec sudosoc-terminal "$@"
EOS
        run sudo chmod 755 /usr/local/bin/konsole
        # Its keys are ours too, and two programs cannot have the same ones.
        if [[ "${DRY_RUN:-0}" != "1" ]]; then
            if ! grep -q '^NoExtract = usr/share/kglobalaccel/org.kde.konsole.desktop' /etc/pacman.conf; then
                sudo sed -i '0,/^\[options\]/s//&\n# SUDOSOC: Ctrl+Alt+T is our terminal\nNoExtract = usr\/share\/kglobalaccel\/org.kde.konsole.desktop/' /etc/pacman.conf
            fi
            sudo rm -f /usr/share/kglobalaccel/org.kde.konsole.desktop
            kwriteconfig6 --file kglobalshortcutsrc --group services --group org.kde.konsole.desktop --key _launch --delete 2>/dev/null || true
        fi
    fi
}

_settings_monitor() {
    log "System monitor..."
    pac_install python-psutil lsof strace smartmontools
    run sudo install -d -m 755 /usr/lib/sudosoc/monitor
    run_sh "sudo install -m 644 '$SUDOSOC_ROOT'/apps/monitor/*.py /usr/lib/sudosoc/monitor/"
    install_window_command monitor /usr/lib/sudosoc/monitor/monitor.py
    write_root_file /usr/share/applications/sudosoc-monitor.desktop <<'EOS'
[Desktop Entry]
Type=Application
Name=System Monitor
Name[ar]=مراقب النظام
Comment=Processor, memory, disks, network, processes, services, security and the journal
Comment[ar]=المعالج والذاكرة والأقراص والشبكة والعمليات والخدمات والأمان والسجل
Exec=sudosoc-monitor %u
Icon=sudosoc-monitor
StartupWMClass=sudosoc-monitor
Terminal=false
Categories=System;Monitor;
Keywords=monitor;process;task;cpu;memory;ram;disk;network;services;journal;kill;performance;
X-KDE-Shortcuts=Ctrl+Shift+Escape,Meta+Escape
Actions=processes;network;security;

[Desktop Action processes]
Name=Processes
Name[ar]=العمليات
Exec=sudosoc-monitor procs
Icon=sudosoc-monitor

[Desktop Action network]
Name=Network
Name[ar]=الشبكة
Exec=sudosoc-monitor net
Icon=preferences-system-network

[Desktop Action security]
Name=Security
Name[ar]=الأمان
Exec=sudosoc-monitor guard
Icon=preferences-security
EOS
    # One monitor, whatever name it is asked for by. Plasma's stays installed,
    # because Plasma asks for its package, but without the parts that open it: its
    # name, its entry and its shortcuts all lead to ours.
    if [[ "${DRY_RUN:-0}" != "1" ]]; then
        if ! grep -q '^NoExtract = .*plasma-systemmonitor' /etc/pacman.conf; then
            sudo sed -i '0,/^\[options\]/s//&\n# SUDOSOC: one system monitor, ours\nNoExtract = usr\/bin\/plasma-systemmonitor usr\/share\/kglobalaccel\/org.kde.plasma-systemmonitor.desktop usr\/share\/applications\/org.kde.plasma-systemmonitor.desktop/' /etc/pacman.conf
        fi
        sudo rm -f /usr/bin/plasma-systemmonitor /usr/share/kglobalaccel/org.kde.plasma-systemmonitor.desktop /usr/share/applications/org.kde.plasma-systemmonitor.desktop
        # What a session has already learned of it.
        if have_cmd kwriteconfig6; then
            local k
            for k in _launch _k_friendly_name; do kwriteconfig6 --file kglobalshortcutsrc --group services --group org.kde.plasma-systemmonitor.desktop --key "$k" --delete || true; done
            kwriteconfig6 --file kglobalshortcutsrc --group services --group sudosoc-monitor.desktop --key _launch "$(printf 'Ctrl+Shift+Esc\tMeta+Esc')" || true
        fi
    fi
    write_root_file /usr/local/bin/plasma-systemmonitor <<'EOS'
#!/bin/sh
# Plasma's monitor, asked for by name, is ours.
exec sudosoc-monitor
EOS
    run sudo chmod 755 /usr/local/bin/plasma-systemmonitor
    write_root_file /usr/local/share/applications/org.kde.plasma-systemmonitor.desktop <<'EOS'
[Desktop Entry]
Type=Application
Name=System Monitor
Name[ar]=مراقب النظام
Exec=sudosoc-monitor
Icon=sudosoc-monitor
StartupWMClass=sudosoc-monitor
NoDisplay=true
X-SUDOSOC-Hidden=true
EOS
}

# The commands of the layers that are here. "sudosoc update" runs this stage and
# not theirs, which would put packages on a machine that did without.
_settings_layers() {
    one_network_manager
    if [[ -x /usr/local/bin/sudosoc-mode ]]; then
        _harden_mode_tool
        run sudo chmod 755 /usr/local/bin/sudosoc-mode
    fi
    [[ -x /usr/local/bin/sudosoc-run-exe ]] && _windows_helper_script
    [[ -x /usr/local/bin/sudosoc-android ]] && _android_helper_script
    return 0
}

# Pictures for accounts, where Plasma's Users page looks for them too. They are
# drawn on the machine, and only when the drawings have changed.
_settings_pictures() {
    log "Pictures for user accounts..."
    local to=/usr/local/share/plasma/avatars src="$SUDOSOC_ROOT/branding/avatars" sum tmp
    pac_install python-pyqt6 qt6-svg
    [[ "${DRY_RUN:-0}" == "1" ]] && return 0
    sum="$(cat "$src"/*.py | sha256sum | cut -c1-16)"
    if [[ "$(cat "$to/.drawn" 2>/dev/null)" != "$sum" ]]; then
        tmp="$(mktemp -d)"
        if python3 "$src/gen.py" "$tmp"; then
            sudo install -d -m 755 "$to"
            sudo cp -r --no-preserve=ownership,mode "$tmp"/. "$to/"
            echo "$sum" | sudo tee "$to/.drawn" >/dev/null
        else
            warn "The pictures could not be drawn. Plasma's own are still there."
        fi
        rm -r -- "$tmp"
    fi
    # KDE's mascot goes with KDE's look, which is not ours. pacman would bring it
    # back with the next Plasma, so it is told not to; the photographs stay.
    if ! grep -q '^NoExtract = usr/share/plasma/avatars/\*Kon' /etc/pacman.conf; then
        sudo sed -i '0,/^\[options\]/s//&\n# SUDOSOC: accounts choose from our pictures, not from the mascot of KDE\nNoExtract = usr\/share\/plasma\/avatars\/*Konqi.png usr\/share\/plasma\/avatars\/Katie.png/' /etc/pacman.conf
    fi
    sudo find /usr/share/plasma/avatars -maxdepth 1 \( -name '*Konqi.png' -o -name 'Katie.png' \) -delete 2>/dev/null || true
    # The system has one welcome, its own. Plasma needs the package of KDE's, so
    # that stays, without the part that opens it and without its place in the menu.
    if ! grep -q '^NoExtract = .*kded_plasma_welcome' /etc/pacman.conf; then
        sudo sed -i '0,/^\[options\]/s//&\n# SUDOSOC: one welcome, ours\nNoExtract = usr\/lib\/qt6\/plugins\/kf6\/kded\/kded_plasma_welcome.so usr\/share\/applications\/org.kde.plasma-welcome.desktop/' /etc/pacman.conf
    fi
    sudo rm -f /usr/lib/qt6/plugins/kf6/kded/kded_plasma_welcome.so /usr/share/applications/org.kde.plasma-welcome.desktop
}

_settings_extras() {
    log "Right-click menus, open-with, inspect, shared folder, welcome..."
    # One file each, used both as a command and by our windows.
    run sudo ln -sf /usr/lib/sudosoc/open_with.py /usr/local/bin/sudosoc-open
    run sudo ln -sf /usr/lib/sudosoc/dock.py /usr/local/bin/sudosoc-dock
    run sudo ln -sf /usr/lib/sudosoc/bar.py /usr/local/bin/sudosoc-bar
    run sudo ln -sf /usr/lib/sudosoc/menu.py /usr/local/bin/sudosoc-menu
    run sudo ln -sf /usr/lib/sudosoc/keys.py /usr/local/bin/sudosoc-keys
    run sudo install -m 755 "$SUDOSOC_ROOT/bin/sudosoc-bar-state" /usr/local/bin/sudosoc-bar-state
    run sudo install -m 755 "$SUDOSOC_ROOT/apps/common/inspect_file.py" /usr/local/bin/sudosoc-inspect
    run sudo install -m 755 "$SUDOSOC_ROOT/bin/sudosoc-share" /usr/local/bin/sudosoc-share
    run sudo install -m 755 "$SUDOSOC_ROOT/bin/sudosoc-lock" /usr/local/bin/sudosoc-lock
    run sudo install -m 755 "$SUDOSOC_ROOT/bin/sudosoc-drawer" /usr/local/bin/sudosoc-drawer
    local c
    for c in control fix clean grab bring hands search; do run sudo install -m 755 "$SUDOSOC_ROOT/bin/sudosoc-$c" "/usr/local/bin/sudosoc-$c"; done
    pac_install rsync udisks2 wl-clipboard tesseract tesseract-data-eng tesseract-data-ara || warn "Without these the words on the screen cannot be copied."
    # What has to wait for a running desktop is done at the first one after an
    # installation or an update, and not again.
    write_root_file /etc/xdg/autostart/sudosoc-ready.desktop <<'EOS'
[Desktop Entry]
Type=Application
Name=SUDOSOC, first start of a version
Exec=sh -c "sudosoc-dock upgrade --once; sudosoc-hands --first; sudosoc-search --first"
X-KDE-autostart-phase=2
NoDisplay=true
OnlyShowIn=KDE;
EOS
    # One search: our part of it answers over D-Bus, and is started when asked.
    pac_install python-dbus python-gobject
    run sudo install -D -m 755 "$SUDOSOC_ROOT/apps/search/runner.py" /usr/lib/sudosoc/search/runner.py
    write_root_file /usr/share/dbus-1/services/com.sudosoc.search.service <<'EOS'
[D-BUS Service]
Name=com.sudosoc.search
Exec=/usr/bin/python3 /usr/lib/sudosoc/search/runner.py
EOS
    run sudo install -d -m 755 /usr/share/krunner/dbusplugins
    write_root_file /usr/share/krunner/dbusplugins/sudosoc-search.desktop <<'EOS'
[Desktop Entry]
Type=Service
Name=Tools, settings and actions
Name[ar]=أدوات وإعدادات وأوامر
Comment=Security tools, installed or not, pages of Settings, and things to do
Icon=sudosoc-arsenal
X-KDE-PluginInfo-Name=sudosoc_search
X-KDE-PluginInfo-Author=SUDOSOC
X-KDE-PluginInfo-License=GPL
X-KDE-PluginInfo-EnabledByDefault=true
X-Plasma-API=DBus
X-Plasma-DBusRunner-Service=com.sudosoc.search
X-Plasma-DBusRunner-Path=/runner
X-Plasma-Request-Actions-Once=true
X-Plasma-Runner-Min-Letter-Count=2
EOS
    # The names and words of every page of Settings, so that they can be found
    # without opening it.
    [[ "${DRY_RUN:-0}" == "1" ]] || QT_QPA_PLATFORM=offscreen python3 /usr/lib/sudosoc/settings/sudosoc_settings.py --index | sudo tee /usr/share/sudosoc/settings.json >/dev/null || true
    # Corners, edges and touchpad gestures.
    run sudo install -d -m 755 /usr/share/kwin/scripts/sudosoc_hands/contents/ui
    run sudo install -m 644 "$SUDOSOC_ROOT/branding/shell/hands/metadata.json" /usr/share/kwin/scripts/sudosoc_hands/
    run sudo install -m 644 "$SUDOSOC_ROOT/branding/shell/hands/contents/ui/main.qml" /usr/share/kwin/scripts/sudosoc_hands/contents/ui/
    # How windows and menus come and go, and which of them it starts with. What
    # somebody chooses is in their own file and wins over this one.
    [[ "${DRY_RUN:-0}" == "1" ]] || sudo python3 "$SUDOSOC_ROOT/branding/motion/gen.py" /usr/share/kwin/effects || warn "Our ways of moving could not be written, so KDE's are used."
    write_root_file /etc/xdg/kwinrc <<'EOS'
# SUDOSOC OS: what Motion and effects starts with.
[Plugins]
sudosoc_glassEnabled=true
sudosoc_popupsEnabled=true
scaleEnabled=false
fadingpopupsEnabled=false
blurEnabled=true
EOS
    # Only what "At login" lists starts at login, not what was open last time.
    write_root_file /etc/xdg/ksmserverrc <<'EOS'
# SUDOSOC OS: Settings > Programs > At login has the switch for this.
[General]
loginMode=emptySession
EOS
    # What a program may touch.
    pac_install bubblewrap || warn "Programs cannot be held back until bubblewrap is installed."
    run sudo install -m 755 "$SUDOSOC_ROOT/bin/sudosoc-access" /usr/local/bin/sudosoc-access
    # What has a shortcut and no place in the menu of its own.
    write_root_file /usr/share/applications/sudosoc-keys.desktop <<'EOS'
[Desktop Entry]
Type=Application
Name=Shortcuts
Name[ar]=الاختصارات
Comment=Every shortcut of the desktop on one board, each a click from being another
Exec=sudosoc-keys
Icon=sudosoc-glyph-keyboard
StartupWMClass=sudosoc-keys
Categories=Settings;
Keywords=keys;hotkeys;keyboard;shortcut;
X-KDE-Shortcuts=Meta+/
EOS
    write_root_file /usr/share/applications/sudosoc-grab.desktop <<'EOS'
[Desktop Entry]
Type=Application
Name=Copy text from the screen
Name[ar]=انسخ نص من الشاشة
Comment=Drag a box around words in a picture, a film or a window; they are on the clipboard
Exec=sudosoc-grab
Icon=sudosoc-glyph-text
Categories=Utility;
Keywords=ocr;text;picture;recognise;read;
StartupNotify=false
X-KDE-Shortcuts=Meta+Shift+T
EOS
    write_root_file /usr/share/applications/sudosoc-drawer.desktop <<'EOS'
[Desktop Entry]
Type=Application
Name=Programs
Name[ar]=البرامج
Comment=Everything on this machine, in folders
Exec=sudosoc-drawer
Icon=sudosoc-drawer
NoDisplay=true
StartupNotify=false
EOS
    # Before the theme is applied: it takes our frame only where that was built.
    if [[ "${DRY_RUN:-0}" != "1" ]] && pkg_installed kwin; then
        pac_install gcc kdecoration
        sudo /usr/lib/sudosoc/build-bridges frame || warn "The frame of the windows could not be built, so a simpler one is used."
    fi
    [[ "${DRY_RUN:-0}" == "1" ]] || sudo /usr/lib/sudosoc/build-bridges glass || warn "The glass behind the drawer could not be built, so it comes without blur."
    # Space in the file manager: what is in the file, without opening it.
    pac_install poppler bubblewrap libarchive qt6-multimedia qt6-multimedia-ffmpeg || warn "Some kinds of files will have no preview."
    run sudo install -D -m 755 "$SUDOSOC_ROOT/apps/preview/preview.py" /usr/lib/sudosoc/preview/preview.py
    run sudo ln -sf /usr/lib/sudosoc/preview/preview.py /usr/local/bin/sudosoc-preview
    write_root_file /usr/share/applications/sudosoc-preview.desktop <<'EOS'
[Desktop Entry]
Type=Application
Name=Preview
Name[ar]=معاينة
Comment=What is in a file, without opening it
Exec=sudosoc-preview %F
Icon=sudosoc-glyph-eye
StartupWMClass=sudosoc-preview
NoDisplay=true
EOS
    if [[ "${DRY_RUN:-0}" != "1" ]] && have_cmd dolphin; then
        sudo /usr/lib/sudosoc/build-bridges peek || warn "The file manager could not be taught to preview with Space. It is in the right-click menu."
    fi
    run sudo install -d -m 755 /usr/lib/sudosoc/welcome /usr/share/kio/servicemenus /usr/share/templates
    run sudo install -m 755 "$SUDOSOC_ROOT/apps/welcome/welcome.py" /usr/lib/sudosoc/welcome/welcome.py
    run sudo ln -sf /usr/lib/sudosoc/welcome/welcome.py /usr/local/bin/sudosoc-welcome
    run_sh "sudo install -m 755 '$SUDOSOC_ROOT'/branding/menus/*.desktop /usr/share/kio/servicemenus/"
    run_sh "sudo install -m 644 '$SUDOSOC_ROOT'/branding/menus/templates/*.desktop /usr/share/templates/"
    write_root_file /usr/share/applications/sudosoc-welcome.desktop <<'EOS'
[Desktop Entry]
Type=Application
Name=Welcome
Name[ar]=أهلًا
Comment=The first choices: clock, keyboard, look, protection, browser
Exec=sudosoc-welcome
Icon=sudosoc-welcome
Categories=Settings;System;
EOS
    # Opens by itself until it has been finished once.
    write_root_file /etc/xdg/autostart/sudosoc-welcome.desktop <<'EOS'
[Desktop Entry]
Type=Application
Name=Welcome
Exec=sudosoc-welcome --first
Icon=sudosoc-welcome
X-KDE-autostart-phase=2
OnlyShowIn=KDE;
EOS
}

# Every desktop needs a place to get programs, security tools or not.
_settings_arsenal() { _security_install_arsenal; }

# Two entries that do the same thing are one too many: see hidden.txt.
_settings_one_of_each() {
    log "Taking doubles out of the menu..."
    local n src to=/usr/local/share/applications
    run sudo install -d -m 755 "$to"
    while read -r n; do
        [[ -n "$n" && "$n" != \#* ]] || continue
        src="/usr/share/applications/$n.desktop"
        [[ -f "$src" && ! -e "$to/$n.desktop" ]] || continue
        run_sh "{ sed '/^NoDisplay=/d; s/^\\[Desktop Entry\\]\$/&\\nNoDisplay=true\\nX-SUDOSOC-Hidden=true/' '$src'; } | sudo tee '$to/$n.desktop' >/dev/null"
    done <"$SUDOSOC_ROOT/branding/menus/hidden.txt"

    # Discover's own notice about updates would lead back to Discover. Ours
    # comes once a day, says how many, and opens Settings.
    write_root_file /etc/systemd/user/sudosoc-updates.service <<'EOS'
[Unit]
Description=Say when updates are waiting
[Service]
Type=oneshot
ExecStart=/usr/local/bin/sudosoc-update --notify
Nice=15
EOS
    write_root_file /etc/systemd/user/sudosoc-updates.timer <<'EOS'
[Unit]
Description=Look for updates once a day
[Timer]
OnStartupSec=10min
OnUnitActiveSec=1d
RandomizedDelaySec=20min
[Install]
WantedBy=timers.target
EOS
    run sudo systemctl --global enable sudosoc-updates.timer || true
    if [[ "${DRY_RUN:-0}" != "1" && -f /etc/xdg/autostart/org.kde.discover.notifier.desktop ]]; then
        mkdir -p "$HOME/.config/autostart"
        printf '[Desktop Entry]\nType=Application\nName=Discover notifier\nHidden=true\n' >"$HOME/.config/autostart/org.kde.discover.notifier.desktop"
    fi
}

_settings_apply() {
    local theme="${SUDOSOC_THEME:-}"
    [[ -n "$theme" ]] || theme="$(cat "${XDG_STATE_HOME:-$HOME/.local/state}/sudosoc/theme" 2>/dev/null || true)"
    [[ -n "$theme" && -f "$SUDOSOC_ROOT/themes/$theme.json" ]] || theme="sudosoc"

    if [[ "${DRY_RUN:-0}" == "1" ]]; then
        log "Would generate the '$theme' theme into /usr/share and select it."
        return 0
    fi

    log "Drawing the $theme theme (about a minute)..."
    if ! sudo /usr/local/bin/sudosoc-theme system "$theme" --now; then
        warn "Part of the theme could not be generated - the lines marked [x] say which."
    fi

    # Look before selecting. A setting that names something missing leaves
    # a desktop with no frames, or an unchanged one and no clue why.
    local p missing=()
    for p in plasma/desktoptheme/sudosoc/widgets/panel-background.svg aurorae/themes/SUDOSOC/decoration.svg \
             Kvantum/SUDOSOC/SUDOSOC.svg icons/SUDOSOC/index.theme \
             plasma/shells/com.sudosoc.desktop/contents/layout.js \
             plasma/plasmoids/com.sudosoc.launcher/contents/ui/main.qml \
             plasma/plasmoids/com.sudosoc.drawer/contents/ui/main.qml \
             plasma/plasmoids/com.sudosoc.bar/contents/ui/main.qml; do
        [[ -f "/usr/share/$p" ]] || missing+=("$p")
    done
    if (( ${#missing[@]} )); then
        warn "Not selecting the new look, because these are missing from /usr/share:"
        for p in "${missing[@]}"; do warn "    $p"; done
        return 0
    fi

    _settings_login
    /usr/local/bin/sudosoc-theme apply "$theme" || warn "Could not apply it - try: sudosoc-theme apply $theme"
}

# ---------------------------------------------------------------------------
# Login screen
# ---------------------------------------------------------------------------
_settings_login() {
    local dir=/usr/share/sddm/themes/sudosoc
    have_cmd sddm || { log "SDDM is not installed - skipping the login theme."; return 0; }

    # The Qt version in the theme's metadata decides which greeter binary
    # SDDM runs. Enabling a theme whose greeter is not installed is how you
    # end up staring at a black screen, so check for it first.
    local greeter=/usr/bin/sddm-greeter-qt6
    if [[ ! -x "$greeter" ]] || ! grep -q '^QtVersion=6' "$dir/metadata.desktop"; then
        warn "This SDDM has no Qt 6 greeter - leaving the login screen as it is."
        return 0
    fi

    if ! _settings_login_loads "$greeter" "$dir"; then
        warn "The login theme did not load here - leaving SDDM on its current theme."
        # An earlier run may have selected it already, and it is the files
        # that are broken now, so the selection has to go too.
        [[ -f /etc/sddm.conf.d/10-sudosoc.conf ]] && run sudo rm -- /etc/sddm.conf.d/10-sudosoc.conf
        return 0
    fi

    # A drop-in rather than /etc/sddm.conf: the package owns that file. And
    # nothing in it but the theme - GreeterEnvironment here once replaced
    # SDDM's own and left the screen black.
    write_root_file /etc/sddm.conf.d/10-sudosoc.conf <<'EOS'
[Theme]
Current=sudosoc
CursorTheme=SUDOSOC-Blade
EOS
    ok "Login screen set."
    log "If it ever fails to appear: Ctrl+Alt+F3, log in, and run"
    log "sudo rm /etc/sddm.conf.d/10-sudosoc.conf"
}

# Load the theme for real, off screen, so one that cannot be drawn says so
# here and not at the next boot. Silence is not success: without a terminal
# Qt sends its messages to the journal, and an earlier version of this check
# read nothing, found no error in it, and passed a theme that did not parse.
# So logging is forced, and the line that says loading began is required.
_settings_login_loads() {
    local greeter="$1" dir="$2" out
    out="$(QT_FORCE_STDERR_LOGGING=1 QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software \
        timeout 8 "$greeter" --test-mode --theme "$dir" 2>&1 || true)"
    if ! grep -q "Loading file://$dir/Main.qml" <<<"$out"; then
        warn "The greeter gave no sign of loading the theme:"
        tail -n 4 <<<"$out" | sed 's/^/      /'
        return 1
    fi
    # The off-screen display is 800x800, unlike any monitor, which is the
    # point: the theme once hid its password box on every size but 1920x1080.
    if ! grep -q "sudosoc-login: password box on screen" <<<"$out"; then
        warn "The login theme loaded, but its password box is not on the screen."
        return 1
    fi
    local bad
    bad="$(grep -E "\.qml:[0-9]+|[Ff]allback|is not installed" <<<"$out" | grep -vE "Binding loop|qrc:/|propertyCache|sudosoc-login:" || true)"
    [[ -z "$bad" ]] && return 0
    head -n 5 <<<"$bad" | sed 's/^/      /'
    return 1
}
