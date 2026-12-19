""""Archive" house style (کاغەزا کەڤن), the channel default since 2026-12.

An aged lapis-blue paper board (gold flecks, gold girih watermark, dark edges) on which
vintage cut-outs drop in and get pinned, labelled with hanging cartouche tags, marked
with red-ink brush strokes (cross-outs, circles, arrows) and sealed with red wax.
Subtitles are plain (no plate): cream Kufi with a dark shadow, keywords gold.

Enabled with meta "style": "archive" (the default in house plans). Scene types that
change look: icon, pair, name/person, quote/hadith. Other types keep their own look and
can use bg "archive" too. Without "style": "archive" nothing here changes a render.
"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

from . import bgs, house, orn, style
from . import scenes as S

place, prog, comp = S.place, S.prog, S.comp
ease_out, ease_back, ease_io = S.ease_out, S.ease_back, S.ease_io
SS = orn.SS
INK = (46, 30, 18)
RED = (150, 32, 26)
CREAM = (250, 240, 216)
BRASS = (176, 132, 58)


# ---------------------------------------------------------------- background
def archive_bg(w, h, u=1.0, seed=3):
    rng = np.random.default_rng(seed)
    d = bgs._radial(w, h, w / 2, h * 0.42, w * 0.70, h * 0.55)
    t = np.clip(d, 0, 1.4)[..., None] / 1.4
    inner = np.array([50, 78, 132], np.float32)     # aged lapis paper
    outer = np.array([8, 16, 40], np.float32)
    base = inner * (1 - t ** 1.4) + outer * t ** 1.4
    for cell, amp in ((420, 22), (160, 12), (60, 6)):
        base *= (1 - amp / 255 * bgs._smooth(h, w, max(8, int(cell * u)), rng))[..., None]
    base += rng.normal(0, 3.0, (h, w, 1)).astype(np.float32)
    img = Image.fromarray(base.clip(0, 255).astype(np.uint8), "RGB").convert("RGBA")
    dr = ImageDraw.Draw(img)
    for _ in range(int(500 * w / 1080)):
        x, y = rng.random() * w, rng.random() * h
        a, L = rng.random() * math.pi, (6 + rng.random() * 18) * u
        dr.line([(x, y), (x + L * math.cos(a), y + L * math.sin(a))], fill=(150, 170, 210, 11), width=1)
    for _ in range(int(140 * w / 1080)):
        x, y, r = rng.random() * w, rng.random() * h, (0.6 + rng.random() * 1.6) * u
        dr.ellipse([x - r, y - r, x + r, y + r], fill=(226, 184, 96, 150))
    img.alpha_composite(orn.tile_overlay(w, h, orn.girih_tile(int(170 * u), 1.3 * u, (202, 162, 76)), 0.07))
    yy = np.linspace(0, 1, h)[:, None]
    shade = np.clip((yy - 0.62) / 0.38, 0, 1) ** 1.3 * 120
    band = Image.new("RGBA", (w, h), (4, 8, 20, 0))
    band.putalpha(Image.fromarray(np.repeat(shade, w, 1).astype(np.uint8)))
    img.alpha_composite(band)
    g = orn.glow(int(700 * u), (255, 226, 170), 0.18)
    img.alpha_composite(g, (int(-260 * u), int(-320 * u)))
    fr = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    df = ImageDraw.Draw(fr)
    for m, a_ in ((34, 150), (42, 90)):
        mm = m * u
        df.rectangle([mm, mm, w - mm, h - mm], outline=(202, 162, 76, a_), width=max(1, int((2 if m == 34 else 1) * u)))
    star = orn.star_sprite(13 * u, u, (214, 172, 86))
    for (x, y) in ((34 * u, 34 * u), (w - 34 * u, 34 * u), (34 * u, h - 34 * u), (w - 34 * u, h - 34 * u)):
        fr.alpha_composite(star, (int(x - star.width / 2), int(y - star.height / 2)))
    img.alpha_composite(fr)
    return img.convert("RGB")


bgs.BG_FUNCS["archive"] = archive_bg
style.BG_THEME["archive"] = "dark"   # blue board: gold/ivory text, motes; subtitles plain (see below)


# ---------------------------------------------------------------- collage helpers
def vintage(sprite, sat=0.75, tint=(1.0, 0.94, 0.82), seed=1):
    rgb = ImageEnhance.Color(sprite.convert("RGB")).enhance(sat)
    a = np.asarray(rgb).astype(np.float32) * np.array(tint, np.float32)
    a += np.random.default_rng(seed).normal(0, 4, a.shape[:2])[..., None]
    out = Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGB").convert("RGBA")
    out.putalpha(sprite.getchannel("A"))
    return out


def deckled_card(w, h, seed=0, color=(244, 232, 204), u=1.0):
    w, h = int(w), int(h)
    rng = np.random.default_rng(seed)
    m = Image.new("L", (w, h), 0)
    pts, e = [], 4 * u
    for side in range(4):
        for i in range(40):
            f, j = i / 40, rng.normal(0, 2.2 * u)
            pts.append([(f * w, e + j), (w - e + j, f * h), (w - f * w, h - e + j), (e + j, h - f * h)][side])
    ImageDraw.Draw(m).polygon(pts, fill=255)
    tex = np.zeros((h, w, 4), np.float32)
    tex[..., :3] = color
    tex[..., :3] *= (1 - 0.06 * bgs._smooth(h, w, max(8, int(80 * u)), rng))[..., None]
    tex[..., 3] = 255
    card = Image.fromarray(tex.clip(0, 255).astype(np.uint8), "RGBA")
    card.putalpha(m)
    return card


def pin_sprite(u):
    s = int(30 * u)
    img = Image.new("RGBA", (s * SS, s * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c, r = s * SS / 2, 11 * u * SS
    d.ellipse([c - r, c - r, c + r, c + r], fill=BRASS + (255,), outline=(96, 66, 24, 255), width=max(1, int(2 * u * SS)))
    d.ellipse([c - r * 0.5, c - r * 0.65, c + r * 0.1, c - r * 0.1], fill=(244, 214, 140, 255))
    return orn.premul_resize(img, (s, s))


def wax_seal(r, text=None, seed=0, u=1.0):
    n = int(2 * r + 20 * u)
    rng = np.random.default_rng(seed)
    img = Image.new("RGBA", (n * 4, n * 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = n * 2
    pts = []
    for i in range(48):
        a = 2 * math.pi * i / 48
        rr = r * 4 * (1 + 0.07 * math.sin(a * 5 + rng.random()) + rng.normal(0, 0.02))
        pts.append((c + rr * math.cos(a), c + rr * math.sin(a)))
    d.polygon(pts, fill=(140, 28, 24, 255))
    d.ellipse([c - r * 3.0, c - r * 3.0, c + r * 3.0, c + r * 3.0], fill=(118, 20, 18, 255))
    d.polygon(orn.star_pts(c, c, r * 2.5, r * 1.9, 8, rot=math.pi / 8), outline=(190, 70, 56, 255), width=8)
    img = orn.premul_resize(img, (n, n))
    place(img, orn.glow(int(r * 0.9), (255, 160, 140), 0.25), n * 0.38, n * 0.36)
    if text:
        tb = S.TextBlock([text], "label_bold", r * 0.5, (238, 200, 170))
        place(img, tb.img, n / 2, n / 2)
    return img


def hanging_tag(text, size, u, fill=(116, 32, 26)):
    tb = S.TextBlock([text], "label_bold", size, CREAM, shadow=(3 * u, 0, 2 * u, (0, 0, 0), 0.5))
    car = orn.cartouche(tb.w + 90 * u, size * 1.9, fill, u=u)
    place(car, tb.img, car.width / 2, car.height / 2 + 2 * u)
    return car


def rot_sprite(sp, deg):
    return sp.rotate(deg, resample=Image.BICUBIC, expand=True) if abs(deg) > 0.05 else sp


def brush_partial(img, p0, p1, width, p, seed=0, color=RED, passes=5):
    """Red-ink brush stroke from p0 towards p1, drawn up to fraction p."""
    if p <= 0:
        return
    rng = np.random.default_rng(seed)
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    q = (p0[0] + (p1[0] - p0[0]) * p, p0[1] + (p1[1] - p0[1]) * p)
    for k in range(passes):
        j = [rng.normal(0, width * 0.12) for _ in range(4)]
        d.line([(p0[0] + j[0], p0[1] + j[1]), (q[0] + j[2], q[1] + j[3])], fill=color + (int(140 + 20 * k),),
               width=max(1, int(width * (0.55 + 0.1 * k))))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(0.8)))


def red_x(img, cx, cy, r, p, u, seed=0):
    brush_partial(img, (cx - r, cy - r), (cx + r, cy + r), 26 * u, min(1, p * 2), seed)
    brush_partial(img, (cx + r, cy - r * 0.9), (cx - r * 0.95, cy + r), 26 * u, max(0, p * 2 - 1), seed + 1)


def red_ellipse(img, cx, cy, rx, ry, p, u, seed=0):
    if p <= 0:
        return
    rng = np.random.default_rng(seed)
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    n = max(2, int(80 * p))
    for k in range(3):
        pts = []
        for i in range(n):
            a = -0.4 + 2 * math.pi * 1.08 * (i / 79)
            rr = 1 + rng.normal(0, 0.012)
            pts.append((cx + rx * rr * math.cos(a), cy + ry * rr * math.sin(a)))
        d.line(pts, fill=RED + (170,), width=max(1, int((9 - k * 2) * u)))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(0.6)))


def drop_in(img, sprite, cx, cy, p, u, rot=0.0, shadow_op=0.55):
    """A cut-out settling onto the board: scales from 1.08, shadow lengthens as it lands."""
    if p <= 0:
        return
    e = ease_out(p)
    s = 1.08 - 0.08 * e
    sh = S.shadow_sprite(sprite, 18 * u, shadow_op)
    place(img, sh, cx + (4 + 6 * e) * u, cy + (6 + 10 * e) * u, s, e, rot)
    place(img, sprite, cx, cy, s, e, rot)


class _Card:
    """A vintage icon on a deckled paper card with a label tag; shared by icon and pair."""

    def __init__(self, scene, icon, label, size, rot, seed, label2=None):
        u = scene.u
        self.u, self.size, self.rot, self.seed = u, size, rot, seed
        ic = vintage(house.ICONS[icon](size, u), seed=seed)
        self.base = deckled_card(size * 1.14, size * 1.14, seed, u=u)
        self.card = self.compose(ic)
        tsize = 62 * u if size > 400 * u else 52 * u
        self.tag = hanging_tag(label, tsize, u) if label else None
        self.tag2 = hanging_tag(label2, tsize, u) if label2 else None
        self.pin = pin_sprite(u)

    def compose(self, icon_sprite):
        card = self.base.copy()
        card.alpha_composite(icon_sprite, (int(self.size * 0.07), int(self.size * 0.07)))
        return card

    def _draw_tag(self, img, tag, cx, cy, half, pt, tag_side, alpha=1.0):
        u = self.u
        ax, ay = cx + tag_side * self.card.width * 0.30, cy + half - 34 * u
        swing = 9 * math.exp(-4 * pt) * math.cos(9 * pt) + 4 * tag_side
        tx, ty = ax + tag_side * 30 * u, ay + 118 * u
        m = 40 * u + tag.width / 2                  # owner: the label never leaves the frame
        tx = min(max(tx, m), img.width - m)
        d = ImageDraw.Draw(img)
        d.line([(ax, ay), (tx, ty - tag.height / 2)], fill=(214, 182, 120, int(230 * ease_out(min(1, pt * 3)))),
               width=max(1, int(3 * u)))
        place(img, self.pin, ax, ay, 1, ease_out(min(1, pt * 3)))
        tg = rot_sprite(tag, swing)
        a = ease_out(min(1, pt * 2)) * alpha
        place(img, S.shadow_sprite(tg, 8 * u, 0.45), tx + 5 * u, ty + 8 * u, 1, a)
        place(img, tg, tx, ty, 1, a)

    def draw(self, img, cx, cy, t0, t, strike=None, circle=None, tag_side=-1, tag_at=None, tag2_at=None):
        u = self.u
        p = prog(t, t0, t0 + 0.45)
        if p <= 0:
            return
        drop_in(img, self.card, cx, cy, p, u, self.rot)
        half = self.card.height / 2
        place(img, self.pin, cx, cy - half + 26 * u, 1, ease_out(prog(t, t0 + 0.35, t0 + 0.5)))
        if strike is not None:
            red_x(img, cx, cy, self.size * 0.36, ease_io(prog(t, strike, strike + 0.4)), u, seed=7)
        if circle is not None:
            red_ellipse(img, cx, cy, self.size * 0.66, self.size * 0.62, ease_io(prog(t, circle, circle + 0.6)), u, seed=3)
        ta = t0 + 0.5 if tag_at is None else tag_at
        swap = self.tag2 is not None and tag2_at is not None
        if self.tag is not None:
            pt = prog(t, ta, ta + 0.9)
            out = 1.0 - (ease_io(prog(t, tag2_at, tag2_at + 0.25)) if swap else 0.0)
            if pt > 0 and out > 0:
                self._draw_tag(img, self.tag, cx, cy, half, pt, tag_side, out)
        if swap:
            pt = prog(t, tag2_at + 0.15, tag2_at + 1.05)
            if pt > 0:
                self._draw_tag(img, self.tag2, cx, cy, half, pt, tag_side)


def _heading(scene, key="heading"):
    hd = scene.spec.get(key)
    if not hd:
        return None
    u = scene.u
    size = float(scene.spec.get(key + "_size", scene.spec.get("heading_size", 110))) * u
    tb = S.TextBlock([hd], "label_bold", size, gold=True,
                     glow=(14 * u, (255, 200, 110), 0.3, 0), shadow=(5 * u, 0, 3 * u, (0, 0, 0), 0.7))
    if tb.w > scene.W * 0.86:                       # long phrase: shrink to fit the board
        size *= scene.W * 0.86 / tb.w
        tb = S.TextBlock([hd], "label_bold", size, gold=True,
                         glow=(14 * u, (255, 200, 110), 0.3, 0), shadow=(5 * u, 0, 3 * u, (0, 0, 0), 0.7))
    return tb


def _draw_heading(scene, img, tb, t, t0=0.0, out_at=None, divider=True):
    """Gold heading revealed right-to-left from t0 (scene-relative); fades out from out_at."""
    if tb is None:
        return
    u = scene.u
    alpha = 1.0 - (ease_io(prog(t, out_at, out_at + 0.3)) if out_at is not None else 0.0)
    if alpha <= 0:
        return
    r = tb.reveal(ease_io(prog(t, t0 + 0.05, t0 + 0.8)), soft=70 * u)
    if r is not None:
        place(img, r, scene.W / 2, scene.H * 0.15, 1, alpha)
    if divider:
        place(img, orn.divider_reveal(scene._div, ease_out(prog(t, t0 + 0.6, t0 + 1.1))), scene.W / 2,
              scene.H * 0.15 + tb.h / 2 + 22 * u, 1, alpha)


def _scale_tilt(spec, start, t):
    """Beam angle (deg) of an animated scale: rocks and settles level at `balance_at`,
    then drops to `tip` degrees (heavy side down, with a bounce) at `tip_at`."""
    b = float(spec["balance_at"]) - start if spec.get("balance_at") is not None else None
    tp = float(spec["tip_at"]) - start if spec.get("tip_at") is not None else None
    ang = 0.0
    if b is not None and t < b:
        ang = 11.0 * math.cos(2 * math.pi * t / 1.5) * (1 - max(0.0, t) / b) ** 1.3
    if tp is not None and t >= tp:
        dt = t - tp
        ang = float(spec.get("tip", 16)) * (1 - math.exp(-4.5 * dt) * math.cos(7.5 * dt))
    return ang


class ArchiveIcon(S.Scene):
    type = "icon"
    default_bg = "archive"
    default_transition = "dissolve"

    def _rel(self, key):
        v = self.spec.get(key)
        return None if v is None else float(v) - self.start

    def prepare(self):
        u = self.u
        seed = int(self.start * 10) % 97
        rot = float(self.spec.get("rot", ((seed % 7) - 3) * 1.2))
        self.icon = self.spec.get("icon", "shield")
        self.cardobj = _Card(self, self.icon, self.spec.get("label"),
                             float(self.spec.get("size", 500)) * u, rot, seed, label2=self.spec.get("label2"))
        self.head = _heading(self)
        self.head2 = _heading(self, "heading2")
        self._div = orn.divider(420 * u, u)
        self.seal = wax_seal(64 * u, self.spec.get("seal"), seed, u) if self.spec.get("seal") is not None else None
        self.animated = self.icon == "scale" and (self.spec.get("balance_at") is not None or self.spec.get("tip_at") is not None)
        self._frames = {}

    def _card_at(self, t):
        q = round(_scale_tilt(self.spec, self.start, t) * 4) / 4
        if q not in self._frames:
            c = self.cardobj
            self._frames[q] = c.compose(vintage(house.ICONS["scale"](c.size, self.u, tilt=q), seed=c.seed))
        return self._frames[q]

    def draw(self, img, t):
        W, H, u = self.W, self.H, self.u
        h0 = self._rel("heading_at") or 0.0
        h2 = self._rel("heading2_at") if self.head2 is not None else None
        _draw_heading(self, img, self.head, t, max(0.0, h0), out_at=h2)
        if h2 is not None:
            _draw_heading(self, img, self.head2, t, h2 + 0.2)
        cy = H * (0.43 if (self.head or self.head2) else 0.40)
        if self.animated:
            self.cardobj.card = self._card_at(t)
        self.cardobj.draw(img, W / 2, cy, self._rel("card_at") or 0.0, t, strike=self._rel("strike_at"), circle=self._rel("circle_at"),
                          tag_side=int(self.spec.get("tag_side", 0)),   # owner: label hangs centred under its card
                          tag_at=self._rel("label_at"), tag2_at=self._rel("label2_at"))
        if self.seal is not None:
            ta = float(self.spec.get("seal_at", self.start + 1.0)) - self.start
            ps = prog(t, ta, ta + 0.25)
            if ps > 0:
                x, y = W / 2 + self.cardobj.card.width * 0.36, cy + self.cardobj.card.height * 0.40
                place(img, S.shadow_sprite(self.seal, 8 * u, 0.5), x + 5 * u, y + 8 * u, 1, ease_out(ps))
                place(img, self.seal, x, y, 1.35 - 0.35 * ease_out(ps), ease_out(ps), -8)

    def sfx(self):
        out = [(self._rel("card_at") or 0.0, "paper", 0.8)]
        st = self.spec.get("strike_at")
        if st is not None:
            out.append((float(st) - self.start, "paper", 0.5))
        if self.spec.get("seal") is not None:
            out.append((float(self.spec.get("seal_at", self.start + 1.0)) - self.start, "thud", 0.8))
        if self.spec.get("tip_at") is not None:
            out.append((float(self.spec["tip_at"]) - self.start, "thud", 0.5))
        return out + super().sfx()


class ArchivePair(S.Scene):
    type = "pair"
    default_bg = "archive"
    default_transition = "dissolve"

    def prepare(self):
        u = self.u
        seed = int(self.start * 10) % 97
        self.cards = []
        items = self.spec.get("items", [])[:3]
        self.three = len(items) == 3
        for k, it in enumerate(items):
            rot = (-3.5, 3.0, -1.5)[k] + ((seed + k) % 3 - 1)
            sz = float(self.spec.get("size", 250 if self.three else 360)) * u
            self.cards.append((_Card(self, it["icon"], it.get("label"), sz, rot, seed + k), it))
        self.head = _heading(self)
        self._div = orn.divider(420 * u, u)

    def draw(self, img, t):
        W, H = self.W, self.H
        ha = self.spec.get("heading_at")
        _draw_heading(self, img, self.head, t, 0.0 if ha is None else max(0.0, float(ha) - self.start))
        at = self.spec.get("item_at")
        for k, (card, it) in enumerate(self.cards):
            t0 = (float(at[k]) - self.start) if at else 0.3 + 0.5 * k
            if self.three:          # right to left, the middle one a little lower
                x = W * (0.79, 0.50, 0.21)[k]
                y = H * (0.39, 0.43, 0.39)[k] + (40 * self.u if self.head else 0)
            else:
                x = W * (0.70 if k == 0 else 0.30)
                y = H * (0.41 if k == 0 else 0.47)
            st = it.get("strike_at")
            card.draw(img, x, y, t0, t, strike=None if st is None else float(st) - self.start,
                      tag_side=0)    # straight below its own card: long labels never collide

    def sfx(self):
        at = self.spec.get("item_at") or []
        out = [(max(0.0, float(a) - self.start), "paper", 0.7) for a in at] or [(0.0, "paper", 0.7)]
        return out + super().sfx()


class ArchiveName(S.Scene):
    type = "name"
    default_bg = "archive"
    default_transition = "dissolve"

    def prepare(self):
        u = self.u
        seed = int(self.start * 10) % 97
        lw, lh = 780 * u, 560 * u
        leaf = deckled_card(lw, lh, seed, u=u)
        d = ImageDraw.Draw(leaf)
        for k in range(6):
            yy = lh * 0.62 + k * 30 * u
            d.line([(80 * u, yy), (lw - 80 * u, yy)], fill=(120, 96, 70, 60), width=max(1, int(2 * u)))
        nsz = float(self.spec.get("name_size", 92)) * u
        nw = S.text_width(self.spec.get("name", ""), "title", nsz)
        if nw > lw - 120 * u and nw * 0.78 <= lw - 120 * u:      # a little too wide: one line, smaller
            nsz *= (lw - 120 * u) / nw
        nm = self.block(self.spec.get("name", ""), "title", nsz, lw - 120 * u, color=INK, max_lines=2, line_h=1.3,
                        shadow=None)
        place(leaf, nm.img, lw / 2, lh * 0.30)
        ep = self.spec.get("epithet")
        if ep:
            tb = S.TextBlock([ep], "label_bold", 44 * u, RED)
            place(leaf, tb.img, lw / 2, lh * 0.30 + nm.h / 2 + 40 * u)
        note = self.spec.get("note")
        if note:
            tb = S.TextBlock([note], "body_bold", 36 * u, INK)
            place(leaf, tb.img, lw / 2, lh * 0.80)
        self.leaf = rot_sprite(leaf, float(self.spec.get("rot", 1.5)))
        self.pin = pin_sprite(u)
        self.photo = None
        img = self.ctx.path(self.spec.get("image"))
        if img:
            try:
                ph = S.grade(S.cover(Image.open(img).convert("RGB"), int(300 * u), int(300 * u))).convert("RGBA")
                frame = deckled_card(330 * u, 360 * u, seed + 5, color=(250, 246, 236), u=u)
                frame.alpha_composite(vintage(ph, 0.85, (1.0, 0.97, 0.9)), (int(15 * u), int(15 * u)))
                self.photo = rot_sprite(frame, -5)
            except OSError:
                self.photo = None

    def draw(self, img, t):
        W, H, u = self.W, self.H, self.u
        cy = H * 0.42
        if self.photo is not None:
            drop_in(img, self.photo, W / 2 + 160 * u, cy - 300 * u, prog(t, 0.0, 0.45), u, 0)
            place(img, self.pin, W / 2 + 160 * u, cy - 460 * u, 1, ease_out(prog(t, 0.3, 0.45)))
            drop_in(img, self.leaf, W / 2 - 30 * u, cy + 120 * u, prog(t, 0.25, 0.7), u, 0)
            place(img, self.pin, W / 2 - 30 * u, cy + 120 * u - self.leaf.height / 2 + 26 * u, 1, ease_out(prog(t, 0.6, 0.75)))
        else:
            drop_in(img, self.leaf, W / 2, cy, prog(t, 0.0, 0.45), u, 0)
            place(img, self.pin, W / 2, cy - self.leaf.height / 2 + 26 * u, 1, ease_out(prog(t, 0.35, 0.5)))

    def sfx(self):
        return [(0.0, "paper", 0.8)] + super().sfx()


W_FIT = 0.86      # widest a title may be, as a fraction of the frame


class ArchiveQuote(S.Scene):
    type = "quote"
    default_bg = "archive"
    default_transition = "dissolve"

    def prepare(self):
        u = self.u
        lines = self.spec.get("lines")
        txt = self.spec.get("text", "")
        role = self.spec.get("role", "body_bold")
        size = float(self.spec.get("size", 70)) * u
        q0, q1 = self.spec.get("marks", ["«", "»"])     # a Qur'an verse: "marks": ["﴿", "﴾"]
        if lines:
            ls = list(lines)
            ls[0], ls[-1] = q0 + ls[0], ls[-1] + q1
            while max(S.text_width(x, role, size) for x in ls) > 760 * u and size > 30 * u:
                size *= 0.95
            self.tb = S.TextBlock(ls, role, size, INK, line_h=1.7)
        else:
            self.tb = self.block(q0 + txt + q1, role, size, 760 * u, color=INK, max_lines=6, line_h=1.7, shadow=None)
        sp = self.spec.get("speaker")
        self.hdr = orn.headpiece(560 * u, 86 * u, S.TextBlock([sp], "title", 46 * u, gold=True).img, u) if sp else None
        src = self.spec.get("source")
        self.src = S.TextBlock([src], "sub_reg", 32 * u, RED) if src else None
        lw = 860 * u
        lh = 120 * u + (self.hdr.height if self.hdr else 0) + self.tb.h + (self.src.h + 30 * u if self.src else 0) + 60 * u
        self.letter = deckled_card(lw, lh, int(self.start) % 50, color=(246, 236, 210), u=u)
        self.lw, self.lh = lw, lh
        rv = self.spec.get("reveal")
        self.r0, self.r1 = (rv[0] - self.start, rv[1] - self.start) if rv else (0.5, 3.0)
        self.seal = wax_seal(78 * u, None, 4, u)
        self.pin = pin_sprite(u)
        hk = self.spec.get("hook")
        self.hook = None
        if hk:          # cold-open title: on screen from the very first frame
            hs = float(self.spec.get("hook_size", 112)) * u
            mk = lambda sz: S.TextBlock([hk], "label_bold", sz, gold=True, glow=(18 * u, (255, 200, 110), 0.45, 0),  # noqa: E731
                                        shadow=(6 * u, 0, 3 * u, (0, 0, 0), 0.75))
            self.hook = mk(hs)
            if self.hook.w > W_FIT * self.W:
                self.hook = mk(hs * W_FIT * self.W / self.hook.w)
            self._div = orn.divider(460 * u, u)

    def draw(self, img, t):
        W, H, u = self.W, self.H, self.u
        cx, cy = W / 2, H * (0.44 if self.hook else 0.40)
        if self.hook is not None:
            pulse = 1.0 + 0.025 * math.sin(2 * math.pi * t / 1.6)
            place(img, self.hook.img, W / 2, H * 0.15, pulse)
            place(img, self._div, W / 2, H * 0.15 + self.hook.h / 2 + 24 * u)
        p = 1.0 if self.hook is not None else prog(t, 0, 0.45)
        drop_in(img, self.letter, cx, cy, p, u, -1.2)
        if p < 0.6:
            return
        top = cy - self.lh / 2 + 70 * u
        if self.hdr is not None:
            place(img, self.hdr, cx, top + self.hdr.height / 2, 1, 1.0 if self.hook is not None else ease_out(prog(t, 0.3, 0.7)))
            top += self.hdr.height + 40 * u
        r = self.tb.reveal(ease_io(prog(t, self.r0, self.r1)), soft=70 * u)
        if r is not None:
            place(img, r, cx, top + self.tb.h / 2)
        if self.src is not None:
            place(img, self.src.img, cx, top + self.tb.h + 30 * u + self.src.h / 2, 1, ease_out(prog(t, self.r1 - 0.2, self.r1 + 0.3)))
        ps = prog(t, self.r1 + 0.1, self.r1 + 0.35)
        if ps > 0:
            # on the letter's bottom edge, below the text: inside the card it covered the
            # last line once a card stayed up longer than its reveal (clip 1215 review)
            x, y = cx + self.lw * 0.40, cy + self.lh / 2 - 6 * u
            place(img, S.shadow_sprite(self.seal, 8 * u, 0.5), x + 5 * u, y + 8 * u, 1, ease_out(ps))
            place(img, self.seal, x, y, 1.35 - 0.35 * ease_out(ps), ease_out(ps), 10)

    def _reveal_end(self):
        rv = self.spec.get("reveal")
        return (rv[1] - self.start) if rv else 3.0

    def sfx(self):
        return [(0.0, "paper", 1.0), (self._reveal_end() + 0.1, "thud", 0.8)] + super().sfx()


class ArchiveFootage(S.Scene):
    """The speaker's own video on a deckled photo card pinned to the board (clean, no tilt).
    `src_crop` [x0, y0, x1, y1] cuts black bars / burned-in captions out of the source first;
    `hook` puts a gold title on top from frame 0 (cold open) and the card is there at once."""
    type = "footage"
    default_bg = "archive"
    default_transition = "dissolve"

    def prepare(self):
        u = self.u
        hk = self.spec.get("hook")
        self.hook = None
        if hk:
            hs = float(self.spec.get("hook_size", 112)) * u
            # "\n" in the hook breaks a long question into two lines (clip 1217) instead of shrinking it
            mk = lambda sz: S.TextBlock(hk.split("\n"), "label_bold", sz, gold=True, glow=(18 * u, (255, 200, 110), 0.45, 0),  # noqa: E731
                                        shadow=(6 * u, 0, 3 * u, (0, 0, 0), 0.75), line_h=1.25)
            self.hook = mk(hs)
            if self.hook.w > W_FIT * self.W:
                self.hook = mk(hs * W_FIT * self.W / self.hook.w)
            self._div = orn.divider(460 * u, u)
        dw, dh, dcy = (760, 920, 0.462) if self.hook else (840, 1020, 0.404)
        self.vw = int(float(self.spec.get("w", dw)) * u)
        self.vh = int(float(self.spec.get("h", dh)) * u)
        self.cy = float(self.spec.get("cy", dcy)) * self.H
        b = int(16 * u)
        self.border = b
        self.card = deckled_card(self.vw + 2 * b, self.vh + 2 * b, int(self.start * 10) % 89, color=(248, 242, 228), u=u)
        sh = Image.new("RGBA", self.card.size, (0, 0, 0, 0))
        sh.putalpha(self.card.getchannel("A"))
        self.shadow = S.shadow_sprite(sh, 22 * u, 0.6)
        self.pin = pin_sprite(u)
        src = self.ctx.path(self.spec.get("src") or self.ctx.meta.get("source_video"))
        self.reader = S.VideoReader(src, self.vw, self.vh, self.ctx.fps,
                                    crop=self.spec.get("src_crop", self.ctx.meta.get("source_crop")),
                                    sharpen=self.spec.get("sharpen", 0.35))
        self.src_start = float(self.spec.get("src_start", self.start))
        self.speed = float(self.spec.get("speed", 1.0))
        self.gr = float(self.spec.get("grade", 0.35))
        nm = self.spec.get("name")      # the speaker's name as a small tag on the card (no separate name scene)
        self.name_tag = hanging_tag(nm, float(self.spec.get("name_size", 44)) * u, u) if nm else None

    def _video(self, t):
        st = self.src_start + max(0.0, t) * self.speed
        if self.spec.get("src_end") is not None:      # hold the last frame: never run into a jump cut
            st = min(st, float(self.spec["src_end"]))
        f = self.reader.frame(st).convert("RGB")
        if self.gr > 0:
            f = Image.blend(f, S.grade(f), self.gr)
        return f

    def draw(self, img, t):
        W, H, u = self.W, self.H, self.u
        if self.hook is not None:
            pulse = 1.0 + 0.025 * math.sin(2 * math.pi * t / 1.6)
            hy = min(H * 0.15, H * 0.462 - 460 * u - 44 * u - self.hook.h / 2)   # keep the divider above the card
            place(img, self.hook.img, W / 2, hy, pulse)
            place(img, self._div, W / 2, hy + self.hook.h / 2 + 24 * u)
        p = 1.0 if self.hook is not None else prog(t, 0, 0.45)
        if p <= 0:
            return
        card = self.card.copy()
        card.paste(self._video(t), (self.border, self.border))
        card.putalpha(self.card.getchannel("A"))
        e = ease_out(p)
        s = 1.0 if p >= 1 else 1.05 - 0.05 * e
        cx = W / 2
        place(img, self.shadow, cx + (4 + 6 * e) * u, self.cy + (8 + 12 * e) * u, s, e)
        place(img, card, cx, self.cy, s, e)
        place(img, self.pin, cx, self.cy - card.height / 2 + 24 * u, 1,
              1.0 if self.hook is not None else ease_out(prog(t, 0.3, 0.45)))
        if self.name_tag is not None:
            na = self.spec.get("name_at")
            t0 = (float(na) - self.start) if na is not None else (0.0 if self.hook is not None else 0.4)
            pn = prog(t, t0, t0 + 0.35)
            if pn > 0:
                x = cx + card.width / 2 - self.name_tag.width / 2 - 30 * u
                y = self.cy + card.height / 2 - 6 * u
                place(img, self.name_tag, x, y + (1 - ease_out(pn)) * 20 * u, 1, ease_out(pn), -2)

    def sfx(self):
        return ([] if self.spec.get("hook") else [(0.0, "paper", 0.7)]) + super().sfx()



ARCHIVE_TYPES = {"icon": ArchiveIcon, "pair": ArchivePair, "name": ArchiveName, "person": ArchiveName,
                 "quote": ArchiveQuote, "hadith": ArchiveQuote, "footage": ArchiveFootage}


# ---------------------------------------------------------------- transitions
# tear: the next page shows from behind a torn paper edge moving right -> left (RTL)
# sweep: a diagonal band of gold light passes right -> left; the next scene is behind it
# ink:  the next scene spreads like ink on paper, with a gold rim at its edge
from . import trans as _trans  # noqa: E402

_TCACHE = {}


def _noise(W, H, seed, cell):
    key = (W, H, seed, cell)
    if key not in _TCACHE:
        rng = np.random.default_rng(seed)
        _TCACHE[key] = bgs._smooth(H, W, max(4, int(cell)), rng).astype(np.float32)
    return _TCACHE[key]


def _tr_tear(a, b, p):
    W, H = a.size
    e = ease_io(p)
    key = ("tear", W, H)
    if key not in _TCACHE:
        rng = np.random.default_rng(11)
        j = np.cumsum(rng.normal(0, 1, H))
        j = np.convolve(j - j.mean(), np.ones(61) / 61, mode="same")
        fine = np.convolve(rng.normal(0, 1, H), np.ones(5) / 5, mode="same")
        j = j / (np.abs(j).max() + 1e-6) * W * 0.03 + fine * W * 0.0025
        slant = (np.linspace(-0.5, 0.5, H)) * W * 0.12
        _TCACHE[key] = (j + slant).astype(np.float32)
    edge = W * (1.10 - 1.20 * e) + _TCACHE[key]
    xx = np.arange(W, dtype=np.float32)[None, :]
    dist = xx - edge[:, None]                      # >0: new page
    A = np.asarray(a).astype(np.float32)
    B = np.asarray(b).astype(np.float32)
    m = np.clip(dist / 1.5 + 0.5, 0, 1)[..., None]
    out = A * (1 - m) + B * m
    rim = np.clip(1 - np.abs(dist - 7) / 7, 0, 1)[..., None]          # torn paper fibre edge
    out = out * (1 - 0.85 * rim) + np.array([238, 226, 198], np.float32) * 0.85 * rim
    shade = np.clip(1 + dist / (W * 0.04), 0, 1) * (dist < 0)          # shadow cast on the old page
    out *= (1 - 0.38 * shade[..., None])
    return Image.fromarray(out.clip(0, 255).astype(np.uint8), "RGB")


def _tr_sweep(a, b, p):
    """Mask-based, so the board frame and the logo (identical in both scenes) stay put."""
    W, H = a.size
    key = ("sweep", W, H)
    if key not in _TCACHE:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        _TCACHE[key] = (xx + 0.35 * yy) / (W + 0.35 * H)          # 0 at top-left .. 1 at bottom-right
    g = _TCACHE[key]
    pos = 1.15 - 1.3 * ease_io(p)                                     # band moves right -> left
    A = np.asarray(a).astype(np.float32)
    B = np.asarray(b).astype(np.float32)
    m = np.clip((g - pos) / 0.03 + 0.5, 0, 1)[..., None]
    out = A * (1 - m) + B * m
    band = np.exp(-((g - pos) / 0.05) ** 2)[..., None] * math.sin(math.pi * p)
    out = out + band * (np.array([255, 238, 205], np.float32) - out) * 0.45
    return Image.fromarray(out.clip(0, 255).astype(np.uint8), "RGB")


def _tr_ink(a, b, p):
    W, H = a.size
    key = ("ink", W, H)
    if key not in _TCACHE:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt(((xx - W * 0.5) / W) ** 2 + ((yy - H * 0.42) / W) ** 2)
        r = r / r.max()
        n = _noise(W, H, 5, W / 9) * 0.6 + _noise(W, H, 6, W / 30) * 0.4
        v = 0.80 * r + 0.20 * n
        v = (v - v.min()) / (v.max() - v.min())
        _TCACHE[key] = v
    v = _TCACHE[key]
    th = ease_io(p) * 1.06
    A = np.asarray(a).astype(np.float32)
    B = np.asarray(b).astype(np.float32)
    m = np.clip((th - v) / 0.02, 0, 1)[..., None]
    out = A * (1 - m) + B * m
    rim = np.clip(1 - np.abs(v - th + 0.01) / 0.014, 0, 1)[..., None] * math.sin(math.pi * p) * (1 - p) ** 0.8
    out = out * (1 - 0.7 * rim) + np.array([226, 184, 96], np.float32) * 0.7 * rim
    return Image.fromarray(out.clip(0, 255).astype(np.uint8), "RGB")


# --- "old times" transitions (owner: like the things of the Prophet's era ﷺ) ---------
# doors:  an old Madinah wooden double door (brass studs, carved khatam) closes, then opens
# scroll: a parchment scroll unrolls top -> bottom, the next scene is on the unrolled sheet
# sand:   a desert-sand gust blows right -> left with the next scene behind the sand front
def _door_leaves(W, H):
    key = ("doors", W, H)
    if key in _TCACHE:
        return _TCACHE[key]
    rng = np.random.default_rng(21)
    lw = W // 2 + 2
    base = np.zeros((H, lw, 3), np.float32)
    base[...] = (96, 60, 32)
    grain = bgs._smooth(H, lw, max(4, W // 60), rng)
    streak = np.repeat(rng.normal(0, 1, (1, lw)), H, 0)
    streak = np.convolve(streak[0], np.ones(5) / 5, mode="same")[None, :]
    base *= (0.82 + 0.25 * grain[..., None]) * (1 + 0.05 * streak[..., None])
    for k in range(1, 4):                                   # plank seams
        x = int(lw * k / 4)
        base[:, x - 1:x + 1] *= 0.55
    leaf = Image.fromarray(base.clip(0, 255).astype(np.uint8), "RGB").convert("RGBA")
    d = ImageDraw.Draw(leaf)
    m = int(W * 0.035)
    d.rectangle([m, m, lw - m, H - m], outline=(52, 30, 14, 255), width=max(2, W // 180))
    d.rectangle([m * 2, m * 2, lw - m * 2, H - m * 2], outline=(150, 108, 50, 255), width=max(1, W // 400))
    stud_r = max(2, W // 160)
    for yy in np.linspace(m * 3, H - m * 3, 14):           # brass studs along the edges
        for xx in (m * 1.5, lw - m * 1.5):
            d.ellipse([xx - stud_r, yy - stud_r, xx + stud_r, yy + stud_r], fill=(198, 156, 78, 255),
                      outline=(90, 62, 24, 255))
    cx, cy, r = lw / 2, H * 0.42, lw * 0.30                 # carved khatam
    d.polygon(orn.star_pts(cx, cy, r, r * 0.74, 8, rot=math.pi / 8), outline=(190, 146, 70, 255), width=max(2, W // 200))
    d.polygon(orn.star_pts(cx, cy, r * 0.62, r * 0.46, 8, rot=math.pi / 8), fill=(70, 42, 20, 255),
              outline=(190, 146, 70, 255), width=max(1, W // 300))
    for yy in (H * 0.18, H * 0.72):                         # iron bands
        d.rectangle([m, yy - H * 0.008, lw - m, yy + H * 0.008], fill=(46, 40, 36, 255))
        for xx in np.linspace(m * 2, lw - m * 2, 7):
            d.ellipse([xx - stud_r, yy - stud_r, xx + stud_r, yy + stud_r], fill=(120, 110, 98, 255))
    left = leaf
    right = leaf.transpose(Image.FLIP_LEFT_RIGHT)
    dr = ImageDraw.Draw(right)                              # ring handle on the right leaf, near the seam
    hx, hy, hr = W * 0.06, H * 0.55, W * 0.035
    dr.ellipse([hx - hr, hy - hr, hx + hr, hy + hr], outline=(160, 124, 60, 255), width=max(2, W // 220))
    _TCACHE[key] = (left, right)
    return left, right


def _tr_doors(a, b, p):
    W, H = a.size
    left, right = _door_leaves(W, H)
    if p < 0.42:
        base, c = a, ease_io(p / 0.42)          # closing over the old scene
    elif p < 0.58:
        base, c = a, 1.0                        # shut
    else:
        base, c = b, 1 - ease_io((p - 0.58) / 0.42)   # opening onto the new scene
    out = base.convert("RGBA")
    if c > 0.002:
        lw = max(1, int(left.width * c))        # leaf foreshortened towards its hinge
        shade = int(90 * (1 - c))
        lv = left.resize((lw, H), Image.BILINEAR)
        rv = right.resize((lw, H), Image.BILINEAR)
        if shade:
            dark = Image.new("RGBA", (lw, H), (0, 0, 0, shade))
            lv.alpha_composite(dark)
            rv.alpha_composite(dark)
        sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rectangle([0, 0, lw + 18, H], fill=(0, 0, 0, int(90 * c)))
        ImageDraw.Draw(sh).rectangle([W - lw - 18, 0, W, H], fill=(0, 0, 0, int(90 * c)))
        out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
        out.alpha_composite(lv, (0, 0))
        out.alpha_composite(rv, (W - lw, 0))
    return out.convert("RGB")


def _tr_scroll(a, b, p):
    W, H = a.size
    e = ease_io(p)
    yb = int((H + 120) * e) - 60                 # unrolled edge
    out = a.copy()
    if yb > 0:
        out.paste(b.crop((0, 0, W, min(H, yb))), (0, 0))
    rh = max(24, int(H * 0.045))                 # the rolled paper + wooden rod at the edge
    y0 = yb - rh // 2
    roll = np.zeros((rh, W, 3), np.float32)
    prof = np.sin(np.linspace(0, math.pi, rh))[:, None, None]
    roll[...] = np.array([232, 214, 176], np.float32)[None, None, :] * (0.55 + 0.45 * prof)
    roll *= (0.92 + 0.08 * np.random.default_rng(3).random((1, W)))[..., None]
    rimg = Image.fromarray(roll.clip(0, 255).astype(np.uint8), "RGB").convert("RGBA")
    dr = ImageDraw.Draw(rimg)
    dr.line([(0, rh // 2), (W, rh // 2)], fill=(150, 110, 60, 120), width=1)
    o = out.convert("RGBA")
    shadow = Image.new("RGBA", (W, rh), (0, 0, 0, 110))
    o.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(10)), (0, max(0, y0 + rh // 2)))
    if -rh < y0 < H:
        o.alpha_composite(rimg, (0, y0))
        d = ImageDraw.Draw(o)
        kr = int(rh * 0.62)
        for x in (int(W * 0.04), int(W * 0.96)):          # rod knobs
            d.ellipse([x - kr // 2, yb - kr, x + kr // 2, yb + kr], fill=(110, 70, 34, 255), outline=(60, 34, 14, 255),
                      width=2)
            d.ellipse([x - kr // 5, yb - kr // 2, x + kr // 5, yb - kr // 6], fill=(214, 170, 90, 255))
    return o.convert("RGB")


def _tr_sand(a, b, p):
    W, H = a.size
    e = ease_io(p)
    key = ("sand", W, H)
    if key not in _TCACHE:
        rng = np.random.default_rng(7)
        j = np.convolve(rng.normal(0, 1, H), np.ones(41) / 41, mode="same")
        grain = rng.random((H, W)).astype(np.float32)
        parts = rng.random((2200, 4)).astype(np.float32)
        _TCACHE[key] = (j / (np.abs(j).max() + 1e-6) * W * 0.06, grain, parts)
    j, grain, parts = _TCACHE[key]
    front = W * (1.15 - 1.35 * e) + j
    xx = np.arange(W, dtype=np.float32)[None, :]
    dist = xx - front[:, None]
    A = np.asarray(a).astype(np.float32)
    B = np.asarray(b).astype(np.float32)
    m = np.clip((dist + (grain - 0.5) * W * 0.05) / (W * 0.02), 0, 1)[..., None]
    out = A * (1 - m) + B * m
    haze = np.exp(-((dist + W * 0.03) / (W * 0.09)) ** 2)[..., None] * math.sin(math.pi * p)
    out = out + haze * (np.array([214, 178, 120], np.float32) - out) * 0.55
    img = Image.fromarray(out.clip(0, 255).astype(np.uint8), "RGB").convert("RGBA")
    if 0 < p < 1:
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        for px, py, pr, pa in parts:            # wind-blown grains around the front
            y = py * H
            fx = front[min(H - 1, int(y))]
            x = fx + (px - 0.35) * W * 0.35
            L = (4 + 14 * pr) * W / 1080 * (1 + 2 * math.sin(math.pi * p))
            col = (232, 200, 140, int(90 + 140 * pa)) if pr > 0.5 else (196, 150, 86, int(70 + 120 * pa))
            d.line([(x, y), (x + L, y - L * 0.08)], fill=col, width=max(1, int(W / 900)))
        img.alpha_composite(lay)
    return img.convert("RGB")


def _tent_leaves(W, H):
    key = ("tent", W, H)
    if key in _TCACHE:
        return _TCACHE[key]
    rng = np.random.default_rng(31)
    lw = W // 2 + 4
    yy = np.arange(H, dtype=np.float32)[:, None]
    xx = np.arange(lw, dtype=np.float32)[None, :]
    base = np.zeros((H, lw, 3), np.float32)
    base[...] = (52, 34, 24)                                   # goat-hair weave
    band = (yy // (H * 0.06)).astype(int) % 6
    stripes = {1: (120, 92, 60), 3: (150, 36, 30), 4: (196, 160, 96)}
    for k, col in stripes.items():
        msk = (band == k) & ((yy % (H * 0.06)) < H * 0.018)
        base[msk[:, 0]] = col
    weave = 0.9 + 0.1 * ((xx.astype(int) // 3 + yy.astype(int) // 3) % 2)
    folds = 0.78 + 0.22 * (0.5 + 0.5 * np.sin(xx / lw * math.pi * 7))
    base *= (weave * folds)[..., None]
    base *= (0.92 + 0.08 * bgs._smooth(H, lw, max(4, W // 40), rng))[..., None]
    leaf = Image.fromarray(base.clip(0, 255).astype(np.uint8), "RGB").convert("RGBA")
    d = ImageDraw.Draw(leaf)
    for yb in (H * 0.03, H * 0.97):                            # rope hems
        d.line([(0, yb), (lw, yb)], fill=(190, 156, 96, 255), width=max(2, W // 160))
    left, right = leaf, leaf.transpose(Image.FLIP_LEFT_RIGHT)
    _TCACHE[key] = (left, right)
    return left, right


def _tr_tent(a, b, p):
    W, H = a.size
    left, right = _tent_leaves(W, H)
    if p < 0.42:
        base, c = a, ease_io(p / 0.42)
    elif p < 0.58:
        base, c = a, 1.0
    else:
        base, c = b, 1 - ease_io((p - 0.58) / 0.42)
    out = base.convert("RGBA")
    if c > 0.002:
        lw = max(1, int(left.width * c))
        sway = math.sin(p * math.pi * 3) * W * 0.012 * (1 - abs(c - 0.5) * 2)
        lv = left.resize((lw, H), Image.BILINEAR)
        rv = right.resize((lw, H), Image.BILINEAR)
        m = Image.new("L", (lw, H), 0)                         # curved inner edge (cloth drapes)
        dm = ImageDraw.Draw(m)
        pts = [(0, 0)] + [(lw - W * 0.035 * (1 - math.sin(math.pi * y / H)) ** 2 + sway, y) for y in np.linspace(0, H, 40)] + [(0, H)]
        dm.polygon(pts, fill=255)
        lv.putalpha(m)
        rv.putalpha(m.transpose(Image.FLIP_LEFT_RIGHT))
        sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rectangle([0, 0, lw + 20, H], fill=(0, 0, 0, int(100 * c)))
        ImageDraw.Draw(sh).rectangle([W - lw - 20, 0, W, H], fill=(0, 0, 0, int(100 * c)))
        out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(16)))
        out.alpha_composite(lv, (0, 0))
        out.alpha_composite(rv, (W - lw, 0))
    return out.convert("RGB")


def _oil_lamp(W):
    key = ("lamp", W)
    if key in _TCACHE:
        return _TCACHE[key]
    s = int(W * 0.42)
    n = s * SS
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    clay = orn.gradient_img(n, n, [(0, (196, 112, 64)), (1, (120, 60, 30))], "v")
    m = Image.new("L", (n, n), 0)
    dm = ImageDraw.Draw(m)
    dm.ellipse([n * 0.14, n * 0.50, n * 0.70, n * 0.80], fill=255)                       # body
    dm.polygon([(n * 0.60, n * 0.56), (n * 0.90, n * 0.60), (n * 0.90, n * 0.68), (n * 0.62, n * 0.74)], fill=255)  # spout
    dm.ellipse([n * 0.04, n * 0.56, n * 0.22, n * 0.70], fill=255)                        # handle
    img.alpha_composite(orn.fill_mask(m, clay))
    d.ellipse([n * 0.08, n * 0.59, n * 0.17, n * 0.67], fill=(0, 0, 0, 0))
    d.ellipse([n * 0.34, n * 0.55, n * 0.50, n * 0.62], fill=(70, 34, 16, 255))          # filling hole
    d.arc([n * 0.14, n * 0.50, n * 0.70, n * 0.80], 200, 340, fill=(232, 160, 100, 255), width=max(1, n // 120))
    fl = Image.new("L", (n, n), 0)                                                          # flame
    ImageDraw.Draw(fl).polygon([(n * 0.86, n * 0.60), (n * 0.80, n * 0.48), (n * 0.86, n * 0.30), (n * 0.93, n * 0.47)], fill=255)
    img.alpha_composite(orn.fill_mask(fl.filter(ImageFilter.GaussianBlur(n * 0.008)),
                                      orn.gradient_img(n, n, [(0.3, (255, 246, 200)), (0.6, (255, 170, 60))], "v")))
    lamp = orn.premul_resize(img, (s, s))
    _TCACHE[key] = lamp
    return lamp


def _tr_lamp(a, b, p):
    W, H = a.size
    lamp = _oil_lamp(W)
    if p < 0.5:
        base, dk = a, ease_io(p / 0.5)                 # darkness gathers around the lamp
    else:
        base, dk = b, 1 - ease_io((p - 0.5) / 0.5)     # the new scene opens out of its light
    out = base.convert("RGBA")
    key = ("lampv", W, H)
    if key not in _TCACHE:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        _TCACHE[key] = np.sqrt(((xx - W * 0.5) / W) ** 2 + ((yy - H * 0.45) / W) ** 2)
    r = _TCACHE[key]
    hole = 0.10 + 0.9 * (1 - dk)                       # radius of the lit area
    alpha = np.clip((r - hole) / 0.12, 0, 1) * dk
    dark = np.zeros((H, W, 4), np.uint8)
    dark[..., 0], dark[..., 1], dark[..., 2] = 10, 6, 4
    dark[..., 3] = (alpha * 245).astype(np.uint8)
    out.alpha_composite(Image.fromarray(dark, "RGBA"))
    la = dk
    if la > 0.02:
        fl = 0.85 + 0.15 * math.sin(p * 40)
        g = orn.glow(int(W * 0.32), (255, 190, 90), 0.75 * fl)
        place(out, g, W * 0.5 + lamp.width * 0.36, H * 0.45 - lamp.height * 0.05, 1, la)
        place(out, lamp, W * 0.5, H * 0.45 + lamp.height * 0.1, 1, la)
    return out.convert("RGB")


def _palm_frond(L, u):
    key = ("frond", int(L))
    if key in _TCACHE:
        return _TCACHE[key]
    n = int(L)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    col = (22, 44, 26, 255)
    pts = [(n * 0.05 + n * 0.9 * t, n * 0.9 - n * 0.75 * math.sin(t * math.pi * 0.62)) for t in np.linspace(0, 1, 60)]
    d.line(pts, fill=col, width=max(2, n // 90))
    for i in range(3, 58, 2):                                   # leaflets both sides
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        ang = math.atan2(y1 - y0, x1 - x0)
        Lf = n * (0.16 + 0.10 * math.sin(i / 60 * math.pi))
        for side in (-1, 1):
            a2 = ang + side * 0.85
            tip = (x0 + Lf * math.cos(a2), y0 + Lf * math.sin(a2) + Lf * 0.25)
            d.polygon([(x0, y0), (x1, y1), tip], fill=col)
    _TCACHE[key] = img
    return img


def _tr_palm(a, b, p):
    W, H = a.size
    e = ease_io(p)
    xf = W * (1.2 - 1.4 * e)                           # front of the sweep, right -> left
    A = np.asarray(a).astype(np.float32)
    B = np.asarray(b).astype(np.float32)
    xx = np.arange(W, dtype=np.float32)[None, :]
    m = np.clip((xx - xf) / (W * 0.04), 0, 1)[..., None]
    out = Image.fromarray((A * (1 - m) + B * m).clip(0, 255).astype(np.uint8), "RGB").convert("RGBA")
    fr = _palm_frond(W * 1.15, 1)
    for k, (dy, rot, sc) in enumerate(((-0.30, 18, 1.0), (0.05, -6, 1.1), (0.38, -24, 0.95))):
        sp = fr.rotate(rot + math.sin(p * 6 + k) * 4, resample=Image.BICUBIC, expand=True)
        place(out, S.shadow_sprite(sp, 20, 0.35), xf + 30, H * (0.5 + dy) + 30, sc)
        place(out, sp, xf, H * (0.5 + dy), sc)
    return out.convert("RGB")


_orig_apply = _trans.apply
_NEW_TR = {"tear": _tr_tear, "sweep": _tr_sweep, "ink": _tr_ink,
           "doors": _tr_doors, "scroll": _tr_scroll, "sand": _tr_sand,
           "tent": _tr_tent, "lamp": _tr_lamp, "palm": _tr_palm}


def _apply(kind, a, b, p):
    fn = _NEW_TR.get(kind)
    return fn(a, b, p) if fn else _orig_apply(kind, a, b, p)


_trans.apply = _apply
# Owner: varied effects, the yellow gold sweep only rarely; desert sand and palm fronds now
# and then (about one cut in four, together with the sweep). doors/tent/lamp: on request.
CYCLE = ("tear", "ink", "scroll", "star", "arch")
ACCENTS = ("sand", "palm", "sweep")
TDUR = {"doors": 1.2, "tent": 1.2, "lamp": 1.2, "scroll": 0.8, "sand": 0.8, "palm": 0.8,
        "tear": 0.7, "sweep": 0.7, "ink": 0.7, "star": 0.7, "arch": 0.7}


def _transition_for(ctx, i):
    """Owner: the transitions must not come in the same order every time, nor be the same
    for every clip. Each clip gets its own shuffled order (seeded by the clip, so every
    render worker agrees); each new round is reshuffled, never repeating a cut back to back.
    meta "transitions" can limit the pool; meta "seed" changes the order for the same clip."""
    seq = getattr(ctx, "_tr_seq", None)
    if seq is None:
        import zlib
        pool = list(ctx.meta.get("transitions") or CYCLE)
        accents = list(ctx.meta.get("accent_transitions", ACCENTS))
        key = f"{os.path.basename(str(ctx.meta.get('audio_path', '')))}|{ctx.meta.get('seed', '')}"
        rng = np.random.default_rng(zlib.crc32(key.encode("utf-8")))
        seq = []
        while len(seq) < 400:
            bag = list(rng.permutation(pool))
            if accents and rng.random() < 0.85:          # one accent somewhere in this round
                bag.insert(int(rng.integers(1, len(bag) + 1)), str(rng.choice(accents)))
            if seq and len(bag) > 1 and bag[0] == seq[-1]:
                bag[0], bag[1] = bag[1], bag[0]
            seq.extend(bag)
        ctx._tr_seq = seq
    return str(seq[i % len(seq)])


def make_scene(spec, ctx):
    if ctx.meta.get("style") == "archive" and spec.get("type") != "outro":
        # rotate the archive transitions so no two cuts in a row look the same,
        # unless the plan asks for a specific non-default one
        i = getattr(ctx, "_tr_i", -1) + 1
        ctx._tr_i = i
        if spec.get("transition") in (None, "auto", "dissolve", "page", "light"):
            kind = _transition_for(ctx, i)
            spec = dict(spec, transition=kind, tdur=spec.get("tdur", TDUR.get(kind, 0.8)))
    if ctx.meta.get("style") == "archive" and spec.get("type") in ARCHIVE_TYPES and not spec.get("classic"):
        return ARCHIVE_TYPES[spec["type"]](spec, ctx)
    return S.make_scene(spec, ctx)


# subtitles: no plate on the archive board (the bottom of the board is darkened instead)
_plate_draw = house.PlateSubtitles.draw


def _subs_draw(self, img, t, theme):
    if self.ctx.meta.get("style") == "archive":
        return _subs.Subtitles.draw(self, img, t, theme)
    return _plate_draw(self, img, t, theme)


from . import subs as _subs  # noqa: E402
house.PlateSubtitles.draw = _subs_draw

from . import engine as _engine  # noqa: E402  (archive is imported at the end of engine.py)
_engine.make_scene = make_scene
