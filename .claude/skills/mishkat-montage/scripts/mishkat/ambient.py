"""Ornamental scenes for narration without footage (shared base + three scene types).

Ambient is the base: optional gold caption (spec "text", "text_role", "size",
"text_y", "text_at") and an optional "voice row" of stars that swell with the
narration (meta "voice_row": true; off by default because subtitles use that band).

  medallion  shamsa sunburst; spec "logo" puts an image in the centre, else a khatam emblem
  lamp       mihrab arch with a swinging mishkat lamp
  khatam     large interlaced 8-point stars turning in opposite directions
"""
import math
import os
import wave

import numpy as np
from PIL import Image, ImageDraw

from . import scenes as S
from . import orn
from .style import C

place, prog, comp = S.place, S.prog, S.comp
ease_out, ease_back, ease_io, clamp01 = S.ease_out, S.ease_back, S.ease_io, S.clamp01

# ------------------------------------------------------------ voice envelope
_ENV = {}


def voice_env(path, fps=60):
    if path in _ENV:
        return _ENV[path]
    with wave.open(path, "rb") as w:
        sr, n, ch, sw = w.getframerate(), w.getnframes(), w.getnchannels(), w.getsampwidth()
        raw = w.readframes(n)
    a = np.frombuffer(raw, dtype={2: np.int16, 4: np.int32}[sw]).astype(np.float32)
    if ch > 1:
        a = a.reshape(-1, ch).mean(axis=1)
    hop = sr // fps
    k = len(a) // hop
    rms = np.sqrt((a[: k * hop].reshape(k, hop) ** 2).mean(axis=1) + 1e-9)
    db = 20 * np.log10(rms / (np.percentile(rms, 97) + 1e-9))
    e = np.clip((db + 32) / 32, 0, 1)
    # attack fast, release slow
    out = np.zeros_like(e)
    v = 0.0
    for i, x in enumerate(e):
        v = v + (x - v) * (0.55 if x > v else 0.12)
        out[i] = v
    _ENV[path] = (out, fps)
    return _ENV[path]


def env_at(scene, t_local):
    p = scene.ctx.meta.get("audio_path") or scene.ctx.path("voice.wav")
    if not os.path.exists(p):
        return 0.0
    e, fps = voice_env(p)
    i = int((scene.start + t_local) * fps)
    return float(e[i]) if 0 <= i < len(e) else 0.0


class Ambient(S.Scene):
    subs_default = True
    row_y = 0.80

    def prep_row(self):
        u = self.u
        dark = self.theme == "dark"
        self.row_star = orn.star_sprite(21 * u, u, C["gold_light"] if dark else C["gold_dark"])
        self.row_dot = orn.star_sprite(6 * u, u, C["gold"] if dark else C["rubric"], n=4, inner=0.5)
        self.row_glow = orn.glow(int(40 * u), (255, 210, 130), 0.55) if dark else None
        txt = self.spec.get("text")
        self.caption = None
        if txt:
            self.caption = self.block(txt, self.spec.get("text_role", "quran"), float(self.spec.get("size", 84)) * u, 900 * u,
                                      gold=dark, color=None if dark else C["lapis"], max_lines=2, line_h=1.9,
                                      glow=(16 * u, (255, 200, 110), 0.35, 0) if dark else None,
                                      shadow=(5 * u, 0, 3 * u, (0, 0, 0), 0.6) if dark
                                      else (4 * u, 0, 2 * u, (120, 90, 40), 0.25))

    def draw_row(self, img, t):
        u, W, H = self.u, self.W, self.H
        if self.caption is not None:
            t0 = float(self.spec.get("text_at", 1.0))
            r = self.caption.reveal(ease_io(prog(t, t0, t0 + 1.2)), soft=90 * u)
            if r is not None:
                place(img, r, W / 2, H * float(self.spec.get("text_y", 0.69)))
        if not self.ctx.meta.get("voice_row", False):  # off by default: subtitles use that band
            return
        a = ease_out(prog(t, 0.6, 1.3))
        if a <= 0:
            return
        y = H * self.row_y
        n = 4  # stars each side of centre
        gap = 82 * u
        for k in range(-n, n + 1):
            d = abs(k)
            e = env_at(self, t - d * 0.07)
            s = (0.3 + 1.0 * e) * (1 - d * 0.09)
            x = W / 2 + k * gap
            if self.row_glow is not None:
                place(img, self.row_glow, x, y, 0.6 + 0.8 * e, a * (0.25 + 0.6 * e))
            place(img, self.row_star, x, y, s, a * (0.55 + 0.45 * e), rot=t * (12 if k % 2 else -12))
            if k < n:
                place(img, self.row_dot, x + gap / 2, y, 1, a * 0.7)


class MedallionScene(Ambient):
    type = "medallion"
    default_bg = "lapis"
    default_transition = "light"

    def prepare(self):
        u = self.u
        self.R = float(self.spec.get("r", 300)) * u
        self.rays, self.disc = orn.shamsa(self.R, int(self.spec.get("rays", 32)), u=u)
        rd = int(self.R * 0.50)
        logo = self.ctx.path(self.spec.get("logo"))
        if logo and os.path.exists(logo):
            im = S.cover(Image.open(logo).convert("RGBA"), 2 * rd, 2 * rd)
            m = Image.new("L", (2 * rd * 3, 2 * rd * 3), 0)
            ImageDraw.Draw(m).ellipse([0, 0, 6 * rd - 1, 6 * rd - 1], fill=255)
            m = m.resize((2 * rd, 2 * rd), Image.LANCZOS)
            im.putalpha(Image.fromarray(np.minimum(np.asarray(im.getchannel("A")), np.asarray(m))))
            self.center, self.spin = im, 0
        else:
            self.center, self.spin = S.emblem(self.R * 0.42, u), -6
        self.wm = orn.khatam_outline(self.R * 1.55, u, C["gold"], 1.8)
        self.halo = orn.glow(int(self.R * 1.8), (255, 205, 120), 0.5)
        self.star = orn.star_sprite(13 * u, u, C["gold_light"])
        self.prep_row()

    def draw(self, img, t):
        W, H, u = self.W, self.H, self.u
        cx, cy = W / 2, H * 0.40
        e = env_at(self, t)
        place(img, self.halo, cx, cy, 1, ease_out(prog(t, 0, 0.8)) * (0.55 + 0.45 * e))
        pw = ease_out(prog(t, 0.1, 1.4))
        place(img, self.wm, cx, cy, 0.9 + 0.1 * pw, 0.20 * pw, rot=-t * 3)
        pr = prog(t, 0.05, 0.9)
        place(img, self.rays, cx, cy, 0.55 + 0.45 * ease_back(pr), ease_out(pr), rot=t * 4)
        pd = prog(t, 0, 0.6)
        place(img, self.disc, cx, cy, 0.7 + 0.3 * ease_back(pd), ease_out(pd))
        place(img, self.center, cx, cy, 1, ease_out(prog(t, 0.35, 0.9)), rot=self.spin * t)
        po = ease_out(prog(t, 0.6, 1.4))
        orbit = self.R * 1.32
        for i in range(8):
            ang = 2 * math.pi * i / 8 + t * 0.12
            place(img, self.star, cx + orbit * math.cos(ang), cy + orbit * math.sin(ang), 0.8 + 0.3 * e, po * 0.9,
                  rot=t * 30)
        self.draw_row(img, t)

    def sfx(self):
        return [(0.0, "air", 0.8)]


class LampScene(Ambient):
    type = "lamp"
    default_bg = "paper"
    default_transition = "arch"

    def prepare(self):
        u = self.u
        self.aw, self.ah = 720 * u, 960 * u
        self.arch, _ = orn.arch_frame(self.aw, self.ah, band=20 * u, u=u, fill=C["lapis"])
        self.arch_sh = S.shadow_sprite(self.arch, 22 * u, 0.5 if self.theme == "light" else 0.8)
        self.lamp = orn.lamp(270 * u, u, chain=180 * u)
        self.halo = orn.glow(int(260 * u), (255, 205, 120), 0.7)
        self.wm = orn.khatam_outline(230 * u, u, C["gold"], 1.6)
        self.star = orn.star_sprite(10 * u, u, C["gold_light"])
        rng = np.random.default_rng(int(self.start * 100) % 997)
        self.sparks = [(rng.uniform(-0.36, 0.36), rng.uniform(0.15, 0.95), rng.uniform(0, 6.28)) for _ in range(14)]
        self.prep_row()

    def draw(self, img, t):
        W, H, u = self.W, self.H, self.u
        cx, cy = W / 2, H * 0.40
        top = cy - self.ah / 2
        p = prog(t, 0, 0.55)
        s = 0.9 + 0.1 * ease_back(p)
        place(img, self.arch_sh, cx + 8 * u, cy + 18 * u, s, ease_out(p) ** 3)
        place(img, self.arch, cx, cy, s, ease_out(p))
        if p < 0.6:
            return
        e = env_at(self, t)
        pw = ease_out(prog(t, 0.4, 1.4))
        place(img, self.wm, cx, top + self.ah * 0.72, 0.9 + 0.1 * pw, 0.22 * pw, rot=t * 3)
        for (fx, fy, ph) in self.sparks:
            a = pw * (0.25 + 0.35 * math.sin(t * 1.6 + ph) ** 2)
            place(img, self.star, cx + fx * self.aw, top + fy * self.ah, 0.6 + 0.4 * math.sin(t + ph) ** 2, a, rot=t * 20)
        pl = prog(t, 0.25, 1.0)
        rot = 5 * math.exp(-2.2 * t) * math.sin(5.5 * t) + 0.9 * math.sin(1.4 * t)
        ly = top + 40 * u - (1 - ease_out(pl)) * 70 * u
        place(img, self.halo, cx, ly + self.lamp.height * 0.78, 1 + 0.15 * e,
              ease_out(pl) * (0.55 + 0.45 * e))
        lamp = S.orn_rotate_top(self.lamp, rot)
        comp(img, lamp, cx - lamp.width / 2, ly, ease_out(pl))
        self.draw_row(img, t)

    def sfx(self):
        return [(0.0, "paper", 0.7)]


class KhatamScene(Ambient):
    type = "khatam"
    default_bg = "night"
    default_transition = "star"

    def prepare(self):
        u = self.u
        self.big = orn.khatam_outline(430 * u, u, C["gold"], 2.2)
        self.mid = orn.khatam_outline(250 * u, u, C["gold_light"], 2.0)
        self.emb = S.emblem(95 * u, u)
        self.halo = orn.glow(int(480 * u), (255, 200, 120), 0.4)
        self.star = orn.star_sprite(12 * u, u, C["gold_light"])
        self.prep_row()

    def draw(self, img, t):
        W, H, u = self.W, self.H, self.u
        cx, cy = W / 2, H * 0.40
        e = env_at(self, t)
        place(img, self.halo, cx, cy, 1, ease_out(prog(t, 0, 1.0)) * (0.5 + 0.5 * e))
        pw = ease_out(prog(t, 0, 1.2))
        place(img, self.big, cx, cy, 0.86 + 0.14 * pw, 0.32 * pw, rot=-20 * (1 - pw) + t * 2.5)
        pm = ease_out(prog(t, 0.3, 1.3))
        place(img, self.mid, cx, cy, 0.8 + 0.2 * pm, 0.6 * pm, rot=20 * (1 - pm) - t * 4)
        pe = prog(t, 0.5, 1.1)
        place(img, self.emb, cx, cy, (0.6 + 0.4 * ease_back(pe)) * (1 + 0.06 * e), ease_out(pe), rot=t * 8)
        po = ease_out(prog(t, 0.7, 1.5))
        for i in range(16):
            ang = 2 * math.pi * i / 16 - t * 0.08
            r = 300 * u + (14 * u if i % 2 else 0)
            place(img, self.star, cx + r * math.cos(ang), cy + r * math.sin(ang), 0.7 if i % 2 else 1.0, po * 0.85,
                  rot=t * 25)
        self.draw_row(img, t)

    def sfx(self):
        return [(0.0, "air", 0.7)]


for _c in (MedallionScene, LampScene, KhatamScene):
    S.TYPES[_c.type] = _c
