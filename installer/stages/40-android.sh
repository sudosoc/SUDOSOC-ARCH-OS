#!/usr/bin/env bash
# The Android layer: Waydroid in an LXC container sharing the host kernel.
# This is the part that breaks most often, so every prerequisite is checked
# rather than assumed.

# Asked by install.sh before anything is downloaded. An install that stops
# to ask a question thirty minutes in is an install nobody can walk away
# from, so every choice is made up front.
ask_android() {
    [[ -n "${ANDROID:-}" ]] && return 0

    if [[ "${WSL_DETECTED:-0}" == "1" ]]; then
        ANDROID=none
        return 0
    fi

        cat <<'EN'

  Android image:

  GAPPS     Includes the Google Play Store and Google services.
        Pros: install anything from the Store; apps that need Play
              Services (banking, maps, push notifications) work.
        Cons: you must register the Android ID with Google once, by
              hand, or the Store says "device not certified".
              Heavier on RAM, and it carries Google's tracking.

  Vanilla   Clean Android with nothing from Google.
        Pros: lighter and faster, no tracking, boots with no signup.
        Cons: no Store - you sideload APKs, and anything that needs
              Play Services will refuse to run or hang.

EN
    ask_choice ANDROID "Choose an Android image:" \
        "gapps:GAPPS - with Play Store" \
        "vanilla:Vanilla - no Google" \
        "none:No Android"
    export ANDROID
}

step_android() {
    step "Android layer"

    if [[ "${WSL_DETECTED:-0}" == "1" ]]; then
        warn "Under WSL - Waydroid cannot run. Skipping this layer."
        return 0
    fi

    # Normally already answered up front; this covers a direct call.
    ask_android

    [[ "$ANDROID" == "none" ]] && { log "Skipping the Android layer."; return 0; }

    local ready=1
    _android_binder || { ready=0; warn "Continuing, but Android will not start until binder works."; }
    _android_install_waydroid || return 0
    _android_init "$ANDROID"
    _android_integration
    # Lets Android and you both write to the shared folder.
    aur_install bindfs || warn "Without bindfs the shared folder will not reach Android."
    _android_helper_script
    _android_apk_association

    if [[ "${DRY_RUN:-0}" != "1" && ! -f /var/lib/waydroid/waydroid.cfg ]]; then ready=0; fi
    if (( ! ready )); then
        warn "The Android layer is not ready. The lines above say why; once that is fixed:"
        warn "    ./install.sh --only=android --android=$ANDROID"
        return 0
    fi
    ok "Android layer ready"
    if [[ "$ANDROID" == "gapps" ]]; then
        cat <<'EN'

  -- One step you have to do after first boot --
  Play Store will say "Device is not Certified" until you register it:

1.  sudosoc-android register
2.  Copy the number it prints
3.  Open google.com/android/uncertified and sign in
4.  Paste the number and press Register
5.  Wait 10-20 minutes, then:  sudosoc-android restart

EN
    fi
}

# Waydroid needs three things, and a module file sitting on disk is none of
# them: the binder filesystem registered in the kernel, binderfs mounted at
# /dev/binderfs, and both still true after a reboot.
#
# The Rust binder driver that current Arch kernels ship registers binderfs
# but creates no /dev/binder, /dev/hwbinder or /dev/vndbinder nodes at all --
# Waydroid allocates its own through binder-control. So the old check for
# those nodes was looking for something that is never supposed to be there,
# and `modinfo` only ever proved the module existed, not that it was loaded.
_android_binder() {
    log "Setting up binder..."

    local loaded_module=""

    if ! _binder_fs_registered; then
        local m
        for m in rust_binder binder_linux binder; do
            if sudo modprobe "$m" 2>/dev/null; then
                loaded_module="$m"
                log "Loaded kernel module: $m"
                break
            fi
        done
    fi

    if ! _binder_fs_registered; then
        log "No binder in this kernel - building binder_linux-dkms..."
        aur_install binder_linux-dkms || true
        write_root_file /etc/modprobe.d/sudosoc-binder.conf <<'EOF'
# SUDOSOC OS - the DKMS binder needs its devices named explicitly
options binder_linux devices=binder,hwbinder,vndbinder
EOF
        sudo modprobe binder_linux devices=binder,hwbinder,vndbinder 2>/dev/null \
            && loaded_module="binder_linux"
    fi

    if ! _binder_fs_registered; then
        warn "The binder filesystem is still not available. Android cannot start."
        return 1
    fi
    ok "binder filesystem registered"

    if ! mountpoint -q /dev/binderfs 2>/dev/null; then
        run sudo mkdir -p /dev/binderfs
        run sudo mount -t binder none /dev/binderfs \
            || warn "Could not mount binderfs."
    fi

    if [[ -e /dev/binderfs/binder-control ]]; then
        ok "binderfs mounted at /dev/binderfs"
    else
        warn "binderfs has no binder-control - Android will not start."
    fi

    _binder_persist "$loaded_module"
}

_binder_fs_registered() { grep -qw binder /proc/filesystems 2>/dev/null; }

# Make it survive a reboot: load the module, recreate the mount point, mount.
_binder_persist() {
    local mod="${1:-}"

    if [[ -n "$mod" ]]; then
        write_root_file /etc/modules-load.d/sudosoc-waydroid.conf <<EOF
# SUDOSOC OS - Waydroid needs binder at boot
$mod
EOF
    fi

    # systemd clears /dev on every boot, so the mount point is recreated here.
    write_root_file /etc/tmpfiles.d/sudosoc-waydroid.conf <<'EOF'
# SUDOSOC OS - mount point for binderfs
d! /dev/binderfs 0755 root root
EOF

    # nofail keeps a kernel without binder from dropping the boot to a shell.
    if grep -q '/dev/binderfs' /etc/fstab 2>/dev/null; then
        log "fstab already mounts binderfs"
    else
        log "Adding binderfs to fstab..."
        run_sh "printf 'none /dev/binderfs binder nofail 0 0\n' | sudo tee -a /etc/fstab >/dev/null"
    fi
}

_android_install_waydroid() {
    log "Waydroid..."
    smart_install waydroid
    if ! pkg_installed waydroid; then
        warn "Waydroid did not install - skipping the Android layer."
        return 1
    fi

    # The container service must exist before init writes its config.
    enable_service waydroid-container.service
    run sudo systemctl start waydroid-container.service || true
    return 0
}

_android_init() {
    local variant="$1"
    log "Downloading the Android image ($variant) - this takes a while..."

    if [[ -f /var/lib/waydroid/waydroid.cfg ]]; then
        warn "Waydroid is already initialised. To change image: sudo waydroid init -f"
        return 0
    fi

    if [[ "$variant" == "gapps" ]]; then
        run sudo waydroid init -s GAPPS \
            || warn "waydroid init with GAPPS failed."
    else
        run sudo waydroid init \
            || warn "waydroid init failed."
    fi
}

WAYDROID_BASE_PROP=/var/lib/waydroid/waydroid_base.prop

# `waydroid prop set` only touches a RUNNING session and is forgotten when
# it stops, so calling it during install set nothing at all. Properties that
# must survive belong in waydroid_base.prop, applied with `waydroid upgrade -o`.
# Written idempotently: re-running the installer must not pile up duplicates.
_waydroid_set_prop() {
    local key="$1" value="$2"
    printf '    %s> %s=%s%s\n' "$C_DIM" "$key" "$value" "$C_RESET"
    [[ "${DRY_RUN:-0}" == "1" ]] && return 0

    sudo touch "$WAYDROID_BASE_PROP"
    sudo sed -i "/^${key}=/d" "$WAYDROID_BASE_PROP"
    printf '%s=%s\n' "$key" "$value" | sudo tee -a "$WAYDROID_BASE_PROP" >/dev/null
}

_android_integration() {
    log "Configuring desktop integration..."

    # One Android screen rather than a window per app. multi_windows=true
    # gives each app its own host window, but then `waydroid show-full-ui`
    # has no display surface to draw into and SystemUI aborts, so the two
    # cannot both be on. Full UI is the safer default; switch this to true
    # and launch apps with `waydroid app launch <pkg>` instead.
    _waydroid_set_prop persist.waydroid.multi_windows false

    # Setting ro.hardware.egl / ro.hardware.gralloc here does nothing:
    # Waydroid probes the host GPU at session start and overwrites both.
    # Verified on a VMware guest -- the file said swiftshader, the container
    # reported mesa. Do not add them back; fix the host side instead.
    if [[ "${VIRT_TYPE:-}" == "vmware" ]]; then
        warn "VMware guest: Android will install and run, but will not render."
        warn "Waydroid's Mesa has no vmwgfx driver, so EGL gets no device and the"
        warn "window stays black. This is a limitation of the image, not of this setup."
        warn "Android works on real hardware with Intel or AMD graphics, or in QEMU/KVM with virgl."
    fi

    # Properties in the base file only take effect once they are applied.
    log "Applying properties..."
    run sudo waydroid upgrade -o \
        || warn "waydroid upgrade -o failed; properties may not be active."

    # Most Play Store apps ship ARM-only native libraries. On an x86_64
    # machine they need a translation layer or they crash on launch.
    if [[ "$(uname -m)" == "x86_64" ]]; then
        log "Adding ARM translation for apps with no x86 build..."
        if aur_install waydroid-script-git; then
            run_sh "sudo waydroid-extras install libndk" \
                || warn "libndk failed - ARM-only apps will not run. Try: sudo waydroid-extras install libhoudini"
        else
            warn "waydroid-script-git did not install - ARM-only apps may crash."
        fi
    fi
}

_android_helper_script() {
    write_root_file /usr/local/bin/sudosoc-android <<'EOF'
#!/usr/bin/env bash
# SUDOSOC OS - one command for the Android layer.
set -uo pipefail

usage() {
    cat <<'USAGE'
sudosoc-android <command>

  start                start Android
  stop                 stop Android
  restart              stop then start
  status               show the current state
  ui                   open the full Android screen
  install <file.apk>   install an app
  remove  <package>    remove an app
  apps                 list installed apps
  shell                a shell inside Android
  register             print the Android ID for Play Store registration
  logs                 show the container log
USAGE
}

case "${1:-}" in
    start)
        # binderfs lives in /dev, which systemd clears on every boot. The
        # fstab entry normally remounts it; this covers the case where it
        # did not, so starting never fails for a reason nobody can see.
        if ! mountpoint -q /dev/binderfs 2>/dev/null; then
            echo "binderfs is not mounted, mounting it..."
            sudo mkdir -p /dev/binderfs
            sudo mount -t binder none /dev/binderfs \
                || { echo "Could not mount binderfs. Android cannot start." >&2; exit 1; }
        fi
        [[ -e /dev/binderfs/binder-control ]] \
            || { echo "binderfs has no binder-control. Android cannot start." >&2; exit 1; }

        sudo systemctl start waydroid-container.service
        waydroid session start >/dev/null 2>&1 &

        # Saying "started" after a fixed sleep is a guess, not a result.
        # Wait for the session to actually report RUNNING.
        printf 'Starting Android'
        for i in $(seq 1 60); do
            if waydroid status 2>/dev/null | grep -qi 'Session:.*RUNNING'; then
                echo; echo "Android is running."
                command -v sudosoc-share >/dev/null && sudosoc-share android \
                    && echo "Shared folder: Internal storage > Shared"
                exit 0
            fi
            printf '.'; sleep 2
        done
        echo
        echo "Android did not come up within 120s." >&2
        waydroid status 2>&1 | sed 's/^/  /' >&2
        echo "Look at why with:  sudo waydroid log | tail -40" >&2
        exit 1
        ;;
    stop)
        waydroid session stop 2>/dev/null
        sudo systemctl stop waydroid-container.service
        echo "Android stopped."
        ;;
    restart) "$0" stop >/dev/null 2>&1; sleep 2; exec "$0" start ;;
    status)
        systemctl is-active --quiet waydroid-container.service \
            && echo "container: running" || echo "container: stopped"
        mountpoint -q /dev/binderfs 2>/dev/null \
            && echo "binderfs:  mounted" || echo "binderfs:  NOT mounted"
        waydroid status 2>/dev/null || true
        ;;
    ui)      waydroid show-full-ui ;;
    install)
        [[ -f "${2:-}" ]] || { echo "File not found: ${2:-}" >&2; exit 1; }
        waydroid app install "$2" && echo "Installed: $(basename "$2")"
        ;;
    remove)
        [[ -n "${2:-}" ]] || { echo "Give a package name." >&2; exit 2; }
        waydroid app remove "$2"
        ;;
    apps)    waydroid app list ;;
    shell)   sudo waydroid shell ;;
    register)
        echo "Fetching the Android ID..."
        sudo waydroid shell -- sh -c \
            'ANDROID_RUNTIME_ROOT=/apex/com.android.runtime ANDROID_DATA=/data ANDROID_TZDATA_ROOT=/apex/com.android.tzdata ANDROID_I18N_ROOT=/apex/com.android.i18n sqlite3 /data/data/com.google.android.gsf/databases/gservices.db "select * from main where name = \"android_id\";"' \
            2>/dev/null || echo "Not found - check you are on the GAPPS image and Android is running."
        echo
        echo "Register it at: https://google.com/android/uncertified"
        ;;
    logs)    sudo journalctl -u waydroid-container.service -n 80 --no-pager ;;
    *)       usage; exit 2 ;;
esac
EOF
    run sudo chmod 755 /usr/local/bin/sudosoc-android
}

# Double-clicking an APK installs it into the Android layer.
_android_apk_association() {
    log "Associating APK files..."
    [[ "${DRY_RUN:-0}" == "1" ]] && return 0

    local app_dir="$HOME/.local/share/applications"
    mkdir -p "$app_dir"
    cat >"$app_dir/sudosoc-apk-install.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=Install in Android (SUDOSOC)
Name[ar]=تنصيب في أندرويد
Exec=/usr/local/bin/sudosoc-android install %f
Icon=waydroid
Terminal=true
NoDisplay=true
MimeType=application/vnd.android.package-archive;
Categories=Utility;
EOF
    update-desktop-database "$app_dir" >/dev/null 2>&1 || true
    xdg-mime default sudosoc-apk-install.desktop application/vnd.android.package-archive 2>/dev/null || true
}
