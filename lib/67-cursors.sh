#!/usr/bin/env bash
# The SUDOSOC cursor theme.
#
# Built at install time from the vector source rather than shipped as
# rendered bitmaps: five sizes of twenty-odd shapes is a lot of binary to
# carry in a repository, and the drawing is a few hundred lines.

step_cursors() {
    step "Cursor theme"

    if ! have_cmd python3; then
        warn "python3 is missing - cursor theme skipped."
        return 0
    fi
    # cairo is the only thing the drawing needs.
    pkg_installed python-cairocffi || pac_install python-cairocffi
    python3 -c "import cairocffi" 2>/dev/null || {
        warn "python-cairocffi is unavailable - cursor theme skipped."
        warn "Everything else is unaffected."
        return 0
    }

    log "Drawing cursors..."
    local tmp
    tmp="$(mktemp -d)"
    if ! python3 "$SUDOSOC_ROOT/branding/cursors/make-cursors.py" "$tmp"; then
        warn "The cursor build failed - leaving the current theme alone."
        rm -rf "$tmp"
        return 0
    fi

    run sudo install -d -m 755 /usr/share/icons
    run_sh "sudo cp -r '$tmp/SUDOSOC-Blade' /usr/share/icons/"
    rm -rf "$tmp"

    # X11 and the toolkits read this from several places; setting all of
    # them is the difference between the pointer changing everywhere and
    # changing only inside Qt applications.
    if have_cmd kwriteconfig6; then
        run kwriteconfig6 --file kcminputrc --group Mouse \
            --key cursorTheme SUDOSOC-Blade
    fi
    write_root_file /usr/share/icons/default/index.theme <<'IDX'
[Icon Theme]
Inherits=SUDOSOC-Blade
IDX
    run_sh "printf 'Xcursor.theme: SUDOSOC-Blade\nXcursor.size: 32\n' | sudo tee /etc/X11/Xresources.sudosoc >/dev/null"

    ok "Cursor theme installed - SUDOSOC Blade."
    log "Log out and back in for it to apply everywhere."
}
