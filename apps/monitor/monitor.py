#!/usr/bin/env python3
"""
sudosoc-monitor - everything this machine is doing, in one window.

  sudosoc-monitor [PAGE]     home procs cpu memory disks net services guard log

sample.py reads the machine, draw.py has the dials and graphs, and this puts
them on pages. A page only costs something while it is open.
"""
import os
import signal
import sys
import time
from datetime import datetime
from pathlib import Path

for _p in (Path("/usr/lib/sudosoc"), Path(__file__).resolve().parents[1] / "common"):
    if _p.is_dir():
        sys.path.insert(0, str(_p))
from PyQt6.QtCore import QAbstractTableModel, QModelIndex, QSize, QSortFilterProxyModel, Qt  # noqa: E402
from PyQt6.QtGui import QColor, QFont, QIcon, QKeySequence, QShortcut  # noqa: E402
from PyQt6.QtWidgets import (QAbstractItemView, QApplication, QComboBox, QFrame, QGridLayout, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QListWidget,  # noqa: E402
                             QListWidgetItem, QMenu, QMessageBox, QPlainTextEdit, QStackedWidget, QTableView, QVBoxLayout, QWidget)

import sudosoc_skin as skin  # noqa: E402
import system  # noqa: E402
from draw import Cores, Dial, Graph, Lines, Parts  # noqa: E402
from parts import button, muted  # noqa: E402
from sample import Sampler, processor, size, span  # noqa: E402

PAL = skin.PAL
WORDS = {"R": "running", "S": "", "D": "waiting for a disk", "running": "Running", "sleeping": "", "disk-sleep": "Waiting for a disk", "stopped": "Paused", "zombie": "Dead, not collected", "idle": "", "parked": ""}


class Table(QAbstractTableModel):
    """Rows of dictionaries or tuples. cols: (title, key, how it reads, right?)"""

    def __init__(self, cols, key=None, colour=None, tip=None):
        super().__init__()
        self.cols, self.key, self.colour, self.tip, self.rows = cols, key, colour, tip, []

    def rowCount(self, i=QModelIndex()):
        return 0 if i.isValid() else len(self.rows)

    def columnCount(self, i=QModelIndex()):
        return len(self.cols)

    def headerData(self, n, o, role=Qt.ItemDataRole.DisplayRole):
        if o == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return self.cols[n][0]
        if o == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.TextAlignmentRole and self.cols[n][3]:
            return Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter

    def data(self, i, role=Qt.ItemDataRole.DisplayRole):
        r = self.rows[i.row()]
        _, k, says, right = self.cols[i.column()]
        if role == Qt.ItemDataRole.DisplayRole:
            return says(r[k])
        if role == Qt.ItemDataRole.UserRole:
            return r[k].lower() if isinstance(r[k], str) else r[k]
        if role == Qt.ItemDataRole.TextAlignmentRole and right:
            return Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        if role == Qt.ItemDataRole.ForegroundRole and self.colour:
            c = self.colour(r, k)
            return QColor(PAL[c]) if c else None
        if role == Qt.ItemDataRole.ToolTipRole and self.tip:
            return self.tip(r)

    def put(self, rows):
        """Rows that are still there keep their place, so a selection stays."""
        if self.key is None:
            self.beginResetModel()
            self.rows = rows
            self.endResetModel()
            return
        new = {self.key(r): r for r in rows}
        for n in range(len(self.rows) - 1, -1, -1):
            if self.key(self.rows[n]) not in new:
                self.beginRemoveRows(QModelIndex(), n, n)
                del self.rows[n]
                self.endRemoveRows()
        for n, r in enumerate(self.rows):
            self.rows[n] = new.pop(self.key(r))
        if new:
            self.beginInsertRows(QModelIndex(), len(self.rows), len(self.rows) + len(new) - 1)
            self.rows += list(new.values())
            self.endInsertRows()
        if self.rows:
            self.dataChanged.emit(self.index(0, 0), self.index(len(self.rows) - 1, len(self.cols) - 1))


class Sieve(QSortFilterProxyModel):
    def __init__(self, model, keep):
        super().__init__()
        self.setSourceModel(model)
        self.setSortRole(Qt.ItemDataRole.UserRole)
        self.setDynamicSortFilter(True)
        self.keep, self.words = keep, ""

    def filterAcceptsRow(self, n, _):
        return self.keep(self.sourceModel().rows[n], self.words)

    def find(self, t):
        self.words = t.lower().strip()
        self.invalidate()


def table(model, keep, widths, stretch, sort=(0, Qt.SortOrder.AscendingOrder)):
    v, s = QTableView(), Sieve(model, keep)
    v.setModel(s)
    v.setSortingEnabled(True)
    v.sortByColumn(*sort)
    v.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    v.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
    v.setShowGrid(False)
    v.setFrameShape(QFrame.Shape.NoFrame)
    v.setWordWrap(False)
    v.verticalHeader().hide()
    v.verticalHeader().setDefaultSectionSize(32)
    h = v.horizontalHeader()
    h.setHighlightSections(False)
    h.setMinimumSectionSize(50)
    for i, w in enumerate(widths):
        v.setColumnWidth(i, w)
    h.setSectionResizeMode(stretch, QHeaderView.ResizeMode.Stretch)
    v.setStyleSheet(f"QTableView{{background:transparent;selection-background-color:{PAL['sel']};selection-color:{PAL['seltext']};}}QTableView::item{{padding:0 8px;border:none;}}")
    v.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
    return v


def chosen(v):
    s = v.model()
    return [s.sourceModel().rows[s.mapToSource(i).row()] for i in v.selectionModel().selectedRows()]


class Page(QWidget):
    key = name = icon = ""

    def __init__(self, app):
        super().__init__()
        self.app = app
        self.v = QVBoxLayout(self)
        self.v.setContentsMargins(20, 18, 20, 16)
        self.v.setSpacing(12)
        self.build()

    def build(self):
        pass

    def tick(self, d):
        """Every second, on whatever page one is: graphs keep their history."""

    def show_(self, d):
        """Every second while it is in front."""

    def slow(self, what):
        pass

    def tools(self, *widgets, find=None, hint=""):
        h = QHBoxLayout()
        h.setSpacing(8)
        if find:
            self.box = QLineEdit()
            self.box.setPlaceholderText(hint)
            self.box.setClearButtonEnabled(True)
            self.box.setFixedWidth(330)
            self.box.addAction(skin.glyph("search", 16, PAL["muted"]), QLineEdit.ActionPosition.LeadingPosition)
            self.box.textChanged.connect(find)
            h.addWidget(self.box)
        for w in widgets:
            h.addWidget(w) if w else h.addStretch(1)
        self.v.addLayout(h)


class Home(Page):
    key, icon, name = "home", "grid", "Dashboard"

    def build(self):
        a = self.app
        self.cpu, self.mem, self.gpu, self.disk = Dial("Processor", "chip"), Dial("Memory", "ram"), Dial("Graphics", "image"), Dial("Disk", "disk")
        top = QHBoxLayout()
        top.setSpacing(12)
        for w, to in ((self.cpu, "cpu"), (self.mem, "memory"), (self.gpu, "memory"), (self.disk, "disks")):
            w.clicked.connect(lambda to=to: a.go(to))
            top.addWidget(w)
        self.v.addLayout(top, 4)
        g = QGridLayout()
        g.setSpacing(12)
        self.line = Graph("The last five minutes", "pulse", (("Processor", "line"), ("Memory", "link")))
        self.net = Graph("Network", "nodes", (("Down", "link"), ("Up", "line")), lambda v: size(v, "/s"), None, True)
        self.net.clicked.connect(lambda: a.go("net"))
        self.cores = Cores()
        self.cores.clicked.connect(lambda: a.go("cpu"))
        self.busy = Lines("Busiest programs", "layers", 36)
        self.busy.clicked.connect(lambda: a.go("procs"))
        self.busy.picked.connect(lambda n: a.go("procs", n))
        self.look = Lines("Needs a look", "eye", 30, "Nothing. Every service runs, there is room on the disks, and nobody failed to log in.")
        self.look.clicked.connect(lambda: a.go("guard"))
        self.look.picked.connect(lambda to: a.go(*to) if isinstance(to, tuple) else a.go(to))
        g.addWidget(self.line, 0, 0, 1, 2)
        g.addWidget(self.net, 0, 2)
        g.addWidget(self.cores, 1, 0)
        g.addWidget(self.busy, 1, 1)
        g.addWidget(self.look, 1, 2)
        for c in range(3):
            g.setColumnStretch(c, 1)
        g.setRowStretch(0, 5)
        g.setRowStretch(1, 6)
        self.v.addLayout(g, 11)

    def tick(self, d):
        self.line.add(d["cpu"], d["mem"].percent)
        self.net.add(sum(n["down"] for n in d["net"].values()), sum(n["up"] for n in d["net"].values()))

    def show_(self, d):
        m, s, g = d["mem"], d["swap"], d["gpu"]
        self.cpu.set(d["cpu"] / 100, f"{d['cpu']:.0f}%", [("Load", f"{d['load'][0]:.2f}  {d['load'][1]:.2f}"), ("Speed", f"{d['mhz'] / 1000:.2f} GHz" if d["mhz"] else "not told"), ("Heat", f"{d['heat']:.0f} °C" if d["heat"] else "no sensor")])
        self.mem.set(m.percent / 100, f"{m.percent:.0f}%", [("In use", size(m.total - m.available)), ("Of", size(m.total)), ("Swap", size(s.used) if s.total else "none")])
        if g:
            self.gpu.set(g["busy"] / 100, f"{g['busy']:.0f}%", [("Memory", size(g["used"])), ("Of", size(g["total"])), ("Heat", f"{g['heat']:.0f} °C" if g["heat"] else "")])
        else:
            self.gpu.set(0, "-", [("Card", "does not say"), ("Session", (os.environ.get("XDG_SESSION_TYPE") or "").capitalize())])
        root = next((x for x in d["places"] if x[0] == "/"), d["places"][0] if d["places"] else None)
        if root:
            self.disk.set(root[5] / 100, f"{root[5]:.0f}%", [("Free", size(root[4] - root[3])), ("Reading", size(sum(x["read"] for x in d["disk"].values()), "/s")), ("Writing", size(sum(x["write"] for x in d["disk"].values()), "/s"))])
        self.cores.set(d["cores"])
        if "procs" in d:
            top = sorted((p for p in d["procs"] if not p["kernel"]), key=lambda p: (-round(p["cpu"], 1), -p["mem"]))[:8]
            self.busy.set([(p["name"], f"{p['cpu']:.1f} %   {size(p['mem'])}", p["cpu"] / 100, "", p["pid"]) for p in top], f"{len(d['procs'])} running")
        self.look.set(self.app.worries(d))


class Procs(Page):
    key, icon, name = "procs", "layers", "Processes"

    def build(self):
        self.who = QComboBox()
        for t in ("Everyone's programs", "Mine", "The kernel's too", "Only what looks odd"):
            self.who.addItem(t)
        self.who.currentIndexChanged.connect(lambda _: self.t.model().invalidate())
        self.end, self.kill, self.hold = button("End", lambda: self.send(signal.SIGTERM), True, "stop"), button("Kill", lambda: self.send(signal.SIGKILL), icon="cancel"), button("Pause", lambda: self.send(signal.SIGSTOP), icon="sleep")
        self.tools(self.who, None, self.hold, self.end, self.kill, find=lambda t: self.t.model().find(t), hint="Name, number, user or command")
        cols = (("Program", "name", str, False), ("Number", "pid", str, True), ("User", "user", str, False), ("Processor", "cpu", lambda v: f"{v:.1f} %" if v >= .05 else "", True), ("Memory", "mem", size, True),
                ("Disk", "disk", lambda v: size(v, "/s") if v >= 1 else "", True), ("Started", "since", lambda v: datetime.fromtimestamp(v).strftime("%H:%M" if time.time() - v < 72000 else "%d %b"), True),
                ("State", "state", lambda v: WORDS.get(v, v), False), ("Command", "cmd", str, False))
        self.m = Table(cols, lambda r: r["pid"], lambda r, k: "warning" if r["odd"] and k in ("name", "cmd") else "line" if k == "cpu" and r["cpu"] > 50 else "muted" if k in ("pid", "user", "since", "cmd") else None,
                       lambda r: "\n".join(x for x in (r["odd"], r["exe"], r["cmd"][:300], f"{r['threads']} threads, started by {r['ppid']}") if x))
        self.t = table(self.m, self.keep, (170, 76, 96, 96, 92, 88, 76, 84), 8, (3, Qt.SortOrder.DescendingOrder))
        self.t.customContextMenuRequested.connect(self.menu)
        self.t.selectionModel().selectionChanged.connect(lambda *_: self.can())
        self.v.addWidget(self.t, 1)
        self.says = muted("", 12)
        self.v.addWidget(self.says)
        self.wish = None
        self.can()

    def keep(self, r, w):
        n = self.who.currentIndex()
        if r["kernel"] and n != 2 or n == 1 and r["uid"] != os.getuid() or n == 3 and not r["odd"]:
            return False
        return not w or w in r["name"].lower() or w == str(r["pid"]) or w in r["user"].lower() or w in r["cmd"].lower()

    def can(self):
        s = chosen(self.t)
        for b in (self.end, self.kill, self.hold):
            b.setEnabled(bool(s))
        self.hold.setText("Go on" if s and all(r["state"] == "stopped" for r in s) else "Pause")

    def show_(self, d):
        if "procs" not in d:
            return
        self.m.put(d["procs"])
        odd = sum(bool(r["odd"]) for r in d["procs"])
        self.says.setText(f"{sum(not r['kernel'] for r in d['procs'])} programs, {len(d['procs'])} with the kernel's own" + (f". {odd} look odd; point at one to see why" if odd else ""))
        if self.wish:
            for n in range(self.t.model().rowCount()):
                if self.m.rows[self.t.model().mapToSource(self.t.model().index(n, 0)).row()]["pid"] == self.wish:
                    self.t.selectRow(n)
                    self.t.scrollTo(self.t.model().index(n, 0))
            self.wish = None
        self.can()

    def send(self, sig):
        rows = chosen(self.t)
        if sig == signal.SIGSTOP and rows and all(r["state"] == "stopped" for r in rows):
            sig = signal.SIGCONT
        if not rows:
            return
        if sig in (signal.SIGTERM, signal.SIGKILL):
            names = ", ".join(r["name"] for r in rows[:6]) + (f" and {len(rows) - 6} more" if len(rows) > 6 else "")
            what = "It is asked to close, and may ask you to save." if sig == signal.SIGTERM else "It stops at once. What it had not saved is lost."
            if QMessageBox.question(self, "End" if sig == signal.SIGTERM else "Kill", f"{names}\n\n{what}") != QMessageBox.StandardButton.Yes:
                return
        others = []
        for r in rows:
            try:
                os.kill(r["pid"], sig)
            except PermissionError:
                others.append(str(r["pid"]))
            except ProcessLookupError:
                pass
        if others:                              # someone else's: the password is asked for
            self.app.runner.run(["kill", f"-{int(sig)}", *others], "Asking the system...", "Sent.", root=True)
        else:
            self.app.say({signal.SIGTERM: "Asked to end.", signal.SIGKILL: "Killed.", signal.SIGSTOP: "Paused.", signal.SIGCONT: "Going on."}[sig], "ok")
        self.app.s.now.add("procs")

    def menu(self, at):
        rows = chosen(self.t)
        if not rows:
            return
        r, m = rows[0], QMenu(self)
        for x in (("End", "stop", lambda: self.send(signal.SIGTERM)), ("Kill", "cancel", lambda: self.send(signal.SIGKILL)), (self.hold.text(), "sleep", lambda: self.send(signal.SIGSTOP)), None,
                          ("Lower its priority", "down", lambda: self.app.runner.run(["renice", "-n", "10", "-p", str(r["pid"])], "Lowering...", f"{r['name']} gives way to others now.", root=r["uid"] != os.getuid())),
                          ("Raise its priority", "up", lambda: self.app.runner.run(["renice", "-n", "-5", "-p", str(r["pid"])], "Raising...", f"{r['name']} goes before others now.", root=True)), None,
                          ("Files it has open", "file", lambda: self.app.terminal(f"sudo lsof -nP -p {r['pid']}")), ("What it does, live", "pulse", lambda: self.app.terminal(f"sudo strace -f -p {r['pid']}")),
                          ("Its connections", "nodes", lambda: self.app.go("net", str(r["pid"]))), ("Where its file is", "folder", lambda: r["exe"] and system.probe(["dolphin", "--select", r["exe"].removesuffix(" (deleted)")], lambda *_: None, 10**7)),
                          ("Copy the command", "code", lambda: QApplication.clipboard().setText(r["cmd"] or r["name"]))):
            if x is None:
                m.addSeparator()
            else:
                m.addAction(skin.glyph(x[1], 16), x[0]).triggered.connect(lambda _=0, act=x[2]: act())
        m.exec(self.t.viewport().mapToGlobal(at))


class Cpu(Page):
    key, icon, name = "cpu", "chip", "Processor"

    def build(self):
        self.all = Graph(processor(), "chip", (("In use", "line"),))
        self.v.addWidget(self.all, 3)
        self.split = Parts("Where the time goes", "clock")
        self.v.addWidget(self.split)
        self.g, self.each = QGridLayout(), []
        self.g.setSpacing(8)
        self.v.addLayout(self.g, 5)
        h = QHBoxLayout()
        h.setSpacing(12)
        self.heat, self.top = Lines("Heat", "pulse", 30, "No sensor answers. Inside a virtual machine that is normal."), Lines("Busiest programs", "layers", 30)
        self.top.picked.connect(lambda n: self.app.go("procs", n))
        for w in (self.heat, self.top):
            h.addWidget(w)
        self.v.addLayout(h, 3)

    def tick(self, d):
        self.all.add(d["cpu"])
        if not self.each:
            n = len(d["cores"])
            cols = next(c for c in (2, 4, 6, 8, 12, 16) if n / c <= 4 or c == 16)
            for i in range(n):
                w = Graph(f"{i}", "", (("", "text"),), keep=60)
                w.setMinimumHeight(66)
                self.each.append(w)
                self.g.addWidget(w, i // cols, i % cols)
        for w, v in zip(self.each, d["cores"]):
            w.note = f"{v:.0f} %"
            w.add(v)

    def show_(self, d):
        self.all.note = f"{d['cpu']:.0f} %" + (f"   {d['mhz'] / 1000:.2f} GHz" if d["mhz"] else "") + (f"   {d['heat']:.0f} °C" if d["heat"] else "")
        cols = {"Programs": ("text", 1), "System": ("link", 1), "Waiting for disks": ("warning", 1), "Taken by the host": ("line", 1)}
        self.split.set([(k, v, f"{v:.0f} %", *cols[k]) for k, v in d["split"].items() if v >= .05 or k in ("Programs", "System")], 100, f"Load {d['load'][0]:.2f}  {d['load'][1]:.2f}  {d['load'][2]:.2f}")
        self.heat.set([(k, f"{v:.0f} °C", v / 100, "line" if v > 85 else "warning" if v > 72 else "text", None) for k, v in list(d["heats"].items())[:8]])
        if "procs" in d:
            self.top.set([(p["name"], f"{p['cpu']:.1f} %", None, "", p["pid"]) for p in sorted(d["procs"], key=lambda p: -p["cpu"])[:8]])


class Memory(Page):
    key, icon, name = "memory", "ram", "Memory"

    def build(self):
        self.line = Graph("Memory", "ram", (("Memory", "link"), ("Swap", "line")))
        self.v.addWidget(self.line, 3)
        self.what = Parts("What it is used for", "layers")
        self.v.addWidget(self.what)
        h = QHBoxLayout()
        h.setSpacing(12)
        self.top, self.card = Lines("Largest programs", "layers", 34), Graph("Graphics card", "image", (("Busy", "line"), ("Its memory", "link")))
        self.top.picked.connect(lambda n: self.app.go("procs", n))
        for w in (self.top, self.card):
            h.addWidget(w)
        self.v.addLayout(h, 4)

    def tick(self, d):
        self.line.add(d["mem"].percent, d["swap"].percent)
        g = d["gpu"]
        self.card.setVisible(bool(g))
        if g:
            self.card.add(g["busy"], 100 * g["used"] / max(1, g["total"]))
            self.card.note = g["name"] + (f"   {g['heat']:.0f} °C" if g["heat"] else "")

    def show_(self, d):
        m, s = d["mem"], d["swap"]
        cache = m.cached + m.buffers
        self.line.note = f"{size(m.total - m.available)} of {size(m.total)}"
        self.what.set([("Programs", m.total - m.free - cache, size(m.total - m.free - cache), "link", 1), ("Files kept at hand", cache, size(cache), "link", .4), ("Free", m.free, size(m.free), "border", .9)], m.total,
                      f"Swap {size(s.used)} of {size(s.total)}" if s.total else "No swap")
        if "procs" in d:
            sums = {}
            for p in d["procs"]:
                a = sums.setdefault(p["name"], [0, 0, p["pid"]])
                a[0] += p["mem"]
                a[1] += 1
            self.top.set([(n + (f"  x{c}" if c > 1 else ""), size(v), v / m.total, "", pid) for n, (v, c, pid) in sorted(sums.items(), key=lambda x: -x[1][0])[:10]])


class Disks(Page):
    key, icon, name = "disks", "disk", "Disks"

    def build(self):
        self.io = Graph("Reading and writing", "disk", (("Reading", "link"), ("Writing", "line")), lambda v: size(v, "/s"), None)
        self.v.addWidget(self.io, 3)
        self.rooms, self.each = Lines("Room", "folder", 42), Lines("Each disk", "disk", 30, "No disk of its own is visible here.")
        h = QHBoxLayout()
        h.setSpacing(12)
        h.addWidget(self.rooms, 3)
        h.addWidget(self.each, 2)
        self.rooms.picked.connect(lambda m: system.probe(["xdg-open", m], lambda *_: None))
        self.v.addLayout(h, 4)
        self.tools(button("What takes the room", lambda: self.app.terminal("sudo du -xh --max-depth=2 / 2>/dev/null | sort -rh | head -40"), icon="search"), button("Health of the disks", lambda: self.app.terminal("for d in /dev/sd? /dev/nvme?n1 /dev/vd?; do [ -e $d ] && sudo smartctl -H -A $d; done"), icon="pulse"), None)

    def tick(self, d):
        self.io.add(sum(x["read"] for x in d["disk"].values()), sum(x["write"] for x in d["disk"].values()))

    def show_(self, d):
        self.rooms.set([(f"{m}    {dev}" + (f", {fs}" if fs else ""), f"{size(t - u)} free of {size(t)}", pc / 100, "", m) for m, dev, fs, u, t, pc in d["places"]])
        self.each.set([(k, f"{size(v['read'], '/s')} in   {size(v['write'], '/s')} out", None, "", None) for k, v in d["disk"].items()])


class Net(Page):
    key, icon, name = "net", "nodes", "Network"

    def build(self):
        h = QHBoxLayout()
        h.setSpacing(12)
        self.line = Graph("Traffic", "pulse", (("Down", "link"), ("Up", "line")), lambda v: size(v, "/s"), None)
        self.cards = Lines("Connected through", "nodes", 44)
        h.addWidget(self.line, 3)
        h.addWidget(self.cards, 2)
        self.v.addLayout(h, 2)
        self.which = QComboBox()
        for t in ("Everything", "Listening", "Connected"):
            self.which.addItem(t)
        self.which.currentIndexChanged.connect(lambda _: self.t.model().invalidate())
        self.tools(self.which, None, button("Name them all", self.name_them, icon="key"), find=lambda t: self.t.model().find(t), hint="Program, address or port")
        cols = (("Program", 4, lambda v: v or "not mine to see", False), ("Number", 5, lambda v: str(v or ""), True), ("Kind", 0, str, False), ("Here", 1, str, False), ("There", 2, lambda v: "" if v.endswith(":*") else v, False), ("State", 3, str, False))
        self.m = Table(cols, lambda r: r[:4] + (r[5],), lambda r, k: "muted" if k in (5, 0) or k == 4 and not r[4] else "warning" if k == 1 and r[3] == "Listening" and r[1].startswith(("0.0.0.0", "*", "[::]")) else None,
                       lambda r: "Answers on every address of this machine" if r[3] == "Listening" and r[1].startswith(("0.0.0.0", "*", "[::]")) else "")
        self.t = table(self.m, self.keep, (190, 90, 70, 260, 0, 130), 4, (5, Qt.SortOrder.AscendingOrder))
        self.v.addWidget(self.t, 4)
        self.says = muted("", 12)
        self.v.addWidget(self.says)

    def keep(self, r, w):
        n = self.which.currentIndex()
        return (n == 0 or n == 1 and r[3] == "Listening" or n == 2 and r[3] == "Connected") and (not w or w in " ".join(map(str, r)).lower())

    def tick(self, d):
        self.line.add(sum(n["down"] for n in d["net"].values()), sum(n["up"] for n in d["net"].values()))

    def show_(self, d):
        self.cards.set([(f"{k}    {', '.join(d['addr'].get(k, [])[:2])}", f"{size(v['got'])} in   {size(v['sent'])} out", None, "success" if k.startswith(("tun", "wg", "ppp")) else "link", None) for k, v in d["net"].items()])

    def slow(self, rows):
        self.m.put(list({r[:4] + (r[5],): r for r in rows}.values()))
        n = sum(r[3] == "Listening" and r[1].startswith(("0.0.0.0", "*", "[::]")) for r in rows)
        self.says.setText(f"{sum(r[3] == 'Connected' for r in rows)} connected, {sum(r[3] == 'Listening' for r in rows)} listening. " + (f"The one in amber answers on every address" if n == 1 else f"The {n} in amber answer on every address" if n else "None answers on every address"))

    def name_them(self):
        """Once, as root: whose the others are."""
        import re

        def got(code, o):
            if code:
                self.app.say("The password was not given, so they stay unnamed.", "warn")
                return
            for l in o.splitlines():
                f = l.split(None, 6)
                m = re.search(r'\("([^"]+)",pid=(\d+)', f[6]) if len(f) > 6 else None
                if m:
                    self.app.s.names[(f[0], f[4])] = (m[1], int(m[2]))
            self.app.s.now.add("net")
            self.app.say("Named, as they are now.", "ok")
        os.environ["SUDO_ASKPASS"] = str(system.ASKPASS)
        system.probe(["sudo", "-A", "ss", "-tunapH"], got, 60000)


class Services(Page):
    key, icon, name = "services", "gear", "Services"

    def build(self):
        self.which = QComboBox()
        for t in ("Running and failed", "All of them", "Failed"):
            self.which.addItem(t)
        self.which.currentIndexChanged.connect(lambda _: self.t.model().invalidate())
        self.b = [button("Start", lambda: self.do("start"), icon="play"), button("Stop", lambda: self.do("stop"), icon="stop"), button("Restart", lambda: self.do("restart"), icon="restart"), button("What it said", self.log, icon="log")]
        self.tools(self.which, None, *self.b, find=lambda t: self.t.model().find(t), hint="Find a service")
        cols = (("Service", 0, str, False), ("State", 1, lambda v: {"active": "Running", "inactive": "Stopped", "failed": "Failed"}.get(v, v), False), ("", 2, lambda v: "" if v in ("running", "dead", "failed") else v, False),
                ("At start-up", 4, lambda v: {"enabled": "Yes", "disabled": "No", "static": "When needed"}.get(v, v), False), ("What it is", 3, str, False))
        self.m = Table(cols, lambda r: r[0], lambda r, k: {"active": "success", "failed": "error"}.get(r[1], "muted") if k == 1 else "muted" if k in (2, 3, 4) else None)
        self.t = table(self.m, lambda r, w: (self.which.currentIndex() == 1 or r[1] == "failed" or self.which.currentIndex() == 0 and r[1] == "active") and (not w or w in (r[0] + r[3]).lower()), (270, 100, 90, 130), 4)
        self.t.selectionModel().selectionChanged.connect(lambda *_: self.can())
        self.v.addWidget(self.t, 1)
        self.can()

    def can(self):
        n = len(chosen(self.t))
        for b in self.b:
            b.setEnabled(n > 0 if b is not self.b[3] else n == 1)

    def slow(self, rows):
        self.m.put(rows)
        self.can()

    def do(self, what):
        l = [r[0] + ".service" for r in chosen(self.t)]
        core = [x for x in l if x.startswith(("sddm", "display-manager", "dbus", "systemd-logind", "NetworkManager", "firewalld", "sudosoc-mode"))]
        if what != "start" and core and QMessageBox.question(self, what.capitalize(), f"{', '.join(core)}: this session, the network or its protection depend on it.\n\n{what.capitalize()} it all the same?") != QMessageBox.StandardButton.Yes:
            return
        self.app.runner.run(["systemctl", what, *l], f"{what.capitalize()}: {', '.join(l)[:80]}", "Done.", root=True, then=None)
        self.app.s.now.add("services")

    def log(self):
        self.app.terminal(f"journalctl -u {chosen(self.t)[0][0]}.service -n 200 --no-pager; systemctl status --no-pager {chosen(self.t)[0][0]}.service")


class Guard(Page):
    key, icon, name = "guard", "shield", "Security"

    def build(self):
        self.g = QGridLayout()
        self.g.setSpacing(12)
        self.cards = {k: Lines(n, i, 28, none) for k, n, i, none in (
            ("state", "How it stands", "shield", ""), ("listen", "Open to other machines", "globe", "Nothing answers on every address."), ("failed", "Failed logins", "lock", "None in the last day."),
            ("sudo", "Done as root", "key", "Nothing in the last day."), ("in", "Logged in from outside", "terminal", "Nobody in the last day."), ("denied", "Stopped by AppArmor", "wall", "Nothing in the last day."),
            ("odd", "Programs that look odd", "eye", "None."), ("usb", "USB devices plugged in", "link", "None in the last day."), ("users", "Logged in now", "user", ""))}
        for n, w in enumerate(self.cards.values()):
            self.g.addWidget(w, n // 3, n % 3)
            w.clicked.connect(lambda k=list(self.cards)[n]: self.open(k))
        self.v.addLayout(self.g, 1)
        self.says = muted("From the journal of the last 24 hours. A user who is not in the group systemd-journal sees only his own part of it.", 12)
        self.v.addWidget(self.says)

    def open(self, k):
        a = self.app
        {"state": lambda: system.probe(["sudosoc-settings", "Protection"], lambda *_: None), "listen": lambda: a.go("net"), "odd": lambda: a.go("procs"), "failed": lambda: a.go("log"), "sudo": lambda: a.go("log"), "in": lambda: a.go("log"), "denied": lambda: a.go("log")}.get(k, lambda: None)()

    def slow(self, d):
        on = lambda b: "success" if b else "warning"
        self.app.guard = d
        wall = "active" in d["wall"]
        self.cards["state"].set([("Mode", {"lab": "Lab, open to private networks", "locked": "Locked"}.get(d["mode"], "not set up"), None, on(d["mode"] == "locked"), None), ("Firewall", "On" if wall else "Off", None, on(wall), None),
                                 ("AppArmor", "On" if d["armor"] == "active" else "Off", None, on(d["armor"] == "active"), None)])
        self.cards["listen"].set([(f"{p}  {w or 'a service'}", k, None, "warning", None) for p, k, w in d["listen"]], str(len(d["listen"]) or ""))
        for k in ("failed", "sudo", "in", "denied", "usb"):
            l = d[k][::-1]
            self.cards[k].set([(what, f"{who}  {t}"[-28:], None, {"failed": "error", "denied": "warning"}.get(k, "muted"), None) for t, what, who in l], str(len(l) or ""))
        self.cards["users"].set([(f"{u}  {t}" + (f"  from {h}" if h else ""), datetime.fromtimestamp(s).strftime("%d %b %H:%M"), None, "link", None) for u, t, h, s in d["users"]])
        self.cards["odd"].set([(p["name"], p["odd"], None, "warning", None) for p in self.app.odd])


class Log(Page):
    key, icon, name = "log", "log", "Journal"

    def build(self):
        self.least = QComboBox()
        for t in ("Everything", "Warnings and worse", "Errors only"):
            self.least.addItem(t)
        self.least.currentIndexChanged.connect(self.again)
        self.follow = button("Hold still", self.still, icon="sleep")
        self.tools(self.least, None, self.follow, button("Copy", lambda: QApplication.clipboard().setText(self.text.toPlainText()), icon="file"), find=self.find, hint="Only lines with...")
        self.text = QPlainTextEdit()
        self.text.setReadOnly(True)
        self.text.setMaximumBlockCount(4000)
        self.text.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        f = QFont(skin.MONO)
        f.setPixelSize(13)
        self.text.setFont(f)
        self.text.setFrameShape(QFrame.Shape.NoFrame)
        self.v.addWidget(self.text, 1)
        self.rows, self.held, self.words = [], False, ""

    def again(self, n):
        self.app.s.least = (7, 4, 3)[n]
        self.app.s.look("log")

    def still(self):
        self.held = not self.held
        self.follow.setText("Go on" if self.held else "Hold still")

    def find(self, t):
        self.words = t.lower()
        self.text.clear()
        self.write(self.rows)

    def slow(self, got):
        first, rows = got
        if first:
            self.rows = []
            self.text.clear()
        self.rows = (self.rows + rows)[-4000:]
        self.write(rows)

    def write(self, rows):
        from html import escape
        if self.held:
            return
        for t, p, who, what in rows:
            if self.words and self.words not in f"{who} {what}".lower():
                continue
            c = "error" if p <= 3 else "warning" if p == 4 else "text"
            self.text.appendHtml(f"<span style='color:{PAL['muted']}'>{datetime.fromtimestamp(t):%d %b %H:%M:%S}  {escape(who[:18])}</span>&nbsp; <span style='color:{PAL[c]};white-space:pre'>{escape(what.splitlines()[0][:400]) if what else ''}</span>")


PAGES = (Home, Procs, Cpu, Memory, Disks, Net, Services, Guard, Log)


class Monitor(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("System Monitor")
        self.setWindowIcon(QIcon.fromTheme("sudosoc-monitor"))
        self.resize(1320, 840)
        self.setMinimumSize(1020, 640)
        self.runner, self.failed, self.guard, self.odd, self.last = system.Runner(), [], None, [], None
        self.runner.started.connect(lambda t: self.say(t))
        self.runner.finished.connect(lambda c, t: self.say(t, "ok" if c == 0 else "warn"))
        self.s = Sampler()
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        side = QFrame()
        side.setObjectName("side")
        side.setFixedWidth(214)
        side.setStyleSheet(f"QFrame#side{{background:transparent;border:none;border-right:1px solid {PAL['border']};}}")
        v = QVBoxLayout(side)
        v.setContentsMargins(12, 16, 12, 14)
        v.setSpacing(12)
        h = QHBoxLayout()
        h.setSpacing(10)
        h.addSpacing(4)
        h.addWidget(skin.Mark(32))
        t = QLabel("Monitor")
        t.setFont(skin.head_font(16))
        h.addWidget(t, 1)
        v.addLayout(h)
        self.nav = QListWidget()
        self.nav.setFrameShape(QFrame.Shape.NoFrame)
        self.nav.setStyleSheet("QListWidget{background:transparent;}")
        self.nav.setIconSize(QSize(20, 20))
        v.addWidget(self.nav, 1)
        self.foot = muted("", 12)
        self.foot.setWordWrap(True)
        v.addWidget(self.foot)
        root.addWidget(side)
        right = QVBoxLayout()
        right.setSpacing(0)
        self.stack = QStackedWidget()
        right.addWidget(self.stack, 1)
        self.bar = QLabel()
        self.bar.setContentsMargins(20, 6, 20, 8)
        self.bar.hide()
        right.addWidget(self.bar)
        root.addLayout(right, 1)
        self.pages = {}
        for P in PAGES:
            w = self.pages[P.key] = P(self)
            self.stack.addWidget(w)
            it = QListWidgetItem(skin.glyph(P.icon, 20), "  " + P.name)
            it.setData(Qt.ItemDataRole.UserRole, P.key)
            it.setSizeHint(QSize(0, 42))
            f = skin.head_font(11.5)
            it.setFont(f)
            self.nav.addItem(it)
        self.nav.currentItemChanged.connect(lambda i, _: i and self.turn(i.data(Qt.ItemDataRole.UserRole)))
        for n in range(len(PAGES)):
            QShortcut(QKeySequence(f"Ctrl+{n + 1}"), self, lambda n=n: self.nav.setCurrentRow(n))
        QShortcut(QKeySequence.StandardKey.Find, self, lambda: hasattr(self.stack.currentWidget(), "box") and self.stack.currentWidget().box.setFocus())
        self.s.got.connect(self.got)
        self.s.slow.connect(self.slow)
        self.nav.setCurrentRow(0)
        self.s.start()

    # ---- moving about
    def go(self, key, want=None):
        self.nav.setCurrentRow([P.key for P in PAGES].index(key) if key in self.pages else 0)
        p = self.pages.get(key)
        if want is not None and key == "procs":
            p.wish = want
            p.box.clear()
            self.s.now.add("procs")
        elif want is not None and hasattr(p, "box"):
            p.box.setText(str(want))

    def turn(self, key):
        self.stack.setCurrentWidget(self.pages[key])
        self.s.look(key)
        if self.last:
            self.pages[key].show_(self.last)

    # ---- what comes in
    def got(self, d):
        if "procs" in d:
            self.odd = [p for p in d["procs"] if p["odd"]]
        self.last = d
        for p in self.pages.values():
            p.tick(d)
        if self.isVisible() and not self.isMinimized():
            self.stack.currentWidget().show_(d)
            b = d["battery"]
            self.foot.setText(f"{os.uname().nodename}\n{os.uname().release}\nUp {span(d['up'])}" + (f"\nBattery {b[0]:.0f} %{', charging' if b[1] else ''}" if b else ""))

    def slow(self, key, what):
        if key == "failed":
            self.failed = what
        else:
            self.pages[key].slow(what)

    def worries(self, d):
        """What is wrong now, the worst first: (what, detail, None, tone, where)"""
        l = [(f"{n} failed", "service", None, "error", "services") for n in self.failed]
        l += [(f"{m} is almost full", f"{pc:.0f} %", None, "error" if pc >= 95 else "warning", "disks") for m, _, _, _, _, pc in d["places"] if pc >= 90 and not m.startswith("/boot")]
        if d["mem"].percent >= 90:
            l.append(("Memory is almost full", f"{d['mem'].percent:.0f} %", None, "warning", "memory"))
        if d["heat"] and d["heat"] >= 88:
            l.append(("The processor is hot", f"{d['heat']:.0f} °C", None, "warning", "cpu"))
        l += [(f"{p['name']}: {p['odd'].lower()}", str(p["pid"]), None, "warning", ("procs", p["pid"])) for p in self.odd[:4]]
        g = self.guard
        if g and g["failed"]:
            l.append((f"{len(g['failed'])} failed logins today", g["failed"][-1][0], None, "warning", "guard"))
        if system.read("/var/lib/sudosoc/mode") == "lab":
            l.append(("Lab mode is on", "open to private networks", None, "warning", "guard"))
        return l

    def say(self, text, tone=""):
        self.bar.setText(text)
        self.bar.setStyleSheet(f"color:{PAL[{'ok': 'success', 'warn': 'warning'}.get(tone, 'text')]};border-top:1px solid {PAL['border']};")
        self.bar.show()

    def terminal(self, cmd):
        from PyQt6.QtCore import QProcess
        QProcess.startDetached("sudosoc-terminal", ["--hold", "-e", "bash", "-c", cmd])

    def closeEvent(self, e):
        self.s.stop()
        super().closeEvent(e)


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("-")]
    if "-h" in sys.argv or "--help" in sys.argv:
        print(__doc__.strip())
        return 0
    names = {P.key: P.key for P in PAGES} | {P.name.lower(): P.key for P in PAGES}
    want = names.get(a[0].lower(), "home") if a else "home"
    app = QApplication(sys.argv[:1])
    app.setDesktopFileName("sudosoc-monitor")
    if skin.handed_over("monitor", want if a else ""):
        return 0
    skin.dress(app)
    w = Monitor()
    skin.listen("monitor", w, w.go)
    skin.follow(w, lambda: [PAGES[max(0, w.nav.currentRow())].key])
    w.show()
    w.go(want)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
