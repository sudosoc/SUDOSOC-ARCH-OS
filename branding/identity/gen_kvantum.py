#!/usr/bin/env python3
"""
The application style: menus, buttons, fields, tabs, scroll bars.

A colour scheme only repaints Breeze. This replaces the shapes, which is
what makes a right-click menu here look like it belongs to this system.

  gen_kvantum.py <palette.json> <outdir>
"""
import sys
from pathlib import Path
from core import load, mix, write
from nine import Sheet


def svg(c):
    s = Sheet()
    bg, sf, s2, bd = c["bg"], c["surface"], c["surface2"], c["border"]
    tx, mu, ac, dp, ln = c["text"], c["muted"], c["accent"], c["sel"], c["line"]
    view = mix(bg, sf, .35)
    hov = mix(s2, tx, .08)
    # buttons, command and tool
    for name, quiet in (("button", False), ("tbutton", True)):
        s.box(f"{name}-normal", 7, None if quiet else s2, None if quiet else bd, 6)
        s.box(f"{name}-focused", 7, hov, ln if not quiet else bd, 6)
        s.box(f"{name}-pressed", 7, mix(ac, bg, .25), ln, 6)
        s.box(f"{name}-toggled", 7, ac if not quiet else dp, ln, 6)
    s.box("button-default", 7, s2, ln, 6)
    # fields
    s.box("lineedit-normal", 6, view, bd, 5, "br")
    s.box("lineedit-focused", 6, view, ln, 5, "br")
    # frames
    s.box("common-normal", 4, None, mix(bd, sf, .45), 0)
    s.box("common-focused", 4, None, mix(bd, sf, .15), 0)
    s.box("group-normal", 7, mix(sf, s2, .45), mix(bd, sf, .5), 6)
    s.box("tabframe-normal", 4, None, mix(bd, sf, .45), 0)
    # menus and tips: a step lighter than any window, so that a menu is
    # always seen to lie on top
    menu = mix(sf, s2, .55)
    s.box("menu-normal", 10, menu, mix(bd, c["muted"], .22), 9, edge={"cut": (ln, 1)})
    sh = 6
    for part in ("top", "bottom", "left", "right"):
        s.element(f"menu-shadow-hint-{part}", sh, sh, "")
        s.element(f"tooltip-shadow-hint-{part}", sh, sh, "")
    for n in ("menu", "tooltip"):
        s.box(f"{n}-shadow", 14 if n == "menu" else 12, menu if n == "menu" else mix(bg, sf, .55), bd,
              9 if n == "menu" else 5, center=f"{n}-shadow-center", edge={"cut": (ln, 1)})
    s.box("tooltip-normal", 6, mix(bg, sf, .55), bd, 5, edge={"cut": (ln, 1)})
    # selection: blue ground, red edge
    red = {"left": (ln, 3)}
    for st, f in (("focused", dp), ("pressed", mix(dp, bg, .25)), ("toggled", dp), ("normal", None)):
        s.box(f"menuitem-{st}", 5, f, None, 5, "br", edge=red if f else None)
        s.box(f"menubaritem-{st}", 5, f, None, 4, "br",
              edge={"bottom": (ln, 2)} if f else None)
    sl = c["sel"]
    s.box("itemview-focused", 4, mix(sf, sl, .42), None, 0)
    s.box("itemview-pressed", 4, sl, None, 4, "br", edge=red)
    s.box("itemview-toggled", 4, sl, None, 4, "br", edge=red)
    s.box("itemview-normal", 4, None, None, 0)
    # tabs: a line, not a box
    for p in ("tab", "floating-tab"):
        s.box(f"{p}-normal", 4, None, None, 0, edge={"bottom": (mix(bd, sf, .3), 1)})
        s.box(f"{p}-focused", 4, mix(sf, s2, .8), None, 0, edge={"bottom": (mu, 2)})
        s.box(f"{p}-toggled", 4, s2, None, 0, edge={"bottom": (ln, 2)})
    s.element("tab-tear", 8, 8, f'<rect x="3" width="2" height="8" fill="{ln}"/>')
    s.box("header-normal", 2, mix(sf, bg, .35), None, 0, edge={"bottom": (bd, 1)})
    s.element("header-separator", 1, 20, f'<rect width="1" height="20" fill="{mix(bd, sf, .3)}"/>')
    # progress and sliders: slanted ends, like the slash
    s.box("progress-normal", 3, view, bd, 0)
    s.box("progress-pattern-normal", 3, ac, ln, 0, edge={"right": (tx, 2)})
    s.box("progress-pattern-disabled", 3, bd, None, 0)
    s.box("slider-normal", 2, bd, None, 0)
    s.box("slider-toggled", 2, ln, None, 0)
    for st, f in (("normal", tx), ("focused", c['seltext']), ("pressed", ln), ("disabled", mu)):
        s.element(f"slidercursor-{st}", 16, 16,
                  f'<path d="M6,0 H14 L10,16 H2 Z" fill="{f}" stroke="{bg}" stroke-width="1"/>')
    s.element("dial", 60, 60, f'<circle cx="30" cy="30" r="27" fill="{s2}" stroke="{bd}" stroke-width="2"/>')
    s.element("dial-handle", 10, 10, f'<path d="M5,0 L10,5 L5,10 L0,5 Z" fill="{ln}"/>')
    s.element("dial-notches", 60, 60, f'<circle cx="30" cy="30" r="29" fill="none" stroke="{bd}"/>')
    # scroll bars: wide enough to hit without aiming, a track that shows how
    # far there is to go, and a handle that lights up under the pointer
    track = mix(bg, s2, .55)
    for st, f in (("normal", mix(bd, mu, .45)), ("focused", mix(mu, tx, .3)), ("pressed", ln)):
        for n in ("scrollbarslider", "ss"):
            s.box(f"{n}-{st}", 5, f, None, 0, edge={"left": (track, 3), "right": (track, 3)})
        s.element(f"grip-{st}", 12, 12, "")
    s.box("scrollbargroove-normal", 3, track, None, 0)
    s.box("toolbar-normal", 4, None, None, 0, edge={"bottom": (mix(bd, sf, .45), 1)})
    s.element("toolbar-handle", 6, 20, f'<path d="M2,2 V18 M5,2 V18" stroke="{bd}"/>')
    s.element("toolbar-separator", 6, 20, f'<path d="M4,3 L2,17" stroke="{bd}"/>')
    for st, f in (("normal", bd), ("focused", ln), ("pressed", ln)):
        s.element(f"splitter-grip-{st}", 4, 24, f'<path d="M3,2 L1,22" stroke="{f}" stroke-width="1.4"/>')
    s.element("splitter-normal", 4, 24, "")
    # check and radio
    sq = "M4,.5 H15.5 V12 L12,15.5 H.5 V4 Z"
    di = "M8,.8 L15.2,8 L8,15.2 L.8,8 Z"
    for st, line_ in (("normal", mu), ("focused", ln), ("pressed", ln)):
        s.element(f"checkbox-{st}", 16, 16, f'<path d="{sq}" fill="{view}" stroke="{line_}"/>')
        s.element(f"radio-{st}", 16, 16, f'<path d="{di}" fill="{view}" stroke="{line_}"/>')
        f = ac if st == "normal" else mix(ac, ln, .5)
        tick = '<path d="M4,8.2 L7,11.2 L12.4,4.6" fill="none" stroke="#F4F1EA" stroke-width="2"/>'
        s.element(f"checkbox-checked-{st}", 16, 16, f'<path d="{sq}" fill="{f}" stroke="{ln}"/>{tick}')
        s.element(f"checkbox-tristate-{st}", 16, 16,
                  f'<path d="{sq}" fill="{f}" stroke="{ln}"/><path d="M4,8 H12" stroke="#F4F1EA" stroke-width="2"/>')
        s.element(f"radio-checked-{st}", 16, 16,
                  f'<path d="{di}" fill="{f}" stroke="{ln}"/><path d="M8,5 L11,8 L8,11 L5,8 Z" fill="#F4F1EA"/>')
        for k, off, on, half in (("checkbox", None, None, None),):
            s.element(f"menuitem-checkbox-{st}", 16, 16, f'<path d="{sq}" fill="none" stroke="{line_}"/>')
            s.element(f"menuitem-checkbox-checked-{st}", 16, 16, f'<path d="{sq}" fill="{f}" stroke="{ln}"/>{tick}')
            s.element(f"menuitem-radio-{st}", 16, 16, f'<path d="{di}" fill="none" stroke="{line_}"/>')
            s.element(f"menuitem-radio-checked-{st}", 16, 16,
                      f'<path d="{di}" fill="{f}" stroke="{ln}"/><path d="M8,5 L11,8 L8,11 L5,8 Z" fill="#F4F1EA"/>')
    s.element("menuitem-separator", 60, 5,
              f'<rect y="2" width="60" height="1" fill="{mix(bd, sf, .3)}"/>')
    s.element("menuitem-tearoff-normal", 60, 6, f'<path d="M0,3 H60" stroke="{bd}" stroke-dasharray="4 4"/>')
    s.element("menuitem-tearoff-focused", 60, 6, f'<path d="M0,3 H60" stroke="{ln}" stroke-dasharray="4 4"/>')
    # arrows
    A = {"down": "M1,4 L6,9 L11,4", "up": "M1,8 L6,3 L11,8",
         "left": "M8,1 L3,6 L8,11", "right": "M4,1 L9,6 L4,11",
         "plus": "M6,1 V11 M1,6 H11", "minus": "M1,6 H11"}
    for st, f in (("normal", mu), ("focused", tx), ("pressed", c['seltext']),
                  ("toggled", tx), ("disabled", bd)):
        for n, d in A.items():
            for pre in ("arrow", "menuitem-arrow"):
                s.element(f"{pre}-{n}-{st}", 12, 12,
                          f'<path d="{d}" fill="none" stroke="{f}" stroke-width="1.7"/>')
        for n in ("left", "right"):
            s.element(f"menuitem-{n}-{st}", 12, 12,
                      f'<path d="{A[n]}" fill="none" stroke="{f}" stroke-width="1.7"/>')
        for n, d in (("close", "M2,2 L10,10 M10,2 L2,10"), ("maximize", "M2,2 H10 V10 H2 Z"),
                     ("minimize", "M2,10 H10"), ("restore", "M2,4 H8 V10 H2 Z M4,4 V2 H10 V8 H8"),
                     ("shade", "M2,8 L6,4 L10,8"), ("menu", "M2,3 H10 M2,6 H10 M2,9 H10")):
            s.element(f"mdi-{n}-{st}", 12, 12, f'<path d="{d}" fill="none" stroke="{f}" stroke-width="1.5"/>')
    s.element("resize-grip-normal", 13, 13, f'<path d="M12,3 L3,12 M12,8 L8,12" stroke="{mu}"/>')
    s.element("titlebar-normal", 30, 20, f'<rect width="30" height="20" fill="{sf}"/>')
    s.element("titlebar-focused", 30, 20, f'<rect width="30" height="20" fill="{s2}"/>')
    return s.svg()


def conf(c):
    tx, mu = c["text"], c["muted"]
    dis = mix(mu, c["surface"], .45)
    view = mix(c["bg"], c["surface"], .35)
    P = "inherits=PanelButtonCommand\n"

    def fr(n):
        return "".join(f"frame.{k}={n}\n" for k in ("top", "bottom", "left", "right"))

    def tm(v, h):
        return f"text.margin=1\ntext.margin.top={v}\ntext.margin.bottom={v}\ntext.margin.left={h}\ntext.margin.right={h}\n"
    return f"""[%General]
author=SUDOSOC
comment=SUDOSOC ARCH OS application style
x11drag=menubar_and_primary_toolbar
alt_mnemonic=true
left_tabs=true
attach_active_tab=false
mirror_doc_tabs=false
group_toolbar_buttons=false
toolbar_item_spacing=2
toolbar_interior_spacing=3
spread_progressbar=true
progressbar_thickness=8
composite=true
menu_shadow_depth=0
tooltip_shadow_depth=0
spread_menuitems=true
splitter_width=5
scroll_width=15
scroll_min_extent=64
scroll_arrows=false
scrollbar_in_view=false
transient_scrollbar=false
combo_as_lineedit=false
combo_menu=true
inline_spin_indicators=true
vertical_spin_indicators=false
slider_width=4
slider_handle_width=16
slider_handle_length=16
tickless_slider_handle_size=16
check_size=16
toolbar_icon_size=20
small_icon_size=16
large_icon_size=32
layout_spacing=6
layout_margin=8
submenu_overlap=0
animate_states=true
translucent_windows=false
fill_rubberband=true
tree_branch_line=true
menubar_mouse_tracking=true
menu_separator_height=7
click_behavior=0
dialog_button_layout=0
no_window_pattern=true
respect_DE=true

[GeneralColors]
window.color={c['surface']}
inactive.window.color={c['surface']}
base.color={view}
inactive.base.color={view}
alt.base.color={mix(view, tx, .025)}
button.color={c['surface2']}
light.color={mix(c['surface2'], tx, .14)}
mid.light.color={mix(c['surface2'], tx, .07)}
dark.color={mix(c['bg'], '#000000', .4)}
mid.color={c['border']}
shadow.color=#000000
highlight.color={c['sel']}
inactive.highlight.color={mix(c['sel'], c['surface'], .35)}
tooltip.base.color={c['bg']}
text.color={tx}
window.text.color={tx}
button.text.color={tx}
disabled.text.color={dis}
tooltip.text.color={tx}
highlight.text.color={c['seltext']}
inactive.highlight.text.color={c['seltext']}
link.color={c['link']}
link.visited.color={mix(c['link'], mu, .5)}
progress.indicator.text.color=#FFFFFF

[Hacks]
respect_darkness=true
transparent_ktitle_label=true
transparent_dolphin_view=false
transparent_menutitle=true
blur_translucent=false
middle_click_scroll=false
iconless_pushbutton=false
iconless_menu=false
normal_default_pushbutton=true
single_top_toolbar=true
centered_forms=false

[PanelButtonCommand]
frame=true
frame.element=button
{fr(7)}interior=true
interior.element=button
indicator.size=10
indicator.element=arrow
text.normal.color={tx}
text.focus.color={c['onhover']}
text.press.color=#FFFFFF
text.toggle.color=#FFFFFF
text.disabled.color={dis}
text.shadow=0
{tm(2, 5)}text.iconspacing=6
min_width=+0.3font
min_height=+0.4font

[PanelButtonTool]
{P}frame.element=tbutton
interior.element=tbutton
{fr(6)}{tm(1, 2)}
text.press.color={c['seltext']}
text.toggle.color={c['seltext']}
[ToolbarButton]
inherits=PanelButtonTool

[ToolbarComboBox]
{P}
[ToolbarLineEdit]
inherits=LineEdit

[Dock]
{P}frame=false
interior=false

[DockTitle]
{P}frame=false
interior=false
text.bold=true
text.focus.color={tx}
{tm(4, 4)}
[IndicatorSpinBox]
{P}frame.element=lineedit
interior.element=lineedit
{fr(6)}{tm(1, 2)}
[RadioButton]
{P}frame=false
interior=true
interior.element=radio
{tm(2, 3)}
text.focus.color={tx}
text.press.color={tx}
text.toggle.color={tx}
[CheckBox]
{P}frame=false
interior=true
interior.element=checkbox
{tm(2, 3)}
text.focus.color={tx}
text.press.color={tx}
text.toggle.color={tx}
[Focus]
{P}frame=false
interior=false

[GenericFrame]
{P}interior=false
frame.element=common
{fr(2)}
[LineEdit]
{P}frame.element=lineedit
interior.element=lineedit
{fr(6)}{tm(1, 3)}min_height=+0.4font

[ComboBox]
{P}{fr(6)}{tm(1, 4)}min_height=+0.2font

[DropDownButton]
{P}indicator.element=arrow-down
indicator.size=11

[IndicatorArrow]
{P}
[ToolboxTab]
{P}
[Tab]
{P}frame.element=tab
interior.element=tab
indicator.element=tab
{fr(4)}{tm(4, 10)}text.toggle.color={c['onhover']}
text.normal.color={mu}
min_height=2.2font

[TabFrame]
{P}interior=false
frame.element=tabframe
{fr(2)}
[TabBarFrame]
{P}frame=false
interior=false

[TreeExpander]
{P}frame=false
interior=false
indicator.size=9

[HeaderSection]
{P}frame.element=header
interior.element=header
{fr(2)}{tm(4, 6)}text.normal.color={mu}
text.focus.color={tx}
text.toggle.color={tx}

[SizeGrip]
{P}frame=false
interior=false
indicator.element=resize-grip
indicator.size=13

[Toolbar]
{P}interior=false
frame.element=toolbar
indicator.element=toolbar
indicator.size=6
{fr(4)}{tm(0, 0)}
[Slider]
{P}frame.element=slider
interior.element=slider
{fr(2)}
[SliderCursor]
{P}frame=false
interior.element=slidercursor

[Progressbar]
{P}frame.element=progress
interior.element=progress
{fr(2)}{tm(0, 0)}text.bold=true

[ProgressbarContents]
{P}frame.element=progress-pattern
interior.element=progress-pattern
{fr(2)}
[ItemView]
{P}frame.element=itemview
interior.element=itemview
{fr(4)}{tm(3, 3)}
text.normal.color={tx}
text.focus.color={tx}
text.press.color={c['seltext']}
text.toggle.color={c['seltext']}
[Splitter]
{P}frame=false
interior.element=splitter
indicator.element=splitter-grip
indicator.size=22

[Scrollbar]
{P}indicator.size=11

[ScrollbarSlider]
{P}frame.element=scrollbarslider
interior.element=scrollbarslider
{fr(5)}indicator.element=grip
indicator.size=10

[ScrollbarTransientSlider]
{P}frame.element=ss
interior=false
{fr(3)}
[ScrollbarGroove]
{P}frame.element=scrollbargroove
interior.element=scrollbargroove
{fr(2)}
[Menu]
{P}frame.element=menu
interior.element=menu
{fr(10)}
[MenuItem]
{P}frame.element=menuitem
interior.element=menuitem
indicator.element=menuitem
{fr(5)}{tm(2, 8)}text.focus.color={c['seltext']}
text.iconspacing=10
min_height=1.9font

[MenuBar]
{P}frame=false
interior=false

[MenuBarItem]
{P}frame.element=menubaritem
interior.element=menubaritem
{fr(4)}{tm(2, 6)}text.focus.color={c['seltext']}
[TitleBar]
{P}frame=false
interior.element=titlebar
indicator.element=mdi
indicator.size=12
text.bold=true

[GroupBox]
{P}frame.element=group
interior.element=group
{fr(7)}{tm(2, 2)}text.bold=true

[ToolTip]
{P}frame.element=tooltip
interior.element=tooltip
{fr(6)}{tm(1, 3)}
[StatusBar]
{P}frame=false
interior=false

[Window]
{P}frame=false
interior=false

[Dialog]
inherits=Window
"""


if __name__ == "__main__":
    t = load(sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] != "-" else None)
    out = Path(sys.argv[2])
    name = "SUDOSOC" if len(sys.argv) < 4 else sys.argv[3]
    write(out / name / f"{name}.svg", svg(t["colors"]))
    write(out / name / f"{name}.kvconfig", conf(t["colors"]))
