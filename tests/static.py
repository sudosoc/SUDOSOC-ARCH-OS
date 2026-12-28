"""Things that can be read off the files: syntax, palettes, names, links."""
import ast
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "branding/identity"))
import art  # noqa: E402
import gen_icons  # noqa: E402
from PIL import Image  # noqa: E402

wrong = []
py = [p for p in ROOT.rglob("*.py") if ".git" not in p.parts] + [ROOT / "bin/sudosoc-theme", ROOT / "bin/sudosoc-update"]
for p in py:
    try:
        ast.parse(p.read_text(), str(p))
    except SyntaxError as e:
        wrong.append(f"{p.relative_to(ROOT)}: {e}")

# palettes
walls = {p.stem for p in (ROOT / "branding/wallpapers").glob("*.jpg")}
for p in sorted((ROOT / "themes").glob("*.json")):
    t = json.loads(p.read_text())
    if t["id"] != p.stem:
        wrong.append(f"{p.name}: its id is {t['id']}")
    for k, v in t["colors"].items():
        if not re.fullmatch(r"#[0-9A-Fa-f]{6}", v):
            wrong.append(f"{p.name}: {k} is {v}")
    if t.get("wallpaper", "blood-moon") not in walls:
        wrong.append(f"{p.name}: no wallpaper called {t['wallpaper']}")

for p in (ROOT / "branding/wallpapers").glob("*.jpg"):
    w, h = Image.open(p).size
    if w < 2560 or abs(w / h - 16 / 9) > .01:
        wrong.append(f"{p.name} is {w}x{h}")
listed = re.search(r"SETS = (\(.*?\n.*?\)\))\n", (ROOT / "apps/settings/pages/look.py").read_text(), re.S)
shown = {k for _, ks in ast.literal_eval(listed[1]) for k in ks.split()}
if shown != walls:
    wrong.append(f"Wallpapers page and folder differ: {sorted(shown ^ walls)}")

# an icon asked for by name in our own code has to be one we draw
ours = {n for tab in (art.APPS, art.PREFS, art.THINGS) for _, n in art.names(tab)} | set(gen_icons.NAMES) | {f"preferences-system-windows-effect-{e}" for e in art.EFFECTS.split()} | {"sudosoc-app", "sudosoc", "user-trash", "wine"}
ours |= {n for tab in (gen_icons.FOLDERS, gen_icons.PLAIN) for ns in tab.values() for n in ns.split()}
ours |= {n for *_, ns in gen_icons.FILES for n in ns.split()}
ASK = (r'(?:Tile|Status|picture|fromTheme)\(\s*"([a-z][\w.-]+)"', r'icon\s*[:=]\s*"([a-z][\w.-]+)"', r', "((?:preferences|network|audio|input|printer|computer|system|drive|utilities|dialog)-[\w-]+)"\)', r"^Icon=([\w.-]+)$")
for p in [*(ROOT / "apps").rglob("*.py"), ROOT / "branding/shell/launcher/main.qml", *(ROOT / "installer").rglob("*.sh")]:
    for r in ASK:
        for n in re.findall(r, p.read_text(), re.M):
            if n not in ours:
                wrong.append(f"{p.relative_to(ROOT)}: no icon called {n}")

# right-click entries: every action listed is defined, and has an icon of ours
for p in (ROOT / "branding/menus").glob("*.desktop"):
    t = p.read_text()
    for a in re.search(r"^Actions=(.*)$", t, re.M)[1].strip(";").split(";"):
        if f"[Desktop Action {a}]" not in t:
            wrong.append(f"{p.name}: action {a} is not defined")
    wrong += [f"{p.name}: no icon called {n}" for n in re.findall(r"^Icon=(.+)$", t, re.M) if n not in ours]
for p in (ROOT / "branding/menus/templates").glob("*.desktop"):
    if not (p.parent / "files" / Path(re.search(r"^URL=(.*)$", p.read_text(), re.M)[1]).name).exists():
        wrong.append(f"{p.name}: its file is missing")

# every repository path the installer uses, and every link in the documents
for p in [ROOT / "install.sh", *(ROOT / "installer").rglob("*.sh")]:
    for f in re.findall(r"\$SUDOSOC_ROOT/([\w./-]+)", p.read_text()):
        if not (ROOT / f).exists():
            wrong.append(f"{p.name}: {f} does not exist")
for p in [ROOT / "README.md", *(ROOT / "docs").glob("*.md")]:
    for f in re.findall(r"\]\((?!https?:|#)([^)#]+)", p.read_text()):
        if not (p.parent / f).exists():
            wrong.append(f"{p.name}: broken link {f}")

print("\n".join(wrong) or f"{len(py)} Python files, {len(ours)} icon names, {len(walls)} wallpapers")
sys.exit(bool(wrong))
