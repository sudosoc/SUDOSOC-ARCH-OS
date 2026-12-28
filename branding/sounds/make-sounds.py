#!/usr/bin/env python3
"""
Synthesises the SUDOSOC sound theme.   make-sounds.py <outdir>

One instrument - struck steel over a low body - and one scale, D minor
without its sixth. Rising means something arrived or worked, falling
means it left or failed, and nothing outstays two seconds. The finished
files are in the repository; this is how they were made.
"""
import subprocess
import sys
from pathlib import Path

import numpy as np

R = 48000
N = {"D2": 73.42, "A2": 110, "D3": 146.83, "F3": 174.61, "G3": 196, "A3": 220, "C4": 261.63, "D4": 293.66, "E4": 329.63,
     "F4": 349.23, "G4": 392, "A4": 440, "C5": 523.25, "D5": 587.33, "E5": 659.26, "F5": 698.46, "A5": 880, "D6": 1174.66}


def steel(f, dur=.7, bright=1.0, body=.5):
    t = np.arange(int(R * dur)) / R
    out = np.zeros_like(t)
    # partials of a struck bar: not whole multiples, which is what says metal
    for ratio, amp, dec in ((1, 1, 5), (2.004, .30, 8), (2.756, .22 * bright, 13), (5.404, .12 * bright, 24), (8.93, .05 * bright, 40)):
        if f * ratio < R / 2.2:
            out += amp * np.sin(2 * np.pi * f * ratio * t) * np.exp(-dec * t / dur * .7)
    out += body * np.sin(2 * np.pi * f / 2 * t) * np.exp(-7 * t / dur)
    a = int(.003 * R)
    out[:a] *= np.linspace(0, 1, a)
    return out


def thud(dur=.35, f=70):
    t = np.arange(int(R * dur)) / R
    return np.sin(2 * np.pi * (f * t + 26 * (1 - np.exp(-t * 34)) / 34 * 3)) * np.exp(-t * 13)


def sweep(dur, up=True, lo=300, hi=5200):
    """Air moving past a blade: noise through a travelling band."""
    n = int(R * dur); rng = np.random.default_rng(7); x = rng.standard_normal(n)
    p = np.linspace(0, 1, n); p = p if up else 1 - p
    fc = lo * (hi / lo) ** p; y = np.zeros(n); bp = lp = 0.0
    for i in range(n):
        f = 2 * np.sin(np.pi * min(fc[i], R / 7) / R); hp = x[i] - lp - .5 * bp; bp += f * hp; lp += f * bp; y[i] = bp
    return y * np.sin(np.pi * np.linspace(0, 1, n)) ** 1.6


def mix(*parts):
    L = max(int(at * R) + len(s) for at, s, g in parts)
    out = np.zeros(L)
    for at, s, g in parts:
        i = int(at * R); out[i:i + len(s)] += s * g
    return out


def room(x, wet=.22):
    """A short, dark tail, slightly different in each ear."""
    out = []
    for taps in ((.031, .047, .073, .101, .139), (.037, .053, .067, .109, .149)):
        y = np.concatenate([x, np.zeros(int(.45 * R))]); d = np.zeros_like(y)
        for k, tp in enumerate(taps):
            i = int(tp * R); d[i:] += y[:-i] * (.62 ** k)
        k = np.ones(9) / 9
        out.append(y + wet * np.convolve(d, k, "same"))
    return np.stack(out, 1)


def seq(notes, gap=.09, dur=.7, **kw):
    return mix(*[(i * gap, steel(N[n], dur, **kw), .8) for i, n in enumerate(notes)])


S = {
    "desktop-login": lambda: mix((0, sweep(.9), .10), (.35, thud(.6, 55), .9), (.42, steel(N["D3"], 1.6), .55), (.50, steel(N["A3"], 1.5), .45), (.60, steel(N["D4"], 1.5), .45), (.74, steel(N["F4"], 1.6), .35)),
    "desktop-logout": lambda: mix((0, steel(N["F4"], .9), .4), (.12, steel(N["D4"], .9), .42), (.24, steel(N["A3"], 1), .45), (.38, steel(N["D3"], 1.3), .5), (.38, thud(.5, 50), .7), (.2, sweep(.8, False), .07)),
    "theme-demo": lambda: S["desktop-login"](),
    "bell": lambda: steel(N["A4"], .35, .6), "bell-window-system": lambda: steel(N["A4"], .35, .6),
    "button-pressed": lambda: steel(N["D5"], .09, .4, .1) * .5, "button-pressed-modifier": lambda: steel(N["A4"], .09, .4, .1) * .5,
    "audio-volume-change": lambda: steel(N["D5"], .16, .5, .2) * .7,
    "dialog-information": lambda: seq(["A4", "D5"], .08, .6), "dialog-question": lambda: seq(["D5", "C5", "E5"], .09, .5),
    "dialog-warning": lambda: seq(["F4", "F4"], .16, .5), "dialog-warning-auth": lambda: seq(["D4", "F4", "D4"], .11, .5),
    "dialog-error": lambda: mix((0, thud(.3), .8), (0, steel(N["F3"], .7), .6), (.13, steel(N["D3"], .9), .7)),
    "dialog-error-serious": lambda: mix((0, thud(.3), .9), (0, steel(N["F3"], .6), .6), (.13, steel(N["D3"], .7), .7), (.26, steel(N["A2"], 1.1), .8)),
    "dialog-error-critical": lambda: mix(*[(i * .22, steel(N["F3"], .4, 1.4), .8) for i in range(3)], *[(i * .22, thud(.25), .9) for i in range(3)]),
    "message-new-instant": lambda: seq(["D5", "A5"], .07, .5, body=.2), "message-new-email": lambda: seq(["A4", "D5", "F5"], .08, .6, body=.3),
    "message-contact-in": lambda: seq(["D4", "A4"], .08, .5), "message-contact-out": lambda: seq(["A4", "D4"], .08, .5),
    "message-sent-instant": lambda: mix((0, sweep(.22), .22), (.08, steel(N["D5"], .3, .5, .1), .4)),
    "message-attention": lambda: seq(["A4", "A4", "D5"], .12, .5), "message-highlight": lambda: seq(["F4", "A4"], .08, .5),
    "completion-success": lambda: seq(["D4", "F4", "A4", "D5"], .07, .9), "outcome-success": lambda: S["completion-success"](), "complete-media-burn": lambda: S["completion-success"](),
    "completion-fail": lambda: seq(["A3", "F3", "D3"], .11, .8), "outcome-failure": lambda: S["completion-fail"](), "complete-media-error": lambda: S["completion-fail"](),
    "completion-partial": lambda: seq(["D4", "F4"], .09, .6), "completion-rotation": lambda: seq(["D4", "A4", "D4"], .07, .4),
    "device-added": lambda: mix((0, thud(.12, 90), .5), (.03, seq(["D4", "A4"], .09, .5), .9)), "device-removed": lambda: mix((0, seq(["A4", "D4"], .09, .5), .9), (.12, thud(.12, 80), .5)),
    "power-plug": lambda: mix((0, sweep(.3), .12), (.1, seq(["A3", "D4", "A4"], .06, .6), .9)), "power-unplug": lambda: seq(["A4", "D4", "A3"], .07, .6),
    "battery-low": lambda: seq(["D4", "A3"], .2, .7), "battery-caution": lambda: seq(["D4", "A3", "D4", "A3"], .18, .6), "battery-full": lambda: seq(["A3", "D4", "F4", "A4"], .09, .8),
    "alarm-clock-elapsed": lambda: mix(*[(b + i * .13, steel(N["A4"] if i % 2 else N["D5"], .35), .8) for b in (0, .9) for i in range(4)]),
    "phone-incoming-call": lambda: mix(*[(b + i * .15, steel(N[n], .5), .8) for b in (0, 1.1) for i, n in enumerate(["D4", "A4", "D5", "A4"])]),
    "service-login": lambda: seq(["D4", "A4"], .07, .5), "service-logout": lambda: seq(["A4", "D4"], .07, .5), "media-insert-request": lambda: seq(["D5", "D5"], .12, .4),
    "trash-empty": lambda: mix((0, sweep(.42, False), .5), (.26, thud(.3, 60), .7)),
    "game-over-winner": lambda: seq(["D4", "F4", "A4", "D5", "F5", "A5"], .08, 1), "game-over-loser": lambda: seq(["D4", "C4", "A3", "F3", "D3"], .13, 1),
}

if __name__ == "__main__":
    out = Path(sys.argv[1]); (out / "stereo").mkdir(parents=True, exist_ok=True)
    for n, f in S.items():
        x = room(f()); x = np.tanh(x * 1.1); peak = np.abs(x).max()
        level = .50 if n.startswith(("button", "audio")) else .72
        x = x / peak * level; k = int(.05 * R); x[-k:] *= np.linspace(1, 0, k)[:, None]
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(R), "-ac", "2", "-i", "-", "-c:a", "libvorbis", "-q:a", "5", str(out / f"stereo/{n}.oga")],
                       input=x.astype("<f4").tobytes(), check=True)
    (out / "index.theme").write_text("[Sound Theme]\nName=SUDOSOC\nComment=SUDOSOC ARCH OS sounds\nInherits=ocean,freedesktop\nDirectories=stereo\nExample=theme-demo\n\n[stereo]\nOutputProfile=stereo\n")
    print(len(S), "sounds")
