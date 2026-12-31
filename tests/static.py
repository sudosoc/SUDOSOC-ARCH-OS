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
py = [p for p in ROOT.rglob("*.py") if ".git" not in p.parts] + [ROOT / "bin/sudosoc-theme", ROOT / "bin/sudosoc-update"] + [ROOT / "bin" / f"sudosoc-{x}" for x in ("everyday", "filetypes", "vpn", "lan", "fix", "clean", "bring", "search", "hands", "control", "lock")]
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

# an icon asked for by name in our own code has to be one we draw: a line glyph
# on a button or a page of the monitor, a picture of the theme anywhere else
glyphs = set(re.findall(r'^    "([\w-]+)":', (ROOT / "branding/shell/common/glyphs.js").read_text(), re.M))
ours = {n for tab in (art.APPS, art.PREFS, art.THINGS) for _, n in art.names(tab)} | set(gen_icons.NAMES) | {f"preferences-system-windows-effect-{e}" for e in art.EFFECTS.split()} | {"sudosoc-app", "sudosoc", "user-trash", "wine"}
ours |= {n for tab in (gen_icons.FOLDERS, gen_icons.PLAIN) for ns in tab.values() for n in ns.split()}
ours |= {n for *_, ns in gen_icons.FILES for n in ns.split()} | {f"sudosoc-glyph-{g}" for g in glyphs} | {"sudosoc-drawer"}
ASK = (r'(?:Tile|Status|picture|fromTheme)\(\s*"([a-z][\w.-]+)"', r'icon\s*[:=]\s*"([a-z][\w.-]+)"', r', "((?:preferences|network|audio|input|printer|computer|system|drive|utilities|dialog)-[\w-]+)"\)', r"^Icon=([\w.-]+)$")
for p in [*(ROOT / "apps").rglob("*.py"), ROOT / "branding/shell/launcher/main.qml", *(ROOT / "installer").rglob("*.sh")]:
    for r in ASK:
        for n in re.findall(r, p.read_text(), re.M):
            if n not in ours and not (n in glyphs and r.startswith("icon")):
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

# the SUDOSOC tab: every tool named has its line, every picture is drawn
box = json.loads((ROOT / "apps/common/toolbox.json").read_text())
leaves = [s for t in box["tabs"] for s in t["tabs"]]
wrong += [f"toolbox: {s['id']} names {n}, which has no line" for s in leaves for n in s["tools"] if n not in box["tools"]]
wrong += [f"toolbox: no glyph called {x['icon']}" for x in box["tabs"] + leaves if x["icon"] not in glyphs]
wrong += [f"toolbox: {g} goes to {to}, which is not a tab" for g, to in box["groups"].items() if to not in {s["id"] for s in leaves}]
for p in [*(ROOT / "branding/shell").rglob("*.qml"), *(ROOT / "branding/shell").rglob("*.js"), *(ROOT / "apps").rglob("*.py")]:
    t = p.read_text()
    for n in re.findall(r'glyph: "([\w-]+)"', t) + re.findall(r'\bglyph\("([\w-]+)"', t) + (re.findall(r'button\([^\n]*?icon="([\w-]+)"', t) if "apps" in p.parts and "arsenal" not in p.parts else []):
        if n not in glyphs:
            wrong.append(f"{p.relative_to(ROOT)}: no glyph called {n}")
    if re.search("[\U0001F300-\U0001FAFF\u2600-\u26FF\uFE0F]", t):
        wrong.append(f"{p.relative_to(ROOT)}: an emoji")

# every repository path the installer uses, and every link in the documents
for p in [ROOT / "install.sh", *(ROOT / "installer").rglob("*.sh")]:
    for f in re.findall(r"\$SUDOSOC_ROOT/([\w./-]+)", p.read_text()):
        # "sudosoc-$c" in a loop: one of each has to be there.
        each = re.search(r"for c in ([\w ]+); do[^\n]*" + re.escape(f), p.read_text()) if f.endswith("-") else None
        wrong += [f"{p.name}: {x} does not exist" for x in ([f + c for c in each[1].split()] if each else [f]) if not (ROOT / x).exists()]
for p in [ROOT / "README.md", *(ROOT / "docs").glob("*.md")]:
    for f in re.findall(r"\]\((?!https?:|#)([^)#]+)", p.read_text()):
        if not (p.parent / f).exists():
            wrong.append(f"{p.name}: broken link {f}")

# our part of the search leads to commands and tools that exist
sys.path.insert(0, str(ROOT / "apps/search"))
import runner  # noqa: E402
wrong += [f"search: no glyph called {g}" for _, _, g, _ in runner.DO if g not in glyphs]
wrong += [f"search: {c.split()[0]} does not exist" for *_, c in runner.DO if c.startswith("sudosoc-") and not any((ROOT / "bin" / c.split()[0]).exists() or (ROOT / f"apps/{c.split()[0][8:]}").is_dir() or (ROOT / f"apps/common/{c.split()[0][8:]}.py").exists() for _ in (0,))]
found = runner.Index()
for said, first in (("scan ports", "Nmap"), ("nmap", "Nmap"), ("crack wifi", "Aircrack-ng"), ("lock", "Lock the screen"), ("dark", "Dark mode")):
    got = [r[1] for r in found.find(said)]
    if got[:1] != [first]:
        wrong.append(f"search: {said} finds {got[:3]}")

print("\n".join(wrong) or f"{len(py)} Python files, {len(ours)} icon names, {len(walls)} wallpapers")
sys.exit(bool(wrong))
