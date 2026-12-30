#!/usr/bin/env python3
"""
sudosoc-menu - the menu, and the security tools in it.

  sudosoc-menu                        how the menu is set
  sudosoc-menu set KEY=VALUE...       title=logo|user|text|none   text="My lab"
                                      effect=none|scan|glitch|type|decode|pulse
                                      again=yes|no   letters=small|normal|large
                                      view=grid|list  icon=32..80  counts=yes|no
                                      width=720..1500  height=480..1000
                                      start=pinned|all|sudosoc|<tab>
  sudosoc-menu tools [WORDS]          the tools of the SUDOSOC tab
  sudosoc-menu run PACKAGE            open a tool, or its page in Arsenal
  sudosoc-menu edit ID                name, icon and command of a program
  sudosoc-menu reset                  the menu as it came; pins stay

Tabs of your own are made in the menu itself: Change this menu, at its bottom.
"""
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

HERE = [Path("/usr/lib/sudosoc"), Path(__file__).resolve().parent]
sys.path[:0] = [str(p) for p in HERE if p.is_dir()]
import dock  # noqa: E402

LOCAL = Path("/var/lib/pacman/local")
FIRST = {"title": "logo", "text": "", "effect": "scan", "again": True, "letters": "normal", "view": "grid", "icon": 48, "counts": True,
         "width": 940, "height": 640, "start": "all"}
CAN = {"title": ("logo", "user", "text", "none"), "effect": ("none", "scan", "glitch", "type", "decode", "pulse"),
       "letters": ("small", "normal", "large"), "view": ("grid", "list")}
SPAN = {"icon": (32, 80), "width": (720, 1500), "height": (480, 1000)}
# What the drawer sorts programs into, by the words in their own entry. The
# first that fits wins, so the narrow ones stand before the wide ones.
KINDS = (("games", {"Game"}), ("internet", {"WebBrowser", "Network", "Email", "InstantMessaging", "Chat", "P2P", "RemoteAccess"}), ("dev", {"Development", "IDE", "Debugger"}),
         ("media", {"AudioVideo", "Audio", "Video", "Player", "Recorder"}), ("graphics", {"Graphics", "Photography", "Viewer"}),
         ("office", {"Office", "WordProcessor", "Spreadsheet", "Calendar", "Education", "Science"}), ("system", {"System", "Settings", "PackageManager", "Monitor"}))
SECURITY = re.compile(r"wireshark|burp|zap|ghidra|autopsy|maltego|metasploit|hashcat|nmap|cutter|iaito|ettercap|bettercap|keepass|veracrypt|clam|firewall|lynis|yara|sherlock|x64dbg|sudosoc-arsenal|sudosoc-inspect", re.I)


def toolbox():
    f = next(d / "toolbox.json" for d in HERE if (d / "toolbox.json").exists())
    return json.loads(f.read_text())


def installed():
    """{package: folder of its record}, straight from pacman's own files."""
    out = {}
    try:
        for d in LOCAL.iterdir():
            n = d.name.rsplit("-", 2)
            if len(n) == 3:
                out[n[0]] = d
    except OSError:
        pass
    return out


def record(d):
    """(description, groups) of an installed package."""
    try:
        t = (d / "desc").read_text(errors="replace")
    except OSError:
        return "", []
    def part(k):
        m = re.search(rf"^%{k}%\n(.*?)\n\n", t, re.M | re.S)
        return m[1].split("\n") if m else []
    return (part("DESC") or [""])[0], part("GROUPS")


def ways(pkg, d, bins):
    """How a package is started: (its entry in the menu, its command)."""
    try:
        files = (d / "files").read_text(errors="replace").split("\n")
    except OSError:
        return "", ""
    app = next((x.removeprefix("usr/share/applications/") for x in files if re.fullmatch(r"usr/share/applications/[^/]+\.desktop", x)), "")
    cmds = [x.rsplit("/", 1)[1] for x in files if re.fullmatch(r"usr/(?:local/)?s?bin/[^/]+", x)]
    if app and shutil.which("grep"):
        try:
            if re.search(r"^NoDisplay=true", Path("/usr/share/applications", app).read_text(errors="replace"), re.M):
                app = ""
        except OSError:
            app = ""
    if not cmds:
        return app, ""
    short = re.sub(r"^(python|perl|ruby)\d?-|-(cli|git|bin|ng|qt)$", "", pkg)
    for want in (bins.get(pkg), pkg, short, short.replace("-", "_"), short.replace("-", "")):
        if want in cmds:
            return app, want
    near = [c for c in cmds if c.lower().startswith(short[:4].lower())]
    return app, min(near or cmds, key=len)


def tools():
    """{"tabs": the tree, "tools": {package: [about, here, entry, command]}}.
    What is installed from BlackArch and not in our list joins the tab its
    group belongs to, so nothing on the machine is left out."""
    b, have = toolbox(), installed()
    out = {k: [v, 0, "", ""] for k, v in b["tools"].items()}
    extra = {}
    for n, d in have.items():
        if n in out:
            out[n] = [out[n][0], 1, *ways(n, d, b["bins"])]
        else:
            about, groups = record(d)
            to = next((b["groups"][g[10:]] for g in groups if g.startswith("blackarch-") and g[10:] in b["groups"]), None)
            if to:
                out[n] = [about[:110], 1, *ways(n, d, {})]
                extra.setdefault(to, []).append(n)
    for t in b["tabs"]:
        for s in t["tabs"]:
            s["tools"] += sorted(extra.get(s["id"], []))
    return {"tabs": b["tabs"], "tools": out}


def kinds():
    """{entry: the drawer's section}, for every program in the menu."""
    import configparser
    out = {}
    for d in [dock.APPS] + [Path(x) / "applications" for x in (os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":")]:
        for f in sorted(d.rglob("*.desktop")) if d.is_dir() else ():
            i = str(f.relative_to(d)).replace("/", "-")
            if i in out:
                continue
            c = configparser.RawConfigParser(strict=False, interpolation=None)
            try:
                c.read(f, encoding="utf-8")
                e = c["Desktop Entry"]
            except (configparser.Error, KeyError, UnicodeDecodeError, OSError):
                continue
            words, run = set(e.get("Categories", "").split(";")), e.get("Exec", "")
            low = (i + " " + run).lower()
            out[i] = ("android" if "waydroid" in low else "windows" if re.search(r"\bwine\b|sudosoc-run-exe|\.exe\b", low) or i.startswith("wine-")
                      else "security" if SECURITY.search(i) or words & {"Security", "X-BlackArch"}
                      else next((k for k, w in KINDS if words & w), "tools"))
    return out


# ------------------------------------------------------------- the widget

FIND = """var M=[];for(var i=0;i<P.length;++i){var m=P[i].widgets("com.sudosoc.launcher");for(var j=0;j<m.length;++j){m[j].currentConfigGroup=["General"];M.push(m[j])}}
"""


def shell(script):
    return dock.shell(FIND + script)


def plain(v, like):
    if isinstance(like, bool):
        return str(v).lower() == "true"
    if isinstance(like, int):
        return int(float(v))
    return str(v)


def state():
    """The keys of FIRST and "tabs", or None without a menu on the screen."""
    o = shell("if(M.length){var r={};" + "".join(f'r.{k}=String(M[0].readConfig("{k}",{json.dumps(v)}));' for k, v in {**FIRST, "tabs": ""}.items()) + "print(JSON.stringify(r))}")
    try:
        d = json.loads(o)
    except (TypeError, ValueError):
        return None
    return {**{k: plain(d[k], v) for k, v in FIRST.items()}, "tabs": d["tabs"]}


def change(**k):
    """On every screen that has the menu."""
    s = "".join(f'M[i].writeConfig("{x}",{json.dumps(v)});' for x, v in k.items())
    return shell(f'for(var i=0;i<M.length;++i){{{s}M[i].reloadConfig()}}if(M.length)print("ok")') == "ok"


# ------------------------------------------------------------ doing things

def start(entry):
    entry = entry.removesuffix(".desktop")
    cmd = ["kstart", "--application", entry] if shutil.which("kstart") else ["gtk-launch", entry]
    subprocess.Popen(cmd, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def run(pkg):
    d = installed().get(pkg)
    if not d:
        os.execvp("sudosoc-arsenal", ["sudosoc-arsenal", "pkg:" + pkg])
    app, cmd = ways(pkg, d, toolbox()["bins"])
    if app:
        start(app)
        return 0
    if not cmd:
        os.execvp("sudosoc-arsenal", ["sudosoc-arsenal", "pkg:" + pkg])
    # Its own short help, then a prompt in the same place.
    c = shlex.quote(cmd)
    text = (f"printf '\\033[1m%s\\033[0m  %s\\n\\n' {c} {shlex.quote(record(d)[0])}; "
            f"o=$(timeout 6 {c} --help 2>&1 </dev/null | head -60); [ -n \"$o\" ] || o=$(timeout 6 {c} -h 2>&1 </dev/null | head -60); printf '%s\\n\\n' \"$o\"; exec bash")
    term = shutil.which("sudosoc-terminal") or shutil.which("konsole") or "xterm"
    os.execvp(term, [term, "-e", "bash", "-c", text])


def strong():
    """Is there a second graphics card to send a program to?"""
    if not shutil.which("sudosoc-hardware"):
        return False
    return "two_cards=yes" in subprocess.run(["sudosoc-hardware", "status"], capture_output=True, text=True).stdout


def on_strong(i):
    """Start a program from the menu on the stronger graphics card, this once."""
    import entry_editor
    import open_with
    f, _ = entry_editor.find(i)
    if not f:
        print(f"There is no program called {i}.", file=sys.stderr)
        return 1
    cmd = [x for x in open_with.command(entry_editor.read(f).get("Exec", ""), [""]) if x]
    os.execvp("sudosoc-hardware", ["sudosoc-hardware", "strong", *cmd])


def main(a):
    cmd, rest = (a[0] if a else "list"), a[1:]
    if cmd in ("-h", "--help", "help"):
        print(__doc__.strip())
        return 0
    if cmd == "data":                       # for the widgets
        print(json.dumps({"kinds": kinds(), "strong": strong(), **tools()}, separators=(",", ":")))
        return 0
    if cmd == "tools":
        t, words = tools(), " ".join(rest).lower()
        for d in t["tabs"]:
            for s in d["tabs"]:
                l = [n for n in s["tools"] if words in f"{d['name']} {s['name']} {n} {t['tools'][n][0]}".lower()]
                if l:
                    print(f"\n{d['name']} / {s['name']}")
                    for n in l:
                        print(f"  {'*' if t['tools'][n][1] else ' '} {n:24}{t['tools'][n][0][:80]}")
        print("\n* installed.  Open or get one:  sudosoc menu run <name>")
        return 0
    if cmd == "strong" and rest:
        return on_strong(rest[0])
    if cmd == "run" and rest:
        return run(rest[0])
    if cmd == "edit" and rest:
        import entry_editor
        return entry_editor.main(rest)
    s = state()
    if s is None:
        print("There is no menu, or the desktop is not running.", file=sys.stderr)
        return 1
    if cmd == "list":
        for k in FIRST:
            print(f"  {k:9} {s[k] if not isinstance(s[k], bool) else 'yes' if s[k] else 'no'}")
        return 0
    new, bad = {}, []
    if cmd == "reset":
        new = dict(FIRST, tabs="", hidden=[], rail=[])
    elif cmd == "set" and rest:
        for x in rest:
            k, _, v = x.partition("=")
            if k in CAN and v in CAN[k] or k == "text" or k == "start" and v:
                new[k] = v
            elif k in SPAN and v.isdigit():
                new[k] = max(SPAN[k][0], min(SPAN[k][1], int(v)))
            elif isinstance(FIRST.get(k), bool) and v in ("yes", "no"):
                new[k] = v == "yes"
            else:
                bad.append(x)
    else:
        bad = [cmd]
    if bad:
        print(f"Not known: {', '.join(bad)}\n\n{__doc__.strip()}", file=sys.stderr)
        return 2
    if not change(**new):
        print("The desktop did not take it.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
