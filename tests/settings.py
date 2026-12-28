"""Open every page, press nothing, and see that nothing falls over."""
import os
import sys
from pathlib import Path

ROOT, out = Path(__file__).resolve().parent.parent, Path(sys.argv[1])
os.environ["XDG_STATE_HOME"] = str(out)
sys.argv = ["test"]
sys.path.insert(0, str(ROOT / "apps/settings"))
import sudosoc_settings as app  # noqa: E402

failed = []
sys.excepthook = lambda t, e, tb: failed.append(f"{t.__name__}: {e} (line {tb.tb_lineno} of {tb.tb_frame.f_code.co_filename})")
q = app.QApplication([])
app.skin.dress(q)
w = app.Settings()
w.show()
titles = [p.title for _, ps in app.GROUPS for p in ps]
for t in titles:
    w.go(t)
    for _ in range(30):
        q.processEvents()
        app.QThread.msleep(5) if hasattr(app, "QThread") else None
w.find.setText("wallpaper")
if w.nav.count() < 1 or w.nav.item(0).text() != "Wallpapers":
    failed.append("Search did not find Wallpapers")
# an action that fails has to say so in words, and one that works too
says = []
w.runner.finished.connect(lambda c, s: (says.append((c, s)), q.quit()))
for cmd, want in ((["sh", "-c", "echo sudo: no password was provided; exit 1"], "Cancelled"), (["true"], "Fine."), (["no-such-command-here"], "not installed")):
    w.runner.run(cmd, "Trying...", "Fine.")
    app.QTimer.singleShot(5000, q.quit)
    q.exec()
    if not says or want not in says[-1][1]:
        failed.append(f"{cmd[0]}: expected '{want}', got {says[-1:]}")
print("\n".join(failed) or f"{len(titles)} pages", flush=True)
os._exit(bool(failed))
