#!/usr/bin/env python3
"""
The application style: menus, buttons, fields, tabs, scroll bars.

A colour scheme only repaints Breeze. This replaces the shapes, which is
what makes a right-click menu here look like it belongs to this system.

  gen_kvantum.py <palette.json> <outdir>
"""
import sys
from pathlib import Path
from core import FORM, load, mix, write
from nine import Sheet


def svg(c):
    s = Sheet()
    bg, sf, s2, bd = c["bg"], c["surface"], c["surface2"], c["border"]
    tx, mu, ac, dp, ln = c["text"], c["muted"], c["accent"], c["sel"], c["line"]
    view = mix(bg, sf, .35)
    hov, rb, chosen = c["near"], FORM["rb"], mix(ln, dp, .35)
    # buttons, command and tool
    for name, quiet in (("button", False), ("tbutton", True)):
        s.box(f"{name}-normal", 10, None if quiet else s2, None if quiet else bd, rb)
        s.box(f"{name}-focused", 10, hov, ln if not quiet else bd, rb)
        s.box(f"{name}-pressed", 10, mix(ac, bg, .25), ln, rb)
        s.box(f"{name}-toggled", 10, ac if not quiet else dp, ln, rb)
    for n in ("button", "flat-button"):          # Kvantum brings a mark of its own for the corner when there is none
        s.element(f"{n}-default-indicator", 8, 8, "")
    # fields
    s.box("lineedit-normal", 10, view, mix(bd, sf, .2), rb)
    s.box("lineedit-focused", 10, view, ln, rb)
    # frames
    s.box("common-normal", 10, None, mix(bd, sf, .45), rb)
    s.box("common-focused", 10, None, mix(bd, sf, .15), rb)
    s.box("group-normal", FORM["rc"], mix(sf, s2, .45), mix(bd, sf, .5), FORM["rc"])
    s.box("tabframe-normal", 10, None, mix(bd, sf, .45), rb)
    # menus and tips: a step lighter than any window, so that a menu is
    # always seen to lie on top
    menu = mix(sf, s2, .55)
    s.box("menu-normal", 14, menu, c["rim"], FORM["rc"])
    sh = 6
    for part in ("top", "bottom", "left", "right"):
        s.element(f"menu-shadow-hint-{part}", sh, sh, "")
        s.element(f"tooltip-shadow-hint-{part}", sh, sh, "")
    for n in ("menu", "tooltip"):
        s.box(f"{n}-shadow", 20 if n == "menu" else 16, menu if n == "menu" else mix(bg, sf, .55), c["rim"],
              FORM["rc"] if n == "menu" else rb, center=f"{n}-shadow-center")
    s.box("tooltip-normal", 10, mix(bg, sf, .55), c["rim"], rb)
    # what is chosen is red, everywhere
    for st, f in (("focused", dp), ("pressed", mix(dp, bg, .25)), ("toggled", dp), ("normal", None)):
        s.box(f"menuitem-{st}", 9, f, chosen if f else None, 8)
        s.box(f"menubaritem-{st}", 9, f and (hov if st == "focused" else f), None, 8)
    sl = c["sel"]
    s.box("itemview-focused", 8, mix(sf, hov, .8), None, 7)
    s.box("itemview-pressed", 8, sl, chosen, 7)
    s.box("itemview-toggled", 8, sl, chosen, 7)
    s.box("itemview-normal", 8, None, None, 0)
    # tabs: the chosen one is a red pill
    for p in ("tab", "floating-tab"):
        s.box(f"{p}-normal", 10, None, None, 0)
        s.box(f"{p}-focused", 10, mix(sf, hov, .8), None, rb)
        s.box(f"{p}-toggled", 10, dp, chosen, rb)
    s.element("tab-tear", 8, 8, f'<rect x="3" width="2" height="8" fill="{ln}"/>')
    s.box("header-normal", 2, mix(sf, bg, .35), None, 0, edge={"bottom": (bd, 1)})
    s.element("header-separator", 1, 20, f'<rect width="1" height="20" fill="{mix(bd, sf, .3)}"/>')
    # progress and sliders
    groove = mix(s2, tx, .14)
    s.box("progress-normal", 4, groove, None, 4)
    s.box("progress-pattern-normal", 4, ac, None, 4)
    s.box("progress-pattern-disabled", 4, bd, None, 4)
    s.box("slider-normal", 3, groove, None, 3)
    s.box("slider-toggled", 3, ac, None, 3)
    for st, f in (("normal", "#F4F1EA"), ("focused", "#FFFFFF"), ("pressed", "#FFFFFF"), ("disabled", mu)):
        s.element(f"slidercursor-{st}", 18, 18, f'<circle cx="9" cy="9" r="8" fill="{f}" stroke="{ac}"/>')
    s.element("dial", 60, 60, f'<circle cx="30" cy="30" r="27" fill="{s2}" stroke="{bd}" stroke-width="2"/>')
    s.element("dial-handle", 10, 10, f'<path d="M5,0 L10,5 L5,10 L0,5 Z" fill="{ln}"/>')
    s.element("dial-notches", 60, 60, f'<circle cx="30" cy="30" r="29" fill="none" stroke="{bd}"/>')
    # scroll bars: wide enough to hit without aiming, a track that shows how
    # far there is to go, and a handle that lights up under the pointer
    for st, f in (("normal", mix(bd, mu, .45)), ("focused", mix(mu, tx, .3)), ("pressed", ln)):
        for n in ("scrollbarslider", "ss"):
            s.box(f"{n}-{st}", 6, f, None, 4)
        s.element(f"grip-{st}", 12, 12, "")
    s.box("scrollbargroove-normal", 4, None, None, 0)
    s.box("toolbar-normal", 4, None, None, 0, edge={"bottom": (mix(bd, sf, .45), 1)})
    s.element("toolbar-handle", 6, 20, f'<path d="M2,2 V18 M5,2 V18" stroke="{bd}"/>')
    s.element("toolbar-separator", 6, 20, f'<path d="M4,3 L2,17" stroke="{bd}"/>')
    for st, f in (("normal", bd), ("focused", ln), ("pressed", ln)):
        s.element(f"splitter-grip-{st}", 4, 24, f'<path d="M3,2 L1,22" stroke="{f}" stroke-width="1.4"/>')
    s.element("splitter-normal", 4, 24, "")
    # check and radio
    sq = "M5,.5 H11 A4.5,4.5 0 0 1 15.5,5 V11 A4.5,4.5 0 0 1 11,15.5 H5 A4.5,4.5 0 0 1 .5,11 V5 A4.5,4.5 0 0 1 5,.5 Z"
    di = "M8,.5 A7.5,7.5 0 0 1 8,15.5 A7.5,7.5 0 0 1 8,.5 Z"
    for st, line_ in (("normal", mu), ("focused", ln), ("pressed", ln)):
        s.element(f"checkbox-{st}", 16, 16, f'<path d="{sq}" fill="{view}" stroke="{line_}"/>')
        s.element(f"radio-{st}", 16, 16, f'<path d="{di}" fill="{view}" stroke="{line_}"/>')
        f = ac if st == "normal" else mix(ac, ln, .5)
        tick = '<path d="M4,8.2 L7,11.2 L12.4,4.6" fill="none" stroke="#F4F1EA" stroke-width="2"/>'
        s.element(f"checkbox-checked-{st}", 16, 16, f'<path d="{sq}" fill="{f}" stroke="{ln}"/>{tick}')
        s.element(f"checkbox-tristate-{st}", 16, 16,
                  f'<path d="{sq}" fill="{f}" stroke="{ln}"/><path d="M4,8 H12" stroke="#F4F1EA" stroke-width="2"/>')
        s.element(f"radio-checked-{st}", 16, 16,
                  f'<path d="{di}" fill="{f}" stroke="{ln}"/><path d="M8,5 A3,3 0 0 1 8,11 A3,3 0 0 1 8,5 Z" fill="#F4F1EA"/>')
        for k, off, on, half in (("checkbox", None, None, None),):
            s.element(f"menuitem-checkbox-{st}", 16, 16, f'<path d="{sq}" fill="none" stroke="{line_}"/>')
            s.element(f"menuitem-checkbox-checked-{st}", 16, 16, f'<path d="{sq}" fill="{f}" stroke="{ln}"/>{tick}')
            s.element(f"menuitem-radio-{st}", 16, 16, f'<path d="{di}" fill="none" stroke="{line_}"/>')
            s.element(f"menuitem-radio-checked-{st}", 16, 16,
                      f'<path d="{di}" fill="{f}" stroke="{ln}"/><path d="M8,5 A3,3 0 0 1 8,11 A3,3 0 0 1 8,5 Z" fill="#F4F1EA"/>')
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
scroll_width=10
scroll_min_extent=64
scroll_arrows=false
scrollbar_in_view=false
transient_scrollbar=false
combo_as_lineedit=false
combo_menu=true
inline_spin_indicators=true
vertical_spin_indicators=false
slider_width=6
slider_handle_width=18
slider_handle_length=18
tickless_slider_handle_size=18
check_size=16
toolbar_icon_size=20
small_icon_size=16
large_icon_size=32
layout_spacing=6
layout_margin=8
submenu_overlap=0
animate_states=true
translucent_windows=true
reduce_window_opacity={round(100 - 100 * FORM["pane"])}
reduce_menu_opacity=10
blurring=true
popup_blurring=true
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
transparent_dolphin_view=true
transparent_menutitle=true
blur_translucent=true
middle_click_scroll=false
iconless_pushbutton=false
iconless_menu=false
normal_default_pushbutton=true
single_top_toolbar=true
centered_forms=false

[PanelButtonCommand]
frame=true
frame.element=button
{fr(10)}interior=true
interior.element=button
indicator.size=10
indicator.element=arrow
text.normal.color={tx}
text.focus.color={c['onhover']}
text.press.color=#FFFFFF
text.toggle.color=#FFFFFF
text.disabled.color={dis}
text.shadow=0
{tm(0, 3)}text.iconspacing=6
min_width=+0.3font
min_height=+0.4font

[PanelButtonTool]
{P}frame.element=tbutton
interior.element=tbutton
{fr(10)}{tm(0, 0)}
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
{fr(10)}{tm(0, 0)}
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
{fr(4)}
[LineEdit]
{P}frame.element=lineedit
interior.element=lineedit
{fr(10)}{tm(0, 0)}min_height=+0.4font

[ComboBox]
{P}{fr(10)}{tm(0, 2)}min_height=+0.2font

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
{fr(10)}{tm(0, 6)}text.toggle.color={c['seltext']}
text.normal.color={mu}
min_height=2.2font

[TabFrame]
{P}interior=false
frame.element=tabframe
{fr(4)}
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
{fr(3)}
[SliderCursor]
{P}frame=false
interior.element=slidercursor

[Progressbar]
{P}frame.element=progress
interior.element=progress
{fr(4)}{tm(0, 0)}text.bold=true

[ProgressbarContents]
{P}frame.element=progress-pattern
interior.element=progress-pattern
{fr(4)}
[ItemView]
{P}frame.element=itemview
interior.element=itemview
{fr(8)}{tm(0, 0)}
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
{fr(6)}indicator.element=grip
indicator.size=10

[ScrollbarTransientSlider]
{P}frame.element=ss
interior.element=ss
{fr(4)}
[ScrollbarGroove]
{P}frame.element=scrollbargroove
interior.element=scrollbargroove
{fr(4)}
[Menu]
{P}frame.element=menu
interior.element=menu
{fr(14)}
[MenuItem]
{P}frame.element=menuitem
interior.element=menuitem
indicator.element=menuitem
{fr(9)}{tm(0, 4)}text.focus.color={c['seltext']}
text.iconspacing=10
min_height=1.9font

[MenuBar]
{P}frame=false
interior=false

[MenuBarItem]
{P}frame.element=menubaritem
interior.element=menubaritem
{fr(9)}{tm(0, 2)}text.focus.color={c['onhover']}
[TitleBar]
{P}frame=false
interior.element=titlebar
indicator.element=mdi
indicator.size=12
text.bold=true

[GroupBox]
{P}frame.element=group
interior.element=group
{fr(14)}{tm(2, 2)}text.bold=true

[ToolTip]
{P}frame.element=tooltip
interior.element=tooltip
{fr(10)}{tm(0, 0)}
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
