"""What the machine is doing, read once a second from the kernel's own files.

Nothing here draws. Sampler runs in a thread of its own and hands over one
dictionary at a time; what costs more than a glance (processes, connections,
services, the journal) is only read while a page that shows it is open.
"""
import json
import os
import pwd
import re
import shutil
import socket
import subprocess
import time
from pathlib import Path

import psutil
from PyQt6.QtCore import QThread, pyqtSignal

REAL = {"ext2", "ext3", "ext4", "btrfs", "xfs", "f2fs", "vfat", "exfat", "ntfs", "ntfs3", "fuseblk", "zfs", "bcachefs"}


def out(*cmd, timeout=8):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, errors="replace").stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


def read(p, default=""):
    try:
        return Path(p).read_text().strip()
    except (OSError, UnicodeDecodeError):
        return default


def size(n, per=""):
    """1536 -> 1.5 KB"""
    for u in ("B", "KB", "MB", "GB"):
        if abs(n) < 1024:
            return f"{n:.0f} {u}{per}" if u == "B" or n >= 100 else f"{n:.1f} {u}{per}"
        n /= 1024
    return f"{n:.2f} TB{per}"


def span(s):
    d, h, m = int(s // 86400), int(s % 86400 // 3600), int(s % 3600 // 60)
    return (f"{d} d " if d else "") + (f"{h} h " if h or d else "") + f"{m} min"


# ------------------------------------------------------------ the hardware

def processor():
    m = re.search(r"^model name\s*:\s*(.+)$", read("/proc/cpuinfo"), re.M)
    return re.sub(r"\((R|TM|tm)\)| CPU| Processor|\s+@.*", "", m[1]).strip() if m else os.uname().machine


def heat():
    """(the hottest part of the processor, {name: degrees})"""
    try:
        t = psutil.sensors_temperatures()
    except (AttributeError, OSError):
        t = {}
    all_ = {f"{k} {x.label}".strip(): x.current for k, l in t.items() for x in l if x.current and 0 < x.current < 150}
    cpu = [x.current for k in ("coretemp", "k10temp", "zenpower", "cpu_thermal", "acpitz") for x in t.get(k, []) if x.current]
    return (max(cpu) if cpu else None), all_


class Graphics:
    """The first graphics card that says how busy it is."""

    def __init__(self):
        self.nv = shutil.which("nvidia-smi")
        self.amd = next((p.parent for p in Path("/sys/class/drm").glob("card[0-9]/device/gpu_busy_percent")), None)
        self.name, self.asked, self.last = "", 0, None

    def read(self):
        """{"busy", "used", "total", "heat", "name"} or None"""
        if self.nv:
            if time.time() - self.asked < 2:            # nvidia-smi is slow to start
                return self.last
            self.asked = time.time()
            r = out(self.nv, "--query-gpu=utilization.gpu,memory.used,memory.total,temperature.gpu,name", "--format=csv,noheader,nounits", timeout=4).strip().split("\n")[0].split(", ")
            try:
                self.last = {"busy": float(r[0]), "used": float(r[1]) * 2**20, "total": float(r[2]) * 2**20, "heat": float(r[3]), "name": r[4]}
            except (IndexError, ValueError):
                self.nv, self.last = None, None
            return self.last
        if self.amd:
            n = lambda f: float(read(self.amd / f, "0") or 0)
            t = next(iter(self.amd.glob("hwmon/hwmon*/temp1_input")), None)
            return {"busy": n("gpu_busy_percent"), "used": n("mem_info_vram_used"), "total": n("mem_info_vram_total"), "heat": float(read(t, "0")) / 1000 if t else None, "name": "Radeon"}
        return None


# ----------------------------------------------------------- the processes

def odd(p, exe, cmd):
    """What someone answering an incident would look at twice."""
    if exe.startswith("/memfd:"):
        return "Runs from memory, with no file on the disk"
    if exe.endswith(" (deleted)"):
        return "Its file was deleted while it runs"
    if re.match(r"/(tmp|var/tmp|dev/shm|run/user/\d+)/", exe):
        return "Runs from a temporary folder"
    if re.search(r"/\.[^/]+$", exe) and "/.local/" not in exe:
        return "Its file is hidden"
    if cmd and re.match(r"^\[.*\]$", cmd[0]) and exe:
        return "Calls itself a part of the kernel, and is not"
    return ""


class Processes:
    def __init__(self):
        self.known, self.cores = {}, psutil.cpu_count() or 1

    def read(self):
        rows, live = [], set()
        for p in psutil.process_iter():
            live.add(p.pid)
            k = self.known.get(p.pid)
            try:
                if not k or k["p"].create_time() != p.create_time():
                    with p.oneshot():
                        try:
                            exe = os.readlink(f"/proc/{p.pid}/exe")
                        except OSError:
                            exe = ""
                        cmd = p.cmdline()
                        k = self.known[p.pid] = {"p": p, "name": p.name(), "user": p.username(), "exe": exe, "cmd": " ".join(cmd), "since": p.create_time(), "odd": odd(p, exe, cmd), "io": None,
                                                 "uid": p.uids().real, "kernel": not cmd and not exe and p.pid != 1}
                        if len(k["name"]) == 15 and cmd and Path(cmd[0]).name.startswith(k["name"]):
                            k["name"] = Path(cmd[0]).name           # the kernel keeps fifteen letters
                        p.cpu_percent()
                q = k["p"]
                with q.oneshot():
                    cpu, mem, n, st = q.cpu_percent() / self.cores, q.memory_info().rss, q.num_threads(), q.status()
                    disk = 0
                    try:
                        io = q.io_counters()
                        now, t = io.read_bytes + io.write_bytes, time.time()
                        if k["io"]:
                            disk = max(0, (now - k["io"][0]) / max(.1, t - k["io"][1]))
                        k["io"] = (now, t)
                    except (psutil.AccessDenied, OSError):
                        pass
                rows.append({"pid": p.pid, "ppid": q.ppid(), "cpu": cpu, "mem": mem, "threads": n, "state": st, "disk": disk, **{x: k[x] for x in ("name", "user", "exe", "cmd", "since", "odd", "uid", "kernel")}})
            except (psutil.NoSuchProcess, psutil.ZombieProcess):
                self.known.pop(p.pid, None)
            except (psutil.AccessDenied, OSError):
                continue
        for gone in set(self.known) - live:
            del self.known[gone]
        return rows


# --------------------------------------------------------- the network

def connections(names=None):
    """[(kind, here, there, state, program, pid)] from ss, which names what the
    user may see; names adds what root saw a moment ago."""
    rows = []
    for l in out("ss", "-tunapH").splitlines():
        f = l.split(None, 6)
        if len(f) < 6 or f[1] == "TIME-WAIT":        # over, and only waiting to be forgotten
            continue
        m = re.search(r'\("([^"]+)",pid=(\d+)', f[6]) if len(f) > 6 else None
        who, pid = (m[1], int(m[2])) if m else (names or {}).get((f[0], f[4]), ("", 0))
        rows.append((f[0].upper(), f[4], f[5], {"LISTEN": "Listening", "ESTAB": "Connected", "UNCONN": "Listening"}.get(f[1], f[1].replace("-", " ").capitalize()), who, pid))
    return rows


def open_to_all(rows):
    """Ports that answer on every address, which is what others can reach."""
    return sorted({(int(h.rsplit(":", 1)[1]), k, w) for k, h, _t, s, w, _p in rows if s == "Listening" and re.match(r"^(\*|0\.0\.0\.0|\[::\])(%\S+)?:\d+$", h)})


# ------------------------------------------------------ services, the log

def services():
    """[(name, state, detail, what it is, starts at boot)]"""
    boot = {l.split()[0]: l.split()[1] for l in out("systemctl", "list-unit-files", "--type=service", "--no-legend", "--plain").splitlines() if len(l.split()) > 1}
    rows = []
    for l in out("systemctl", "list-units", "--type=service", "--all", "--no-legend", "--plain").splitlines():
        f = l.split(None, 4)
        if len(f) > 3 and f[1] != "not-found":
            rows.append((f[0].removesuffix(".service"), f[2], f[3], f[4] if len(f) > 4 else "", boot.get(f[0], "")))
    return rows


def journal(n=200, least=7, after=None):
    """(the newest entries, oldest first; where to go on from)"""
    cmd = ["journalctl", "-o", "json", "-n", str(n), "-p", str(least), "--no-pager", "--output-fields=MESSAGE,PRIORITY,SYSLOG_IDENTIFIER,_COMM,_PID"]
    if after:
        cmd = [x for x in cmd if x not in ("-n", str(n))] + ["--after-cursor", after]
    rows, cur = [], after
    for l in out(*cmd).splitlines():
        try:
            e = json.loads(l)
        except ValueError:
            continue
        m = e.get("MESSAGE")
        if isinstance(m, list):
            m = bytes(m).decode(errors="replace")
        cur = e.get("__CURSOR", cur)
        rows.append((int(e.get("__REALTIME_TIMESTAMP", 0)) / 1e6, int(e.get("PRIORITY", 6)), e.get("SYSLOG_IDENTIFIER") or e.get("_COMM") or "", (m or "").strip()))
    return rows, cur


def guard():
    """What happened at the doors in the last day, and how they stand."""
    log = out("journalctl", "--since", "-24h", "--no-pager", "-o", "short-iso", "-g",
              "authentication failure|Failed password|Accepted (password|publickey)|session opened for user|COMMAND=|apparmor=\"DENIED\"|New USB device found", timeout=15)
    d = {"failed": [], "in": [], "sudo": [], "denied": [], "usb": []}
    for l in log.splitlines():
        t, _, rest = l.partition(" ")
        rest = rest.partition(" ")[2]
        when = t[11:16]
        if re.search(r"authentication failure|Failed password", rest):
            m = re.search(r"(?:for (?:invalid user )?|user=)(\S+)(?:.*from (\S+))?", rest)
            d["failed"].append((when, f"{m[1] if m else '?'}" + (f" from {m[2]}" if m and m[2] else ""), rest.split(":")[0].split("[")[0]))
        elif "Accepted " in rest:
            m = re.search(r"for (\S+) from (\S+)", rest)
            d["in"].append((when, f"{m[1]} from {m[2]}" if m else rest[:60], "ssh"))
        elif "COMMAND=" in rest:
            d["sudo"].append((when, rest.split("COMMAND=")[1][:90], rest.split(":")[1].strip() if rest.count(":") > 1 else ""))
        elif "DENIED" in rest:
            m = re.search(r'profile="([^"]+)".*?(?:name="([^"]+)")?', rest)
            d["denied"].append((when, (m[1] if m else "") + (f": {m[2]}" if m and m[2] else ""), "AppArmor"))
        elif "New USB device" in rest:
            m = re.search(r"idVendor=(\w+), idProduct=(\w+)", rest)
            d["usb"].append((when, f"{m[1]}:{m[2]}" if m else "", "USB"))
    d["mode"] = read("/var/lib/sudosoc/mode")
    d["wall"] = out("systemctl", "is-active", "firewalld", "nftables", "ufw").split()
    d["armor"] = out("systemctl", "is-active", "apparmor").strip()
    d["listen"] = open_to_all(connections())
    d["users"] = [(u.name, u.terminal or "", u.host or "", u.started) for u in psutil.users()]
    return d


# ------------------------------------------------------------- the sampler

class Sampler(QThread):
    got = pyqtSignal(dict)
    slow = pyqtSignal(str, object)

    def __init__(self):
        super().__init__()
        self.want, self.go, self.every, self.now = "", True, 1.0, set()
        self.names, self.least, self.cursor = {}, 7, None

    def look(self, page):
        """Which page is open; what it needs is read at once."""
        self.want = page
        if page == "log":
            self.cursor = None
        self.now.add(page)

    def run(self):
        psutil.cpu_percent(percpu=True)
        psutil.cpu_times_percent()
        gpu, procs, turn = Graphics(), Processes(), 0
        net0, disk0, t0 = psutil.net_io_counters(pernic=True), psutil.disk_io_counters(perdisk=True) or {}, time.time()
        while self.go:
            began = time.time()
            d = {"cores": psutil.cpu_percent(percpu=True)}
            d["cpu"] = sum(d["cores"]) / max(1, len(d["cores"]))
            ct = psutil.cpu_times_percent()
            d["split"] = {"Programs": ct.user + ct.nice, "System": ct.system + getattr(ct, "irq", 0) + getattr(ct, "softirq", 0), "Waiting for disks": getattr(ct, "iowait", 0), "Taken by the host": getattr(ct, "steal", 0)}
            try:
                f = psutil.cpu_freq()
                d["mhz"] = f.current if f else 0
            except (OSError, NotImplementedError, RuntimeError):
                d["mhz"] = 0
            d["load"], d["mem"], d["swap"] = os.getloadavg(), psutil.virtual_memory(), psutil.swap_memory()
            d["heat"], d["heats"] = heat()
            d["gpu"] = gpu.read()
            net, disk, t = psutil.net_io_counters(pernic=True), psutil.disk_io_counters(perdisk=True) or {}, time.time()
            dt = max(.1, t - t0)
            up = psutil.net_if_stats()
            d["net"] = {k: {"down": max(0, (v.bytes_recv - net0[k].bytes_recv) / dt), "up": max(0, (v.bytes_sent - net0[k].bytes_sent) / dt), "got": v.bytes_recv, "sent": v.bytes_sent, "bad": v.errin + v.errout + v.dropin + v.dropout}
                        for k, v in net.items() if k in net0 and k != "lo" and k in up and up[k].isup}
            d["disk"] = {k: {"read": max(0, (v.read_bytes - disk0[k].read_bytes) / dt), "write": max(0, (v.write_bytes - disk0[k].write_bytes) / dt)} for k, v in disk.items()
                         if k in disk0 and not re.match(r"loop|ram|zram|dm-", k) and Path("/sys/block", k).exists()}
            net0, disk0, t0 = net, disk, t
            if turn % 5 == 0 or "disks" in self.now:
                self.places = self.mounts()
                self.addr = {k: [a.address.split("%")[0] for a in v if a.family in (socket.AF_INET, socket.AF_INET6) and not a.address.startswith("fe80")] for k, v in psutil.net_if_addrs().items()}
            d["places"], d["addr"] = self.places, self.addr
            d["up"] = time.time() - psutil.boot_time()
            try:
                b = psutil.sensors_battery()
            except (AttributeError, OSError):
                b = None
            d["battery"] = (b.percent, b.power_plugged) if b else None
            page, fresh = self.want, self.want in self.now
            self.now.clear()
            if page in ("home", "procs", "memory", "cpu") and (fresh or turn % 2 == 0):
                d["procs"] = procs.read()
            self.got.emit(d)
            # Slower answers, each for the page that asks.
            if page == "net" and (fresh or turn % 3 == 0):
                self.slow.emit("net", connections(self.names))
            elif page == "services" and (fresh or turn % 5 == 0):
                self.slow.emit("services", services())
            elif page == "guard" and (fresh or turn % 30 == 0):
                self.slow.emit("guard", guard())
            elif page == "log":
                first = self.cursor is None
                rows, self.cursor = journal(300, self.least, self.cursor)
                if rows or first:
                    self.slow.emit("log", (first, rows))
            if turn % 20 == 0:
                self.slow.emit("failed", [s[0] for s in services() if s[1] == "failed"])
            turn += 1
            while self.go and not self.now and time.time() - began < self.every:
                self.msleep(40)

    @staticmethod
    def mounts():
        rows, seen = [], set()
        for p in psutil.disk_partitions(all=False):
            if p.fstype not in REAL or p.device in seen or p.mountpoint.startswith(("/run/timeshift", "/var/lib/docker")):
                continue
            try:
                u = psutil.disk_usage(p.mountpoint)
            except OSError:
                continue
            seen.add(p.device)
            rows.append((p.mountpoint, p.device, p.fstype, u.used, u.total, u.percent))
        if not any(r[0] == "/" for r in rows):          # a root on something the kernel gives no device for
            u = psutil.disk_usage("/")
            rows.insert(0, ("/", "system", "", u.used, u.total, u.percent))
        return rows

    def stop(self):
        self.go = False
        self.wait(3000)


def user(uid):
    try:
        return pwd.getpwuid(uid).pw_name
    except KeyError:
        return str(uid)
