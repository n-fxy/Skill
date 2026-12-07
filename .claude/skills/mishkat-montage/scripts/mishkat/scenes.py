"""Scene types. Each scene renders a full RGBA frame for a local time t (seconds
since the scene start; may be negative or past the end during transitions)."""
import math
import os
import re
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .style import C, BG_THEME, font
from .util import (shadow_of, TextBlock, balanced_wrap, clamp01, comp, ease_back, ease_out, ease_io,
                   ease_sine, place, prog, render_text, text_width, to_ai, from_ai, uses_ai,
                   with_alpha, lerp, gold_paint)
from . import orn
from .bgs import get_bg, paper_texture


# ----------------------------------------------------------------- context

class Ctx:
    def __init__(self, W, H, fps, cache_dir, base_dir, meta):
        self.W, self.H, self.fps = W, H, fps
        self.u = W / 1080.0
        self.cache_dir = cache_dir
        self.base_dir = base_dir
        self.meta = meta
        self._bg = {}
        self._leaf_paper = None

    def path(self, p):
        if p is None:
            return None
        return p if os.path.isabs(p) else os.path.join(self.base_dir, p)

    def bg(self, kind):
        if kind not in self._bg:
            self._bg[kind] = get_bg(kind, self.W, self.H, self.u, self.cache_dir).convert("RGBA")
        return self._bg[kind]

    def leaf_paper(self):
        if self._leaf_paper is None:
            self._leaf_paper = paper_texture(int(self.W * 0.9), int(self.H * 0.5), seed=21, u=self.u,
                                             vignette=False)
        return self._leaf_paper


# ----------------------------------------------------------- media readers

class VideoReader:
    """Sequential ffmpeg frame reader, cover-cropped to (w, h)."""

    def __init__(self, path, w, h, fps):
        self.path, self.w, self.h, self.fps = path, int(w), int(h), fps
        self.proc = None
        self.t0 = None
        self.k = -1
        self.last = None

    def _start(self, t):
        self.close()
        vf = (f"fps={self.fps},scale={self.w}:{self.h}:force_original_aspect_ratio=increase,"
              f"crop={self.w}:{self.h}")
        cmd = ["ffmpeg", "-v", "error", "-ss", f"{max(0, t):.3f}", "-i", self.path, "-an", "-vf", vf,
               "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
        self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self.t0 = max(0, t)
        self.k = -1

    def frame(self, t):
        target = None
        if self.proc is not None:
            target = int(round((t - self.t0) * self.fps))
        if self.proc is None or target < self.k or target - self.k > self.fps * 2:
            self._start(t)
            target = 0
        n = self.w * self.h * 3
        while self.k < target:
            buf = self.proc.stdout.read(n)
            if len(buf) < n:
                break
            self.k += 1
            self.last = buf
        if self.last is None:
            return Image.new("RGB", (self.w, self.h), C["lapis_dark"])
        return Image.frombuffer("RGB", (self.w, self.h), self.last, "raw", "RGB", 0, 1)

    def close(self):
        if self.proc is not None:
            try:
                self.proc.stdout.close()
                self.proc.kill()
                self.proc.wait()
            except Exception:
                pass
        self.proc = None


def grade(img, strength=1.0):
    """Warm manuscript grade: slight desaturation, warm shift, soft contrast."""
    s = 0.82
    m = (0.299 * (1 - s) + s, 0.587 * (1 - s), 0.114 * (1 - s), 0,
         0.299 * (1 - s), 0.587 * (1 - s) + s, 0.114 * (1 - s), 0,
         0.299 * (1 - s), 0.587 * (1 - s), 0.114 * (1 - s) + s, 0)
    img = img.convert("RGB", m)
    x = np.arange(256) / 255.0
    curve = x + 0.08 * np.sin(2 * math.pi * x) * -0.5  # gentle S
    r = np.clip((curve * 1.04 + 0.015) * 255, 0, 255)
    g = np.clip((curve * 1.00 + 0.010) * 255, 0, 255)
    b = np.clip((curve * 0.90 + 0.020) * 255, 0, 255)
    lut = [int(v) for v in r] + [int(v) for v in g] + [int(v) for v in b]
    return img.point(lut)


def cover(img, w, h):
    w, h = int(w), int(h)
    s = max(w / img.width, h / img.height)
    im = img.resize((max(w, int(img.width * s + 0.5)), max(h, int(img.height * s + 0.5))), Image.LANCZOS)
    x = (im.width - w) // 2
    y = (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


# ------------------------------------------------------------------- base

class Scene:
    type = "base"
    default_bg = "lapis"
    default_transition = "dissolve"
    subs_default = True

    def __init__(self, spec, ctx):
        self.spec = spec
        self.ctx = ctx
        self.start = float(spec["start"])
        self.end = float(spec.get("end", self.start + 3))
        self.bg = spec.get("bg", self.default_bg)
        self.zoom = float(spec.get("zoom", 0.035))
        t = spec.get("transition", "auto")
        self.transition = self.default_transition if t in (None, "auto") else t
        self.tdur = float(spec.get("tdur", 0.6))
        self.subs = spec.get("subs", self.subs_default)
        self.prepared = False
        self.u = ctx.u
        self.W, self.H = ctx.W, ctx.H
        self.motes = None
        self.overlays = []

    @property
    def dur(self):
        return max(0.01, self.end - self.start)

    @property
    def theme(self):
        return BG_THEME.get(self.bg, "dark")

    # palette helpers
    def text_col(self):
        return C["ivory"] if self.theme == "dark" else C["ink"]

    def accent(self):
        return C["gold_light"] if self.theme == "dark" else C["rubric"]

    def shadow(self, k=1.0):
        u = self.u
        if self.theme == "dark":
            return (5 * u * k, 0, 3 * u * k, (0, 0, 0), 0.75)
        return (4 * u * k, 0, 2 * u * k, (110, 80, 40), 0.25)

    def X(self, v):
        return v * self.u

    # lifecycle
    def prepare(self):
        pass

    def _prepare_all(self):
        if not self.prepared:
            self.prepare()
            self.overlays = [make_overlay(o, self) for o in self.spec.get("overlays", [])]
            if self.theme == "dark" and self.spec.get("motes", True):
                rng = np.random.default_rng(int(self.start * 1000) % 9973)
                self.motes = [(rng.random() * self.W, rng.random() * self.H, 8 + rng.random() * 26,
                               (4 + rng.random() * 9) * self.u, rng.random() * 6.28) for _ in range(24)]
            self.prepared = True

    def background(self, t):
        img = self.ctx.bg(self.bg).copy()
        if self.motes:
            for (x, y, sp, r, ph) in self.motes:
                yy = (y - sp * self.u * t) % self.H
                xx = x + math.sin(t * 0.5 + ph) * 12 * self.u
                a = 0.35 + 0.35 * math.sin(t * 1.7 + ph)
                g = orn.glow(int(r), (255, 215, 140), 0.9)
                comp(img, g, xx - g.width / 2, yy - g.height / 2, a)
        return img

    def draw(self, img, t):
        pass

    def render(self, t):
        self._prepare_all()
        img = self.background(t)
        self.draw(img, t)
        for o in self.overlays:
            o.draw(img, t)
        z = 1 + self.zoom * ease_sine(clamp01(t / self.dur))
        if z > 1.001:
            W, H = self.W, self.H
            cw, ch = W / z, H / z
            x0, y0 = (W - cw) / 2, (H - ch) * 0.45
            img = img.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))
        return img

    def sfx(self):
        """[(local_time, kind, gain)]"""
        out = []
        for o in self.spec.get("overlays", []):
            if o.get("type") == "seal":
                out.append((float(o.get("at", self.start + 1)) - self.start, "thud", 1.0))
            elif o.get("type") == "label":
                out.append((float(o.get("at", self.start + 1)) - self.start, "paper", 0.6))
        return out

    # shared builders
    def block(self, text, role, size, max_w, color=None, gold=False, max_lines=4, line_h=1.55,
              glow=None, shadow="auto", balanced=True):
        size0 = size
        while True:
            lines = (balanced_wrap if balanced else lambda a, b, c, d: [a])(text, role, size, max_w)
            if len(lines) <= max_lines or size < size0 * 0.55:
                break
            size *= 0.9
        sh = self.shadow() if shadow == "auto" else shadow
        return TextBlock(lines, role, size, color or self.text_col(), line_h=line_h, shadow=sh,
                         glow=glow, gold=gold)


# --------------------------------------------------------------- overlays

class Overlay:
    def __init__(self, spec, scene):
        self.spec, self.scene = spec, scene
        self.at = float(spec.get("at", scene.start + 1.0)) - scene.start
        u = scene.u
        self.x = float(spec.get("x", 0.72)) * scene.W
        self.y = float(spec.get("y", 0.50)) * scene.H

    def draw(self, img, t):
        pass


class SealOverlay(Overlay):
    def __init__(self, spec, scene):
        super().__init__(spec, scene)
        u = scene.u
        col = C.get(spec.get("color", "rubric"), C["rubric"])
        self.sprite = orn.seal(float(spec.get("r", 92)) * u, spec.get("text", ""), col, u,
                               font_fn=lambda s: font("label_bold", s), seed=int(self.at * 100) % 97)
        self.rot = float(spec.get("rot", -12))

    def draw(self, img, t):
        p = prog(t, self.at, self.at + 0.16)
        if p <= 0:
            return
        s = 1.7 - 0.7 * ease_out(p)
        place(img, self.sprite, self.x, self.y, s, min(1, p * 1.3) * 0.92, self.rot)


class LabelOverlay(Overlay):
    def __init__(self, spec, scene):
        super().__init__(spec, scene)
        u = scene.u
        txt = spec.get("text", "")
        size = float(spec.get("size", 38)) * u
        tw = text_width(txt, "label", size)
        fill = C["lapis"] if scene.theme == "dark" else C["paper"]
        self.card = orn.cartouche(tw + 90 * u, size * 1.9, fill, u=u)
        col = C["gold_pale"] if scene.theme == "dark" else C["ink"]
        tb = TextBlock([txt], "label", size, col, shadow=None)
        place(self.card, tb.img, self.card.width / 2, self.card.height / 2 + 2 * u)

    def draw(self, img, t):
        p = ease_out(prog(t, self.at, self.at + 0.4))
        if p <= 0:
            return
        place(img, self.card, self.x, self.y + (1 - p) * 30 * self.scene.u, 1, p)


def make_overlay(spec, scene):
    k = spec.get("type", "label")
    return SealOverlay(spec, scene) if k == "seal" else LabelOverlay(spec, scene)


# ------------------------------------------------------------- scene types

class TitleScene(Scene):
    type = "title"
    default_bg = "lapis"
    default_transition = "light"

    def prepare(self):
        u = self.u
        self.R = 210 * u
        self.rays, self.disc = orn.shamsa(self.R, 32, u=u)
        self.emb = emblem(self.R * 0.42, u)
        title = self.spec.get("title", "")
        self.tb = self.block(title, "title", 104 * u, 900 * u, gold=True, max_lines=2,
                             glow=(14 * u, (255, 200, 110), 0.35, 0), line_h=1.45) if title else None
        sub = self.spec.get("subtitle")
        self.sub = None
        if sub:
            size = 40 * u
            tw = text_width(sub, "label", size)
            self.sub = orn.cartouche(min(940 * u, tw + 110 * u), size * 2.0, C["lapis"], u=u)
            tb = TextBlock([sub], "label", size, C["gold_pale"])
            place(self.sub, tb.img, self.sub.width / 2, self.sub.height / 2 + 2 * u)
        self.div = orn.divider(520 * u, u)
        self.halo = orn.glow(int(self.R * 1.7), (255, 205, 120), 0.45)

    def draw(self, img, t):
        W, H, u = self.W, self.H, self.u
        cx, cy = W / 2, H * 0.25
        place(img, self.halo, cx, cy, 1, ease_out(prog(t, 0, 0.8)) * (0.85 + 0.15 * math.sin(t * 2.1)))
        pr = prog(t, 0.05, 0.85)
        place(img, self.rays, cx, cy, 0.55 + 0.45 * ease_back(pr), ease_out(pr), rot=t * 4)
        pd = prog(t, 0, 0.6)
        place(img, self.disc, cx, cy, 0.7 + 0.3 * ease_back(pd), ease_out(pd))
        place(img, self.emb, cx, cy, 1, ease_out(prog(t, 0.4, 0.9)), rot=-t * 6)
        if self.tb:
            r = self.tb.reveal(ease_io(prog(t, 0.55, 1.6)), soft=80 * u)
            if r is not None:
                place(img, r, cx, H * 0.465)
        dv = orn.divider_reveal(self.div, ease_out(prog(t, 1.2, 1.8)))
        place(img, dv, cx, H * 0.465 + (self.tb.h / 2 if self.tb else 0) + 18 * u)
        if self.sub:
            p = ease_out(prog(t, 1.5, 2.0))
            place(img, self.sub, cx, H * 0.465 + (self.tb.h / 2 if self.tb else 0) + 95 * u + (1 - p) * 30 * u, 1, p)

    def sfx(self):
        return [(0.0, "air", 1.0)] + super().sfx()


def emblem(r, u):
    """Khatam (8-point star) emblem for medallion centres."""
    size = int(2 * r + 6)
    S = orn.SS
    img = Image.new("RGBA", (size * S, size * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = size * S / 2
    R = r * S
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).polygon(orn.star_pts(c, c, R, R * 0.74, 8, rot=math.pi / 8), fill=255)
    img.alpha_composite(orn.fill_mask(m, orn.gold_fill(img.width, img.height, radial=True)))
    d.polygon(orn.star_pts(c, c, R * 0.72, R * 0.53, 8, rot=math.pi / 8), fill=C["lapis"] + (255,))
    d.polygon(orn.star_pts(c, c, R * 0.47, R * 0.34, 8, rot=math.pi / 8 + math.pi / 8), fill=C["gold"] + (255,))
    rr = R * 0.15
    d.ellipse([c - rr, c - rr, c + rr, c + rr], fill=C["turq"] + (255,), outline=C["gold_pale"] + (255,), width=int(1.5 * u * S))
    return orn.premul_resize(img, (size, size))


class BasmalaScene(Scene):
    type = "basmala"
    default_bg = "night"
    default_transition = "light"
    subs_default = False

    def prepare(self):
        u = self.u
        txt = self.spec.get("text", "بِسْمِ اللَّهِ الرَّحْمَٰنِ الرَّحِيمِ")
        self.tb = self.block(txt, "quran", 92 * u, 940 * u, gold=True, max_lines=2, line_h=1.9,
                             glow=(18 * u, (255, 200, 110), 0.4, 0))
        self.div = orn.divider(560 * u, u)
        self.lamp = orn.lamp(150 * u, u, chain=160 * u)
        self.halo = orn.glow(int(260 * u), (255, 205, 120), 0.55)

    def draw(self, img, t):
        W, H, u = self.W, self.H, self.u
        cx = W / 2
        ly = -40 * u + 40 * u * ease_out(prog(t, 0, 0.9))
        rot = 4 * math.exp(-2 * t) * math.sin(5 * t) + 0.8 * math.sin(1.3 * t)
        lamp = orn_rotate_top(self.lamp, rot)
        place(img, self.halo, cx, ly + self.lamp.height * 0.78, 1, ease_out(prog(t, 0.3, 1.0)) * (0.8 + 0.2 * math.sin(t * 3.3)))
        comp(img, lamp, cx - lamp.width / 2, ly)
        r = self.tb.reveal(ease_io(prog(t, 0.4, 1.8)), soft=90 * u)
        if r is not None:
            place(img, r, cx, H * 0.40)
        place(img, orn.divider_reveal(self.div, ease_out(prog(t, 1.4, 2.0))), cx, H * 0.40 + self.tb.h / 2 + 20 * u)

    def sfx(self):
        return [(0.0, "air", 1.0)]


_AR_LETTER = re.compile(r"[\u0621-\u064A\u066E-\u06D3\u06D5\u06FA-\u06FF]")


class QuranText:
    """Qur'an text block shared by `verse` and `recite` scenes.

    Without `words` the whole block is ink-wiped right-to-left over `reveal`.
    With `words` (one start time per word of `text`, absolute seconds, numbers or
    {"s", "e"} dicts; waqf marks and the ayah number are not counted) every word
    is written in right-to-left exactly when it is recited, and the word being
    recited glows (gold on dark, red ink on paper)."""

    def __init__(self, scene, spec, size, max_w, max_lines=6):
        self.sc = sc = scene
        u = sc.u
        txt = spec.get("text", "").strip()
        # waqf signs (ۖ ۗ ۘ ۙ ۚ ۛ ۜ) sit over the end of the word they follow, as in a printed
        # mushaf; a sign left alone after a space is drawn out of place by the shaper
        txt = re.sub(r"\s+([\u06D6-\u06DC])", r"\1", txt)
        num = spec.get("ayah_num")
        # "font": "hafs" = the Madani mushaf: quran.com text_qpc_hafs in the KFGQPC Hafs font
        # (open tanween, mushaf sukun, waqf signs and ayah markers exactly as printed).
        # Tanzil "quran-uthmani" text marks open tanween with U+06ED, which Amiri Quran
        # draws as a stray small meem: never pair that text with the hafs font, and prefer hafs.
        self.hafs = hafs = spec.get("font") == "hafs"
        role = "quran_hafs" if hafs else "quran"
        if hafs:
            txt = txt.replace("\u00a0", " ")          # ayah number = its own unit, after the last word
            if num is not None:
                txt = txt + " " + to_ai(num)         # the font draws Arabic-Indic digits as the ayah marker
        else:
            if num is not None:
                txt = txt + " \u06DD" + to_ai(num)
            if not txt.startswith("\ufd3f"):
                txt = "\ufd3f" + txt + "\ufd3e"
        self.dark = dark = sc.theme == "dark"
        # hafs: the font has no ﴿﴾, so the verse gets drawn ornate brackets (our own design)
        self.brk = None
        want_brk = hafs and spec.get("brackets", True)
        if want_brk:
            max_w -= 2 * (size * 1.5 * 0.42 + 0.22 * size)
        # generous leading: Amiri Quran sets waqf signs high above the word, and
        # they must read as part of their own line, not the one above it
        self.tb = sc.block(txt, role, size, max_w,
                           gold=dark, color=None if dark else C["lapis"], max_lines=max_lines,
                           line_h=float(spec.get("line_h", 2.15 if hafs else 2.4)),
                           glow=(16 * u, (255, 200, 110), 0.32, 0) if dark else None,
                           shadow=(5 * u, 0, 3 * u, (0, 0, 0), 0.6) if dark else (4 * u, 0, 2 * u, (120, 90, 40), 0.25))
        if want_brk:
            bh = round(self.tb.size * 1.5, 1)
            pair = [orn.ayah_bracket(bh, u, "right"), orn.ayah_bracket(bh, u, "left")]
            glows = [shadow_of(b, 10 * u, (255, 200, 110), 0.45)[0] if dark else None for b in pair]
            self.brk = (pair, glows)
        self.marker = orn.emblem_small(30 * u) if hasattr(orn, "emblem_small") else emblem(30 * u, u)
        ref = spec.get("ref")
        self.ref = TextBlock([ref], "label", 36 * u, C["gold_pale"] if dark else C["rubric"]) if ref else None
        self.star = orn.star_sprite(11 * u, u, C["gold"])
        rv = spec.get("reveal")
        if rv:
            self.r0, self.r1 = rv[0] - sc.start, rv[1] - sc.start
        else:
            n = len(txt.split())
            self.r0, self.r1 = 0.4, 0.4 + min(max(1.2, n * 0.42), sc.dur * 0.8)
        self.units = None
        words = spec.get("words")
        if words:
            self._build_units(words)
            self.r1 = max(t for line in self.times for t in line if t < 1e8) + 0.3

    def _build_units(self, words):
        sc = self.sc
        starts, ends = [], []
        for w in words:
            if isinstance(w, dict):
                starts.append(float(w["s"]) - sc.start)
                ends.append(float(w["e"]) - sc.start if w.get("e") is not None else None)
            else:
                starts.append(float(w) - sc.start)
                ends.append(None)
        for i in range(len(ends)):
            if ends[i] is None:
                ends[i] = starts[i + 1] if i + 1 < len(starts) else starts[i] + 1.2
        units, times, wends = [], [], []
        k = 0
        last_s, last_e = 0.0, 0.3
        for line in self.tb.lines:
            lu, lt, le = [], [], []
            for ti, tok in enumerate(line.split(" ")):
                pieces = []
                if tok.startswith("\ufd3f"):
                    pieces.append(("\ufd3f", "open"))
                    tok = tok[1:]
                tail = None
                if tok.endswith("\ufd3e"):
                    tail = ("\ufd3e", "close")
                    tok = tok[:-1]
                if tok:
                    pieces.append((tok, "word" if _AR_LETTER.search(tok) else "mark"))
                if tail:
                    pieces.append(tail)
                for pi, (ptxt, kind) in enumerate(pieces):
                    space_before = ti > 0 and pi == 0
                    if kind == "open":
                        t0, t1 = 0.05, -1.0
                    elif kind == "close":   # closes the verse once its last word is written
                        t0, t1 = min(last_s + 0.55, last_e + 0.1), -1.0
                    elif kind == "word":
                        if k >= len(starts):
                            raise ValueError(f"verse at {sc.start}: more words in text than in 'words' ({len(starts)})")
                        t0, t1 = starts[k], ends[k]
                        last_s, last_e = t0, t1
                        k += 1
                    else:   # waqf sign or ayah number: after the word it follows
                        t0, t1 = min(last_s + 0.45, last_e), -1.0
                    lu.append((ptxt, space_before))
                    lt.append(t0)
                    le.append(t1)
            units.append(lu)
            times.append(lt)
            wends.append(le)
        if k != len(starts):
            raise ValueError(f"verse at {sc.start}: text has {k} words but 'words' has {len(starts)}")
        self.units, self.times, self.wends = units, times, wends
        self.spans = self.tb.unit_spans(units)
        # reveal duration per unit: quick ink stroke, shorter for fast words
        self.durs = []
        for lt, le in zip(times, wends):
            self.durs.append([max(0.18, min(0.5, (e - s) * 0.7)) if e > 0 else 0.35 for s, e in zip(lt, le)])

    def block_img(self, t):
        u = self.sc.u
        if self.units is None:
            return self.tb.reveal(ease_io(prog(t, self.r0, self.r1)), soft=90 * u)
        prg, glw = [], []
        for lt, le, ld in zip(self.times, self.wends, self.durs):
            prg.append([ease_out(prog(t, s - 0.06, s - 0.06 + d)) for s, d in zip(lt, ld)])
            glw.append([(ease_out(prog(t, s - 0.06, s + 0.2)) * (1 - ease_io(prog(t, e, e + 0.45)))) if e > 0 else 0.0
                        for s, e in zip(lt, le)])
        img, hl = self.tb.reveal_units(self.spans, prg, soft=34 * u, glow=glw)
        if hl is not None and hl.max() > 0.01:
            arr = np.asarray(img).astype(np.float32)
            if self.dark:
                tgt, k = np.array([255, 247, 226], np.float32), 0.6
            else:
                tgt, k = np.array(C["rubric"], np.float32), 0.85
            h = (hl * k)[..., None]
            arr[..., :3] += (tgt - arr[..., :3]) * h
            img = Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGBA")
        return img

    def bracket_times(self):
        if self.units is None:
            return self.r0, self.r1 - 0.1
        last = max(x for line in self.times for x in line if x < 1e8)
        return 0.05, last + 0.35

    def draw_brackets(self, img, t, cx, cy):
        tb, u = self.tb, self.sc.u
        (rb, lb), (rg, lg) = self.brk
        left, top = cx - tb.w / 2, cy - tb.h / 2
        gap = 0.22 * tb.size
        x0, a0 = tb.ink[0]
        xn, _ = tb.ink[-1]
        y0 = top + tb.pad + tb._base[0] - 0.24 * tb.size
        yn = top + tb.pad + tb._base[-1] - 0.24 * tb.size
        xr = left + tb.pad + x0 + a0 + gap + rb.width / 2
        xl = left + tb.pad + xn - gap - lb.width / 2
        t_open, t_close = self.bracket_times()
        for (spr, gl, x, y, t0) in ((rb, rg, xr, y0, t_open), (lb, lg, xl, yn, t_close)):
            p = prog(t, t0, t0 + 0.45)
            if p <= 0:
                continue
            sc_ = 0.7 + 0.3 * ease_back(p)
            if gl is not None:
                place(img, gl, x, y, sc_, ease_out(p) * (0.75 + 0.25 * math.sin(t * 2.2)))
            place(img, spr, x, y, sc_, ease_out(p))

    def draw(self, img, t, cx, cy, marker=True, ref=True):
        u = self.sc.u
        top = cy - self.tb.h / 2
        if marker:
            pm = prog(t, 0.15, 0.6)
            place(img, self.marker, cx, top - 34 * u, 0.6 + 0.4 * ease_back(pm), ease_out(pm), rot=t * 10)
        r = self.block_img(t)
        if r is not None:
            place(img, r, cx, cy)
        if self.brk:
            self.draw_brackets(img, t, cx, cy)
        if self.ref and ref:
            if self.units is None:
                pr = ease_out(prog(t, self.r1 - 0.3, self.r1 + 0.3))
            else:
                pr = ease_out(prog(t, 0.3, 0.9))
            y = cy + self.tb.h / 2 + 34 * u + (1 - pr) * 14 * u
            place(img, self.ref.img, cx, y, 1, pr)
            off = self.ref.w / 2 + 26 * u
            place(img, self.star, cx - off, y, 1, pr, rot=t * 20)
            place(img, self.star, cx + off, y, 1, pr, rot=-t * 20)


class VerseScene(Scene):
    """Qur'an verse: gold Naskh floating on the night sky over a large, slowly
    turning khatam star; a small star marker above, the sura reference below
    between two 8-point stars. No box, no tab."""
    type = "verse"
    default_bg = "night"
    default_transition = "light"

    def prepare(self):
        u = self.u
        self.qt = QuranText(self, self.spec, float(self.spec.get("size", 68)) * u, 880 * u)
        dark = self.theme == "dark"
        self.wm = orn.khatam_outline(430 * u, u, C["gold"], 2.0)
        self.halo = orn.glow(int(520 * u), (255, 200, 120), 0.28 if dark else 0.0)
        h = self.qt.tb.h
        self.cy = min(max(self.H * float(self.spec.get("cy", 0.35)), 0.13 * self.H + h / 2), self.H * 0.68 - h / 2)
        hk = self.spec.get("hook")
        self.hook = None
        if hk:   # cold-open title above the verse, on screen from the very first frame
            hs = float(self.spec.get("hook_size", 100)) * u
            mk = lambda sz: TextBlock([hk], "label_bold", sz, gold=True,  # noqa: E731
                                      glow=(18 * u, (255, 200, 110), 0.45, 0), shadow=(6 * u, 0, 3 * u, (0, 0, 0), 0.75))
            self.hook = mk(hs)
            if self.hook.w > 0.86 * self.W:
                self.hook = mk(hs * 0.86 * self.W / self.hook.w)
            self.hook_div = orn.divider(460 * u, u)
            self.cy = max(self.cy, self.H * 0.20 + self.hook.h + 60 * u + h / 2)

    def draw(self, img, t):
        W = self.W
        cx, cy = W / 2, self.cy
        if self.hook is not None:
            pulse = 1.0 + 0.025 * math.sin(2 * math.pi * t / 1.6)
            place(img, self.hook.img, W / 2, self.H * 0.17, pulse)
            place(img, self.hook_div, W / 2, self.H * 0.17 + self.hook.h / 2 + 24 * self.u)
        place(img, self.halo, cx, cy, 1, ease_out(prog(t, 0, 1.0)))
        pw = ease_out(prog(t, 0, 1.2))
        place(img, self.wm, cx, cy, 0.86 + 0.14 * pw, 0.16 * pw, rot=-20 * (1 - pw) + t * 2.2)
        self.qt.draw(img, t, cx, cy)

    def sfx(self):
        return [(0.0, "air", 0.8)] + super().sfx()


def sweep_over(img, sprite, cx, cy, p, u):
    """A soft diagonal gleam passing over the sprite's opaque pixels."""
    w, h = sprite.size
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    pos = (xx + yy * 0.5) / (w + h * 0.5)
    band = np.exp(-((pos - (p * 1.4 - 0.2)) ** 2) / (2 * 0.035 ** 2))
    a = np.asarray(sprite.getchannel("A")).astype(np.float32) / 255
    g = Image.new("RGBA", (w, h), (255, 240, 200, 0))
    g.putalpha(Image.fromarray((band * a * 120).astype(np.uint8)))
    comp(img, g, cx - w / 2, cy - h / 2)


class QuoteScene(Scene):
    type = "quote"
    default_bg = "lapis"
    default_transition = "page"

    def prepare(self):
        u = self.u
        txt = self.spec.get("text", "").strip()
        if self.spec.get("quotes", True) and not txt.startswith("«"):
            txt = "«" + txt + "»"
        self.tb = TextBlock(balanced_wrap(txt, "body_bold", 50 * u, 780 * u), "body_bold",
                            50 * u, C["ink"], line_h=1.72)
        if len(self.tb.lines) > 7:
            self.tb = TextBlock(balanced_wrap(txt, "body_bold", 40 * u, 800 * u), "body_bold",
                                40 * u, C["ink"], line_h=1.7)
        speaker = self.spec.get("speaker")
        src = self.spec.get("source")
        self.hdr = None
        if speaker:
            st = TextBlock([speaker], "title", 44 * u, gold=True, shadow=(3 * u, 0, 2 * u, (0, 0, 0), 0.6))
            self.hdr = orn.headpiece(min(820 * u, st.w + 200 * u), 80 * u, st.img, u)
        self.src = TextBlock(balanced_wrap(src, "sub_reg", 30 * u, 760 * u), "sub_reg", 30 * u,
                             C["rubric"], line_h=1.5) if src else None
        top = 70 * u + (self.hdr.height - 10 * u if self.hdr else 0)
        bottom = 70 * u + (self.src.h + 14 * u if self.src else 0)
        self.cw = 940 * u
        self.ch = top + self.tb.h + bottom
        self.card = orn.leaf(self.cw, self.ch, self.ctx.leaf_paper(), u)
        self.card_sh = shadow_sprite(self.card, 18 * u, 0.55)
        self.top, self.bottom = top, bottom
        rv = self.spec.get("reveal")
        if rv:
            self.r0, self.r1 = rv[0] - self.start, rv[1] - self.start
        else:
            n = len(txt.split())
            self.r0, self.r1 = 0.5, 0.5 + min(max(1.0, n * 0.30), self.dur * 0.78)
        self.cy = min(max(self.H * 0.36, 0.11 * self.H + self.ch / 2), self.H * 0.67 - self.ch / 2)
        self.div = orn.divider(300 * u, u)

    def draw(self, img, t):
        W, u = self.W, self.u
        cx, cy = W / 2, self.cy
        p = ease_out(prog(t, 0, 0.55))
        dy = (1 - p) * 60 * u
        rot = (1 - p) * -2.5
        place(img, self.card_sh, cx + 10 * u, cy + 16 * u + dy, 1, p ** 3, rot)
        place(img, self.card, cx, cy + dy, 1, p, rot)
        y0 = cy - self.ch / 2 + dy
        if self.hdr:
            ph = ease_out(prog(t, 0.3, 0.7))
            place(img, self.hdr, cx, y0 + 40 * u + self.hdr.height / 2, 1, ph * p)
        r = self.tb.reveal(ease_io(prog(t, self.r0, self.r1)), soft=70 * u)
        if r is not None and p > 0.3:
            place(img, r, cx, y0 + self.top + self.tb.h / 2)
        if self.src:
            ps = ease_out(prog(t, self.r1 - 0.2, self.r1 + 0.3))
            yy = y0 + self.top + self.tb.h + 22 * u
            place(img, orn.divider_reveal(self.div, ps), cx, yy)
            place(img, self.src.img, cx, yy + 18 * u + self.src.h / 2, 1, ps)

    def sfx(self):
        return [(0.05, "paper", 1.0)] + super().sfx()


def shadow_sprite(sprite, blur, opacity):
    from .util import shadow_of
    sh, pad = shadow_of(sprite, blur, (30, 18, 6), opacity)
    return sh


class NameScene(Scene):
    type = "name"
    default_bg = "paper"
    default_transition = "arch"

    def prepare(self):
        u = self.u
        self.aw, self.ah = 600 * u, 760 * u
        self.arch, _ = orn.arch_frame(self.aw, self.ah, band=18 * u, u=u, fill=C["lapis"])
        self.arch_sh = shadow_sprite(self.arch, 20 * u, 0.5 if self.theme == "light" else 0.8)
        name = self.spec.get("name", "")
        self.name = self.block(name, "title", 100 * u, 500 * u, gold=True, max_lines=2, line_h=1.35,
                               shadow=(5 * u, 0, 3 * u, (0, 0, 0), 0.7))
        ep = self.spec.get("epithet")
        self.ep = TextBlock(balanced_wrap(ep, "label", 34 * u, 470 * u), "label", 34 * u, C["gold_pale"]) if ep else None
        dates = self.spec.get("dates")
        self.dates = TextBlock([dates], "label", 32 * u, C["ivory_dim"]) if dates else None
        self.div = orn.divider(300 * u, u)
        img = self.ctx.path(self.spec.get("image"))
        self.portrait = None
        if img and os.path.exists(img):
            r = int(130 * u)
            im = grade(cover(Image.open(img).convert("RGB"), 2 * r, 2 * r)).convert("RGBA")
            m = Image.new("L", (2 * r * 3, 2 * r * 3), 0)
            ImageDraw.Draw(m).ellipse([0, 0, 6 * r - 1, 6 * r - 1], fill=255)
            im.putalpha(m.resize((2 * r, 2 * r), Image.LANCZOS))
            ring = Image.new("RGBA", (2 * r + int(16 * u), 2 * r + int(16 * u)), (0, 0, 0, 0))
            ImageDraw.Draw(ring).ellipse([0, 0, ring.width - 1, ring.height - 1], fill=C["gold"] + (255,))
            ring.alpha_composite(im, (int(8 * u), int(8 * u)))
            self.portrait = ring
        self.lamp = orn.lamp(110 * u, u, chain=90 * u)
        self.halo = orn.glow(int(150 * u), (255, 205, 120), 0.6)
        note = self.spec.get("note")
        self.note = None
        if note:
            size = 34 * u
            tw = text_width(note, "label", size)
            fill = C["paper"] if self.theme == "light" else C["lapis"]
            self.note = orn.cartouche(min(900 * u, tw + 100 * u), size * 1.9, fill, u=u)
            col = C["ink"] if self.theme == "light" else C["gold_pale"]
            tb = TextBlock([note], "label", size, col)
            place(self.note, tb.img, self.note.width / 2, self.note.height / 2 + 2 * u)

    def draw(self, img, t):
        W, H, u = self.W, self.H, self.u
        cx, cy = W / 2, H * 0.335
        top = cy - self.ah / 2
        p = prog(t, 0, 0.55)
        s = 0.9 + 0.1 * ease_back(p)
        place(img, self.arch_sh, cx + 8 * u, cy + 18 * u, s, ease_out(p) ** 3)
        place(img, self.arch, cx, cy, s, ease_out(p))
        if p < 0.6:
            return
        if self.portrait is not None:
            pp = ease_out(prog(t, 0.3, 0.8))
            place(img, self.portrait, cx, top + self.ah * 0.36, 0.85 + 0.15 * pp, pp)
        else:
            pl = prog(t, 0.25, 1.0)
            rot = 5 * math.exp(-2.2 * t) * math.sin(5.5 * t) + 0.9 * math.sin(1.4 * t)
            ly = top + 20 * u - (1 - ease_out(pl)) * 60 * u
            place(img, self.halo, cx, ly + self.lamp.height * 0.8, 1, ease_out(pl) * (0.75 + 0.25 * math.sin(t * 3.1)))
            lamp = orn_rotate_top(self.lamp, rot)
            comp(img, lamp, cx - lamp.width / 2, ly, ease_out(pl))
        base = top + self.ah * 0.50
        if self.ep:
            place(img, self.ep.img, cx, base, 1, ease_out(prog(t, 0.45, 0.9)))
            base += self.ep.h / 2 + 10 * u
        r = self.name.reveal(ease_io(prog(t, 0.45, 1.25)), soft=70 * u)
        if r is not None:
            place(img, r, cx, base + self.name.h / 2)
        base += self.name.h + 6 * u
        place(img, orn.divider_reveal(self.div, ease_out(prog(t, 1.0, 1.4))), cx, base)
        if self.dates:
            place(img, self.dates.img, cx, base + 14 * u + self.dates.h / 2, 1, ease_out(prog(t, 1.15, 1.6)))
        if self.note:
            pn = ease_out(prog(t, 1.3, 1.8))
            place(img, self.note, cx, cy + self.ah / 2 + 70 * u + (1 - pn) * 25 * u, 1, pn)

    def sfx(self):
        return [(0.0, "paper", 0.7)] + super().sfx()


def orn_rotate_top(sprite, deg):
    """Rotate a hanging sprite about its top-centre (keeps the chain anchored)."""
    if abs(deg) < 0.05:
        return sprite
    w, h = sprite.size
    big = Image.new("RGBA", (w, h * 2), (0, 0, 0, 0))
    big.paste(sprite, (0, h))
    r = big.rotate(deg, resample=Image.BICUBIC, expand=False, center=(w / 2, h))
    return r.crop((0, h, w, 2 * h))


class NumberScene(Scene):
    """Big number (counts up) over a khatam star that turns into place; the unit
    sits in a small cartouche; caption below an ornament row (no lines)."""
    type = "number"
    default_bg = "lapis"
    default_transition = "star"

    def prepare(self):
        u = self.u
        dark = self.theme == "dark"
        self.value = str(self.spec.get("value", ""))
        self.ai = uses_ai(self.value)
        digits = from_ai(self.value)
        self.target = int(digits) if digits.isdigit() else None
        self.count = self.spec.get("count", True) and self.target is not None
        cf = self.spec.get("count_from")
        self.cfrom = int(from_ai(cf)) if cf is not None else (int(self.target * 0.85) if self.target and self.target > 200 else 0)
        self.size = float(self.spec.get("size", 220)) * u
        self._cache = {}
        cap = self.spec.get("caption")
        self.cap = self.block(cap, "sub", 50 * u, 860 * u, color=self.text_col(), max_lines=2, line_h=1.45) if cap else None
        unit = self.spec.get("unit")
        self.unit = None
        if unit:
            size = 38 * u
            tw = text_width(unit, "label_bold", size)
            self.unit = orn.cartouche(tw + 90 * u, size * 1.85, C["lapis_dark"] if dark else C["lapis"], u=u)
            tb = TextBlock([unit], "label_bold", size, C["gold_pale"])
            place(self.unit, tb.img, self.unit.width / 2, self.unit.height / 2 + 2 * u)
        self.div = orn.divider(420 * u, u)
        self.star = orn.khatam_outline(250 * u, u, C["gold"], 2.4)
        self.halo = orn.glow(int(330 * u), (255, 205, 120), 0.35 if dark else 0.0)

    def num_sprite(self, v):
        s = str(v)
        if self.ai:
            s = to_ai(s)
        if s not in self._cache:
            if self.theme == "dark":
                tb = TextBlock([s], "number", self.size, gold=True, shadow=(8 * self.u, 0, 5 * self.u, (0, 0, 0), 0.75))
            else:
                tb = TextBlock([s], "number", self.size, C["lapis"], shadow=(5 * self.u, 0, 3 * self.u, (120, 90, 40), 0.3),
                               stroke=max(1, int(2 * self.u)), stroke_fill=C["gold"])
            if len(self._cache) > 64:
                self._cache.clear()
            self._cache[s] = tb.img
        return self._cache[s]

    def draw(self, img, t):
        W, H, u = self.W, self.H, self.u
        cx, cy = W / 2, H * 0.28
        place(img, self.halo, cx, cy, 1, ease_out(prog(t, 0, 0.8)))
        ps = ease_out(prog(t, 0, 1.0))
        place(img, self.star, cx, cy, 0.75 + 0.25 * ps, 0.55 * ps if self.theme == "dark" else 0.7 * ps,
              rot=-45 * (1 - ps) + t * 3)
        p = prog(t, 0, 1.2)
        spr = self.num_sprite(int(round(lerp(self.cfrom, self.target, ease_out(p))))) if self.count else self.num_sprite(self.value)
        place(img, spr, cx, cy, 0.9 + 0.1 * ease_back(prog(t, 0, 0.5)), ease_out(prog(t, 0, 0.35)))
        y = cy + 250 * u + 30 * u
        if self.unit:
            pu = ease_out(prog(t, 0.6, 1.0))
            place(img, self.unit, cx, y + (1 - pu) * 20 * u, 1, pu)
            y += self.unit.height * 0.5 + 34 * u
        place(img, orn.divider_reveal(self.div, ease_out(prog(t, 0.8, 1.3))), cx, y)
        if self.cap:
            pc = ease_out(prog(t, 0.9, 1.4))
            place(img, self.cap.img, cx, y + 34 * u + self.cap.h / 2 + (1 - pc) * 20 * u, 1, pc)

    def sfx(self):
        return [(0.0, "thud", 0.6)] + super().sfx()


class TextScene(Scene):
    type = "text"
    default_bg = "lapis"
    default_transition = "dissolve"

    def prepare(self):
        u = self.u
        dark = self.theme == "dark"
        self.tb = self.block(self.spec.get("text", ""), "title", float(self.spec.get("size", 100)) * u,
                             900 * u, gold=dark, color=None if dark else C["ink"], max_lines=3, line_h=1.4,
                             glow=(14 * u, (255, 200, 110), 0.3, 0) if dark else None)
        cap = self.spec.get("caption")
        self.cap = self.block(cap, "sub", 44 * u, 860 * u, max_lines=3, line_h=1.5) if cap else None
        self.div = orn.divider(460 * u, u)

    def draw(self, img, t):
        W, H, u = self.W, self.H, self.u
        cx, cy = W / 2, H * 0.33
        r = self.tb.reveal(ease_io(prog(t, 0.1, 1.1)), soft=90 * u)
        if r is not None:
            place(img, r, cx, cy)
        y = cy + self.tb.h / 2 + 16 * u
        place(img, orn.divider_reveal(self.div, ease_out(prog(t, 0.8, 1.3))), cx, y)
        if self.cap:
            pc = ease_out(prog(t, 1.0, 1.5))
            place(img, self.cap.img, cx, y + 30 * u + self.cap.h / 2, 1, pc)


class PointsScene(Scene):
    type = "points"
    default_bg = "lapis"
    default_transition = "page"

    def prepare(self):
        u = self.u
        dark = self.theme == "dark"
        h = self.spec.get("heading")
        self.hdr = None
        if h:
            size = 44 * u
            tw = text_width(h, "title", size)
            self.hdr = orn.cartouche(min(940 * u, tw + 140 * u), size * 2.1, C["lapis_dark"] if dark else C["lapis"], u=u)
            tb = TextBlock([h], "title", size, C["gold_pale"])
            place(self.hdr, tb.img, self.hdr.width / 2, self.hdr.height / 2 + 4 * u)
        self.items = []
        items = self.spec.get("items", [])
        n = max(1, len(items))
        ih = 104 * u
        for i, it in enumerate(items):
            if isinstance(it, str):
                it = {"text": it}
            txt = it.get("text", "")
            size = 42 * u
            while text_width(txt, "sub", size) > 690 * u and size > 26 * u:
                size *= 0.93
            card = orn.cartouche(860 * u, ih, C["lapis"] if dark else C["paper"], u=u)
            tb = TextBlock([txt], "sub", size, C["ivory"] if dark else C["ink"])
            place(card, tb.img, card.width / 2 - 20 * u, card.height / 2 + 2 * u)
            num = orn.rosette(30 * u, center=C["lapis_dark"])
            nt = TextBlock([to_ai(i + 1)], "label_bold", 30 * u, C["gold_pale"])
            place(num, nt.img, num.width / 2, num.height / 2 + 2 * u)
            place(card, num, card.width - 80 * u, card.height / 2)
            at = it.get("at")
            at = (float(at) - self.start) if at is not None else 0.45 + i * 0.65
            st = it.get("strike_at")
            st = float(st) - self.start if st is not None else None
            self.items.append((card, at, st, it.get("mark")))
        self.ih = ih
        self.gap = 128 * u

    def draw(self, img, t):
        W, H, u = self.W, self.H, self.u
        cx = W / 2
        y = H * 0.16
        if self.hdr:
            ph = ease_out(prog(t, 0, 0.5))
            place(img, self.hdr, cx, y + (1 - ph) * -20 * u, 1, ph)
            y += self.hdr.height / 2 + 90 * u
        n = len(self.items)
        y0 = y
        for i, (card, at, st, mark) in enumerate(self.items):
            p = ease_out(prog(t, at, at + 0.4))
            if p <= 0:
                continue
            yy = y0 + i * self.gap
            dim = 1.0
            if st is not None and t > st:
                dim = 1 - 0.45 * ease_out(prog(t, st, st + 0.3))
            place(img, card, cx + (1 - p) * 70 * u, yy, 1, p * dim)
            if st is not None and t > st:
                ps = ease_out(prog(t, st, st + 0.3))
                x1 = cx + 360 * u
                x0 = x1 - 720 * u * ps
                d = ImageDraw.Draw(img)
                d.line([(x1, yy - 6 * u), (x0, yy + 4 * u)], fill=C["rubric"] + (255,), width=int(6 * u))
            if mark == "check" and t > at + 0.4:
                pm = ease_out(prog(t, at + 0.4, at + 0.7))
                draw_check(img, cx - 390 * u, yy, 26 * u, pm, C["turq_light"], u)

    def sfx(self):
        self._prepare_all()
        out = super().sfx()
        for (_, at, st, _) in self.items:
            out.append((at, "paper", 0.6))
            if st is not None:
                out.append((st, "thud", 0.5))
        if self.hdr:
            out.append((0.0, "paper", 0.6))
        return out


def draw_check(img, x, y, s, p, col, u):
    d = ImageDraw.Draw(img)
    pts = [(x - s, y), (x - s * 0.3, y + s * 0.7), (x + s, y - s * 0.8)]
    if p < 0.5:
        q = p / 0.5
        pts = [pts[0], (lerp(pts[0][0], pts[1][0], q), lerp(pts[0][1], pts[1][1], q))]
    else:
        q = (p - 0.5) / 0.5
        pts = [pts[0], pts[1], (lerp(pts[1][0], pts[2][0], q), lerp(pts[1][1], pts[2][1], q))]
    d.line(pts, fill=tuple(col) + (255,), width=int(7 * u), joint="curve")


class MediaScene(Scene):
    """Base for image / footage inside a mihrab-arch window (or full-bleed)."""
    default_transition = "arch"

    def window_geom(self):
        u = self.u
        if self.mode == "full":
            return self.W, self.H, self.W / 2, self.H / 2
        w = float(self.spec.get("w", 860)) * u
        h = float(self.spec.get("h", 1000)) * u
        return w, h, self.W / 2, float(self.spec.get("cy", 0.335)) * self.H

    def prepare(self):
        u = self.u
        self.mode = self.spec.get("frame", "arch")
        w, h, cx, cy = self.window_geom()
        self.ww, self.wh, self.cx, self.cy = w, h, cx, cy
        if self.mode == "arch":
            self.frame, self.mask = orn.arch_frame(w, h, band=18 * u, u=u, fill=None)
            self.frame_sh = shadow_sprite(self.frame, 22 * u, 0.6)
        elif self.mode == "full":
            self.frame = orn.frame_lines(self.W, self.H, u, 30, "dark")
            yy = np.linspace(0, 1, self.H)[:, None]
            g = (np.clip((yy - 0.55) / 0.45, 0, 1) ** 1.5 * 200).astype(np.uint8)
            grad = Image.new("RGBA", (self.W, self.H), (5, 10, 20, 0))
            grad.putalpha(Image.fromarray(np.repeat(g, self.W, axis=1)))
            self.grad = grad
        cap = self.spec.get("caption")
        self.cap = None
        if cap:
            size = 36 * u
            tw = text_width(cap, "label", size)
            fill = C["paper"] if self.theme == "light" else C["lapis"]
            self.cap = orn.cartouche(min(900 * u, tw + 100 * u), size * 1.9, fill, u=u)
            col = C["ink"] if self.theme == "light" else C["gold_pale"]
            tb = TextBlock([cap], "label", size, col)
            place(self.cap, tb.img, self.cap.width / 2, self.cap.height / 2 + 2 * u)

    def content(self, t):
        raise NotImplementedError

    def background(self, t):
        if self.mode == "full":
            return Image.new("RGBA", (self.W, self.H), C["lapis_dark"] + (255,))
        return super().background(t)

    def draw(self, img, t):
        u = self.u
        if self.mode == "full":
            c = self.content(t).convert("RGBA")
            img.alpha_composite(c)
            img.alpha_composite(self.grad)
            img.alpha_composite(self.frame)
        else:
            p = prog(t, 0, 0.5)
            s = 0.93 + 0.07 * ease_back(p)
            a = ease_out(p)
            win = self.content(t).convert("RGBA")
            win.putalpha(self.mask)
            win.alpha_composite(self.frame)
            place(img, self.frame_sh, self.cx + 8 * u, self.cy + 20 * u, s, a ** 3)
            place(img, win, self.cx, self.cy, s, a)
        if self.cap:
            pc = ease_out(prog(t, 0.5, 1.0))
            y = self.cy + self.wh / 2 + 60 * u if self.mode == "arch" else self.H * 0.64
            place(img, self.cap, self.W / 2, y + (1 - pc) * 25 * u, 1, pc)


class ImageScene(MediaScene):
    type = "image"
    default_bg = "paper"

    def prepare(self):
        super().prepare()
        p = self.ctx.path(self.spec.get("path"))
        im = Image.open(p).convert("RGB")
        kb = 1.10
        self.src = grade(cover(im, self.ww * kb, self.wh * kb))

    def content(self, t):
        kb = 1.10
        z = 1 + (kb - 1) * (1 - ease_sine(clamp01(t / self.dur)))
        w, h = self.ww, self.wh
        cw, ch = self.src.width / z, self.src.height / z
        x0 = (self.src.width - cw) / 2
        y0 = (self.src.height - ch) / 2
        return self.src.resize((int(w), int(h)), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))


class FootageScene(MediaScene):
    type = "footage"
    default_bg = "lapis"
    default_transition = "dissolve"

    def prepare(self):
        super().prepare()
        src = self.ctx.path(self.spec.get("src") or self.ctx.meta.get("source_video"))
        self.reader = VideoReader(src, self.ww, self.wh, self.ctx.fps)
        self.src_start = float(self.spec.get("src_start", self.start))
        self.speed = float(self.spec.get("speed", 1.0))
        self.do_grade = self.spec.get("grade", True)
        if self.mode == "full":
            self.zoom = float(self.spec.get("zoom", 0.0))

    def content(self, t):
        st = self.src_start + max(0.0, t) * self.speed
        f = self.reader.frame(st)
        return grade(f) if self.do_grade else f


def name_banner(name, note, u, size=50):
    """Reciter name banner (lafita): gold name over an optional ivory second line on
    orn.ribbon_banner. Returns (sprite, band height); the band is the sprite's top part."""
    nm = TextBlock([name], "title", size * u, gold=True, shadow=(3 * u, 0, 2 * u, (0, 0, 0), 0.6))
    nt = TextBlock([note], "label", size * 0.6 * u, C["ivory"]) if note else None
    bw = max(nm.w, nt.w if nt else 0) + 150 * u
    bh = nm.h * 0.78 + (nt.h * 0.95 if nt else 0) + 26 * u
    rib = orn.ribbon_banner(round(bw), round(bh), u).copy()
    tx = rib.width / 2
    place(rib, nm.img, tx, 13 * u + nm.h * 0.78 / 2 + 2 * u)
    if nt:
        place(rib, nt.img, tx, 13 * u + nm.h * 0.78 + nt.h * 0.95 / 2 - 2 * u)
    return rib, bh


def quran_line(text, size, max_w, u, dark=True, color=None):
    """A static Qur'an line in the Madani mushaf font between the drawn ayah brackets
    (for covers and stills). text: quran.com text_qpc_hafs words, cut, never retyped."""
    br_w = size * 1.5 * 0.42
    lines = balanced_wrap(text.replace("\u00a0", " "), "quran_hafs", size, max_w - 2 * (br_w + 0.22 * size))
    tb = TextBlock(lines, "quran_hafs", size, color or C["lapis"], line_h=2.1, gold=dark,
                   glow=(14 * u, (255, 200, 110), 0.3, 0) if dark else None,
                   shadow=(5 * u, 0, 3 * u, (0, 0, 0), 0.6) if dark else (3 * u, 0, 2 * u, (120, 90, 40), 0.25))
    rb = orn.ayah_bracket(round(tb.size * 1.5, 1), u, "right")
    lb = orn.ayah_bracket(round(tb.size * 1.5, 1), u, "left")
    gap = 0.22 * tb.size
    x0, a0 = tb.ink[0]
    xn, _ = tb.ink[-1]
    xr = tb.pad + x0 + a0 + gap + rb.width / 2
    xl = tb.pad + xn - gap - lb.width / 2
    lo = min(0, xl - lb.width / 2)
    hi = max(tb.w, xr + rb.width / 2)
    out = Image.new("RGBA", (int(hi - lo) + 2, tb.h), (0, 0, 0, 0))
    out.alpha_composite(tb.img, (int(-lo), 0))
    for spr, x, y in ((rb, xr, tb.pad + tb._base[0] - 0.24 * tb.size), (lb, xl, tb.pad + tb._base[-1] - 0.24 * tb.size)):
        if dark:
            place(out, shadow_of(spr, 10 * u, (255, 200, 110), 0.45)[0], x - lo, y)
        place(out, spr, x - lo, y)
    return out


class ReciteScene(FootageScene):
    """Recitation. Default ("frame": "lawha"): one illuminated plaque filling the screen -
    gold strapwork border with khatam corners and a domed crest, the reciter's footage in a
    gold-framed window at the top, an ornament row, the verse written word by word below
    (see QuranText) and the sura reference in a cartouche on the bottom border.
    "frame": "arch" keeps the older mihrab-arch window with the verse under it.
    Use a pre-cropped clip (`src`) that excludes logos / overlays of the source; for the
    lawha cut it to the window size (default 872 x 698 at 1080 wide, aspect 1.25)."""
    type = "recite"
    default_bg = "night"
    default_transition = "arch"
    subs_default = False

    def _lawha_geom(self):
        u, sp = self.u, self.spec
        pw = int(float(sp.get("panel_w", 960)) * u)
        top = self.H * float(sp.get("panel_top", 0.125))
        ph = int(self.H * float(sp.get("panel_bottom", 0.90)) - top)
        m = int(44 * u)
        ww = pw - 2 * m
        wh = int(float(sp.get("win_h", ww / float(sp.get("aspect", 1.25)))))
        wy = int(50 * u)
        return pw, ph, top, (m, wy, m + ww, wy + wh)

    def _fade_geom(self):
        ww = self.W
        wh = int(ww / float(self.spec.get("aspect", 1.5126)))
        wh -= wh % 2
        return ww, wh, self.H * float(self.spec.get("top", 0.40))

    def window_geom(self):
        u = self.u
        if self.spec.get("frame") == "fade":
            ww, wh, top = self._fade_geom()
            return ww, wh, self.W / 2, top + wh / 2
        if self.spec.get("frame", "lawha") == "lawha":
            pw, ph, top, (x0, y0, x1, y1) = self._lawha_geom()
            return x1 - x0, y1 - y0, self.W / 2, top + (y0 + y1) / 2
        w = float(self.spec.get("w", 860)) * u
        h = float(self.spec.get("h", 930)) * u
        return w, h, self.W / 2, float(self.spec.get("cy", 0.29)) * self.H

    def prepare(self):
        self.spec.setdefault("frame", "fade")
        super().prepare()
        u = self.u
        if self.mode == "fade":
            ww, wh, top = self._fade_geom()
            self.ftop = top
            # feathered edges: the footage melts into the background, no frame
            yy = np.linspace(0, 1, wh, dtype=np.float32)[:, None]
            xx = np.linspace(0, 1, ww, dtype=np.float32)[None, :]
            sm = lambda v: v * v * (3 - 2 * v)  # noqa: E731
            a = (sm(np.clip(yy / 0.16, 0, 1)) * sm(np.clip((1 - yy) / 0.42, 0, 1))
                 * sm(np.clip(xx / 0.05, 0, 1)) * sm(np.clip((1 - xx) / 0.05, 0, 1)))
            self.fmask = Image.fromarray((a * 255).astype(np.uint8), "L")
            # the verse above, the footage below (like an illustrated verse card)
            self.qt = QuranText(self, self.spec, float(self.spec.get("size", 80)) * u, 940 * u, max_lines=3)
            self.div = orn.divider(520 * u, u)
            self.div_y = top + 6 * u
            f0, f1 = self.H * 0.125, self.div_y - 110 * u      # text area; the ref sits under it
            self.ty = max(f0 + self.qt.tb.h / 2, (f0 + f1) / 2)
            return
        if self.mode != "lawha":
            self.qt = QuranText(self, self.spec, float(self.spec.get("size", 72)) * u, 920 * u, max_lines=3)
            # optional name banner (lafita) over the bottom of the window: "banner" = the
            # reciter's name, "banner_note" = a second, smaller line (sura / ayat)
            self.banner = None
            name = self.spec.get("banner")
            if name:
                rib, bh = name_banner(name, self.spec.get("banner_note"), u)
                self.banner = rib
                self.banner_sh = shadow_sprite(rib, 12 * u, 0.6)
                self.banner_y = self.cy + self.wh / 2 - 6 * u + rib.height / 2 - bh * 0.32
            top = self.cy + self.wh / 2 + (92 * u if self.banner is None else self.banner.height + 40 * u)
            self.ty = min(top + self.qt.tb.h / 2, self.H * 0.79 - self.qt.tb.h / 2)
            return
        pw, ph, top, win = self._lawha_geom()
        self.pw, self.ph, self.ptop, self.win = pw, ph, top, win
        self.panel, self.wmask = orn.lawha(pw, ph, win, u)
        self.crest = self.panel.height - ph
        self.panel_sh = shadow_sprite(self.panel, 24 * u, 0.55)
        band = 30 * u
        self.qt = QuranText(self, self.spec, float(self.spec.get("size", 80)) * u, (win[2] - win[0]) - 60 * u, max_lines=3)
        self.div = orn.divider(520 * u, u)
        self.div_y = top + win[3] + 58 * u
        f0, f1 = self.div_y + 40 * u, top + ph - band - 56 * u
        self.ty = (f0 + f1) / 2
        ref = self.spec.get("ref")
        self.cart = None
        if ref:
            size = 34 * u
            tb = TextBlock([ref], "label", size, C["gold_pale"])
            self.cart = orn.cartouche(tb.w + 110 * u, size * 1.85, C["lapis"], u=u)
            place(self.cart, tb.img, self.cart.width / 2, self.cart.height / 2 + 2 * u)
        self.cart_y = top + ph - band / 2

    def draw(self, img, t):
        if self.mode == "fade":
            u = self.u
            a = ease_out(prog(t, 0, 0.6))
            vid = self.content(t).convert("RGBA")
            if vid.size != self.fmask.size:
                vid = vid.resize(self.fmask.size, Image.BICUBIC)
            vid.putalpha(self.fmask)
            place(img, vid, self.W / 2, self.ftop + self.wh / 2 + (1 - a) * 18 * u, 1, a)
            place(img, orn.divider_reveal(self.div, ease_out(prog(t, 0.25, 0.85))), self.W / 2, self.div_y)
            self.qt.draw(img, t, self.W / 2, self.ty, marker=False)
            return
        if self.mode != "lawha":
            super().draw(img, t)
            if self.banner is not None:
                u = self.u
                p = prog(t, 0.35, 0.9)
                sx = 0.55 + 0.45 * ease_back(p)
                place(img, self.banner_sh, self.W / 2 + 4 * u, self.banner_y + 10 * u, sx, ease_out(p) * 0.8)
                place(img, self.banner, self.W / 2, self.banner_y, sx, ease_out(p))
            self.qt.draw(img, t, self.W / 2, self.ty)
            return
        u = self.u
        p = prog(t, 0, 0.5)
        s = 0.95 + 0.05 * ease_back(p)
        a = ease_out(p)
        layer = self.panel.copy()
        x0, y0 = self.win[0], self.crest + self.win[1]
        vid = self.content(t).convert("RGBA")
        if vid.size != self.wmask.size:
            vid = vid.resize(self.wmask.size, Image.BICUBIC)
        vid.putalpha(self.wmask)
        under = Image.new("RGBA", layer.size, (0, 0, 0, 0))
        under.paste(vid, (int(x0), int(y0)))
        under.alpha_composite(layer)
        cy = self.ptop - self.crest + self.panel.height / 2
        place(img, self.panel_sh, self.W / 2 + 6 * u, cy + 16 * u, s, a ** 3)
        place(img, under, self.W / 2, cy, s, a)
        place(img, orn.divider_reveal(self.div, ease_out(prog(t, 0.25, 0.85))), self.W / 2, self.div_y, 1, a)
        self.qt.draw(img, t, self.W / 2, self.ty, marker=False, ref=False)
        if self.cart is not None:
            pc = ease_out(prog(t, 0.35, 0.9))
            place(img, self.cart, self.W / 2, self.cart_y, 0.9 + 0.1 * pc, pc)


class OutroScene(Scene):
    type = "outro"
    default_bg = "lapis"
    default_transition = "dissolve"
    subs_default = False

    def prepare(self):
        u = self.u
        meta = self.ctx.meta
        self.R = 200 * u
        self.rays, self.disc = orn.shamsa(self.R, 32, u=u)
        logo = self.ctx.path(self.spec.get("logo") or meta.get("logo"))
        self.center = None
        rd = int(self.R * 0.64 * 0.86)
        if logo and os.path.exists(logo):
            im = cover(Image.open(logo).convert("RGBA"), 2 * rd, 2 * rd)
            m = Image.new("L", (6 * rd, 6 * rd), 0)
            ImageDraw.Draw(m).ellipse([0, 0, 6 * rd - 1, 6 * rd - 1], fill=255)
            a = np.minimum(np.asarray(im.getchannel("A")), np.asarray(m.resize((2 * rd, 2 * rd), Image.LANCZOS)))
            im.putalpha(Image.fromarray(a))
            self.center = im
        else:
            self.center = emblem(self.R * 0.42, u)
        name = self.spec.get("account") or meta.get("account") or ""
        handle = self.spec.get("handle") or meta.get("handle") or ""
        if handle and not handle.startswith("@"):
            handle = "@" + handle
        tag = self.spec.get("tagline", meta.get("tagline"))
        self.name = self.block(name, "title", 92 * u, 900 * u, gold=True, max_lines=2, line_h=1.35,
                               glow=(12 * u, (255, 200, 110), 0.3, 0)) if name else None
        self.handle = TextBlock([handle], "body_bold", 54 * u, C["ivory"], shadow=self.shadow()) if handle else None
        self.tag = self.block(tag, "sub", 40 * u, 860 * u, color=C["gold_pale"], max_lines=2) if tag else None
        self.div = orn.divider(420 * u, u)
        self.halo = orn.glow(int(self.R * 1.7), (255, 205, 120), 0.45)

    def draw(self, img, t):
        W, H, u = self.W, self.H, self.u
        cx, cy = W / 2, H * 0.29
        place(img, self.halo, cx, cy, 1, ease_out(prog(t, 0, 0.8)))
        pr = prog(t, 0.05, 0.85)
        place(img, self.rays, cx, cy, 0.55 + 0.45 * ease_back(pr), ease_out(pr), rot=t * 4)
        pd = prog(t, 0, 0.6)
        place(img, self.disc, cx, cy, 0.7 + 0.3 * ease_back(pd), ease_out(pd))
        place(img, self.center, cx, cy, 1, ease_out(prog(t, 0.35, 0.9)))
        y = cy + self.R + 70 * u
        if self.name:
            r = self.name.reveal(ease_io(prog(t, 0.5, 1.4)), soft=80 * u)
            if r is not None:
                place(img, r, cx, y + self.name.h / 2)
            y += self.name.h + 4 * u
        place(img, orn.divider_reveal(self.div, ease_out(prog(t, 1.1, 1.6))), cx, y)
        y += 30 * u
        if self.handle:
            r = self.handle.reveal(ease_io(prog(t, 1.3, 2.1)), soft=60 * u, rtl=False)
            if r is not None:
                place(img, r, cx, y + self.handle.h / 2)
            y += self.handle.h + 10 * u
        if self.tag:
            pt = ease_out(prog(t, 2.0, 2.5))
            place(img, self.tag.img, cx, y + self.tag.h / 2 + (1 - pt) * 16 * u, 1, pt)
        # fade out at the very end
        fo = prog(t, self.dur - 0.7, self.dur)
        if fo > 0:
            ov = Image.new("RGBA", img.size, C["lapis_dark"] + (int(255 * ease_io(fo)),))
            img.alpha_composite(ov)

    def sfx(self):
        return [(0.0, "air", 1.0), (1.3, "paper", 0.5)]


TYPES = {c.type: c for c in [TitleScene, BasmalaScene, VerseScene, QuoteScene, NameScene,
                             NumberScene, TextScene, PointsScene, ImageScene, FootageScene,
                             ReciteScene, OutroScene]}
TYPES["hadith"] = QuoteScene
TYPES["heading"] = TextScene
TYPES["person"] = NameScene
TYPES["tilawa"] = ReciteScene


def make_scene(spec, ctx):
    k = spec.get("type", "text")
    if k not in TYPES:
        raise ValueError(f"unknown scene type {k!r}; known: {sorted(TYPES)}")
    return TYPES[k](spec, ctx)
