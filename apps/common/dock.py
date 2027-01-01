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
  sudosoc-dock look KEY=VALUE...      shape=round|pill|flat|line|bare
                                      tint=theme|ink|deep|blood   solid=0..100
                                      mark=line|frame|block|none  (what runs)
                                      side=left|middle|right      float=yes|no
                                      wide=yes|no                 gap=0..3
  sudosoc-dock show|hide PIECE...     drawer plus trash windows desktops clock
  sudosoc-dock drawer KEY=VALUE...    open=folders|all  motion=stretch|rise|none
                                      icon=40..96  wide=640..2400  tall=420..1500
                                      often=yes|no  tools=yes|no  fill=yes|no
                                      behind=dim|blur|deep|clear  (the screen)
                                      body=solid|glass|frost      (the drawer)
                                      face=plate|bare|full  glyph=NAME|/a/picture
  sudosoc-dock button first|last|among
                                      where the button of the drawer stands;
                                      among: with the programs, drag it anywhere
  sudosoc-dock key drawer|menu KEYS   the shortcut, such as Meta+A
  sudosoc-dock edit THING             name, icon and command of one of them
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
    ("System monitor", "utilities-system-monitor", "sudosoc-monitor"),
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


# ------------------------------------------------------------ how it looks

STYLE = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "sudosoc/dock.json"
PLAIN = {"shape": "round", "tint": "theme", "solid": 74, "mark": "line"}
PANES = {"pane": "glass", "corner": "round", "edge": "line"}      # of every popup, and the bar: Settings > Panels and popups
STAND = {"side": "middle", "float": True, "wide": False, "gap": 1}
CAN = {"shape": ("round", "pill", "flat", "line", "bare"), "tint": ("theme", "ink", "deep", "blood"), "mark": ("line", "frame", "block", "none"), "side": ("left", "middle", "right"), "pane": ("clear", "glass", "smoke", "solid"), "corner": ("sharp", "soft", "round", "very"), "edge": ("line", "bright", "red", "none")}
DRAWER = {"glyph": "mark", "face": "plate", "behind": "dim", "body": "glass", "fill": False, "open": "folders", "motion": "stretch", "icon": 56, "wide": 1120, "tall": 680, "often": True, "tools": True}
DRAWER_CAN = {"face": ("plate", "bare", "full"), "behind": ("dim", "blur", "deep", "clear"), "body": ("solid", "glass", "frost"), "open": ("folders", "all"), "motion": ("stretch", "rise", "none"), "icon": range(40, 97), "wide": range(640, 2401), "tall": range(420, 1501)}


def style():
    try:
        d = json.loads(STYLE.read_text())
    except (OSError, ValueError):
        d = {}
    d = {k: d[k] if k in d and (k not in CAN or d[k] in CAN[k]) else v for k, v in {**PLAIN, **PANES}.items()}
    return d if d["shape"] in CAN["shape"] else {**d, "shape": "round"}     # a plate, up to 0.13


def restyle(tell=True, **new):
    """Draw the dock. With nothing changed from the theme, our files go away."""
    import shutil
    s = {**style(), **new}
    if new:
        STYLE.parent.mkdir(parents=True, exist_ok=True)
        STYLE.write_text(json.dumps(s, indent=1) + "\n")
    mine = APPS.parent / "plasma/desktoptheme/sudosoc"
    if s == {**PLAIN, **PANES}:
        if mine.is_dir():
            shutil.rmtree(mine)
    else:
        # Plasma takes a theme from one folder only, so ours has all of it: links
        # to the theme's own files, and the few that differ in their place.
        shutil.rmtree(mine, ignore_errors=True)
        src = Path("/usr/share/plasma/desktoptheme/sudosoc")
        for f in src.rglob("*"):
            if f.is_file():
                to = mine / f.relative_to(src)
                to.parent.mkdir(parents=True, exist_ok=True)
                if f.name not in ("panel-background.svg", "tasks.svg", "tooltip.svg", "background.svg"):
                    to.symlink_to(f)
        import sudosoc_skin
        import gen_plasma
        gen_plasma.dock(sudosoc_skin.palette(), APPS.parent, s["shape"], s["tint"], int(s["solid"]), s["mark"], s["pane"], s["corner"], s["edge"])
    if not tell:
        return True
    # Plasma keeps drawings it has made; it lets go of them when the theme changes.
    for f in (Path.home() / ".cache").glob("plasma*svgelements*"):
        f.unlink(missing_ok=True)
    quiet = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL, "check": False}
    for t in ("default", "sudosoc"):
        subprocess.run(["plasma-apply-desktoptheme", t], **quiet)
    return True


def stand(**k):
    """Where it stands and how wide it is; with nothing given, how it is now."""
    if not k:
        o = shell('if(D){print(JSON.stringify({a:D.alignment,f:D.floating,l:D.lengthMode,g:T.readConfig("iconSpacing",1)}))}')
        try:
            d = json.loads(o)
        except (TypeError, ValueError):
            return None
        return {"side": {"center": "middle"}.get(d["a"], d["a"]), "float": bool(d["f"]), "wide": d["l"] == "fill", "gap": int(d["g"])}
    s = ""
    if "side" in k:
        s += f'D.alignment={json.dumps({"middle": "center"}.get(k["side"], k["side"]))};'
    if "float" in k:
        s += f'D.floating={json.dumps(bool(k["float"]))};'
    if "wide" in k:
        s += f'D.lengthMode="{"fill" if k["wide"] else "fit"}";T.writeConfig("fill",{json.dumps(bool(k["wide"]))});T.reloadConfig();'
    if "gap" in k:
        s += f'T.writeConfig("iconSpacing",{max(0, min(3, int(k["gap"])))});T.reloadConfig();'
    return shell(f'if(D){{{s}print("ok")}}') == "ok"


def drawer(**k):
    """The drawer's own settings, or a change to them."""
    pre = 'var w=D?D.widgets("com.sudosoc.drawer"):[];if(w.length){w=w[0];w.currentConfigGroup=["General"];'
    if k:
        ok = shell(pre + "".join(f'w.writeConfig("{x}",{json.dumps(v)});' for x, v in k.items()) + 'w.reloadConfig();print("ok")}') == "ok"
        if ok and {"glyph", "face"} & set(k):
            draw_button()
        return ok
    o = shell(pre + "var r={};" + "".join(f'r.{x}=String(w.readConfig("{x}",{json.dumps(v)}));' for x, v in DRAWER.items()) + "print(JSON.stringify(r))}")
    try:
        d = json.loads(o)
    except (TypeError, ValueError):
        return None
    return {x: d[x] == "true" if isinstance(v, bool) else int(float(d[x])) if isinstance(v, int) else d[x] for x, v in DRAWER.items()}


BUTTON = "applications:sudosoc-drawer.desktop"
PICTURES = APPS.parent / "sudosoc"


def draw_button(d=None):
    """The button as a program of the dock: its entry, and its picture, which is
    drawn here because the dock takes a picture and not a glyph."""
    import sudosoc_skin as skin
    d, c, mine = d or drawer() or DRAWER, skin.PAL, APPS / "sudosoc-drawer.desktop"
    if (d["glyph"], d["face"]) == (DRAWER["glyph"], DRAWER["face"]):
        if mine.exists():               # as it came: the system has that one
            mine.unlink()
            subprocess.run(["kbuildsycoca6"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return
    icon = d["glyph"]
    if not icon.startswith("/"):
        full, bare = d["face"] == "full", d["face"] == "bare"
        a, h = ("#FFFFFF", "#FFFFFF") if full else (c["text"], c["line"])
        plate = "" if bare else (f'<rect x="5" y="5" width="54" height="54" rx="15" fill="{c["accent"] if full else c["surface2"]}" stroke="{c["line"] if full else c["border"]}" stroke-width="1.2"/>')
        k = 2.2 if bare else 1.55
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">{plate}'
               f'<g transform="translate({32 - 12 * k:g} {32 - 12 * k:g}) scale({k})">{skin.glyph_svg(icon, a, h)}</g></svg>\n')
        # A new name each time: a picture under an old name is taken from memory.
        import hashlib
        for f in PICTURES.glob("drawer-*.svg"):
            f.unlink()
        f = PICTURES / f"drawer-{hashlib.sha1(svg.encode()).hexdigest()[:8]}.svg"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(svg)
        icon = str(f)
    APPS.mkdir(parents=True, exist_ok=True)
    to, text = mine, (f"[Desktop Entry]\nType=Application\nName=Programs\nName[ar]=البرامج\nComment=Everything on this machine, in folders\nExec=sudosoc-drawer\nIcon={icon}\n"
                                                 "NoDisplay=true\nStartupNotify=false\nX-SUDOSOC-Dock=true\n")
    if not to.exists() or to.read_text() != text:
        to.write_text(text)
        subprocess.run(["kbuildsycoca6"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def button(where=None):
    """Where the button of the drawer stands: first, last, or among the programs."""
    s = state()
    if s is None:
        return None
    if where is None:
        if BUTTON in s["items"]:
            return "among"
        at = pieces() or {}
        return None if at.get("drawer") is None else "first" if at["drawer"] == 0 else "last"
    if (pieces() or {}).get("drawer") is None and not piece("drawer", True):
        return None
    if where == "among":
        draw_button()
        if BUTTON not in s["items"]:
            n = (len(s["items"]) + 1) // 2      # the middle, until it is dragged elsewhere
            if not put(s["items"][:n] + [BUTTON] + s["items"][n:]):
                return None
    elif BUTTON in s["items"]:
        put([x for x in s["items"] if x != BUTTON])
    pre = 'var w=D?D.widgets("com.sudosoc.drawer"):[];if(w.length){w=w[0];w.currentConfigGroup=["General"];'
    ok = shell(pre + f'w.writeConfig("among",{json.dumps(where == "among")});w.reloadConfig();print("ok")}}') == "ok"
    if where != "among":
        ok = place("drawer", where) and ok
    return where if ok else None


def key(what, keys=None):
    """The shortcut of the drawer or of the menu; with keys, a new one."""
    kind = {"drawer": "com.sudosoc.drawer", "menu": "com.sudosoc.launcher"}[what]
    pre = f'var w=null;for(var i=0;i<P.length&&!w;++i){{var x=P[i].widgets("{kind}");if(x.length)w=x[0]}}if(w){{'
    if keys is None:
        return shell(pre + "print(w.globalShortcut)}")
    return shell(pre + f'w.globalShortcut={json.dumps(keys)};print("ok")}}') == "ok"


def worth(k, v, first, can):
    """A word from the command line as the value it stands for, or None."""
    if k not in first:
        return None
    if k == "glyph":
        return v if v.startswith("/") and Path(v).is_file() or re.fullmatch(r"[a-z-]{2,20}", v) else None
    if isinstance(first[k], bool):
        return {"yes": True, "no": False}.get(v)
    if isinstance(first[k], int):
        n = int(v) if v.isdigit() else -1
        return n if n in can.get(k, range(101)) else None
    return v if v in can[k] else None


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
    shell('if(D&&D.location=="bottom"&&!D.widgets("com.sudosoc.dockadd").length)D.addWidget("com.sudosoc.dockadd")')
    # Once: whoever takes the drawer off afterwards has decided.
    flag = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state")) / "sudosoc/drawer"
    if not flag.exists() and piece("drawer", True):
        flag.parent.mkdir(parents=True, exist_ok=True)
        flag.write_text("1\n")
    # The button joined the programs in 0.12, so that it can be dragged like them.
    flag = flag.with_name("drawer-among")
    if not flag.exists() and (pieces() or {}).get("drawer") is not None and button("among"):
        flag.write_text("1\n")
    elif button() == "among":
        draw_button()                   # in the colours of a new theme
    # The mark, in the middle, since 0.15. A picture or a place somebody chose stays.
    flag = flag.with_name("drawer-mark")
    if not flag.exists() and (now := drawer()):
        if now["glyph"] == "dots":
            drawer(glyph="mark")
        s = state()
        if s and s["items"][:1] == [BUTTON]:
            l = s["items"][1:]
            put(l[:(len(l) + 1) // 2] + [BUTTON] + l[(len(l) + 1) // 2:])
        flag.write_text("1\n")
    return True


# Widgets that can stand on the dock beside the programs, and at which end.
PIECES = {"drawer": ("com.sudosoc.drawer", "first"), "plus": ("com.sudosoc.dockadd", "last"), "trash": ("org.kde.plasma.trash", "last"),
          "windows": ("org.kde.plasma.windowlist", "last"), "clock": ("org.kde.plasma.digitalclock", "last"), "desktops": ("org.kde.plasma.pager", "last")}


def pieces():
    """{piece: where it stands (0 is the left end), or None}"""
    o = shell("if(D){var r={};" + "".join(f'var w=D.widgets("{i}");r.{k}=w.length?w[0].index:null;' for k, (i, _) in PIECES.items()) + "print(JSON.stringify(r))}")
    try:
        return json.loads(o)
    except (TypeError, ValueError):
        return None


def piece(name, on):
    i, end = PIECES[name]
    if not on:
        return shell(f'if(D){{var w=D.widgets("{i}");for(var i=0;i<w.length;++i)w[i].remove();print("ok")}}') == "ok"
    keys = 'n.currentConfigGroup=["Shortcuts"];n.writeConfig("global","Meta+A");' if name == "drawer" else ""
    if shell(f'if(D){{if(!D.widgets("{i}").length){{var n=D.addWidget("{i}");{keys}}}print("ok")}}') != "ok":
        return False
    return place(name, end)


def place(name, end):
    """At the first or the last place. In a call of its own: a widget has no
    place until the call that made it ends."""
    i = PIECES[name][0]
    return shell(f'if(D){{var w=D.widgets("{i}")[0],a=D.widgets(),n={"0" if end == "first" else "a.length-1"};if(w&&w.index!=n)w.index=n;print("ok")}}') == "ok"


def as_it_came():
    """Everything as it came: what is on it, its look, its pieces, the drawer."""
    ok = put(FIRST) and hide("behind") and size(62) and stand(**STAND) and restyle(**PLAIN)
    for k in PIECES:
        piece(k, k in ("drawer", "plus"))
    return drawer(**DRAWER) and button("among") == "among" and key("drawer", "Meta+A") and ok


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
        print("  " + "   ".join(f"{k}: {v if not isinstance(v, bool) else 'yes' if v else 'no'}" for k, v in {**style(), **(stand() or {})}.items()))
        print("  pieces: " + " ".join(k for k, v in (pieces() or {}).items() if v is not None))
        return 0
    if cmd == "add" and rest:
        ok = add(rest)
    elif cmd == "remove" and rest:
        ok = remove(rest)
    elif cmd == "order" and rest:
        ok = put([entry(x) for x in rest])
    elif cmd in ("show", "hide") and rest and all(x in PIECES for x in rest):
        ok = all([piece(x, cmd == "show") for x in rest])
    elif cmd == "restyle":                      # for sudosoc-theme, before it tells the desktop
        ok = restyle(False)
    elif cmd in ("look", "drawer") and rest:
        first, can = ({**PLAIN, **STAND}, {**CAN, "gap": range(4)}) if cmd == "look" else (DRAWER, DRAWER_CAN)
        new = {k: worth(k, v, first, can) for k, _, v in (x.partition("=") for x in rest)}
        if None in new.values():
            print("Not known: " + ", ".join(k for k, v in new.items() if v is None), file=sys.stderr)
            return 2
        a, b = ({k: v for k, v in new.items() if k in p} for p in (PLAIN, STAND))
        ok = drawer(**new) if cmd == "drawer" else (not a or restyle(**a)) and (not b or stand(**b))
    elif cmd == "edit" and rest:
        import entry_editor
        return entry_editor.main([entry(rest[0]).removeprefix("applications:")])
    elif cmd == "hide" and rest and rest[0] in HIDE:
        ok = hide(rest[0])
    elif cmd == "size" and rest and rest[0].isdigit():
        ok = size(rest[0])
    elif cmd == "desktop" and rest:
        ok = desktop(rest[0])
    elif cmd == "button" and (not rest or rest[0] in ("first", "last", "among")):
        ok = button(*rest[:1])
        if ok and not rest:
            print(ok)
    elif cmd == "key" and rest and rest[0] in ("drawer", "menu"):
        ok = key(rest[0], *rest[1:2])
        if len(rest) == 1 and ok is not None:
            print(ok or "none")
            ok = True
    elif cmd == "upgrade":
        done, v = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state")) / "sudosoc/ready", Path("/usr/share/sudosoc/version")
        v = v.read_text().strip() if v.exists() else "?"
        if "--once" in rest and done.exists() and done.read_text().strip() == v:
            return 0
        ok = upgrade()
        if ok and state():
            done.parent.mkdir(parents=True, exist_ok=True)
            done.write_text(v + "\n")
    elif cmd == "reset":
        ok = as_it_came()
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
