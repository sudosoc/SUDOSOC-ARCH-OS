#!/usr/bin/env python3
"""
The part of the one search that is ours: security tools, installed or not, the
pages of Settings, and things to do. The search box of the menu and Alt+Space
both ask it, over D-Bus (org.kde.krunner1); programs, files and sums come from
KDE's own parts, side by side with this.

  runner.py WORDS   what it would answer, for trying it out

It is started when it is first asked and leaves after ten quiet minutes.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIB = Path("/usr/lib/sudosoc")
sys.path[:0] = [str(p) for p in (LIB, HERE.parent / "common") if p.is_dir()]

NAME, PATH, IFACE = "com.sudosoc.search", "/runner", "org.kde.krunner1"

# (what it is called, other words for it, picture, command)
DO = (
    ("Lock the screen", "leave away", "lock", "loginctl lock-session"), ("Log out", "sign out leave session end", "logout", "qdbus6 org.kde.LogoutPrompt /LogoutPrompt promptLogout"),
    ("Restart", "reboot start again", "restart", "qdbus6 org.kde.LogoutPrompt /LogoutPrompt promptReboot"), ("Turn off", "shut down shutdown power off", "power", "qdbus6 org.kde.LogoutPrompt /LogoutPrompt promptShutDown"),
    ("Sleep", "suspend standby", "sleep", "systemctl suspend"), ("Screenshot", "capture picture of the screen snip", "camera", "spectacle -r"), ("Copy text from the screen", "ocr read words picture", "text", "sudosoc-grab"),
    ("Dark mode", "night theme black", "moon", "sudosoc-theme dark"), ("Light mode", "day theme white bright", "sun", "sudosoc-theme light"), ("Night light on", "warm blue eyes evening", "moon", "sudosoc-control night on"), ("Night light off", "warm blue eyes evening", "sun", "sudosoc-control night off"),
    ("Mute the sound", "silent quiet volume", "volume-off", "sudosoc-control mute on"), ("Let the sound be heard", "unmute volume", "volume", "sudosoc-control mute off"), ("Turn Wi-Fi on", "wireless network internet", "wifi", "sudosoc-control wifi on"), ("Turn Wi-Fi off", "wireless network", "wifi-off", "sudosoc-control wifi off"),
    ("Turn Bluetooth on", "headphones pair", "bluetooth", "sudosoc-control bluetooth on"), ("Turn Bluetooth off", "", "bluetooth", "sudosoc-control bluetooth off"), ("Update everything", "upgrade new version packages", "download", "sudosoc-settings Updates"),
    ("All shortcuts", "keys keyboard hotkeys board", "keyboard", "sudosoc-keys"), ("Empty the trash", "clean delete", "trash", "sudosoc-settings 'Clean up'"),
)
# What people want to do, and the tools for it. Names of Arch and BlackArch.
ASK = {
    "scan ports open hosts machines network": "nmap rustscan masscan naabu", "find devices machines in network who is on my": "netdiscover arp-scan nmap", "sniff capture packets traffic network": "wireshark-qt tcpdump bettercap", "crack password hash": "hashcat john hashcat-utils", "guess brute force login password online": "hydra medusa ncrack",
    "crack wifi wireless password handshake": "aircrack-ng hcxtools wifite", "find hidden folders directories web pages": "feroxbuster gobuster ffuf dirsearch", "sql injection database": "sqlmap", "intercept proxy web requests": "burpsuite zaproxy mitmproxy", "scan website web vulnerabilities": "nuclei nikto wapiti zaproxy", "find subdomains domain names dns": "subfinder amass dnsx",
    "reverse engineer disassemble binary program": "ghidra radare2 rizin-cutter", "debug program binary": "gdb pwndbg", "firmware extract unpack": "binwalk", "memory dump ram analyse forensics": "volatility3", "recover deleted files disk": "testdisk foremost scalpel", "disk image forensics analyse": "autopsy sleuthkit", "find malware virus scan rules": "yara clamav", "rootkit check hidden": "rkhunter chkrootkit",
    "audit harden my system security": "lynis", "intrusion detection network ids": "suricata snort zeek", "find username account social people": "sherlock maigret", "email address leaks osint": "holehe h8mail theharvester", "exploit framework payload": "metasploit", "search exploits known vulnerability": "exploitdb", "active directory windows domain": "bloodhound netexec impacket", "smb shares windows": "smbclient enum4linux-ng netexec",
    "hide in picture steganography": "steghide stegseek zsteg", "metadata photo exif": "perl-image-exiftool", "encrypt file": "age gnupg", "tunnel pivot through": "chisel ligolo-ng proxychains-ng", "android apk decompile": "jadx apktool", "bluetooth attack": "bettercap", "serial uart hardware": "minicom flashrom", "spi flash chip read": "flashrom",
    "disk space large folders": "ncdu", "record screen video": "obs-studio", "edit photo": "gimp",
}
SMALL = {"a", "an", "the", "to", "of", "in", "on", "my", "for", "is", "how", "do", "i", "and", "with", "from", "what", "it"}


def load(p, d):
    try:
        return json.loads(Path(p).read_text())
    except (OSError, ValueError):
        return d


def root(w):
    """scanning, scans, scanner: scan. Enough for matching, not for grammar."""
    for e in ("ning", "ing", "ners", "ner", "ers", "er", "ies", "es", "s", "ed"):
        if w.endswith(e) and len(w) - len(e) >= 3:
            return w[:-len(e)]
    return w


def words(t):
    return re.findall(r"[\w+.-]+", t.lower().replace("wi-fi", "wifi"))


class Index:
    def __init__(self):
        box = load(LIB / "toolbox.json", None) or load(HERE.parent / "common/toolbox.json", {"tools": {}})
        self.tools = {n: a if isinstance(a, str) else a[0] for n, a in box["tools"].items()}
        self.names, self.tags = {n: n for n in self.tools}, {}
        for t in (load(LIB / "arsenal/catalog.json", None) or load(HERE.parent / "arsenal/catalog.json", {"tools": []}))["tools"]:
            n = t["pkg"]
            self.tools[n], self.names[n] = t["desc_en"], t["name"]
            self.tags[n] = " ".join(t["tags"]) + " " + t["desc_ar"]
        self.pages = load("/usr/share/sudosoc/settings.json", [])
        self.ask = [([root(w) for w in words(k) if w not in SMALL], v.split()) for k, v in ASK.items()]
        self.know = {n: {root(w) for w in words(f"{n} {self.names[n]} {a} {self.tags.get(n, '')}")} for n, a in self.tools.items()}

    @staticmethod
    def here():
        try:
            return {re.sub(r"-[^-]+-[^-]+$", "", p.name) for p in Path("/var/lib/pacman/local").iterdir()}
        except OSError:
            return set()

    def find(self, text):
        """[(id, name, line, picture, how sure 0-1, exact)]"""
        said = text.lower().strip()
        want = [root(w) for w in words(said) if w not in SMALL]
        if len(said) < 2 or not want:
            return []
        fits = lambda know: all(any(k.startswith(w) for k in know) for w in want)       # noqa: E731
        out, got = [], {}
        for n, know in self.know.items():
            if n.startswith(said) or self.names[n].lower().startswith(said):
                got[n] = .92 if said in (n, self.names[n].lower()) else .8
            elif len(said) > 3 and fits(know):
                got[n] = .5
        if len(want) > 1 or len(want[0]) > 4:
            for asks, tools in self.ask:
                hit = sum(any(a.startswith(w) or w.startswith(a) and len(a) > 3 for a in asks) for w in want)
                if hit == len(want):
                    for i, n in enumerate(tools):
                        got[n] = max(got.get(n, 0), .78 - i * .04)
        have = self.here() if got else set()
        for n, s in got.items():
            on = n in have
            out.append(("tool:" + n, self.names.get(n, n), ("" if on else "Not installed. ") + (self.tools.get(n) or "In Arsenal"), "sudosoc-glyph-" + ("terminal" if on else "download"), s + (.05 if on else -.1 if .78 < s < .9 else 0), s > .9))
        out = sorted(out, key=lambda x: -x[4])[:6]
        for p in self.pages:
            t = p["title"].lower()
            s = .95 if t == said else .82 if t.startswith(said) else .79 if set(words(p["words"])) >= set(words(said)) else .6 if len(said) > 2 and fits([root(w) for w in words(f"{t} {p['words']} {p['section']}")]) else 0
            if s:
                out.append(("page:" + p["title"], p["title"], "Settings  /  " + p["section"], p["icon"], s, s > .9))
        for i, (n, more, g, _) in enumerate(DO):
            s = .9 if n.lower().startswith(said) else .66 if len(said) > 2 and fits([root(w) for w in words(f"{n} {more}")]) else 0
            if s:
                out.append((f"do:{i}", n, "Do it now", "sudosoc-glyph-" + g, s, False))
        return sorted(out, key=lambda x: -x[4])[:10]


def go(i):
    kind, _, what = i.partition(":")
    cmd = {"tool": lambda: ["sudosoc-menu", "run", what], "page": lambda: ["sudosoc-settings", what], "do": lambda: ["sh", "-c", DO[int(what)][3]]}[kind]()
    subprocess.Popen(cmd, start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def serve():
    import dbus
    import dbus.service
    from dbus.mainloop.glib import DBusGMainLoop
    from gi.repository import GLib
    DBusGMainLoop(set_as_default=True)
    loop, last = GLib.MainLoop(), [0]

    class Runner(dbus.service.Object):
        index = Index()

        def alive(self):
            if last[0]:
                GLib.source_remove(last[0])
            last[0] = GLib.timeout_add_seconds(600, loop.quit)

        @dbus.service.method(IFACE, in_signature="s", out_signature="a(sssida{sv})")
        def Match(self, text):
            self.alive()
            return [(i, n, g, 100 if exact else 70 if s > .7 else 30, float(s), {"subtext": dbus.String(line, variant_level=1), "category": dbus.String({"t": "Tools", "p": "Settings", "d": "Do"}[i[0]], variant_level=1)})
                    for i, n, line, g, s, exact in self.index.find(str(text))]

        @dbus.service.method(IFACE, out_signature="a(sss)")
        def Actions(self):
            self.alive()
            return dbus.Array([], signature="(sss)")

        @dbus.service.method(IFACE, in_signature="ss")
        def Run(self, i, _action):
            go(str(i))

        # A corner of the screen or a gesture: see sudosoc-hands.
        @dbus.service.method("com.sudosoc.hands", in_signature="s")
        def Do(self, spot):
            self.alive()
            subprocess.Popen(["sudosoc-hands", "do", str(spot)], start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    name = dbus.service.BusName(NAME, dbus.SessionBus(), do_not_queue=True)
    Runner(name, PATH).alive()
    loop.run()


if __name__ == "__main__":
    if len(sys.argv) > 1:
        for r in Index().find(" ".join(sys.argv[1:])):
            print(f"  {r[4]:.2f}  {r[1]:<28}{r[2][:90]}")
    else:
        serve()
