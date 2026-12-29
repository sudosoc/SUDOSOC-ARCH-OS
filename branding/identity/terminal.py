"""What a palette means to a terminal: the 16 colours, and the prompt's.

A theme says nothing about terminals and gets them mixed from its own
colours. A scheme made for the terminal alone may name them under "ansi",
in the order black red green yellow blue magenta cyan white.
"""
from core import mix, rgb, rgbs

NAMES = "black red green yellow blue magenta cyan white".split()
# Styles prompt.sh knows, with what they are called on screen.
PROMPTS = {"slash": "Slash", "blocks": "Blocks", "angled": "Angled", "minimal": "Minimal", "classic": "Classic"}


def under_white(colour):
    """The colour, darkened until white letters can be read on it."""
    def light(h):
        return sum(w * ((v / 255 + .055) / 1.055) ** 2.4 for w, v in zip((.2126, .7152, .0722), rgb(h)))
    while 1.05 / (light(colour) + .05) < 4.6:
        colour = mix(colour, "#000000", .08)
    return colour


def ansi(t):
    c = t["colors"]
    return t.get("ansi") or [c["surface2"], c["error"], c["success"], c["warning"], mix(c["link"], c["deep"], .35 if t["dark"] else 0),
                             mix(c["error"], c["link"], .5), mix(c["link"], c["success"], .45), c["text"]]


def colorscheme(t, name=None, opacity=1.0, blur=False):
    """A Konsole .colorscheme."""
    c, far = t["colors"], "#FFFFFF" if t["dark"] else "#000000"
    out = [f"[General]\nDescription={name or ('SUDOSOC' if t['id'] == 'sudosoc' else 'SUDOSOC ' + t['name'])}\nOpacity={opacity:g}\nBlur={'true' if blur else 'false'}\n"]
    for k, v in [("Background", c["bg"]), ("Foreground", c["text"])] + [(f"Color{i}", v) for i, v in enumerate(ansi(t))]:
        out.append(f"[{k}]\nColor={rgbs(v)}\n")
        out.append(f"[{k}Intense]\nColor={rgbs(mix(c['border'], c['muted'], .45) if k == 'Color0' else mix(v, far, .28))}\n")
    return "\n".join(out)


def prompt(t):
    """The lines prompt.sh reads, each "r;g;b": accent, deep, link, line,
    text, muted, success, warning, plate, git, error."""
    c = t["colors"]
    v = (under_white(c["accent"]), under_white(c["deep"]), c["link"], c["line"], c["text"], c["muted"],
         c["success"], c["warning"], c["surface2"], ansi(t)[5], c["error"])
    return "".join(";".join(map(str, rgb(x))) + "\n" for x in v)
