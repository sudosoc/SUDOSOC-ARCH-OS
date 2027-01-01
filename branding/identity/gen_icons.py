#!/usr/bin/env python3
"""
The icon theme.

  gen_icons.py <palette.json> <datadir>

  apps, preferences   a drawing of the thing itself, at every size
  devices             the same drawings from 24 pixels up; below that a
                      tray or a toolbar wants a glyph, and gets one
  places              dark blue folders, each with its subject on the front
  mimetypes           an off-white sheet with a coloured band and its type
  symbolic            single-colour glyphs in the colour of the text around

The drawings are in art.py. The glyph outlines are Material Symbols Sharp by
Google, under the Apache License 2.0; the map from names to glyphs is ours.
Programs that have a logo of their own keep it.
"""
import json
import re
import sys
from pathlib import Path
import art
from core import load, mark_flat, mix, write

HERE = Path(__file__).parent
G = json.loads((HERE / "icons/glyphs.json").read_text())
NAMES = json.loads((HERE / "icons/names.json").read_text())


def glyph(name, x, y, size, fill, extra=""):
    k = size / 960
    return f'<g transform="translate({x:g} {y+size:g}) scale({k:g})"><path d="{G[name]}" fill="{fill}" {extra}/></g>'


# Things that cannot be taken back are red wherever they are offered.
DANGER = {"edit-delete", "edit-delete-shred", "trash-empty", "delete", "edit-delete-remove"}


def symbolic(name, c, danger=False):
    k, cls = 22 / 960, "NegativeText" if danger else "Text"
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="22" height="22" viewBox="0 0 22 22">'
            f'<style id="current-color-scheme" type="text/css">.ColorScheme-{cls}{{color:{c["line"] if danger else c["text"]};}}</style>'
            f'<g transform="translate(0 22) scale({k:.5f})"><path class="ColorScheme-{cls}" fill="currentColor" d="{G[name]}"/></g></svg>\n')


def own(name, c, danger=False):
    """The same, from our own glyphs: the red part stays red."""
    a, b, fill, red = (OWN[name].split("|") + ["", "", ""])[:4]
    cls = "NegativeText" if danger else "Text"
    st = 'fill="none" stroke-width="1.9" stroke-linecap="square" stroke-miterlimit="8"'
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="22" height="22" viewBox="0 0 24 24">'
            f'<style id="current-color-scheme" type="text/css">.ColorScheme-{cls}{{color:{c["line"] if danger else c["text"]};}}</style>'
            + (f'<path class="ColorScheme-{cls}" fill="currentColor" fill-rule="evenodd" d="{fill}"/>' if fill else "")
            + (f'<path class="ColorScheme-{cls}" stroke="currentColor" {st} d="{a}"/>' if a else "")
            + (f'<path fill="{c["line"]}" d="{red}"/>' if red else "") + (f'<path stroke="{c["line"]}" {st} d="{b}"/>' if b else "") + "</svg>\n")


# glyph of Google's -> ours. What is not here is a verb of an editor, where a
# plain arrow or letter is all there is to draw.
OURS = dict(x.split(":") for x in """add:plus check:tick close:cancel edit:edit arrow_back:left arrow_forward:right arrow_upward:up arrow_downward:down keep:pin visibility:eye preview:eye visibility_off:eye-off
 power_settings_new:power power:power restart_alt:restart refresh:restart sync:restart bedtime:sleep ac_unit:hibernate lock:lock password:lock lock_open:unlock logout:logout login:login person:user manage_accounts:user group:users
 swap_horiz:switch keyboard:keyboard science:flask shield:shield download:download upload:upload ios_share:upload terminal:terminal photo_camera:camera memory:chip settings:gear tune:sliders handyman:wrench build:wrench desktop_windows:session monitor:session tv:session
 more_vert:more grid_view:grid view_list:list list:list format_list_bulleted:list search:search zoom_in:search folder:folder folder_open:folder delete:trash delete_forever:trash star:star layers:layers tab:tabs public:globe language:globe explore:globe bolt:bolt key:key vpn_key:key
 wifi:wifi wifi_find:wifi signal_wifi_off:wifi-off lan:nodes account_tree:nodes devices:nodes hub:nodes comment:chat developer_board:board bug_report:bug monitoring:pulse mobile:phone hard_drive:disk save:disk description:file draft:file window:windows fingerprint:fingerprint
 receipt_long:log schedule:clock history:clock code:code music_note:music library_music:music image:image wallpaper:image stadia_controller:game android:android deployed_code:box work:office undo:undo redo:redo play_arrow:play pause:pause stop:stop skip_previous:back skip_next:skip
 text_fields:text link:link bluetooth:bluetooth volume_up:volume volume_down:volume-low volume_mute:volume-low volume_off:volume-off mic:mic mic_off:mic-off brightness_7:sun brightness_5:sun light_mode:sun airplanemode_inactive:plane notifications:bell notifications_off:bell-off
 calendar_month:calendar cloud:cloud call:phone mail:mail print:print content_copy:copy file_copy:copy home:home warning:warning error:warning info:info help:help mop:broom bookmark:book apps:apps menu:menu thermostat:pulse""".split())
# What the table gets wrong, by name.
NAMED = dict(x.split(":") for x in """keyboard-enter:enter keyboard-caps-locked:caps keyboard-caps-enabled:caps keyboard-caps-disabled:caps input-keyboard-virtual-hide:down globe:globe edit-clear-locationbar-rtl:erase
 player-volume-muted:volume-off notification-disabled:bell-off gtk-cancel:cancel gtk-close:cancel gtk-quit:logout gtk-ok:tick gtk-yes:tick gtk-apply:tick gtk-no:cancel gtk-stop:stop gtk-add:plus gtk-edit:edit gtk-clear:broom
 preferences-system-search:search system-users:users user-group-new:users user-group-properties:users user-group-delete:users system-hibernate:hibernate system-suspend-hibernate:hibernate system-switch-user:switch input-keyboard-virtual:keyboard weather-clear:sun weather-clouds:cloud
 night-light:moon redshift-status-on:moon preferences-desktop-theme-dark:moon""".split())
OWN = dict(re.findall(r'"([\w-]+)": "([^"]*)"', next(p for p in (HERE.parent / "shell/common/glyphs.js", Path("/usr/share/sudosoc/shell/common/glyphs.js")) if p.exists()).read_text()))


def grad(id_, a, b, x2=0, y2=1):
    return (f'<linearGradient id="{id_}" x1="0" y1="0" x2="{x2}" y2="{y2}"><stop offset="0" stop-color="{a}"/>'
            f'<stop offset="1" stop-color="{b}"/></linearGradient>')


def head(defs, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">'
            f'<defs>{defs}</defs>{body}</svg>\n')


def folder(k, subject=None, tint=None, plain=None):
    base = tint or mix(k.c["deep"], "#4F86D6", .34)
    back, a, b = mix(base, "#000000", .42), mix(base, "#FFFFFF", .16), mix(base, "#000000", .34)
    s = (k.under(rx=25) + k.p("M4,15 A5,5 0 0 1 9,10 H23 Q26,10 28,12.4 L30.4,15 H55 A5,5 0 0 1 60,20 V46 A6,6 0 0 1 54,52 H10 A6,6 0 0 1 4,46 Z", back) + k.r(8, 18.5, 48, 14, "W", 2)
         + k.p("M4,28 A5,5 0 0 1 9,23 H55 A5,5 0 0 1 60,28 V49 A6,6 0 0 1 54,55 H10 A6,6 0 0 1 4,49 Z", "url(#f)", "#FFFFFF33", 1)
         + k.p("M60,40 V49 A6,6 0 0 1 54,55 H45 Z", k.line))
    if subject:
        # what the folder is for, standing in front of it
        s += f'<g transform="translate(17 23.5) scale(.53)">{subject(k)}</g>'
    if plain:
        s += k.g(plain, 19, 26, 25, k.white)
    return head(k.defs + grad("f", a, b), s)


def sheet(k, glyph, ink, label=""):
    s = (k.under(rx=20) + k.p("M11,3 H42 L54,15 V59 H11 Z", "W", k.edge, 1.2) + k.p("M42,3 L54,15 H42 Z", ink)
         + k.g(glyph, 19, 12.5 if label else 18, 27, ink) + k.p("M11,42 H54 V54 A5,5 0 0 1 49,59 H16 A5,5 0 0 1 11,54 Z", ink))
    if label:
        s += (f'<text x="32.5" y="54.6" text-anchor="middle" font-family="Chakra Petch,sans-serif" font-weight="700" '
              f'font-size="{12.5 if len(label) < 4 else 10.5}" letter-spacing=".6" fill="#FFFFFF">{label}</text>')
    return head(k.defs, s)


FOLDERS = {   # drawn subject -> names
    None: "folder inode-directory folder-blue stock_folder",
    art.house: "user-home folder-home", art.display: "user-desktop folder-desktop desktop", art.notes: "folder-documents folder-text folder-txt", art.download: "folder-download folder-downloads",
    art.music: "folder-music folder-sound library-music", art.picture: "folder-pictures folder-picture folder-image folder-images", art.movie: "folder-videos folder-video",
    art.users: "folder-publicshare folder-public", art.server: "folder-remote network-workgroup", art.nodes: "folder-network", art.cloud: "folder-cloud folder-onedrive folder-gdrive folder-dropbox folder-owncloud",
    art.code: "folder-development folder-script folder-html", art.panes: "folder-windows", art.android: "folder-android", art.terminal: "folder-root", art.padlock: "folder-locked folder-encrypted",
    art.clock: "folder-recent folder-temp", art.gamepad: "folder-games", art.mail: "folder-mail", art.printer: "folder-print", art.database: "folder-database",
    art.package: "folder-tar folder-flatpak folder-snap folder-appimage", art.container: "folder-docker", art.log: "folder-log", art.book: "folder-book folder-library", art.warning: "folder-important",
}
PLAIN = {"star": "folder-favorites folder-bookmark favorites", "commit": "folder-git", "file_copy": "folder-templates", "lock_open": "folder-unlocked folder-decrypted",
         "sticky_note_2": "folder-notes", "dashboard": "folder-activities"}
TINT = {"folder-red": "#8E1B24", "folder-black": "#1C1F24", "folder-grey": "#4A4F58", "folder-green": "#2F5B3A", "folder-orange": "#9A5418",
        "folder-yellow": "#8C7118", "folder-violet": "#4B2F78", "folder-magenta": "#7A2458", "folder-cyan": "#1D5F6B", "folder-brown": "#57402E"}

FILES = [   # glyph, ink, label, names
    ("draft", "steel", "", "text-x-generic text-plain unknown application-octet-stream none application-x-zerosize text-x-readme"),
    ("description", "blue", "DOC", "x-office-document application-msword application-vnd.oasis.opendocument.text application-vnd.openxmlformats-officedocument.wordprocessingml.document application-rtf text-markdown"),
    ("table_chart", "green", "XLS", "x-office-spreadsheet application-vnd.ms-excel application-vnd.oasis.opendocument.spreadsheet application-vnd.openxmlformats-officedocument.spreadsheetml.sheet text-csv"),
    ("slideshow", "amber", "PPT", "x-office-presentation application-vnd.ms-powerpoint application-vnd.oasis.opendocument.presentation application-vnd.openxmlformats-officedocument.presentationml.presentation"),
    ("article", "red", "PDF", "application-pdf application-postscript application-epub+zip"),
    ("image", "blue", "IMG", "image-x-generic image-png image-jpeg image-gif image-webp image-svg+xml image-bmp image-tiff image-x-xcf"),
    ("movie", "red", "VID", "video-x-generic video-mp4 video-x-matroska video-webm video-quicktime video-x-msvideo"),
    ("music_note", "blue", "SND", "audio-x-generic audio-mpeg audio-ogg audio-flac audio-x-wav audio-aac audio-mp4"),
    ("folder_zip", "steel", "ZIP", "package-x-generic application-zip application-x-tar application-x-compressed-tar application-x-7z-compressed application-x-rar application-vnd.rar application-gzip application-x-xz-compressed-tar application-x-bzip-compressed-tar application-zstd application-x-archive"),
    ("terminal", "red", "RUN", "text-x-script application-x-shellscript application-x-executable application-x-sharedlib application-x-pie-executable application-x-executable-script"),
    ("window", "blue", "EXE", "application-x-ms-dos-executable application-vnd.microsoft.portable-executable application-x-msdownload application-x-msi application-x-ms-shortcut application-x-wine-extension-msi application-x-bat"),
    ("android", "green", "APK", "application-vnd.android.package-archive application-apk"),
    ("code", "blue", "SRC", "text-x-python text-x-c text-x-c++ text-x-csrc text-x-c++src text-x-chdr text-x-java text-rust text-x-go text-css application-x-php text-x-lua application-xml text-xml application-x-yaml text-x-cmake text-x-makefile application-x-desktop"),
    ("code", "amber", "JS", "application-javascript text-javascript application-typescript"), ("data_object", "steel", "DATA", "application-json application-toml text-x-ini"),
    ("public", "red", "HTML", "text-html application-xhtml+xml"), ("database", "steel", "DB", "application-x-sqlite3 application-sql application-vnd.sqlite3"),
    ("album", "steel", "DISK", "application-x-cd-image application-x-iso application-vnd.efi.iso application-x-raw-disk-image application-x-qemu-disk"),
    ("font_download", "steel", "FONT", "font-x-generic font-ttf font-otf application-x-font-ttf application-x-font-otf"),
    ("receipt_long", "steel", "LOG", "text-x-log"), ("key", "red", "KEY", "application-pgp-keys application-x-x509-ca-cert application-pgp-encrypted application-pgp-signature application-x-pem-key"),
    ("mail", "blue", "MAIL", "message-rfc822"), ("lan", "red", "PCAP", "application-vnd.tcpdump.pcap"),
    ("deployed_code", "red", "PKG", "application-x-alpm-package application-x-deb application-x-rpm application-vnd.appimage application-x-iso9660-appimage application-vnd.flatpak"),
]
# types common enough to be named exactly
LABELS = {"text-csv": "CSV", "text-markdown": "MD", "image-png": "PNG", "image-jpeg": "JPG", "image-gif": "GIF", "image-svg+xml": "SVG", "image-webp": "WEBP", "video-mp4": "MP4", "video-x-matroska": "MKV",
          "audio-mpeg": "MP3", "audio-flac": "FLAC", "audio-x-wav": "WAV", "audio-ogg": "OGG", "application-x-tar": "TAR", "application-x-7z-compressed": "7Z", "application-x-rar": "RAR", "application-vnd.rar": "RAR",
          "application-gzip": "GZ", "application-x-msi": "MSI", "application-x-bat": "BAT", "application-x-shellscript": "SH", "text-x-python": "PY", "text-x-c": "C", "text-x-csrc": "C", "text-x-c++": "C++", "text-x-c++src": "C++",
          "text-x-chdr": "H", "text-x-java": "JAVA", "text-rust": "RS", "text-x-go": "GO", "text-css": "CSS", "application-x-php": "PHP", "application-xml": "XML", "text-xml": "XML", "application-x-yaml": "YAML", "application-json": "JSON",
          "application-toml": "TOML", "text-x-ini": "INI", "application-typescript": "TS", "application-sql": "SQL", "application-x-deb": "DEB", "application-x-rpm": "RPM", "application-epub+zip": "EPUB", "application-x-iso": "ISO",
          "application-x-cd-image": "ISO", "application-vnd.efi.iso": "ISO", "font-ttf": "TTF", "font-otf": "OTF"}


def main():
    t = load(sys.argv[1] if sys.argv[1] != "-" else None)
    c, d = t["colors"], Path(sys.argv[2]) / "icons/SUDOSOC"
    k = art.Kit(c, not t["dark"])
    for n, g in NAMES.items():
        mine = NAMED.get(n.removesuffix("-symbolic")) or OURS.get(g)
        write(d / f"symbolic/{n}.svg", own(mine, c, n in DANGER) if mine else symbolic(g, c, n in DANGER))
    for n, mine in NAMED.items():
        for x in ("", "-symbolic"):
            write(d / f"symbolic/{n}{x}.svg", own(mine, c))
    # Every glyph under a name of its own, for whoever chooses one.
    for n in OWN:
        write(d / f"symbolic/sudosoc-glyph-{n}.svg", own(n, c))
    for table, where in ((art.APPS, "apps"), (art.PREFS, "preferences"), (art.THINGS, "devices")):
        for fn, n in art.names(table):
            write(d / f"{where}/{n}.svg", head(k.defs, fn(k)))
    for n in art.EFFECTS.split():
        write(d / f"preferences/preferences-system-windows-effect-{n}.svg", head(k.defs, art.wand(k)))
    plate = mark_flat("#F4F1EA" if t["dark"] else "#23272E", c["line"])
    for n in ("sudosoc-app", "start-here", "start-here-kde", "start-here-kde-plasma", "sudosoc", "distributor-logo", "distributor-logo-archlinux", "archlinux-logo", "kde"):
        write(d / f"apps/{n}.svg", f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 -60 1440 1440">{plate}</svg>\n')
    # the button of the drawer: apps/common/dock.py draws the others like it
    write(d / "apps/sudosoc-drawer.svg", f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64"><rect x="5" y="5" width="54" height="54" rx="15" fill="{c["surface2"]}" stroke="{c["border"]}" stroke-width="1.2"/>'
          f'<g transform="translate(13.4 13.4) scale(1.55)"><path fill="{c["text"]}" d="{OWN["dots"].split("|")[2]}"/><path fill="{c["line"]}" d="{OWN["dots"].split("|")[3]}"/></g></svg>\n')
    for fn, names in FOLDERS.items():
        for n in names.split():
            write(d / f"places/{n}.svg", folder(k, fn))
    for g, names in PLAIN.items():
        for n in names.split():
            write(d / f"places/{n}.svg", folder(k, plain=g))
    for n, col in TINT.items():
        write(d / f"places/{n}.svg", folder(k, tint=col))
    write(d / "places/folder-open.svg", head(k.defs, art.folder_open(k)))
    ink = {"steel": "#3A3F47", "blue": mix(c["deep"], "#3E74C4", .35), "red": c["accent"], "green": "#2E6B42", "amber": "#A66A12"}
    for g, tone, label, names in FILES:
        for n in names.split():
            write(d / f"mimetypes/{n}.svg", sheet(k, g, ink[tone], LABELS.get(n, label)))
    for n, full in (("user-trash", False), ("user-trash-full", True)):
        s = (f'<path d="M14,19 H50 L46,60 H18 Z" fill="url(#t)" stroke="#7D838D" stroke-width="1.4"/>'
             f'<path d="M10,12 H54 V19 H10 Z M25,6 H39 V12 H25 Z" fill="#59606B"/>'
             f'<path d="M25,26 L26.4,53 M39,26 L37.6,53 M32,26 V53" stroke="#9AA0AA" stroke-width="2"/>')
        if full:
            s = f'<path d="M18,14 L24,3 L34,8 L42,2 L47,14 Z" fill="#E9E5DC"/>' + s + f'<path d="M10,12 H54 V14.4 H10 Z" fill="{c["line"]}"/>'
        write(d / f"places/{n}.svg", head(grad("t", "#3B414A", "#1A1D22"), s))
    # Anything a big view asks for by one of these names must be the full
    # drawing, and anything a toolbar asks for must be the glyph: the size
    # ranges below decide which.
    dirs = [("apps", "Applications", 16, 512), ("preferences", "Applications", 16, 512), ("mimetypes", "MimeTypes", 16, 512),
            ("places", "Places", 24, 512), ("devices", "Devices", 24, 512), ("symbolic", "Actions", 8, 512)]
    write(d / "index.theme", "[Icon Theme]\nName=SUDOSOC\nComment=SUDOSOC ARCH OS\nInherits=" + ("breeze-dark" if t["dark"] else "breeze") + ",Adwaita,hicolor\n"
          "Example=folder\nFollowsColorScheme=true\nKDE-Extensions=.svg\nDesktopDefault=48\nDesktopSizes=16,22,32,48,64,128,256\n"
          "ToolbarDefault=22\nToolbarSizes=16,22,32,48\nMainToolbarDefault=22\nMainToolbarSizes=16,22,32,48\n"
          "SmallDefault=16\nSmallSizes=16,22,32,48\nPanelDefault=48\nPanelSizes=16,22,32,48,64,128,256\nDialogDefault=32\nDialogSizes=16,22,32,48,64,128,256\n"
          "Directories=" + ",".join(x[0] for x in dirs) + "\n\n"
          + "\n".join(f"[{n}]\nSize=48\nContext={x}\nType=Scalable\nMinSize={a}\nMaxSize={b}\n" for n, x, a, b in dirs))
    n = sum(1 for _ in d.rglob("*.svg"))
    print(f"{n} icons")


if __name__ == "__main__":
    main()
