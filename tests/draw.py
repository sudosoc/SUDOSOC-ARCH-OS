"""Run every generator for every theme and parse what comes out."""
import subprocess
import sys
import xml.dom.minidom as dom
from pathlib import Path

ROOT, out = Path(__file__).resolve().parent.parent, Path(sys.argv[1])
gen = ROOT / "branding/identity"
n = 0
themes = sorted((ROOT / "themes").glob("*.json"))
for t in themes:
    d = out / t.stem
    d.mkdir()
    for args in (("gen_plasma.py", t, d), ("gen_kvantum.py", t, d / "Kvantum"), ("gen_icons.py", t, d), ("gen_shell.py", t, ROOT / "branding/shell", d)):
        r = subprocess.run([sys.executable, str(gen / args[0]), *map(str, args[1:])], capture_output=True, text=True)
        if r.returncode:
            sys.exit(f"{t.stem}: {args[0]}\n{r.stderr}")
    seen = set()
    for f in d.rglob("*.svg"):
        s = f.read_text()
        n += 1
        if s not in seen:
            seen.add(s)
            dom.parseString(s)
print(f"{len(themes)} themes, {n} drawings")
