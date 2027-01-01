"""Asking the machine questions, and telling it to do things.

Nothing in the window ever waits: a question is a Probe that answers when
it is ready, and an action goes through the one Runner, which shows what is
happening in words and keeps the raw output for whoever wants it.
"""
import os
import re
import shutil
from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import QObject, QProcess, QTimer, pyqtSignal

ASKPASS = Path("/usr/lib/sudosoc/sudosoc-askpass")
EASY = "/usr/lib/sudosoc/easy"               # what goes without the password
KCMS = [Path("/usr/lib/qt6/plugins/plasma/kcms")]
_live = set()


def have(cmd):
    return shutil.which(cmd) is not None


def read(path, default=""):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return default


def os_release():
    return dict(re.findall(r'^(\w+)="?([^"\n]*)"?$', read("/etc/os-release"), re.M))


def version():
    return read("/usr/share/sudosoc/version", "development copy")


def probe(cmd, answer, timeout=30000):
    """Run cmd; call answer(exit code, output). -1 means it could not run."""
    if not have(cmd[0]):
        QTimer.singleShot(0, lambda: answer(-1, ""))
        return
    p = QProcess()
    _live.add(p)
    p.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
    done = []

    def finish(code):
        if done:
            return
        done.append(1)
        out = bytes(p.readAll()).decode(errors="replace").strip()
        _live.discard(p)
        try:
            answer(code, out)
        except RuntimeError:            # the window went away first
            pass

    p.finished.connect(lambda c, _s: finish(c))
    p.errorOccurred.connect(lambda _e: finish(-1))
    QTimer.singleShot(timeout, lambda: None if done else p.kill())
    p.start(cmd[0], cmd[1:])


def service(name, answer):
    """answer("active" | "inactive" | "failed" | "missing")"""
    probe(["systemctl", "show", name, "-p", "ActiveState,LoadState", "--value"],
          lambda c, o: answer("missing" if c or "not-found" in o else next((w for w in o.split() if w != "loaded"), "inactive")))


# What sudo and pacman say, and what it means.
MEANS = [
    (r"no password was provided|a password is required", "Cancelled - no password was entered."),
    (r"incorrect password|try again", "The password was not accepted."),
    (r"is not in the sudoers", "This account is not allowed to change the system."),
    (r"There is news to read first", "There is news to read first. It is on this page."),
    (r"It probably had a question", "pacman had a question. Use Update in a terminal to answer it."),
    (r"unable to lock database", "Another package manager is running. Close it and try again."),
    (r"failed to synchronize|could not resolve host|Failed to connect|failed retrieving file", "The download servers could not be reached. Check the network."),
    (r"not enough free disk space|No space left", "There is not enough free disk space."),
    (r"required by|breaks dependency", "Something else needs it, so it stays. Details names what."),
    (r"One or more PGP signatures could not be verified|unknown public key", "Its author's key is not known here. Install it from a terminal, where you can be asked about the key."),
    (r"A failure occurred in|error making", "It could not be built. Details has the reason."),
    (r"Automatic time synchronization is enabled|NTP not supported", "The automatic clock did not let go. Try again."),
    (r"target not found", "It is no longer on offer. Refresh the list."),
    (r"conflicting files", "Some files already exist and belong to nobody. Details has the list."),
]


class Runner(QObject):
    """One action at a time."""
    started = pyqtSignal(str)
    line = pyqtSignal(str)
    finished = pyqtSignal(int, str)       # code, one sentence

    def __init__(self):
        super().__init__()
        self.proc, self.text, self.then, self.words = None, "", None, ("", "")

    def busy(self):
        return self.proc is not None and self.proc.state() != QProcess.ProcessState.NotRunning

    def run(self, args, doing, done="Done.", root=False, then=None, stdin=None):
        """root: True asks for the password; "easy" is a word of sudosoc-easy and its
        argument, which goes without."""
        if self.busy():
            self.line.emit("Still working on the last thing.")
            return False
        self.text, self.then, self.words = "", then, (doing, done)
        self.proc = QProcess(self)
        env = self.proc.processEnvironment()
        for k, v in os.environ.items():
            env.insert(k, v)
        if ASKPASS.exists():                # also for a program that calls sudo itself
            env.insert("SUDO_ASKPASS", str(ASKPASS))
        env.insert("SUDOSOC_ASKS_FOR", doing.split(". ")[0])
        if root == "easy":
            args = [EASY] + args
        if root:
            if ASKPASS.exists():
                args = ["sudo", "-A"] + args
            else:
                args = [("pkexec" if have("pkexec") else "sudo")] + args
        self.proc.setProcessEnvironment(env)
        self.proc.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.proc.readyReadStandardOutput.connect(self._read)
        self.proc.finished.connect(lambda c, _s: self._done(c))
        self.proc.errorOccurred.connect(lambda e: self._done(127) if e == QProcess.ProcessError.FailedToStart else None)
        self.started.emit(doing)
        self.line.emit(f"\n{datetime.now():%H:%M:%S}  {doing}\n$ " + " ".join(args))
        self.proc.start(args[0], args[1:])
        if stdin is not None:               # never shown, and never on a command line
            self.proc.write(stdin.encode())
            self.proc.closeWriteChannel()
        return True

    def _read(self):
        s = bytes(self.proc.readAllStandardOutput()).decode(errors="replace")
        self.text += s
        for row in re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", s).splitlines():
            self.line.emit("  " + row.rsplit("\r", 1)[-1])

    def _done(self, code):
        if code == 0:
            says = self.words[1]
        elif code == 127:
            says = "That command is not installed."
        else:
            says = next((m for r, m in MEANS if re.search(r, self.text, re.I)), "It did not finish. Details has the reason.")
        then, self.then = self.then, None
        if code == 0 and then:
            QTimer.singleShot(0, then)      # the next step reports for both
            return
        self.finished.emit(code, says)
