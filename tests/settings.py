"""Open every page, press nothing, and see that nothing falls over."""
import json
import os
import re
import sys
import time
from pathlib import Path

ROOT, out = Path(__file__).resolve().parent.parent, Path(sys.argv[1])
os.environ["XDG_STATE_HOME"] = str(out)
sys.argv = ["test"]
sys.path[:0] = [str(ROOT / d) for d in ("apps/settings", "apps/common", "apps/welcome", "apps/arsenal", "apps/monitor", "apps/preview")]
import sudosoc_settings as app  # noqa: E402

failed = []


def fell(t, e, tb):
    """Inside Qt's loop this is one more failure; outside it, it is the end,
    so it is said at once as well."""
    failed.append(f"{t.__name__}: {e} (line {tb.tb_lineno} of {tb.tb_frame.f_code.co_filename})")
    print(failed[-1], flush=True)


sys.excepthook = fell
q = app.QApplication([])
app.skin.dress(q)
# Nothing of ours may hold the hand. The limits are wide, because the machine that
# tests is slow; they are there to refuse an update that is slower by far.
LIMIT = {"The Settings window": 1.5, "a page": .8}
slow = []


def timed(what, f, limit):
    a = time.perf_counter()
    r = f()
    took = time.perf_counter() - a
    slow.append((took, what))
    if took > limit:
        failed.append(f"{what} takes {took:.1f} s to open; {limit} s is the limit")
    return r


w = timed("The Settings window", app.Settings, LIMIT["The Settings window"])
w.show()


def settle(n=20):
    for _ in range(n):
        q.processEvents()


titles = [(s.title, t) for s in w.sections for t in s.tabs if not isinstance(t, w.K)]
for s, t in titles:
    if not timed(t.title, lambda: (w.go(t.title, s), q.processEvents())[0], LIMIT["a page"]):
        failed.append(f"{t.title} does not open")
    settle()
print("Slowest: " + ", ".join(f"{n} {t * 1000:.0f} ms" for t, n in sorted(slow, reverse=True)[:4]))
# whatever a button leads to has to exist
from pages import SECTIONS as PAGES  # noqa: E402
for f in (ROOT / "apps/settings").rglob("*.py"):
    for n in re.findall(r'\bgo\("([^"]+)"\)', f.read_text()):
        # Sections made of Plasma's panels alone are not here without Plasma.
        if not n.startswith("kcm_") and not w.resolve(n.partition("#")[0]) and n not in {x.title for x in PAGES}:
            failed.append(f"{f.name}: leads to {n}, which does not exist")
for text, first in (("wallp", "Wallpapers"), ("undo", "Snapshots"), ("exe", "Windows programs")):
    w.find.setText(text)
    if first not in [w.nav.item(i).text() for i in range(w.nav.count())]:
        failed.append(f"Searching {text} does not find {first}")
w.find.clear()
# every page of the monitor, with a second or two of this machine on it
import monitor  # noqa: E402
mo = monitor.Monitor()
mo.show()
for key in mo.pages:
    mo.go(key)
    end = time.time() + 1.3
    while time.time() < end:
        settle(1)
if len(mo.pages["procs"].m.rows) < 2 or not mo.last["cores"]:
    failed.append("The monitor sees nothing")
mo.close()
# the other windows
import welcome  # noqa: E402
v = welcome.Welcome()
v.show()
for i in range(v.stack.count()):
    v.go(i)
    settle()
import arsenal  # noqa: E402
import store  # noqa: E402
for f in (ROOT / "apps/arsenal").glob("*.py"):
    for key in set(re.findall(r'\b(?:_|w|words)\("(\w+)"\)', f.read_text())) - set(arsenal.TR):
        failed.append(f"{f.name}: Arsenal has no text for {key}")
for key in [k for k, *_ in store.KINDS] + ["t_" + s for s in store.ORDER] + [s[0] for s in arsenal.FRONT]:
    if key not in arsenal.TR:
        failed.append(f"Arsenal has no text for {key}")
# a small world of packages, so the window has something to show
store.out = lambda *a, **k: {("pacman", "-Q"): "nmap 7.9-1\nfirefox 1-1\n", ("pacman", "-Ss", ""): "extra/nmap 7.9-2 [installed]\n    Port scanner\nextra/firefox 1-1\n    Browser\nblackarch/amass 1-1\n    Maps\nextra/foo-lib 1-1\n    Scans ports too\n"}.get(a, "")
store.stamp = lambda: [store.FORMAT]
store.INDEX = out / "programs.json"
row = {"id": "org.mozilla.firefox", "name": ["Firefox", ""], "about": ["Browser", "متصفح"], "text": ["<p>x</p>", ""], "icon": "", "shots": [], "keys": "web", "cats": ["Network"], "by": "Mozilla", "web": "", "licence": "MPL", "run": "firefox.desktop"}
store.INDEX.write_text(json.dumps({"stamp": [store.FORMAT], "rows": [{**row, "repo": "firefox"}, {**row, "flathub": "org.mozilla.firefox", "flatver": "1"}]}))
a = arsenal.Arsenal()
a.show()
fox = a.store.search("firefox")
if len(fox) != 1 or set(fox[0].src) != {"repo", "flathub"}:
    failed.append(f"Firefox from two places is {len(fox)} entries: {[i.src for i in fox]}")
if [i.name[0] for i in a.store.search("port scan")][:2] != ["Nmap", "foo-lib"]:
    failed.append(f"Searching descriptions: {[i.name[0] for i in a.store.search('port scan')]}")
if a.store.by_pkg["amass"].best() != "blackarch":
    failed.append("A BlackArch tool is not known as one")
for lang in range(2):
    for where in ("home", "installed", "recon", "internet", "?firefox"):
        a.go(where)
        settle()
    a.look(fox[0])
    settle()
    while a.past:
        a.back()
        settle(3)
    a.flip()
# what the start menu's Settings entry leads to
every = {t.title for s in PAGES for t in (*s.tabs, *(x for _, ts in s.groups for x in ts))} | {s.title for s in PAGES}
for n in re.findall(r'go: "([^"]+)"', (ROOT / "branding/shell/launcher/settings.js").read_text()):
    if n not in every:
        failed.append(f"The start menu leads to {n}, which does not exist")
import dock  # noqa: E402
if dock.quote('a "b" $c 5%') != '"a \\"b\\" \\$c 5%%"':
    failed.append(f"The dock quotes wrongly: {dock.quote(chr(34))}")
for line, hot in (("curl x | sh", 1), ("chmod u+s /usr/bin/x", 1), ("cat /etc/shadow", 1), ("install -Dm755 a b", 0), ("make DESTDIR=$pkgdir install", 0)):
    if bool(arsenal.WATCH.search(line)) != bool(hot):
        failed.append(f"Arsenal misjudges: {line}")
import inspect_file  # noqa: E402
import open_with  # noqa: E402
fake = out / "invoice.pdf.exe"
fake.write_bytes(b"MZ" + os.urandom(200000) + b"http://198.51.100.7/x powershell -enc")
r, (hot, _) = inspect_file.look(fake), inspect_file.strings(fake)
if not any("Two extensions" in n for _, n in r["notes"]) or not any("powershell" in h for h in hot):
    failed.append(f"Inspect missed an obvious fake: {r['notes']}")
photo = out / "holiday.jpg"
photo.write_bytes(b"MZ" + b"\0" * 500)
if not any("inside it is a Windows program" in n for _, n in inspect_file.look(photo)["notes"]):
    failed.append("Inspect missed a program named .jpg")
c = open_with.Chooser([str(photo)])
c.show()
settle()
if open_with.command('foo %U --x "a b" %i', ["/t/a b", "/t/c"]) != ["foo", "/t/a b", "/t/c", "--x", "a b"]:
    failed.append("Open with builds the wrong command")
# the preview: a picture, a text, a list of an archive, and something that lies
import zipfile  # noqa: E402
import preview  # noqa: E402
d = out / "look"
d.mkdir(exist_ok=True)
(d / "a.py").write_text('"""Several\nlines."""\nx = 1  # one\n')
(d / "b.txt").write_bytes("caf\u00e9".encode("cp1252"))
with zipfile.ZipFile(d / "c.zip", "w") as z:
    z.write(d / "a.py", "a.py")
(d / "d.pdf.exe").write_bytes(b"MZ" + bytes(500))
preview.QPixmap(40, 30).save(str(d / "e.png"))
p = preview.Preview([d / "a.py"])
p.show()
if len(p.files) < 4:
    failed.append(f"The preview sees {len(p.files)} files beside it")
for n in range(len(p.files)):
    end = time.time() + 1
    while time.time() < end:
        settle(1)
    now = p.stage.currentWidget()
    seen = now.toPlainText() if hasattr(now, "toPlainText") else ""
    if {"a.py": "x = 1", "b.txt": "caf\u00e9"}.get(p.file.name, "") not in seen:
        failed.append(f"The preview of {p.file.name} shows {seen[:40]!r}")
    if p.file.name == "d.pdf.exe" and p.warn.isHidden():
        failed.append("The preview does not warn of two extensions")
    p.step(1)
p.close()
# the board of shortcuts, with a desktop made up
import board  # noqa: E402
import keys  # noqa: E402
if keys.spell([[int(app.Qt.Key.Key_Meta), 0, 0, 0], 16777250]) != ["Meta", "Meta"] or keys.number("Ctrl+Shift+Esc") != (app.Qt.KeyboardModifier.ControlModifier | app.Qt.KeyboardModifier.ShiftModifier).value | app.Qt.Key.Key_Escape.value:
    failed.append(f"Keys are read wrongly: {keys.spell([[int(app.Qt.Key.Key_Meta), 0, 0, 0]])} {keys.number('Ctrl+Shift+Esc')}")
keys.every = lambda: [{"id": f"i{n}", "comp": "kwin", "of": "KWin", "name": f"Thing {n}", "keys": [f"Meta+F{n % 12 + 1}"] if n % 3 else [], "first": [], "page": "Windows" if n < 30 else "Programs", "raw": "x"} for n in range(60)]
b = board.Board()
b.show()
settle()
shown = len(b.findChildren(board.Line))
b.more.setChecked(True)
settle()
if (shown, len(b.findChildren(board.Line))) not in ((40, 60), (40, 100)):
    failed.append(f"The board shows {shown} and then {len(b.findChildren(board.Line))} shortcuts")
b.close()
# A page with a picture: what is chosen goes to the picture, and nowhere else
# before Apply; Undo puts it back.
import conf  # noqa: E402
conf.CONFIG = out / "config"
conf.bus = lambda *a: True
pg = w.page("Motion and effects")
pg.kept = pg.draft = {}
pg.shown()
pg.try_("style", "sudosoc_ember")
if not pg.dirty or conf.get("kwinrc", "Plugins", "sudosoc_emberEnabled"):
    failed.append("Motion and effects writes before Apply")
pg.reset()
if pg.dirty or pg.draft["style"] == "sudosoc_ember":
    failed.append("Undo leaves a change behind")
pg.try_("style", "sudosoc_ember")
pg.try_("speed", 3)
for n in range(8):                              # every moment of the picture can be drawn
    pg.t0 = time.monotonic() - n * .5
    pg.sight.grab()
pg.save()
if pg.dirty or pg.read()["style"] != "sudosoc_ember" or pg.read()["speed"] != 3 or conf.get("kwinrc", "Plugins", "scaleEnabled") != "false":
    failed.append(f"Apply on Motion and effects gives {pg.read()}")
for name in [t.title for _, t in titles if hasattr(t, "draft") or hasattr(t, "try_")]:
    x = w.page(name)
    x.top.grab()
import bar  # noqa: E402
import menu  # noqa: E402
told = []
bar.state = lambda: {**bar.FIRST, "lamp": True}
bar.change = lambda **k: told.append(k) or True
pg = w.page("Bar")
pg.kept = pg.draft = {}
pg.shown()
for k, v in (("height", 26), ("run", "pills"), ("clock", "right"), ("stay", "auto"), ("run", "dots"), ("run", "names")):
    pg.try_(k, v)
    pg.sight.grab()
if told:
    failed.append("The bar changes before Apply")
pg.save()
if told != [{"height": 26, "run": "names", "clock": "right", "stay": "auto"}]:
    failed.append(f"The bar is told {told}")
menu.state = lambda: {**menu.FIRST}
pg = w.page("Menu")
pg.kept = pg.draft = {}
pg.shown()
for v in ("list", "grid"):
    pg.try_("view", v)
    pg.sight.grab()
dock.state = lambda: {"items": dock.FIRST, "hide": "behind", "size": 62}
dock.stand = lambda **k: {**dock.STAND}
dock.pieces = lambda: {"plus": 1, "clock": 1}
dock.drawer = lambda **k: {**dock.DRAWER}
dock.button = lambda *a: "among"
pg = w.page("Dock")
pg.kept = pg.draft = {}
pg.shown()
for k, l in dock.CAN.items():
    for v in l if k in pg.draft else ():
        pg.try_(k, v)
        pg.sight.grab()
# the way from a name of Plasma's to our page
import pages  # noqa: E402
for k, n in pages.TAKEN.items():
    r = w.resolve(k)
    if not r or not r[1] or r[1].title != n:
        failed.append(f"{k} does not lead to {n}")
# answers of the commands, on their pages
pg = w.page("Fix a problem")
pg.now = "sound"
pg.fill("sound", json.dumps([{"tone": "bad", "name": "Volume", "says": "Muted.", "label": "Let it be heard", "cmd": ["true"], "root": False, "open": ""}]))
if pg.rows.count() != 1 or pg.rows.itemAt(0).widget().fix.text() != "Let it be heard":
    failed.append("A repair has no button")
pg = w.page("Clean up")
pg.fill(0, json.dumps({"kinds": [{"id": "trash", "name": "Trash", "about": "x", "then": "y", "size": 5e6, "root": False}]}))
pg.draw(0, json.dumps({"free": 5, "total": 10, "parts": [{"id": "free", "name": "Free", "size": 5}, {"id": "x", "name": "X", "size": 5}]}))
if pg.can.count() != 1:
    failed.append("Clean up lists nothing")
# an action that fails has to say so in words, and one that works too
says = []
w.runner.finished.connect(lambda c, s: (says.append((c, s)), q.quit()))
for cmd, want in ((["sh", "-c", "echo sudo: no password was provided; exit 1"], "Cancelled"), (["true"], "Fine."), (["no-such-command-here"], "not installed")):
    w.runner.run(cmd, "Trying...", "Fine.")
    app.QTimer.singleShot(5000, q.quit)
    q.exec()
    if not says or want not in says[-1][1]:
        failed.append(f"{cmd[0]}: expected '{want}', got {says[-1:]}")
print("\n".join(failed) or f"{len(titles)} pages of ours, Arsenal in both languages, Welcome, Inspect and Open with", flush=True)
os._exit(bool(failed))
