#!/usr/bin/env python3
"""
sudosoc-dock - what is on the dock, and how the dock behaves.

  sudosoc-dock                        what is on it
  sudosoc-dock add THING...           a program (its id), a folder, a file or a link
  sudosoc-dock action NAME COMMAND    a button that runs a command  [--icon X] [--terminal]
  sudosoc-dock remove THING...
  sudosoc-dock order THING...         put them in this order
  sudosoc-dock hide always|behind|auto
                                      always there; steps behind windows; or
                                      out of sight until the pointer touches
                                      the bottom edge in the middle
  sudosoc-dock size N                 height in pixels, 40 to 120
  sudosoc-dock desktop ID             put a program on the desktop
  sudosoc-dock reset                  back to what it came with
  sudosoc-dock pick program|file|action
                                      a window to choose from

The dock is Plasma's own task bar. This asks the running desktop to change
it, so a change shows at once and right-clicking an icon still works.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

APPS = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "applications"
FIRST = ["applications:org.kde.dolphin.desktop", "preferred://browser", "applications:sudosoc-terminal.desktop",
         "applications:sudosoc-arsenal.desktop", "applications:org.kde.kate.desktop", "applications:sudosoc-settings.desktop"]
# our words, and Plasma's
HIDE = {"always": "none", "behind": "dodgewindows", "auto": "autohide"}
FIND = """var D=null,T=null,B=null,P=panels();
for(var i=0;i<P.length;++i){var w=P[i].widgets("org.kde.plasma.icontasks");if(w.length&&!T){D=P[i];T=w[0];T.currentConfigGroup=["General"]}
var c=P[i].widgets("org.kde.plasma.digitalclock");if(c.length&&!B){B=c[0];B.currentConfigGroup=["Appearance"]}}
"""
# Ready-made buttons: name, icon, command.
ACTIONS = [
    ("Take a screenshot", "spectacle", "spectacle -r"),
    ("Show the desktop", "user-desktop", "busctl --user call org.kde.KWin /KWin org.kde.KWin showDesktop b true"),
    ("Lock the screen", "system-lock-screen", "loginctl lock-session"),
    ("Shared folder", "folder-network", "xdg-open ~/Shared"),
    ("Protection", "preferences-security", "sudosoc-settings Mode"),
    ("Updates", "system-software-update", "sudosoc-settings Updates"),
    ("Change the theme", "preferences-desktop-theme", "sudosoc-settings Themes"),
    ("Wi-Fi and network", "preferences-system-network", "sudosoc-settings Connections"),
    ("Start Android", "waydroid", "sudosoc-android start"),
    ("System monitor", "utilities-system-monitor", "plasma-systemmonitor"),
]


def shell(script):
    """Run a script in the desktop; what it printed, or None with no desktop."""
    try:
        r = subprocess.run(["busctl", "--user", "--json=short", "call", "org.kde.plasmashell", "/PlasmaShell", "org.kde.PlasmaShell", "evaluateScript", "s", FIND + script],
                           capture_output=True, text=True, timeout=15)
        return json.loads(r.stdout)["data"][0] if r.returncode == 0 else None
    except (OSError, ValueError, KeyError, IndexError, subprocess.TimeoutExpired):
        return None


def state():
    """{"items": [...], "hide": "behind", "size": 62}, or None."""
    o = shell('if(T){print(JSON.stringify({l:T.readConfig("launchers"),h:D.hiding,s:D.height}))}')
    try:
        d = json.loads(o)
    except (TypeError, ValueError):
        return None
    items = d["l"] if isinstance(d["l"], list) else [x for x in str(d["l"] or "").split(",") if x]
    return {"items": items, "hide": {v: k for k, v in HIDE.items()}.get(d["h"], "behind"), "size": d["s"]}


def put(items):
    items = list(dict.fromkeys(items))
    return shell(f'if(T){{T.writeConfig("launchers",{json.dumps(items)});T.reloadConfig();print("ok")}}') == "ok"


def hide(how):
    return shell(f'if(D){{D.hiding={json.dumps(HIDE[how])};print("ok")}}') == "ok"


def size(n):
    return shell(f'if(D){{D.height={max(40, min(120, int(n)))};print("ok")}}') == "ok"


def clock(hours=None, seconds=None):
    """The clock on the bar: (0 for 12 hours, 1 as the region, 2 for 24; seconds)."""
    if hours is None:
        o = shell('if(B){print(JSON.stringify([B.readConfig("use24hFormat",1),B.readConfig("showSeconds",1)]))}')
        try:
            h, s = json.loads(o)
            return int(h), int(s) == 2
        except (TypeError, ValueError):
            return None
    return shell(f'if(B){{B.writeConfig("use24hFormat",{int(hours)});B.writeConfig("showSeconds",{2 if seconds else 0});B.reloadConfig();print("ok")}}') == "ok"


def upgrade():
    """Give a dock made by an earlier version what new ones have at the end."""
    import time
    for _ in range(12):                 # the desktop may be starting again
        if state():
            break
        time.sleep(1.5)
    # Konsole and the terminal are one program now, so one place is enough:
    # on the dock, and among what is pinned in the menu.
    s, old, new = state(), "org.kde.konsole.desktop", "sudosoc-terminal.desktop"
    if s and any(x.endswith(old) for x in s["items"]):
        put(["applications:" + new if x.endswith(old) else x for x in s["items"]])
    shell("""for(var i=0;i<P.length;++i){var m=P[i].widgets("com.sudosoc.launcher");for(var j=0;j<m.length;++j){m[j].currentConfigGroup=["General"];
var l=m[j].readConfig("pinned",[]);if(typeof l=="string")l=l?l.split(","):[];var n=[],hit=false;
for(var k=0;k<l.length;++k){var x=String(l[k]);if(x.indexOf("org.kde.konsole.desktop")>=0){x=x.replace("org.kde.konsole.desktop","sudosoc-terminal.desktop");hit=true}if(n.indexOf(x)<0)n.push(x)}
if(hit){m[j].writeConfig("pinned",n);m[j].reloadConfig()}}}""")
    import bar
    bar.upgrade()
    return shell('if(D&&D.location=="bottom"&&!D.widgets("com.sudosoc.dockadd").length)D.addWidget("com.sudosoc.dockadd");print("ok")') == "ok"


def desktop(i):
    """A copy of a program's own entry on the desktop."""
    import shutil
    i = i.removeprefix("applications:").removesuffix(".desktop") + ".desktop"
    src = next((d / i for d in [APPS] + [Path(x) / "applications" for x in (os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":")] if (d / i).exists()), None)
    r = subprocess.run(["xdg-user-dir", "DESKTOP"], capture_output=True, text=True).stdout.strip() or str(Path.home() / "Desktop")
    if not src:
        return False
    to = Path(r) / i
    to.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(src, to)
    to.chmod(0o755)                 # or the desktop asks before every start
    return True


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:40] or "item"


def launcher(name, exec_, icon, terminal=False):
    """A .desktop file of its own for something that is not a program."""
    APPS.mkdir(parents=True, exist_ok=True)
    f, n = APPS / f"sudosoc-dock-{slug(name)}.desktop", 2
    text = (f"[Desktop Entry]\nType=Application\nName={name}\nExec={exec_}\nIcon={icon}\nTerminal={'true' if terminal else 'false'}\n"
            "NoDisplay=true\nStartupNotify=false\nX-SUDOSOC-Dock=true\n")
    while f.exists() and f.read_text() != text:
        f, n = APPS / f"sudosoc-dock-{slug(name)}-{n}.desktop", n + 1
    f.write_text(text)
    subprocess.run(["kbuildsycoca6"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return "applications:" + f.name


def quote(s):
    """For an Exec line, which has rules of its own."""
    return '"' + re.sub(r'(["`$\\])', r"\\\1", s).replace("%", "%%") + '"'


def entry(thing):
    """What the dock calls a thing the user named."""
    if thing.startswith(("applications:", "preferred:")):
        return thing
    if re.match(r"https?://", thing):
        return launcher(re.sub(r"^https?://(www\.)?", "", thing).split("/")[0], "xdg-open " + quote(thing), "internet-web-browser")
    from urllib.parse import unquote
    p = Path(unquote(thing.removeprefix("file://"))).expanduser()
    if p.suffix == ".desktop" and p.exists():
        for d in [APPS] + [Path(x) / "applications" for x in (os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":")]:
            if p.is_relative_to(d):
                return "applications:" + str(p.relative_to(d)).replace("/", "-")
        return p.as_uri()
    if p.exists():
        icon = "folder"
        if not p.is_dir():
            try:
                from PyQt6.QtCore import QMimeDatabase
                icon = QMimeDatabase().mimeTypeForFile(str(p)).iconName()
            except ImportError:
                icon = "text-x-generic"
        return launcher(p.name or "Folder", "xdg-open " + quote(str(p.resolve())), icon)
    return "applications:" + thing.removesuffix(".desktop") + ".desktop"


def label(item):
    """(name, icon) of something on the dock."""
    import open_with
    if item == "preferred://browser":
        return "Web browser", "internet-web-browser"
    if item.startswith("preferred:"):
        return item.split("//")[-1].capitalize(), "applications-other"
    p = label.all = getattr(label, "all", None) or open_with.programs()
    q = p.get(item.removeprefix("applications:")) or open_with.programs().get(item.removeprefix("applications:"))
    return (q[0], q[2]) if q else (Path(item).stem, "application-x-executable")


def add(things):
    s = state()
    if s is None:
        return False
    label.all = None
    return put(s["items"] + [entry(t) for t in things])


def remove(things):
    s = state()
    gone = {t if ":" in t else "applications:" + t.removesuffix(".desktop") + ".desktop" for t in things}
    if s is None or not put([x for x in s["items"] if x not in gone]):
        return False
    for x in gone:                              # files made only for the dock go with it
        f = APPS / x.removeprefix("applications:")
        if f.name.startswith("sudosoc-dock-") and f.exists():
            f.unlink()
    return True


# ------------------------------------------------------- windows to choose from

def pick(kind, parent=None):
    """Ask what to add, and add it. Returns whether anything was."""
    from PyQt6.QtCore import QSize, Qt
    from PyQt6.QtGui import QIcon
    from PyQt6.QtWidgets import (QCheckBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMenu, QPushButton, QVBoxLayout)
    import open_with
    import sudosoc_skin as skin
    if kind == "file":
        m = QMenu(parent)
        a, b = m.addAction(QIcon.fromTheme("folder"), "A folder"), m.addAction(QIcon.fromTheme("text-x-generic"), "A file")
        from PyQt6.QtGui import QCursor
        got = m.exec(QCursor.pos())
        f = QFileDialog.getExistingDirectory(parent, "A folder for the dock", str(Path.home())) if got == a else QFileDialog.getOpenFileName(parent, "A file for the dock", str(Path.home()))[0] if got == b else ""
        return bool(f) and add([f])
    d = QDialog(parent)
    d.resize(520, 600 if kind == "program" else 300)
    v = QVBoxLayout(d)
    v.setContentsMargins(0, 0, 0, 0)
    v.setSpacing(0)
    title, sub = ("Add a program", "Pick as many as you like") if kind == "program" else ("Add an action", "A button that runs a command")
    d.setWindowTitle(title)
    v.addWidget(skin.Header(title, sub))
    b = QVBoxLayout()
    b.setContentsMargins(20, 14, 20, 16)
    b.setSpacing(10)
    v.addLayout(b, 1)
    box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
    ok = box.button(QDialogButtonBox.StandardButton.Ok)
    ok.setText("Add")
    ok.setEnabled(False)
    box.accepted.connect(d.accept)
    box.rejected.connect(d.reject)
    if kind == "program":
        find, lst = QLineEdit(), QListWidget()
        find.setPlaceholderText("Find a program")
        find.setClearButtonEnabled(True)
        lst.setIconSize(QSize(32, 32))
        there = set((state() or {"items": []})["items"])
        for i, p in sorted(open_with.programs().items(), key=lambda x: x[1][0].lower()):
            if p[4] or "applications:" + i in there:
                continue
            it = QListWidgetItem(QIcon.fromTheme(p[2], QIcon.fromTheme("application-x-executable")) if not p[2].startswith("/") else QIcon(p[2]), p[0])
            it.setData(Qt.ItemDataRole.UserRole, i)
            it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            it.setCheckState(Qt.CheckState.Unchecked)
            it.setSizeHint(QSize(0, 44))
            lst.addItem(it)

        def marked():
            return [lst.item(k).data(Qt.ItemDataRole.UserRole) for k in range(lst.count()) if lst.item(k).checkState() == Qt.CheckState.Checked]
        find.textChanged.connect(lambda t: [lst.item(k).setHidden(t.lower() not in lst.item(k).text().lower()) for k in range(lst.count())])
        lst.itemChanged.connect(lambda _: ok.setEnabled(bool(marked())))
        lst.itemActivated.connect(lambda it: it.setCheckState(Qt.CheckState.Unchecked if it.checkState() == Qt.CheckState.Checked else Qt.CheckState.Checked))
        b.addWidget(find)
        b.addWidget(lst, 1)
        b.addWidget(box)
        find.setFocus()
        return d.exec() == QDialog.DialogCode.Accepted and add(marked())
    f = QFormLayout()
    f.setSpacing(10)
    name, cmd, term, ready = QLineEdit(), QLineEdit(), QCheckBox("Show it in a terminal"), QPushButton("Ready-made")
    name.setPlaceholderText("Scan my network")
    cmd.setPlaceholderText("nmap -sn 192.168.1.0/24")
    icon = ["system-run"]
    m = QMenu(ready)
    for n, i, c in ACTIONS:
        m.addAction(QIcon.fromTheme(i), n).triggered.connect(lambda _=0, n=n, i=i, c=c: (name.setText(n), cmd.setText(c), icon.__setitem__(0, i), term.setChecked(False)))
    ready.setMenu(m)
    ready.setAutoDefault(False)
    for w in (name, cmd):
        w.textChanged.connect(lambda _: ok.setEnabled(bool(name.text().strip() and cmd.text().strip())))
    cmd.textEdited.connect(lambda _: icon.__setitem__(0, "system-run"))
    f.addRow("Name", name)
    f.addRow("Command", cmd)
    f.addRow("", term)
    b.addWidget(ready, 0, Qt.AlignmentFlag.AlignLeft)
    b.addLayout(f)
    note = QLabel("It runs as you, not as root.")
    note.setStyleSheet(f"color:{skin.PAL['muted']};")
    b.addWidget(note)
    b.addStretch(1)
    b.addWidget(box)
    return d.exec() == QDialog.DialogCode.Accepted and action(name.text().strip(), cmd.text().strip(), icon[0], term.isChecked())


def action(name, cmd, icon="system-run", terminal=False):
    line = "bash -c " + quote(cmd + ("; echo; read -rp 'Press Enter to close. '" if terminal else ""))
    return add([launcher(name.replace("\n", " "), line, icon, terminal)])


def main(a):
    sys.path[:0] = [str(p) for p in (Path("/usr/lib/sudosoc"), Path(__file__).resolve().parent) if p.is_dir()]
    cmd, rest = (a[0] if a else "list"), a[1:]
    if cmd in ("-h", "--help", "help"):
        print(__doc__.strip())
        return 0
    if cmd == "list":
        s = state()
        if s is None:
            print("There is no dock, or the desktop is not running.", file=sys.stderr)
            return 1
        for i in s["items"]:
            print(f"  {label(i)[0]:24} {i.removeprefix('applications:')}")
        print(f"\n  hide: {s['hide']}   size: {s['size']}")
        return 0
    if cmd == "add" and rest:
        ok = add(rest)
    elif cmd == "remove" and rest:
        ok = remove(rest)
    elif cmd == "order" and rest:
        ok = put([entry(x) for x in rest])
    elif cmd == "hide" and rest and rest[0] in HIDE:
        ok = hide(rest[0])
    elif cmd == "size" and rest and rest[0].isdigit():
        ok = size(rest[0])
    elif cmd == "desktop" and rest:
        ok = desktop(rest[0])
    elif cmd == "upgrade":
        ok = upgrade()
    elif cmd == "reset":
        ok = put(FIRST) and hide("behind") and size(62)
    elif cmd == "action" and len(rest) >= 2:
        icon = rest[rest.index("--icon") + 1] if "--icon" in rest else "system-run"
        ok = action(rest[0], rest[1], icon, "--terminal" in rest)
    elif cmd == "pick" and rest and rest[0] in ("program", "file", "action"):
        from PyQt6.QtWidgets import QApplication
        import sudosoc_skin as skin
        app = QApplication(sys.argv[:1])
        app.setDesktopFileName("sudosoc-settings")
        skin.dress(app)
        pick(rest[0])
        return 0
    else:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    if not ok:
        print("The desktop did not take it. Is Plasma running, with the dock on screen?", file=sys.stderr)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
