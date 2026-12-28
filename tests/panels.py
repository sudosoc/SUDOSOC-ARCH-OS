"""On an installed system: open every tab of Settings, KDE's panels included."""
import os
import sys

sys.path[:0] = ["/usr/lib/sudosoc/settings", "/usr/lib/sudosoc"]
sys.argv = ["test"]
import sudosoc_settings as m  # noqa: E402
import panels  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402

app = m.QApplication([])
m.skin.dress(app)
w = m.Settings()
w.show()
bad, n, inside = [] if panels.BRIDGE else ["the bridge to KDE's panels did not load"], 0, 0
for s in w.sections:
    for t in s.tabs:
        # printed first: if a panel takes the process down, this names it
        print(f"  {s.title} > {t.title}", flush=True)
        if not w.go(t.title, s.title):
            bad.append(f"{t.title}: did not open")
        QTest.qWait(400)
        page = w.pages[(s.title, t.title)][0]
        n += 1
        if getattr(page, "kcm", None):
            if page.p:
                inside += 1
            else:
                bad.append(f"{t.title}: opened outside the window")
        if getattr(page, "dirty", 0):
            bad.append(f"{t.title}: says it was changed, and nobody touched it")
print(f"  {n} tabs, {inside} of them KDE panels")
for b in bad:
    print("  [x]", b)
sys.stdout.flush()
os._exit(1 if bad else 0)      # some panels crash while Qt is taken apart
