#!/usr/bin/env python3
"""
Assembles the login screen, lock screen, power menu, startup splash and
launcher from branding/shell, painted from one palette.

  gen_shell.py <palette.json> <shell-src> <datadir>
"""
import json
import shutil
import sys
from pathlib import Path
from core import FORM, cut, load, mark_defs, mark_svg, mark, mix, rgbs, wordmark, write  # noqa: F401

SITE = "https://github.com/sudosoc/SUDOSOC-ARCH-OS"


def skin(c):
    keys = {k: c[k] for k in ("bg", "surface", "surface2", "border", "text", "muted",
                              "accent", "line", "deep", "sel", "seltext", "success", "warning", "error", "link", "rim", "near")}
    keys["blue"] = c["deep"]
    keys.update(head="Chakra Petch", body="IBM Plex Sans Arabic")
    return ".pragma library\n// Generated from the palette and the measures in core.py - edit those, not this.\n" + \
        "".join(f'var {k} = "{v}";\n' for k, v in keys.items()) + "".join(f"var {k} = {v};\n" for k, v in FORM.items())


def word_svg(c):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="1292" height="150" viewBox="0 0 1292 150">'
            f'{wordmark(c, c["text"])}</svg>\n')


def lockup_h(c):
    """Mark and wordmark on one line, for corners."""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="230" viewBox="0 0 1600 230">'
            f'<defs>{mark_defs(c)}</defs><g transform="translate(0 0) scale(.174)">{mark(c)}</g>'
            f'<g transform="translate(300 40)">{wordmark(c, c["text"])}</g></svg>\n')


def common(src, dest, c, images=("mark", "wordmark")):
    dest.mkdir(parents=True, exist_ok=True)
    for f in [*(src / "common").glob("*.qml"), *(src / "common").glob("*.js")]:
        shutil.copy(f, dest)
    write(dest / "skin.js", skin(c))
    if "mark" in images:
        write(dest / "images/mark.svg", mark_svg(c, 512))
    if "wordmark" in images:
        write(dest / "images/wordmark.svg", word_svg(c))
    if "lockup" in images:
        write(dest / "images/lockup.svg", lockup_h(c))


def door(src, dest, c):
    """The lock screen and the login screen are one scene: door/."""
    if dest.is_dir():                        # nothing of an older version stays behind
        for f in dest.glob("*.qml"):
            if f.name != "Look.qml":
                f.unlink()
    common(src, dest, c, ("lockup", "mark", "wordmark"))
    (dest / "glass").mkdir(parents=True, exist_ok=True)
    for f in (src / "door/glass").glob("*.qsb"):
        shutil.copy(f, dest / "glass")
    for f in (src / "door").glob("*.qml"):
        shutil.copy(f, dest)
    looks = json.loads((src / "door/looks.json").read_text())
    write(dest / "first.js", ".pragma library\n// How it is until you choose: the first of looks.json.\nvar LOOK = " + json.dumps(looks[0]["look"]) + ";\n")


def hand(colour):
    """An open hand made of dots, each as large as it is deep inside. The hand is
    a few rounded bars laid over each other."""
    bars = ((235, 400, 235, 330, 118), (110, 330, 78, 178, 31), (182, 290, 168, 82, 34), (258, 290, 262, 54, 35), (333, 300, 352, 100, 32), (318, 440, 436, 322, 37), (235, 480, 235, 560, 82))
    dots = []
    def depth(x, y):
        best = 0
        for x1, y1, x2, y2, r in bars:
            dx, dy = x2 - x1, y2 - y1
            t = max(0, min(1, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy)))
            best = max(best, r - ((x - x1 - t * dx) ** 2 + (y - y1 - t * dy) ** 2) ** .5)
        return best
    for j in range(58):
        for i in range(48):
            x, y = 4 + i * 10 + (j % 2) * 5, 4 + j * 9.6
            d = depth(x, y)
            if d > 0:
                # lines of the palm: where it is a little darker
                dots.append(f'<circle cx="{x:g}" cy="{y:g}" r="{1.5 + 1.9 * min(1, d / 14):.2f}"/>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="470" height="560" viewBox="0 0 470 560"><g fill="{colour}">{"".join(dots)}</g></svg>\n'


SPLASHES = {"scan": ("Scan", "A hand on glass, and the light that reads it"), "forge": ("Forge", "The mark is put together"), "radar": ("Radar", "A sweep finds each part of the desktop"), "console": ("Console", "What is starting, line by line"),
            "pulse": ("Pulse", "A heartbeat"), "cells": ("Cells", "A hive closes around the mark"), "quiet": ("Quiet", "The name and a line")}


def splashes(src, root, c, back):
    """Between the login and the desktop: one package each, beside the first one,
    which is part of the theme itself."""
    box = lambda what: f'<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 -60 1440 1440"><defs>{mark_defs(c)}</defs>{what}</svg>\n'
    parts = mark(c).split("<path")[1:]
    for k, (name, about) in SPLASHES.items():
        d = root / f"plasma/look-and-feel/com.sudosoc.splash.{k}"
        to = d / "contents/splash"
        write(d / "metadata.json", meta(f"com.sudosoc.splash.{k}", f"SUDOSOC {name}", "Plasma/LookAndFeel", plugin={"Description": about}))
        common(src, to, c)
        shutil.copy(src / "splashes/Ground.qml", to)
        shutil.copy(src / f"splashes/{k}.qml", to / "Splash.qml")
        if k == "scan":
            write(to / "images/hand.svg", hand(mix(c["muted"], c["bg"], .62)))
            write(to / "images/hand-lit.svg", hand(c["line"]))
        if k == "forge":
            for n, x in zip(("plate", "leg", "slash"), parts):
                write(to / f"images/{n}.svg", box("<path" + x))
        back(to / "images/background.jpg")


def meta(id_, name, structure, **extra):
    d = {"KPackageStructure": structure,
         "KPlugin": {"Id": id_, "Name": name, "Version": "2.0", "License": "GPL-2.0-or-later",
                     "Authors": [{"Name": "SUDOSOC"}], "Website": SITE,
                     "Description": "SUDOSOC ARCH OS"}}
    d["KPlugin"].update(extra.pop("plugin", {}))
    d.update(extra)
    return json.dumps(d, indent=2)


def main():
    t = load(sys.argv[1] if sys.argv[1] != "-" else None)
    src, root, c = Path(sys.argv[2]), Path(sys.argv[3]), t["colors"]
    wall = t.get("wallpaper", "blood-moon")
    walls = root / "sudosoc/wallpapers"

    def picture(name, dest):
        for ext in ("jpg", "png"):
            f = walls / f"{name}.{ext}"
            if f.exists():
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(f, dest)
                return

    # the shell: our layout, lock screen and power menu, and Plasma's own
    # desktop for every file that is not here
    sh = root / "plasma/shells/com.sudosoc.desktop"
    write(sh / "metadata.json", meta("com.sudosoc.desktop", "SUDOSOC Desktop", "Plasma/Shell",
                                     **{"X-KDE-ParentApp": "org.kde.plasmashell", "X-Plasma-APIVersion": "2"}))
    write(sh / "contents/layout.js", (src / "desktop/layout.js").read_text().replace("SUDOSOC-blood-moon", f"SUDOSOC-{wall}"))
    (sh / "contents/views").mkdir(parents=True, exist_ok=True)
    for n in ("Desktop.qml", "Band.qml"):
        shutil.copy(src / "desktop" / n, sh / "contents/views")
    write(sh / "contents/views/skin.js", skin(c))
    write(sh / "contents/defaults", "[Desktop]\nContainment=org.kde.plasma.folder\nToolBox=\nRuntimePlatform=Desktop\n\n"
          "[Desktop][ContainmentActions]\nRightButton;NoModifier=org.kde.contextmenu\nMiddleButton;NoModifier=org.kde.paste\n\n"
          "[Panel]\nContainment=org.kde.panel\nToolBox=org.kde.paneltoolbox\n[Panel][ContainmentActions]\nRightButton;NoModifier=org.kde.contextmenu\n")
    door(src, sh / "contents/lockscreen", c)
    # the keyboard on the screen: the three files that give Plasma's its looks
    kb = root / "sudosoc/keyboard/org/kde/plasma/keyboard/lib"
    kb.mkdir(parents=True, exist_ok=True)
    for f in (src / "keyboard").iterdir():
        shutil.copy(f, kb)
    write(kb / "skin.js", skin(c))
    for f in (src / "lock").iterdir():
        shutil.copy(f, sh / "contents/lockscreen")
    common(src, sh / "contents/logout", c, ("mark",))
    shutil.copy(src / "logout/Logout.qml", sh / "contents/logout")

    # the global theme; Plasma before 6.8 looks for the power menu here
    lf = root / "plasma/look-and-feel/com.sudosoc.arch"
    write(lf / "metadata.json", meta("com.sudosoc.arch", "SUDOSOC", "Plasma/LookAndFeel"))
    common(src, lf / "contents/splash", c)
    shutil.copy(src / "splash/Splash.qml", lf / "contents/splash")
    picture(t.get("splash", "eclipse"), lf / "contents/splash/images/background.jpg")
    splashes(src, root, c, lambda to: picture(t.get("splash", "eclipse"), to))
    common(src, lf / "contents/logout", c, ("mark",))
    shutil.copy(src / "logout/Logout.qml", lf / "contents/logout")
    # the card System Settings shows for it
    if (src / "previews").is_dir():
        shutil.copytree(src / "previews", lf / "contents/previews", dirs_exist_ok=True)
    write(lf / "contents/defaults", f"""[kdeglobals][KDE]
widgetStyle=kvantum

[kdeglobals][General]
ColorScheme=SUDOSOC-{t['id']}

[kdeglobals][Icons]
Theme=SUDOSOC

[kdeglobals][Sounds]
Theme=sudosoc

[plasmarc][Theme]
name=sudosoc

[Wallpaper]
Image=SUDOSOC-{wall}

[kcminputrc][Mouse]
cursorTheme=SUDOSOC-Blade

[kwinrc][org.kde.kdecoration2]
library=org.kde.kwin.aurorae
theme=__aurorae__svg__SUDOSOC

[ksplashrc][KSplash]
Engine=KSplashQML
Theme=com.sudosoc.arch
""")

    # the launcher
    ap = root / "plasma/plasmoids/com.sudosoc.launcher"
    write(ap / "metadata.json", meta(
        "com.sudosoc.launcher", "SUDOSOC Launcher", "Plasma/Applet",
        plugin={"Icon": "sudosoc", "Category": "Application Launchers",
                "Description": "Linux, Windows and Android applications in one menu"},
        **{"X-Plasma-API-Minimum-Version": "6.0", "X-Plasma-Provides": ["org.kde.plasma.launchermenu"]}))
    common(src, ap / "contents/ui", c, ())
    for f in [*(src / "launcher").glob("*.qml"), *(src / "launcher").glob("*.js")]:
        shutil.copy(f, ap / "contents/ui")
    (ap / "contents/config").mkdir(parents=True, exist_ok=True)
    shutil.copy(src / "launcher/config/main.xml", ap / "contents/config")
    write(ap / "contents/images/mark.svg", mark_svg(c, 512))
    write(ap / "contents/images/wordmark.svg", word_svg(c))

    # the end of the dock
    da = root / "plasma/plasmoids/com.sudosoc.dockadd"
    write(da / "metadata.json", meta(
        "com.sudosoc.dockadd", "Change the dock", "Plasma/Applet",
        plugin={"Icon": "preferences-desktop-taskbar", "Category": "Windows and Tasks", "Description": "Adds programs, folders and actions to the dock"},
        **{"X-Plasma-API-Minimum-Version": "6.0"}))
    common(src, da / "contents/ui", c, ())
    for f in (src / "dockadd").glob("*.qml"):
        shutil.copy(f, da / "contents/ui")

    # the drawer: every program, out of the dock
    dr = root / "plasma/plasmoids/com.sudosoc.drawer"
    write(dr / "metadata.json", meta(
        "com.sudosoc.drawer", "Programs", "Plasma/Applet",
        plugin={"Icon": "applications-all", "Category": "Application Launchers", "Description": "Stretches the dock into every program, in folders"},
        **{"X-Plasma-API-Minimum-Version": "6.0"}))
    common(src, dr / "contents/ui", c, ())
    for f in [*(src / "drawer").glob("*.qml"), *(src / "drawer").glob("*.js")]:
        shutil.copy(f, dr / "contents/ui")
    (dr / "contents/config").mkdir(parents=True, exist_ok=True)
    shutil.copy(src / "drawer/config/main.xml", dr / "contents/config")

    # the lamp on the bar
    la = root / "plasma/plasmoids/com.sudosoc.bar"
    write(la / "metadata.json", meta(
        "com.sudosoc.bar", "Locked or lab", "Plasma/Applet",
        plugin={"Icon": "preferences-security", "Category": "System Information", "Description": "Says which mode the system is in and switches it, with the scope, the address, updates and load"},
        **{"X-Plasma-API-Minimum-Version": "6.0"}))
    common(src, la / "contents/ui", c, ())
    shutil.copy(src / "bar/main.qml", la / "contents/ui")
    (la / "contents/config").mkdir(parents=True, exist_ok=True)
    shutil.copy(src / "bar/config/main.xml", la / "contents/config")

    # what stands beside the lamp: the control centre and the notifications
    for n, name, icon, about in (("control", "Control centre", "sudosoc-glyph-sliders", "Network, sound, light, power and protection in one place"),
                                 ("notes", "Notification centre", "sudosoc-glyph-bell", "What programs said, the month, and do not disturb"),
                                 ("running", "What is running", "preferences-system-windows", "Every open window on the bar, and the ones that were put away")):
        w = root / f"plasma/plasmoids/com.sudosoc.{n}"
        write(w / "metadata.json", meta(f"com.sudosoc.{n}", name, "Plasma/Applet", plugin={"Icon": icon, "Category": "System Information", "Description": about}, **{"X-Plasma-API-Minimum-Version": "6.0"}))
        common(src, w / "contents/ui", c, ())
        for f in [*(src / n).glob("*.qml"), *(src / n).glob("*.js")]:
            shutil.copy(f, w / "contents/ui")
        (w / "contents/config").mkdir(parents=True, exist_ok=True)
        shutil.copy(src / n / "config/main.xml", w / "contents/config")

    # the login screen
    sd = root / "sddm/themes/sudosoc"
    door(src, sd, c)
    own = Path("/etc/sudosoc/login.json")       # what was chosen for it in Settings
    if own.exists():
        write(sd / "Look.qml", "import QtQml\nQtObject { readonly property string json: " + json.dumps(json.dumps(json.loads(own.read_text()))) + " }\n")
    for f in (src / "sddm").iterdir():
        shutil.copy(f, sd)
    write(sd / "theme.conf", "[General]\nbackground=background.jpg\n")
    picture(wall, sd / "background.jpg")

    # the mark, wherever an icon called "sudosoc" is asked for
    write(root / "icons/hicolor/scalable/apps/sudosoc.svg", mark_svg(c, 256))
    write(root / "sudosoc/logo.svg", mark_svg(c, 1024))
    write(root / "sudosoc/wordmark.svg", word_svg(c))


if __name__ == "__main__":
    main()
