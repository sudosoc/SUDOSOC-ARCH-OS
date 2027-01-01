"""The lock screen: what Settings writes is what comes back, and every design
has a card that exists."""
import importlib.machinery
import importlib.util
import json
import os
import sys
from pathlib import Path

ROOT, out = Path(__file__).resolve().parent.parent, Path(sys.argv[1])
os.environ["XDG_CONFIG_HOME"] = str(out / "lock-config")
loader = importlib.machinery.SourceFileLoader("sudosoc_lock", str(ROOT / "bin/sudosoc-lock"))
L = importlib.util.module_from_spec(importlib.util.spec_from_loader("sudosoc_lock", loader))
loader.exec_module(L)
door = ROOT / "branding/shell/door"
bad = []


def same(what, got, want):
    if got != want:
        bad.append(f"{what}: {got!r} and not {want!r}")


D = {"board": "auto", "pad": "auto", "echo": "fog", "beads": "drop"}
same("Without a file", (L.current(), L.typing()), (L.clean(L.ready()[0]["look"]), D))
L.put(L.ready()[1]["look"], echo="key", pad="numbers")
L.put(L.ready()[2]["look"])
same("Another design leaves the keyboard alone", L.typing(), dict(D, echo="key", pad="numbers"))
same("The design", L.current(), L.clean(L.ready()[2]["look"]))
L.put(L.current(), echo="nonsense")
same("Rubbish", L.typing()["echo"], "fog")
same("An old card", L.clean({"card": "blade"})["card"], "glass")
same("A card that never was", L.clean({"card": "../x"})["card"], "glass")
L.LOOK.write_text(L.qml({"card": "blade", "dim": 12, "pieces": []}))
same("A look from before", L.current(), L.clean(L.ready()[0]["look"]))
for l in L.ready():
    same(f"{l['id']} is written as it is kept", {k: l["look"].get(k) for k in ("card", "dim", "frost")}, {k: L.clean(l["look"])[k] for k in ("card", "dim", "frost")})
scene = (door / "Scene.qml").read_text()
for c in L.CARDS:
    if not (door / f"Card{c.capitalize()}.qml").exists() or f'{c}: "{c.capitalize()}"' not in scene:
        bad.append(f"The card {c} has no file, or the scene does not know it")
for s in [*door.glob("glass/*.frag"), *door.glob("glass/*.vert")]:
    if not s.with_name(s.name + ".qsb").exists():
        bad.append(f"{s.name} was not built: glass/build.sh")
if bad:
    sys.exit("\n".join(bad))
print(f"{len(L.ready())} designs, {len(L.CARDS)} cards")
