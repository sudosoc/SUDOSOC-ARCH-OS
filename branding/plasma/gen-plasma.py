#!/usr/bin/env python3
"""
Generate the Plasma layers of the SUDOSOC identity from a theme palette.

A colour scheme only repaints Breeze. The parts that decide what the
desktop actually looks like - the shape of a menu, the panel, a tooltip,
the title bar - are SVGs and config files of their own, and this writes
them. One palette in, a whole look out.

  gen-plasma.py <theme.json> <output-root>
"""
import json
import os
import sys
from pathlib import Path


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgbs(h):
    return ",".join(str(c) for c in hex_rgb(h))


def mix(a, b, t):
    ra, rb = hex_rgb(a), hex_rgb(b)
    return "#%02X%02X%02X" % tuple(round(x + (y - x) * t) for x, y in zip(ra, rb))


# ---------------------------------------------------------------------------
# Plasma widget SVGs are nine-slice: Plasma reads elements by id and stretches
# the edges between the fixed corners. Getting those ids right is the whole
# job - a missing "center" and the dialog draws as nothing at all.
# ---------------------------------------------------------------------------

def nine_slice(c, *, fill, stroke, radius=10, w=64, h=64, inset=0.5,
               extra="", stroke_w=1):
    """A rounded panel expressed as the nine parts Plasma expects."""
    r = radius
    s = f'stroke="{stroke}" stroke-width="{stroke_w}" fill="{fill}"'
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" xmlns:svg="http://www.w3.org/2000/svg"
     width="{w}" height="{h}" viewBox="0 0 {w} {h}">
  <defs>
    <clipPath id="clipTL"><rect x="0" y="0" width="{r}" height="{r}"/></clipPath>
    <clipPath id="clipTR"><rect x="{w-r}" y="0" width="{r}" height="{r}"/></clipPath>
    <clipPath id="clipBL"><rect x="0" y="{h-r}" width="{r}" height="{r}"/></clipPath>
    <clipPath id="clipBR"><rect x="{w-r}" y="{h-r}" width="{r}" height="{r}"/></clipPath>
  </defs>
{extra}
  <g id="topleft" clip-path="url(#clipTL)">
    <rect x="{inset}" y="{inset}" width="{w-1}" height="{h-1}" rx="{r}" {s}/>
  </g>
  <g id="topright" clip-path="url(#clipTR)">
    <rect x="{inset}" y="{inset}" width="{w-1}" height="{h-1}" rx="{r}" {s}/>
  </g>
  <g id="bottomleft" clip-path="url(#clipBL)">
    <rect x="{inset}" y="{inset}" width="{w-1}" height="{h-1}" rx="{r}" {s}/>
  </g>
  <g id="bottomright" clip-path="url(#clipBR)">
    <rect x="{inset}" y="{inset}" width="{w-1}" height="{h-1}" rx="{r}" {s}/>
  </g>
  <rect id="top"    x="{r}" y="{inset}" width="{w-2*r}" height="{r}"
        fill="{fill}" stroke="{stroke}" stroke-width="{stroke_w}"
        stroke-dasharray="{w-2*r} 1000" />
  <rect id="bottom" x="{r}" y="{h-r-inset}" width="{w-2*r}" height="{r}"
        fill="{fill}" stroke="{stroke}" stroke-width="{stroke_w}"
        stroke-dasharray="0 {w-2*r} {w-2*r} 1000" />
  <rect id="left"   x="{inset}" y="{r}" width="{r}" height="{h-2*r}" fill="{fill}"/>
  <rect id="right"  x="{w-r-inset}" y="{r}" width="{r}" height="{h-2*r}" fill="{fill}"/>
  <rect id="center" x="{r}" y="{r}" width="{w-2*r}" height="{h-2*r}" fill="{fill}"/>
  <rect id="hint-left-margin"   x="0" y="0" width="6" height="2" opacity="0"/>
  <rect id="hint-right-margin"  x="0" y="0" width="6" height="2" opacity="0"/>
  <rect id="hint-top-margin"    x="0" y="0" width="2" height="6" opacity="0"/>
  <rect id="hint-bottom-margin" x="0" y="0" width="2" height="6" opacity="0"/>
</svg>
'''


def edge_strip(c, *, fill, accent, w=64, h=6):
    """The accent line that runs along the panel - the one element that says
    SUDOSOC at a glance, before any icon is read."""
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
  <rect id="center" x="0" y="0" width="{w}" height="{h}" fill="{accent}"/>
  <rect id="left"   x="0" y="0" width="2" height="{h}" fill="{accent}"/>
  <rect id="right"  x="{w-2}" y="0" width="2" height="{h}" fill="{accent}"/>
</svg>
'''


def write(p: Path, s: str):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s)


def main():
    if len(sys.argv) < 3:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    t = json.loads(Path(sys.argv[1]).read_text())
    root = Path(sys.argv[2])
    c = t["colors"]
    tid, name = t["id"], t["name"]

    # ------------------------------------------------------------- theme
    dt = root / "plasma" / "desktoptheme" / "sudosoc"
    write(dt / "metadata.json", json.dumps({
        "KPlugin": {
            "Authors": [{"Name": "SUDOSOC"}],
            "Description": f"SUDOSOC ARCH OS - {name}",
            "Id": "sudosoc",
            "License": "MIT",
            "Name": "SUDOSOC",
            "Version": "1.0",
            "Website": "https://github.com/sudosoc/SUDOSOC-ARCH-OS",
        },
        "X-Plasma-API": "5.0",
    }, indent=4) + "\n")

    # Plasma reads this for widget text and backgrounds; without it the
    # theme inherits Breeze's colours and all this shaping goes unnoticed.
    sel_fg = "#FFFFFF"
    r, g, b = hex_rgb(c["accent"])
    if 0.299 * r + 0.587 * g + 0.114 * b > 150:
        sel_fg = "#0A0A0A"
    write(dt / "colors", f"""[Colors:Button]
BackgroundNormal={rgbs(c['surface2'])}
BackgroundAlternate={rgbs(mix(c['surface2'], c['text'], .06))}
ForegroundNormal={rgbs(c['text'])}
ForegroundInactive={rgbs(c['muted'])}
ForegroundActive={rgbs(c['accent'])}
ForegroundLink={rgbs(c['link'])}
ForegroundNegative={rgbs(c['error'])}
ForegroundNeutral={rgbs(c['warning'])}
ForegroundPositive={rgbs(c['success'])}
DecorationFocus={rgbs(c['accent'])}
DecorationHover={rgbs(c['accent'])}

[Colors:Selection]
BackgroundNormal={rgbs(c['accent'])}
BackgroundAlternate={rgbs(c['accent2'])}
ForegroundNormal={rgbs(sel_fg)}
ForegroundInactive={rgbs(sel_fg)}
ForegroundActive={rgbs(sel_fg)}
ForegroundLink={rgbs(sel_fg)}
ForegroundNegative={rgbs(sel_fg)}
ForegroundNeutral={rgbs(sel_fg)}
ForegroundPositive={rgbs(sel_fg)}
DecorationFocus={rgbs(c['accent'])}
DecorationHover={rgbs(c['accent'])}

[Colors:View]
BackgroundNormal={rgbs(c['bg'])}
BackgroundAlternate={rgbs(c['surface'])}
ForegroundNormal={rgbs(c['text'])}
ForegroundInactive={rgbs(c['muted'])}
ForegroundActive={rgbs(c['accent'])}
ForegroundLink={rgbs(c['link'])}
ForegroundNegative={rgbs(c['error'])}
ForegroundNeutral={rgbs(c['warning'])}
ForegroundPositive={rgbs(c['success'])}
DecorationFocus={rgbs(c['accent'])}
DecorationHover={rgbs(c['accent'])}

[Colors:Window]
BackgroundNormal={rgbs(c['surface'])}
BackgroundAlternate={rgbs(c['surface2'])}
ForegroundNormal={rgbs(c['text'])}
ForegroundInactive={rgbs(c['muted'])}
ForegroundActive={rgbs(c['accent'])}
ForegroundLink={rgbs(c['link'])}
ForegroundNegative={rgbs(c['error'])}
ForegroundNeutral={rgbs(c['warning'])}
ForegroundPositive={rgbs(c['success'])}
DecorationFocus={rgbs(c['accent'])}
DecorationHover={rgbs(c['accent'])}

[Colors:Complementary]
BackgroundNormal={rgbs(c['bg'])}
BackgroundAlternate={rgbs(c['surface'])}
ForegroundNormal={rgbs(c['text'])}
ForegroundInactive={rgbs(c['muted'])}
ForegroundActive={rgbs(c['accent'])}
ForegroundLink={rgbs(c['link'])}
ForegroundNegative={rgbs(c['error'])}
ForegroundNeutral={rgbs(c['warning'])}
ForegroundPositive={rgbs(c['success'])}
DecorationFocus={rgbs(c['accent'])}
DecorationHover={rgbs(c['accent'])}

[Colors:Header]
BackgroundNormal={rgbs(c['surface'])}
BackgroundAlternate={rgbs(c['surface2'])}
ForegroundNormal={rgbs(c['text'])}
ForegroundInactive={rgbs(c['muted'])}
ForegroundActive={rgbs(c['accent'])}
ForegroundLink={rgbs(c['link'])}
ForegroundNegative={rgbs(c['error'])}
ForegroundNeutral={rgbs(c['warning'])}
ForegroundPositive={rgbs(c['success'])}
DecorationFocus={rgbs(c['accent'])}
DecorationHover={rgbs(c['accent'])}

[Colors:Tooltip]
BackgroundNormal={rgbs(c['surface2'])}
BackgroundAlternate={rgbs(c['surface'])}
ForegroundNormal={rgbs(c['text'])}
ForegroundInactive={rgbs(c['muted'])}
ForegroundActive={rgbs(c['accent'])}
ForegroundLink={rgbs(c['link'])}
ForegroundNegative={rgbs(c['error'])}
ForegroundNeutral={rgbs(c['warning'])}
ForegroundPositive={rgbs(c['success'])}
DecorationFocus={rgbs(c['accent'])}
DecorationHover={rgbs(c['accent'])}
""")

    # Menus, popups and the panel: square-ish, hairline accent border, flat.
    write(dt / "widgets/background.svg",
          nine_slice(c, fill=c["surface"], stroke=c["border"], radius=10))
    write(dt / "dialogs/background.svg",
          nine_slice(c, fill=c["surface"], stroke=c["accent"], radius=10))
    write(dt / "widgets/tooltip.svg",
          nine_slice(c, fill=c["surface2"], stroke=c["accent"], radius=6))
    write(dt / "widgets/panel-background.svg",
          nine_slice(c, fill=c["bg"], stroke=c["border"], radius=0))
    write(dt / "widgets/frame.svg",
          nine_slice(c, fill="none", stroke=c["border"], radius=6))
    write(dt / "widgets/line.svg", edge_strip(c, fill=c["bg"],
                                              accent=c["border"]))

    # The selected row in every Plasma list, including the menu.
    write(dt / "widgets/viewitem.svg", f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">
  <g id="hover">
    <rect x="0" y="0" width="64" height="64" fill="{mix(c['surface'], c['accent'], .18)}"/>
    <rect x="0" y="0" width="3" height="64" fill="{c['accent']}"/>
  </g>
  <g id="selected">
    <rect x="0" y="0" width="64" height="64" fill="{c['accent']}"/>
  </g>
  <g id="selected+hover">
    <rect x="0" y="0" width="64" height="64" fill="{mix(c['accent'], '#FFFFFF', .12)}"/>
  </g>
  <g id="normal"><rect x="0" y="0" width="64" height="64" fill="none"/></g>
</svg>
''')

    gen_splash(root, t, c)
    # The Aurorae theme is still generated and installed so it can be
    # picked by hand, but it is not made the default: written without a
    # Plasma session to test against, it drew the title bar and no
    # buttons at all. A window you cannot close is worse than a title
    # bar that is not bespoke.
    gen_aurorae(root, t, c)
    gen_lookandfeel(root, t, c)
    gen_logo(root, t, c)
    gen_icons(root, t, c)
    gen_wallpapers(root, t, c)
    print(f"  desktoptheme   {dt}")
    return 0


# ---------------------------------------------------------------------------
# The startup splash: the screen between logging in and the desktop. It is
# the first thing the session shows, so leaving it as Breeze undoes most of
# the impression everything else makes.
# ---------------------------------------------------------------------------

def gen_splash(root, t, c):
    d = root / "plasma/look-and-feel/com.sudosoc.arch/contents/splash"
    write(d / "Splash.qml", f'''import QtQuick

Rectangle {{
    id: root
    color: "{c['bg']}"

    property int stage
    onStageChanged: {{
        if (stage == 1) {{ mark.opacity = 1; brand.opacity = 1 }}
        if (stage >= 2) bar.width = Math.round(
            barTrack.width * Math.min(1, (stage - 1) / 4)
        )
    }}

    Image {{
        id: mark
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.verticalCenter: parent.verticalCenter
        anchors.verticalCenterOffset: -Math.round(parent.height * 0.06)
        source: "images/mark.svg"
        sourceSize.width: Math.round(parent.height * 0.17)
        sourceSize.height: Math.round(parent.height * 0.17)
        opacity: 0
        Behavior on opacity {{ NumberAnimation {{ duration: 420 }} }}
    }}

    Column {{
        id: brand
        anchors.top: mark.bottom
        anchors.topMargin: Math.round(parent.height * 0.045)
        anchors.horizontalCenter: parent.horizontalCenter
        spacing: 8
        opacity: 0
        Behavior on opacity {{ NumberAnimation {{ duration: 420 }} }}

        Text {{
            anchors.horizontalCenter: parent.horizontalCenter
            text: "SUDOSOC ARCH OS"
            color: "{c['text']}"
            font.pixelSize: Math.round(root.height * 0.020)
            font.letterSpacing: Math.round(root.height * 0.006)
            font.bold: true
        }}
        Text {{
            anchors.horizontalCenter: parent.horizontalCenter
            text: "SECURE   ANALYZE   INVESTIGATE   INNOVATE"
            color: "{c['muted']}"
            font.pixelSize: Math.round(root.height * 0.011)
            font.letterSpacing: Math.round(root.height * 0.004)
        }}
    }}

    Rectangle {{
        id: barTrack
        anchors.top: brand.bottom
        anchors.topMargin: Math.round(parent.height * 0.05)
        anchors.horizontalCenter: parent.horizontalCenter
        width: Math.round(parent.width * 0.18)
        height: 2
        color: "{c['border']}"

        Rectangle {{
            id: bar
            height: parent.height
            width: 0
            color: "{c['accent']}"
            Behavior on width {{ NumberAnimation {{ duration: 260 }} }}
        }}
    }}
}}
''')
    write(d / "images/mark.svg", mark_svg(c))


def mark_svg(c, size=256):
    """The mark, in the theme's own colours. The committed logo has its
    blue baked in, which is why the splash showed blue rings on a red
    system - a brand asset that cannot follow the brand."""
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256"
     width="{size}" height="{size}">
  <circle cx="128" cy="128" r="74" fill="none" stroke="{c['accent']}"
          stroke-width="7" stroke-linecap="round"
          stroke-dasharray="330 135" transform="rotate(-108 128 128)"/>
  <circle cx="128" cy="128" r="50" fill="none" stroke="{c['accent2']}"
          stroke-width="3.5" stroke-linecap="round"
          stroke-dasharray="250 64" transform="rotate(62 128 128)"/>
  <rect x="115" y="113" width="26" height="30" rx="5" fill="{c['accent']}"/>
  <circle cx="128" cy="54"  r="5" fill="{c['text']}"/>
  <circle cx="64"  cy="165" r="5" fill="{c['text']}"/>
  <circle cx="192" cy="165" r="5" fill="{c['text']}"/>
</svg>
'''


def gen_logo(root, t, c):
    write(root / "icons/sudosoc.svg", mark_svg(c))


# ---------------------------------------------------------------------------
# Window decoration. Aurorae draws title bars from SVG, so the title bar can
# be ours without compiling anything.
# ---------------------------------------------------------------------------

def gen_aurorae(root, t, c):
    d = root / "aurorae/themes/SUDOSOC"
    write(d / "metadata.desktop", f"""[Desktop Entry]
Name=SUDOSOC
Comment=SUDOSOC ARCH OS window decoration
Type=Service
X-KDE-ServiceTypes=KDecoration
X-KDE-PluginInfo-Author=SUDOSOC
X-KDE-PluginInfo-Name=SUDOSOC
X-KDE-PluginInfo-Version=1.0
X-KDE-PluginInfo-License=MIT
""")
    write(d / "SUDOSOCrc", """[General]
TitleAlignment=Center
TitleVerticalAlignment=Center
Animation=120

[Layout]
BorderLeft=1
BorderRight=1
BorderBottom=1
BorderTop=30
TitleEdgeTop=0
TitleEdgeBottom=0
TitleEdgeLeft=8
TitleEdgeRight=8
TitleBorderLeft=8
TitleBorderRight=8
ButtonWidth=18
ButtonHeight=18
ButtonSpacing=10
ButtonMarginTop=6
ExplicitButtonSpacer=8
PaddingTop=0
PaddingBottom=0
PaddingRight=0
PaddingLeft=0
""")

    def deco(active):
        bg = c["surface"] if active else c["bg"]
        line = c["accent"] if active else c["border"]
        return f'''<svg xmlns="http://www.w3.org/2000/svg" width="128" height="64"
     viewBox="0 0 128 64">
  <g id="decoration">
    <rect x="0" y="0" width="128" height="64" fill="{bg}"/>
    <rect x="0" y="0" width="128" height="2" fill="{line}"/>
  </g>
  <rect id="decoration-top"    x="0" y="0"  width="128" height="2" fill="{line}"/>
  <rect id="decoration-left"   x="0" y="0"  width="1" height="64" fill="{c['border']}"/>
  <rect id="decoration-right"  x="127" y="0" width="1" height="64" fill="{c['border']}"/>
  <rect id="decoration-bottom" x="0" y="63" width="128" height="1" fill="{c['border']}"/>
</svg>
'''

    write(d / "decoration.svg", deco(True))
    write(d / "decoration-inactive.svg", deco(False))

    # Buttons: plain glyphs, close in the alert colour so the destructive
    # one is the one that stands out.
    def button(glyph, col):
        return f'''<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18"
     viewBox="0 0 18 18">
  <g id="active">{glyph.format(col=col)}</g>
  <g id="inactive">{glyph.format(col=c['muted'])}</g>
  <g id="hover">{glyph.format(col=c['text'])}</g>
  <g id="pressed">{glyph.format(col=col)}</g>
  <g id="deactivated">{glyph.format(col=c['border'])}</g>
</svg>
'''

    X = ('<path d="M5 5 L13 13 M13 5 L5 13" stroke="{col}" stroke-width="1.6" '
         'stroke-linecap="round" fill="none"/>')
    MIN = ('<path d="M5 12 H13" stroke="{col}" stroke-width="1.6" '
           'stroke-linecap="round"/>')
    MAX = ('<rect x="5" y="5" width="8" height="8" stroke="{col}" '
           'stroke-width="1.5" fill="none"/>')
    RES = ('<rect x="5" y="7" width="6" height="6" stroke="{col}" '
           'stroke-width="1.4" fill="none"/>'
           '<path d="M7.5 7 V5 H13 V10.5 H11" stroke="{col}" '
           'stroke-width="1.4" fill="none"/>')
    for fname, glyph, col in (("close.svg", X, c["error"]),
                              ("minimize.svg", MIN, c["text"]),
                              ("maximize.svg", MAX, c["text"]),
                              ("restore.svg", RES, c["text"])):
        write(d / fname, button(glyph, col))


# ---------------------------------------------------------------------------
# Look and Feel: the package that makes all of the above the default at once
# instead of asking the user to set six things by hand.
# ---------------------------------------------------------------------------

def gen_lookandfeel(root, t, c):
    d = root / "plasma/look-and-feel/com.sudosoc.arch"
    write(d / "metadata.json", json.dumps({
        "KPlugin": {
            "Authors": [{"Name": "SUDOSOC"}],
            "Description": "SUDOSOC ARCH OS",
            "Id": "com.sudosoc.arch",
            "License": "MIT",
            "Name": "SUDOSOC",
            "Version": "1.0",
            "Website": "https://github.com/sudosoc/SUDOSOC-ARCH-OS",
        },
        "KPackageStructure": "Plasma/LookAndFeel",
    }, indent=4) + "\n")

    write(d / "contents/defaults", f"""[kdeglobals][General]
ColorScheme=SUDOSOC-{t['id']}
Name=SUDOSOC {t['name']}
widgetStyle=Breeze

[kdeglobals][Icons]
Theme=SUDOSOC

[kdeglobals][KDE]
widgetStyle=Breeze

[plasmarc][Theme]
name=sudosoc

[kcminputrc][Mouse]
cursorTheme=SUDOSOC

[kwinrc][org.kde.kdecoration2]
library=org.kde.breeze
theme=Breeze

[kwinrc][WindowSwitcher]
LayoutName=org.kde.breeze.desktop

[kscreenlockerrc][Greeter][Wallpaper][org.kde.image][General]
Image=/usr/share/wallpapers/SUDOSOC-hud-blood-moon/

[Wallpaper][org.kde.image][General]
Image=/usr/share/wallpapers/SUDOSOC-hud-blood-moon/
""")


# ---------------------------------------------------------------------------
# Icons
#
# A full icon set is thousands of files and nobody draws one by hand.
# Breeze's monochrome icons already follow the colour scheme, so those come
# out in our accent for free; what reads as "KDE blue" is the full-colour
# ones, and folders are most of that. So: inherit Breeze, and override the
# handful that carry the other project's colour.
# ---------------------------------------------------------------------------

def gen_icons(root, t, c):
    d = root / "icons/SUDOSOC"
    sizes = ["16", "22", "24", "32", "48", "64", "symbolic"]
    dirs = ",".join(f"places/{s}" for s in sizes) + "," + \
           ",".join(f"apps/{s}" for s in sizes)
    body = [f"""[Icon Theme]
Name=SUDOSOC
Comment=SUDOSOC ARCH OS - Breeze with the SUDOSOC palette
Inherits=breeze-dark,breeze,hicolor
Directories={dirs}
"""]
    for s in sizes:
        for ctx in ("places", "apps"):
            if s == "symbolic":
                body.append(f"[{ctx}/symbolic]\nSize=16\nContext={ctx.title()}"
                            f"\nType=Scalable\nMinSize=8\nMaxSize=512\n")
            else:
                body.append(f"[{ctx}/{s}]\nSize={s}\nContext={ctx.title()}"
                            f"\nType=Scalable\nMinSize=8\nMaxSize=512\n")
    write(d / "index.theme", "\n".join(body))

    folder = f'''<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48"
     viewBox="0 0 48 48">
  <path d="M5 11h13l3.5 4H43a2 2 0 0 1 2 2v21a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V13
           a2 2 0 0 1 2-2z" fill="{c['surface2']}" stroke="{c['accent']}"
        stroke-width="1.6"/>
  <path d="M3 21h42v17a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"
        fill="{mix(c['surface2'], c['accent'], .14)}"/>
</svg>
'''
    opened = f'''<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48"
     viewBox="0 0 48 48">
  <path d="M5 11h13l3.5 4H43a2 2 0 0 1 2 2v21a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V13
           a2 2 0 0 1 2-2z" fill="{c['surface2']}" stroke="{c['accent']}"
        stroke-width="1.6"/>
  <path d="M9 21h40l-5 17a2 2 0 0 1-2 1.5H5z"
        fill="{mix(c['surface2'], c['accent'], .28)}"/>
</svg>
'''
    names = {
        "folder": folder, "inode-directory": folder,
        "folder-open": opened, "user-home": folder,
        "folder-documents": folder, "folder-download": folder,
        "folder-pictures": folder, "folder-videos": folder,
        "folder-music": folder, "folder-development": folder,
        "folder-remote": folder, "folder-network": folder,
        "folder-root": folder, "folder-temp": folder,
        "folder-blue": folder, "default-folder": folder,
    }
    for s in sizes:
        for n, svg in names.items():
            write(d / f"places/{s}/{n}.svg", svg)
        write(d / f"apps/{s}/sudosoc.svg", mark_svg(c))
        write(d / f"apps/{s}/sudosoc-settings.svg", mark_svg(c))
        write(d / f"apps/{s}/sudosoc-arsenal.svg", mark_svg(c))


# ---------------------------------------------------------------------------
# Wallpapers
#
# A PNG in a folder is not a wallpaper as far as Plasma is concerned - it
# wants a package with metadata, which is why the SUDOSOC images were on
# disk but absent from the wallpaper list.
# ---------------------------------------------------------------------------

def gen_wallpapers(root, t, c):
    # One package per image actually present, rather than a fixed list:
    # a hard-coded name that has no file behind it shows up in Plasma's
    # wallpaper list as an entry that displays nothing.
    src = Path("/usr/share/sudosoc/wallpapers")
    names = sorted(p.stem.replace("sudosoc-", "")
                   for p in src.glob("sudosoc-*.png")) if src.is_dir() else []
    for name in names:
        d = root / f"wallpapers/SUDOSOC-{name}"
        write(d / "metadata.json", json.dumps({
            "KPlugin": {
                "Authors": [{"Name": "SUDOSOC"}],
                "Id": f"SUDOSOC-{name}",
                "License": "MIT",
                "Name": f"SUDOSOC {name.replace('-', ' ').title()}",
            },
            "KPackageStructure": "Plasma/Wallpaper/Images",
        }, indent=4) + "\n")


if __name__ == "__main__":
    sys.exit(main())
