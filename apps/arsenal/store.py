#!/usr/bin/env python3
"""
What there is to install, from every place it can come from.

An Item is one program or tool, however many places offer it: Firefox from
the Arch repositories and Firefox from Flathub are one item with two
sources. Items come from three lists laid over each other:

  the programs    AppStream, the catalogue distributions and Flathub publish:
                  names, pictures and descriptions, read from disk
  the tools       catalog.json, our own choice of security tools
  the packages    everything pacman can see, BlackArch included

The AUR is asked over the network, and only when something is searched for.

  store.py --index    read the AppStream files into the cache and stop
"""
import gzip
import json
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from html import escape
from pathlib import Path

CACHE = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "sudosoc"
INDEX = CACHE / "programs.json"
FORMAT = 3                                      # raise when what is kept changes
CATALOGS = [Path("/usr/share/swcatalog"), Path("/var/lib/swcatalog")]
FLATPAK = [Path("/var/lib/flatpak"), Path.home() / ".local/share/flatpak"]
LANG = "{http://www.w3.org/XML/1998/namespace}lang"
# Best first. An official package is built and signed by Arch; Flathub keeps a
# program in a box of its own; an AUR package is a script anyone can publish.
ORDER = ("repo", "blackarch", "flathub", "aur")

KINDS = (       # id, icon, AppStream categories that belong to it
    ("internet", "internet-web-browser", {"Network", "WebBrowser", "FileTransfer", "P2P", "RemoteAccess", "Email"}),
    ("chat", "org.kde.konversation", {"InstantMessaging", "Chat", "IRCClient", "VideoConference", "Telephony"}),
    ("media", "elisa", {"AudioVideo", "Audio", "Video", "Player", "Recorder"}),
    ("graphics", "gwenview", {"Graphics", "Photography", "2DGraphics", "3DGraphics"}),
    ("office", "okular", {"Office", "WordProcessor", "Spreadsheet", "Calendar", "Finance"}),
    ("dev", "kate", {"Development", "IDE", "Debugger", "WebDevelopment"}),
    ("games", "preferences-desktop-gaming", {"Game"}),
    ("learn", "org.kde.arianna", {"Education", "Science", "Math", "Astronomy"}),
    ("system", "utilities-system-monitor", {"System", "Utility", "Settings", "TerminalEmulator", "FileManager", "Monitor"}),
)


def out(*cmd, timeout=60):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env={**os.environ, "LC_ALL": "C.UTF-8"}).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


# --------------------------------------------------------------- AppStream

def catalogs():
    """Every catalogue on this machine: (file, where its pictures are, flatpak?)"""
    found = []
    for d in CATALOGS:
        for f in sorted((d / "xml").glob("*.xml.gz")) if (d / "xml").is_dir() else ():
            found.append((f, d / "icons", False))
    for d in FLATPAK:
        for f in (d / "appstream").glob("*/*/active/appstream.xml.gz") if (d / "appstream").is_dir() else ():
            found.append((f, f.parent / "icons", True))
    return found


def stamp():
    return [FORMAT] + [[str(f), int(f.stat().st_mtime)] for f, *_ in catalogs()]


def words(el, tag):
    """(English, Arabic) text of a child."""
    en = ar = ""
    for x in el.findall(tag):
        lang = x.get(LANG)
        if lang is None and not en:
            en = " ".join((x.text or "").split())
        elif lang == "ar":
            ar = " ".join((x.text or "").split())
    return en, ar


def prose(el):
    """A description as the small HTML a label can show."""
    best = {}
    for d in el.findall("description"):
        lang = d.get(LANG) or ""
        parts = []
        for x in d:
            if x.get(LANG):                     # some files mix the languages inside one block
                continue
            text = " ".join("".join(x.itertext()).split())
            if x.tag == "p" and text:
                parts.append(f"<p>{escape(text)}</p>")
            elif x.tag in ("ul", "ol"):
                parts.append("<ul>" + "".join(f"<li>{escape(' '.join(''.join(li.itertext()).split()))}</li>" for li in x if not li.get(LANG)) + "</ul>")
        best[lang] = "".join(parts)
    return best.get("", ""), best.get("ar", "")


def component(c, origin, icons, flat):
    if c.get("type") not in ("desktop-application", "console-application", "web-application", "desktop"):
        return None
    i = c.findtext("id", "")
    pkg = c.findtext("pkgname") or ""
    ref = next((b.text for b in c.findall("bundle") if b.get("type") == "flatpak"), "") or ""
    if not i or not (pkg or ref):
        return None
    if flat and not ref.startswith("app/"):
        return None
    name, about, text = words(c, "name"), words(c, "summary"), prose(c)
    icon = ""
    for x in sorted((x for x in c.findall("icon") if x.get("type") == "cached"), key=lambda x: -int(x.get("width") or 64)):
        s = f"{x.get('width') or 64}x{x.get('height') or x.get('width') or 64}"
        p = (icons / s / x.text) if flat else (icons / origin / s / x.text)
        if p.exists():
            icon = str(p)
            break
    shots = []
    for s in c.findall("screenshots/screenshot"):
        pics = [x for x in s.findall("image") if x.text and x.get(LANG) in (None, "en")]
        # Large enough to see, small enough to fetch.
        pics.sort(key=lambda x: abs(int(x.get("width") or 4000) - 900))
        if pics:
            shots.append(pics[0].text.strip())
    keys = " ".join(k.text or "" for k in c.findall("keywords/keyword") if k.get(LANG) in (None, "ar"))
    d = {"id": i.removesuffix(".desktop"), "name": name, "about": about, "text": text, "icon": icon, "shots": shots[:8], "keys": keys[:400],
         "cats": [x.text for x in c.findall("categories/category") if x.text],
         "by": c.findtext("developer/name") or c.findtext("developer_name") or c.findtext("project_group") or "",
         "web": next((u.text for u in c.findall("url") if u.get("type") == "homepage"), "") or "", "licence": c.findtext("project_license") or "",
         "run": next((x.text for x in c.findall("launchable") if x.get("type") == "desktop-id"), "") or (i if i.endswith(".desktop") else i + ".desktop"),
         "old": any(x.get("key") == "flathub::eol" for x in c.findall("custom/value"))}
    if flat:
        d["flathub"] = ref.split("/")[1]
        r = c.find("releases/release")
        d["flatver"] = r.get("version", "") if r is not None else ""
    else:
        d["repo"] = pkg
    return d


def index():
    """Read every catalogue and keep what the window needs."""
    rows, mark = [], stamp()
    for f, icons, flat in catalogs():
        try:
            with gzip.open(f) as z:
                origin = ""
                for ev, el in ET.iterparse(z, ("start", "end")):
                    if ev == "start" and el.tag == "components":
                        origin = el.get("origin", "")
                    elif ev == "end" and el.tag == "component":
                        d = component(el, origin, icons, flat)
                        if d and not d.pop("old"):
                            rows.append(d)
                        el.clear()
        except (OSError, ET.ParseError, EOFError) as e:
            print(f"{f}: {e}", file=sys.stderr)
    CACHE.mkdir(parents=True, exist_ok=True)
    tmp = INDEX.with_suffix(".new")
    tmp.write_text(json.dumps({"stamp": mark, "rows": rows}, ensure_ascii=False))
    tmp.replace(INDEX)
    return rows


def indexed():
    """(rows, whether they are current) - what the last reading left."""
    try:
        d = json.loads(INDEX.read_text())
        return (d["rows"], d["stamp"] == stamp()) if d["stamp"][0] == FORMAT else ([], False)
    except (OSError, ValueError, KeyError, IndexError):
        return [], False


def flathub():
    """Whether Flathub can be used here: "yes", "remote" (flatpak without it) or "no"."""
    if not shutil.which("flatpak"):
        return "no"
    return "yes" if re.search(r"^flathub\b", out("flatpak", "remotes", "--columns=name"), re.M) else "remote"


# -------------------------------------------------------------------- items

class Item:
    """One program or tool."""
    __slots__ = ("key", "name", "about", "text", "icon", "shots", "keys", "kinds", "by", "web", "licence", "run", "src", "have", "app", "tool", "ver", "note", "tags")

    def __init__(self, key, name, about=("", "")):
        self.key, self.name, self.about = key, name if isinstance(name, (tuple, list)) else (name, ""), about
        self.text, self.icon, self.shots, self.keys, self.kinds, self.by, self.web, self.licence, self.run = ("", ""), "", [], "", set(), "", "", "", ""
        self.src = {}           # where from -> its name there
        self.have = {}          # where from -> installed version
        self.ver = {}           # where from -> version on offer
        self.app = self.tool = False
        self.note = ""
        self.tags = ()

    def best(self):
        """The source to use when nobody chose one."""
        return next((s for s in (*self.have, *ORDER) if s in self.src), None)

    def say(self, pair, ar):
        p = getattr(self, pair) if isinstance(pair, str) else pair
        return (p[1] if ar else p[0]) or p[0] or p[1]


class Store:
    def __init__(self, catalog, read=True):
        """read: now, which takes a second or so; otherwise it stays empty."""
        self.items, self.by_pkg, self.by_flat = [], {}, {}
        self.cats, self.tools = [], []
        self.catalog = catalog
        self.pkgs, self.installed, self.flat, self.helper = {}, {}, {}, None
        if read:
            self.refresh()

    # ---- what is installed and on offer
    def refresh(self):
        self.installed = dict(x.split()[:2] for x in out("pacman", "-Q").splitlines() if " " in x)
        self.pkgs = {}
        row = None
        for x in out("pacman", "-Ss", "").splitlines():
            if x[:1] not in (" ", ""):
                repo, _, rest = x.partition("/")
                n, v = rest.split()[:2]
                # The first repository in pacman.conf wins, as it does for pacman.
                row = self.pkgs.setdefault(n, [repo, v, ""])
            elif row and not row[2]:
                row[2] = x.strip()
        self.flat = {}
        if shutil.which("flatpak"):
            for x in out("flatpak", "list", "--app", "--columns=application,version").splitlines():
                a, _, v = x.partition("\t")
                if "." in a:
                    self.flat[a.strip()] = v.strip() or "-"
        self.helper = next((h for h in ("yay", "paru") if shutil.which(h)), None)
        self.build()

    def where(self, pkg):
        r = self.pkgs.get(pkg)
        return None if not r else "blackarch" if r[0] == "blackarch" else "repo"

    def package(self, pkg):
        """The item for a package, made on the spot if nothing described it."""
        it = self.by_pkg.get(pkg)
        if not it:
            it = Item("p:" + pkg, pkg, ((self.pkgs.get(pkg) or ["", "", ""])[2], ""))
            self.offer(it, pkg)
            self.by_pkg[pkg] = it
        return it

    def offer(self, it, pkg):
        w = self.where(pkg) or "aur"
        it.src.setdefault(w, pkg)
        it.ver[w] = (self.pkgs.get(pkg) or ["", "", ""])[1]
        if pkg in self.installed:
            it.have[w] = self.installed[pkg]
        self.by_pkg.setdefault(pkg, it)

    def build(self):
        self.items, self.by_pkg, self.by_flat, ids = [], {}, {}, {}
        for d in indexed()[0]:
            names = (d["id"].lower(), "n:" + d["name"][0].lower())
            it = next((ids[n] for n in names if n in ids), None)
            pkg = d.get("repo")
            if pkg and pkg not in self.pkgs:
                continue
            if not it:
                it = Item("a:" + d["id"], d["name"], d["about"])
                it.app = True
                self.items.append(it)
            for n in names:
                ids.setdefault(n, it)
            # Flathub's pictures are resized for this and its icons are PNG; the
            # ones in Arch's catalogue are links to full-size files and JPEG XL.
            if d.get("flathub"):
                it.shots = d["shots"] or it.shots
                if d["icon"] and it.icon.endswith(".jxl"):
                    it.icon = d["icon"]
            for k in ("text", "icon", "shots", "by", "web", "licence", "run"):
                v, had = d[k], getattr(it, k)
                if v and v != ["", ""] and (not had or had == ("", "") or had == ["", ""]):
                    setattr(it, k, v)
            it.keys += " " + d["keys"]
            c = set(d["cats"])
            it.kinds |= {k for k, _, cs in KINDS if cs & c}
            if "chat" in it.kinds:
                it.kinds.discard("internet")
            if pkg and not ({"repo", "blackarch"} & set(it.src)):
                self.offer(it, pkg)
            if d.get("flathub") and "flathub" not in it.src:
                it.src["flathub"] = d["flathub"]
                it.ver["flathub"] = d.get("flatver", "")
                if d["flathub"] in self.flat:
                    it.have["flathub"] = self.flat[d["flathub"]]
                self.by_flat[d["flathub"]] = it
        for f, v in self.flat.items():                      # installed, and in no catalogue
            if f not in self.by_flat:
                it = self.by_flat[f] = Item("f:" + f, f.split(".")[-1])
                it.app, it.run = True, f + ".desktop"
                it.src["flathub"], it.have["flathub"] = f, v
                self.items.append(it)
        self._catalog()

    def _catalog(self):
        try:
            data = json.loads(Path(self.catalog).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = {}
        self.cats, self.tools = data.get("categories", []), []
        for t in data.get("tools", []):
            it = self.by_pkg.get(t["pkg"])
            about = (t.get("desc_en", ""), t.get("desc_ar", ""))
            if not it:
                it = Item("t:" + t["pkg"], t.get("name", t["pkg"]), about)
                if self.where(t["pkg"]) or self.helper or t["pkg"] in self.installed:
                    self.offer(it, t["pkg"])
                self.by_pkg[t["pkg"]] = it
                self.items.append(it)
            else:
                it.about = about
            it.tool = True
            it.kinds.add(t.get("category", "other"))
            it.tags = t.get("tags", ())
            self.tools.append(it)

    # ---- asking
    def kind(self, k):
        rows = [i for i in self.items if k in i.kinds and i.src]
        # Offered in two places means many people use it; those come first.
        return sorted(rows, key=lambda i: (0 if i.tool or len(i.src) > 1 else 1 if "flathub" not in i.src else 2, i.name[0].lower()))

    def mine(self, what="programs"):
        """What is installed: "programs" (with tools) or "packages"."""
        if what == "packages":
            return [self.package(p) for p in sorted(self.installed)]
        return sorted((i for i in self.items if i.have), key=lambda i: i.name[0].lower())

    def search(self, text, limit=160):
        ws = text.lower().split()
        if not ws:
            return []
        whole, seen, hits = " ".join(ws), set(), []

        def score(name, more, pkg=""):
            n = name.lower()
            if whole in (n, pkg):
                return 0
            if n.startswith(whole) or pkg.startswith(whole):
                return 1
            if all(w in n or w in pkg for w in ws):
                return 2
            return 3 if all(w in f"{n} {pkg} {more}" for w in ws) else None

        for i in self.items:
            if not i.src:
                continue
            pkg = next((v for k, v in i.src.items() if k != "flathub"), "").lower()
            s = score(i.name[0], f"{i.name[1]} {i.about[0]} {i.about[1]} {i.keys} {' '.join(i.tags)} {i.src.get('flathub', '')}".lower(), pkg)
            if s is not None:
                hits.append((s, not i.have, not (i.app or i.tool), len(i.name[0]), i))
                seen.add(i.key)
        for p, (_, _, about) in self.pkgs.items():
            if p in self.by_pkg and self.by_pkg[p].key in seen:
                continue
            s = score(p, about.lower(), p)
            if s is not None and not (s == 3 and len(whole) < 4):
                hits.append((s + 1.2 if s > 1 else s + .5, p not in self.installed, True, len(p), p))
        hits.sort(key=lambda h: h[:4])
        return [self.package(h[4]) if isinstance(h[4], str) else h[4] for h in hits[:limit]]

    def aur(self, rows):
        """Items for what the AUR answered, leaving out what is already known."""
        got = []
        for r in sorted(rows, key=lambda r: -r.get("NumVotes", 0)):
            n = r["Name"]
            if n in self.pkgs or n in self.by_pkg and self.by_pkg[n].src.get("aur") != n:
                continue
            it = self.by_pkg.get(n) or Item("p:" + n, n)
            it.about = (r.get("Description") or "", it.about[1])
            it.src["aur"], it.ver["aur"], it.web = n, r.get("Version", ""), it.web or r.get("URL") or ""
            it.by = r.get("Maintainer") or ""
            it.note = f"{r.get('NumVotes', 0)}"
            if n in self.installed:
                it.have["aur"] = self.installed[n]
            self.by_pkg[n] = it
            got.append(it)
        return got

    def desktop(self, i):
        """The item a menu entry belongs to."""
        i = i.removesuffix(".desktop") + ".desktop"
        f = i.removesuffix(".desktop")
        if f in self.flat:
            return self.by_flat.get(f)
        for d in ("/usr/share/applications", "/usr/local/share/applications"):
            if (Path(d) / i).exists():
                own = out("pacman", "-Qqo", str(Path(d) / i)).split()
                if own:
                    return self.package(own[0])
        return next((x for x in self.items if x.run == i and x.have), None)


if __name__ == "__main__":
    if "--index" in sys.argv:
        print(len(index()), "programs")
