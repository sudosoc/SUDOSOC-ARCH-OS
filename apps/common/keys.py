#!/usr/bin/env python3
"""
sudosoc-keys - every shortcut of the desktop, on one board.

  sudosoc-keys                    open the board  (Meta+/)
  sudosoc-keys list [WORDS]       the same as text
  sudosoc-keys set WHAT KEYS      other keys for it, for example
                                  sudosoc-keys set "Lock Session" Meta+L
  sudosoc-keys set WHAT none      no keys       sudosoc-keys set WHAT default

They are read from KDE itself each time, so what the board shows is what works.
"""
import json
import subprocess
import sys
from pathlib import Path

sys.path[:0] = [str(p) for p in (Path("/usr/lib/sudosoc"), Path(__file__).resolve().parent) if p.is_dir()]
from PyQt6.QtGui import QKeySequence  # noqa: E402

BUS = ["busctl", "--user", "--json=short", "call", "org.kde.kglobalaccel", "/kglobalaccel", "org.kde.KGlobalAccel"]
# The pages of the board, in order: name, and the programs of KDE that go there.
PAGES = (("Windows", "kwin"), ("SUDOSOC", "sudosoc"), ("Desktop", "plasmashell ksmserver org_kde_powerdevil org.kde.krunner.desktop org.kde.kscreen.desktop org.kde.touchpadshortcuts.desktop org.kde.plasma.emojier.desktop"),
         ("Keyboard and sound", "KDE Keyboard Layout Switcher kmix mediacontrol kaccess org.kde.screenreader.desktop"), ("Programs", ""))
# Names of KDE that say too little.
BETTER = {"_launch": "Open"}


def ask(method, sig="", *args):
    try:
        r = subprocess.run([*BUS, method, *([sig] if sig else []), *map(str, args)], capture_output=True, text=True, timeout=8)
        return (json.loads(r.stdout or '{"data":[true]}').get("data") or [True])[0] if r.returncode == 0 else None
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None


def spell(keys):
    """KDE's numbers as words: [[16777250, 0, 0, 0]] or [16777250] -> ["Meta"]"""
    out = []
    for k in keys:
        n = [x for x in (k if isinstance(k, list) else [k]) if x]
        while n and isinstance(n[0], list):
            n = [x for x in n[0] if x]
        if n:
            out.append(QKeySequence(*n[:4]).toString().replace("Escape", "Esc"))
    return out


def page(comp):
    if comp.startswith("sudosoc"):
        return "SUDOSOC"
    return next((n for n, c in PAGES if comp in c.split() or comp == "KDE Keyboard Layout Switcher" and "Layout" in c), "Programs")


def every():
    """[{id, comp, of, name, keys, first, page}] for all that has a name."""
    out = []
    for path in ask("allComponents") or []:
        try:
            r = subprocess.run(["busctl", "--user", "--json=short", "call", "org.kde.kglobalaccel", path, "org.kde.kglobalaccel.Component", "allShortcutInfos"], capture_output=True, text=True, timeout=8)
            rows = json.loads(r.stdout)["data"][0]
        except (OSError, ValueError, KeyError, subprocess.TimeoutExpired):
            continue
        for uid, name, comp, of, _, _, now, first in rows:
            if name and not (comp == "kwin" and uid.startswith("sudosoc-none")):
                out.append({"id": uid, "comp": comp, "of": of, "name": of if uid == "_launch" else name, "keys": spell(now), "first": spell(first), "page": page(comp), "raw": name})
    return sorted(out, key=lambda s: (s["page"], s["of"].lower(), s["name"].lower()))


def number(text):
    s = QKeySequence.fromString(text.replace("Esc", "Escape") if "Escape" not in text else text)
    return s[0].toCombined() if s.count() == 1 else 0


def taken(text, but=None):
    """Who has these keys already, if not the one they are for."""
    n = number(text)
    return next((s for s in every() if any(number(k) == n for k in s["keys"]) and s["id"] != (but or {}).get("id")), None) if n else None


def give(s, keys):
    """keys: a list of names. They are kept by KDE like any other change."""
    nums = [n for n in map(number, keys) if n]
    args = ["asa(ai)", 4, s["comp"], s["id"], s["of"], s["raw"], len(nums)]
    for n in nums:
        args += [4, n, 0, 0, 0]
    if ask("setForeignShortcutKeys", *args) is None:
        return False
    now = next((x for x in every() if (x["id"], x["comp"]) == (s["id"], s["comp"])), None)
    return bool(now) and sorted(map(number, now["keys"])) == sorted(nums)


def find(comp, uid):
    return next((s for s in every() if (s["comp"], s["id"]) == (comp, uid)), None)


def main(a):
    if a and a[0] in ("-h", "--help", "help"):
        print(__doc__.strip())
        return 0
    if not a or a[0] == "board":
        import board
        return board.main()
    l = every()
    if not l:
        print("The desktop did not answer.", file=sys.stderr)
        return 1
    if a[0] == "list":
        want, last = " ".join(a[1:]).lower(), ""
        for s in l:
            if s["keys"] and want in f"{s['name']} {s['of']} {' '.join(s['keys'])}".lower():
                if s["page"] != last:
                    last = s["page"]
                    print(f"\n{last}")
                print(f"  {', '.join(s['keys']):28}{s['name']}")
        return 0
    if a[0] == "set" and len(a) == 3:
        s = next((s for s in l if a[1].lower() in (s["name"].lower(), s["id"].lower())), None)
        if not s:
            print(f"Nothing is called that: {a[1]}", file=sys.stderr)
            return 1
        keys = s["first"] if a[2] == "default" else [] if a[2] == "none" else [a[2]]
        if keys and not all(map(number, keys)):
            print(f"Those are not keys: {a[2]}", file=sys.stderr)
            return 2
        w = taken(keys[0], s) if keys and a[2] != "default" else None
        if w:
            print(f"{keys[0]} belongs to: {w['name']}. Give that one other keys first.", file=sys.stderr)
            return 1
        ok = give(s, keys)
        print(f"{s['name']}: {', '.join(keys) or 'no keys'}" if ok else "KDE did not take it.")
        return 0 if ok else 1
    print(__doc__.strip(), file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
