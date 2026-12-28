#!/usr/bin/env python3
"""
Inspect - what a file really is, before you open it.

  sudosoc-inspect FILE

Reads the file and nothing else: it is never run and nothing is sent
anywhere. Type by content, hashes, entropy, readable strings and, where the
tools are installed, metadata and a virus scan.
"""
import hashlib
import math
import re
import shutil
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

sys.path[:0] = [str(p) for p in (Path("/usr/lib/sudosoc"), Path(__file__).resolve().parent) if p.is_dir()]
from PyQt6.QtCore import QMimeDatabase, QProcess, QThread, pyqtSignal  # noqa: E402
from PyQt6.QtGui import QIcon  # noqa: E402
from PyQt6.QtWidgets import QApplication, QHBoxLayout, QLabel, QLineEdit, QPlainTextEdit, QPushButton, QTabWidget, QVBoxLayout, QWidget  # noqa: E402

import sudosoc_skin as skin  # noqa: E402

MAGIC = ((b"MZ", "exe dll sys scr msi com ocx efi", "a Windows program"), (b"\x7fELF", "so o ko bin run elf appimage", "a Linux program"), (b"PK\x03\x04", "zip jar apk docx xlsx pptx odt ods odp epub xpi whl", "a ZIP archive"),
         (b"%PDF", "pdf ai", "a PDF"), (b"\x89PNG", "png", "a PNG picture"), (b"\xff\xd8\xff", "jpg jpeg jfif", "a JPEG picture"), (b"Rar!", "rar", "a RAR archive"),
         (b"7z\xbc\xaf", "7z", "a 7-Zip archive"), (b"\x1f\x8b", "gz tgz svgz", "a gzip archive"), (b"#!", "sh py pl rb bash js run", "a script"), (b"\xd0\xcf\x11\xe0", "doc xls ppt msi msg", "an old Office document or installer"))


def look(path, step=lambda f: None):
    """Everything that reading the file once can tell."""
    size, h = path.stat().st_size, {k: hashlib.new(k) for k in ("md5", "sha1", "sha256")}
    count, first, read = Counter(), b"", 0
    with open(path, "rb") as f:
        while b := f.read(1 << 20):
            first = first or b[:4096]
            for x in h.values():
                x.update(b)
            count.update(b)
            read += len(b)
            step(read / max(size, 1))
    n = sum(count.values())
    ent = -sum(c / n * math.log2(c / n) for c in count.values()) if n else 0
    ext = path.suffix.lower().lstrip(".")
    kind = next(((w, e.split()) for m, e, w in MAGIC if first.startswith(m)), None)
    notes = []
    if kind and ext and ext not in kind[1]:
        notes.append(("bad", f"The name says .{ext}, but inside it is {kind[0]}."))
    if re.search(r"\.(pdf|docx?|xlsx?|jpe?g|png|txt|mp4)\.(exe|scr|bat|cmd|js|vbs|lnk|com)$", path.name, re.I):
        notes.append(("bad", "Two extensions: made to look like a document, and it is a program."))
    if re.search("[\u202a-\u202e\u2066-\u2069]", path.name):
        notes.append(("bad", "The name has hidden characters that change the order it is shown in."))
    if ent > 7.6 and kind and "program" in kind[0]:
        notes.append(("warn", "Packed or encrypted inside, which is unusual for an ordinary program."))
    if path.stat().st_mode & 0o4000:
        notes.append(("warn", "It runs with its owner's rights (setuid)."))
    return dict(size=size, hashes={k: x.hexdigest() for k, x in h.items()}, entropy=ent, kind=kind[0] if kind else "", notes=notes)


def strings(path, limit=4000):
    with open(path, "rb") as f:
        b = f.read(8 << 20)
    out = [m.group().decode("ascii") for m in re.finditer(rb"[\x20-\x7e]{6,}", b)]
    out += [m.group().decode("utf-16le") for m in re.finditer(rb"(?:[\x20-\x7e]\x00){6,}", b)]
    hot = re.compile(r"https?://|\b\d{1,3}(?:\.\d{1,3}){3}\b|cmd\.exe|powershell|/bin/(?:ba)?sh|HKEY_|\\Run\b|VirtualAlloc|CreateRemoteThread|base64|\.onion", re.I)
    top = list(dict.fromkeys(s for s in out if hot.search(s)))
    return top[:300], out[:limit]


class Reader(QThread):
    done = pyqtSignal(object, object)

    def __init__(self, path):
        super().__init__()
        self.path = path

    def run(self):
        try:
            self.done.emit(look(self.path), strings(self.path))
        except OSError as e:
            self.done.emit(str(e), None)


class Inspect(QWidget):
    def __init__(self, path):
        super().__init__()
        self.path = path
        self.setWindowTitle(f"Inspect - {path.name}")
        self.setWindowIcon(QIcon.fromTheme("sudosoc-arsenal"))
        self.resize(820, 620)
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        v.addWidget(skin.Header(path.name, str(path.parent)))
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        v.addWidget(self.tabs, 1)
        self.sum = QWidget()
        self.sv = QVBoxLayout(self.sum)
        self.sv.setContentsMargins(24, 18, 24, 18)
        self.sv.setSpacing(12)
        self.wait = skin.muted("Reading...")
        self.sv.addWidget(self.wait)
        self.sv.addStretch(1)
        self.tabs.addTab(self.sum, "Summary")
        self.str = self.text("Strings")
        for tool, args, name in (("exiftool", [str(path)], "Metadata"), ("clamscan", ["--no-summary", str(path)], "Virus scan"), ("file", ["-b", "-k", "-r", str(path)], "File type")):
            if shutil.which(tool):
                self.tool(tool, args, name)
        self.r = Reader(path)
        self.r.done.connect(self.fill)
        self.r.start()

    def text(self, name):
        t = QPlainTextEdit()
        t.setReadOnly(True)
        t.setStyleSheet(skin.LOG_STYLE.replace(skin.PAL["muted"], skin.PAL["text"]))
        t.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.tabs.addTab(t, name)
        return t

    def tool(self, prog, args, name):
        t = self.text(name)
        t.setPlainText("Working...")
        p = QProcess(self)
        p.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        p.finished.connect(lambda *_: t.setPlainText(bytes(p.readAll()).decode(errors="replace").strip() or "Nothing to show."))
        p.start(prog, args)

    def fill(self, r, s):
        self.wait.deleteLater()
        if s is None:
            self.sv.insertWidget(0, QLabel(f"Could not read it: {r}"))
            return
        at = 0
        for tone, says in r["notes"] or [("ok", "Its name and its content agree. That does not make it safe, only unsurprising.")]:
            w = QLabel(says)
            w.setWordWrap(True)
            w.setFont(skin.head_font(11.5))
            w.setStyleSheet(f"color:{skin.PAL[dict(ok='success', warn='warning', bad='error')[tone]]};")
            self.sv.insertWidget(at, w)
            at += 1
        m = QMimeDatabase().mimeTypeForFile(str(self.path), QMimeDatabase.MatchMode.MatchContent)
        st = self.path.stat()
        rows = [("Content", (r["kind"][:1].upper() + r["kind"][1:]) or m.comment()), ("Type", m.name()), ("Size", f"{r['size']:,} bytes"), ("Changed", f"{datetime.fromtimestamp(st.st_mtime):%d %b %Y, %H:%M}"),
                ("Entropy", f"{r['entropy']:.2f} of 8  ({'random, compressed or encrypted' if r['entropy'] > 7.5 else 'ordinary' if r['entropy'] > 3 else 'very repetitive'})")]
        t = QLabel("<table cellpadding='4'>" + "".join(f"<tr><td style='color:{skin.PAL['muted']}; padding-right:26px'>{k}</td><td>{v}</td></tr>" for k, v in rows) + "</table>")
        self.sv.insertWidget(at, t)
        for k, x in r["hashes"].items():
            at += 1
            h = QHBoxLayout()
            n = skin.muted({"md5": "MD5", "sha1": "SHA-1", "sha256": "SHA-256"}[k])
            n.setFixedWidth(70)
            e = QLineEdit(x)
            e.setReadOnly(True)
            e.setCursorPosition(0)
            b = QPushButton("Copy")
            b.clicked.connect(lambda _, x=x, b=b: (QApplication.clipboard().setText(x), b.setText("Copied")))
            for w in (n, e, b):
                h.addWidget(w)
            self.sv.insertLayout(at, h)
        hot, every = s
        self.str.setPlainText((f"--- {len(hot)} worth a look: addresses, commands, registry keys\n" + "\n".join(hot) + "\n\n" if hot else "") + f"--- the first {len(every)} strings\n" + "\n".join(every))


def main():
    p = Path(re.sub(r"^file://", "", sys.argv[1])) if len(sys.argv) > 1 else None
    if not p or not p.is_file():
        print("usage: sudosoc-inspect FILE", file=sys.stderr)
        return 2
    app = QApplication(sys.argv[:1])
    app.setDesktopFileName("sudosoc-inspect")
    skin.dress(app)
    w = Inspect(p.resolve())
    w.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
