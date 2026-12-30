"""The commands that look after the machine, on machines made of paper."""
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
tmp = Path(tempfile.mkdtemp(dir=sys.argv[1] if len(sys.argv) > 1 else None))
bad = []


def is_(name, got, want):
    if got != want:
        bad.append(f"{name}: {got!r}, not {want!r}")


# ------------------------------------------------------------------ hardware
def machine(name, cpu, cards, laptop=False, vendor="LENOVO", audio="", kernels=("linux", "linux-lts"), virt="none"):
    d = tmp / name
    for i, (v, dev) in enumerate(cards):
        p = d / f"sys/bus/pci/devices/0000:0{i}:00.0"
        p.mkdir(parents=True)
        for k, x in (("class", "0x030000"), ("vendor", v), ("device", dev)):
            (p / k).write_text(x + "\n")
    if audio:
        p = d / "sys/bus/pci/devices/0000:00:1f.3"
        p.mkdir(parents=True)
        for k, x in (("class", "0x040100"), ("vendor", audio), ("device", "0x51ca")):
            (p / k).write_text(x + "\n")
    (d / "sys/class/dmi/id").mkdir(parents=True)
    (d / "sys/class/dmi/id/sys_vendor").write_text(vendor + "\n")
    (d / "sys/class/dmi/id/product_name").write_text("Model 'X' $(touch pwned)\n")
    if laptop:
        (d / "sys/class/power_supply/BAT0").mkdir(parents=True)
    (d / "cpuinfo").write_text(f"vendor_id\t: {cpu}\nmodel name\t: Test\n")
    for k in kernels:
        (d / "modules" / k).mkdir(parents=True)
        (d / "modules" / k / "pkgbase").write_text(k + "\n")
    env = {**os.environ, "SUDOSOC_SYS": str(d / "sys"), "SUDOSOC_CPUINFO": str(d / "cpuinfo"), "SUDOSOC_MODULES": str(d / "modules"), "SUDOSOC_VIRT": virt}
    r = subprocess.run([str(ROOT / "bin/sudosoc-hardware"), "packages"], env=env, capture_output=True, text=True, cwd=tmp)
    if r.returncode or r.stderr:
        bad.append(f"{name}: {r.stderr}")
    subprocess.run([str(ROOT / "bin/sudosoc-hardware")], env=env, capture_output=True, cwd=tmp)
    return {x.split("\t")[0] for x in r.stdout.splitlines()}


rog = machine("rog", "GenuineIntel", [("0x8086", "0xa788"), ("0x10de", "0x2860")], True, "ASUSTeK COMPUTER INC.", "0x8086")
is_("An ASUS ROG laptop", rog, {"intel-ucode", "sof-firmware", "fwupd", "power-profiles-daemon", "linux-headers", "linux-lts-headers", "dkms", "nvidia-open-dkms", "nvidia-utils",
                               "lib32-nvidia-utils", "nvidia-settings", "switcheroo-control", "asusctl", "rog-control-center"})
is_("An AMD desktop", machine("amd", "AuthenticAMD", [("0x1002", "0x744c")]), {"amd-ucode", "fwupd", "power-profiles-daemon"})
is_("A GTX 1060 gets no driver it cannot use", {x for x in machine("old", "GenuineIntel", [("0x10de", "0x1c03")]) if "nvidia" in x}, set())
is_("A GTX 1650 does", "nvidia-open-dkms" in machine("1650", "GenuineIntel", [("0x10de", "0x1f82")]), True)
is_("A virtual machine", machine("vm", "GenuineIntel", [("0x15ad", "0x0405")], virt="vmware"), set())
is_("Nothing in a name is run", (tmp / "pwned").exists(), False)

# ------------------------------------------------------------------- history
etc, home, log = tmp / "etc", tmp / "history", tmp / "pacman.log"
(etc / "ssh").mkdir(parents=True)
(etc / "NetworkManager/system-connections").mkdir(parents=True)
for f, text, mode in (("app.conf", "one\n", 0o644), ("with space.conf", "a\n", 0o644), ("shadow", "root:hash\n", 0o600), ("ssh/ssh_host_rsa_key", "KEY\n", 0o644), ("closed", "x\n", 0o640),
                      ("NetworkManager/system-connections/home", "psk=1\n", 0o644), ("old.conf-", "x\n", 0o644)):
    (etc / f).write_text(text)
    (etc / f).chmod(mode)
(etc / "link").symlink_to("app.conf")
log.write_text("""[2026-12-01T10:00:00+0200] [PACMAN] Running 'pacman -S nmap'
[2026-12-01T10:00:05+0200] [ALPM] transaction started
[2026-12-01T10:00:05+0200] [ALPM] installed nmap (7.99-1)
[2026-12-01T10:00:06+0200] [ALPM] transaction completed
[2026-12-02T10:00:00+0200] [PACMAN] Running 'pacman -Syu'
[2026-12-02T10:00:05+0200] [ALPM] transaction started
[2026-12-02T10:00:05+0200] [ALPM] upgraded linux (1-1 -> 2-1)
[2026-12-02T10:00:06+0200] [ALPM] transaction completed
""")
env = {**os.environ, "SUDOSOC_ETC": str(etc), "SUDOSOC_HISTORY": str(home), "SUDOSOC_PACLOG": str(log)}
root = os.geteuid() == 0


def h(*a, ok=True):
    r = subprocess.run([sys.executable, str(ROOT / "bin/sudosoc-history"), *a], env=env, capture_output=True, text=True)
    if ok and r.returncode:
        bad.append(f"history {a}: {r.stdout}{r.stderr}")
    return r.stdout + r.stderr


rows = json.loads(h("--json"))
is_("The package log is read", [r["what"] for r in rows], ["Updated linux", "Installed nmap"])
is_("An update is not taken back alone", rows[0]["undo"], "snapshot")
if root:                                            # writing it down is root's
    h("look")
    kept = subprocess.run(["git", "-c", "safe.directory=*", f"--git-dir={home}/etc.git", "ls-files"], capture_output=True, text=True).stdout.split("\n")
    is_("No secret is kept", sorted(x for x in kept if x), ["app.conf", "link", "with space.conf"])
    is_("Nothing changed", "Nothing has changed" in h("look"), True)
    (etc / "app.conf").write_text("two\n")
    (etc / "new.conf").write_text("new\n")
    (etc / "with space.conf").unlink()
    h("look")
    e = json.loads(h("--json"))[0]
    is_("A change is seen", sorted(map(tuple, e["files"])), [("A", "new.conf"), ("D", "with space.conf"), ("M", "app.conf")])
    is_("It can be read", "+two" in h("show", e["id"]), True)
    h("undo", e["id"], "new.conf")
    is_("One file alone is put back", ((etc / "app.conf").read_text(), (etc / "new.conf").exists()), ("two\n", False))
    h("undo", e["id"], "app.conf", "with space.conf")
    is_("It is put back", ((etc / "app.conf").read_text(), (etc / "new.conf").exists(), (etc / "with space.conf").read_text()), ("one\n", False, "a\n"))
    is_("Undoing is written down too", json.loads(h("--json"))[0]["why"].startswith("Put back"), True)
    is_("What changed again stays", "Changed again since then" in h("undo", e["id"], ok=False), True)

# ---------------------------------------------------------- a closed program
import importlib.machinery  # noqa: E402
import importlib.util  # noqa: E402
sys.dont_write_bytecode = True


def load(n):
    ld = importlib.machinery.SourceFileLoader(n.replace("-", "_"), str(ROOT / "bin" / n))
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(ld.name, ld))
    ld.exec_module(m)
    return m


w = load("sudosoc-memory-watch")
base = "/user.slice/user-1000.slice/user@1000.service/app.slice/"
for unit, want in ((r"app-firefox@3f2a.service", "Firefox"), (r"app-org.kde.kate-4123.scope", "Kate"), (r"app-sudosoc\x2dterminal@ab.service", "Sudosoc terminal")):
    is_("The name of a closed program", w.name(base + unit), want)
line = "Marked /user.slice/user-1000.slice/user@1000.service/app.slice/app-org.bad.Hungry-2.service for killing due to memory used (2053132288) / total (2053132288) and swap used (973303808)"
is_("The words of systemd-oomd", [w.name(w.KILLED.search(x)[1]) for x in (line, "Killed /a/app.slice/app-firefox@1.service due to memory pressure for /a being 80%")], ["Hungry", "Firefox"])
is_("The words of the kernel", w.KERNEL.search("Out of memory: Killed process 812 (Web Content) total-vm:9kB")[1], "Web Content")
s = load("sudosoc-startup")
is_("Times are understood", (s.seconds("1min 2.500s"), s.seconds("820ms")), (62.5, .82))
is_("The network wait is known", s.about("NetworkManager-wait-online.service")[2], True)
is_("The firewall cannot be put off", s.about("firewalld.service")[2], None)

for b in bad:
    print(b)
print(f"{'No' if not bad else len(bad)} surprises" + ("" if root else ", as an ordinary user"))
sys.exit(bool(bad))
