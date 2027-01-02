#!/usr/bin/env python3
"""
drive.py - the hand and the eye outside the machine.

Everything here talks to QEMU over QMP: keys with send-key, the mouse with
input-send-event, and the screen with screendump. Nothing runs inside the
machine, which is the point - the login screen, the lock screen and the boot
menu only answer a real keyboard, and a helper running in the session would
never reach them.

  tests/drive.py --qmp SOCK --journey tests/journeys/x.yml --pictures DIR

It reads a journey, walks its steps, and for each one writes down how long the
screen took to answer the first time and how long it took to stop moving. A
step whose wait runs out is a failure; the screen is kept either way.
"""
import argparse
import json
import os
import re
import socket
import sys
import time
from pathlib import Path

import yaml
from PIL import Image

# The screen is a grid of 192x108 grey cells. A cell counts as moved when it
# changes by more than STEP, and the picture counts as changed when MOVED
# cells have. A whole average would not do: a dot appearing in a password box
# is three cells, and an average over the screen buries it.
STEP = 16
MOVED = 3
FLICKER = 12          # cells that wobble on their own before we touch anything
QUIET = 0.5           # still for this long means it has settled
TICK = 0.10           # how often we look

# A screen that is drawn, as against one that is written on. A text console is
# 640x480 or 720x400 with two shades in it; anything a desktop draws is the
# real mode with gradients and edges in it. Counted on a copy made by taking
# pixels, not by averaging them, so that two shades stay two shades.
DRAWN_WIDE, DRAWN_TALL, DRAWN_SHADES = 1280, 720, 24

SHIFTED = {
    '!': '1', '@': '2', '#': '3', '$': '4', '%': '5', '^': '6', '&': '7',
    '*': '8', '(': '9', ')': '0', '_': 'minus', '+': 'equal', '{': 'bracket_left',
    '}': 'bracket_right', '|': 'backslash', ':': 'semicolon', '"': 'apostrophe',
    '~': 'grave_accent', '<': 'comma', '>': 'dot', '?': 'slash',
}
PLAIN = {
    ' ': 'spc', '-': 'minus', '=': 'equal', '[': 'bracket_left',
    ']': 'bracket_right', '\\': 'backslash', ';': 'semicolon',
    "'": 'apostrophe', '`': 'grave_accent', ',': 'comma', '.': 'dot',
    '/': 'slash', '\n': 'ret', '\t': 'tab',
}


def qcodes(ch):
    """The keys to press together for one character."""
    if ch.isalpha() and ch.isascii():
        return (['shift', ch.lower()] if ch.isupper() else [ch])
    if ch.isdigit():
        return [ch]
    if ch in SHIFTED:
        return ['shift', SHIFTED[ch]]
    if ch in PLAIN:
        return [PLAIN[ch]]
    raise SystemExit(f"drive: no key for {ch!r}")


class Machine:
    """QEMU on the other end of a QMP socket."""

    def __init__(self, sock_path, shots_dir, width, height):
        self.shots = Path(shots_dir)
        self.shots.mkdir(parents=True, exist_ok=True)
        self.width, self.height = width, height
        self.frames = self.shots / ".frames"
        self.frames.mkdir(exist_ok=True)
        self.png = True
        self.n = 0
        self.seen = (0, 0, 0)
        for _ in range(60):
            try:
                self.sock = socket.socket(socket.AF_UNIX)
                self.sock.connect(str(sock_path))
                break
            except (FileNotFoundError, ConnectionRefusedError):
                time.sleep(1)
        else:
            raise SystemExit(f"drive: {sock_path} never opened")
        self.f = self.sock.makefile('rwb')
        self._read()                      # the greeting
        self.cmd('qmp_capabilities')

    def _read(self):
        while True:
            line = self.f.readline()
            if not line:
                raise SystemExit("drive: QEMU went away")
            msg = json.loads(line)
            if 'event' not in msg:
                return msg

    def cmd(self, name, **args):
        self.f.write(json.dumps({'execute': name, 'arguments': args}).encode() + b'\n')
        self.f.flush()
        reply = self._read()
        if 'error' in reply:
            raise RuntimeError(f"{name}: {reply['error']['desc']}")
        return reply.get('return')

    # --- the hand ---------------------------------------------------------
    def keys(self, names, hold=60):
        self.cmd('send-key',
                 keys=[{'type': 'qcode', 'data': k} for k in names],
                 **{'hold-time': hold})

    def press(self, combo):
        """A key, or keys held together: ret, down, meta_l+l, ctrl+alt+f2."""
        self.keys([k.strip() for k in str(combo).split('+')])

    def type(self, text, delay=0.08):
        for ch in text:
            self.keys(qcodes(ch))
            time.sleep(delay)

    def click(self, x, y):
        for axis, value, size in (('x', x, self.width), ('y', y, self.height)):
            self.cmd('input-send-event', events=[{'type': 'abs', 'data': {
                'axis': axis, 'value': int(value * 32767 / size)}}])
        for down in (True, False):
            self.cmd('input-send-event', events=[{'type': 'btn', 'data': {
                'down': down, 'button': 'left'}}])

    # --- the eye ----------------------------------------------------------
    def _dump(self, path):
        try:
            if self.png:
                self.cmd('screendump', filename=str(path), format='png')
                return path
        except RuntimeError:
            self.png = False
        ppm = path.with_suffix('.ppm')
        self.cmd('screendump', filename=str(ppm))
        return ppm

    def look(self):
        """A small grey copy of the screen, for comparing.

        Also remembers what kind of screen it was: its real size, and how many
        shades are in it. That is what tells a desktop from a boot message.
        """
        self.n += 1
        raw = self._dump(self.frames / f"f{self.n}.png")
        with Image.open(raw) as im:
            grey = im.convert('L')
            data = grey.resize((192, 108)).tobytes()
            shades = len(set(grey.resize((240, 135), Image.NEAREST).tobytes()))
            self.seen = (im.width, im.height, shades)
        raw.unlink(missing_ok=True)
        return data

    def drawn(self):
        """Is the screen being drawn on, or written on? Also how it looked."""
        w, h, shades = self.seen
        return (w >= DRAWN_WIDE and h >= DRAWN_TALL and shades >= DRAWN_SHADES,
                f"{w}x{h}, {shades} shades")

    def wait_drawn(self, limit, t0):
        """Until the screen is a drawn one. Counted from the keypress."""
        while time.monotonic() - t0 < limit:
            self.look()
            if self.drawn()[0]:
                return round(time.monotonic() - t0, 2)
            time.sleep(TICK)
        return None

    def keep(self, name):
        """A full screenshot that stays, for a person to look at."""
        return self._dump(self.shots / f"{name}.png").name

    def settle_mask(self):
        """What moves on its own: a blinking cursor, a clock, an animation.

        Taken before every step, so that a cursor blinking in a password box
        is not mistaken for the screen answering the keyboard.
        """
        frames = []
        for _ in range(3):
            frames.append(self.look())
            time.sleep(0.15)
        mask = bytearray(len(frames[0]))
        for i in range(len(mask)):
            vals = [f[i] for f in frames]
            mask[i] = 1 if max(vals) - min(vals) > FLICKER else 0
        return frames[-1], bytes(mask)

    @staticmethod
    def moved(a, b, mask):
        """How many settled cells changed between two frames."""
        return sum(1 for i, m in enumerate(mask)
                   if not m and abs(a[i] - b[i]) > STEP)

    def wait_change(self, before, mask, limit, t0):
        """Until the screen answers. The time is counted from the keypress."""
        while time.monotonic() - t0 < limit:
            if self.moved(before, self.look(), mask) >= MOVED:
                return round(time.monotonic() - t0, 2)
            time.sleep(TICK)
        return None

    def wait_still(self, mask, limit, t0):
        """Until the screen stops moving, counted from the keypress too."""
        last, since = self.look(), time.monotonic()
        while time.monotonic() - t0 < limit:
            time.sleep(TICK)
            now = self.look()
            if self.moved(last, now, mask) >= MOVED:
                since = time.monotonic()
            last = now
            if time.monotonic() - since >= QUIET:
                return round(since - t0, 2)
        return None


def wants(step, key):
    """What the step says the screen has to be, before or after it acts."""
    value = step.get(key)
    if value in (None, ''):
        return None
    if value not in ('graphical', 'text'):
        raise SystemExit(f"drive: {key}: {value!r} is not graphical or text")
    return value == 'graphical'


def run(journey, m, password):
    rows, bad = [], 0
    for i, step in enumerate(journey.get('steps', []), 1):
        name = step.get('name', f"step {i}")
        wait = step.get('wait', {}) or {}
        tag = f"{i:02d}-{re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')}"
        before, mask = m.settle_mask()
        note = []
        drawn_at = None

        # Nothing is typed into a screen that is not the one the step is for:
        # a password sent to a boot message is lost, and the step after it
        # would be judging the wrong screen.
        need = wants(step, 'before')
        if need is not None:
            is_drawn, how = m.drawn()
            if is_drawn is not need:
                note.append(f"the screen was {how}, not "
                            f"{'graphical' if need else 'text'} - nothing was typed")
                shot = m.keep(step.get('shot', tag))
                rows.append({'step': name, 'first_change_s': None, 'settled_s': None,
                             'screen': how, 'picture': shot, 'result': 'FAILED',
                             'note': note[0]})
                print(f"[ x] {i:02d} {name}  {note[0]}  {shot}", flush=True)
                bad += 1
                print("drive: stopping here; the screen above is how it was left")
                break

        t0 = time.monotonic()
        if 'text' in step:
            m.type(str(step['text']).replace('{password}', password),
                   float(step.get('type_delay', 0.08)))
        if 'key' in step:
            m.press(step['key'])
        if 'click' in step:
            m.click(*step['click'])
        if 'sleep' in step:
            time.sleep(float(step['sleep']))

        change = still = None
        if 'change' in wait:
            change = m.wait_change(before, mask, float(wait['change']), t0)
            if change is None:
                note.append(f"nothing moved in {wait['change']}s")
        if 'graphical' in wait and not note:
            drawn_at = m.wait_drawn(float(wait['graphical']), t0)
            if drawn_at is None:
                note.append(f"the screen was {m.drawn()[1]} after "
                            f"{wait['graphical']}s, still not a drawn one")
        if 'still' in wait and not note:
            still = m.wait_still(mask, float(wait['still']), t0)
            if still is None:
                note.append(f"still moving after {wait['still']}s")

        # And at the end, what the screen actually is - not that it moved.
        m.look()
        is_drawn, how = m.drawn()
        need = wants(step, 'expect')
        if need is not None and is_drawn is not need and not note:
            note.append(f"the screen is {how}, and the step wanted a "
                        f"{'graphical' if need else 'text'} one")

        shot = m.keep(step.get('shot', tag))
        ok = not note
        bad += 0 if ok else 1
        rows.append({'step': name, 'first_change_s': change, 'drawn_s': drawn_at,
                     'settled_s': still, 'screen': how, 'picture': shot,
                     'result': 'ok' if ok else 'FAILED', 'note': '; '.join(note)})
        print(f"[{'ok' if ok else ' x'}] {i:02d} {name}"
              f"  first change {change if change is not None else '-'}s"
              f"  graphical {drawn_at if drawn_at is not None else '-'}s"
              f"  settled {still if still is not None else '-'}s"
              f"  [{how}]  {shot}{'  ' + '; '.join(note) if note else ''}", flush=True)
        if not ok and not step.get('keep_going'):
            print("drive: stopping here; the screen above is how it was left")
            break
    return rows, bad


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--qmp', required=True)
    p.add_argument('--journey', required=True)
    p.add_argument('--pictures', required=True)
    p.add_argument('--width', type=int, default=1920)
    p.add_argument('--height', type=int, default=1080)
    a = p.parse_args()

    journey = yaml.safe_load(Path(a.journey).read_text())
    password = os.environ.get('TEST_PASSWORD', 'sudosoc-test-1')
    m = Machine(a.qmp, a.pictures, a.width, a.height)
    print(f"== journey: {journey.get('name', a.journey)}")
    rows, bad = run(journey, m, password)
    out = Path(a.pictures) / 'journey.json'
    out.write_text(json.dumps({'journey': journey.get('name'), 'steps': rows}, indent=1))
    print(f"== {len(rows)} steps, {bad} failed, times in {out}")
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
