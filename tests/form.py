"""One measure for everything that draws: no size, corner or speed of its own.

The measures are FORM in branding/identity/core.py. The lock screen is drawn on a
stage of 1080 lines that is scaled as a whole, so it has a scale of words of its
own. The splash goes by the height of the screen and is left out.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
bad = []
for f in sorted((ROOT / "branding/shell").rglob("*.qml")):
    if "splashes" in f.parts:                # drawn for a screen of any size, in parts of it
        continue
    if f.parent.name in ("door", "splash", "sddm", "lock"):
        continue
    for n, line in enumerate(f.read_text().splitlines(), 1):
        if "loops" in line or "// its own" in line:
            continue
        for what, pat in (("words", r"pixelSize: (\d+)"), ("a speed", r"(?:NumberAnimation|ColorAnimation) \{ duration: (\d+)"), ("a corner", r"Plate \{[^}]*\bradius: (\d+)")):
            m = re.search(pat, line)
            if m:
                bad.append(f"{f.relative_to(ROOT)}:{n}: {what} of {m[1]}, and not one of Skin's")
DOOR = {14, 16, 20, 24, 32, 40, 54, 84, 120, 150, 184, 200, 220}
for f in sorted((ROOT / "branding/shell/door").glob("*.qml")):
    bad += [f"{f.relative_to(ROOT)}: words of {n} on the lock screen" for n in map(int, re.findall(r"pixelSize: (\d+)\b", f.read_text())) if n not in DOOR]
SIZES = {"9.5", "10.5", "11", "13", "16", "21", "30"}
for f in sorted((ROOT / "apps").rglob("*.py")):
    t = f.read_text()
    for m in re.finditer(r"head_font\(([\d.]+)", t):
        if m[1] not in SIZES:
            bad.append(f"{f.relative_to(ROOT)}: a heading of {m[1]}; there are {', '.join(sorted(SIZES, key=float))}")
# Kate takes the colours whose page is the colour of ours, to the last figure.
sys.path.insert(0, str(ROOT / "branding/identity"))
import json  # noqa: E402
import gen_plasma  # noqa: E402
from core import load, rgbs  # noqa: E402
for f in sorted((ROOT / "themes").glob("*.json")):
    t = load(f)
    page = rgbs(json.loads(gen_plasma.writing(t))["editor-colors"]["BackgroundColor"])
    if f"[Colors:View]\nBackgroundNormal={page}\n" not in gen_plasma.colours(t):
        bad.append(f"{f.name}: the page of Kate is not the colour of the page")
if bad:
    sys.exit("\n".join(bad))
print("Every surface takes its measures from one place")
