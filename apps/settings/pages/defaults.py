import configparser
import os
import subprocess
from pathlib import Path

from PyQt6.QtCore import QSize
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QComboBox, QGridLayout, QLabel

import conf
from parts import Page, button, picture
from sudosoc_skin import head_font, muted

MINE = conf.CONFIG / "mimeapps.list"
DIRS = [Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "applications", Path("/usr/local/share/applications"), Path("/usr/share/applications"),
        Path.home() / ".local/share/flatpak/exports/share/applications", Path("/var/lib/flatpak/exports/share/applications")]
# What one does, the kind of file that stands for it, and the others that go with it.
KINDS = (
    ("Web", "internet-web-browser", "Opens links, from anywhere", ("x-scheme-handler/https", "x-scheme-handler/http", "text/html", "application/xhtml+xml", "x-scheme-handler/about", "x-scheme-handler/unknown")),
    ("Mail", "internet-mail", "Writes when you click an address", ("x-scheme-handler/mailto", "message/rfc822")),
    ("Calendar", "office-calendar", "Invitations and dates", ("text/calendar", "x-scheme-handler/webcal")),
    ("Folders", "system-file-manager", "Shows where a file is", ("inode/directory",)),
    ("Text and code", "accessories-text-editor", "Notes, settings files, code", ("text/plain", "text/markdown", "application/json", "application/xml", "application/x-shellscript", "text/x-python", "text/x-csrc", "text/x-log")),
    ("Pictures", "image-x-generic", "Photos and drawings", ("image/jpeg", "image/png", "image/gif", "image/webp", "image/bmp", "image/tiff", "image/svg+xml", "image/avif", "image/heif")),
    ("Music", "audio-x-generic", "Songs and recordings", ("audio/mpeg", "audio/flac", "audio/ogg", "audio/x-wav", "audio/mp4", "audio/aac", "audio/x-opus+ogg")),
    ("Films", "video-x-generic", "Films and clips", ("video/mp4", "video/x-matroska", "video/webm", "video/x-msvideo", "video/quicktime", "video/mpeg")),
    ("PDF and books", "application-pdf", "Papers, forms and books", ("application/pdf", "application/epub+zip", "application/postscript")),
    ("Documents", "x-office-document", "Word, and its relatives", ("application/vnd.openxmlformats-officedocument.wordprocessingml.document", "application/msword", "application/vnd.oasis.opendocument.text", "application/rtf")),
    ("Tables", "x-office-spreadsheet", "Excel, and its relatives", ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "application/vnd.ms-excel", "application/vnd.oasis.opendocument.spreadsheet", "text/csv")),
    ("Packed files", "package-x-generic", "Zip, rar, 7z and disc images", ("application/zip", "application/vnd.rar", "application/x-7z-compressed", "application/x-tar", "application/gzip", "application/x-compressed-tar", "application/x-xz-compressed-tar")),
    ("Downloads by torrent", "application-x-bittorrent", "Magnet links", ("x-scheme-handler/magnet", "application/x-bittorrent")),
)


def programs():
    """{file name: (name, icon, the kinds it opens)}; the first folder wins."""
    out, seen = {}, set()
    for d in DIRS:
        for f in sorted(d.rglob("*.desktop")) if d.is_dir() else ():
            i = str(f.relative_to(d)).replace("/", "-")
            if i in seen:
                continue
            seen.add(i)
            e, here = {}, False
            try:
                for line in f.read_text(errors="replace").splitlines():
                    if line.startswith("["):
                        here = line.strip() == "[Desktop Entry]"
                    elif here:
                        k, _, v = line.partition("=")
                        e[k.strip()] = v.strip()
            except OSError:
                continue
            # One that is not in the menu can still be what opens something, but
            # one that was deleted cannot.
            if e.get("Type", "Application") != "Application" or e.get("Hidden") == "true" or not e.get("MimeType") or e.get("X-SUDOSOC-Hidden") == "true":
                continue
            out[i] = (e.get("Name", i), e.get("Icon", ""), set(e["MimeType"].split(";")) - {""}, e.get("NoDisplay") == "true")
    # Okular has a hidden entry for each kind of file, beside the one in the menu.
    # They are one program, and it is known by the one in the menu.
    for name, _, kinds, quiet in out.values():
        if quiet:
            for n, _, mine, hid in out.values():
                if not hid and n == name:
                    mine |= kinds
    return out


def lists():
    for f in (MINE, Path("/etc/xdg/kde-mimeapps.list"), Path("/etc/xdg/mimeapps.list"), Path("/usr/share/applications/kde-mimeapps.list"), Path("/usr/share/applications/mimeapps.list")):
        c = configparser.RawConfigParser(strict=False, interpolation=None, delimiters=("=",))
        c.optionxform = str
        try:
            c.read(f)
        except (configparser.Error, OSError, UnicodeDecodeError):
            continue
        yield c


def used(kind, there):
    """What opens it now, as every program would find out."""
    for c in lists():
        for x in (c.get("Default Applications", kind, fallback="") or "").split(";"):
            if x in there:
                return x
    return ""


def choose(app, kinds):
    """For these kinds, this program: in the file that is the user's own."""
    conf.put([("mimeapps.list", "Default Applications", k, app + ";") for k in kinds])
    if "x-scheme-handler/https" in kinds:       # KDE asks here as well
        conf.put([("kdeglobals", "General", "BrowserApplication", app)])
    subprocess.Popen(["kbuildsycoca6"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


class Defaults(Page):
    title, icon, about = "Defaults", "preferences-desktop-default-applications", "Which program opens what"
    words = "default browser mail editor player viewer open with applications"

    def build(self):
        c = self.card("When you open...", "Only programs that can open it are offered. One more, or another kind of file, is under File types.")
        self.g = QGridLayout()
        self.g.setHorizontalSpacing(16)
        self.g.setVerticalSpacing(12)
        self.g.setColumnStretch(1, 1)
        c.v.addLayout(self.g)
        self.boxes = []
        for i, (name, icon, about, kinds) in enumerate(KINDS):
            t, n, b = QLabel(name), muted(about, 12), QComboBox()
            t.setFont(head_font(11))
            b.setMinimumWidth(300)
            b.setIconSize(QSize(20, 20))
            b.setAccessibleName(name)
            b.activated.connect(lambda at, b=b, kinds=kinds, name=name: self.took(b, at, kinds, name))
            self.g.addWidget(picture(icon, 32), i * 2, 0, 2, 1)
            self.g.addWidget(t, i * 2, 1)
            self.g.addWidget(n, i * 2 + 1, 1)
            self.g.addWidget(b, i * 2, 2, 2, 1)
            self.boxes.append((b, kinds))
        c.row(button("File types", lambda: self.app.go("kcm_filetypes")), button("Get more programs", lambda: self.runner.run(["sudosoc-arsenal"], "Opening Arsenal...", "Arsenal is open.")))

    def shown(self):
        there = programs()
        for b, kinds in self.boxes:
            now = next((u for u in (used(k, there) for k in kinds[:2]) if u), "")
            can = sorted((i for i, (_, _, m, quiet) in there.items() if i == now or kinds[0] in m and not quiet), key=lambda i: there[i][0].lower())
            b.blockSignals(True)
            b.clear()
            if not can:
                b.addItem("No program here opens it")
            elif not now:
                b.addItem("Ask me each time", "")
            for i in can:
                b.addItem(QIcon.fromTheme(there[i][1], QIcon.fromTheme("application-x-executable")), there[i][0], i)
            b.setCurrentIndex(max(0, b.findData(now)))
            b.setEnabled(bool(can))
            b.blockSignals(False)
        self.there = there

    def took(self, b, at, kinds, name):
        app = b.itemData(at)
        if not app:
            return
        can = self.there[app][2]
        choose(app, [k for k in kinds if k in can])
        self.app.say(f"{name}: {self.there[app][0]}, from now on.", "ok")
