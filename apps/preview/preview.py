#!/usr/bin/env python3
"""
Preview - what is in a file, without opening it.

  sudosoc-preview FILE...     (in the file manager: Space)

Left and right go through the files beside it, or through the ones you gave.
Space or Esc closes it, Enter opens the file with its program.

Nothing in the file runs. Documents of an office are turned into pages by a
LibreOffice that is shut in a box: no network, no macros, and nothing of
yours in reach but the one file.
"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (HERE.parent, HERE.parent / "common", Path("/usr/lib/sudosoc")) if p.is_dir()]

from PyQt6.QtCore import QFileInfo, QMimeDatabase, QProcess, QSize, Qt, QThread, QTimer, QUrl, pyqtSignal  # noqa: E402
from PyQt6.QtGui import QColor, QDesktopServices, QFont, QFontDatabase, QIcon, QImageReader, QMovie, QPainter, QPixmap, QSyntaxHighlighter, QTextCharFormat  # noqa: E402
from PyQt6.QtWidgets import (QApplication, QFileIconProvider, QHBoxLayout, QLabel, QPlainTextEdit, QPushButton, QScrollArea, QSizePolicy,  # noqa: E402
                             QSlider, QStackedWidget, QTextBrowser, QVBoxLayout, QWidget)

import inspect_file  # noqa: E402
import sudosoc_skin as skin  # noqa: E402

OFFICE = {"doc", "docx", "docm", "odt", "rtf", "xls", "xlsx", "xlsm", "ods", "ppt", "pptx", "pptm", "odp", "odg", "vsd", "vsdx", "pub", "wpd"}
ARCHIVES = {"zip", "7z", "rar", "tar", "gz", "tgz", "bz2", "xz", "zst", "iso", "jar", "apk", "cab", "deb", "rpm", "cpio", "lzma", "xpi", "whl"}
PAGES = 12
TEXT = 400_000


def human(n):
    for u in ("bytes", "KB", "MB", "GB"):
        if n < 1000 or u == "GB":
            return f"{n:.0f} {u}" if n >= 100 or u == "bytes" else f"{n:.1f} {u}"
        n /= 1000


def boxed(cmd, give=(), at=None):
    """The command with this file system to read from, one folder to write to,
    and no network. What is in "give" is put where it can be seen."""
    if not shutil.which("bwrap"):
        return None
    b = ["bwrap", "--unshare-all", "--die-with-parent", "--new-session", "--clearenv", "--setenv", "PATH", "/usr/bin", "--setenv", "HOME", "/box", "--setenv", "LANG", "C.UTF-8",
         "--ro-bind", "/usr", "/usr", "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib", "/lib64", "--symlink", "usr/bin", "/bin", "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp"]
    for e in ("/etc/fonts", "/etc/ld.so.cache", "/etc/libreoffice", "/var/cache/fontconfig"):
        if Path(e).exists():
            b += ["--ro-bind", e, e]
    b += ["--bind", str(at), "/box"]
    for src, dst in give:
        b += ["--ro-bind", str(src), dst]
    return b + cmd


class Colours(QSyntaxHighlighter):
    """Enough of a language to read it: words, texts, numbers and remarks."""
    WORDS = ("and as assert async await break case catch char class const continue def default del do done double echo elif else elseif end enum esac except export extends extern false False fi final finally float fn for from "
             "func function global goto if impl implements import in include int interface is lambda let local long match mod module mut namespace new nil None nonlocal not null or package pass private protected pub public raise "
             "readonly return select self short signed sizeof static struct super switch template then this throw throws trait true True try type typedef typeof union unsigned until use using var virtual void volatile when where while with yield").split()

    def __init__(self, doc, ext):
        super().__init__(doc)

        def f(tone, bold=False):
            t = QTextCharFormat()
            t.setForeground(QColor(skin.PAL[tone]))
            if bold:
                t.setFontWeight(QFont.Weight.Bold)
            return t
        mark = r"--.*" if ext in ("sql", "lua", "hs") else r";.*" if ext in ("asm", "s", "ini") else r"//.*|/\*.*?\*/" if ext in ("c", "h", "cpp", "hpp", "cc", "js", "ts", "java", "rs", "go", "qml", "php", "cs", "kt", "swift", "css", "json", "dart") else r"(?:^|(?<=\s))#.*"
        self.rules = [(re.compile(r"\b(" + "|".join(self.WORDS) + r")\b"), f("hot", True)), (re.compile(r"\b(0x[0-9a-fA-F]+|\d+(\.\d+)?)\b"), f("warning")),
                      (re.compile(r"</?[A-Za-z][\w:-]*|/?>") if ext in ("html", "xml", "svg", "htm", "ui") else re.compile(r"(?!)"), f("hot", True)),
                      (re.compile(r"\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'"), f("success")), (re.compile(mark), f("muted"))]

        self.long = ('"""', '"""', f("success")) if ext in ("py", "pyw") else ("/*", "*/", f("muted")) if "//" in mark else None

    def highlightBlock(self, text):
        if len(text) > 2000:
            return
        self.short(text)
        if not self.long:
            return
        # A remark or a text over several lines: whether one is open is kept
        # with each line.
        a, b, how = self.long
        self.setCurrentBlockState(0)
        at = 0 if self.previousBlockState() == 1 else text.find(a)
        inside = self.previousBlockState() == 1
        while at >= 0:
            end = text.find(b, at if inside else at + len(a))
            inside = False
            if end < 0:
                self.setCurrentBlockState(1)
                self.setFormat(at, len(text) - at, how)
                return
            self.setFormat(at, end + len(b) - at, how)
            at = text.find(a, end + len(b))

    def short(self, text):
        for r, f in self.rules:
            for m in r.finditer(text):
                self.setFormat(m.start(), m.end() - m.start(), f)


class Look(QThread):
    """The hashes and what it really is, which can take a while for a film."""
    done = pyqtSignal(str, object)

    def __init__(self, path):
        super().__init__()
        self.path = path

    def step(self, _):
        if self.isInterruptionRequested():
            raise InterruptedError

    def run(self):
        try:
            self.done.emit(str(self.path), inspect_file.look(self.path, self.step))
        except OSError:                 # InterruptedError is one too
            pass


class Picture(QLabel):
    """A picture as large as there is room for, never larger than it is."""

    def __init__(self):
        super().__init__()
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        self.whole = QPixmap()

    def put(self, pix):
        self.whole = pix
        self.fit()

    def fit(self):
        if self.whole.isNull():
            return
        r = self.devicePixelRatioF()
        room = self.size() * r
        p = self.whole if self.whole.width() <= room.width() and self.whole.height() <= room.height() else self.whole.scaled(room, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        p = QPixmap(p)
        p.setDevicePixelRatio(r)
        self.setPixmap(p)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.fit()


class Preview(QWidget):
    def __init__(self, files):
        super().__init__()
        self.files = files if len(files) > 1 else self.beside(files[0])
        self.at = self.files.index(files[0]) if files[0] in self.files else 0
        self.tmp = Path(tempfile.mkdtemp(prefix="sudosoc-preview-"))
        self.jobs, self.looks, self.player = [], [], None
        self.setWindowIcon(QIcon.fromTheme("sudosoc-glyph-eye"))
        s = self.screen().availableGeometry()
        self.resize(int(min(s.width() * .72, 1500)), int(min(s.height() * .82, 1100)))
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        top = QWidget()
        h = QHBoxLayout(top)
        h.setContentsMargins(20, 12, 14, 12)
        h.setSpacing(12)
        n = QVBoxLayout()
        n.setSpacing(1)
        self.name = QLabel()
        self.name.setFont(skin.head_font(13))
        self.name.setTextFormat(Qt.TextFormat.PlainText)
        self.name.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.about = skin.muted("", 12)
        n.addWidget(self.name)
        n.addWidget(self.about)
        h.addLayout(n, 1)
        self.prev, self.next = self.tool("left", "The one before", lambda: self.step(-1)), self.tool("right", "The next one", lambda: self.step(1))
        self.count = skin.muted("", 12)
        self.look_in = self.tool("shield", "What it really is, in full", self.inspect)
        self.open = QPushButton("Open")
        self.open.setDefault(True)
        skin.first(self.open)
        self.open.clicked.connect(self.start)
        for w in (self.prev, self.count, self.next, self.look_in, self.open):
            w.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            h.addWidget(w)
        v.addWidget(top)
        self.warn = QLabel()
        self.warn.setWordWrap(True)
        self.warn.setFont(skin.head_font(11))
        self.warn.setStyleSheet(f"background:{skin.PAL['accent']}; color:#FFFFFF; padding:9px 20px;")
        self.warn.hide()
        v.addWidget(self.warn)
        self.stage = QStackedWidget()
        v.addWidget(self.stage, 1)
        self.foot = QLabel()
        self.foot.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.foot.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.foot.setStyleSheet(f"color:{skin.PAL['muted']}; font-size:12px; padding:9px 20px; border-top:1px solid {skin.PAL['border']};")
        v.addWidget(self.foot)
        QApplication.instance().installEventFilter(self)
        self.show_()

    def tool(self, g, name, act):
        b = QPushButton()
        b.setIcon(skin.glyph(g, 18))
        b.setIconSize(QSize(18, 18))
        b.setAccessibleName(name)
        b.setToolTip(name)
        b.clicked.connect(act)
        return b

    @staticmethod
    def beside(f):
        """The files of its folder, in the order a file manager shows them."""
        try:
            l = [p for p in f.parent.iterdir() if (not p.name.startswith(".") or p == f) and p.is_file()]
        except OSError:
            return [f]
        l.sort(key=lambda p: [int(x) if x.isdigit() else x.lower() for x in re.split(r"(\d+)", p.name)])
        return l if f in l else [f]

    # ---- keys
    def eventFilter(self, o, e):
        if e.type() != e.Type.KeyPress or not self.isActiveWindow():
            return False
        k = e.key()
        if k in (Qt.Key.Key_Escape, Qt.Key.Key_Space) and not e.isAutoRepeat():
            self.close()
        elif k in (Qt.Key.Key_Left, Qt.Key.Key_Right):
            self.step(1 if k == Qt.Key.Key_Right else -1)
        elif k in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.start()
        elif k == Qt.Key.Key_P and self.player:
            self.play()
        else:
            return False
        return True

    def step(self, d):
        if len(self.files) > 1:
            self.at = (self.at + d) % len(self.files)
            self.show_()

    def start(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.file)))
        self.close()

    def inspect(self):
        if self.file.is_file():
            subprocess.Popen(["sudosoc-inspect", str(self.file)], start_new_session=True)

    def closeEvent(self, e):
        self.stop()
        for t in self.looks:
            t.requestInterruption()
            t.wait(2000)
        shutil.rmtree(self.tmp, ignore_errors=True)
        super().closeEvent(e)

    def stop(self):
        if self.player:
            self.player.stop()
            self.player.setSource(QUrl())
            self.player = None
        for p in self.jobs:
            p.blockSignals(True)
            p.kill()
            p.waitForFinished(500)
        self.jobs = []

    # ---- what there is to see
    def put(self, w):
        while self.stage.count():
            old = self.stage.widget(0)
            self.stage.removeWidget(old)
            old.deleteLater()
        self.stage.addWidget(w)
        return w

    def say(self, text):
        w = QLabel(text)
        w.setAlignment(Qt.AlignmentFlag.AlignCenter)
        w.setWordWrap(True)
        w.setStyleSheet(f"color:{skin.PAL['muted']};")
        return self.put(w)

    def show_(self):
        self.stop()
        for t in self.looks:
            t.requestInterruption()
        self.looks = [t for t in self.looks if t.isRunning()]
        f = self.file = self.files[self.at]
        self.setWindowTitle(f.name)
        self.name.setText(self.name.fontMetrics().elidedText(inspect_file.re.sub("[\u202a-\u202e\u2066-\u2069]", "\u2423", f.name), Qt.TextElideMode.ElideMiddle, max(300, self.width() - 480)))
        self.count.setText(f"{self.at + 1} of {len(self.files)}")
        for w in (self.prev, self.next, self.count):
            w.setVisible(len(self.files) > 1)
        self.warn.hide()
        try:
            st = f.stat()
        except OSError:
            self.about.setText("")
            self.foot.setText("")
            self.say("It is not there any more, or it cannot be read.")
            return
        db = QMimeDatabase()
        m = db.mimeTypeForFile(str(f), QMimeDatabase.MatchMode.MatchContent if f.is_file() else QMimeDatabase.MatchMode.MatchDefault)
        by_name = db.mimeTypeForFile(str(f), QMimeDatabase.MatchMode.MatchExtension)
        self.kind = by_name if by_name.inherits(m.name()) or m.isDefault() or m.name() in ("text/plain", "application/zip") else m
        self.about.setText("  ·  ".join(x for x in (self.kind.comment(), human(st.st_size) if f.is_file() else "", inspect_file.datetime.fromtimestamp(st.st_mtime).strftime("%d %b %Y, %H:%M")) if x))
        self.foot.setText("")
        self.look_in.setVisible(f.is_file())
        if f.is_file():
            self.foot.setText("Adding up its fingerprint..." if st.st_size > 5e7 else " ")
            t = Look(f)
            t.done.connect(self.known)
            self.looks.append(t)
            t.start()
        self.foot.setVisible(f.is_file())
        self.pick(f, st)

    def known(self, path, r):
        if path != str(self.file):
            return
        self.foot.setText(f"SHA-256  {r['hashes']['sha256']}")
        bad = [s for tone, s in r["notes"]]
        if bad:
            self.warn.setText("\n".join(bad))
            self.warn.show()

    def pick(self, f, st):
        ext, n = f.suffix.lower().lstrip("."), self.kind.name()
        try:
            if f.is_dir():
                return self.folder(f)
            if not st.st_size:
                return self.say("It is empty.")
            with open(f, "rb") as h:
                first = h.read(4096)
            if first[:2] == b"MZ" or first[:4] == b"\x7fELF":
                return self.program(f, "Windows" if first[:2] == b"MZ" else "Linux")
            if n.startswith("image/") and self.image(f, n):
                return None
            if n.startswith(("video/", "audio/")):
                return self.film(f, n.startswith("video/"))
            if n == "application/pdf":
                return self.pdf(f)
            if ext in OFFICE:
                return self.office(f, ext)
            if n.startswith("font/") or ext in ("ttf", "otf", "woff", "woff2"):
                return self.font_(f)
            if ext in ARCHIVES or "compressed" in n or "archive" in n:
                return self.archive(f)
            if b"\0" not in first:
                return self.text(f, ext)
        except OSError as e:
            return self.say(e.strerror or "It cannot be read.")
        return self.bare(f)

    def image(self, f, n):
        r = QImageReader(str(f))
        r.setAutoTransform(True)
        r.setDecideFormatFromContent(True)
        size = r.size()
        w = Picture()
        if n in ("image/gif", "image/webp", "image/apng") and r.supportsAnimation() and r.imageCount() != 1:
            m = QMovie(str(f), parent=w)
            w.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
            w.setMovie(m)
            m.start()
        else:
            if size.isValid():
                big = self.screen().size() * self.devicePixelRatioF()
                if n.startswith("image/svg"):
                    r.setScaledSize(size.scaled(big * .8, Qt.AspectRatioMode.KeepAspectRatio))
                elif size.width() > big.width() * 2 or size.height() > big.height() * 2:
                    r.setScaledSize(size.scaled(big, Qt.AspectRatioMode.KeepAspectRatio))
            i = r.read()
            if i.isNull():
                return False
            w.put(QPixmap.fromImage(i))
        if size.isValid() and not n.startswith("image/svg"):
            self.about.setText(self.about.text() + f"  ·  {size.width()} × {size.height()}")
        self.put(w)
        return True

    def text(self, f, ext):
        with open(f, "rb") as h:
            raw = h.read(TEXT)
        for enc in ("utf-8", "cp1256" if sum(192 <= b for b in raw[:4000]) > len(raw[:4000]) / 4 else "cp1252", "latin-1"):
            try:
                t = raw.decode(enc)
                break
            except UnicodeDecodeError as e:
                if enc == "utf-8" and len(raw) == TEXT and e.start > len(raw) - 4:       # cut in the middle of a letter
                    t = raw[:e.start].decode()
                    break
        if ext in ("md", "markdown"):
            w = QTextBrowser()
            w.setOpenLinks(False)
            w.loadResource = lambda *_: None            # pictures from elsewhere are not fetched
            w.setMarkdown(t)
        else:
            w = QPlainTextEdit(t)
            w.setReadOnly(True)
            w.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
            w.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth if ext in ("txt", "log", "") else QPlainTextEdit.LineWrapMode.NoWrap)
            if ext not in ("txt", "log", "csv", ""):
                w.colours = Colours(w.document(), ext)
        w.setStyleSheet(f"QPlainTextEdit, QTextBrowser {{ border:none; padding:14px 20px; background:{skin.PAL['bg']}; }}")
        self.put(w)
        if f.stat().st_size > TEXT:
            self.about.setText(self.about.text() + f"  ·  the first {human(TEXT)}")

    def run(self, cmd, then):
        p = QProcess(self)
        self.jobs.append(p)
        p.setProcessChannelMode(QProcess.ProcessChannelMode.SeparateChannels)

        def done(c, _):
            if c and b"namespace" in bytes(p.readAllStandardError()):
                self.say("This system forbids programs to shut each other in boxes, and without one this kind of file is not opened here. The setting is under Protection.")
            else:
                then(c, bytes(p.readAllStandardOutput()))
        p.finished.connect(done)
        p.errorOccurred.connect(lambda e: then(127, b"") if e == QProcess.ProcessError.FailedToStart else None)
        QTimer.singleShot(90000, lambda: p in self.jobs and p.kill())
        p.start(cmd[0], cmd[1:])

    def room(self):
        return Path(tempfile.mkdtemp(dir=self.tmp))

    def pdf(self, f, more=""):
        at = self.room()
        cmd = boxed(["pdftoppm", "-r", str(int(110 * self.devicePixelRatioF())), "-l", str(PAGES), "-jpeg", "/in.pdf", "/box/p"], [(f, "/in.pdf")], at)
        if not cmd or not shutil.which("pdftoppm"):
            return self.say("Showing pages needs poppler and bubblewrap:  sudosoc upgrade settings")
        self.say("Reading the pages...")

        def done(c, _):
            pages = sorted(at.glob("p*.jpg"))
            if not pages:
                return self.say("The pages could not be shown. It may have a password.")
            box = QWidget()
            v = QVBoxLayout(box)
            v.setContentsMargins(20, 18, 20, 18)
            v.setSpacing(16)
            wide = self.width() - 90
            for p in pages:
                l, x = QLabel(), QPixmap(str(p))
                r = self.devicePixelRatioF()
                if x.width() > wide * r:
                    x = x.scaledToWidth(int(wide * r), Qt.TransformationMode.SmoothTransformation)
                x.setDevicePixelRatio(r)
                l.setPixmap(x)
                l.setAlignment(Qt.AlignmentFlag.AlignCenter)
                v.addWidget(l)
            if len(pages) == PAGES:
                v.addWidget(skin.muted(f"These are the first {PAGES} pages. Enter opens all of it."))
            s = QScrollArea()
            s.setWidgetResizable(True)
            s.setFrameShape(QScrollArea.Shape.NoFrame)
            s.setWidget(box)
            box.setAutoFillBackground(False)
            self.put(s)
            s.setFocus()
        self.run(cmd, done)

    def office(self, f, ext):
        at = self.room()
        # A profile of its own in which macros are off for good.
        prof = at / "lo/user"
        prof.mkdir(parents=True)
        (prof / "registrymodifications.xcu").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<oor:items xmlns:oor="http://openoffice.org/2001/registry" xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
            '<item oor:path="/org.openoffice.Office.Common/Security/Scripting"><prop oor:name="DisableMacrosExecution" oor:op="fuse"><value>true</value></prop></item>'
            '<item oor:path="/org.openoffice.Office.Common/Security/Scripting"><prop oor:name="MacroSecurityLevel" oor:op="fuse"><value>3</value></prop></item>'
            '<item oor:path="/org.openoffice.Office.Common/Security/Scripting"><prop oor:name="DisableActiveContent" oor:op="fuse"><value>true</value></prop></item></oor:items>')
        cmd = boxed(["/usr/lib/libreoffice/program/soffice", "-env:UserInstallation=file:///box/lo", "--headless", "--norestore", "--convert-to", "pdf", "--outdir", "/box/out", f"/in.{ext}"], [(f, f"/in.{ext}")], at)
        if not cmd or not Path("/usr/lib/libreoffice/program/soffice").exists():
            return self.say("Showing this needs LibreOffice and bubblewrap:  sudosoc upgrade everyday")
        self.say("Turning it into pages...")
        self.run(cmd, lambda *_: self.pdf(at / "out/in.pdf") if (at / "out/in.pdf").is_file() else self.say("It could not be turned into pages. It may have a password, or be damaged."))

    def archive(self, f):
        self.say("Reading the list...")

        def done(c, o):
            rows, total = [], 0
            for x in o.decode(errors="replace").splitlines():
                m = re.match(r"(\S)\S*\s+\S+\s+\S+\s+\S+\s+(\d+)\s+(\S+\s+\S+\s+\S+)\s(.*)", x)
                if m:
                    total += int(m[2])
                    if len(rows) < 3000:
                        rows.append(f"{human(int(m[2])) if m[1] != 'd' else '':>10}   {m[3]:<13}  {m[4]}")
            if not rows:
                return self.say("Its list could not be read. It may have a password.")
            w = QPlainTextEdit("\n".join(rows))
            w.setReadOnly(True)
            w.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
            w.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
            w.setStyleSheet(f"QPlainTextEdit {{ border:none; padding:14px 20px; background:{skin.PAL['bg']}; }}")
            self.put(w)
            self.about.setText(self.about.text() + f"  ·  {len(rows)}{'+' if len(rows) == 3000 else ''} inside, {human(total)} when unpacked")
            if total > 100 * f.stat().st_size and total > 2e9:
                self.warn.setText(f"It is {human(f.stat().st_size)} and becomes {human(total)}. A file like that can be made to fill a disk.")
                self.warn.show()
        self.run(["bsdtar", "-tvf", str(f)], done)

    def film(self, f, video):
        try:
            from PyQt6.QtMultimedia import QAudioOutput, QMediaPlayer
            from PyQt6.QtMultimediaWidgets import QVideoWidget
        except ImportError:
            return self.bare(f)
        box = QWidget()
        v = QVBoxLayout(box)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        p = self.player = QMediaPlayer(box)
        self.sound = QAudioOutput(box)
        self.sound.setVolume(.6)
        p.setAudioOutput(self.sound)
        if video:
            s = QVideoWidget()
            p.setVideoOutput(s)
        else:
            s = Picture()
            s.put(skin.glyph("music", 128).pixmap(128, 128))
        v.addWidget(s, 1)
        bar = QHBoxLayout()
        bar.setContentsMargins(20, 10, 20, 10)
        bar.setSpacing(14)
        self.go = self.tool("pause", "Play or pause (P)", self.play)
        self.go.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        line, t = QSlider(Qt.Orientation.Horizontal), skin.muted("0:00", 12)
        line.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        line.sliderMoved.connect(p.setPosition)
        p.durationChanged.connect(lambda d: line.setRange(0, d))

        def when(x):
            if not line.isSliderDown():
                line.setValue(x)
            t.setText(f"{x // 60000}:{x // 1000 % 60:02} of {p.duration() // 60000}:{p.duration() // 1000 % 60:02}")
        p.positionChanged.connect(when)
        p.playbackStateChanged.connect(lambda s: self.go.setIcon(skin.glyph("pause" if s == p.PlaybackState.PlayingState else "play", 18)))
        p.errorOccurred.connect(lambda *_: self.bare(f))
        for w in (self.go, line, t):
            bar.addWidget(w, 1 if w is line else 0)
        v.addLayout(bar)
        self.put(box)
        p.setSource(QUrl.fromLocalFile(str(f)))
        p.play()

    def play(self):
        p = self.player
        p.pause() if p.playbackState() == p.PlaybackState.PlayingState else p.play()

    def font_(self, f):
        i = QFontDatabase.addApplicationFontFromData(f.read_bytes())
        fam = QFontDatabase.applicationFontFamilies(i) if i >= 0 else []
        if not fam:
            return self.bare(f)
        box = QWidget()
        v = QVBoxLayout(box)
        v.setContentsMargins(36, 26, 36, 26)
        for size, t in ((40, fam[0]), (26, "The quick brown fox jumps over the lazy dog"), (26, "صِفْ خَلْقَ خَوْدٍ كمثلِ الشمسِ إذ بزغت"), (20, "ABCDEFGHIJKLMNOPQRSTUVWXYZ"), (20, "abcdefghijklmnopqrstuvwxyz"), (20, "0123456789  ( ) { } [ ] & @ # % ! ? ; :"), (13, "The quick brown fox jumps over the lazy dog. 0123456789")):
            l = QLabel(t)
            q = QFont(fam[0])
            q.setPixelSize(size)
            l.setFont(q)
            l.setStyleSheet(f"font-family:'{fam[0]}'; font-size:{size}px;")
            l.setWordWrap(True)
            v.addWidget(l)
        v.addStretch(1)
        self.put(box)

    def facts(self, icon, title, lines):
        box = QWidget()
        v = QVBoxLayout(box)
        v.addStretch(1)
        i = QLabel()
        i.setPixmap(icon.pixmap(QSize(112, 112)))
        i.setAlignment(Qt.AlignmentFlag.AlignCenter)
        v.addWidget(i)
        t = QLabel(title)
        t.setFont(skin.head_font(16))
        t.setAlignment(Qt.AlignmentFlag.AlignCenter)
        v.addWidget(t)
        m = skin.muted("\n".join(lines))
        m.setAlignment(Qt.AlignmentFlag.AlignCenter)
        v.addWidget(m)
        v.addStretch(1)
        self.put(box)

    def folder(self, f):
        n = list(f.iterdir())
        d = sum(p.is_dir() for p in n)
        self.facts(QFileIconProvider().icon(QFileInfo(str(f))), f"{len(n)} inside", [f"{d} folders, {len(n) - d} files"] + sorted(p.name for p in n if not p.name.startswith("."))[:12])

    def program(self, f, of):
        self.facts(QIcon.fromTheme("sudosoc-glyph-windows" if of == "Windows" else "sudosoc-glyph-terminal"), f"A program for {of}",
                   ["It was not started.", "Its fingerprint is below. The shield above shows what else can be told without running it."])

    def bare(self, f):
        self.facts(QIcon.fromTheme(self.kind.iconName(), QIcon.fromTheme("unknown")), self.kind.comment() or "A file", ["There is no picture of this kind of file."])

    def paintEvent(self, _):
        """Not glass: a picture is looked at on a quiet ground."""
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(skin.PAL["surface"]))
        p.end()


def main():
    files = [Path(re.sub(r"^file://", "", a)).absolute() for a in sys.argv[1:] if not a.startswith("--")]
    files = [f for f in files if f.exists()]
    if not files or "-h" in sys.argv or "--help" in sys.argv:
        print(__doc__.strip())
        return 0 if len(sys.argv) > 1 and not files and sys.argv[1] in ("-h", "--help") else 2
    app = QApplication(sys.argv[:1])
    app.setApplicationName("Preview")
    app.setDesktopFileName("sudosoc-preview")
    skin.dress(app)
    w = Preview(files)
    w.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
