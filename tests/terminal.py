"""The terminal: what it makes of its settings, the prompt in a real shell in
every shape, the scope, and the bars at every width. The engine itself needs
Konsole and is tried by session.sh on an installed system."""
import json
import os
import pty
import re
import select
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT, out = Path(__file__).resolve().parent.parent, Path(sys.argv[1]) / "terminal"
for k, d in (("XDG_STATE_HOME", "state"), ("XDG_CONFIG_HOME", "config"), ("XDG_DATA_HOME", "data"), ("XDG_RUNTIME_DIR", "run")):
    (out / d).mkdir(parents=True, exist_ok=True)
    os.environ[k] = str(out / d)
sys.argv = ["test"]
sys.path[:0] = [str(ROOT / d) for d in ("apps/terminal", "apps/common")]
import sudosoc_terminal as app  # noqa: E402
import config  # noqa: E402
from chrome import Status, Tabs  # noqa: E402
from panel import Panel  # noqa: E402

failed = []


def fell(t, e, tb):
    failed.append(f"{t.__name__}: {e} (line {tb.tb_lineno} of {tb.tb_frame.f_code.co_filename})")
    print(failed[-1], flush=True)


sys.excepthook = fell


def same(what, got, want):
    if got != want:
        failed.append(f"{what}: {got!r}, not {want!r}")


q = app.QApplication([])
app.skin.dress(q)

# ---- settings, right and wrong
D = config.DEFAULTS
same("Rubbish", config.clean({"size": "big", "prompt": "x", "chips": "clock", "font": "A;B=C\n", "nonsense": 1, "accent": "red", "opacity": -5, "blur": 1}), dict(D, chips=[], font="ABC", opacity=30))
same("Not even a list", config.clean([1]), D)
s = config.write(dict(D, prompt="angled", greeting=False, accent="#12ab34", chips=["clock", "git", "gone"]))
same("Written and read", config.read(), s)
same("What it kept", (s["accent"], s["chips"], (out / "state/sudosoc/prompt-style").read_text(), (out / "state/sudosoc/no-greeting").exists()), ("#12AB34", ["git", "clock"], "angled\n", True))
for k in [*config.own(), *config.skin.themes()]:
    t = config.palette(dict(D, scheme=k))
    name = config.konsole(t, dict(D, scheme=k))
    text = (config.KONSOLE / f"{name}.profile").read_text()
    if f"Name={name}\n" not in text or not (config.KONSOLE / (re.search(r"ColorScheme=(.+)", text)[1] + ".colorscheme")).exists():
        failed.append(f"{k}: its profile is not whole")
    config.tell_shells(t)
    if len(re.findall(r"^\d+;\d+;\d+$", (config.RUN / "prompt").read_text(), re.M)) != 11:
        failed.append(f"{k}: the prompt has not all its colours")
if len(list(config.KONSOLE.glob("*.profile"))) > 13:
    failed.append("Old profiles are not cleared away")
same("Command line", [app.request(a.split("|")) | {"folder": 0} for a in ("-e|ls|-la", "--hold|-e|ls", "-e|ls -la /", "--drop")],
     [{"folder": 0, "args": ["ls", "-la"]}, {"folder": 0, "args": ["bash", "-c", "ls; echo; read -rp 'Press Enter to close. '"]}, {"folder": 0, "args": ["bash", "-c", "ls -la /"]}, {"folder": 0, "drop": True}])
sys.stderr, keep = open(os.devnull, "w"), sys.stderr
same("set", [app.settings(["set", x]) for x in ("prompt=minimal", "size=13", "blink=yes", "chips=git,clock", "prompt=round", "size=900", "colour=red")], [0, 0, 0, 0, 2, 2, 2])
sys.stderr = keep
same("What set did", {k: config.read()[k] for k in ("prompt", "size", "blink", "chips")}, {"prompt": "minimal", "size": 13, "blink": True, "chips": ["git", "clock"]})
if not all(c for _, c in config.snippets()) or len(config.snippets()) < 5:
    failed.append("The saved commands do not read back")

# ---- the bars and the panel, wide and narrow
c = config.palette(D)["colors"]
tabs, bar = Tabs(), Status()
tabs.colours(c), bar.colours(c)
tabs.show_tabs([{"text": f"tab {i}", "state": x, "tip": ""} for i, x in enumerate(("", "run", "bad", "new") * 4)], 9)
facts = {"scope": ["10.10.14.0/24", "example.com"], "branch": "main", "dirty": True, "folder": "~/a/very/long/way/to/a/folder", "code": 127, "took": 3.2, "address": "10.8.0.2", "vpn": "tun0", "kernel": "6.18.4", "load": "cpu 3%  mem 2.1G"}
for mode, going, more in (("locked", "", {}), ("lab", "", {"since": int(time.time() * 1e6) - 9_000_000, "program": "nmap"}), ("locked", "lab", {}), ("", "", {"code": None})):
    bar.set(chips=list(config.CHIPS), mode=mode, going=going, until=time.time() + 5000, facts={**facts, **more}, past=[(i % 3, i * 2.0, "x") for i in range(14)], recording=bool(more))
    for w in (1900, 900, 420):
        for b in (tabs, bar):
            b.resize(w, b.height())
            b.grab()
        ends = sorted((s[0].left(), s[0].right()) for s in bar.spots)
        if w > 420 and any(a[1] > b[0] + 1 for a, b in zip(ends, ends[1:])):
            failed.append(f"The status bar's pieces lie on each other at {w}")
bar.set(going="")
p = Panel()
seen = []
p.changed.connect(seen.append)
p.grab()
p.put(size=14, prompt="blocks")
p.take(config.surprise(p.s))
same("The panel says what changed", len(seen), 2)

# ---- the prompt, in a real shell
if shutil.which("bash"):
    env = {**os.environ, "HOME": str(out), "TERM": "xterm-256color", "LANG": "C.UTF-8", "SUDOSOC_TERMINAL": "1", "SUDOSOC_GREETING": "0"}
    env.pop("PROMPT_COMMAND", None)
    rc = out / "rc"
    rc.write_text(f". {ROOT}/branding/terminal/prompt.sh\n. {ROOT}/branding/terminal/shell.sh\n")
    (out / "state/sudosoc/journal").touch()

    def talk(style, say):
        (out / "state/sudosoc/prompt-style").write_text(style + "\n")
        pid, fd = pty.fork()
        if not pid:
            os.chdir(out)
            os.execvpe("bash", ["bash", "--noprofile", "--rcfile", str(rc), "-i"], env)
        got = b""

        def hear(t):
            nonlocal got
            end = time.time() + t
            while time.time() < end:
                if select.select([fd], [], [], .1)[0]:
                    try:
                        got += os.read(fd, 65536)
                    except OSError:
                        return
        hear(1.2)
        for x in say:
            os.write(fd, x.encode() + b"\n")
            hear(.7)
        note = (config.RUN / str(pid)).read_text().split("\n") if (config.RUN / str(pid)).exists() else []
        os.write(fd, b"exit 0\n")
        hear(.4)
        os.close(fd)
        os.waitpid(pid, 0)
        return re.sub(r"\x1b\][^\a]*\a|\x1b\[[0-9;?]*[A-Za-z]", "", got.decode(errors="replace")), note
    for style in config.CHOICES["prompt"]:
        text, note = talk(style, ["echo one", "(exit 3)"])
        if "failed 3" not in text or "syntax error" in text or "bad substitution" in text:
            failed.append(f"The {style} prompt: {text[-300:]!r}")
        same(f"{style}: what the status bar hears", (note[0], note[1], note[2], note[6]) if len(note) > 6 else note, ("idle", "2", "3", "(exit 3)"))
    log = next((out / "data/sudosoc/journal").glob("*.tsv"))
    if "\techo one\n" not in log.read_text() or log.stat().st_mode & 0o077:
        failed.append("The journal has not the command, or others can read it")

# ---- the scope
def scope(*a):
    return subprocess.run([sys.executable, str(ROOT / "bin/sudosoc-scope"), *a], capture_output=True, text=True).returncode


scope("set", "10.10.14.0/24", "example.com")
for line, want in (("nmap 10.10.14.7", 0), ("nmap 10.10.14.1-50", 0), ("nmap 10.10.14-15.1", 1), ("nmap -sV -oN out.txt 8.8.8.8", 1), ("ffuf -u https://a.example.com/FUZZ -w list.txt", 0),
                   ("sqlmap -u http://other.invalid/?id=1", 1), ("nmap -oX 1.xml -p 1-1000 10.10.14.3", 0), ("smbclient //10.0.0.4/x", 1), ("nc 10.10.14.2 4444", 0), ("nmap 127.0.0.1", 0),
                   ("nmap 10.10.14.0/16", 1), ("nmap --version", 0), ("sqlmap --url=http://1.2.3.4/", 1), ("sudo pacman -S x", 0), ("nmap notexample.com.invalid", 1), ("hydra -l admin -P words.txt 10.10.14.9 ssh", 0)):
    same(f"scope: {line}", scope("check", *line.split()), want)
same("A scope that is none", scope("set", "foo"), 2)
scope("off")
same("Without a scope", scope("check", "nmap", "8.8.8.8"), 0)

print("\n".join(failed) or f"{len(config.own())} colour schemes of its own, {len(config.CHOICES['prompt'])} prompts in a real shell, scope and bars", flush=True)
sys.stdout.flush()
os._exit(bool(failed))
