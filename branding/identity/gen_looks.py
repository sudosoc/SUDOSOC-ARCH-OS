#!/usr/bin/env python3
"""The theme for programs that draw themselves: gen_looks.py THEME.json FOLDER

gecko.json      Firefox and Thunderbird: windows, menus and tabs
gecko.css       the same two: their own pages, and the shape of buttons
                Both are read by sudosoc.cfg beside each program.
libreoffice.xcd its icons, for a dark or a light window
gimp.css        GIMP's own theme with these colours
obs.ovt         a variant of the theme OBS Studio comes with
"""
import json
import sys
from pathlib import Path

from core import load, mix


def gecko(t):
    c = t["colors"]
    field, hover = c["surface"], mix(c["surface2"], c["text"], .08)
    return {"colors": {
        "frame": c["bg"], "frame_inactive": c["bg"], "tab_background_text": c["muted"], "tab_text": c["text"], "tab_selected": c["surface2"], "tab_line": c["line"], "tab_loading": c["line"],
        "toolbar": c["surface"], "toolbar_text": c["text"], "icons": c["text"], "icons_attention": c["line"],
        "toolbar_field": c["bg"], "toolbar_field_text": c["text"], "toolbar_field_border": c["border"], "toolbar_field_focus": c["bg"], "toolbar_field_text_focus": c["text"],
        "toolbar_field_border_focus": c["line"], "toolbar_field_highlight": c["deep"], "toolbar_field_highlight_text": "#FFFFFF" if t["dark"] else c["text"],
        "toolbar_top_separator": c["bg"], "toolbar_bottom_separator": c["border"], "toolbar_vertical_separator": c["border"],
        "button_background_hover": hover, "button_background_active": c["deep"],
        "popup": field, "popup_text": c["text"], "popup_border": c["border"], "popup_highlight": c["deep"], "popup_highlight_text": "#FFFFFF" if t["dark"] else c["text"],
        "sidebar": c["surface"], "sidebar_text": c["text"], "sidebar_border": c["border"], "sidebar_highlight": c["deep"], "sidebar_highlight_text": "#FFFFFF" if t["dark"] else c["text"],
        "ntp_background": c["bg"], "ntp_card_background": c["surface2"], "ntp_text": c["text"]},
        "properties": {"color_scheme": "dark" if t["dark"] else "light", "content_color_scheme": "auto"}}


def gecko_css(t):
    c = t["colors"]
    v = {"--color-accent-primary": c["accent"], "--color-accent-primary-hover": c["line"], "--color-accent-primary-active": c["deep"], "--color-accent-primary-selected": c["accent"],
         "--button-text-color-primary": "#FFFFFF", "--focus-outline-color": c["line"], "--link-color": c["link"], "--link-color-hover": c["link"], "--link-color-active": c["link"],
         "--border-radius-xsmall": "0px", "--border-radius-small": "0px", "--border-radius-medium": "0px", "--border-radius-large": "0px",
         "--button-border-radius": "0px", "--toolbarbutton-border-radius": "0px", "--tab-border-radius": "0px", "--urlbar-border-radius": "0px",
         "--panel-border-radius": "0px", "--menu-border-radius": "0px", "--popup-border-radius": "0px"}
    body = "".join(f"  {k}: {x} !important;\n" for k, x in v.items())
    # Pages of the program itself, never a page from the web.
    return ("/* Made by sudosoc-theme from the theme in use. */\n"
            '@-moz-document url-prefix("about:"), url-prefix("chrome:"), url-prefix("moz-extension:") {\n:root, :host {\n' + body + "}\n}\n")


def libreoffice(t):
    # No line breaks inside: LibreOffice reads them as part of the values.
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<oor:data xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
            'xmlns:oor="http://openoffice.org/2001/registry"><dependency file="main"/><oor:component-data oor:package="org.openoffice.Office" oor:name="Common"><node oor:name="Misc">'
            f'<prop oor:name="SymbolStyle"><value>{"breeze_dark" if t["dark"] else "breeze"}</value></prop>'
            '<prop oor:name="ShowTipOfTheDay"><value>false</value></prop></node></oor:component-data>'
            # Its own welcome window, on the first start and after a new version.
            '<oor:component-data oor:package="org.openoffice" oor:name="Setup"><node oor:name="Product"><prop oor:name="WhatsNew"><value>false</value></prop>'
            '<prop oor:name="WhatsNewDialog"><value>false</value></prop></node></oor:component-data></oor:data>\n')


def gimp(t):
    c = t["colors"]
    v = {"fg-color": c["text"], "bg-color": c["surface"], "border-color": c["border"], "dimmed-fg-color": c["muted"], "disabled-fg-color": c["muted"],
         "disabled-button-color": mix(c["surface"], c["muted"], .5), "hover-color": c["border"], "widget-bg-color": c["bg"], "selected-color": c["deep"],
         "extreme-bg-color": c["bg"], "extreme-selected-color": c["surface2"], "strong-border-color": c["border"], "stronger-border-color": mix(c["border"], c["text"], .15),
         "edge-border-color": c["bg"], "scrollbar-slider-color": c["muted"], "scrollbar-trough-color": c["surface"], "ruler-color": f"alpha({c['bg']},0.3)"}
    return ("/* Made by sudosoc-theme from the theme in use. */\n" + "".join(f"@define-color {k} {x};\n" for k, x in v.items())
            + f'@import url("../Default/common-{"dark" if t["dark"] else "light"}.css");\n')


def obs(t):
    c, text = t["colors"], t["colors"]["text"]
    g = [mix(c["border"], text, .25), mix(c["border"], text, .12), c["border"], mix(c["surface2"], c["border"], .5), c["surface2"], c["surface"], c["bg"], c["bg"]]
    v = {**{f"grey{i + 1}": x for i, x in enumerate(g)}, "primary": c["deep"], "primary_light": mix(c["deep"], "#FFFFFF", .12), "primary_lighter": c["line"],
         "primary_dark": c["deep"], "primary_darker": c["bg"], "text": text, "text_light": text, "text_muted": c["muted"], "text_inactive": text,
         "border_radius": "0px", "border_radius_small": "0px", "border_radius_large": "0px", "border_color": c["border"], "input_border_focus": c["line"],
         "tab_border_selected": c["line"], "palette_link": c["link"], "palette_linkVisited": c["link"], "bg_preview": c["bg"]}
    return ("@OBSThemeMeta {\n    name: 'SUDOSOC';\n    id: 'com.sudosoc.obs';\n    extends: 'com.obsproject.Yami';\n    author: 'SUDOSOC';\n"
            f"    dark: '{'true' if t['dark'] else 'false'}';\n}}\n\n@OBSThemeVars {{\n" + "".join(f"    --{k}: {x};\n" for k, x in v.items()) + "}\n")


def main():
    t, to = load(sys.argv[1]), Path(sys.argv[2])
    to.mkdir(parents=True, exist_ok=True)
    (to / "gecko.json").write_text(json.dumps(gecko(t), indent=1) + "\n")
    for name, make in (("gecko.css", gecko_css), ("libreoffice.xcd", libreoffice), ("gimp.css", gimp), ("obs.ovt", obs)):
        (to / name).write_text(make(t))


if __name__ == "__main__":
    main()
