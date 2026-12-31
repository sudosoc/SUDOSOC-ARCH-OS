#!/usr/bin/env python3
"""
os.sudosoc.com, made from this repository.

    pip install -r site/requirements.txt
    python3 site/build.py [folder]        site/out if none is given

The guides are docs/*.md, the manual is what every command says about itself,
the changes are CHANGELOG.md and the licence is LICENSE. Nothing is written
twice, so the site cannot say something else than the system does. Only what
has no other home is in site/pages.
"""
import ast
import html
import json
import re
import shutil
import sys
from pathlib import Path

import markdown
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SITE, OUT = ROOT / "site", Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "site/out"
GIT = "https://github.com/sudosoc/SUDOSOC-ARCH-OS"
URL = "https://os.sudosoc.com"
VERSION = (ROOT / "VERSION").read_text().strip()

# file, address, name in the list, one line
GUIDES = (
    ("INSTALL.md", "install", "Install", "What it needs, every option, updating and removing"),
    ("PROGRAMS.md", "docs/programs", "Programs, menu and dock", "Arsenal, and making the desktop yours"),
    ("TERMINAL.md", "docs/terminal", "The terminal", "The status bar, the scope, keys and colours"),
    ("LOOK.md", "docs/look", "The look", "Themes, wallpapers, boot splash, making your own"),
    ("SECURITY.md", "docs/protection", "Protection", "The two modes, what is hardened and what is not"),
    ("RECOVERY.md", "docs/updates", "Updates and the way back", "News first, snapshots, what changed, a spare kernel"),
    ("TROUBLESHOOTING.md", "docs/trouble", "When something is wrong", "Ways out, and the known limits"),
    ("ARCHITECTURE.md", "docs/inside", "How it is put together", "The folders, the rules, adding to it"),
)
LINKS = {f: f"/{a}/" for f, a, *_ in GUIDES} | {"CHANGELOG.md": "/changes/", "README.md": "/", "LICENSE": "/licence/"}
MORE = (("docs", "All guides"), ("manual", "Manual"), ("hardware", "Hardware"), ("changes", "Changes"))
index = []


def esc(s):
    return html.escape(s, quote=True)


def slug(s, _=None):
    return re.sub(r"[^\w]+", "-", re.sub(r"<[^>]+>|`", "", s).lower()).strip("-")


def page(where, title, about, body, side="", kind="doc"):
    """One page in the frame they all share."""
    top = "".join(f'<a href="/{a}/"{" aria-current=page" if where == a or a == "docs" and where.startswith("docs/") else ""}>{n}</a>'
                  for a, n in (("install", "Install"), ("docs", "Guides"), ("manual", "Manual"), ("changes", "Changes")))
    head = f"{title} - SUDOSOC OS" if where else "SUDOSOC OS - Linux, Windows and Android programs on one desktop"
    link = f"{URL}/{where}/" if where else URL + "/"
    out = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(head)}</title>
<meta name="description" content="{esc(about)}">
<link rel="canonical" href="{link}">
<meta property="og:title" content="{esc(head)}"><meta property="og:description" content="{esc(about)}">
<meta property="og:image" content="{URL}/img/launcher.jpg"><meta property="og:type" content="website"><meta property="og:url" content="{link}">
<meta name="theme-color" content="#0A0B0D">
<link rel="icon" href="/logo.svg" type="image/svg+xml">
<link rel="preload" href="/fonts/chakra-600.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/site.css">
<script src="/site.js" defer></script>
</head>
<body class="{kind}">
<a class="skip" href="#main">Skip to the text</a>
<header><div class="wide">
<a class="brand" href="/"><img src="/logo.svg" alt="" width="34" height="34"><span>SUDO<b>SOC</b> OS</span></a>
<nav aria-label="Main">{top}<a href="{GIT}">GitHub</a></nav>
</div></header>
<div class="wide frame">
{side}
<main id="main">
{body}
</main>
</div>
<footer><div class="wide">
<nav aria-label="Everything"><a href="/hardware/">Hardware</a><a href="/report/">Report a problem</a><a href="/licence/">Licence</a><a href="https://sudosoc.com">sudosoc.com</a><a href="mailto:ceo@sudosoc.com">Contact</a></nav>
<p>Version {VERSION}. Based on Arch Linux, and not an official Arch Linux project. This site sets no cookies and counts nobody.</p>
</div></footer>
</body>
</html>
"""
    to = OUT / where / "index.html" if where != "404" else OUT / "404.html"
    to.parent.mkdir(parents=True, exist_ok=True)
    to.write_text(out)


def aside(where, heads=()):
    rows = []
    for _, a, n, _ in GUIDES:
        here = a == where
        rows.append(f'<li><a href="/{a}/"{" aria-current=page" if here else ""}>{n}</a>')
        if here and heads:
            rows.append("<ul>" + "".join(f'<li><a href="#{i}">{t}</a></li>' for i, t in heads) + "</ul>")
        rows.append("</li>")
    rest = "".join(f'<li><a href="/{a}/"{" aria-current=page" if a == where else ""}>{n}</a>' + ("<ul>" + "".join(f'<li><a href="#{i}">{t}</a></li>' for i, t in heads) + "</ul>" if a == where and heads and a == "manual" else "") + "</li>" for a, n in MORE)
    return f"""<aside><details class="contents" open><summary>Contents</summary>
<form role="search"><label for="find">Search the guides and the manual</label><input id="find" type="search" autocomplete="off" placeholder="Search"></form>
<ol id="found" hidden></ol>
<ul class="toc">{''.join(rows)}{rest}</ul></details></aside>"""


def text(md):
    """Markdown as a page: (html, title, headings). Links lead to this site."""
    def link(m):
        name, _, at = m[1].partition("#")
        base = name.rsplit("/", 1)[-1]
        if base in LINKS:
            return f"]({LINKS[base]}{'#' + at if at else ''})"
        if "screenshots/" in name:
            return f"](/img/{base})"
        return m[0] if "://" in m[1] or m[1].startswith(("#", "/", "mailto:")) else f"]({GIT}/blob/main/{name.lstrip('./')})"
    md = re.sub(r"\]\(([^)\s]+)\)", link, md)
    h = markdown.markdown(md, extensions=["tables", "fenced_code", "toc", "sane_lists"], extension_configs={"toc": {"slugify": slug}})
    h = re.sub(r"<table>.*?</table>", lambda m: f'<div class="scroll" tabindex="0">{m[0]}</div>', h, flags=re.S)
    h = re.sub(r'<img alt="([^"]*)" src="/img/([^"]+)"\s*/?>', lambda m: picture(m[2].rsplit(".", 1)[0], m[1]), h)
    title = re.search(r"<h1[^>]*>(.*?)</h1>", h)
    return h, html.unescape(re.sub("<[^>]+>", "", title[1])) if title else "", re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', h)


def remember(where, name, h):
    """What the search looks through: every heading with the words under it."""
    for part in re.split(r"(?=<h[1-3] id=)", h):
        m = re.match(r'<h([1-3]) id="([^"]+)">(.*?)</h\1>', part)
        if not m:
            continue
        plain = lambda s: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()
        index.append([f"/{where}/" + (f"#{m[2]}" if m[1] != "1" else ""), name, plain(m[3]), plain(part[m.end():])[:900]])


def picture(name, alt, wide=960, first=False):
    src = ROOT / f"docs/screenshots/{name}.jpg"
    to = OUT / "img"
    to.mkdir(parents=True, exist_ok=True)
    im = Image.open(src).convert("RGB")
    w, h = im.size
    if not (to / f"{name}.webp").exists():
        im.save(to / f"{name}.webp", quality=84, method=6)
        im.resize((wide, h * wide // w), Image.LANCZOS).save(to / f"{name}-{wide}.webp", quality=80, method=6)
        shutil.copy(src, to / f"{name}.jpg")
    return (f'<a class="shot" href="/img/{name}.webp"><img src="/img/{name}-{wide}.webp" srcset="/img/{name}-{wide}.webp {wide}w, /img/{name}.webp {w}w" sizes="(max-width: 1000px) 94vw, 900px" '
            f'width="{w}" height="{h}" alt="{esc(alt)}"{" fetchpriority=high" if first else " loading=lazy"}></a>')


# ---------------------------------------------------------------- the manual

def says(f, here=None):
    """What a command prints about itself: its first comment, or its docstring."""
    s = f.read_text()
    if here:                                    # a command the installer writes out
        s = re.search(rf"^\s*write_root_file {re.escape(here)} <<'(\w+)'\n(.*?)^\1$", s, re.S | re.M)[2]
    if f.suffix == ".py" or s.startswith("#!/usr/bin/env python"):
        return ast.get_docstring(ast.parse(s)) or ""
    if u := re.search(r"<<'USAGE'\n(.*?)^USAGE$", s, re.S | re.M):
        return u[1].strip()
    out = []
    for r in s.splitlines()[1:]:
        if not r.startswith("#"):
            break
        out.append(r[2:])
    return "\n".join(out).strip()


COMMANDS = (
    ("Every day", (("sudosoc", "bin/sudosoc"), ("sudosoc update", "bin/sudosoc-update"), ("sudosoc open", "apps/common/open_with.py"), ("sudosoc share", "bin/sudosoc-share"), ("sudosoc everyday", "bin/sudosoc-everyday"), ("sudosoc-filetypes", "bin/sudosoc-filetypes"), ("sudosoc preview", "apps/preview/preview.py"), ("sudosoc grab", "bin/sudosoc-grab"), ("sudosoc search", "bin/sudosoc-search"), ("sudosoc bring", "bin/sudosoc-bring"))),
    ("Networks", (("sudosoc vpn", "bin/sudosoc-vpn"), ("sudosoc lan", "bin/sudosoc-lan"))),
    ("The desktop", (("sudosoc theme", "bin/sudosoc-theme"), ("sudosoc menu", "apps/common/menu.py"), ("sudosoc dock", "apps/common/dock.py"), ("sudosoc bar", "apps/common/bar.py"), ("sudosoc control", "bin/sudosoc-control"), ("sudosoc lock", "bin/sudosoc-lock"),
                     ("sudosoc keys", "apps/common/keys.py"), ("sudosoc hands", "bin/sudosoc-hands"),
                     ("sudosoc terminal", "apps/terminal/sudosoc_terminal.py"), ("sudosoc monitor", "apps/monitor/monitor.py"))),
    ("Security work", (("sudosoc mode", ("installer/stages/55-hardening.sh", "/usr/local/bin/sudosoc-mode")), ("sudosoc scope", "bin/sudosoc-scope"), ("sudosoc inspect", "apps/common/inspect_file.py"))),
    ("This machine", (("sudosoc hardware", "bin/sudosoc-hardware"), ("sudosoc startup", "bin/sudosoc-startup"), ("sudosoc hibernate", "bin/sudosoc-hibernate"))),
    ("The way back", (("sudosoc fix", "bin/sudosoc-fix"), ("sudosoc clean", "bin/sudosoc-clean"), ("sudosoc snapshot", "bin/sudosoc-snapshot"), ("sudosoc history", "bin/sudosoc-history"), ("sudosoc doctor", "bin/sudosoc-doctor"))),
    ("Android", (("sudosoc android", ("installer/stages/40-android.sh", "/usr/local/bin/sudosoc-android")),)),
)


def manual():
    out = ['<h1 id="manual">Manual</h1>', "<p>Every command, in its own words: this is what each prints when you ask it for help. "
           "The dash is optional, so <code>sudosoc-dock</code> and <code>sudosoc dock</code> are the same.</p>"]
    heads = []
    for group, l in COMMANDS:
        out.append(f'<h2 id="{slug(group)}">{group}</h2>')
        heads.append((slug(group), group))
        for name, src in l:
            f, here = (src, None) if isinstance(src, str) else src
            t = says(ROOT / f, here)
            m = re.match(r"^(?:[\w-]+(?: Terminal| with\.\.\.)?|SUDOSOC ARCH OS) - (.*?)(?:\n\s*\n|\n(?=  )|$)", t, re.S)
            line = re.sub(r"\s+", " ", m[1]) if m else ""
            rest = t[m.end():].strip("\n") if m else t
            out.append(f'<section class="cmd"><h3 id="{slug(name)}"><code>{name}</code></h3>' + (f"<p>{esc(line[:1].upper() + line[1:])}</p>" if line else "") + f'<pre tabindex="0"><code>{esc(rest)}</code></pre></section>')
    return "\n".join(out), heads


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(SITE / "static", OUT)
    for i, (f, where, name, about) in enumerate(GUIDES):
        h, title, heads = text((ROOT / "docs" / f).read_text())
        remember(where, title, h)
        near = "".join(f'<a href="/{GUIDES[j][1]}/"><span>{w}</span>{GUIDES[j][2]}</a>' for j, w in ((i - 1, "Before"), (i + 1, "Next")) if 0 <= j < len(GUIDES))
        page(where, title, about, h + f'<nav class="near" aria-label="Other guides">{near}</nav><p class="edit"><a href="{GIT}/edit/main/docs/{f}">Correct this page</a></p>', aside(where, heads))
    h, heads = manual()
    remember("manual", "Manual", h)
    page("manual", "Manual", "Every sudosoc command and what it takes", h, aside("manual", heads))
    h, _, heads = text((ROOT / "CHANGELOG.md").read_text())
    page("changes", "Changes", "What each version of SUDOSOC OS brought", h, aside("changes"))
    for f in sorted((SITE / "pages").glob("*.md")):
        where = f.stem
        raw = f.read_text().replace("{version}", VERSION)
        if where == "licence":
            raw = raw.replace("{licence}", "```\n" + (ROOT / "LICENSE").read_text().strip() + "\n```")
        h, title, heads = text(raw)
        if where != "404":
            remember(where, title, h)
        page(where, title, re.sub(r"\s+", " ", re.sub("<[^>]+>", "", re.search(r"<p>(.*?)</p>", h, re.S)[1])), h, "" if where == "404" else aside(where))
    cards = "".join(f'<li><a href="/{a}/"><b>{n}</b><span>{t}</span></a></li>' for _, a, n, t in GUIDES) + '<li><a href="/manual/"><b>Manual</b><span>Every command and what it takes</span></a></li>'
    page("docs", "Guides", "Guides to SUDOSOC OS", f'<h1>Guides</h1><p>They come from the same folder as the system, so they describe version {VERSION}.</p><ul class="list">{cards}</ul>', aside("docs"))
    home = (SITE / "pages/home.html").read_text().replace("{version}", VERSION).replace("{git}", GIT)
    home = re.sub(r'\{picture ([\w-]+)( first)? "([^"]*)"\}', lambda m: picture(m[1], m[3], first=bool(m[2])), home)
    tools = json.loads((ROOT / "apps/common/toolbox.json").read_text())
    count = len({t for d in tools["tabs"] for x in d["tabs"] for t in x["tools"]})
    page("", "", "An Arch-based system that runs Linux, Windows and Android software side by side, with a security toolkit you can lock away.", home.replace("{tools}", str(count)), kind="home")
    (OUT / "search.json").write_text(json.dumps(index, separators=(",", ":")))
    pages = sorted(p.parent.relative_to(OUT).as_posix() for p in OUT.rglob("index.html"))
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{URL}/{'' if p == '.' else p + '/'}</loc></url>" for p in pages) + "</urlset>\n")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {URL}/sitemap.xml\n")
    # A link that leads nowhere stops the build, and with it the site.
    bad = []
    ids = {p: set(re.findall(r'\bid="([^"]+)"', p.read_text())) for p in OUT.rglob("*.html")}
    for p in ids:
        for l in re.findall(r'(?:href|src)="([/#][^"]*)"', p.read_text()):
            a, _, at = l.partition("#")
            to = p if not a else OUT / a.lstrip("/") if not a.endswith("/") else OUT / a.lstrip("/") / "index.html"
            if not to.exists() or at and at not in ids.get(to, ()):
                bad.append(f"{p.relative_to(OUT)}: {l}")
    if bad:
        sys.exit("Links that lead nowhere:\n  " + "\n  ".join(bad))
    print(f"{len(pages)} pages, {len(index)} places to find, version {VERSION}")


if __name__ == "__main__":
    main()
