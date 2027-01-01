#!/usr/bin/env python3
"""gen.py <folder for KWin's effects>: a package for each way of moving.

Written out because KWin takes one shader for desktop cards and one for the small
ones, and one package for each effect; here each way is written once.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STYLES = {"glass": ("Glass", "A little smaller, then there"), "rise": ("Rise", "Up from below"), "drop": ("Drop", "From above, with a small bounce"), "unfold": ("Unfold", "Opens from a line"),
          "slash": ("Slash", "The stroke of the mark goes across"), "ember": ("Ember", "Burns in, and burns away"), "signal": ("Signal", "A picture that finds its signal"), "pixels": ("Pixels", "Built from squares"),
          "focus": ("Focus", "Out of a blur")}
TOOLS = """
vec4 pick(vec2 uv) { return any(lessThan(uv, vec2(0.0))) || any(greaterThan(uv, vec2(1.0))) ? vec4(0.0) : TEX(sampler, uv); }
float rnd(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
float soft(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(rnd(i), rnd(i + vec2(1.0, 0.0)), f.x), mix(rnd(i + vec2(0.0, 1.0)), rnd(i + vec2(1.0, 1.0)), f.x), f.y);
}
float cloud(vec2 p) { return soft(p) * .55 + soft(p * 2.1 + 3.7) * .28 + soft(p * 4.3 + 9.1) * .17; }
"""
MAIN = """
void main() {
    vec4 c = look(texcoord0, clamp(mix(animationProgress, 1.0 - animationProgress, leaving), 0.0, 1.0)) * modulation;
    c = sourceEncodingToNitsInDestinationColorspace(c);
    OUT = nitsToDestinationEncoding(c);
}
"""


def shader(name, core):
    head = ("#version 140\n\n#include \"colormanagement.glsl\"\n\n#define TEX texture\n#define OUT fragColor\nin vec2 texcoord0;\nout vec4 fragColor;\n" if core else
            "#include \"colormanagement.glsl\"\n\n#define TEX texture2D\n#define OUT gl_FragColor\nvarying vec2 texcoord0;\n")
    return head + "uniform sampler2D sampler;\nuniform vec4 modulation;\nuniform float animationProgress;\nuniform float leaving;\n" + TOOLS + (HERE / f"shaders/{name}.glsl").read_text() + MAIN


CONFIG = """<?xml version="1.0" encoding="UTF-8"?>
<kcfg xmlns="http://www.kde.org/standards/kcfg/1.0" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:schemaLocation="http://www.kde.org/standards/kcfg/1.0 http://www.kde.org/standards/kcfg/1.0/kcfg.xsd">
<kcfgfile name=""/><group name=""><entry name="Duration" type="UInt"><default>0</default></entry><entry name="Kind" type="Int"><default>0</default></entry></group></kcfg>
"""


def package(root, id_, name, about, code, group, order, on=False):
    d = root / id_
    (d / "contents/code").mkdir(parents=True, exist_ok=True)
    (d / "contents/config").mkdir(parents=True, exist_ok=True)
    meta = {"KPackageStructure": "KWin/Effect", "KPlugin": {"Authors": [{"Name": "SUDOSOC"}], "Category": "Window Open/Close Animation" if group else "Appearance", "Description": about, "EnabledByDefault": on, "Icon": "preferences-system-windows-effect-scale",
            "Id": id_, "License": "GPL", "Name": f"SUDOSOC {name}"}, "X-KDE-Ordering": order, "X-Plasma-API": "javascript"}
    if group:
        meta["X-KWin-Exclusive-Category"] = group
    (d / "metadata.json").write_text(json.dumps(meta, indent=1) + "\n")
    (d / "contents/code/main.js").write_text(code)
    (d / "contents/config/main.xml").write_text(CONFIG)
    return d


def main():
    root = Path(sys.argv[1])
    code = (HERE / "main.js").read_text()
    for i, (k, (n, about)) in enumerate(STYLES.items()):
        d = package(root, f"sudosoc_{k}", n, about, code.replace("@STYLE@", k), "toplevel-open-close-animation", 50 + i)
        if (HERE / f"shaders/{k}.glsl").exists():
            (d / "contents/shaders").mkdir(exist_ok=True)
            (d / "contents/shaders/motion.frag").write_text(shader(k, False))
            (d / "contents/shaders/motion_core.frag").write_text(shader(k, True))
    package(root, "sudosoc_popups", "Popups", "Menus, hints and panes", (HERE / "popups.js").read_text(), "", 62)


if __name__ == "__main__":
    main()
