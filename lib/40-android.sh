#!/usr/bin/env bash
# The Android layer: Waydroid in an LXC container sharing the host kernel.
# This is the part that breaks most often, so every prerequisite is checked
# rather than assumed.

step_android() {
    step "طبقة أندرويد"

    if [[ "${WSL_DETECTED:-0}" == "1" ]]; then
        warn "إحنا جوه WSL — Waydroid مش هيشتغل. اتخطّينا الطبقة دي."
        return 0
    fi

    if [[ -z "${ANDROID:-}" ]]; then
        cat <<'INFO'

  نسخة أندرويد:

  GAPPS     فيها Google Play Store وخدمات جوجل.
            المميزات: تنزّل أي تطبيق من المتجر عادي، والتطبيقات اللي
                      بتطلب Play Services (بنوك، خرايط، إشعارات) تشتغل.
            العيوب:  محتاجة تسجّل Android ID مرة واحدة عند جوجل يدوياً
                      وإلا Play Store هيقول "device not certified".
                      أتقل في الرام، وفيها تتبّع من جوجل.

  Vanilla   أندرويد نضيف من غير أي حاجة من جوجل.
            المميزات: أخف وأسرع، مفيش تتبّع، بتقلع فوراً من غير تسجيل.
            العيوب:  مفيش متجر — بتنزّل APK بنفسك، وأي تطبيق محتاج
                      Play Services هيرفض يشتغل أو هيعلّق.

INFO
        ask_choice ANDROID "اختار نسخة أندرويد:" \
            "gapps:GAPPS — بمتجر Play" \
            "vanilla:Vanilla — من غير جوجل" \
            "none:من غير أندرويد"
    fi

    [[ "$ANDROID" == "none" ]] && { log "اتخطّينا طبقة أندرويد."; return 0; }

    _android_binder
    _android_install_waydroid
    _android_init "$ANDROID"
    _android_integration
    _android_helper_script
    _android_apk_association

    ok "طبقة أندرويد جاهزة"
    if [[ "$ANDROID" == "gapps" ]]; then
        cat <<'NOTE'

  ── خطوة مطلوبة منك بعد أول تشغيل ──
  Play Store هيقول "Device is not Certified" لحد ما تسجّل الجهاز:

    1.  sudosoc-android register
    2.  انسخ الرقم اللي هيطلع
    3.  افتح google.com/android/uncertified وسجّل دخول بحسابك
    4.  الصق الرقم واضغط Register
    5.  استنى 10-20 دقيقة، بعدين:  sudosoc-android restart

NOTE
    fi
}

_android_binder() {
    log "بتأكد من binder…"
    if [[ "${BINDER_STATE:-}" == "needs-dkms" ]]; then
        log "النواة محتاجة binder من الـ DKMS…"
        aur_install binder_linux-dkms

        write_root_file /etc/modules-load.d/binder_linux.conf <<'EOF'
# SUDOSOC OS — Waydroid needs binder at boot
binder_linux
EOF
        write_root_file /etc/modprobe.d/binder_linux.conf <<'EOF'
# SUDOSOC OS — Waydroid expects these three binder devices
options binder_linux devices=binder,hwbinder,vndbinder
EOF
        run sudo modprobe binder_linux devices=binder,hwbinder,vndbinder \
            || warn "ماقدرتش أحمّل binder_linux دلوقتي — جرّب بعد إعادة التشغيل."
    else
        ok "النواة فيها binder جاهز"
    fi
}

_android_install_waydroid() {
    log "Waydroid…"
    smart_install waydroid
    pkg_installed waydroid || die "Waydroid مااتنصّبش."

    # The container service must exist before init writes its config.
    enable_service waydroid-container.service
    run sudo systemctl start waydroid-container.service || true
}

_android_init() {
    local variant="$1"
    log "بنزّل صورة أندرويد ($variant) — ده بياخد وقت…"

    if [[ -f /var/lib/waydroid/waydroid.cfg ]]; then
        warn "Waydroid متهيّأ بالفعل. لو عايز تغيّر النسخة: sudo waydroid init -f"
        return 0
    fi

    if [[ "$variant" == "gapps" ]]; then
        run sudo waydroid init -s GAPPS || die "فشل تهيئة Waydroid بنسخة GAPPS."
    else
        run sudo waydroid init || die "فشل تهيئة Waydroid."
    fi
}

_android_integration() {
    log "بظبط التكامل مع سطح المكتب…"

    # Free-floating windows per app instead of one big Android screen —
    # this is what makes Android apps feel like native ones.
    run_sh "sudo waydroid prop set persist.waydroid.multi_windows true" || true

    # No GPU passthrough means no hardware gralloc; without this fallback
    # Waydroid starts and shows a black screen.
    if [[ "${IS_VM:-0}" == "1" ]]; then
        log "بيئة وهمية — بفعّل الرسم البرمجي كاحتياطي…"
        run_sh "sudo waydroid prop set ro.hardware.gralloc default" || true
        run_sh "sudo waydroid prop set ro.hardware.egl swiftshader" || true
        warn "لو فعّلت 3D acceleration في الـ VM، شيل الخاصيتين دول عشان يستخدم الكارت."
    fi

    # Most Play Store apps ship ARM-only native libraries. On an x86_64
    # machine they need a translation layer or they crash on launch.
    if [[ "$(uname -m)" == "x86_64" ]]; then
        log "بضيف ترجمة ARM للتطبيقات اللي مش فيها نسخة x86…"
        if aur_install waydroid-script-git; then
            run_sh "sudo waydroid-extras install libndk" \
                || warn "فشل تركيب libndk — التطبيقات اللي ARM بس مش هتشتغل. جرّب: sudo waydroid-extras install libhoudini"
        else
            warn "ماقدرتش أنصّب waydroid-script-git — التطبيقات اللي ARM بس ممكن تقع."
        fi
    fi
}

_android_helper_script() {
    write_root_file /usr/local/bin/sudosoc-android <<'EOF'
#!/usr/bin/env bash
# SUDOSOC OS — one command for the Android layer.
set -uo pipefail

usage() {
    cat <<'USAGE'
sudosoc-android <command>

  start       شغّل أندرويد
  stop        اقفل أندرويد
  restart     اقفل وشغّل تاني
  status      اعرض الحالة
  ui          افتح شاشة أندرويد الكاملة
  install <file.apk>   نصّب تطبيق
  remove  <package>    امسح تطبيق
  apps        اعرض التطبيقات المتنصّبة
  shell       ادخل على shell جوه أندرويد
  register    اعرض Android ID لتسجيل Play Store
  logs        اعرض سجل الحاوية
USAGE
}

case "${1:-}" in
    start)
        sudo systemctl start waydroid-container.service
        waydroid session start >/dev/null 2>&1 &
        sleep 3; echo "أندرويد اشتغل."
        ;;
    stop)
        waydroid session stop 2>/dev/null
        sudo systemctl stop waydroid-container.service
        echo "أندرويد اتقفل."
        ;;
    restart) "$0" stop; sleep 2; "$0" start ;;
    status)
        systemctl is-active --quiet waydroid-container.service \
            && echo "الحاوية: شغالة" || echo "الحاوية: واقفة"
        waydroid status 2>/dev/null || true
        ;;
    ui)      waydroid show-full-ui ;;
    install)
        [[ -f "${2:-}" ]] || { echo "مش لاقي الملف: ${2:-}" >&2; exit 1; }
        waydroid app install "$2" && echo "اتنصّب: $(basename "$2")"
        ;;
    remove)
        [[ -n "${2:-}" ]] || { echo "اكتب اسم الحزمة." >&2; exit 2; }
        waydroid app remove "$2"
        ;;
    apps)    waydroid app list ;;
    shell)   sudo waydroid shell ;;
    register)
        echo "بجيب Android ID…"
        sudo waydroid shell -- sh -c \
            'ANDROID_RUNTIME_ROOT=/apex/com.android.runtime ANDROID_DATA=/data ANDROID_TZDATA_ROOT=/apex/com.android.tzdata ANDROID_I18N_ROOT=/apex/com.android.i18n sqlite3 /data/data/com.google.android.gsf/databases/gservices.db "select * from main where name = \"android_id\";"' \
            2>/dev/null || echo "مش لاقي الرقم — اتأكد إنك على نسخة GAPPS وإن أندرويد شغال."
        echo
        echo "سجّل الرقم ده على: https://google.com/android/uncertified"
        ;;
    logs)    sudo journalctl -u waydroid-container.service -n 80 --no-pager ;;
    *)       usage; exit 2 ;;
esac
EOF
    run sudo chmod 755 /usr/local/bin/sudosoc-android
}

# Double-clicking an APK installs it into the Android layer.
_android_apk_association() {
    log "بربط ملفات APK…"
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
