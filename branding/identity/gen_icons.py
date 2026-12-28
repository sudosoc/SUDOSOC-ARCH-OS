#!/usr/bin/env python3
"""
The icon theme.

  gen_icons.py <palette.json> <datadir>

Three families, one language:
  apps      a cut plate holding one glyph; its ground says what kind of
            program it is - red for this system and its security, blue for
            files and tools, steel for the rest
  folders   dark blue, a cut tab, and the slash along the lip
  files     an off-white sheet with the same cut corner

Everything small and single-colour (toolbars, tray, menus) is a glyph
drawn in the text colour of whatever it sits on. The glyph outlines are
Material Symbols Sharp by Google, under the Apache License 2.0; the map
from icon names to glyphs is ours.
"""
import json
import sys
from pathlib import Path
from core import cut, load, mark_flat, mix, write

HERE = Path(__file__).parent
G = json.loads((HERE / "icons/glyphs.json").read_text())
NAMES = json.loads((HERE / "icons/names.json").read_text())


def glyph(name, x, y, size, fill, extra=""):
    k = size / 960
    return f'<g transform="translate({x:g} {y+size:g}) scale({k:g})"><path d="{G[name]}" fill="{fill}" {extra}/></g>'


def symbolic(name, c):
    k = 22 / 960
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="22" height="22" viewBox="0 0 22 22">'
            f'<style id="current-color-scheme" type="text/css">.ColorScheme-Text{{color:{c["text"]};}}</style>'
            f'<g transform="translate(0 22) scale({k:.5f})"><path class="ColorScheme-Text" fill="currentColor" d="{G[name]}"/></g></svg>\n')


def grad(id_, a, b, x2=0, y2=1):
    return (f'<linearGradient id="{id_}" x1="0" y1="0" x2="{x2}" y2="{y2}"><stop offset="0" stop-color="{a}"/>'
            f'<stop offset="1" stop-color="{b}"/></linearGradient>')


def head(defs, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">'
            f'<defs>{defs}</defs>{body}</svg>\n')


def app(c, g, tone="steel", inner=None):
    red = mix(c["accent"], c["hot"], .45)
    A, B, rim = {
        "red": (red, mix(c["accent"], "#000000", .42), mix(c["line"], "#FFFFFF", .22)),
        "blue": (mix(c["deep"], "#4F86D6", .42), mix(c["deep"], "#000000", .22), mix(c["deep"], "#9CC0F5", .62)),
        "steel": ("#3B414A", "#1A1D22", "#7D838D"),
        "light": ("#EFEBE3", "#B9B5AD", "#FFFFFF"),
    }[tone]
    ink = c["bg"] if tone == "light" else "#F4F1EA"
    slash = c["line"] if tone != "red" else "#F4F1EA"
    body = (f'<path d="{cut(5, 7, 54, 54, 13)}" fill="#000" fill-opacity=".35"/>'
            f'<path d="{cut(5, 5, 54, 54, 13)}" fill="url(#p)"/>'
            f'<path d="M5,18 L18,5 H59 L5,59 Z" fill="#FFF" fill-opacity=".045"/>'
            f'<path d="{cut(5.75, 5.75, 52.5, 52.5, 12.7)}" fill="none" stroke="{rim}" stroke-opacity=".55" stroke-width="1.5"/>'
            # the slash, on the lower cut
            f'<path d="M59,40 V46 L46,59 H40 Z" fill="{slash}"/>')
    body += inner if inner else glyph(g, 14, 13, 36, ink)
    return head(grad("p", A, B), body)


def folder(c, g=None, tint=None):
    base = tint or mix(c["deep"], "#4F86D6", .30)
    back, a, b = mix(base, "#000000", .42), mix(base, "#FFFFFF", .10), mix(base, "#000000", .34)
    s = (f'<path d="M5,15 L10,10 H25 L30,16 H59 V52 H5 Z" fill="{back}"/>'
         f'<path d="M9,20 H55 V30 H9 Z" fill="#E9E5DC" fill-opacity=".9"/>'
         f'<path d="M5,24 H59 V46 L51,54 H5 Z" fill="url(#f)"/>'
         f'<path d="M5,24 H59 V25.4 H5 Z" fill="#FFF" fill-opacity=".28"/>'
         f'<path d="M59,40.5 V46 L51,54 H45.5 Z" fill="{c["line"]}"/>')
    if g:
        s += glyph(g, 21, 27.5, 22, "#F4F1EA", 'fill-opacity=".92"')
    return head(grad("f", a, b), s)


def sheet(c, g, ink, label=None):
    s = (f'<path d="M12,5 H42 L54,17 V61 H12 Z" fill="#000" fill-opacity=".30"/>'
         f'<path d="M12,3 H42 L54,15 V59 H12 Z" fill="url(#s)"/>'
         f'<path d="M42,3 L54,15 H42 Z" fill="{ink}"/>'
         + glyph(g, 19, 20, 28, ink)
         + f'<path d="M12,53 H40 L36,59 H12 Z" fill="{ink}"/>')
    return head(grad("s", "#F1EDE4", "#CFCBC2"), s)


APPS = {
    # this system
    "red": {
        "shield": "sudosoc-arsenal firewall-config security-high-app org.kde.kleopatra kleopatra",
        "tune": "", "settings": "sudosoc-settings",
        "bug_report": "org.kde.drkonqi drkonqi", "terminal": "utilities-terminal org.kde.konsole konsole yakuake org.kde.yakuake kitty foot Alacritty xterm",
        "monitoring": "utilities-system-monitor org.kde.plasma-systemmonitor org.kde.ksysguard ksysguardd htop btop",
        "key": "kwalletmanager kwalletmanager2 org.kde.kwalletmanager5 kgpg keepassxc",
        "dns": "kinfocenter hwinfo org.kde.kinfocenter", "travel_explore": "org.wireshark.Wireshark wireshark",
    },
    "blue": {
        "folder": "system-file-manager org.kde.dolphin dolphin nautilus thunar",
        "edit": "accessories-text-editor kwrite org.kde.kwrite", "code_blocks": "kate org.kde.kate kdevelop org.kde.kdevelop",
        "folder_zip": "ark org.kde.ark utilities-file-archiver", "calculate": "accessories-calculator kcalc org.kde.kcalc",
        "image": "gwenview org.kde.gwenview graphics-viewer", "description": "okular org.kde.okular graphics-viewer-document",
        "public": "internet-web-browser web-browser konqueror falkon org.kde.falkon", "mail": "internet-mail mail-client kmail org.kde.kmail",
        "deployed_code": "plasmadiscover org.kde.discover muondiscover system-software-install", "update": "system-software-update",
        "hard_drive": "partitionmanager org.kde.partitionmanager filelight org.kde.filelight",
        "search": "kfind org.kde.kfind krunner", "lan": "network-manager nm-connection-editor", "download": "kget org.kde.kget ktorrent org.kde.ktorrent",
        "usb": "usb-creator-kde", "calendar_month": "office-calendar korganizer org.kde.korganizer", "contacts": "office-address-book kaddressbook",
    },
    "steel": {
        "settings": "systemsettings preferences-system org.kde.systemsettings", "screenshot_region": "spectacle org.kde.spectacle accessories-screenshot-tool ksnapshot",
        "help": "help-browser system-help khelpcenter org.kde.khelpcenter", "rocket_launch": "system-run",
        "music_note": "elisa org.kde.elisa juk org.kde.juk amarok org.kde.amarok", "movie": "dragonplayer org.kde.dragonplayer haruna org.kde.haruna",
        "videocam": "kamoso org.kde.kamoso", "font_download": "kfontview preferences-desktop-font-installer org.kde.kfontview",
        "palette": "kcolorchooser org.kde.kcolorchooser kvantum", "brush": "kolourpaint org.kde.kolourpaint krita",
        "document_scanner": "skanlite org.kde.skanlite skanpage org.kde.skanpage scanner", "print": "printer-app",
        "newsmode": "akregator org.kde.akregator", "chat": "org.kde.neochat konversation org.kde.konversation",
        "mood": "preferences-desktop-emoticons-app org.kde.plasma.emojier", "receipt_long": "utilities-log-viewer ksystemlog org.kde.kjournaldbrowser",
        "menu_book": "org.kde.arianna accessories-dictionary", "mobile": "waydroid", "grid_view": "kmenuedit org.kde.kmenuedit",
        "window": "wine winecfg winetricks bottles com.usebottles.bottles", "schedule": "kalarm org.kde.kalarm ktimer kronometer org.kde.kronometer clock-app",
        "zoom_in": "kmag", "widgets": "", "volume_up": "multimedia-volume-control kmix", "keyboard": "accessories-character-map kcharselect",
        "database": "org.kde.kexi kexi", "work_app": "",
    },
}

FOLDERS = {
    None: "folder inode-directory folder-blue stock_folder", "home": "user-home folder-home", "desktop_windows": "user-desktop folder-desktop desktop",
    "description": "folder-documents folder-text folder-txt", "download": "folder-download folder-downloads", "music_note": "folder-music folder-sound library-music",
    "image": "folder-pictures folder-picture folder-image folder-images", "movie": "folder-videos folder-video", "folder_shared": "folder-publicshare folder-public",
    "file_copy": "folder-templates", "dns": "folder-remote network-server", "lan": "folder-network network-workgroup", "cloud": "folder-cloud folder-onedrive folder-gdrive folder-dropbox folder-owncloud",
    "star": "folder-favorites folder-bookmark favorites", "code": "folder-development folder-script folder-html", "commit": "folder-git",
    "window": "folder-windows", "android": "folder-android", "terminal": "folder-root", "lock": "folder-locked folder-encrypted", "lock_open": "folder-unlocked folder-decrypted",
    "history": "folder-recent", "schedule": "folder-temp", "stadia_controller": "folder-games", "mail": "folder-mail", "print": "folder-print",
    "database": "folder-database", "deployed_code": "folder-tar folder-flatpak folder-snap folder-appimage folder-docker", "receipt_long": "folder-log", "book_2": "folder-book folder-library",
    "sticky_note_2": "folder-notes", "folder_open": "folder-open", "dashboard": "folder-activities", "warning": "folder-important",
}
TINT = {"folder-red": "#8E1B24", "folder-black": "#1C1F24", "folder-grey": "#4A4F58", "folder-green": "#2F5B3A", "folder-orange": "#9A5418",
        "folder-yellow": "#8C7118", "folder-violet": "#4B2F78", "folder-magenta": "#7A2458", "folder-cyan": "#1D5F6B", "folder-brown": "#57402E"}

FILES = [   # glyph, ink, names
    ("draft", "steel", "text-x-generic text-plain unknown application-octet-stream none application-x-zerosize text-x-readme"),
    ("description", "blue", "x-office-document application-msword application-vnd.oasis.opendocument.text application-vnd.openxmlformats-officedocument.wordprocessingml.document application-rtf text-markdown"),
    ("table_chart", "green", "x-office-spreadsheet application-vnd.ms-excel application-vnd.oasis.opendocument.spreadsheet application-vnd.openxmlformats-officedocument.spreadsheetml.sheet text-csv"),
    ("slideshow", "amber", "x-office-presentation application-vnd.ms-powerpoint application-vnd.oasis.opendocument.presentation application-vnd.openxmlformats-officedocument.presentationml.presentation"),
    ("picture_as_pdf", "red", "application-pdf application-postscript application-epub+zip"),
    ("image", "blue", "image-x-generic image-png image-jpeg image-gif image-webp image-svg+xml image-bmp image-tiff image-x-xcf"),
    ("movie", "red", "video-x-generic video-mp4 video-x-matroska video-webm video-quicktime video-x-msvideo"),
    ("music_note", "blue", "audio-x-generic audio-mpeg audio-ogg audio-flac audio-x-wav audio-aac audio-mp4"),
    ("folder_zip", "steel", "package-x-generic application-zip application-x-tar application-x-compressed-tar application-x-7z-compressed application-x-rar application-vnd.rar application-gzip application-x-xz-compressed-tar application-x-bzip-compressed-tar application-zstd application-x-archive"),
    ("terminal", "red", "text-x-script application-x-shellscript application-x-executable application-x-sharedlib application-x-pie-executable application-x-executable-script"),
    ("window", "blue", "application-x-ms-dos-executable application-vnd.microsoft.portable-executable application-x-msdownload application-x-msi application-x-ms-shortcut application-x-wine-extension-msi application-x-bat"),
    ("android", "green", "application-vnd.android.package-archive application-apk"),
    ("code", "blue", "text-x-python text-x-c text-x-c++ text-x-csrc text-x-c++src text-x-chdr text-x-java text-rust text-x-go text-css application-x-php text-x-lua application-xml text-xml application-x-yaml text-x-cmake text-x-makefile application-x-desktop"),
    ("javascript", "amber", "application-javascript text-javascript application-typescript"), ("data_object", "steel", "application-json application-toml text-x-ini"),
    ("html", "red", "text-html application-xhtml+xml"), ("database", "steel", "application-x-sqlite3 application-sql application-vnd.sqlite3"),
    ("album", "steel", "application-x-cd-image application-x-iso application-vnd.efi.iso application-x-raw-disk-image application-x-qemu-disk"),
    ("font_download", "steel", "font-x-generic font-ttf font-otf application-x-font-ttf application-x-font-otf"),
    ("receipt_long", "steel", "text-x-log"), ("key", "red", "application-pgp-keys application-x-x509-ca-cert application-pgp-encrypted application-pgp-signature application-x-pem-key"),
    ("mail", "blue", "message-rfc822"), ("lan", "red", "application-vnd.tcpdump.pcap"),
    ("deployed_code", "red", "application-x-alpm-package application-x-deb application-x-rpm application-vnd.appimage application-x-iso9660-appimage application-vnd.flatpak"),
]


def main():
    t = load(sys.argv[1] if sys.argv[1] != "-" else None)
    c, d = t["colors"], Path(sys.argv[2]) / "icons/SUDOSOC"
    made = set()
    for n, g in NAMES.items():
        write(d / f"symbolic/{n}.svg", symbolic(g, c))
    for tone, group in APPS.items():
        for g, names in group.items():
            for n in names.split():
                write(d / f"apps/{n}.svg", app(c, g, tone))
                made.add(n)
    plate = mark_flat("#F4F1EA", c["line"])
    m = f'<g transform="translate(12.5 13.5) scale(.0271)">{plate}</g>'
    for n in ("sudosoc-app",):
        write(d / f"apps/{n}.svg", app(c, None, "steel", m))
    for n in ("start-here", "start-here-kde", "start-here-kde-plasma", "sudosoc", "distributor-logo", "distributor-logo-archlinux", "archlinux-logo", "kde"):
        write(d / f"apps/{n}.svg", f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 -60 1440 1440">{plate}</svg>\n')
    for g, names in FOLDERS.items():
        for n in names.split():
            write(d / f"places/{n}.svg", folder(c, g))
    for n, col in TINT.items():
        write(d / f"places/{n}.svg", folder(c, None, col))
    ink = {"steel": "#3A3F47", "blue": mix(c["deep"], "#3E74C4", .35), "red": c["accent"], "green": "#2E6B42", "amber": "#A66A12"}
    for g, tone, names in FILES:
        for n in names.split():
            write(d / f"mimetypes/{n}.svg", sheet(c, g, ink[tone]))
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
    dirs = [("apps", "Applications", 16, 512), ("mimetypes", "MimeTypes", 16, 512),
            ("places", "Places", 24, 512), ("symbolic", "Actions", 8, 512)]
    write(d / "index.theme", "[Icon Theme]\nName=SUDOSOC\nComment=SUDOSOC ARCH OS\nInherits=breeze-dark,Adwaita,hicolor\n"
          "Example=folder\nFollowsColorScheme=true\nKDE-Extensions=.svg\nDesktopDefault=48\nDesktopSizes=16,22,32,48,64,128,256\n"
          "ToolbarDefault=22\nToolbarSizes=16,22,32,48\nMainToolbarDefault=22\nMainToolbarSizes=16,22,32,48\n"
          "SmallDefault=16\nSmallSizes=16,22,32,48\nPanelDefault=48\nPanelSizes=16,22,32,48,64,128,256\nDialogDefault=32\nDialogSizes=16,22,32,48,64,128,256\n"
          "Directories=" + ",".join(x[0] for x in dirs) + "\n\n"
          + "\n".join(f"[{n}]\nSize=48\nContext={x}\nType=Scalable\nMinSize={a}\nMaxSize={b}\n" for n, x, a, b in dirs))
    n = sum(1 for _ in d.rglob("*.svg"))
    print(f"{n} icons")


if __name__ == "__main__":
    main()
