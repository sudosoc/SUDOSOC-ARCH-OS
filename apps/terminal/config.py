"""What the user chose for the terminal, and the files that carry it out.

One JSON file holds every choice. From it come a Konsole colour scheme, the
profile each running terminal is given, and what prompt.sh reads, so a change
shows at once everywhere: in the open tabs, in Settings, in the shells.
"""
import hashlib
import json
import os
import random
import re
from pathlib import Path

from PyQt6.QtGui import QFontDatabase

import sudosoc_skin as skin
import terminal as identity
from core import load, rgbs

CONFIG = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "sudosoc/terminal.json"
SNIPPETS = CONFIG.with_name("snippets.txt")
KONSOLE = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "konsole"
JOURNAL = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "sudosoc/journal"
RUN = Path(os.environ.get("XDG_RUNTIME_DIR") or skin.STATE / "run") / "sudosoc-terminal"
SCHEMES = Path(__file__).resolve().parent / "schemes"
MODE = Path("/var/lib/sudosoc/mode")

CHIPS = {"scope": "Scope", "git": "Git branch", "folder": "Folder", "pulse": "Last commands", "result": "Result and time",
         "address": "Address", "kernel": "Kernel", "load": "Processor and memory", "clock": "Clock"}
DEFAULTS = {
    "scheme": "system", "accent": "", "font": "JetBrains Mono", "size": 11, "spacing": 2, "cursor": "block", "blink": False,
    "margin": 14, "opacity": 100, "blur": False, "scanlines": 0, "prompt": "slash", "greeting": True, "bar": True,
    "chips": ["scope", "git", "folder", "pulse", "result", "address", "clock"], "tabs": "always", "restore": False, "errors": False,
}
LIMITS = {"size": (7, 28), "spacing": (0, 12), "margin": (0, 48), "opacity": (30, 100), "scanlines": (0, 100)}
CHOICES = {"cursor": ("block", "bar", "underline"), "prompt": tuple(identity.PROMPTS), "tabs": ("always", "several")}


def clean(d):
    """Only what is known, and only values that make sense: the file may be edited by hand or come from someone else."""
    out = dict(DEFAULTS)
    for k, v in (d.items() if isinstance(d, dict) else ()):
        if k not in DEFAULTS or v is None:
            continue
        if k in LIMITS:
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                out[k] = max(LIMITS[k][0], min(LIMITS[k][1], v))
        elif k in CHOICES:
            out[k] = v if v in CHOICES[k] else out[k]
        elif k == "chips":
            out[k] = [c for c in CHIPS if isinstance(v, list) and c in v]
        elif k == "accent":
            out[k] = v.upper() if isinstance(v, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", v) else ""
        elif isinstance(v, type(DEFAULTS[k])):
            out[k] = re.sub(r"[;,=\n]", "", v) if isinstance(v, str) else v
    return out


def read():
    try:
        return clean(json.loads(CONFIG.read_text()))
    except (OSError, ValueError):
        return dict(DEFAULTS)


def write(s):
    s = clean(s)
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    tmp = CONFIG.with_suffix(".new")
    tmp.write_text(json.dumps(s, indent=2) + "\n")
    tmp.replace(CONFIG)
    # The two things the shell looks for, wherever it runs.
    skin.STATE.mkdir(parents=True, exist_ok=True)
    (skin.STATE / "prompt-style").write_text(s["prompt"] + "\n")
    off = skin.STATE / "no-greeting"
    off.unlink(missing_ok=True) if s["greeting"] else off.touch()
    share(s)
    return s


def own():
    """The schemes that are for the terminal alone."""
    out = {}
    for f in sorted(SCHEMES.glob("*.json")):
        try:
            t = load(f)
            out[t["id"]] = t
        except (OSError, ValueError, KeyError):
            continue
    return out


def palette(s):
    """The palette in force: the system's, or the one chosen here, with the accent chosen here."""
    all_ = {**skin.themes(), **own()}
    t = all_.get(s["scheme"]) or all_.get(skin.current()) or all_.get("sudosoc") or load()
    if not s["accent"]:
        return t
    c = {k: v for k, v in t["colors"].items() if k not in ("line", "hot")}
    c.update(accent=s["accent"], line=s["accent"])
    return dict(t, colors=dict(load()["colors"], **c))


def monospaced():
    fams = [f for f in QFontDatabase.families() if QFontDatabase.isFixedPitch(f) and not re.search(r"Emoji|SUDOSOC|Symbols|Mono (CJK|Devanagari)", f)]
    return sorted(set(fams), key=lambda f: (f != "JetBrains Mono", f.lower()))


def scheme(t, s):
    """Write the colour scheme and return its name. Konsole keeps what it has read, so every change is a new name."""
    return keep("colorscheme", identity.colorscheme(t, "SUDOSOC Terminal", s["opacity"] / 100, s["blur"]))


def konsole(t, s):
    """Write a Konsole profile with these choices and return its name. Like a
    colour scheme, each change is a new one."""
    size = f"{s['size']:g}"
    text = "".join(f"\n[{g}]\n" + "".join(f"{k}={v}\n" for k, v in rows.items()) for g, rows in {
        # Konsole's own marks for prompts and errors are drawn over the first
        # letter of each line, so of those only the shading is used.
        "General": {"Parent": "FALLBACK/", "TerminalMargin": int(s["margin"]), "SemanticHints": 0, "ErrorBars": 0, "AlternatingBars": 0, "AlternatingBackground": 0,
                    "ErrorBackground": 2 if s["errors"] else 0},
        "Appearance": {"ColorScheme": scheme(t, s), "Font": f"{s['font']},{size},-1,5,400,0,0,0,0,0,0,0,0,0,0,1", "LineSpacing": int(s["spacing"])},
        "Cursor Options": {"CursorShape": {"block": 0, "bar": 1, "underline": 2}[s["cursor"]], "UseCustomCursorColor": "true", "CustomCursorColor": rgbs(t["colors"]["line"])},
        "Scrolling": {"HistoryMode": 2, "ScrollBarPosition": 1, "HighlightScrolledLines": "false", "SearchLineColor": rgbs(t["colors"]["deep"]), "MarkerColor": rgbs(t["colors"]["line"])},
        "Terminal Features": {"BlinkingCursorEnabled": str(bool(s["blink"])).lower()},
        "Interaction Options": {"MouseWheelZoomEnabled": "false"}}.items())
    return keep("profile", text, lambda name: text.replace("[General]\n", f"[General]\nName={name}\n", 1))


def keep(kind, text, final=None):
    name = "sudosoc-term-" + hashlib.sha1(text.encode()).hexdigest()[:10]
    f = KONSOLE / f"{name}.{kind}"
    if not f.exists():
        KONSOLE.mkdir(parents=True, exist_ok=True)
        f.write_text(final(name) if final else text)
        for old in sorted(KONSOLE.glob(f"sudosoc-term-*.{kind}"), key=lambda p: p.stat().st_mtime)[:-12]:
            old.unlink(missing_ok=True)
    return name


def tell_shells(t):
    """The colours for prompts inside our own windows, which may differ from the system's."""
    RUN.mkdir(parents=True, exist_ok=True)
    RUN.chmod(0o700)
    (RUN / "prompt").write_text(identity.prompt(t))


def share(s):
    """The same look for the terminals inside other programs: the panel in
    Dolphin, the one in Kate. They use Konsole's default profile."""
    t = palette(s)
    text = (KONSOLE / f"{konsole(t, s)}.profile").read_text()
    (KONSOLE / "SUDOSOC.profile").write_text(re.sub(r"^Name=.*$", "Name=SUDOSOC", text, count=1, flags=re.M))
    (skin.STATE / "prompt").write_text(identity.prompt(t))


def surprise(s):
    """A new combination, from things that go together."""
    ids = [k for k in {**skin.themes(), **own()}]
    return dict(s, scheme=random.choice(ids), accent="", prompt=random.choice([p for p in CHOICES["prompt"] if p != "classic"]),
                cursor=random.choice(CHOICES["cursor"]), margin=random.choice((10, 14, 18, 24)), spacing=random.choice((1, 2, 3, 4)))


def snippets():
    """[(name, command)] from a plain file of "name = command" lines."""
    if not SNIPPETS.exists():
        SNIPPETS.parent.mkdir(parents=True, exist_ok=True)
        SNIPPETS.write_text("""# Commands to keep at hand: Ctrl+Shift+P in the terminal, then type a name.
# One to a line, "name = command". It is typed for you and waits for Enter.
Open ports here = ss -tulpn
My addresses = ip -br a
Quick scan = nmap -sV -sC -oN scan.txt TARGET
Serve this folder = python3 -m http.server 8000
Catch a shell = nc -lvnp 4444
Biggest folders here = du -h --max-depth=1 | sort -h
Follow the system log = journalctl -f
""")
    out = []
    for row in SNIPPETS.read_text(errors="replace").splitlines():
        name, eq, cmd = row.partition("=")
        if eq and name.strip() and cmd.strip() and not row.lstrip().startswith("#"):
            out.append((name.strip(), cmd.strip()))
    return out
