"""Scene types. A scene draws a background (RGB) and a foreground onto an RGBA canvas
for local time tl (seconds since scene start) and absolute time T."""
import math
import os
import re
import unicodedata

import numpy as np

from PIL import Image, ImageDraw, ImageFilter

from .bgs import ProcBG, VideoReader, soft_bg, vivid
from .anim import EMOTE_PARTS, AnimatedIcon, SequenceIcon
from .icons import anim_name, cr_manifest, icon, load_sequence, resolve
from .particles import Burst
from .style import C, is_rtl
from .text import TitleLines, fit_size, plain, place_text, sprite
from .util import clamp01, comp, ease_back, ease_out, place, radial, rrect_mask, vgrad, lerp

IMG_EXT = (".png", ".jpg", ".jpeg", ".webp")
PUNCT = re.compile(r"[\s‌‍ـ!?؟،,.؛;:\"'«»()\[\]*]+")


def norm(w):
    w = unicodedata.normalize("NFKC", w)
    w = PUNCT.sub("", w)
    return w.replace("ي", "ی").replace("ك", "ک").replace("ە", "ه").replace("ھ", "ه").lower()


# ----------------------------------------------------------------- context

class Ctx:
    def __init__(self, W, H, fps, base_dir, cache_dir, meta, words):
        self.W, self.H, self.fps = W, H, fps
        self.u = W / 1080.0
        self.base_dir, self.cache_dir, self.meta = base_dir, cache_dir, meta
        self.words = words or []
        self._readers = {}
        self._bgs = {}

    def path(self, p):
        if p is None:
            return None
        return p if os.path.isabs(p) else os.path.join(self.base_dir, p)

    def reader(self, path, offset, clean, crop=None):
        key = (path, round(offset, 3), tuple(clean) if clean else None, tuple(crop) if crop else None)
        if key not in self._readers:
            self._readers[key] = VideoReader(path, self.W, self.H, self.fps, clean, crop)
        return self._readers[key]

    def proc_bg(self, kind):
        if kind not in self._bgs:
            self._bgs[kind] = ProcBG(kind, self.W, self.H, self.u, self.cache_dir)
        return self._bgs[kind]

    def close(self):
        for r in self._readers.values():
            r.close()

    def word_times(self, texts, t0, t1, gap=0.16):
        """Times at which each caption word is spoken (matched in order inside [t0-0.3, t1]);
        unmatched words follow the previous one by `gap`."""
        pool = [w for w in self.words if t0 - 0.3 <= w["s"] < t1]
        out, k, last = [], 0, None
        for tx in texts:
            n = norm(tx)
            hit = None
            for j in range(k, len(pool)):
                pw = norm(pool[j]["w"])
                if n and pw and (pw == n or (len(n) > 2 and (pw.startswith(n) or n.startswith(pw)))):
                    hit = j
                    break
            if hit is not None:
                tm = max(pool[hit]["s"], last + 0.06 if last is not None else -1)
                k = hit + 1
            else:
                tm = (last + gap) if last is not None else t0 + 0.05
            out.append(tm)
            last = tm
        return out


def bg_art_path(name):
    """'cr:goblin_world', 'bg_goblin_world' or 'goblin_world' -> path of the pack's scene art, else None."""
    if not isinstance(name, str):
        return None
    key = name[3:] if name.startswith("cr:") else name
    key = key if key.startswith("bg_") else "bg_" + key
    meta = cr_manifest().get(key)
    if meta and meta.get("kind") == "bg":
        from .icons import CR_DIR
        return os.path.join(CR_DIR, meta["file"])
    return None


def is_emote(name):
    r = resolve(str(name)) if name else ""
    return r.startswith("emote_") or cr_manifest().get(r, {}).get("kind") in ("emote", "emote_anim")


def make_anim(name, sprite, spec, strength=1.0):
    mode = spec.get("anim") or ("emote" if is_emote(name) else "float")
    if mode != "emote":
        return None
    seq = anim_name(str(name))
    if seq:                                    # real in-game animation (from a screen recording)
        frames, fps = load_sequence(seq, max(sprite.width, sprite.height))
        return SequenceIcon(frames, fps)
    part = spec.get("part", EMOTE_PARTS.get(resolve(str(name))))
    return AnimatedIcon(sprite, "emote", part, strength)


def place_anim(img, anim, t, cx, cy, sc, alpha, rot, u):
    spr, sx, sy, r2, dy = anim.frame(t)
    w, h = max(1, int(spr.width * sc * sx)), max(1, int(spr.height * sc * sy))
    spr = spr.resize((w, h), Image.BILINEAR)
    # squash keeps the bottom on the ground
    place(img, spr, cx, cy + dy * u + (spr.height - spr.height / max(0.5, sy)) / 2, 1.0, alpha, rot=rot + r2)


def split_words(text):
    """Caption words; '_' glues words that should pop together (e.g. 'پتر_ژ')."""
    return [w.replace("_", " ") for w in text.split()]


# ------------------------------------------------------------------ scenes

class Scene:
    default_bg = "art"
    default_subs = True
    default_blur = 0.0
    default_dim = 0.0

    def __init__(self, spec, ctx):
        self.spec = spec
        self.ctx = ctx
        self.W, self.H, self.u = ctx.W, ctx.H, ctx.u
        self.start = float(spec["start"])
        self.end = float(spec.get("end", self.start + 3))
        self.transition = spec.get("transition", "slide")
        self.tdur = float(spec.get("tdur", 0.32))
        self.subs = spec.get("subs", self.default_subs)
        self.particles = spec.get("particles", True)
        bg = spec.get("bg") or (("footage" if (ctx.meta.get("source_video") or spec.get("video"))
                                 else self.pick_default_bg()))
        self.bg = bg
        self.blur = float(spec.get("blur", self.default_blur))
        self.dim = float(spec.get("dim", self.default_dim))
        self.zoom = float(spec.get("zoom", 0.05))
        self._still = None
        if bg == "footage":
            src = ctx.path(spec.get("video") or ctx.meta.get("source_video"))
            if not src or not os.path.exists(src):
                raise SystemExit(f"scene at {self.start}s: bg footage but no video file ({src})")
            self.src_offset = float(spec.get("src_start", self.start)) - self.start
            self.speed = float(spec.get("speed", 1.0))
            clean = spec.get("clean", ctx.meta.get("clean_text"))
            self.reader = ctx.reader(src, self.src_offset, clean, spec.get("crop", ctx.meta.get("crop")))
        elif bg_art_path(bg):                       # official Clash Royale scene art (assets/cr_bg)
            self._still = Image.open(bg_art_path(bg)).convert("RGB")
            if "dim" not in spec:
                self.dim = max(self.dim, 0.12)
            if "zoom" not in spec:
                self.zoom = 0.09
        elif os.path.splitext(bg)[1].lower() in IMG_EXT:
            self._still = Image.open(ctx.path(bg)).convert("RGB")
        self.pan = (1 if int(self.start * 10) % 2 == 0 else -1) * float(spec.get("pan", 1.0))
        self.prepare()

    ART = ["treasures_of_the_old_king", "goblin_world", "fight_night", "siege_and_swish", "khaos",
           "goblins_gambit", "honor_and_exile", "stone_cold", "midnight_mischief", "evolution_origins",
           "10th_anniversary", "industrious_goblin", "the_heist", "back_to_drool", "rock_and_rule"]

    def pick_default_bg(self):
        """Official Clash Royale scene art by default (the user wants real-CR-looking videos)."""
        if self.default_bg != "art":
            return self.default_bg
        n = getattr(self.ctx, "_art_n", 0)          # a different picture for each scene, in order
        self.ctx._art_n = n + 1
        k = n % len(self.ART)
        name = "cr:" + self.ART[k]
        return name if bg_art_path(name) else "vault"

    @property
    def dur(self):
        return self.end - self.start

    def prepare(self):
        pass

    def bg_frame(self, tl):
        W, H = self.W, self.H
        if self.bg == "footage":
            st = self.start + self.src_offset + tl * self.speed
            fr = self.reader.frame(max(0.0, st))
            fr = vivid(fr)
            z = 1.0 + self.zoom * clamp01(tl / max(0.5, self.dur))
            if z > 1.002:
                cw, ch = W / z, H / z
                fr = fr.resize((W, H), Image.BILINEAR, box=((W - cw) / 2, (H - ch) / 2, (W + cw) / 2, (H + ch) / 2))
        elif self._still is not None:              # slow push-in + sideways drift (Ken Burns)
            im = self._still
            q = clamp01(tl / max(0.5, self.dur))
            s = max(W / im.width, H / im.height) * (1.0 + self.zoom * q)
            cw, ch = W / s, H / s
            slack = (im.width - cw) / 2
            x0 = (im.width - cw) / 2 + self.pan * slack * 0.8 * (q - 0.5)
            x0 = min(max(0.0, x0), max(0.0, im.width - cw))
            y0 = max(0.0, (im.height - ch) / 2)
            fr = im.resize((W, H), Image.BILINEAR, box=(x0, y0, min(im.width, x0 + cw), min(im.height, y0 + ch)))
            fr = vivid(fr)
        else:
            fr = self.ctx.proc_bg(self.bg).frame(self.start + tl)
        return soft_bg(fr, self.blur * self.u, self.dim)

    def draw(self, img, tl):
        pass

    def sfx(self):
        return []

    # shared pieces ------------------------------------------------------
    def header_sprite(self, text, size=86, pal="gold"):
        size = fit_size(text, int(size * self.u), self.W - 90 * self.u, pal)
        return sprite(text, size, pal)

    def draw_header(self, img, tl, spr_box, y=0.145, at=0.0):
        dt = tl - at
        if dt < 0:
            return
        p = ease_back(clamp01(dt / 0.3), 2.2)
        place_text(img, spr_box, self.W / 2, y * self.H, 0.5 + 0.5 * p, clamp01(dt / 0.08))


def _lines_spec(lines, default_pals=("gold", "white", "white")):
    out = []
    for i, ln in enumerate(lines or []):
        if isinstance(ln, str):
            ln = {"text": ln}
        d = dict(ln)
        d.setdefault("pal", default_pals[min(i, len(default_pals) - 1)])
        if i >= 2:
            d.setdefault("size", 76)
        out.append(d)
    return out


class Captioned(Scene):
    """Mixin: big centre caption lines with word pops (synced to speech)."""

    def build_lines(self, lines, y_default=0.60, pals=("gold", "white", "white")):
        specs = _lines_spec(lines, pals)
        flat = []
        for ln in specs:
            flat += split_words(ln["text"])
        times = self.ctx.word_times(flat, self.start, self.end)
        k = 0
        built = []
        for ln in specs:
            ws = split_words(ln["text"])
            at = ln.get("at")
            words = []
            for j, w in enumerate(ws):
                tm = (at[j] if isinstance(at, list) else at) if at is not None else times[k]
                words.append({"t": w, "at": float(tm)})
                k += 1
            built.append({"words": words, "pal": ln["pal"], "size": ln.get("size", 128)})
        self.title = TitleLines(built, self.W, self.u) if built else None
        self.cap_y = float(self.spec.get("y", y_default))
        self.word_events = [w["at"] for b in built for w in b["words"]]

    def draw_caption(self, img, tl):
        if self.title:
            self.title.draw(img, self.start + tl, self.cap_y * self.H)


class HypeScene(Captioned):
    """Floating reward icon + big two-line caption (the 'prize list' look)."""
    default_subs = True     # the user wants everything said subtitled

    def prepare(self):
        sp = self.spec
        self.icon_name = sp.get("icon")
        self.icon_y = float(sp.get("icon_y", 0.29))
        self.icon_w = float(sp.get("icon_size", 0.44)) * self.W
        self.icon_at = float(sp.get("icon_at", 0.0))
        self.ic = icon(self.icon_name, int(self.icon_w), self.ctx.base_dir) if self.icon_name else None
        if self.ic is not None and self.ic.width > self.ic.height * 1.35:   # wide items (Pass Royale, renders)
            k = min(1.4, (self.ic.width / self.ic.height) ** 0.5 / 1.05)
            self.ic = icon(self.icon_name, int(self.icon_w * k), self.ctx.base_dir)
        self.glow = radial(int(self.icon_w * 1.9), int(self.icon_w * 1.9), (255, 214, 90), 1.6, 170)
        self.anim = make_anim(self.icon_name, self.ic, sp) if self.ic is not None else None
        self.burst = Burst(self.W / 2, self.icon_y * self.H, self.u, seed=int(self.start * 10) % 97) \
            if (self.ic is not None and sp.get("burst", True)) else None
        self.build_lines(sp.get("lines", []), 0.60 if self.ic is not None else 0.50)
        self.header = self.header_sprite(sp["header"]) if sp.get("header") else None
        self.logo = None                     # title art from make_logo.py, popped in above the icon
        if sp.get("logo"):
            im = Image.open(self.ctx.path(sp["logo"])).convert("RGBA")
            s = min(float(sp.get("logo_size", 0.9)) * self.W / im.width, float(sp.get("logo_h", 0.34)) * self.H / im.height)
            self.logo = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
            self.logo_y = float(sp.get("logo_y", 0.27))
            self.logo_at = float(sp.get("logo_at", 0.0))
            self._logo_rgb = np.asarray(self.logo, np.float32)
            h, w = self._logo_rgb.shape[:2]
            self._logo_diag = np.arange(w, dtype=np.float32)[None, :] + np.arange(h, dtype=np.float32)[:, None] * 0.45

    def logo_frame(self, dt):
        """the logo with a light sweep across it: once after the pop, then every 3 s"""
        ph = (dt - 0.45) % 3.0 / 0.75
        if dt < 0.45 or ph > 1:
            return self.logo
        arr = self._logo_rgb.copy()
        h, w = arr.shape[:2]
        pos = -0.15 * w + ph * (1.3 * w + 0.45 * h)
        band = np.clip(1 - np.abs(self._logo_diag - pos) / (0.06 * w), 0, 1) * (arr[..., 3] / 255) * 0.6
        arr[..., :3] += (255 - arr[..., :3]) * band[..., None]
        return Image.fromarray(arr.astype(np.uint8), "RGBA")

    def draw(self, img, tl):
        if self.ic is not None:
            dt = tl - self.icon_at
            if dt >= 0:
                p = ease_back(clamp01(dt / 0.38), 1.8)
                bob = math.sin(tl * 2.3) * 12 * self.u
                rot = (1 - p) * -14 + math.sin(tl * 1.7) * 3
                cx, cy = self.W / 2, self.icon_y * self.H + bob
                place(img, self.glow, cx, cy, 0.6 + 0.4 * p, 0.75 * clamp01(dt / 0.2))
                if self.anim is not None and self.anim.has_intro:   # plays its own in-game entrance
                    place_anim(img, self.anim, dt, cx, self.icon_y * self.H, 1.0, 1.0, 0.0, self.u)
                elif self.anim is not None:          # emotes: hop, squash, wiggle, moving part
                    cy = self.icon_y * self.H
                    place_anim(img, self.anim, max(0.0, dt - 0.3), cx, cy, 0.2 + 0.8 * p, clamp01(dt / 0.06),
                               (1 - p) * -14, self.u)
                else:
                    place(img, self.ic, cx, cy, 0.2 + 0.8 * p, clamp01(dt / 0.06), rot=rot)
                if self.burst:
                    self.burst.draw(img, dt - 0.05)
        if self.logo is not None and tl >= self.logo_at:
            dt = tl - self.logo_at
            p = ease_back(clamp01(dt / 0.42), 2.0)
            bob = math.sin(tl * 1.9) * 7 * self.u
            rot = (1 - p) * 8 + math.sin(tl * 1.3) * 0.8
            place(img, self.logo_frame(dt), self.W / 2, self.logo_y * self.H + bob, 0.25 + 0.75 * p,
                  clamp01(dt / 0.08), rot=rot)
        if self.header:
            self.draw_header(img, tl, self.header)
        self.draw_caption(img, tl)

    def sfx(self):
        ev = []
        if self.logo is not None:
            ev += [(self.logo_at, "pop", 1.0), (self.logo_at + 0.45, "sparkle", 0.45)]
        if self.ic is not None:
            ev.append((self.icon_at, "chest" if "chest" in str(self.icon_name) else "coin", 1.0))
        for at in self.word_events:
            ev.append((at - self.start, "pop", 0.8))
        return ev


class ClipScene(Captioned):
    """Full-screen footage, optional header + caption lines; bottom subtitles."""
    default_subs = True

    def prepare(self):
        sp = self.spec
        self.header = self.header_sprite(sp["header"]) if sp.get("header") else None
        self.build_lines(sp.get("lines", []), 0.55)
        if sp.get("lines"):
            self.subs = sp.get("subs", False)

    def draw(self, img, tl):
        if self.header:
            self.draw_header(img, tl, self.header)
        self.draw_caption(img, tl)

    def sfx(self):
        return [(at - self.start, "pop", 0.8) for at in self.word_events]


class PanelScene(Scene):
    """Header on top + a panel (the user's image/screenshot, or a built info card); subtitles below."""
    default_blur = 22.0
    default_dim = 0.22

    def prepare(self):
        sp = self.spec
        self.header = self.header_sprite(sp["header"]) if sp.get("header") else None
        self.py = float(sp.get("panel_y", 0.43))
        maxw, maxh = 0.86 * self.W, 0.50 * self.H
        self.card = None
        if sp.get("image"):
            im = Image.open(self.ctx.path(sp["image"])).convert("RGBA")
            s = min(maxw / im.width, maxh / im.height)
            im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
            self.panel = frame_image(im, self.u)
        else:
            self.card = InfoCard(sp.get("card", {}), int(maxw), self.u, self.ctx)
            self.panel = self.card.base
        self.item_events = [] if self.card is None else [self.start + a for a in self.card.item_times()]

    def draw(self, img, tl):
        if self.header:
            self.draw_header(img, tl, self.header)
        p = ease_back(clamp01(tl / 0.35), 1.4)
        fl = math.sin(tl * 1.6) * 6 * self.u
        cx, cy = self.W / 2, self.py * self.H + fl
        sc = 0.9 + 0.1 * p
        if self.card is None:
            place(img, self.panel, cx, cy, sc, clamp01(tl / 0.1) if tl < 0.1 else 1.0)
        else:
            lay = self.card.render(tl)
            place(img, lay, cx, cy, sc, 1.0)

    def sfx(self):
        ev = [(0.0, "pop", 0.6)] if self.header else []
        return ev + [(t - self.start, "item", 0.8) for t in self.item_events]


def frame_image(im, u):
    """User image in a rounded frame: thin gold rim + dark outline + drop shadow."""
    r = int(26 * u)
    bw = int(8 * u)
    w, h = im.width + 2 * bw, im.height + 2 * bw
    out = Image.new("RGBA", (w + int(60 * u), h + int(80 * u)), (0, 0, 0, 0))
    ox, oy = int(30 * u), int(30 * u)
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 255))
    sh.putalpha(rrect_mask(w, h, r).point(lambda v: int(v * 0.6)))
    out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14 * u)), (ox, oy + int(18 * u)))
    rim = vgrad(w, h, [(255, 240, 150), (240, 170, 20), (190, 100, 0)]).convert("RGBA")
    rim.putalpha(rrect_mask(w, h, r))
    out.alpha_composite(rim, (ox, oy))
    m = rrect_mask(im.width, im.height, max(4, r - bw))
    inner = im.copy()
    inner.putalpha(Image.fromarray(__import__("numpy").minimum(
        __import__("numpy").asarray(im.getchannel("A")), __import__("numpy").asarray(m))))
    out.alpha_composite(inner, (ox + bw, oy + bw))
    return out


class InfoCard:
    """Procedural reward/info card: title, subtitle, item grid, footer box.

    spec: {"title": .., "subtitle": .., "items": [{"icon": "chest", "label": "300,000", "top": "5 سەرکەفتی",
           "at": 1.2}], "footer": {"title": .., "text": ..}, "accent": "green"}
    """

    def __init__(self, spec, width, u, ctx):
        self.u, self.ctx = u, ctx
        self.spec = spec
        W = width
        pad = int(34 * u)
        items = spec.get("items", [])
        ncol = min(4, max(1, len(items))) if items else 0
        nrow = (len(items) + ncol - 1) // ncol if items else 0
        colw = (W - 2 * pad) / max(1, ncol)
        texts = [spec.get("title", ""), spec.get("subtitle", "")] + [str(i.get("label", "")) + str(i.get("top", ""))
                                                                      for i in items]
        rtl = spec.get("rtl", any(is_rtl(x) for x in texts) or ctx.meta.get("lang", "ku") in ("ku", "ckb", "ar", "fa"))
        ics = int(min(colw * 0.80, 240 * u)) if items else 0       # row height for icons
        y = pad
        parts = []
        if spec.get("title"):
            sz = fit_size(spec["title"], int(66 * u), W - 2 * pad)
            parts.append(("title", y, sprite(spec["title"], sz, spec.get("title_pal", "gold"))))
            y += int(sz * 1.25)
        if spec.get("subtitle"):
            s = plain(spec["subtitle"], int(34 * u), (230, 236, 255))
            parts.append(("sub", y, s))
            y += s.height + int(16 * u)
        self.grid_y = y + int(8 * u)
        self.cells = []
        rowh = 0
        for i, it in enumerate(items):
            r, c = divmod(i, ncol)
            n_in_row = min(ncol, len(items) - r * ncol)
            cc = (n_in_row - 1 - c) if rtl else c
            x0 = pad + (W - 2 * pad - n_in_row * colw) / 2 + cc * colw
            top = plain(it["top"], int(28 * u), (255, 255, 255), stroke=int(2 * u)) if it.get("top") else None
            lab = sprite(it["label"], int(42 * u), it.get("pal", "gold")) if it.get("label") else None
            cellh = (top.height + int(6 * u) if top else 0) + ics + (int(58 * u) if lab else 0)
            rowh = max(rowh, cellh)
            # fit the icon in (column width x row height): wide items (tower pairs, tickets) get wider
            ic = icon(it.get("icon", "chest"), int(min(colw * 0.92, 300 * u)), ctx.base_dir)
            if ic.height > ics:
                k = ics / ic.height
                ic = ic.resize((max(1, int(ic.width * k)), ics), Image.LANCZOS)
            self.cells.append(dict(r=r, cx=x0 + colw / 2, top=top, lab=lab, box=ics, ic=ic, at=it.get("at"),
                                   anim=make_anim(it.get("icon", "chest"), ic, it, 0.6)))
        self.rowh = rowh + int(18 * u)
        y = self.grid_y + self.rowh * nrow
        fh = 0
        foot = spec.get("footer")
        if foot:
            ft = plain(foot["title"], int(34 * u), C["gold"], stroke=int(2 * u)) if foot.get("title") else None
            lines = wrap_plain(foot.get("text", ""), int(30 * u), W - 2 * pad - int(40 * u))
            fh = int(22 * u) + (ft.height + int(8 * u) if ft else 0) + sum(l.height + int(6 * u) for l in lines) + int(18 * u)
            parts.append(("footer", y + int(10 * u), (ft, lines, fh)))
            y += fh + int(20 * u)
        H = y + pad
        self.W, self.H = W, H
        base = Image.new("RGBA", (W + int(60 * u), H + int(80 * u)), (0, 0, 0, 0))
        ox, oy = int(30 * u), int(30 * u)
        self.ox, self.oy = ox, oy
        r = int(30 * u)
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        sh.putalpha(rrect_mask(W, H, r).point(lambda v: int(v * 0.65)))
        base.alpha_composite(sh.filter(ImageFilter.GaussianBlur(16 * u)), (ox, oy + int(20 * u)))
        rim = vgrad(W, H, [(255, 240, 150), (240, 170, 20), (190, 100, 0)]).convert("RGBA")
        rim.putalpha(rrect_mask(W, H, r))
        base.alpha_composite(rim, (ox, oy))
        bw = int(7 * u)
        body = vgrad(W - 2 * bw, H - 2 * bw, [(46, 40, 100), (28, 24, 66), (16, 14, 40)]).convert("RGBA")
        body.putalpha(rrect_mask(W - 2 * bw, H - 2 * bw, r - bw))
        base.alpha_composite(body, (ox + bw, oy + bw))
        gl = radial(W, int(H * 0.5), (255, 255, 255), 2.0, 40)
        base.alpha_composite(gl, (ox, oy))
        accent = {"green": C["green"], "gold": C["gold"], "blue": (90, 170, 255), "red": C["red"]}.get(
            spec.get("accent", "green"), C["green"])
        for kind, yy, obj in parts:
            if kind == "title":
                spr, box = obj
                comp(base, spr, ox + W / 2 - (box[0] + box[2]) / 2, oy + yy - box[1] + int(4 * u))
            elif kind == "sub":
                comp(base, obj, ox + (W - obj.width) / 2, oy + yy)
            elif kind == "footer":
                ft, lines, fh = obj
                bx0, bx1 = pad, W - pad
                box = Image.new("RGBA", (bx1 - bx0, fh), (0, 0, 0, 0))
                d = ImageDraw.Draw(box)
                d.rounded_rectangle((0, 0, box.width - 1, fh - 1), int(18 * u), fill=(12, 12, 30, 230),
                                    outline=accent + (255,), width=max(2, int(4 * u)))
                yy2 = int(14 * u)
                if ft:
                    box.alpha_composite(ft, ((box.width - ft.width) // 2, yy2))
                    yy2 += ft.height + int(8 * u)
                for l in lines:
                    box.alpha_composite(l, ((box.width - l.width) // 2, yy2))
                    yy2 += l.height + int(6 * u)
                base.alpha_composite(box, (ox + bx0, oy + yy))
        self.base = base

    def item_times(self):
        out = []
        for i, c in enumerate(self.cells):
            out.append(float(c["at"]) if c["at"] is not None else 0.25 + 0.14 * i)
        return out

    def render(self, tl):
        lay = self.base.copy()
        u = self.u
        for c, at in zip(self.cells, self.item_times()):
            dt = tl - at
            if dt < 0:
                continue
            p = ease_back(clamp01(dt / 0.3), 2.0)
            y = self.oy + self.grid_y + c["r"] * self.rowh
            x = self.ox + c["cx"]
            a = clamp01(dt / 0.08)
            if c["top"] is not None:
                place(lay, c["top"], x, y + c["top"].height / 2, 1.0, a)
                y += c["top"].height + int(6 * u)
            # icons centred in a common square box, so labels line up across the row
            if c["anim"] is not None:
                place_anim(lay, c["anim"], max(0.0, dt - 0.3), x, y + c["box"] / 2, 0.3 + 0.7 * p, a, 0.0, u)
            else:
                place(lay, c["ic"], x, y + c["box"] / 2, 0.3 + 0.7 * p, a)
            y += c["box"]
            if c["lab"] is not None:
                place_text(lay, c["lab"], x, y + int(26 * u), 0.5 + 0.5 * p, a)
        return lay


def wrap_plain(text, size, max_w, color=(255, 255, 255)):
    if not text:
        return []
    words = text.split()
    lines, cur = [], []
    for w in words:
        trial = " ".join(cur + [w])
        if cur and plain(trial, size, color).width > max_w:
            lines.append(" ".join(cur))
            cur = [w]
        else:
            cur.append(w)
    if cur:
        lines.append(" ".join(cur))
    return [plain(l, size, color) for l in lines[:4]]


class CountScene(Captioned):
    """Big gold number counting up + caption below (e.g. 4,000,000 زێڕ)."""
    default_subs = True     # the user wants everything said subtitled

    def prepare(self):
        sp = self.spec
        self.value = float(sp["value"])
        self.vfrom = float(sp.get("from", 0))
        self.cdur = float(sp.get("count", 1.2))
        self.suffix = sp.get("suffix", "")
        self.prefix = sp.get("prefix", "")
        self.dec = int(sp.get("decimals", 0))
        self.size = int(sp.get("size", 170) * self.u)
        self.icon_name = sp.get("icon", "coins")
        self.ic = icon(self.icon_name, int(0.42 * self.W), self.ctx.base_dir) if self.icon_name else None
        self.glow = radial(int(0.8 * self.W), int(0.8 * self.W), (255, 214, 90), 1.6, 160)
        self.build_lines(sp.get("lines", []), 0.66, ("white", "gold", "white"))
        self.burst = Burst(self.W / 2, 0.47 * self.H, self.u, n=20, seed=11)
        final = self.fmt(self.value)
        self.size = fit_size(final, self.size, self.W - 100 * self.u)

    def fmt(self, v):
        s = f"{v:,.{self.dec}f}"
        return f"{self.prefix}{s}{self.suffix}"

    def draw(self, img, tl):
        if self.ic is not None:
            p = ease_back(clamp01(tl / 0.35), 1.8)
            cy = 0.27 * self.H + math.sin(tl * 2.2) * 10 * self.u
            place(img, self.glow, self.W / 2, cy, 1.0, 0.7 * clamp01(tl / 0.2))
            place(img, self.ic, self.W / 2, cy, 0.2 + 0.8 * p, clamp01(tl / 0.06))
        x = ease_out(clamp01(tl / self.cdur))
        v = self.vfrom + (self.value - self.vfrom) * x
        if self.dec == 0:
            v = round(v)
        sb = sprite(self.fmt(v), self.size, "gold")
        punch = 1.0 + 0.12 * max(0.0, 1 - abs(tl - self.cdur) / 0.12) if tl >= self.cdur - 0.12 else 1.0
        place_text(img, sb, self.W / 2, 0.49 * self.H, punch, clamp01(tl / 0.08))
        self.burst.draw(img, tl - self.cdur)
        self.draw_caption(img, tl)

    def sfx(self):
        ev = [(k * 0.1, "tick", 0.5) for k in range(int(self.cdur / 0.1))]
        ev.append((self.cdur, "coin", 1.0))
        ev += [(at - self.start, "pop", 0.8) for at in self.word_events]
        return ev


class OutroScene(Scene):
    """Avatar ring + account name + @handle pill + call-to-action header."""
    default_bg = "cr:royales_9th_birthday"     # all characters + Clash Royale logo, dimmed
    default_subs = False
    default_blur = 5.0
    default_dim = 0.45

    def prepare(self):
        sp, m = self.spec, self.ctx.meta
        if self.bg == "footage" and not sp.get("bg"):
            self.bg = self.default_bg if bg_art_path(self.default_bg) else "rays"
            if bg_art_path(self.bg):
                self._still = Image.open(bg_art_path(self.bg)).convert("RGB")
        lang = m.get("lang", "ku")
        cta = sp.get("header", m.get("cta") or {"ku": "فۆلۆو بکە!", "ckb": "فۆڵۆو بکە!", "ar": "تابعنا!"}.get(
            lang, "FOLLOW!"))
        self.header = self.header_sprite(cta, 96)
        name = sp.get("account", m.get("account", ""))
        self.name = sprite(name, fit_size(name, int(110 * self.u), self.W - 120 * self.u, "white"), "white") \
            if name else None
        handle = sp.get("handle", m.get("handle"))
        self.handle = None
        if handle:
            h = handle if handle.startswith("@") else "@" + handle
            self.handle = plain(h, int(54 * self.u), (255, 255, 255), stroke=int(2 * self.u))
        # the user's own pages: [{"platform": "instagram", "handle": "name"}, ...]
        from .social import NAMES, badge
        socials = sp.get("socials", m.get("socials")) or []
        self.socials = []
        bs = int(150 * self.u)
        for so in socials:
            self.socials.append(dict(badge=badge(so["platform"], bs),
                                     label=plain(NAMES.get(so["platform"].lower(), so["platform"]), int(34 * self.u),
                                                 (255, 255, 255), stroke=int(3 * self.u)),
                                     handle=so.get("handle")))
        handles = {so["handle"] for so in self.socials if so.get("handle")}
        if self.socials and not handle and len(handles) == 1:
            h = handles.pop()
            self.handle = plain("@" + h.lstrip("@"), int(54 * self.u), (255, 255, 255), stroke=int(2 * self.u))
        self.y_av, self.y_name, self.y_handle = (0.31, 0.50, 0.775) if self.socials else (0.36, 0.58, 0.665)
        self.avatar = self.make_avatar(sp.get("logo", m.get("logo")), name)
        self.burst = Burst(self.W / 2, self.y_av * self.H, self.u, n=22, seed=5, power=1.2)
        self.tag = plain(sp["tagline"], int(40 * self.u), (255, 240, 200), stroke=int(2 * self.u)) \
            if sp.get("tagline", m.get("tagline")) and (sp.get("tagline") or m.get("tagline")) else None
        if self.tag is None and m.get("tagline"):
            self.tag = plain(m["tagline"], int(40 * self.u), (255, 240, 200), stroke=int(2 * self.u))

    def make_avatar(self, logo, name):
        import numpy as np
        D = int(0.40 * self.W)
        out = Image.new("RGBA", (D + 40, D + 40), (0, 0, 0, 0))
        c = (D + 40) / 2
        ring = vgrad(D, D, [(255, 244, 160), (246, 170, 10), (190, 100, 0)]).convert("RGBA")
        mk = Image.new("L", (D * 2, D * 2), 0)
        ImageDraw.Draw(mk).ellipse((0, 0, D * 2 - 1, D * 2 - 1), fill=255)
        ring.putalpha(mk.resize((D, D), Image.LANCZOS))
        dk = Image.new("RGBA", (D + 16, D + 16), C["ink"] + (255,))
        mk2 = Image.new("L", ((D + 16) * 2, (D + 16) * 2), 0)
        ImageDraw.Draw(mk2).ellipse((0, 0, (D + 16) * 2 - 1, (D + 16) * 2 - 1), fill=255)
        dk.putalpha(mk2.resize((D + 16, D + 16), Image.LANCZOS))
        out.alpha_composite(dk, (int(c - (D + 16) / 2), int(c - (D + 16) / 2)))
        out.alpha_composite(ring, (int(c - D / 2), int(c - D / 2)))
        d2 = int(D * 0.86)
        if logo and os.path.exists(self.ctx.path(logo)):
            im = Image.open(self.ctx.path(logo)).convert("RGBA")
            s = max(d2 / im.width, d2 / im.height)
            im = im.resize((int(im.width * s) + 1, int(im.height * s) + 1), Image.LANCZOS)
            im = im.crop(((im.width - d2) // 2, (im.height - d2) // 2, (im.width - d2) // 2 + d2,
                          (im.height - d2) // 2 + d2))
        else:
            im = vgrad(d2, d2, [(70, 60, 150), (40, 30, 100), (20, 16, 60)]).convert("RGBA")
            ic = icon(self.spec.get("avatar_icon", "draw:crown"), int(d2 * 0.72))
            im.alpha_composite(ic, ((d2 - ic.width) // 2, (d2 - ic.height) // 2 - int(d2 * 0.04)))
        mk3 = Image.new("L", (d2 * 2, d2 * 2), 0)
        ImageDraw.Draw(mk3).ellipse((0, 0, d2 * 2 - 1, d2 * 2 - 1), fill=255)
        im.putalpha(Image.fromarray(np.minimum(np.asarray(im.getchannel("A")),
                                               np.asarray(mk3.resize((d2, d2), Image.LANCZOS)))))
        out.alpha_composite(im, (int(c - d2 / 2), int(c - d2 / 2)))
        return out

    def draw(self, img, tl):
        u = self.u
        self.draw_header(img, tl, self.header, 0.14, 0.0)
        p = ease_back(clamp01((tl - 0.1) / 0.45), 1.6)
        if tl > 0.1:
            place(img, self.avatar, self.W / 2, self.y_av * self.H + math.sin(tl * 2) * 8 * u,
                  (0.3 + 0.7 * p) * (0.86 if self.socials else 1.0), clamp01((tl - 0.1) / 0.08))
        self.burst.draw(img, tl - 0.15)
        if self.name is not None and tl > 0.45:
            q = ease_back(clamp01((tl - 0.45) / 0.3), 2.0)
            place_text(img, self.name, self.W / 2, self.y_name * self.H, 0.5 + 0.5 * q, clamp01((tl - 0.45) / 0.08))
        n = len(self.socials)
        if n:
            gap = 70 * u
            bw = self.socials[0]["badge"].width
            x0 = self.W / 2 - (n * bw + (n - 1) * gap) / 2 + bw / 2
            for i, so in enumerate(self.socials):
                at = 0.85 + 0.18 * i
                if tl < at:
                    continue
                q = ease_back(clamp01((tl - at) / 0.32), 2.2)
                x = x0 + i * (bw + gap)
                y = 0.632 * self.H + math.sin(tl * 2.4 + i) * 6 * u
                place(img, so["badge"], x, y, 0.3 + 0.7 * q, clamp01((tl - at) / 0.08))
                place(img, so["label"], x, y + bw * 0.58, 1.0, clamp01((tl - at - 0.1) / 0.2))
        hat = 0.75 if not n else 0.85 + 0.18 * n + 0.1
        if self.handle is not None and tl > hat:
            q = ease_back(clamp01((tl - hat) / 0.3), 2.0)
            hw, hh = int(self.handle.width + 70 * u), int(self.handle.height + 40 * u)
            pill = Image.new("RGBA", (hw, hh), C["pill"] + (0,))
            pill.putalpha(rrect_mask(hw, hh, hh // 2).point(lambda v: int(v * 0.85)))
            ImageDraw.Draw(pill).rounded_rectangle((1, 1, hw - 2, hh - 2), hh // 2, outline=C["gold"] + (255,),
                                                   width=max(2, int(4 * u)))
            pill.alpha_composite(self.handle, ((hw - self.handle.width) // 2, (hh - self.handle.height) // 2))
            place(img, pill, self.W / 2, self.y_handle * self.H, 0.6 + 0.4 * q, clamp01((tl - hat) / 0.08))
        if self.tag is not None and tl > 1.0:
            place(img, self.tag, self.W / 2, 0.74 * self.H, 1.0, clamp01((tl - 1.0) / 0.3))

    def sfx(self):
        ev = [(0.0, "pop", 0.8), (0.12, "coin", 1.0), (0.45, "pop", 0.8), (0.3, "sparkle", 1.0)]
        n = len(self.socials)
        ev += [(0.85 + 0.18 * i, "pop", 0.7) for i in range(n)]
        ev.append((0.75 if not n else 0.95 + 0.18 * n, "pop", 0.6))
        return ev


TAG_COL = {"green": ((86, 196, 72), (30, 120, 36)), "red": ((236, 70, 70), (160, 24, 36)),
           "blue": ((80, 150, 240), (30, 70, 170)), "gold": ((255, 204, 60), (200, 120, 0)),
           "purple": ((160, 90, 235), (84, 34, 150))}


def tag_sprite(text, pal, h, u):
    """small coloured banner (e.g. Nice / Naughty) with white text"""
    top, bot = TAG_COL.get(pal, TAG_COL["green"])
    t = plain(text, int(h * 0.62), (255, 255, 255), stroke=max(2, int(h * 0.06)))
    w = int(t.width + h * 0.9)
    o = max(2, int(h * 0.07))
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, w - 1, h - 1), int(h * 0.18), fill=C["ink"] + (255,))
    g = vgrad(w - 2 * o, h - 2 * o, [top, bot]).convert("RGBA")
    g.putalpha(rrect_mask(w - 2 * o, h - 2 * o, int(h * 0.14)))
    im.alpha_composite(g, (o, o))
    im.alpha_composite(t, ((w - t.width) // 2, (h - t.height) // 2 - int(h * 0.03)))
    return im


def cross_sprite(size, col=(232, 48, 56)):
    """big red X (nothing / no tokens)"""
    S = 3
    D = int(size * S)
    im = Image.new("RGBA", (D, D), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    m = D * 0.16
    for wdt, c in ((int(D * 0.30), C["ink"] + (255,)), (int(D * 0.19), col + (255,))):
        d.line([(m, m), (D - m, D - m)], fill=c, width=wdt)
        d.line([(D - m, m), (m, D - m)], fill=c, width=wdt)
        for x, y in ((m, m), (D - m, D - m), (D - m, m), (m, D - m)):
            d.ellipse((x - wdt / 2, y - wdt / 2, x + wdt / 2, y + wdt / 2), fill=c)
    return im.resize((int(size), int(size)), Image.LANCZOS)


class BoardScene(Scene):
    """Simple board: gold title on top, a row (or rows) of items that pop in one by one, each an
    icon, a big number/word or a red X, with an optional coloured tag above and a label under it."""
    default_blur = 0.0
    default_dim = 0.0
    default_subs = True

    def prepare(self):
        sp = self.spec
        self.header = self.header_sprite(sp["header"], int(sp.get("header_size", 92))) if sp.get("header") else None
        self.header2 = sprite(sp["header2"], int(sp.get("header2_size", 60) * self.u), sp.get("header2_pal", "white")) \
            if sp.get("header2") else None
        self.hy = float(sp.get("header_y", 0.155))
        self.y = float(sp.get("y", 0.46))
        rtl = sp.get("rtl", True)
        self.items = []
        rows = {}
        for i, it in enumerate(sp.get("items", [])):
            rows.setdefault(int(it.get("row", 0)), []).append((i, it))
        gap = float(sp.get("gap", 0.04)) * self.W
        row_h = []
        built = []
        for r in sorted(rows):
            row = []
            for i, it in rows[r]:
                sz = float(it.get("size", 0.30)) * self.W
                if it.get("text") is not None:
                    spr, box = sprite(str(it["text"]), int(sz * 0.62), it.get("pal", "gold"))
                    im = spr.crop((box[0] - int(sz * 0.08), box[1] - int(sz * 0.08),
                                   box[2] + int(sz * 0.10), box[3] + int(sz * 0.12)))
                elif it.get("draw") == "x":
                    im = cross_sprite(sz * 0.8)
                elif it.get("image"):
                    im = Image.open(self.ctx.path(it["image"])).convert("RGBA")
                    k = sz / im.width
                    im = frame_image(im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS), self.u)
                else:
                    im = icon(it["icon"], int(sz), self.ctx.base_dir)
                tag = tag_sprite(it["tag"]["text"], it["tag"].get("pal", "green"), int(62 * self.u), self.u) \
                    if it.get("tag") else None
                lab = None
                if it.get("label"):
                    lab = sprite(it["label"], int(it.get("label_size", 50) * self.u), it.get("label_pal", "white"))
                at = float(it.get("at", 0.12 + 0.22 * i))
                row.append(dict(im=im, tag=tag, lab=lab, at=at))
            w = sum(max(c["im"].width, c["tag"].width if c["tag"] else 0) for c in row) + gap * (len(row) - 1)
            k = min(1.0, 0.94 * self.W / max(1, w))
            if k < 1:
                for c in row:
                    c["im"] = c["im"].resize((int(c["im"].width * k), int(c["im"].height * k)), Image.LANCZOS)
            h = max(c["im"].height for c in row) + (int(70 * self.u) if any(c["tag"] for c in row) else 0) \
                + (int(70 * self.u) if any(c["lab"] for c in row) else 0)
            row_h.append(h)
            built.append((row, w * k, k))
        total = sum(row_h) + gap * (len(row_h) - 1)
        y = self.y * self.H - total / 2
        for (row, w, k), h in zip(built, row_h):
            x = self.W / 2 + w / 2 if rtl else self.W / 2 - w / 2
            has_tag = any(c["tag"] for c in row)
            ih = max(c["im"].height for c in row)
            cy = y + (int(70 * self.u) if has_tag else 0) + ih / 2
            for c in row:
                cw = max(c["im"].width, c["tag"].width if c["tag"] else 0)
                cx = x - cw / 2 if rtl else x + cw / 2
                c.update(cx=cx, cy=cy, ih=ih)
                self.items.append(c)
                x = x - cw - gap * k if rtl else x + cw + gap * k
            y += h + gap

    def draw(self, img, tl):
        if self.header:
            self.draw_header(img, tl, self.header, y=self.hy)
        if self.header2:
            self.draw_header(img, tl, self.header2, y=self.hy + 0.058, at=0.12)
        for c in self.items:
            dt = tl - c["at"]
            if dt < 0:
                continue
            p = ease_back(clamp01(dt / 0.32), 2.0)
            a = clamp01(dt / 0.06)
            bob = math.sin((tl + c["cx"] * 0.01) * 2.2) * 6 * self.u
            place(img, c["im"], c["cx"], c["cy"] + bob, 0.3 + 0.7 * p, a)
            if c["tag"] is not None:
                place(img, c["tag"], c["cx"], c["cy"] - c["ih"] / 2 - 40 * self.u + bob, 0.5 + 0.5 * p, a)
            if c["lab"] is not None:
                place_text(img, c["lab"], c["cx"], c["cy"] + c["ih"] / 2 + 42 * self.u + bob, 0.5 + 0.5 * p, a)

    def sfx(self):
        ev = [(0.0, "pop", 0.6)] if self.header else []
        return ev + [(c["at"], "pop", 0.85) for c in self.items]


TYPES = {"hype": HypeScene, "prize": HypeScene, "clip": ClipScene, "footage": ClipScene,
         "panel": PanelScene, "card": PanelScene, "count": CountScene, "number": CountScene,
         "board": BoardScene, "outro": OutroScene}


def make_scene(spec, ctx):
    t = spec.get("type", "hype")
    if t not in TYPES:
        raise SystemExit(f"unknown scene type '{t}'. Types: {', '.join(TYPES)}")
    return TYPES[t](spec, ctx)
