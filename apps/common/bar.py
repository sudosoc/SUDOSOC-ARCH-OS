#!/usr/bin/env python3
"""
sudosoc-bar - the bar along the top.

  sudosoc-bar                     how it is
  sudosoc-bar show PIECE...       word address vpn scope load updates menu seconds
                                  control notes running group here
  sudosoc-bar hide PIECE...
  sudosoc-bar set KEY=VALUE...    height=36            24 to 56 pixels
                                  stay=always|behind|auto
                                  look=solid|clear|adaptive
                                  float=yes|no
                                  clock=middle|right
                                  run=icons|names|pills|dots     how what is running looks
                                  only=all|away                  every window, or those put away
  sudosoc-bar reset

Pieces: control is the control centre and notes the notifications; without them
the tray shows its own. running is what is open; group puts the windows of one
program together, and here leaves out those of other workspaces. word is the mode's name beside the lamp; vpn the address while a VPN is
up, address the address always; menu the menus of the program in front.
"""
import json
import re
import sys
from pathlib import Path

sys.path[:0] = [str(p) for p in (Path("/usr/lib/sudosoc"), Path(__file__).resolve().parent) if p.is_dir()]
import dock  # noqa: E402

PIECES = {"word": True, "vpn": True, "address": False, "scope": False, "load": False, "updates": True}     # the widget's own
RUN = {"run": "icons", "only": "all", "group": True, "here": False}
RUNS = {"run": ("icons", "names", "pills", "dots"), "only": ("all", "away")}
STAY = dock.HIDE
LOOK = {"adaptive": "adaptive", "solid": "opaque", "clear": "translucent"}
FIRST = {"height": 36, "stay": "always", "look": "adaptive", "float": True, "clock": "middle", "menu": True, "seconds": False, "control": True, "notes": True, "running": True, **RUN, **PIECES}
# What each of ours says already, so the tray does not say it again.
COVERS = {"control": ["org.kde.plasma.volume", "org.kde.plasma.networkmanagement", "org.kde.plasma.bluetooth", "org.kde.plasma.battery", "org.kde.plasma.brightness"],
          "notes": ["org.kde.plasma.notifications"]}
# U is every bar that carries our menu, one for each screen; L the lamps on them.
FIND = """var U=[],L=[],R=[];for(var i=0;i<P.length;++i){if(P[i].widgets("com.sudosoc.launcher").length&&P[i].location=="top")U.push(P[i])}
for(var i=0;i<U.length;++i){var w=U[i].widgets("com.sudosoc.bar");for(var j=0;j<w.length;++j){w[j].currentConfigGroup=["General"];L.push(w[j])}w=U[i].widgets("com.sudosoc.running");for(var j=0;j<w.length;++j){w[j].currentConfigGroup=["General"];R.push(w[j])}}
function order(p){var a=p.widgets();a.sort(function(x,y){return x.index-y.index});return a}
"""


def shell(script):
    return dock.shell(FIND + script)


def state():
    """Everything above as a dictionary, or None without a bar."""
    o = shell("""if(U.length){var p=U[0],r={h:p.height,s:p.hiding,o:String(p.opacity),f:p.floating,m:p.widgets("org.kde.plasma.appmenu").length>0,l:L.length>0,ctl:p.widgets("com.sudosoc.control").length>0,nts:p.widgets("com.sudosoc.notes").length>0,rn:R.length>0};if(R.length){r.rs=String(R[0].readConfig("style","icons"));r.ro=String(R[0].readConfig("only","all"));r.rg=String(R[0].readConfig("group",true));r.rh=String(R[0].readConfig("here",false))}
var c=p.widgets("org.kde.plasma.digitalclock");if(c.length){c[0].currentConfigGroup=["Appearance"];r.sec=c[0].readConfig("showSeconds",1);
var a=order(p),at=-1,sp=0;for(var i=0;i<a.length;++i){if(a[i].type=="org.kde.plasma.digitalclock")at=sp;if(a[i].type=="org.kde.plasma.panelspacer")sp++}r.right=at>=sp&&sp>0}
if(L.length){""" + "".join(f'r.{k}=String(L[0].readConfig("{k}",{json.dumps(v)}));' for k, v in PIECES.items()) + """}print(JSON.stringify(r))}""")
    try:
        d = json.loads(o)
    except (TypeError, ValueError):
        return None
    back = {v: k for k, v in STAY.items()}
    return {"height": d["h"], "stay": back.get(d["s"], "always"), "look": {v: k for k, v in LOOK.items()}.get(d["o"], "adaptive"), "float": bool(d["f"]),
            "clock": "right" if d.get("right") else "middle", "menu": d["m"], "seconds": str(d.get("sec")) == "2", "lamp": d["l"], "control": d["ctl"], "notes": d["nts"], "running": d["rn"], "run": d.get("rs", "icons"), "only": d.get("ro", "all"), "group": d.get("rg", "true") == "true", "here": d.get("rh") == "true",
            **{k: d.get(k, str(v)).lower() == "true" for k, v in PIECES.items()}}


def change(**k):
    """Any of the keys of FIRST. True if the desktop took them all."""
    s = ""
    if "height" in k:
        s += f"U[i].height={max(24, min(56, int(k['height'])))};"
    if "stay" in k:
        s += f"U[i].hiding={json.dumps(STAY[k['stay']])};"
    if "look" in k:
        s += f"U[i].opacity={json.dumps(LOOK[k['look']])};"
    if "float" in k:
        s += f"U[i].floating={'true' if k['float'] else 'false'};"
    if "seconds" in k:
        s += f'var c=U[i].widgets("org.kde.plasma.digitalclock");if(c.length){{c[0].currentConfigGroup=["Appearance"];c[0].writeConfig("showSeconds",{2 if k["seconds"] else 0});c[0].reloadConfig()}}'
    if "menu" in k:
        s += 'var m=U[i].widgets("org.kde.plasma.appmenu");' + ('if(!m.length)U[i].addWidget("org.kde.plasma.appmenu");' if k["menu"] else "for(var j=0;j<m.length;++j)m[j].remove();")
    for x in (*COVERS, "running"):
        if x in k:
            s += f'var m=U[i].widgets("com.sudosoc.{x}");' + (f'if(!m.length)U[i].addWidget("com.sudosoc.{x}");' if k[x] else "for(var j=0;j<m.length;++j)m[j].remove();")
    mine = {{"run": "style"}.get(x, x): v for x, v in k.items() if x in RUN}
    own = {x: v for x, v in k.items() if x in PIECES}
    script = f"for(var i=0;i<U.length;++i){{{s}}}" if s else ""
    if own:
        script += "for(var i=0;i<L.length;++i){" + "".join(f'L[i].writeConfig("{x}",{"true" if v else "false"});' for x, v in own.items()) + "L[i].reloadConfig()}"
    if mine:
        # In a call of its own: a widget that is only now put there has no settings yet.
        put = "for(var i=0;i<R.length;++i){" + "".join(f'R[i].writeConfig("{x}",{json.dumps(v)});' for x, v in mine.items()) + "R[i].reloadConfig()}"
    ok = shell(script + 'if(U.length)print("ok")') == "ok"
    if ok and mine:
        ok = shell(put + 'print("ok")') == "ok"
    if ok and set(COVERS) & set(k):
        tray()
    return ok and (arrange(k.get("clock")) if {"menu", "clock", "running", *COVERS} & set(k) else True)


def tray():
    """The tray has what ours do not show. Taking a piece of Plasma out of it is
    what its own settings do: it stays known, and is not loaded."""
    s = state() or {}
    out, back = [x for k, l in COVERS.items() if s.get(k) for x in l], [x for k, l in COVERS.items() if not s.get(k) for x in l]
    return shell(f"""var H={json.dumps(out)},K={json.dumps(back)};function list(c,k){{var l=c.readConfig(k,[]);if(typeof l=="string")l=l?l.split(","):[];var n=[];for(var i=0;i<l.length;++i)n.push(String(l[i]));return n}}
for(var i=0;i<U.length;++i){{var t=U[i].widgets("org.kde.plasma.systemtray");
for(var j=0;j<t.length;++j){{var c=t[j];c.currentConfigGroup=["General"];
var e=list(c,"extraItems"),k=list(c,"knownItems"),h=list(c,"hiddenItems");
for(var n=0;n<H.length;++n)if(k.indexOf(H[n])<0)k.push(H[n]);
e=e.filter(function(x){{return H.indexOf(x)<0}});h=h.filter(function(x){{return H.indexOf(x)<0&&K.indexOf(x)<0}});
for(var n=0;n<K.length;++n)if(k.indexOf(K[n])>=0&&e.indexOf(K[n])<0)e.push(K[n]);
c.writeConfig("knownItems",k);c.writeConfig("extraItems",e);c.writeConfig("hiddenItems",h);c.reloadConfig()}}
var z=U[i].widgets("com.sudosoc.notes");for(var j=0;j<z.length;++j){{z[j].currentConfigGroup=["General"];z[j].writeConfig("popups",true);z[j].reloadConfig()}}}}if(U.length)print("ok")""") == "ok"


def arrange(clock=None):
    """Every piece in its place: our menu, the program's menus, a space, the
    clock in the middle, a space, the lamp, the tray, or the clock at the end.
    What the user added himself stays between the same neighbours. In a call of
    its own, because a new widget has no place until the call that made it ends."""
    return shell("""for(var i=0;i<U.length;++i){var a=order(U[i]),c=null,m=null,l=null,q=null,z=null,g=null,o=[],n=0,seen=0;
for(var j=0;j<a.length;++j){var t=a[j].type;if(t=="org.kde.plasma.digitalclock"&&!c){c=a[j];var right=seen>1}else if(t=="org.kde.plasma.appmenu"&&!m)m=a[j];else if(t=="com.sudosoc.bar"&&!l)l=a[j];else if(t=="com.sudosoc.control"&&!q)q=a[j];else if(t=="com.sudosoc.notes"&&!z)z=a[j];else if(t=="com.sudosoc.running"&&!g)g=a[j];else{o.push(a[j]);if(t=="org.kde.plasma.panelspacer")seen++}}
""" + ({"right": "right=true;", "middle": "right=false;"}.get(clock, "")) + """
function at(t,k){for(var j=0;j<o.length;++j)if(o[j].type==t&&!k--)return j;return -1}
if(m)o.splice(at("com.sudosoc.launcher",0)+1,0,m);
if(g)o.splice(at("com.sudosoc.launcher",0)+1,0,g);
if(l){n=at("org.kde.plasma.systemtray",0);o.splice(n<0?o.length:n,0,l)}
if(q){n=at("org.kde.plasma.systemtray",0);o.splice(n<0?o.length:n+1,0,q)}
if(z){n=at("com.sudosoc.control",0);n=n<0?at("org.kde.plasma.systemtray",0):n;o.splice(n<0?o.length:n+1,0,z)}
if(c){n=right?-1:at("org.kde.plasma.panelspacer",0);o.splice(n<0?o.length:n+1,0,c)}
for(var j=0;j<o.length;++j)if(o[j].index!=j)o[j].index=j}if(U.length)print("ok")""") == "ok"


def upgrade():
    """Put the lamp on a bar made by an earlier version, before the tray."""
    import os
    flag = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state")) / "sudosoc/bar-centres"
    if not flag.exists() and state() and change(control=True, notes=True):      # once: who takes them off has decided
        flag.parent.mkdir(parents=True, exist_ok=True)
        flag.write_text("1\n")
        # Until the next login Plasma still draws what is said, and would do it
        # where its bell was. Ours are at the top right, so its are too.
        import subprocess
        subprocess.run(["kwriteconfig6", "--notify", "--file", "plasmanotifyrc", "--group", "Notifications", "--key", "PopupPosition", "TopRight"], capture_output=True)
    flag = flag.with_name("bar-floats")            # once, since 0.14: glass that floats, as the dock does
    if not flag.exists() and change(float=True, height=36):
        flag.parent.mkdir(parents=True, exist_ok=True)
        flag.write_text("1\n")
    flag = flag.with_name("bar-runs")              # once, since 0.15: what is running has a place on it
    if not flag.exists() and change(running=True):
        flag.write_text("1\n")
    if shell('var n=0;for(var i=0;i<U.length;++i)if(!U[i].widgets("com.sudosoc.bar").length){U[i].addWidget("com.sudosoc.bar");n++}if(U.length)print(n?"new":"ok")') != "new":
        return True
    return arrange()


def main(a):
    cmd, rest = (a[0] if a else "list"), a[1:]
    if cmd in ("-h", "--help", "help"):
        print(__doc__.strip())
        return 0
    s = state()
    if s is None:
        print("There is no bar, or the desktop is not running.", file=sys.stderr)
        return 1
    if cmd == "list":
        for k, v in s.items():
            print(f"  {k:9} {v if not isinstance(v, bool) else 'yes' if v else 'no'}")
        return 0
    new = {}
    if cmd in ("show", "hide") and rest:
        new = {x: cmd == "show" for x in rest}
        bad = [x for x in rest if not isinstance(FIRST.get(x), bool) or x == "float"]
    elif cmd == "set" and rest:
        bad = []
        for x in rest:
            k, _, v = x.partition("=")
            can = {"stay": STAY, "look": LOOK, "clock": ("middle", "right")}.get(k)
            if k == "height" and re.fullmatch(r"\d{2}", v):
                new[k] = int(v)
            elif k == "float" and v in ("yes", "no"):
                new[k] = v == "yes"
            elif k in RUNS and v in RUNS[k]:
                new[k] = v
            elif can and v in can:
                new[k] = v
            else:
                bad.append(x)
    elif cmd == "reset":
        new, bad = dict(FIRST), []
    elif cmd == "upgrade":
        return 0 if upgrade() else 1
    else:
        bad = [cmd]
    if bad:
        print(f"Not known: {', '.join(bad)}\n\n{__doc__.strip()}", file=sys.stderr)
        return 2
    ok = change(**new)
    if not ok:
        print("The desktop did not take it.", file=sys.stderr)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
