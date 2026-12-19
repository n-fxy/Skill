#!/usr/bin/env python3
"""Normal gameplay edit with a little comedy (no animated-montage look).

The user's own game recording stays on screen the whole time; on top of it:
  * cuts / fast-forward (x2..x6, with a "x5" badge) / slow-motion replays / freeze holds
  * smooth zooms onto towers or fights, punch-zooms, screen shake, white flash
  * meme captions: white Kurdish/Arabic/Latin text with a thick black outline + colour emoji
  * reaction stickers: the pack's animated Clash Royale emotes (laughing king, crying goblin...)
  * meme sounds, all synthesized here (no third-party audio): boom, sad trombone, record
    scratch, heartbeat, air horn, ta-da, ding, boing, fast-forward zip, slow-mo tape stop
  * the game's own audio, loudness-normalised; sped up with pitch kept for fast-forward,
    pitched down for slow-motion

    python3 gameplay_edit.py plan.json -o out.mp4 [--stills 3.5,40 --stills-dir D]

plan.json
{
  "src": "game.mp4",            // the recording (any size; fitted to the frame height)
  "res": [1080, 1920], "fps": 30,
  "crop": [0, 52, 384, 840],    // optional: part of the source frame to show (source px)
  "segments": [                 // in order; source times in seconds
    {"from": 0.5, "to": 3, "speed": 1},
    {"from": 3, "to": 9, "speed": 5},                 // speed >= 3 shows the fast-forward badge
    {"from": 178.4, "to": 180.8, "speed": 0.5, "replay": true},   // slow-motion replay
    {"hold": 1.6, "at": 22.6, "zoom": [90, 601, 2.6], "gray": true},  // mid-video meme freeze:
                                                      //   grey, punch-in on a spot, silent game audio
    {"from": 71.0, "to": 71.9, "speed": 1, "zoom": [89, 300, 2.8]},  // "again!" repeat, zoomed
    {"hold": 2.0, "at": 184.0}                          // freeze frame (the last hold = end card)
  ],                            // a gap between segments = jump cut ("cut_sfx": "whoosh" on each)
  "zooms": [ {"from": 15.4, "to": 19.3, "cx": 300, "cy": 260, "z": 1.6, "ease": 0.35,
              "replay": false} ],                       // cx/cy in source px
  "events": [                   // "at" = source time (first pass; "replay": true = the replay)
                                // or "out" = output time
    {"at": 16.0, "type": "caption", "text": "بووم!", "emoji": "💥", "dur": 1.6,
     "y": 0.36, "size": 96, "color": "yellow", "tilt": -4},
    {"at": 16.0, "type": "sticker", "name": "emote_goblin_laugh_anim", "x": 0.8, "y": 0.62,
     "size": 300, "dur": 2.0},
    {"at": 16.0, "type": "sfx", "kind": "boom", "db": -4},
    {"at": 16.0, "type": "shake", "dur": 0.45, "amp": 16},
    {"at": 16.0, "type": "flash", "dur": 0.18},
    {"at": 16.0, "type": "punch", "dur": 0.3, "amount": 0.12},
    // meme pictures (free sources only: Noto emoji, drawn here, the CR pack)
    {"at": 16.0, "type": "sticker", "emoji": "🗿", "x": 0.5, "y": 0.5, "size": 420, "dur": 1.2},
    {"at": 16.0, "type": "rain", "emoji": "💀😭", "count": 26, "dur": 2.2},
    {"at": 16.0, "type": "shades", "sx": 300, "sy": 300, "size": 1.0, "dur": 2.5},   // deal-with-it glasses
    {"at": 16.0, "type": "circle", "sx": 300, "sy": 250, "r": 40, "dur": 1.8, "arrow": "left"},
    // real meme sounds / meme clips the user asked for (downloaded per video into the work dir)
    {"at": 58.4, "type": "sfx", "file": "memes/fahhh.mp3", "db": -7, "duck": -9, "trim": [0, 2.0]},
    {"at": 90.0, "type": "sticker", "video": "memes/huh_cat.mp4", "x": 0.75, "y": 0.6, "size": 360,
     "dur": 2.0},                                     // framed meme clip (mp4/gif), loops
    {"at": 68.6, "type": "card", "video": "memes/card_few.mp4", "dur": 1.9},   // full-width time card
    {"hold_at": 22.6, "off": 0.2, "type": "sfx", "file": "memes/censor.mp3"}, // timed inside a freeze
    {"seg": 5, "off": 0.55, "type": "fry", "dur": 0.7}   // in segment #5 (e.g. a zoomed repeat)
  ],
  "music": [{"file": "memes/sneaky_snitch.mp3", "at": 2, "to": 68, "db": -17}],  // looped bed
  "ff_badge": true, "replay_badge": "بە هێواشی", "cut_sfx": "whoosh",
  "end": {"text": "@janaral_cr", "sub": "فۆڵۆ بکە بۆ یاری زیاتر", "y": 0.62}   // on the last hold
}
Captions pop with a soft "pop" sound unless "sfx": false. sx/sy are source-frame pixels and follow
zooms. Meme photos of real people or other creators are never downloaded; a user's own meme
image can be used as a sticker with "image": "file.png".
"""
import argparse
import json
import math
import os
import subprocess
import sys
import tempfile

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from royale import audio as A  # noqa: E402
from royale.icons import load_sequence, resolve, cr_manifest  # noqa: E402
from royale.style import draw_kwargs, font_for  # noqa: E402

EMOJI_FONT = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
COLORS = {"white": (255, 255, 255), "yellow": (255, 222, 50), "red": (255, 76, 76),
          "green": (110, 240, 110), "blue": (110, 190, 255), "orange": (255, 160, 40)}


# ----------------------------------------------------------------------------- helpers
def ease_back(x, s=1.9):
    x = min(max(x, 0.0), 1.0) - 1
    return 1 + x * x * ((s + 1) * x + s)


def smooth(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height,r_frame_rate:format=duration", "-of", "json", path],
                         capture_output=True, check=True, text=True).stdout
    j = json.loads(out)
    st = j["streams"][0]
    n, d = st["r_frame_rate"].split("/")
    return int(st["width"]), int(st["height"]), float(n) / float(d), float(j["format"]["duration"])


class Reader:
    """Sequential RGB frame reader with re-seek for going backwards (replays)."""

    def __init__(self, path, w, h, fps):
        self.path, self.w, self.h, self.fps = path, w, h, fps
        self.p, self.idx, self.cur = None, -1, None

    def _open(self, i):
        if self.p:
            self.p.kill()
        ss = max(0.0, i / self.fps)
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{ss:.4f}", "-i", self.path, "-an",
                                   "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        self.idx = int(round(ss * self.fps)) - 1

    def get(self, i):
        if self.p is None or i < self.idx or i > self.idx + 240:
            self._open(i)
        fs = self.w * self.h * 3
        while self.idx < i:
            buf = self.p.stdout.read(fs)
            if len(buf) < fs:
                break
            self.cur = np.frombuffer(buf, np.uint8).reshape(self.h, self.w, 3)
            self.idx += 1
        return self.cur

    def close(self):
        if self.p:
            self.p.kill()


def rgba_np(im):
    a = np.asarray(im.convert("RGBA"), np.float32) / 255.0
    a[..., :3] *= a[..., 3:4]          # premultiplied
    return a


def blend(canvas, spr, cx, cy, scale=1.0, alpha=1.0, rot=0.0):
    """Composite a premultiplied float RGBA sprite centred at (cx, cy) onto a uint8 RGB canvas."""
    if alpha <= 0.003 or scale <= 0.01:
        return
    h, w = spr.shape[:2]
    if abs(scale - 1) > 1e-3 or abs(rot) > 0.05:
        M = cv2.getRotationMatrix2D((w / 2, h / 2), rot, scale)
        nw, nh = int(w * scale * 1.0 + abs(math.sin(math.radians(rot))) * h * scale) + 4, \
            int(h * scale + abs(math.sin(math.radians(rot))) * w * scale) + 4
        M[0, 2] += nw / 2 - w / 2
        M[1, 2] += nh / 2 - h / 2
        spr = cv2.warpAffine(spr, M, (nw, nh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        h, w = nh, nw
    x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
    H, W = canvas.shape[:2]
    sx0, sy0 = max(0, -x0), max(0, -y0)
    dx0, dy0 = max(0, x0), max(0, y0)
    dx1, dy1 = min(W, x0 + w), min(H, y0 + h)
    if dx1 <= dx0 or dy1 <= dy0:
        return
    s = spr[sy0:sy0 + dy1 - dy0, sx0:sx0 + dx1 - dx0]
    roi = canvas[dy0:dy1, dx0:dx1].astype(np.float32)
    a = s[..., 3:4] * alpha
    roi = roi * (1 - a) + s[..., :3] * 255.0 * alpha
    canvas[dy0:dy1, dx0:dx1] = np.clip(roi, 0, 255).astype(np.uint8)


_EMO = {}


def emoji_img(e, h):
    key = (e, int(h))
    if key not in _EMO:
        f = ImageFont.truetype(EMOJI_FONT, 109)
        bb = f.getbbox(e)
        im = Image.new("RGBA", (bb[2] - bb[0] + 20, bb[3] - bb[1] + 20), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((10 - bb[0], 10 - bb[1]), e, font=f, embedded_color=True)
        im = im.crop(im.getchannel("A").getbbox())
        s = h / im.height
        _EMO[key] = im.resize((max(1, int(im.width * s)), int(h)), Image.LANCZOS)
    return _EMO[key]


SHADES = ["XXXXXXXXXXXXXXXXXXXXXXXXX",
          "XXXXWWXXXXXXXXXWWXXXXXXXX",
          "...XXWWXXXXX...XXWWXXXXX.",
          "...XXXXXXXXX...XXXXXXXXX.",
          "....XXXXXXX.....XXXXXXX.."]


def shades_img(px):
    h, w = len(SHADES), len(SHADES[0])
    a = np.zeros((h, w, 4), np.uint8)
    for y, row in enumerate(SHADES):
        for x, c in enumerate(row):
            if c == "X":
                a[y, x] = (10, 10, 10, 255)
            elif c == "W":
                a[y, x] = (255, 255, 255, 255)
    return Image.fromarray(a).resize((w * px, h * px), Image.NEAREST)


def load_clip(path, size, max_frames=150, U=1.0):
    """Meme clip (mp4/gif/png) -> framed RGBA frames (white border, rounded corners), fps."""
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height,avg_frame_rate", "-of", "json", path],
                         capture_output=True, text=True, check=True).stdout
    st = json.loads(out)["streams"][0]
    w, h = int(st["width"]), int(st["height"])
    n, d = (st.get("avg_frame_rate") or "25/1").split("/")
    fps = min(30.0, float(n) / float(d)) if float(d) else 25.0
    fps = fps or 25.0
    sc = size / max(w, h)
    tw, th = max(2, int(w * sc) // 2 * 2), max(2, int(h * sc) // 2 * 2)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"fps={fps},scale={tw}:{th}:flags=lanczos",
                          "-frames:v", str(max_frames), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    arr = np.frombuffer(raw, np.uint8).reshape(-1, th, tw, 3)
    bw = max(3, int(7 * U))
    rad = int(min(tw, th) * 0.08)
    W2, H2 = tw + 2 * bw, th + 2 * bw
    m_out = Image.new("L", (W2, H2), 0)
    ImageDraw.Draw(m_out).rounded_rectangle((0, 0, W2 - 1, H2 - 1), rad + bw, fill=255)
    m_in = Image.new("L", (tw, th), 0)
    ImageDraw.Draw(m_in).rounded_rectangle((0, 0, tw - 1, th - 1), rad, fill=255)
    pad = int(16 * U)
    sh = Image.new("RGBA", (W2 + 2 * pad, H2 + 2 * pad), (0, 0, 0, 0))
    shm = Image.new("L", sh.size, 0)
    shm.paste(m_out.point(lambda v: int(v * 0.5)), (pad + 4, pad + 8))
    sh.putalpha(shm.filter(ImageFilter.GaussianBlur(8)))
    frames = []
    for a in arr:
        f = sh.copy()
        f.paste(Image.new("RGBA", (W2, H2), (255, 255, 255, 255)), (pad, pad), m_out)
        f.paste(Image.fromarray(a).convert("RGBA"), (pad + bw, pad + bw), m_in)
        frames.append(f)
    return frames, fps


_SND = {}


def load_sound(path, trim=None):
    """Meme sound file -> stereo float array: leading silence cut, peak 1."""
    key = (path, tuple(trim) if trim else None)
    if key not in _SND:
        x = A.decode(path)
        e = np.abs(x).max(1)
        nz = np.where(e > 0.03 * (e.max() + 1e-9))[0]
        if len(nz):
            x = x[max(0, nz[0] - int(0.01 * SR)):]
        if trim:
            x = x[int(trim[0] * SR): int(trim[1] * SR) if trim[1] else None]
        x = x.copy()
        f = min(len(x), int(0.04 * SR))
        if f:
            x[-f:] *= np.linspace(1, 0, f, dtype=np.float32)[:, None]
        _SND[key] = x / (np.abs(x).max() + 1e-9)
    return _SND[key]


def text_img(text, size, color, stroke):
    f = font_for(text, size)
    kw = draw_kwargs(text)
    bb = f.getbbox(text, stroke_width=stroke, **kw)
    pad = stroke + 6
    w, h = bb[2] - bb[0] + 2 * pad, bb[3] - bb[1] + 2 * pad
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((pad - bb[0], pad - bb[1]), text, font=f, fill=color + (255,),
                            stroke_width=stroke, stroke_fill=(0, 0, 0, 255), **kw)
    return im


def caption_img(text, emoji="", size=72, color="white", max_w=980):
    col = COLORS.get(color, color) if isinstance(color, str) else tuple(color)
    lines = text.split("\n") if text else []
    rtl = any("\u0600" <= c <= "\u06ff" for c in text or "")
    while True:
        stroke = max(4, int(size * 0.13))
        rows = [text_img(l, size, col, stroke) for l in lines]
        em = emoji_img(emoji, size * 1.15) if emoji else None
        if rows and em is not None:                      # emoji at the end of the last line
            last = rows[-1]
            gap = int(size * 0.18)
            w = last.width + gap + em.width
            h = max(last.height, em.height)
            r = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            if rtl:
                r.alpha_composite(em, (0, (h - em.height) // 2))
                r.alpha_composite(last, (em.width + gap, (h - last.height) // 2))
            else:
                r.alpha_composite(last, (0, (h - last.height) // 2))
                r.alpha_composite(em, (last.width + gap, (h - em.height) // 2))
            rows[-1] = r
        elif em is not None:
            rows = [em]
        W = max(r.width for r in rows)
        if W <= max_w or size <= 36:
            break
        size = int(size * max_w / W * 0.98)
    lh = [int(r.height * 0.86) for r in rows]
    H = sum(lh) + int(rows[-1].height * 0.14)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    y = 0
    for r, l in zip(rows, lh):
        im.alpha_composite(r, ((W - r.width) // 2, y))
        y += l
    # soft drop shadow
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    sh.putalpha(im.getchannel("A").point(lambda v: int(v * 0.55)))
    sh = sh.filter(ImageFilter.GaussianBlur(6))
    out = Image.new("RGBA", (W + 24, H + 28), (0, 0, 0, 0))
    out.alpha_composite(sh, (14, 18))
    out.alpha_composite(im, (6, 4))
    return out


# ----------------------------------------------------------------------------- sounds
SR = A.SR


def _env(n, a=0.005, d=None):
    t = np.arange(n) / SR
    e = np.clip(t / a, 0, 1)
    if d:
        e = e * np.exp(-t / d)
    return e.astype(np.float32)


def _saw(f, n, harm=12):
    ph = 2 * np.pi * np.cumsum(f) / SR if np.ndim(f) else 2 * np.pi * f * np.arange(n) / SR
    x = np.zeros(n, np.float32)
    for k in range(1, harm + 1):
        x += (np.sin(k * ph) / k).astype(np.float32)
    return x


def _lp(x, fc):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X / (1 + (f / fc) ** 4), len(x)).astype(np.float32)


def meme_sfx(kind, seed=0):
    rng = np.random.default_rng(seed)
    st = lambda x: np.stack([x, x], 1)  # noqa: E731
    if kind == "boom":                       # deep cinematic bass hit
        n = int(SR * 1.8)
        t = np.arange(n) / SR
        f = 38 + 62 * np.exp(-t * 7)
        ph = 2 * np.pi * np.cumsum(f) / SR
        x = np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.12 * np.sin(3 * ph)
        x *= _env(n, 0.004, 0.55)
        x += _lp(rng.standard_normal(n).astype(np.float32), 900) * np.exp(-t * 18) * 0.8
        x = np.tanh(2.2 * x)
        return st(A._norm(x.astype(np.float32)))
    if kind == "sad":                        # sad trombone: wah wah wah waaah
        notes = [(233.1, .42), (220.0, .42), (207.7, .42), (196.0, 1.5)]
        out = []
        for i, (f0, d) in enumerate(notes):
            n = int(SR * d)
            t = np.arange(n) / SR
            vib = 1 + (0.025 * np.sin(2 * np.pi * 5.5 * t) * np.clip((t - .25) / .3, 0, 1) if i == 3 else 0)
            f = f0 * (0.97 + 0.03 * np.clip(t / 0.06, 0, 1)) * vib
            x = _saw(f, n, 10)
            wah = 0.35 + 0.65 * np.clip(t / 0.12, 0, 1)            # "wah" opening
            x = _lp(x, 900 + 1400 * wah.mean()) * wah
            e = np.clip(t / 0.03, 0, 1) * np.clip((d - t) / 0.08, 0, 1)
            out.append((x * e).astype(np.float32))
        x = np.concatenate(out)
        return st(A._norm(x) * 0.9)
    if kind == "scratch":                    # record scratch
        n = int(SR * 0.42)
        t = np.arange(n) / SR
        pos = np.sin(2 * np.pi * 3.2 * t) * np.exp(-t * 2)
        f = 380 + 1500 * np.abs(np.gradient(pos)) * SR / 40
        x = _saw(f, n, 6) * 0.5 + A._band(rng.standard_normal(n).astype(np.float32), 800, 5000) * 1.5
        x *= np.abs(np.gradient(pos)) * SR / 25 * np.clip((0.42 - t) / 0.05, 0, 1)
        return st(A._norm(np.tanh(x).astype(np.float32)))
    if kind == "heart":                      # lub-dub
        n = int(SR * 0.6)
        x = np.zeros(n, np.float32)
        for st0, a in ((0.0, 1.0), (0.19, 0.75)):
            i = int(st0 * SR)
            m = n - i
            t = np.arange(m) / SR
            x[i:] += (np.sin(2 * np.pi * (48 + 30 * np.exp(-t * 30)) * t) * np.exp(-t * 14) * a).astype(np.float32)
        return st(A._norm(np.tanh(1.6 * x)))
    if kind == "airhorn":                    # three blasts
        parts = []
        for d in (0.16, 0.16, 0.65):
            n = int(SR * d)
            t = np.arange(n) / SR
            f = 440 * (1 + 0.012 * np.sin(2 * np.pi * 7 * t))
            x = _saw(f, n, 18) + 0.8 * _saw(f * 1.26, n, 14) + 0.5 * _saw(f * 1.5, n, 12)
            x = np.tanh(2.5 * x) * np.clip(t / 0.01, 0, 1) * np.clip((d - t) / 0.03, 0, 1)
            parts += [x.astype(np.float32), np.zeros(int(SR * 0.05), np.float32)]
        return st(A._norm(np.concatenate(parts)) * 0.8)
    if kind == "tada":                       # little fanfare
        seq = [(523.3, 0.0, 0.14), (659.3, 0.13, 0.14), (784.0, 0.26, 0.14), (1046.5, 0.40, 1.1)]
        n = int(SR * 1.6)
        x = np.zeros(n, np.float32)
        for f0, s0, d in seq:
            m = int(SR * d)
            t = np.arange(m) / SR
            y = _lp(_saw(np.full(m, f0) * (1 + 0.006 * np.sin(2 * np.pi * 5 * t)), m, 10), 2600)
            y *= np.clip(t / 0.02, 0, 1) * np.clip((d - t) / 0.15, 0, 1)
            i = int(s0 * SR)
            x[i:i + m] += y[: n - i]
        for f0 in (523.3, 659.3, 784.0):     # held chord under the top note
            i = int(0.40 * SR)
            m = int(SR * 1.1)
            t = np.arange(m) / SR
            x[i:i + m] += 0.45 * _lp(_saw(np.full(m, f0), m, 8), 2000) * np.clip((1.1 - t) / 0.3, 0, 1)
        return st(A._norm(x) * 0.85)
    if kind == "ding":
        n = int(SR * 1.2)
        t = np.arange(n) / SR
        x = np.sin(2 * np.pi * 1318 * t) * np.exp(-t * 3) + 0.4 * np.sin(2 * np.pi * 2636 * t) * np.exp(-t * 5)
        return st(A._norm(x.astype(np.float32)) * 0.8)
    if kind == "boing":
        n = int(SR * 0.6)
        t = np.arange(n) / SR
        f = 220 * (1 + 0.8 * t) * (1 + 0.25 * np.sin(2 * np.pi * 14 * t) * np.exp(-t * 4))
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 4.5)
        return st(A._norm(x.astype(np.float32)) * 0.8)
    if kind == "zip":                        # fast-forward
        n = int(SR * 0.32)
        t = np.arange(n) / SR
        f = 300 * (12 ** (t / 0.32))
        x = _saw(f, n, 4) * 0.4 + A._band(rng.standard_normal(n).astype(np.float32), 1500, 8000)
        x *= np.sin(np.pi * t / 0.32)
        return st(A._norm(x.astype(np.float32)) * 0.7)
    if kind == "tapestop":                   # slow-motion "vwoooom"
        n = int(SR * 0.7)
        t = np.arange(n) / SR
        f = 60 + 420 * np.exp(-t * 4)
        x = _lp(_saw(f, n, 10), 1200) * np.clip((0.7 - t) / 0.1, 0, 1) * np.clip(t / 0.02, 0, 1)
        return st(A._norm(x.astype(np.float32)) * 0.8)
    return A.sfx(kind, seed)                 # pack sounds: pop, whoosh, coin, tick, sparkle...


SFX_DB = {"boom": -6, "sad": -9, "scratch": -9, "heart": -5, "airhorn": -13, "tada": -10, "ding": -12,
          "boing": -12, "zip": -14, "tapestop": -10, "pop": -20, "whoosh": -16, "coin": -18, "tick": -22,
          "sparkle": -18}


# ----------------------------------------------------------------------------- timeline
class Timeline:
    def __init__(self, segs):
        self.segs = []
        t = 0.0
        for s in segs:
            if "hold" in s:
                d = float(s["hold"])
                self.segs.append(dict(s, src0=float(s["at"]), src1=float(s["at"]), speed=0.0, out0=t, out1=t + d))
                t += d
            else:
                sp = float(s.get("speed", 1))
                d = (float(s["to"]) - float(s["from"])) / sp
                self.segs.append(dict(s, src0=float(s["from"]), src1=float(s["to"]), speed=sp, out0=t, out1=t + d))
                t += d
        self.total = t

    def at(self, tout):
        for s in self.segs:
            if tout < s["out1"] or s is self.segs[-1]:
                src = s["src0"] + (tout - s["out0"]) * s["speed"]
                return s, min(src, s["src1"]) if s["speed"] else s["src0"]
        raise ValueError

    def out_of(self, src, replay=False):
        best = None
        for s in self.segs:
            if s["speed"] == 0 or bool(s.get("replay")) != bool(replay):
                continue
            if s["src0"] <= src <= s["src1"]:
                return s["out0"] + (src - s["src0"]) / s["speed"]
            if s["src0"] > src and (best is None or s["src0"] < best[0]):
                best = (s["src0"], s["out0"])
        return best[1] if best else None


def ev_time(ev, tl):
    if "out" in ev:
        return float(ev["out"])
    if "seg" in ev:
        k = int(ev["seg"])
        return tl.segs[k]["out0"] + float(ev.get("off", 0.0)) if 0 <= k < len(tl.segs) else None
    if "hold_at" in ev:
        for s in tl.segs:
            if s["speed"] == 0 and abs(s["src0"] - float(ev["hold_at"])) < 1e-3:
                return s["out0"] + float(ev.get("off", 0.0))
        return None
    return tl.out_of(float(ev["at"]), ev.get("replay", False))


# ----------------------------------------------------------------------------- render
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    ap.add_argument("-o", "--out", default="gameplay_edit.mp4")
    ap.add_argument("--stills", default="")
    ap.add_argument("--stills-dir", default="stills")
    ap.add_argument("--crf", type=int, default=24)
    ap.add_argument("--remux", default="", help="only rebuild the audio and put it on this rendered video")
    args = ap.parse_args()
    plan = json.load(open(args.plan))
    base = os.path.dirname(os.path.abspath(args.plan))
    src = plan["src"] if os.path.isabs(plan["src"]) else os.path.join(base, plan["src"])
    SW, SH, SFPS, SDUR = probe(src)
    OW, OH = plan.get("res", [1080, 1920])
    FPS = plan.get("fps", 30)
    cx0, cy0, cx1, cy1 = plan.get("crop", [0, 0, SW, SH])
    cw, ch = cx1 - cx0, cy1 - cy0
    s0 = min(OW / cw, OH / ch)
    VW, VH = cw * s0, ch * s0
    gx, gy = (OW - VW) / 2, (OH - VH) / 2
    tl = Timeline(plan["segments"])
    nfr = int(round(tl.total * FPS))
    nsrc = int(SDUR * SFPS) - 1
    U = OW / 1080

    # ---- events -> output times
    events = []
    for ev in plan.get("events", []):
        t = ev_time(ev, tl)
        if t is None:
            print("skipped event (time not in any segment):", ev, file=sys.stderr)
            continue
        events.append(dict(ev, t=t))
    zooms = []
    for z in plan.get("zooms", []):
        t0 = tl.out_of(float(z["from"]), z.get("replay", False))
        t1 = tl.out_of(float(z["to"]), z.get("replay", False))
        if t0 is None or t1 is None:
            continue
        zooms.append(dict(z, t0=t0, t1=max(t1, t0 + 0.1)))
    for s in tl.segs:
        if s.get("zoom"):
            cx_, cy_, z_ = s["zoom"]
            d = s["out1"] - s["out0"]
            e_ = min(0.35, d / 3) if s["speed"] == 0 else s.get("zoom_ease", 0.08)
            zooms.append({"cx": cx_, "cy": cy_, "z": z_, "t0": s["out0"], "t1": s["out1"],
                          "ease": e_, "ease_out": 1e-3, "_seg": True})

    # ---- sprites
    caps = []
    for ev in events:
        if ev["type"] == "caption":
            im = caption_img(ev.get("text", ""), ev.get("emoji", ""), int(ev.get("size", 74) * U),
                             ev.get("color", "white"), max_w=int(ev.get("max_w", 0.9) * OW))
            caps.append((ev, rgba_np(im)))
    stickers = []
    for ev in events:
        if ev["type"] == "sticker":
            size = int(ev.get("size", 280) * U)
            if ev.get("emoji"):
                stickers.append((ev, [rgba_np(emoji_img(ev["emoji"], size))], 1.0))
                continue
            if ev.get("video"):
                vp = ev["video"] if os.path.isabs(ev["video"]) else os.path.join(base, ev["video"])
                frames, efps = load_clip(vp, size, U=U)
                stickers.append((ev, [rgba_np(f) for f in frames], efps))
                continue
            if ev.get("image"):
                from royale.icons import load_image_icon
                ip = ev["image"] if os.path.isabs(ev["image"]) else os.path.join(base, ev["image"])
                stickers.append((ev, [rgba_np(load_image_icon(ip, size))], 1.0))
                continue
            nm = resolve(ev["name"])
            if cr_manifest().get(nm, {}).get("kind") == "emote_anim":
                frames, efps = load_sequence(nm, size)
            else:
                from royale.icons import icon
                frames, efps = [icon(ev["name"], size, base)], 1.0
            stickers.append((ev, [rgba_np(f) for f in frames], efps))
    cards = []
    for ev in events:
        if ev["type"] == "card":
            vp = ev["video"] if os.path.isabs(ev["video"]) else os.path.join(base, ev["video"])
            out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                  "stream=width,height,avg_frame_rate", "-of", "json", vp],
                                 capture_output=True, text=True, check=True).stdout
            st = json.loads(out)["streams"][0]
            n_, d_ = (st.get("avg_frame_rate") or "25/1").split("/")
            cfps = min(30.0, float(n_) / float(d_)) if float(d_) else 25.0
            cw_ = OW
            chh = int(int(st["height"]) * OW / int(st["width"])) // 2 * 2
            raw = subprocess.run(["ffmpeg", "-v", "error", "-i", vp, "-vf", f"fps={cfps},scale={cw_}:{chh}:flags=lanczos",
                                  "-frames:v", "120", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                                 capture_output=True, check=True).stdout
            cards.append((ev, np.frombuffer(raw, np.uint8).reshape(-1, chh, cw_, 3), cfps))
    rains = []
    for ev in events:
        if ev["type"] == "rain":
            rng = np.random.default_rng(int(ev["t"] * 1000) % 99991)
            ems = [c for c in ev.get("emoji", "💀") if not c.isspace() and ord(c) > 0x2000 and c != "\ufe0f"]
            drops = []
            for j in range(int(ev.get("count", 24))):
                sz = int(rng.uniform(80, 150) * U * ev.get("scale", 1.0))
                drops.append(dict(spr=rgba_np(emoji_img(ems[j % len(ems)], sz)), x=rng.uniform(0.05, 0.95) * OW,
                                  delay=rng.uniform(0, ev.get("dur", 2.2) * 0.55), v=rng.uniform(900, 1500) * U,
                                  rot0=rng.uniform(-40, 40), vr=rng.uniform(-160, 160)))
            rains.append((ev, drops))
    shades = {}
    for ev in events:
        if ev["type"] == "shades":
            shades[id(ev)] = rgba_np(shades_img(max(2, int(14 * U * ev.get("size", 1.0)))))
    badges = {}
    for s in tl.segs:
        if s["speed"] >= 3 and plan.get("ff_badge", True):
            k = s["speed"]
            if k not in badges:
                badges[k] = rgba_np(caption_img(f"x{k:g}", "⏩", int(84 * U), "white"))
    rep_badge = None
    if plan.get("replay_badge"):
        rep_badge = rgba_np(caption_img(plan["replay_badge"], "🎬", int(62 * U), "white"))
    end = plan.get("end")
    end_sprites = []
    if end:
        if end.get("text"):
            end_sprites.append(rgba_np(caption_img(end["text"], "", int(96 * U), "yellow")))
        if end.get("sub"):
            end_sprites.append(rgba_np(caption_img(end["sub"], end.get("sub_emoji", ""), int(60 * U), "white")))

    def zoom_at(t):
        best = (0.0, None)
        for z in zooms:
            e = z.get("ease", 0.35)
            eo = z.get("ease_out", e)
            w = smooth((t - z["t0"]) / e) * (1 - smooth((t - (z["t1"] - eo)) / eo))
            if t < z["t0"] or t > z["t1"]:
                w = 0.0
            if w > best[0] or (z.get("_seg") and w > 0 and w >= best[0] - 1e-6):
                best = (w, z)
        w, z = best
        zcx, zcy, zz = (cx0 + cx1) / 2, (cy0 + cy1) / 2, 1.0
        if z:
            zz = 1 + (z["z"] - 1) * w
            zcx = zcx + (z["cx"] - zcx) * w
            zcy = zcy + (z["cy"] - zcy) * w
        for ev in events:                    # punch zoom
            if ev["type"] == "punch" and 0 <= t - ev["t"] < ev.get("dur", 0.3):
                q = (t - ev["t"]) / ev.get("dur", 0.3)
                zz *= 1 + ev.get("amount", 0.12) * math.sin(math.pi * min(1, q * 1.6)) * (1 - q) ** 0.5
        return zcx, zcy, zz

    def shake_at(t):
        dx = dy = 0.0
        for ev in events:
            if ev["type"] == "shake" and 0 <= t - ev["t"] < ev.get("dur", 0.4):
                q = (t - ev["t"]) / ev.get("dur", 0.4)
                a = ev.get("amp", 14) * U * (1 - q) ** 1.5
                dx += a * math.sin(t * 97.0 + 1.3)
                dy += a * math.cos(t * 83.0 + 0.4)
        return dx, dy

    reader = Reader(src, SW, SH, SFPS)

    def frame(k):
        t = k / FPS
        seg, st = tl.at(t)
        i = min(nsrc, max(0, int(round(st * SFPS))))
        f = reader.get(i)
        # background: blurred, darkened cover of the frame
        small = cv2.resize(f, (OW // 12, int(SH * (OW // 12) / SW)), interpolation=cv2.INTER_AREA)
        hh = small.shape[0]
        need = OH // 12
        if hh >= need:
            small = small[(hh - need) // 2:(hh - need) // 2 + need]
        else:
            small = cv2.resize(small, (OW // 12, need))
        small = cv2.GaussianBlur(small, (0, 0), 2.2)
        canvas = cv2.resize((small.astype(np.float32) * 0.42).astype(np.uint8), (OW, OH),
                            interpolation=cv2.INTER_LINEAR)
        # game view (zoomed / shaken)
        zcx, zcy, zz = zoom_at(t)
        rw, rh = cw / zz, ch / zz
        rx0 = min(max(zcx - rw / 2, cx0), cx1 - rw)
        ry0 = min(max(zcy - rh / 2, cy0), cy1 - rh)
        sc = s0 * zz
        dx, dy = shake_at(t)
        sharp = cv2.addWeighted(f, 1.55, cv2.GaussianBlur(f, (0, 0), 1.0), -0.55, 0)
        M = np.float32([[sc, 0, gx - rx0 * sc + dx], [0, sc, gy - ry0 * sc + dy]])
        if zz > 1.001:
            cv2.warpAffine(sharp, M, (OW, OH), dst=canvas, flags=cv2.INTER_CUBIC,
                           borderMode=cv2.BORDER_TRANSPARENT)
        else:
            view = cv2.warpAffine(sharp, M, (OW, OH), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT)
            x0, x1 = int(max(0, gx + dx)), int(min(OW, gx + VW + dx))
            canvas[:, x0:x1] = view[:, x0:x1]
            # soft edge shadow
            for side, xx in ((-1, x0), (1, x1)):
                for j in range(1, 18):
                    xs = xx - j if side < 0 else xx + j - 1
                    if 0 <= xs < OW:
                        canvas[:, xs] = (canvas[:, xs] * (0.55 + 0.45 * j / 18)).astype(np.uint8)
        def to_screen(px, py):
            return gx + (px - rx0) * sc + dx, gy + (py - ry0) * sc + dy

        # red circle + arrow ("look at this")
        for ev in events:
            if ev["type"] == "circle" and 0 <= t - ev["t"] < ev.get("dur", 1.8):
                lt = t - ev["t"]
                X, Y = to_screen(ev["sx"], ev["sy"])
                R = ev.get("r", 40) * sc
                ang = 360 * min(1.0, lt / 0.28)
                th = max(4, int(11 * U))
                cv2.ellipse(canvas, (int(X), int(Y)), (int(R * 1.08), int(R * 0.92)), -8, -90, -90 + ang,
                            (235, 30, 30), th, cv2.LINE_AA)
                if ev.get("arrow") and lt > 0.2:
                    d = {"left": (-1, 0.55), "right": (1, 0.55), "up": (0.3, -1), "down": (0.3, 1)}[ev["arrow"]]
                    L = 210 * U * min(1.0, (lt - 0.2) / 0.15)
                    nx, ny = d[0] / math.hypot(*d), d[1] / math.hypot(*d)
                    tip = (int(X + nx * R * 1.15), int(Y + ny * R * 1.0))
                    tail = (int(tip[0] + nx * L), int(tip[1] + ny * L))
                    cv2.arrowedLine(canvas, tail, tip, (235, 30, 30), th + 2, cv2.LINE_AA, tipLength=0.32)
        # deal-with-it sunglasses: fall straight down, then stay
        for ev in events:
            if ev["type"] == "shades" and 0 <= t - ev["t"] < ev.get("dur", 2.5):
                lt = t - ev["t"]
                X, Y = to_screen(ev["sx"], ev["sy"])
                fall = ev.get("fall", 0.7)
                yy = -80 * U + (Y + 80 * U) * min(1.0, lt / fall)
                a = min(1.0, (ev.get("dur", 2.5) - lt) / 0.15)
                blend(canvas, shades[id(ev)], X, yy, 1.0, a)
        # freeze frame: grey it out ("meme freeze")
        if seg["speed"] == 0 and seg.get("gray") and seg is not tl.segs[-1]:
            g_ = cv2.cvtColor(canvas, cv2.COLOR_RGB2GRAY)
            canvas[:] = (np.repeat(g_[:, :, None], 3, 2) * 0.95).astype(np.uint8)
        # replay tint
        if seg.get("replay"):
            canvas[:] = (canvas.astype(np.float32) * np.float32(0.92) +
                         np.float32([4, 6, 18])).clip(0, 255).astype(np.uint8)
        # flash
        for ev in events:
            if ev["type"] == "flash" and 0 <= t - ev["t"] < ev.get("dur", 0.18):
                a = 1 - (t - ev["t"]) / ev.get("dur", 0.18)
                canvas[:] = (canvas * (1 - 0.75 * a) + 255 * 0.75 * a).astype(np.uint8)
        # deep fry (meme look): crushed contrast, hot saturation, red push
        for ev in events:
            if ev["type"] == "fry" and 0 <= t - ev["t"] < ev.get("dur", 0.8):
                a = ev.get("amount", 1.0)
                c = canvas.astype(np.float32)
                g_ = c.mean(2, keepdims=True)
                c = g_ + (c - g_) * (1 + 1.4 * a)
                c = (c - 128) * (1 + 0.7 * a) + 128
                c += np.float32([28, -4, -18]) * a
                c = np.clip(c, 0, 255).astype(np.uint8)
                canvas[:] = cv2.addWeighted(c, 1.8, cv2.GaussianBlur(c, (0, 0), 2.0), -0.8, 0)
        # stickers
        for ev, frames, efps in stickers:
            lt = t - ev["t"]
            d = ev.get("dur", 2.0)
            if 0 <= lt < d:
                fr = frames[int(lt * efps) % len(frames)] if len(frames) > 1 else frames[0]
                s = ease_back(lt / 0.25, 2.2) if lt < 0.25 else 1.0
                a = min(1.0, (d - lt) / 0.2)
                bob = math.sin(lt * 6.0) * 8 * U
                blend(canvas, fr, ev.get("x", 0.8) * OW, ev.get("y", 0.6) * OH + bob, s, a,
                      ev.get("tilt", 0) + math.sin(lt * 4) * 3)
        # emoji rain
        for ev, drops in rains:
            lt = t - ev["t"]
            if 0 <= lt < ev.get("dur", 2.2) + 1.5:
                for d in drops:
                    q = lt - d["delay"]
                    if q < 0:
                        continue
                    y = -100 * U + d["v"] * q + 300 * U * q * q
                    if y > OH + 120 * U:
                        continue
                    blend(canvas, d["spr"], d["x"], y, 1.0, 1.0, d["rot0"] + d["vr"] * q)
        # badges
        if seg["speed"] in badges:
            lt = t - seg["out0"]
            s = (ease_back(lt / 0.2) if lt < 0.2 else 1.0) * (1 + 0.04 * math.sin(lt * 12))
            blend(canvas, badges[seg["speed"]], OW * 0.5, OH * plan.get("ff_y", 0.47), s, 0.92)
        if seg.get("replay") and rep_badge is not None:
            lt = t - seg["out0"]
            blend(canvas, rep_badge, OW * 0.5, OH * plan.get("replay_y", 0.885),
                  ease_back(lt / 0.25) if lt < 0.25 else 1.0, 1.0)
        # captions
        for ev, spr in caps:
            lt = t - ev["t"]
            d = ev.get("dur", 2.0)
            if 0 <= lt < d:
                s = ease_back(lt / 0.22, 2.4) * 0.4 + 0.6 if lt < 0.22 else 1.0
                s *= 1 + 0.015 * math.sin(lt * 9)
                a = min(1.0, lt / 0.06, (d - lt) / 0.14)
                blend(canvas, spr, ev.get("x", 0.5) * OW, ev.get("y", 0.12) * OH, s, a, ev.get("tilt", 0))
        # full-screen time cards
        for ev, cf, cfps in cards:
            lt = t - ev["t"]
            if 0 <= lt < ev.get("dur", 2.0):
                fr = cf[min(len(cf) - 1, int(lt * cfps))] if not ev.get("loop") else cf[int(lt * cfps) % len(cf)]
                y0 = (OH - fr.shape[0]) // 2
                canvas[:] = (canvas.astype(np.float32) * 0.15).astype(np.uint8)
                canvas[max(0, y0):max(0, y0) + fr.shape[0]] = fr[max(0, -y0):max(0, -y0) + OH]
        # end card on the final hold
        last = tl.segs[-1]
        if end_sprites and t >= last["out0"] and last["speed"] == 0:
            lt = t - last["out0"]
            dim = min(1.0, lt / 0.3) * end.get("dim", 0.6)
            canvas[:] = (canvas * (1 - dim)).astype(np.uint8)
            for j, spr in enumerate(end_sprites):
                q = lt - 0.12 - 0.18 * j
                if q > 0:
                    blend(canvas, spr, OW / 2, OH * (end.get("y", 0.62) + 0.075 * j),
                          ease_back(q / 0.3) * 0.5 + 0.5 if q < 0.3 else 1.0, min(1, q / 0.1))
        return canvas

    if args.stills:
        os.makedirs(args.stills_dir, exist_ok=True)
        for ts in args.stills.split(","):
            k = int(float(ts) * FPS)
            Image.fromarray(frame(k)).save(os.path.join(args.stills_dir, f"still_{float(ts):06.2f}.png"))
        reader.close()
        print("stills ->", args.stills_dir, " total", round(tl.total, 2), "s")
        return

    # ---- audio
    tmp = tempfile.mkdtemp(prefix="gpe_")
    game = os.path.join(tmp, "game.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vn", "-af",
                    plan.get("game_af", "loudnorm=I=-17:TP=-2:LRA=11"), "-ar", str(SR), "-ac", "2", game],
                   check=True)
    g = A.decode(game)
    total_n = int(tl.total * SR) + SR
    mix = np.zeros((total_n, 2), np.float32)
    gdb = plan.get("game_db", -4.0)
    for s in tl.segs:
        o0, o1 = int(s["out0"] * SR), int(s["out1"] * SR)
        n = o1 - o0
        if n <= 0:
            continue
        a0, a1 = int(s["src0"] * SR), int(s["src1"] * SR)
        piece = g[a0:a1]
        if s["speed"] == 0:
            y = np.zeros((n, 2), np.float32)
        elif abs(s["speed"] - 1) < 1e-3:
            y = piece
        elif s["speed"] > 1:
            p_in, p_out = os.path.join(tmp, "a.wav"), os.path.join(tmp, "b.wav")
            A.write_wav(p_in, piece)
            sp, chain = s["speed"], []
            while sp > 2.0:
                chain.append("atempo=2.0")
                sp /= 2.0
            chain.append(f"atempo={sp:.5f}")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", p_in, "-af", ",".join(chain), p_out], check=True)
            y = A.decode(p_out) * 0.55
        else:                                   # slow motion: pitched down
            idx = np.linspace(0, len(piece) - 1, n)
            y = np.stack([np.interp(idx, np.arange(len(piece)), piece[:, c]) for c in range(2)], 1).astype(np.float32)
            y = y * 0.9
        y = y[:n]
        if len(y) < n:
            y = np.pad(y, ((0, n - len(y)), (0, 0)))
        fade = min(len(y) // 2, int(0.012 * SR))
        if fade > 0:
            r = np.linspace(0, 1, fade, dtype=np.float32)[:, None]
            y[:fade] *= r
            y[-fade:] *= r[::-1]
        mix[o0:o0 + n] += y * (10 ** (gdb / 20))
    # music beds (e.g. Kevin MacLeod CC BY tracks): looped between out0/out1 (or source at/to)
    for mu in plan.get("music", []):
        if "out0" in mu:
            m0, m1 = float(mu["out0"]), float(mu["out1"])
        else:
            m0, m1 = tl.out_of(float(mu["at"])), tl.out_of(float(mu["to"]))
        if m0 is None or m1 is None or m1 <= m0:
            continue
        fp = mu["file"] if os.path.isabs(mu["file"]) else os.path.join(base, mu["file"])
        x = load_sound(fp, mu.get("trim"))
        n = int((m1 - m0) * SR)
        reps = int(np.ceil(n / len(x))) + 1
        y = np.concatenate([x] * reps)[int(mu.get("start", 0) * SR):][:n].copy()
        fd = min(len(y) // 2, int(mu.get("fade", 0.5) * SR))
        if fd > 0:
            r_ = np.linspace(0, 1, fd, dtype=np.float32)[:, None]
            y[:fd] *= r_
            y[-fd:] *= r_[::-1]
        i0 = int(m0 * SR)
        j0 = min(total_n, i0 + len(y))
        mix[i0:j0] += y[: j0 - i0] * (10 ** (mu.get("db", -18) / 20))
    # duck the game under real meme sounds so they read clearly
    duck = np.ones(total_n, np.float32)
    r = int(0.08 * SR)
    for ev in events:
        if ev["type"] == "sfx" and ev.get("file"):
            fp = ev["file"] if os.path.isabs(ev["file"]) else os.path.join(base, ev["file"])
            ev["_snd"] = load_sound(fp, ev.get("trim"))
            g = 10 ** (ev.get("duck", -8) / 20)
            i0 = int(ev["t"] * SR)
            i1 = i0 + len(ev["_snd"])
            k = np.arange(max(0, i0 - r), min(total_n, i1 + r))
            env = np.minimum(1.0, np.maximum(np.clip((i0 - k) / r, 0, 1), np.clip((k - i1) / r, 0, 1)))
            env = 1 - (1 - g) * (1 - env)
            duck[k] = np.minimum(duck[k], env.astype(np.float32))
    mix *= duck[:, None]
    # sfx
    for ev in events:
        if ev["type"] == "sfx" and ev.get("file"):
            x = ev["_snd"] * (10 ** ((ev.get("db", -7) + plan.get("meme_db", 0)) / 20))
            i = int(ev["t"] * SR)
            j = min(total_n, i + len(x))
            if i < total_n:
                mix[i:j] += x[: j - i]
    sfx_list = [(ev["t"], ev["kind"], ev.get("db")) for ev in events
                if ev["type"] == "sfx" and not ev.get("file")]
    sfx_list += [(ev["t"], "pop", -22) for ev in events if ev["type"] == "caption" and ev.get("sfx", True)]
    sfx_list += [(ev["t"], "pop", -20) for ev in events if ev["type"] == "sticker" and ev.get("sfx", True)]
    if plan.get("ff_badge", True):
        sfx_list += [(s["out0"], "zip", None) for s in tl.segs if s["speed"] >= 3]
    sfx_list += [(s["out0"], "tapestop", None) for s in tl.segs if s.get("replay")]
    if plan.get("cut_sfx"):
        for a, b in zip(tl.segs, tl.segs[1:]):
            if a["speed"] and b["speed"] and not a.get("replay") and not b.get("replay") \
                    and abs(b["src0"] - a["src1"]) > 0.1:
                sfx_list.append((max(0.0, b["out0"] - 0.12), plan["cut_sfx"], None))
    cache = {}
    for t, kind, db in sfx_list:
        if kind not in cache:
            cache[kind] = meme_sfx(kind)
        x = cache[kind] * (10 ** ((db if db is not None else SFX_DB.get(kind, -14)) / 20))
        i = int(t * SR)
        j = min(total_n, i + len(x))
        if i < total_n:
            mix[i:j] += x[: j - i]
    mix = np.tanh(mix * 1.1) / np.tanh(1.1)
    mix *= 10 ** (plan.get("master_db", -2.4) / 20)          # ~ -14 LUFS for social apps
    mix = mix[: int(tl.total * SR)]
    wav = os.path.join(tmp, "mix.wav")
    A.write_wav(wav, mix)
    if args.remux:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", args.remux, "-i", wav, "-map", "0:v", "-map", "1:a",
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
                        args.out], check=True)
        reader.close()
        print("remuxed", args.out)
        return

    # ---- video
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{OW}x{OH}", "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264",
                            "-preset", "medium", "-crf", str(args.crf), "-maxrate", "4.5M", "-bufsize", "9M",
                            "-pix_fmt", "yuv420p",
                            "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", args.out],
                           stdin=subprocess.PIPE)
    for k in range(nfr):
        enc.stdin.write(frame(k).tobytes())
        if k % 300 == 0:
            print(f"  frame {k}/{nfr}", flush=True)
    enc.stdin.close()
    enc.wait()
    reader.close()
    print("wrote", args.out, f"{tl.total:.2f}s")


if __name__ == "__main__":
    main()
