"""KDE's settings files, read and written without starting a program for each.

They are plain: groups in brackets, one inside another as [A][B], and key=value.
What is written here is what kwriteconfig6 would write.
"""
import os
import re
import shutil
import subprocess
from pathlib import Path

CONFIG = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
EVERY = Path("/etc/xdg")                        # what holds for everybody, under what a person chose


def _find(f, group, key):
    here = group == ""
    try:
        for line in f.read_text(errors="replace").splitlines():
            if line.startswith("["):
                here = re.sub(r"\[\$\w+\]$", "", line.strip()) == group
            elif here:
                k, eq, v = line.partition("=")
                if eq and re.sub(r"\[\$\w+\]$", "", k.strip()) == key:
                    return v.strip()
    except OSError:
        pass
    return None


def get(file, *path, default=""):
    """get("powerdevilrc", "AC", "Display", "DimDisplayWhenIdle", default="true")"""
    *groups, key = path
    g = "".join(f"[{x}]" for x in groups)
    for d in (CONFIG, EVERY):
        v = _find(d / file, g, key)
        if v is not None:
            return v
    return default


def bus(*a):
    """One word on the session's bus; True when somebody heard it."""
    try:
        return subprocess.run(["busctl", "--user", *map(str, a)], capture_output=True, timeout=5).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def yes(v):
    return str(v).strip().lower() in ("true", "1", "yes", "on")


def put(rows):
    """Rows of (file, group..., key, value), all at once. Every kwriteconfig6 is a program that starts and ends, and
    sixty of them are two seconds in which nothing seems to happen."""
    files = {}
    for file, *groups, key, value in rows:
        files.setdefault(file, {}).setdefault("".join(f"[{g}]" for g in groups), {})[key] = value
    for file, want in files.items():
        f = CONFIG / file
        out, group, left = [], "", {g: dict(k) for g, k in want.items()}

        def rest():                             # what this group did not have yet
            blank = []
            while out and not out[-1].strip():
                blank.append(out.pop())
            out.extend(f"{k}={v}" for k, v in left.pop(group, {}).items())
            out.extend(blank)
        for line in (f.read_text().splitlines() if f.exists() else []):
            if line.startswith("["):
                rest()
                group = line.strip()
            else:
                k = re.sub(r"\[\$\w+\]$", "", line.partition("=")[0].strip())
                if k in left.get(group, {}) and "=" in line:
                    line = f"{k}={left[group].pop(k)}"
            out.append(line)
        rest()
        for g, k in left.items():
            if k:
                out += ["", g] + [f"{a}={b}" for a, b in k.items()]
        new = "\n".join(out).strip("\n") + "\n"
        f.parent.mkdir(parents=True, exist_ok=True)
        tmp = f.with_name(f.name + ".sudosoc")
        tmp.write_text(new)
        if f.exists():
            shutil.copymode(f, tmp)
        tmp.replace(f.resolve())                # a link to somewhere else stays one
