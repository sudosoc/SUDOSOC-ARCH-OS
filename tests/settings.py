"""Open every page, press nothing, and see that nothing falls over."""
import os
import re
import sys
from pathlib import Path

ROOT, out = Path(__file__).resolve().parent.parent, Path(sys.argv[1])
os.environ["XDG_STATE_HOME"] = str(out)
sys.argv = ["test"]
sys.path[:0] = [str(ROOT / d) for d in ("apps/settings", "apps/common", "apps/welcome", "apps/arsenal")]
import sudosoc_settings as app  # noqa: E402

failed = []
sys.excepthook = lambda t, e, tb: failed.append(f"{t.__name__}: {e} (line {tb.tb_lineno} of {tb.tb_frame.f_code.co_filename})")
q = app.QApplication([])
app.skin.dress(q)
w = app.Settings()
w.show()
def settle(n=20):
    for _ in range(n):
        q.processEvents()


titles = [(s.title, t) for s in w.sections for t in s.tabs if not isinstance(t, w.K)]
for s, t in titles:
    if not w.go(t.title, s):
        failed.append(f"{t.title} does not open")
    settle()
# whatever a button leads to has to exist
for f in (ROOT / "apps/settings").rglob("*.py"):
    for n in re.findall(r'\bgo\("([^"]+)"\)', f.read_text()):
        if not n.startswith("kcm_") and not w.resolve(n):
            failed.append(f"{f.name}: leads to {n}, which does not exist")
for text, first in (("wallp", "Wallpapers"), ("undo", "Snapshots"), ("exe", "Windows")):
    w.find.setText(text)
    if first not in [w.nav.item(i).text() for i in range(w.nav.count())]:
        failed.append(f"Searching {text} does not find {first}")
w.find.clear()
# the other windows
import welcome  # noqa: E402
v = welcome.Welcome()
v.show()
for i in range(v.stack.count()):
    v.go(i)
    settle()
import arsenal  # noqa: E402
for key in set(re.findall(r'\b_\("(\w+)"\)', Path(arsenal.__file__).read_text())) - set(arsenal.TR):
    failed.append(f"Arsenal has no text for {key}")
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
# an action that fails has to say so in words, and one that works too
says = []
w.runner.finished.connect(lambda c, s: (says.append((c, s)), q.quit()))
for cmd, want in ((["sh", "-c", "echo sudo: no password was provided; exit 1"], "Cancelled"), (["true"], "Fine."), (["no-such-command-here"], "not installed")):
    w.runner.run(cmd, "Trying...", "Fine.")
    app.QTimer.singleShot(5000, q.quit)
    q.exec()
    if not says or want not in says[-1][1]:
        failed.append(f"{cmd[0]}: expected '{want}', got {says[-1:]}")
print("\n".join(failed) or f"{len(titles)} pages of ours, Welcome, Inspect and Open with", flush=True)
os._exit(bool(failed))
