"""Channel house style, added on top of the Mishkat engine (imported at the end of engine.py).

* scene types: lamps, crescent, arcade, mandala, girih (ornamental), icon (one labelled
  medallion, optional red strike-through "strike_at"), pair (two labelled medallions,
  each appearing at "item_at" seconds), hadith/quote and verse with explicit "lines"
* icons: tasbih, heart, quran, sun, moon, shield, bolt, storm, lantern, mountain, drone, cannon
* outro: "social" rows (instagram / tiktok / youtube icon + handle)
* subtitles: bold Kufi on an illuminated plate
* the account logo as a small gold-ringed watermark at the top right of every scene
  (meta "logo" or "watermark"; spec "watermark": false hides it on a scene)
"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from . import ambient as A
from . import orn, style
from . import scenes as S
from .style import C

place, prog, comp = S.place, S.prog, S.comp
ease_out, ease_back, ease_io = S.ease_out, S.ease_back, S.ease_io
SS = orn.SS


def gold_layer(mask_L):
    return orn.fill_mask(mask_L, orn.gold_fill(mask_L.width, mask_L.height, radial=True))


# ------------------------------------------------------------ scenes
class LampsRowScene(A.Ambient):
    type = "lamps"
    default_bg = "night"
    default_transition = "light"

    def prepare(self):
        u = self.u
        self.lamps = [  # (x frac, lamp h, chain, phase)
            (0.24, 210 * u, 330 * u, 0.0),
            (0.50, 280 * u, 520 * u, 1.3),
            (0.76, 210 * u, 330 * u, 2.4),
        ]
        self.sprites = [orn.lamp(h, u, chain=c) for (_, h, c, _) in self.lamps]
        self.halo = orn.glow(int(230 * u), (255, 205, 120), 0.75)
        self.div = orn.divider(560 * u, u)
        self.star = orn.star_sprite(10 * u, u, C["gold_light"])
        rng = np.random.default_rng(5)
        self.sparks = [(rng.uniform(0.1, 0.9), rng.uniform(0.08, 0.62), rng.uniform(0, 6.28)) for _ in range(18)]
        self.prep_row()

    def draw(self, img, t):
        W, H, u = self.W, self.H, self.u
        e = A.env_at(self, t)
        for (fx, fy, ph) in self.sparks:
            a = ease_out(prog(t, 0.4, 1.2)) * (0.2 + 0.4 * math.sin(t * 1.5 + ph) ** 2)
            place(img, self.star, fx * W, fy * H, 0.7, a, rot=t * 20)
        for k, ((fx, h, c, ph), spr) in enumerate(zip(self.lamps, self.sprites)):
            pl = prog(t, 0.1 + 0.25 * abs(k - 1), 1.0 + 0.25 * abs(k - 1))
            rot = 4 * math.exp(-2 * t) * math.sin(5 * t + ph) + 1.1 * math.sin(1.2 * t + ph)
            ly = 34 * u - (1 - ease_out(pl)) * 120 * u
            x = fx * W
            place(img, self.halo, x, ly + c + h * 0.62, (h / (280 * u)) * (1 + 0.15 * e),
                  ease_out(pl) * (0.5 + 0.5 * e))
            lamp = S.orn_rotate_top(spr, rot)
            comp(img, lamp, x - lamp.width / 2, ly, ease_out(pl))
        place(img, orn.divider_reveal(self.div, ease_out(prog(t, 1.0, 1.7))), W / 2, H * 0.60)
        self.draw_row(img, t)

    def sfx(self):
        return [(0.0, "air", 0.7)]


class CrescentScene(A.Ambient):
    type = "crescent"
    default_bg = "night"
    default_transition = "star"

    def prepare(self):
        u = self.u
        W, H = self.W, self.H
        R = 150 * u
        size = int(2 * R + 10)
        m = Image.new("L", (size * SS, size * SS), 0)
        d = ImageDraw.Draw(m)
        c = size * SS / 2
        d.ellipse([c - R * SS, c - R * SS, c + R * SS, c + R * SS], fill=255)
        ox, oy, r2 = R * 0.42 * SS, -R * 0.18 * SS, R * 0.86 * SS
        d.ellipse([c + ox - r2, c + oy - r2, c + ox + r2, c + oy + r2], fill=0)
        self.moon = orn.premul_resize(gold_layer(m), (size, size))
        self.moon_glow = orn.glow(int(330 * u), (255, 210, 130), 0.55)
        self.star_big = orn.star_sprite(26 * u, u, C["gold_pale"])
        self.star = orn.star_sprite(11 * u, u, C["gold_light"])
        rng = np.random.default_rng(11)
        self.sparks = [(rng.uniform(0.08, 0.92), rng.uniform(0.06, 0.45), rng.uniform(0, 6.28)) for _ in range(22)]
        self.mosque = self.build_mosque()
        self.prep_row()

    def build_mosque(self):
        u, W, H = self.u, self.W, self.H
        w, h = int(W * 0.86), int(H * 0.30)
        m = Image.new("L", (w * SS, h * SS), 0)
        d = ImageDraw.Draw(m)
        S2 = SS
        base_y = h * S2
        cx = w * S2 / 2
        body_top = base_y - h * 0.22 * S2
        d.rectangle([w * 0.18 * S2, body_top, w * 0.82 * S2, base_y], fill=255)
        # main onion dome
        rx, ry = w * 0.20 * S2, h * 0.36 * S2
        pts = []
        for i in range(61):
            th = math.pi * i / 60
            x = cx - rx * math.cos(th) * (1 + 0.12 * math.sin(th) ** 3)
            y = body_top - ry * math.sin(th) ** 1.3 * (0.75 + 0.25 * math.sin(th))
            pts.append((x, y))
        tip_y = body_top - ry * 1.05
        pts = [(cx - rx, body_top)] + pts + [(cx + rx, body_top)]
        d.polygon(pts, fill=255)
        d.polygon([(cx - rx * 0.18, body_top - ry * 0.95), (cx, tip_y - h * 0.07 * S2), (cx + rx * 0.18, body_top - ry * 0.95)], fill=255)
        # side domes
        for sx in (0.30, 0.70):
            r = w * 0.075 * S2
            x0 = w * sx * S2
            d.pieslice([x0 - r, body_top - r, x0 + r, body_top + r], 180, 360, fill=255)
        # minarets
        for mx in (0.10, 0.90):
            x0 = w * mx * S2
            mw = w * 0.032 * S2
            top = base_y - h * 0.80 * S2
            d.rectangle([x0 - mw, top, x0 + mw, base_y], fill=255)
            d.rectangle([x0 - mw * 1.6, top + h * 0.18 * S2, x0 + mw * 1.6, top + h * 0.22 * S2], fill=255)
            d.rectangle([x0 - mw * 1.4, top + h * 0.44 * S2, x0 + mw * 1.4, top + h * 0.47 * S2], fill=255)
            d.polygon([(x0 - mw * 1.1, top), (x0, top - h * 0.16 * S2), (x0 + mw * 1.1, top)], fill=255)
        sil = m
        edge = sil.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(5))
        out = Image.new("RGBA", sil.size, (0, 0, 0, 0))
        out.alpha_composite(orn.fill_mask(sil, Image.new("RGB", sil.size, C["lapis_dark"])))
        out.alpha_composite(gold_layer(edge))
        # lit arched windows
        dw = ImageDraw.Draw(out)
        for k in range(7):
            x = w * (0.26 + k * 0.08) * S2
            ww, wh = w * 0.018 * S2, h * 0.10 * S2
            y1 = base_y - h * 0.04 * S2
            dw.rectangle([x - ww, y1 - wh, x + ww, y1], fill=(250, 200, 110, 235))
            dw.ellipse([x - ww, y1 - wh - ww, x + ww, y1 - wh + ww], fill=(250, 200, 110, 235))
        return orn.premul_resize(out, (w, h))

    def draw(self, img, t):
        W, H, u = self.W, self.H, self.u
        e = A.env_at(self, t)
        for (fx, fy, ph) in self.sparks:
            a = ease_out(prog(t, 0.3, 1.1)) * (0.25 + 0.5 * math.sin(t * 1.3 + ph) ** 2)
            place(img, self.star, fx * W, fy * H, 0.5 + 0.5 * math.sin(t + ph) ** 2, a, rot=t * 15)
        cx, cy = W * 0.5, H * 0.22
        pm = prog(t, 0, 1.0)
        place(img, self.moon_glow, cx, cy, 1 + 0.1 * e, ease_out(pm) * (0.55 + 0.45 * e))
        place(img, self.moon, cx, cy + (1 - ease_out(pm)) * 40 * u, 0.9 + 0.1 * ease_back(pm), ease_out(pm), rot=-18)
        ps = prog(t, 0.6, 1.2)
        place(img, self.star_big, cx + 118 * u, cy - 40 * u, 0.6 + 0.4 * ease_back(ps), ease_out(ps), rot=t * 12)
        pmq = prog(t, 0.3, 1.4)
        y = H * float(self.spec.get("mosque_y", 0.71)) - self.mosque.height / 2 + (1 - ease_out(pmq)) * 60 * u
        place(img, self.mosque, W / 2, y, 1, ease_out(pmq))
        self.draw_row(img, t)

    def sfx(self):
        return [(0.0, "air", 0.8)]


class ArcadeScene(A.Ambient):
    type = "arcade"
    default_bg = "paper"
    default_transition = "arch"

    def prepare(self):
        u = self.u
        self.c_arch, _ = orn.arch_frame(440 * u, 720 * u, band=18 * u, u=u, fill=C["lapis"])
        self.s_arch, _ = orn.arch_frame(270 * u, 500 * u, band=14 * u, u=u, fill=C["lapis"])
        self.c_sh = S.shadow_sprite(self.c_arch, 20 * u, 0.8)
        self.s_sh = S.shadow_sprite(self.s_arch, 16 * u, 0.8)
        self.lamp = orn.lamp(200 * u, u, chain=150 * u)
        self.halo = orn.glow(int(200 * u), (255, 205, 120), 0.75)
        self.khatam = orn.khatam_outline(95 * u, u, C["gold_light"], 1.6)
        self.emb = S.emblem(34 * u, u)
        self.prep_row()

    def draw(self, img, t):
        W, H, u = self.W, self.H, self.u
        e = A.env_at(self, t)
        base = H * 0.64
        gap = 318 * u
        for k, side in enumerate((-1, 1)):
            p = prog(t, 0.25 + 0.15 * k, 0.8 + 0.15 * k)
            x = W / 2 + side * gap
            y = base - self.s_arch.height / 2
            place(img, self.s_sh, x + 6 * u, y + 14 * u, 0.92 + 0.08 * ease_back(p), ease_out(p) ** 3)
            place(img, self.s_arch, x, y, 0.92 + 0.08 * ease_back(p), ease_out(p))
            pk = ease_out(prog(t, 0.8 + 0.15 * k, 1.5 + 0.15 * k))
            place(img, self.khatam, x, y + 40 * u, 1, 0.8 * pk, rot=t * 10 * side)
            place(img, self.emb, x, y + 40 * u, 1, pk, rot=-t * 14 * side)
        p = prog(t, 0, 0.6)
        y = base - self.c_arch.height / 2
        place(img, self.c_sh, W / 2 + 8 * u, y + 18 * u, 0.9 + 0.1 * ease_back(p), ease_out(p) ** 3)
        place(img, self.c_arch, W / 2, y, 0.9 + 0.1 * ease_back(p), ease_out(p))
        if p > 0.6:
            top = y - self.c_arch.height / 2
            pl = prog(t, 0.4, 1.2)
            rot = 5 * math.exp(-2.2 * t) * math.sin(5.5 * t) + 0.9 * math.sin(1.4 * t)
            ly = top + 30 * u - (1 - ease_out(pl)) * 60 * u
            place(img, self.halo, W / 2, ly + self.lamp.height * 0.78, 1 + 0.15 * e, ease_out(pl) * (0.55 + 0.45 * e))
            lamp = S.orn_rotate_top(self.lamp, rot)
            comp(img, lamp, W / 2 - lamp.width / 2, ly, ease_out(pl))
        self.draw_row(img, t)

    def sfx(self):
        return [(0.0, "paper", 0.6)]


class MandalaScene(A.Ambient):
    type = "mandala"
    default_bg = "lapis"
    default_transition = "light"

    def prepare(self):
        u = self.u
        self.r1 = orn.rosette(330 * u, petals=16, fill=C["gold"], center=C["lapis"], outline=C["gold_dark"])
        self.r2 = orn.rosette(215 * u, petals=8, fill=C["gold_light"], center=C["lapis"], outline=C["gold_dark"])
        self.ring = orn.khatam_outline(440 * u, u, C["gold"], 1.6)
        self.emb = S.emblem(70 * u, u)
        self.halo = orn.glow(int(520 * u), (255, 205, 120), 0.45)
        self.star = orn.star_sprite(12 * u, u, C["gold_light"])
        self.prep_row()

    def draw(self, img, t):
        W, H, u = self.W, self.H, self.u
        cx, cy = W / 2, H * 0.40
        e = A.env_at(self, t)
        place(img, self.halo, cx, cy, 1, ease_out(prog(t, 0, 0.8)) * (0.5 + 0.5 * e))
        pw = ease_out(prog(t, 0.2, 1.4))
        place(img, self.ring, cx, cy, 0.9 + 0.1 * pw, 0.3 * pw, rot=t * 2)
        p1 = prog(t, 0, 0.9)
        place(img, self.r1, cx, cy, 0.6 + 0.4 * ease_back(p1), ease_out(p1), rot=t * 5)
        p2 = prog(t, 0.3, 1.1)
        place(img, self.r2, cx, cy, 0.6 + 0.4 * ease_back(p2), ease_out(p2), rot=-t * 8)
        pe = prog(t, 0.55, 1.2)
        place(img, self.emb, cx, cy, (0.6 + 0.4 * ease_back(pe)) * (1 + 0.05 * e), ease_out(pe), rot=t * 12)
        po = ease_out(prog(t, 0.8, 1.6))
        for i in range(12):
            ang = 2 * math.pi * i / 12 - t * 0.1
            r = 420 * u
            place(img, self.star, cx + r * math.cos(ang), cy + r * math.sin(ang), 0.9, po * 0.85, rot=t * 25)
        self.draw_row(img, t)

    def sfx(self):
        return [(0.0, "air", 0.7)]


class GirihScene(A.Ambient):
    type = "girih"
    default_bg = "lapis"
    default_transition = "star"

    def prepare(self):
        u = self.u
        R = int(380 * u)
        self.R = R
        size = 2 * R
        win = Image.new("RGBA", (size, size), C["lapis_dark"] + (255,))
        tile = orn.girih_tile(int(150 * u), 2.2 * u, C["gold"])
        lat = orn.tile_overlay(size, size, tile, 1.0, offset=(R - 75 * u, R - 75 * u))
        a = np.asarray(lat.getchannel("A")).astype(np.float32) * 0.85
        lat.putalpha(Image.fromarray(a.astype(np.uint8)))
        win.alpha_composite(lat)
        yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
        dist = np.sqrt((xx - R) ** 2 + (yy - R) ** 2) / R
        vign = np.clip(1 - dist, 0, 1) ** 0.6
        glow = np.zeros((size, size, 4), np.uint8)
        glow[..., 0], glow[..., 1], glow[..., 2] = 255, 205, 120
        glow[..., 3] = (vign * 70).astype(np.uint8)
        win.alpha_composite(Image.fromarray(glow, "RGBA"))
        self.win = win
        self.dist = dist
        ring = Image.new("RGBA", ((size + 40) * SS, (size + 40) * SS), (0, 0, 0, 0))
        d = ImageDraw.Draw(ring)
        c = (size + 40) * SS / 2
        for rr, wdt in ((R + 4 * u, 10 * u), (R + 16 * u, 3 * u)):
            d.ellipse([c - rr * SS, c - rr * SS, c + rr * SS, c + rr * SS], outline=C["gold"] + (255,), width=int(wdt * SS))
        for i in range(24):
            ang = 2 * math.pi * i / 24
            x, y = c + (R + 16 * u) * SS * math.cos(ang), c + (R + 16 * u) * SS * math.sin(ang)
            r = 6 * u * SS
            d.ellipse([x - r, y - r, x + r, y + r], fill=C["gold_pale"] + (255,))
        self.ring = orn.premul_resize(ring, (size + 40, size + 40))
        self.emb = S.emblem(80 * u, u)
        self.prep_row()

    def draw(self, img, t):
        W, H, u = self.W, self.H, self.u
        cx, cy = W / 2, H * 0.40
        e = A.env_at(self, t)
        pr = ease_io(prog(t, 0.1, 1.6))
        if pr > 0:
            w = self.win.copy()
            m = (np.clip((pr * 1.02 - self.dist) * 40, 0, 1) * 255).astype(np.uint8)
            w.putalpha(Image.fromarray(m))
            place(img, w, cx, cy, 1, 1, rot=t * 3)
        pg = prog(t, 0, 0.7)
        place(img, self.ring, cx, cy, 0.85 + 0.15 * ease_back(pg), ease_out(pg), rot=-t * 4)
        pe = prog(t, 1.0, 1.6)
        place(img, self.emb, cx, cy, (0.6 + 0.4 * ease_back(pe)) * (1 + 0.06 * e), ease_out(pe), rot=-t * 10)
        self.draw_row(img, t)

    def sfx(self):
        return [(0.0, "air", 0.6)]


# ------------------------------------------------------------ icon medallions (topic + label)
def _bead(d, x, y, r, col, S2=1):
    d.ellipse([x - r, y - r, x + r, y + r], fill=tuple(col) + (255,), outline=(40, 26, 12, 255), width=max(1, int(r * 0.12)))
    hr = r * 0.38
    d.ellipse([x - r * 0.45 - hr, y - r * 0.45 - hr, x - r * 0.45 + hr, y - r * 0.45 + hr], fill=(255, 248, 225, 150))


def icon_tasbih(s, u):
    S2 = SS
    n = int(s * S2)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy, rl = n / 2, n * 0.40, n * 0.27
    d.ellipse([cx - rl, cy - rl, cx + rl, cy + rl], outline=C["gold_dark"] + (255,), width=max(1, int(2 * u * S2)))
    rb = n * 0.036
    beads = 33
    for i in range(beads):
        ph = 0.22 + (2 * math.pi - 0.44) * i / (beads - 1)
        x, y = cx + rl * math.sin(ph), cy + rl * math.cos(ph)
        spacer = i in (10, 22)
        _bead(d, x, y, rb * (1.3 if spacer else 1.0), C["gold"] if spacer else (34, 112, 112))
    y = cy + rl
    for k in range(3):
        y += rb * 2.05
        _bead(d, cx, y, rb * 0.9, (34, 112, 112))
    y += rb * 2.6
    ew, eh = rb * 1.15, rb * 2.2
    d.ellipse([cx - ew, y - eh, cx + ew, y + eh], fill=C["gold"] + (255,), outline=(80, 56, 20, 255), width=max(1, int(rb * 0.12)))
    y0 = y + eh * 0.9
    for k in range(-5, 6):
        d.line([(cx, y0), (cx + k * rb * 0.32, y0 + n * 0.15)], fill=C["rubric"] + (255,), width=max(1, int(rb * 0.28)))
    d.ellipse([cx - rb * 0.7, y0 - rb * 0.4, cx + rb * 0.7, y0 + rb * 0.6], fill=C["gold_dark"] + (255,))
    return orn.premul_resize(img, (int(s), int(s)))


def icon_heart(s, u):
    S2 = SS
    n = int(s * S2)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    pts = []
    for i in range(200):
        t = 2 * math.pi * i / 200
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((n / 2 + x * n * 0.026, n * 0.47 - y * n * 0.026))
    m = Image.new("L", (n, n), 0)
    ImageDraw.Draw(m).polygon(pts, fill=255)
    grad = orn.gradient_img(n, n, [(0, (214, 62, 48)), (1, (124, 18, 20))], "v")
    img.alpha_composite(orn.fill_mask(m, grad))
    edge = m.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(int(5 * u * S2) | 1))
    img.alpha_composite(orn.fill_mask(edge, orn.gold_fill(n, n, radial=True)))
    return orn.premul_resize(img, (int(s), int(s)))


def icon_quran(s, u):
    S2 = SS
    n = int(s * S2)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    wood, wood_d = (132, 86, 44), (78, 48, 22)
    bw = n * 0.055
    for (x0, y0, x1, y1) in ((0.24, 0.90, 0.70, 0.56), (0.76, 0.90, 0.30, 0.56)):
        ax, ay, bx, by = x0 * n, y0 * n, x1 * n, y1 * n
        L = math.hypot(bx - ax, by - ay)
        ox, oy = -(by - ay) / L * bw / 2, (bx - ax) / L * bw / 2
        d.polygon([(ax + ox, ay + oy), (bx + ox, by + oy), (bx - ox, by - oy), (ax - ox, ay - oy)],
                  fill=wood + (255,), outline=wood_d + (255,))
    # cover (slightly larger than the pages)
    cov = [(0.50, 0.66), (0.08, 0.62), (0.08, 0.20), (0.50, 0.25), (0.92, 0.20), (0.92, 0.62)]
    d.polygon([(x * n, y * n) for x, y in cov], fill=(26, 88, 62, 255), outline=C["gold"] + (255,))
    for side in (-1, 1):
        sx = lambda f: n * (0.5 + side * f)  # noqa: E731
        page = [(sx(0.0), n * 0.61), (sx(0.39), n * 0.57), (sx(0.39), n * 0.18), (sx(0.0), n * 0.23)]
        d.polygon(page, fill=(250, 242, 220, 255), outline=(170, 140, 90, 255))
        inset = [(sx(0.03), n * 0.575), (sx(0.36), n * 0.540), (sx(0.36), n * 0.215), (sx(0.03), n * 0.255)]
        d.polygon(inset, outline=C["gold"] + (255,), width=max(1, int(1.6 * u * S2)))
        d.polygon([(sx(0.07), n * 0.272), (sx(0.32), n * 0.245), (sx(0.32), n * 0.285), (sx(0.07), n * 0.312)],
                  fill=C["gold"] + (255,))
        for k in range(6):
            f0 = 0.355 + k * 0.034
            d.line([(sx(0.07), n * (f0 + 0.004)), (sx(0.32), n * (f0 - 0.022))], fill=(90, 70, 50, 170),
                   width=max(1, int(1.4 * u * S2)))
    d.line([(n / 2, n * 0.23), (n / 2, n * 0.61)], fill=(150, 120, 80, 255), width=max(1, int(1.5 * u * S2)))
    return orn.premul_resize(img, (int(s), int(s)))


def icon_sun(s, u):
    S2 = SS
    n = int(s * S2)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    c, R = n / 2, n * 0.20
    m = Image.new("L", (n, n), 0)
    d = ImageDraw.Draw(m)
    for i in range(16):
        a = 2 * math.pi * i / 16
        L = n * (0.40 if i % 2 == 0 else 0.33)
        w = math.pi / 16 * 0.9
        d.polygon([(c + R * 1.05 * math.cos(a - w), c + R * 1.05 * math.sin(a - w)), (c + L * math.cos(a), c + L * math.sin(a)),
                   (c + R * 1.05 * math.cos(a + w), c + R * 1.05 * math.sin(a + w))], fill=255)
    rays = orn.fill_mask(m, orn.gradient_img(n, n, [(0, (246, 178, 62)), (1, (214, 120, 36))], "v"))
    img.alpha_composite(rays)
    m2 = Image.new("L", (n, n), 0)
    ImageDraw.Draw(m2).ellipse([c - R, c - R, c + R, c + R], fill=255)
    img.alpha_composite(orn.fill_mask(m2, orn.gradient_img(n, n, [(0, (255, 214, 96)), (1, (236, 146, 40))], "v")))
    ImageDraw.Draw(img).ellipse([c - R, c - R, c + R, c + R], outline=C["gold_dark"] + (255,), width=max(1, int(2 * u * S2)))
    return orn.premul_resize(img, (int(s), int(s)))


def icon_moon(s, u):
    S2 = SS
    n = int(s * S2)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    c, R = n / 2, n * 0.40
    m = Image.new("L", (n, n), 0)
    ImageDraw.Draw(m).ellipse([c - R, c - R, c + R, c + R], fill=255)
    img.alpha_composite(orn.fill_mask(m, orn.gradient_img(n, n, [(0, (30, 52, 100)), (1, (10, 20, 46))], "v")))
    r = R * 0.58
    mc = Image.new("L", (n, n), 0)
    dm = ImageDraw.Draw(mc)
    mx, my = c - R * 0.08, c + R * 0.02
    dm.ellipse([mx - r, my - r, mx + r, my + r], fill=255)
    ox, oy, r2 = r * 0.42, -r * 0.20, r * 0.86
    dm.ellipse([mx + ox - r2, my + oy - r2, mx + ox + r2, my + oy + r2], fill=0)
    img.alpha_composite(orn.fill_mask(mc, orn.gold_fill(n, n, radial=True)))
    d = ImageDraw.Draw(img)
    for (fx, fy, fr) in ((0.30, -0.42, 0.10), (0.50, -0.05, 0.07), (0.20, 0.42, 0.06), (-0.45, -0.40, 0.05)):
        x, y, rr = c + fx * R, c + fy * R, fr * R
        d.polygon(orn.star_pts(x, y, rr, rr * 0.42, 8, rot=math.pi / 8), fill=C["gold_pale"] + (255,))
    d.ellipse([c - R, c - R, c + R, c + R], outline=C["gold_dark"] + (255,), width=max(1, int(2 * u * S2)))
    return orn.premul_resize(img, (int(s), int(s)))


def icon_shield(s, u):
    S2 = SS
    n = int(s * S2)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    c = n / 2
    top, bot, hw = n * 0.16, n * 0.86, n * 0.30
    pts = []
    for i in range(41):  # rounded top edge
        f = i / 40
        pts.append((c - hw + 2 * hw * f, top + n * 0.03 * math.sin(math.pi * f) * -1))
    for i in range(41):  # right side curving to the point
        f = i / 40
        pts.append((c + hw * (1 - f ** 1.8), top + (bot - top) * (0.35 + 0.65 * f) if f > 0 else top))
    for i in range(41):
        f = 1 - i / 40
        pts.append((c - hw * (1 - f ** 1.8), top + (bot - top) * (0.35 + 0.65 * f) if f > 0 else top))
    m = Image.new("L", (n, n), 0)
    ImageDraw.Draw(m).polygon(pts, fill=255)
    img.alpha_composite(orn.fill_mask(m, orn.gold_fill(n, n, radial=True)))
    inner = m.filter(ImageFilter.MinFilter(int(9 * u * S2) | 1))
    img.alpha_composite(orn.fill_mask(inner, orn.gradient_img(n, n, [(0, (40, 70, 126)), (1, (14, 26, 58))], "v")))
    d = ImageDraw.Draw(img)
    cy = n * 0.47
    d.polygon(orn.star_pts(c, cy, n * 0.17, n * 0.125, 8, rot=math.pi / 8), fill=C["gold"] + (255,))
    d.polygon(orn.star_pts(c, cy, n * 0.11, n * 0.08, 8, rot=math.pi / 8), fill=(22, 40, 82, 255))
    rr = n * 0.04
    d.ellipse([c - rr, cy - rr, c + rr, cy + rr], fill=C["gold_pale"] + (255,))
    return orn.premul_resize(img, (int(s), int(s)))


def _cloud_mask(n, cx, cy, w):
    m = Image.new("L", (n, n), 0)
    d = ImageDraw.Draw(m)
    for (fx, fy, fr) in ((-0.30, 0.05, 0.22), (-0.08, -0.10, 0.30), (0.22, -0.02, 0.25), (0.38, 0.10, 0.17)):
        x, y, r = cx + fx * w, cy + fy * w, fr * w
        d.ellipse([x - r, y - r, x + r, y + r], fill=255)
    d.rounded_rectangle([cx - 0.48 * w, cy + 0.02 * w, cx + 0.54 * w, cy + 0.27 * w], radius=0.12 * w, fill=255)
    return m


def _bolt(d, cx, top, h, fill, outline, wline):
    pts = [(0.10, 0.0), (-0.22, 0.52), (0.02, 0.52), (-0.12, 1.0), (0.26, 0.40), (0.02, 0.40), (0.20, 0.0)]
    d.polygon([(cx + x * h, top + y * h) for x, y in pts], fill=fill, outline=outline, width=wline)


def icon_bolt(s, u):
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    m = _cloud_mask(n, n * 0.5, n * 0.36, n * 0.62)
    img.alpha_composite(orn.fill_mask(m, orn.gradient_img(n, n, [(0, (120, 130, 150)), (1, (58, 66, 86))], "v")))
    d = ImageDraw.Draw(img)
    _bolt(d, n * 0.52, n * 0.44, n * 0.42, (255, 206, 64, 255), (150, 96, 20, 255), max(1, int(2 * u * SS)))
    return orn.premul_resize(img, (int(s), int(s)))


def icon_storm(s, u):
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    m = _cloud_mask(n, n * 0.5, n * 0.34, n * 0.66)
    img.alpha_composite(orn.fill_mask(m, orn.gradient_img(n, n, [(0, (92, 100, 122)), (1, (38, 44, 62))], "v")))
    d = ImageDraw.Draw(img)
    for k in range(6):
        x = n * (0.26 + k * 0.10)
        d.line([(x, n * 0.60), (x - n * 0.05, n * 0.80)], fill=(110, 160, 210, 255), width=max(1, int(4 * u * SS)))
    _bolt(d, n * 0.60, n * 0.50, n * 0.30, (255, 206, 64, 255), (150, 96, 20, 255), max(1, int(2 * u * SS)))
    return orn.premul_resize(img, (int(s), int(s)))


def icon_lantern(s, u):
    lamp = orn.lamp(s * 0.62, u, chain=s * 0.10)
    out = Image.new("RGBA", (int(s), int(s)), (0, 0, 0, 0))
    g = orn.glow(int(s * 0.32), (255, 205, 120), 0.8)
    out.alpha_composite(g, (int(s / 2 - g.width / 2), int(s * 0.52 - g.height / 2)))
    out.alpha_composite(lamp, (int(s / 2 - lamp.width / 2), int(s * 0.12)))
    return out


def icon_mountain(s, u):
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    base = n * 0.80
    back = [(n * 0.38, base), (n * 0.62, n * 0.30), (n * 0.90, base)]
    front = [(n * 0.08, base), (n * 0.38, n * 0.20), (n * 0.70, base)]
    d = ImageDraw.Draw(img)
    d.polygon(back, fill=(60, 96, 120, 255), outline=C["gold_dark"] + (255,))
    m = Image.new("L", (n, n), 0)
    ImageDraw.Draw(m).polygon(front, fill=255)
    img.alpha_composite(orn.fill_mask(m, orn.gradient_img(n, n, [(0, (44, 74, 128)), (1, (18, 32, 70))], "v")))
    d = ImageDraw.Draw(img)
    d.polygon([(n * 0.38, n * 0.20), (n * 0.30, n * 0.33), (n * 0.35, n * 0.31), (n * 0.38, n * 0.35),
               (n * 0.42, n * 0.30), (n * 0.46, n * 0.33)], fill=(250, 244, 230, 255))
    d.polygon([(n * 0.62, n * 0.30), (n * 0.56, n * 0.40), (n * 0.60, n * 0.38), (n * 0.63, n * 0.41), (n * 0.67, n * 0.38)],
              fill=(250, 244, 230, 255))
    d.line(front, fill=C["gold"] + (255,), width=max(1, int(2.5 * u * SS)))
    d.line([(n * 0.06, base), (n * 0.94, base)], fill=C["gold"] + (255,), width=max(1, int(3 * u * SS)))
    return orn.premul_resize(img, (int(s), int(s)))


def icon_drone(s, u):
    """Military UAV, top view: long straight wings, slim fuselage, V-tail, pusher prop."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    body, edge, dark = (96, 104, 116, 255), (40, 44, 52, 255), (62, 68, 78, 255)
    w = max(1, int(2 * u * SS))
    c = n / 2
    # wings (slightly tapered)
    d.polygon([(n * 0.06, n * 0.44), (n * 0.94, n * 0.44), (n * 0.92, n * 0.50), (n * 0.08, n * 0.50)], fill=body, outline=edge, width=w)
    # fuselage
    d.rounded_rectangle([c - n * 0.045, n * 0.16, c + n * 0.045, n * 0.80], radius=n * 0.045, fill=body, outline=edge, width=w)
    d.ellipse([c - n * 0.045, n * 0.15, c + n * 0.045, n * 0.25], fill=dark, outline=edge, width=w)  # sensor nose
    # V-tail
    d.polygon([(c - n * 0.02, n * 0.74), (c - n * 0.20, n * 0.86), (c - n * 0.17, n * 0.89), (c, n * 0.80)], fill=body, outline=edge, width=w)
    d.polygon([(c + n * 0.02, n * 0.74), (c + n * 0.20, n * 0.86), (c + n * 0.17, n * 0.89), (c, n * 0.80)], fill=body, outline=edge, width=w)
    # pusher propeller
    d.line([(c - n * 0.07, n * 0.83), (c + n * 0.07, n * 0.83)], fill=edge, width=max(1, int(4 * u * SS)))
    # under-wing munitions
    for fx in (0.30, 0.70):
        d.rounded_rectangle([n * fx - n * 0.012, n * 0.47, n * fx + n * 0.012, n * 0.60], radius=n * 0.01, fill=dark)
    return orn.premul_resize(img, (int(s), int(s)))


def icon_cannon(s, u):
    """Classic cannon, side view: tapered barrel on a wooden carriage with a spoked wheel."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    w = max(1, int(2 * u * SS))
    iron, iron_d = (58, 62, 70, 255), (24, 26, 30, 255)
    wood, wood_d = (132, 86, 44, 255), (78, 48, 22, 255)
    # carriage
    d.polygon([(n * 0.22, n * 0.70), (n * 0.62, n * 0.56), (n * 0.66, n * 0.62), (n * 0.30, n * 0.78), (n * 0.14, n * 0.80)],
              fill=wood, outline=wood_d, width=w)
    # barrel: tapered tube angled up to the right
    ang = math.radians(-22)
    bx, by, L = n * 0.24, n * 0.62, n * 0.62
    r0, r1 = n * 0.085, n * 0.055
    ux, uy = math.cos(ang), math.sin(ang)
    px, py = -uy, ux
    pts = [(bx + px * r0, by + py * r0), (bx + ux * L + px * r1, by + uy * L + py * r1),
           (bx + ux * L - px * r1, by + uy * L - py * r1), (bx - px * r0, by - py * r0)]
    d.polygon(pts, fill=iron, outline=iron_d, width=w)
    d.ellipse([bx - r0, by - r0, bx + r0, by + r0], fill=iron, outline=iron_d, width=w)  # breech
    mx, my = bx + ux * L, by + uy * L
    d.ellipse([mx - r1 * 1.15, my - r1 * 1.15, mx + r1 * 1.15, my + r1 * 1.15], fill=iron, outline=iron_d, width=w)
    d.ellipse([mx - r1 * 0.55, my - r1 * 0.55, mx + r1 * 0.55, my + r1 * 0.55], fill=iron_d)
    for f in (0.35, 0.7):  # reinforcing bands
        cx_, cy_ = bx + ux * L * f, by + uy * L * f
        rr = r0 + (r1 - r0) * f
        d.line([(cx_ + px * rr * 1.1, cy_ + py * rr * 1.1), (cx_ - px * rr * 1.1, cy_ - py * rr * 1.1)], fill=C["gold"] + (255,),
               width=max(1, int(4 * u * SS)))
    # wheel
    wx, wy, wr = n * 0.42, n * 0.70, n * 0.15
    d.ellipse([wx - wr, wy - wr, wx + wr, wy + wr], outline=wood_d, width=max(1, int(9 * u * SS)))
    for k in range(8):
        a = math.pi * k / 4
        d.line([(wx, wy), (wx + wr * math.cos(a), wy + wr * math.sin(a))], fill=wood, width=max(1, int(4 * u * SS)))
    d.ellipse([wx - wr * 0.18, wy - wr * 0.18, wx + wr * 0.18, wy + wr * 0.18], fill=C["gold"] + (255,))
    return orn.premul_resize(img, (int(s), int(s)))


def icon_flag(s, u):
    """Battle standard: wooden pole with a gold finial and a waving banner."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    w = max(1, int(2 * u * SS))
    px = n * 0.30
    d.rounded_rectangle([px - n * 0.022, n * 0.14, px + n * 0.022, n * 0.90], radius=n * 0.02,
                        fill=(132, 86, 44, 255), outline=(78, 48, 22, 255), width=w)
    d.polygon(orn.star_pts(px, n * 0.12, n * 0.05, n * 0.022, 8), fill=C["gold"] + (255,))
    top, bot = n * 0.18, n * 0.52
    pts_top, pts_bot = [], []
    for i in range(41):
        f = i / 40
        x = px + n * 0.02 + f * n * 0.52
        wave = math.sin(f * math.pi * 1.6) * n * 0.035
        pts_top.append((x, top + wave + f * n * 0.03))
        pts_bot.append((x, bot + wave - f * n * 0.03))
    banner = pts_top + pts_bot[::-1]
    m = Image.new("L", (n, n), 0)
    ImageDraw.Draw(m).polygon(banner, fill=255)
    img.alpha_composite(orn.fill_mask(m, orn.gradient_img(n, n, [(0, (190, 44, 36)), (1, (120, 22, 20))], "v")))
    d = ImageDraw.Draw(img)
    d.line(pts_top, fill=C["gold"] + (255,), width=w)
    d.line(pts_bot, fill=C["gold"] + (255,), width=w)
    return orn.premul_resize(img, (int(s), int(s)))


def icon_swords(s, u):
    """Two crossed swords (curved blades, gold hilts)."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    w = max(1, int(2 * u * SS))

    def sword(flip):
        lay = Image.new("RGBA", (n, n), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        blade = [(n * 0.20, n * 0.78), (n * 0.24, n * 0.74), (n * 0.70, n * 0.22), (n * 0.84, n * 0.12),
                 (n * 0.76, n * 0.27), (n * 0.27, n * 0.81)]
        d.polygon(blade, fill=(214, 220, 228, 255), outline=(90, 96, 108, 255), width=w)
        d.line([(n * 0.25, n * 0.77), (n * 0.77, n * 0.20)], fill=(160, 168, 180, 255), width=w)
        d.line([(n * 0.12, n * 0.70), (n * 0.30, n * 0.88)], fill=C["gold"] + (255,), width=max(1, int(7 * u * SS)))
        d.line([(n * 0.20, n * 0.80), (n * 0.10, n * 0.90)], fill=(78, 48, 22, 255), width=max(1, int(9 * u * SS)))
        d.ellipse([n * 0.06, n * 0.88, n * 0.12, n * 0.94], fill=C["gold"] + (255,))
        return lay.transpose(Image.FLIP_LEFT_RIGHT) if flip else lay

    img.alpha_composite(sword(False))
    img.alpha_composite(sword(True))
    return orn.premul_resize(img, (int(s), int(s)))


def _steel(n):
    return orn.gradient_img(n, n, [(0, (226, 230, 236)), (0.5, (150, 158, 170)), (1, (92, 100, 112))], "v")


def icon_helmet(s, u):
    """Warrior's helmet (dome, spike, nasal bar, mail curtain), front view."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    w = max(1, int(2 * u * SS))
    edge = (60, 64, 72, 255)
    # mail curtain (aventail) behind
    mail = Image.new("L", (n, n), 0)
    ImageDraw.Draw(mail).rounded_rectangle([n * 0.24, n * 0.46, n * 0.76, n * 0.86], radius=n * 0.12, fill=255)
    tex = Image.new("RGB", (n, n), (120, 128, 140))
    dt = ImageDraw.Draw(tex)
    step = max(4, int(n * 0.035))
    for yy in range(0, n, step):
        for xx in range((yy // step % 2) * step // 2, n, step):
            dt.ellipse([xx, yy, xx + step * 0.7, yy + step * 0.7], outline=(70, 76, 86), width=max(1, step // 5))
    img.alpha_composite(orn.fill_mask(mail, tex))
    # face opening
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([n * 0.36, n * 0.50, n * 0.64, n * 0.74], radius=n * 0.08, fill=(30, 34, 42, 255))
    # dome
    dome = Image.new("L", (n, n), 0)
    dd = ImageDraw.Draw(dome)
    dd.pieslice([n * 0.22, n * 0.16, n * 0.78, n * 0.80], 180, 360, fill=255)
    dd.polygon([(n * 0.44, n * 0.20), (n * 0.50, n * 0.06), (n * 0.56, n * 0.20)], fill=255)
    img.alpha_composite(orn.fill_mask(dome, _steel(n)))
    d = ImageDraw.Draw(img)
    d.arc([n * 0.22, n * 0.16, n * 0.78, n * 0.80], 180, 360, fill=edge, width=w)
    d.line([(n * 0.50, n * 0.08), (n * 0.50, n * 0.47)], fill=(110, 116, 126, 255), width=w)
    # gold brow band and nasal bar
    d.rounded_rectangle([n * 0.21, n * 0.44, n * 0.79, n * 0.51], radius=n * 0.02, fill=C["gold"] + (255,), outline=C["gold_dark"] + (255,), width=w)
    d.rounded_rectangle([n * 0.475, n * 0.47, n * 0.525, n * 0.68], radius=n * 0.02, fill=C["gold"] + (255,), outline=C["gold_dark"] + (255,), width=w)
    for fx in (0.30, 0.40, 0.60, 0.70):
        r = n * 0.012
        d.ellipse([n * fx - r, n * 0.475 - r, n * fx + r, n * 0.475 + r], fill=C["gold_dark"] + (255,))
    return orn.premul_resize(img, (int(s), int(s)))


def icon_armor(s, u):
    """Breastplate (cuirass) with shoulder guards and gold trim, front view."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    w = max(1, int(2 * u * SS))
    edge = (60, 64, 72, 255)
    body = [(n * 0.30, n * 0.22), (n * 0.40, n * 0.28), (n * 0.50, n * 0.30), (n * 0.60, n * 0.28), (n * 0.70, n * 0.22),
            (n * 0.76, n * 0.40), (n * 0.72, n * 0.62), (n * 0.66, n * 0.84), (n * 0.50, n * 0.90), (n * 0.34, n * 0.84),
            (n * 0.28, n * 0.62), (n * 0.24, n * 0.40)]
    m = Image.new("L", (n, n), 0)
    ImageDraw.Draw(m).polygon(body, fill=255)
    img.alpha_composite(orn.fill_mask(m, _steel(n)))
    d = ImageDraw.Draw(img)
    d.polygon(body, outline=edge, width=w)
    # neck opening
    d.chord([n * 0.38, n * 0.16, n * 0.62, n * 0.36], 0, 180, fill=(246, 236, 212, 255), outline=edge, width=w)
    # shoulder guards
    for side in (-1, 1):
        cx, cy, rx, ry = n * (0.5 + side * 0.215), n * 0.30, n * 0.13, n * 0.10
        box = [cx - rx, cy - ry, cx + rx, cy + ry]
        d.pieslice(box, 180, 360, fill=(170, 178, 190, 255), outline=edge, width=w)
        d.arc(box, 180, 360, fill=C["gold"] + (255,), width=max(1, int(4 * u * SS)))
        d.line([(cx - rx, cy), (cx + rx, cy)], fill=edge, width=w)
    # central ridge, chest muscles, gold belt
    d.line([(n * 0.50, n * 0.32), (n * 0.50, n * 0.86)], fill=(110, 116, 126, 255), width=w)
    d.arc([n * 0.30, n * 0.34, n * 0.50, n * 0.56], 20, 160, fill=(110, 116, 126, 255), width=w)
    d.arc([n * 0.50, n * 0.34, n * 0.70, n * 0.56], 20, 160, fill=(110, 116, 126, 255), width=w)
    d.rounded_rectangle([n * 0.31, n * 0.64, n * 0.69, n * 0.70], radius=n * 0.02, fill=C["gold"] + (255,), outline=C["gold_dark"] + (255,), width=w)
    d.polygon(orn.star_pts(n * 0.50, n * 0.67, n * 0.045, n * 0.02, 8), fill=C["gold_pale"] + (255,))
    return orn.premul_resize(img, (int(s), int(s)))


def icon_scale(s, u, tilt=0.0):
    """Balance scale: 'equal / alike'. `tilt` (degrees, + = right pan down) swings the beam;
    the pans always hang straight down from the beam ends."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    w = max(1, int(3 * u * SS))
    brass, dark = C["gold"] + (255,), C["gold_dark"] + (255,)
    cx, py = n / 2, n * 0.27
    a = math.radians(tilt)
    ca, sa = math.cos(a), math.sin(a)
    d.polygon([(cx - n * 0.16, n * 0.86), (cx + n * 0.16, n * 0.86), (cx + n * 0.08, n * 0.80), (cx - n * 0.08, n * 0.80)], fill=brass, outline=dark)
    d.rectangle([cx - n * 0.018, n * 0.22, cx + n * 0.018, n * 0.80], fill=brass, outline=dark, width=w // 2)
    d.polygon(orn.star_pts(cx, n * 0.17, n * 0.05, n * 0.022, 8), fill=brass)
    # beam (rotates about the pivot) + pointer needle
    L, hw = n * 0.34, n * 0.016
    ends = [(cx + side * L * ca, py + side * L * sa) for side in (-1, 1)]
    nx, ny = -sa, ca
    (x0, y0), (x1, y1) = ends
    d.polygon([(x0 + nx * hw, y0 + ny * hw), (x1 + nx * hw, y1 + ny * hw), (x1 - nx * hw, y1 - ny * hw),
               (x0 - nx * hw, y0 - ny * hw)], fill=brass, outline=dark)
    for (ex, ey) in ends:
        d.ellipse([ex - hw * 1.3, ey - hw * 1.3, ex + hw * 1.3, ey + hw * 1.3], fill=brass, outline=dark)
    tipx, tipy = cx + sa * n * 0.10, py - ca * n * 0.10
    d.polygon([(cx - ca * n * 0.012, py - sa * n * 0.012), (tipx, tipy),
               (cx + ca * n * 0.012, py + sa * n * 0.012)], fill=dark)
    d.ellipse([cx - n * 0.022, py - n * 0.022, cx + n * 0.022, py + n * 0.022], fill=C["gold_light"] + (255,), outline=dark)
    for (px, pyy) in ends:
        d.line([(px, pyy), (px - n * 0.11, pyy + n * 0.28)], fill=dark, width=w)
        d.line([(px, pyy), (px + n * 0.11, pyy + n * 0.28)], fill=dark, width=w)
        d.chord([px - n * 0.15, pyy + n * 0.18, px + n * 0.15, pyy + n * 0.38], 0, 180, fill=brass, outline=dark, width=w)
    return orn.premul_resize(img, (int(s), int(s)))


def icon_prayer_rug(s, u):
    """Prayer rug with a mihrab niche, seen from above, slightly tilted."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    rug = Image.new("RGBA", (int(n * 0.56), int(n * 0.84)), (0, 0, 0, 0))
    rw, rh = rug.size
    d = ImageDraw.Draw(rug)
    w = max(1, int(3 * u * SS))
    d.rectangle([0, 0, rw - 1, rh - 1], fill=(140, 30, 30, 255))
    d.rectangle([rw * 0.06, rh * 0.04, rw * 0.94, rh * 0.96], outline=C["gold"] + (255,), width=w)
    d.rectangle([rw * 0.12, rh * 0.08, rw * 0.88, rh * 0.92], fill=(24, 60, 64, 255))
    arch = [(rw * 0.18, rh * 0.88), (rw * 0.18, rh * 0.36)]
    for t in np.linspace(0, 1, 24):
        a = math.pi * (1 - t)
        arch.append((rw * 0.5 + rw * 0.32 * math.cos(a), rh * 0.36 - rh * 0.20 * math.sin(a) ** 0.8))
    arch += [(rw * 0.82, rh * 0.36), (rw * 0.82, rh * 0.88)]
    d.polygon(arch, fill=(150, 34, 32, 255), outline=C["gold"] + (255,))
    d.polygon(orn.star_pts(rw * 0.5, rh * 0.55, rw * 0.13, rw * 0.06, 8), fill=C["gold_light"] + (255,))
    d.ellipse([rw * 0.45, rh * 0.20, rw * 0.55, rh * 0.26], fill=C["gold"] + (255,))
    for k in range(9):                                      # fringe
        x = rw * (0.1 + k * 0.1)
        d.line([(x, 0), (x, -rh * 0.03)], fill=C["gold_pale"] + (255,), width=w)
    rug = rug.rotate(-8, resample=Image.BICUBIC, expand=True)
    img.alpha_composite(rug, (int((n - rug.width) / 2), int((n - rug.height) / 2)))
    return orn.premul_resize(img, (int(s), int(s)))


def icon_crown(s, u):
    """Royal crown: an empire / state."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    m = Image.new("L", (n, n), 0)
    pts = [(n * 0.18, n * 0.70), (n * 0.14, n * 0.34), (n * 0.32, n * 0.52), (n * 0.40, n * 0.26), (n * 0.50, n * 0.48),
           (n * 0.60, n * 0.26), (n * 0.68, n * 0.52), (n * 0.86, n * 0.34), (n * 0.82, n * 0.70)]
    ImageDraw.Draw(m).polygon(pts, fill=255)
    img.alpha_composite(orn.fill_mask(m, orn.gold_fill(n, n, radial=True)))
    d = ImageDraw.Draw(img)
    w = max(1, int(3 * u * SS))
    d.polygon(pts, outline=C["gold_dark"] + (255,), width=w)
    d.rounded_rectangle([n * 0.17, n * 0.66, n * 0.83, n * 0.78], radius=n * 0.03, fill=C["gold"] + (255,), outline=C["gold_dark"] + (255,), width=w)
    for x, col in ((0.30, (160, 30, 30)), (0.50, (30, 90, 140)), (0.70, (30, 120, 70))):
        d.ellipse([n * x - n * 0.035, n * 0.685, n * x + n * 0.035, n * 0.755], fill=col + (255,), outline=C["gold_dark"] + (255,))
    for (x, y) in ((0.14, 0.34), (0.40, 0.26), (0.60, 0.26), (0.86, 0.34)):
        d.ellipse([n * x - n * 0.03, n * y - n * 0.03, n * x + n * 0.03, n * y + n * 0.03], fill=C["gold_pale"] + (255,))
    return orn.premul_resize(img, (int(s), int(s)))


def _mask_outline(img, m, color, px):
    edge = m.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(int(px) | 1))
    img.alpha_composite(orn.fill_mask(edge, Image.new("RGB", m.size, color)))


def _capsule(d, p0, p1, w, fill=255):
    d.line([p0, p1], fill=fill, width=int(w))
    for (x, y) in (p0, p1):
        d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=fill)


def icon_worshipper(s, u):
    """A worshipper in sujood (prostration) on a prayer rug, side view: worship / عیبادەت."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    w = max(1, int(3 * u * SS))
    rug = [(n * 0.06, n * 0.86), (n * 0.94, n * 0.86), (n * 0.88, n * 0.79), (n * 0.12, n * 0.79)]
    d.polygon(rug, fill=(140, 30, 30, 255), outline=C["gold"] + (255,))
    d.line([(n * 0.15, n * 0.825), (n * 0.85, n * 0.825)], fill=C["gold"] + (255,), width=w)
    for k in range(8):
        x = n * (0.10 + k * 0.115)
        d.line([(x, n * 0.86), (x - n * 0.01, n * 0.885)], fill=C["gold_pale"] + (255,), width=w)
    m = Image.new("L", (n, n), 0)
    dm = ImageDraw.Draw(m)
    sh, hip, knee, ankle, toe = (0.38, 0.60), (0.68, 0.47), (0.61, 0.745), (0.84, 0.735), (0.885, 0.785)
    P = lambda q: (q[0] * n, q[1] * n)  # noqa: E731
    _capsule(dm, P(sh), P(hip), n * 0.15)
    _capsule(dm, P(hip), P(knee), n * 0.13)
    _capsule(dm, P(knee), P(ankle), n * 0.085)
    _capsule(dm, P(ankle), P(toe), n * 0.05)
    _capsule(dm, P((0.27, 0.70)), P(sh), n * 0.075)                # neck
    hx, hy, hr = n * 0.25, n * 0.71, n * 0.068
    dm.ellipse([hx - hr, hy - hr, hx + hr, hy + hr], fill=255)
    robe = orn.gradient_img(n, n, [(0, (52, 78, 128)), (1, (26, 42, 78))], "v")
    img.alpha_composite(orn.fill_mask(m, robe))
    _mask_outline(img, m, (16, 26, 50), 3 * u * SS)
    # arm: shoulder -> elbow (raised) -> palm flat on the rug beside the head
    am = Image.new("L", (n, n), 0)
    da = ImageDraw.Draw(am)
    _capsule(da, P((0.40, 0.62)), P((0.45, 0.735)), n * 0.06)
    _capsule(da, P((0.45, 0.735)), P((0.33, 0.775)), n * 0.05)
    img.alpha_composite(orn.fill_mask(am, orn.gradient_img(n, n, [(0, (64, 92, 144)), (1, (36, 56, 98))], "v")))
    _mask_outline(img, am, (16, 26, 50), 2 * u * SS)
    d = ImageDraw.Draw(img)
    d.chord([hx - hr * 1.02, hy - hr * 1.02, hx + hr * 1.02, hy + hr * 1.02], 120, 300, fill=(246, 242, 232, 255))  # white cap
    return orn.premul_resize(img, (int(s), int(s)))


def icon_worshippers(s, u):
    """A row of worshippers standing in prayer, seen from behind, facing a mihrab: people worshipping."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    w = max(1, int(3 * u * SS))
    arch = [(n * 0.20, n * 0.80), (n * 0.20, n * 0.38)]
    for t in np.linspace(0, 1, 30):
        a = math.pi * (1 - t)
        arch.append((n * 0.5 + n * 0.30 * math.cos(a), n * 0.38 - n * 0.24 * math.sin(a) ** 0.75))
    arch += [(n * 0.80, n * 0.38), (n * 0.80, n * 0.80)]
    d.polygon(arch, fill=(24, 62, 66, 255), outline=C["gold"] + (255,), width=w * 2)
    d.line([(n * 0.5, n * 0.16), (n * 0.5, n * 0.27)], fill=C["gold"] + (255,), width=w)
    d.polygon([(n * 0.47, n * 0.27), (n * 0.53, n * 0.27), (n * 0.545, n * 0.31), (n * 0.5, n * 0.345), (n * 0.455, n * 0.31)],
              fill=C["gold_light"] + (255,), outline=C["gold_dark"] + (255,))
    img.alpha_composite(orn.glow(int(n * 0.08), (255, 214, 140), 0.6), (int(n * 0.5 - n * 0.16), int(n * 0.31 - n * 0.16)))
    d = ImageDraw.Draw(img)
    d.rectangle([n * 0.04, n * 0.80, n * 0.96, n * 0.92], fill=(140, 30, 30, 255), outline=C["gold"] + (255,), width=w)
    for x in (0.26, 0.50, 0.74):
        cx = n * x
        m = Image.new("L", (n, n), 0)
        dm = ImageDraw.Draw(m)
        dm.polygon([(cx - n * 0.085, n * 0.535), (cx + n * 0.085, n * 0.535), (cx + n * 0.105, n * 0.875), (cx - n * 0.105, n * 0.875)], fill=255)
        dm.ellipse([cx - n * 0.088, n * 0.49, cx + n * 0.088, n * 0.58], fill=255)
        img.alpha_composite(orn.fill_mask(m, orn.gradient_img(n, n, [(0, (250, 247, 238)), (1, (214, 208, 192))], "h")))
        _mask_outline(img, m, (120, 110, 92), 2 * u * SS)
        d = ImageDraw.Draw(img)
        for fx in (-0.035, 0.035):
            d.line([(cx + n * fx, n * 0.60), (cx + n * fx * 1.3, n * 0.86)], fill=(190, 182, 164, 255), width=w)
        hr = n * 0.052
        d.ellipse([cx - hr, n * 0.445 - hr, cx + hr, n * 0.445 + hr], fill=(70, 48, 34, 255))
        d.chord([cx - hr, n * 0.445 - hr, cx + hr, n * 0.445 + hr], 180, 360, fill=(250, 248, 240, 255))
    return orn.premul_resize(img, (int(s), int(s)))



def _arrow(d, p0, p1, u, n, head=True, fletch=True, shaft=(150, 104, 56), feather=(176, 40, 32)):
    """An arrow from tail p0 to tip p1 (supersampled draw)."""
    x0, y0 = p0
    x1, y1 = p1
    L = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    px, py = -uy, ux
    w = n * 0.034
    _capsule(d, (x0, y0), (x1 - ux * n * 0.06, y1 - uy * n * 0.06), w, fill=shaft + (255,))
    if head:
        hb, hw = n * 0.15, n * 0.065
        bx, by = x1 - ux * hb, y1 - uy * hb
        d.polygon([(x1, y1), (bx + px * hw, by + py * hw), (bx - ux * hb * 0.15, by - uy * hb * 0.15),
                   (bx - px * hw, by - py * hw)], fill=(206, 212, 222, 255), outline=(80, 86, 98, 255))
    if fletch:
        for k in range(2):
            fx, fy = x0 + ux * n * (0.01 + k * 0.06), y0 + uy * n * (0.01 + k * 0.06)
            for sgn in (1, -1):
                d.polygon([(fx, fy), (fx + ux * n * 0.09, fy + uy * n * 0.09),
                           (fx + ux * n * 0.015 + sgn * px * n * 0.06, fy + uy * n * 0.015 + sgn * py * n * 0.06)],
                          fill=feather + (255,))


def icon_spear(s, u):
    """A spear (رمح): long wooden shaft, broad leaf-shaped steel head, gold collar."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    a = math.radians(-50)
    ux, uy = math.cos(a), math.sin(a)
    x0, y0 = n * 0.10, n * 0.92
    L = n * 1.08
    x1, y1 = x0 + ux * L, y0 + uy * L
    px, py = -uy, ux
    hb = n * 0.34
    bx, by = x1 - ux * hb, y1 - uy * hb
    _capsule(d, (x0, y0), (bx, by), n * 0.05, fill=(126, 84, 42, 255))
    _capsule(d, (x0 + ux * n * 0.04 + px * n * 0.008, y0 + uy * n * 0.04 + py * n * 0.008), (bx, by), n * 0.016, fill=(172, 122, 68, 255))
    for k in range(3):                                 # leather grip
        gx, gy = x0 + ux * n * (0.30 + 0.04 * k), y0 + uy * n * (0.30 + 0.04 * k)
        _capsule(d, (gx + px * n * 0.03, gy + py * n * 0.03), (gx - px * n * 0.03, gy - py * n * 0.03), n * 0.022, fill=(70, 40, 20, 255))
    leaf = [(x1, y1)]
    for i in range(1, 24):
        f = i / 24
        wdt = n * 0.10 * math.sin(math.pi * f ** 0.8) ** 0.9
        leaf.append((x1 - ux * hb * f + px * wdt, y1 - uy * hb * f + py * wdt))
    leaf.append((bx, by))
    for i in range(23, 0, -1):
        f = i / 24
        wdt = n * 0.10 * math.sin(math.pi * f ** 0.8) ** 0.9
        leaf.append((x1 - ux * hb * f - px * wdt, y1 - uy * hb * f - py * wdt))
    m = Image.new("L", (n, n), 0)
    ImageDraw.Draw(m).polygon(leaf, fill=255)
    img.alpha_composite(orn.fill_mask(m, _steel(n)))
    d = ImageDraw.Draw(img)
    d.polygon(leaf, outline=(70, 76, 88, 255), width=max(1, int(3 * u * SS)))
    d.line([(x1 - ux * n * 0.02, y1 - uy * n * 0.02), (bx, by)], fill=(120, 128, 140, 255), width=max(1, int(3 * u * SS)))
    cx, cy = bx - ux * n * 0.02, by - uy * n * 0.02
    _capsule(d, (cx + px * n * 0.05, cy + py * n * 0.05), (cx - px * n * 0.05, cy - py * n * 0.05), n * 0.05, fill=C["gold"] + (255,))
    _capsule(d, (cx + px * n * 0.04, cy + py * n * 0.04), (cx - px * n * 0.04, cy - py * n * 0.04), n * 0.016, fill=C["gold_dark"] + (255,))
    return orn.premul_resize(img, (int(s), int(s)))


def icon_arrows(s, u):
    """A fan of three arrows (تیر)."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cross = (n * 0.50, n * 0.62)
    for ang in (-112, -90, -68):
        a = math.radians(ang)
        tip = (cross[0] + math.cos(a) * n * 0.52, cross[1] + math.sin(a) * n * 0.52)
        tail = (cross[0] - math.cos(a) * n * 0.36, cross[1] - math.sin(a) * n * 0.36)
        _arrow(d, tail, tip, u, n)
    d.rounded_rectangle([n * 0.40, n * 0.60, n * 0.60, n * 0.67], radius=n * 0.02, fill=C["gold"] + (255,),
                        outline=C["gold_dark"] + (255,), width=max(1, int(2 * u * SS)))
    return orn.premul_resize(img, (int(s), int(s)))


def icon_shield_arrows(s, u):
    """A shield struck by arrows: taking the blows himself (خوە دا بەر)."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    sh = icon_shield(s * 0.86, u)
    sh = sh.resize((int(n * 0.86), int(n * 0.86)), Image.LANCZOS)
    img.alpha_composite(sh, (int(n * 0.07), int(n * 0.11)))
    d = ImageDraw.Draw(img)
    for (tx, ty, ang, ln) in ((0.36, 0.33, -28, 0.46), (0.50, 0.50, 6, 0.40), (0.40, 0.66, 32, 0.44)):
        a = math.radians(ang)                     # direction from the tip back to the tail
        tip = (n * tx, n * ty)
        tail = (tip[0] + math.cos(a) * n * ln, tip[1] + math.sin(a) * n * ln)
        _arrow(d, tail, tip, u, n, head=False)
    return orn.premul_resize(img, (int(s), int(s)))


def icon_thorn(s, u):
    """A thorny branch (ستری)."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pts = [(n * (0.10 + 0.80 * f), n * (0.78 - 0.50 * f + 0.10 * math.sin(math.pi * f * 1.5))) for f in [i / 40 for i in range(41)]]
    stem = (96, 62, 34, 255)
    for k in range(len(pts) - 1):
        wdt = n * (0.040 - 0.022 * k / 40)
        _capsule(d, pts[k], pts[k + 1], wdt, fill=stem)
    rng = [0.12, 0.24, 0.36, 0.48, 0.60, 0.72, 0.84]
    for j, f in enumerate(rng):
        i = int(f * 40)
        (xa, ya), (xb, yb) = pts[i], pts[i + 1]
        L = math.hypot(xb - xa, yb - ya)
        ux, uy = (xb - xa) / L, (yb - ya) / L
        sgn = 1 if j % 2 == 0 else -1
        px, py = -uy * sgn, ux * sgn
        bw = n * 0.03
        tl = n * (0.10 - 0.03 * f)
        d.polygon([(xa - ux * bw, ya - uy * bw), (xa + ux * bw, ya + uy * bw),
                   (xa + px * tl + ux * tl * 0.6, ya + py * tl + uy * tl * 0.6)], fill=(70, 44, 24, 255))
    for f, sgn in ((0.30, 1), (0.66, -1)):
        i = int(f * 40)
        x, y = pts[i]
        lw, lh = n * 0.09, n * 0.04
        lay = Image.new("RGBA", (n, n), (0, 0, 0, 0))
        ImageDraw.Draw(lay).ellipse([x, y - lh, x + 2 * lw, y + lh], fill=(92, 120, 60, 255))
        img.alpha_composite(lay.rotate(35 * sgn, center=(x, y), resample=Image.BICUBIC))
    return orn.premul_resize(img, (int(s), int(s)))


def icon_red_line(s, u):
    """A bold red-ink line (خەتا سۆر): one reed-pen stroke, tapered, with dry-brush streaks at the tail."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    rng = np.random.default_rng(11)
    m = Image.new("L", (n, n), 0)
    d = ImageDraw.Draw(m)
    x0, x1, yc = n * 0.08, n * 0.92, n * 0.50
    N = 80
    for i in range(N):
        f = i / (N - 1)
        x = x0 + (x1 - x0) * f
        y = yc - n * 0.05 * (f - 0.5) + n * 0.012 * math.sin(f * 6.0)
        wdt = n * 0.12 * min(1.0, f / 0.06) * (1.0 - 0.55 * max(0.0, (f - 0.75) / 0.25))
        d.ellipse([x - wdt * 0.55, y - wdt / 2, x + wdt * 0.55, y + wdt / 2], fill=255)
    a = np.asarray(m).astype(np.float32)
    xs = np.arange(n)[None, :] / n
    streak = (rng.random((n, 1)) > 0.35).astype(np.float32)
    streak = np.asarray(Image.fromarray((streak * 255).astype(np.uint8)).resize((1, n))).astype(np.float32) / 255
    tail = np.clip((xs - 0.72) / 0.2, 0, 1)
    a = a * (1 - tail * (1 - streak))
    m = Image.fromarray(a.clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(n * 0.002))
    img.alpha_composite(orn.fill_mask(m, orn.gradient_img(n, n, [(0, (196, 40, 30)), (1, (150, 22, 20))], "v")))
    d = ImageDraw.Draw(img)
    for _ in range(7):
        r = n * rng.uniform(0.006, 0.016)
        x, y = n * rng.uniform(0.12, 0.88), n * (0.50 + rng.choice([-1, 1]) * rng.uniform(0.09, 0.16))
        d.ellipse([x - r, y - r, x + r, y + r], fill=(170, 30, 24, 230))
    return orn.premul_resize(img, (int(s), int(s)))


def icon_purse(s, u):
    """A money pouch with gold coins spilling out: generosity (مەرد / الجود)."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    w = max(1, int(2 * u * SS))
    cx = n * 0.56
    m = Image.new("L", (n, n), 0)
    dm = ImageDraw.Draw(m)
    dm.ellipse([cx - n * 0.27, n * 0.38, cx + n * 0.27, n * 0.88], fill=255)            # belly
    dm.polygon([(cx - n * 0.12, n * 0.42), (cx - n * 0.07, n * 0.30), (cx + n * 0.07, n * 0.30), (cx + n * 0.12, n * 0.42)], fill=255)
    top = []                                                                          # frilled mouth
    for i in range(41):
        f = i / 40
        ang = math.pi * (1 + f)
        rr = n * (0.17 + 0.018 * math.sin(f * math.pi * 7))
        top.append((cx + rr * math.cos(ang), n * 0.27 + rr * 0.55 * math.sin(ang)))
    dm.polygon(top + [(cx + n * 0.08, n * 0.31), (cx - n * 0.08, n * 0.31)], fill=255)
    tex = orn.gradient_img(n, n, [(0, (150, 108, 62)), (0.6, (120, 82, 44)), (1, (84, 56, 30))], "v")
    img.alpha_composite(orn.fill_mask(m, tex))
    _mask_outline(img, m, (64, 40, 20), 3 * u * SS)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([cx - n * 0.11, n * 0.30, cx + n * 0.11, n * 0.35], radius=n * 0.02, fill=C["gold"] + (255,),
                        outline=C["gold_dark"] + (255,), width=w)                     # gold tie
    d.line([(cx + n * 0.08, n * 0.34), (cx + n * 0.15, n * 0.44)], fill=C["gold"] + (255,), width=max(1, int(6 * u * SS)))
    d.polygon(orn.star_pts(cx, n * 0.63, n * 0.10, n * 0.075, 8, rot=math.pi / 8), fill=C["gold"] + (255,))
    d.polygon(orn.star_pts(cx, n * 0.63, n * 0.06, n * 0.045, 8, rot=math.pi / 8), fill=(110, 76, 40, 255))

    def coin(fx, fy, sc=1.0):
        r = n * 0.058 * sc
        x, y = n * fx, n * fy
        d.ellipse([x - r, y - r * 0.8, x + r, y + r * 0.8], fill=C["gold"] + (255,), outline=C["gold_dark"] + (255,), width=w)
        d.ellipse([x - r * 0.6, y - r * 0.48, x + r * 0.6, y + r * 0.48], outline=C["gold_pale"] + (255,), width=w)
    for (fx, fy) in ((0.14, 0.88), (0.25, 0.90), (0.36, 0.91), (0.19, 0.82), (0.30, 0.84), (0.24, 0.76),
                     (0.77, 0.91), (0.87, 0.89)):
        coin(fx, fy)
    for (fx, fy, sc) in ((0.40, 0.18, 0.8), (0.30, 0.30, 0.85), (0.22, 0.45, 0.9), (0.17, 0.60, 0.95)):
        coin(fx, fy, sc)
    return orn.premul_resize(img, (int(s), int(s)))


def icon_medal(s, u):
    """A gold star medal on a ribbon: a great virtue / merit (منقەبە)."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    w = max(1, int(3 * u * SS))
    for side, col in ((-1, (150, 32, 30)), (1, (28, 64, 120))):
        strap = [(n * (0.5 + side * 0.22), n * 0.06), (n * (0.5 + side * 0.08), n * 0.06),
                 (n * (0.5 - side * 0.04), n * 0.44), (n * (0.5 + side * 0.10), n * 0.44)]
        d.polygon(strap, fill=col + (255,), outline=C["gold_dark"] + (255,))
        d.line([strap[0], strap[3]], fill=C["gold"] + (255,), width=w)
    d.rounded_rectangle([n * 0.36, n * 0.40, n * 0.64, n * 0.47], radius=n * 0.02, fill=C["gold"] + (255,), outline=C["gold_dark"] + (255,), width=w)
    cx, cy = n * 0.5, n * 0.66
    m = Image.new("L", (n, n), 0)
    ImageDraw.Draw(m).polygon(orn.star_pts(cx, cy, n * 0.27, n * 0.205, 8, rot=math.pi / 8), fill=255)
    img.alpha_composite(orn.fill_mask(m, orn.gold_fill(n, n, radial=True)))
    d = ImageDraw.Draw(img)
    d.polygon(orn.star_pts(cx, cy, n * 0.27, n * 0.205, 8, rot=math.pi / 8), outline=C["gold_dark"] + (255,), width=w)
    r = n * 0.15
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(26, 46, 92, 255), outline=C["gold_dark"] + (255,), width=w)
    d.ellipse([cx - r * 0.86, cy - r * 0.86, cx + r * 0.86, cy + r * 0.86], outline=C["gold"] + (255,), width=w)
    d.polygon(orn.star_pts(cx, cy, r * 0.62, r * 0.28, 8), fill=C["gold_light"] + (255,))
    return orn.premul_resize(img, (int(s), int(s)))


def icon_mosque(s, u):
    """A mosque (gold dome, crescent, minaret): becoming Muslim / Islam."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    w = max(1, int(3 * u * SS))
    stone, stone_d, edge = (222, 198, 154, 255), (186, 156, 108, 255), (110, 80, 44, 255)
    # minaret
    d.rectangle([n * 0.15, n * 0.30, n * 0.25, n * 0.86], fill=stone, outline=edge, width=w)
    d.rectangle([n * 0.125, n * 0.40, n * 0.275, n * 0.44], fill=C["gold"] + (255,), outline=edge, width=w)
    d.polygon([(n * 0.15, n * 0.30), (n * 0.25, n * 0.30), (n * 0.20, n * 0.16)], fill=C["gold"] + (255,), outline=edge)
    d.line([(n * 0.20, n * 0.16), (n * 0.20, n * 0.11)], fill=edge, width=w)
    for y in (0.52, 0.66):
        d.rounded_rectangle([n * 0.18, n * y, n * 0.22, n * (y + 0.07)], radius=n * 0.02, fill=(40, 58, 92, 255))
    # hall
    d.rectangle([n * 0.30, n * 0.52, n * 0.86, n * 0.86], fill=stone, outline=edge, width=w)
    d.rectangle([n * 0.30, n * 0.52, n * 0.86, n * 0.56], fill=stone_d, outline=edge, width=w)
    # dome (onion) on a drum
    d.rectangle([n * 0.40, n * 0.46, n * 0.76, n * 0.53], fill=stone_d, outline=edge, width=w)
    cx = n * 0.58
    dm = Image.new("L", (n, n), 0)
    pts = [(cx - n * 0.19, n * 0.47)]
    for t in np.linspace(0, 1, 50):
        a = math.pi * t
        pts.append((cx - n * 0.19 * math.cos(a), n * 0.47 - n * 0.22 * math.sin(a)))
    pts.append((cx + n * 0.19, n * 0.47))
    ImageDraw.Draw(dm).polygon(pts, fill=255)
    ImageDraw.Draw(dm).polygon([(cx - n * 0.05, n * 0.27), (cx, n * 0.19), (cx + n * 0.05, n * 0.27)], fill=255)
    img.alpha_composite(orn.fill_mask(dm, orn.gold_fill(n, n, radial=True)))
    _mask_outline(img, dm, (120, 84, 30), 2 * u * SS)
    d = ImageDraw.Draw(img)
    # crescent finial
    d.line([(cx, n * 0.19), (cx, n * 0.14)], fill=edge, width=w)
    r = n * 0.04
    cm = Image.new("L", (n, n), 0)
    dc = ImageDraw.Draw(cm)
    dc.ellipse([cx - r, n * 0.10 - r, cx + r, n * 0.10 + r], fill=255)
    dc.ellipse([cx - r * 0.55, n * 0.10 - r * 1.15, cx + r * 1.35, n * 0.10 + r * 0.75], fill=0)
    img.alpha_composite(orn.fill_mask(cm, Image.new("RGB", (n, n), C["gold"])))
    d = ImageDraw.Draw(img)
    # arched door and windows
    door = [(n * 0.52, n * 0.86), (n * 0.52, n * 0.70)]
    for t in np.linspace(0, 1, 20):
        a = math.pi * (1 - t)
        door.append((n * 0.58 + n * 0.06 * math.cos(a), n * 0.70 - n * 0.07 * math.sin(a) ** 0.7))
    door += [(n * 0.64, n * 0.70), (n * 0.64, n * 0.86)]
    d.polygon(door, fill=(40, 58, 92, 255), outline=C["gold"] + (255,))
    for x in (0.37, 0.79):
        d.rounded_rectangle([n * (x - 0.035), n * 0.63, n * (x + 0.035), n * 0.76], radius=n * 0.03, fill=(40, 58, 92, 255))
    return orn.premul_resize(img, (int(s), int(s)))


def _door_frame(n, w):
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    stone, edge = (214, 190, 146, 255), (112, 84, 50, 255)
    outer = [(n * 0.18, n * 0.90), (n * 0.18, n * 0.36)]
    inner = [(n * 0.27, n * 0.90), (n * 0.27, n * 0.40)]
    for t in np.linspace(0, 1, 40):
        a = math.pi * (1 - t)
        outer.append((n * 0.5 + n * 0.32 * math.cos(a), n * 0.36 - n * 0.26 * math.sin(a)))
        inner.append((n * 0.5 + n * 0.23 * math.cos(a), n * 0.40 - n * 0.20 * math.sin(a)))
    outer += [(n * 0.82, n * 0.36), (n * 0.82, n * 0.90)]
    inner += [(n * 0.73, n * 0.40), (n * 0.73, n * 0.90)]
    d.polygon(outer, fill=stone, outline=edge, width=w)
    for k in range(9):                                       # voussoir joints
        a = math.pi * (k + 0.5) / 9
        d.line([(n * 0.5 + n * 0.23 * math.cos(a), n * 0.40 - n * 0.20 * math.sin(a)),
                (n * 0.5 + n * 0.32 * math.cos(a), n * 0.36 - n * 0.26 * math.sin(a))], fill=edge, width=max(1, w // 2))
    d.rectangle([n * 0.12, n * 0.89, n * 0.88, n * 0.93], fill=(170, 144, 100, 255), outline=edge, width=w)
    return img, inner


def icon_door_closed(s, u):
    """An old arched wooden door, shut with a padlock: hiding / fear (ڤەشارتن)."""
    n = int(s * SS)
    w = max(1, int(3 * u * SS))
    img, inner = _door_frame(n, w)
    m = Image.new("L", (n, n), 0)
    ImageDraw.Draw(m).polygon(inner, fill=255)
    img.alpha_composite(orn.fill_mask(m, orn.gradient_img(n, n, [(0, (124, 78, 40)), (1, (82, 50, 24))], "h")))
    d = ImageDraw.Draw(img)
    iron = (52, 44, 40, 255)
    for x in (0.38, 0.62):
        d.line([(n * x, n * 0.30), (n * x, n * 0.89)], fill=(70, 42, 20, 255), width=w)
    d.line([(n * 0.5, n * 0.20), (n * 0.5, n * 0.89)], fill=(40, 24, 12, 255), width=w * 2)
    for y in (0.46, 0.76):
        d.rectangle([n * 0.27, n * y, n * 0.73, n * (y + 0.025)], fill=iron)
        for x in np.linspace(0.30, 0.70, 7):
            r = n * 0.012
            d.ellipse([n * x - r, n * (y + 0.0125) - r, n * x + r, n * (y + 0.0125) + r], fill=(150, 140, 128, 255))
    # padlock across the two leaves
    cx, cy = n * 0.5, n * 0.63
    d.arc([cx - n * 0.06, cy - n * 0.13, cx + n * 0.06, cy - n * 0.01], 180, 360, fill=(120, 124, 132, 255), width=w * 3)
    d.line([(cx - n * 0.06, cy - n * 0.07), (cx - n * 0.06, cy - n * 0.02)], fill=(120, 124, 132, 255), width=w * 3)
    d.line([(cx + n * 0.06, cy - n * 0.07), (cx + n * 0.06, cy - n * 0.02)], fill=(120, 124, 132, 255), width=w * 3)
    d.rounded_rectangle([cx - n * 0.085, cy - n * 0.03, cx + n * 0.085, cy + n * 0.10], radius=n * 0.02,
                        fill=C["gold"] + (255,), outline=C["gold_dark"] + (255,), width=w)
    d.ellipse([cx - n * 0.016, cy + n * 0.01, cx + n * 0.016, cy + n * 0.043], fill=(40, 30, 20, 255))
    d.polygon([(cx - n * 0.008, cy + n * 0.035), (cx + n * 0.008, cy + n * 0.035), (cx, cy + n * 0.07)], fill=(40, 30, 20, 255))
    return orn.premul_resize(img, (int(s), int(s)))


def icon_door_open(s, u):
    """The same arched door thrown open, light pouring out: openness / strength (ئاشکرایی)."""
    n = int(s * SS)
    w = max(1, int(3 * u * SS))
    img, inner = _door_frame(n, w)
    m = Image.new("L", (n, n), 0)
    ImageDraw.Draw(m).polygon(inner, fill=255)
    light = orn.gradient_img(n, n, [(0, (255, 250, 226)), (0.6, (255, 226, 150)), (1, (244, 190, 96))], "v")
    img.alpha_composite(orn.fill_mask(m, light))
    # light spilling onto the floor
    fl = Image.new("L", (n, n), 0)
    ImageDraw.Draw(fl).polygon([(n * 0.27, n * 0.90), (n * 0.73, n * 0.90), (n * 0.98, n * 0.99), (n * 0.02, n * 0.99)], fill=150)
    img.alpha_composite(orn.fill_mask(fl.filter(ImageFilter.GaussianBlur(n * 0.01)), Image.new("RGB", (n, n), (255, 222, 140))))
    rays = Image.new("L", (n, n), 0)
    dr = ImageDraw.Draw(rays)
    for k in range(9):
        a = math.pi * (0.12 + 0.76 * k / 8)
        dr.line([(n * 0.5, n * 0.55), (n * 0.5 + n * 0.5 * math.cos(a), n * 0.55 - n * 0.5 * math.sin(a))], fill=90, width=max(1, int(n * 0.012)))
    rays = Image.composite(Image.new("L", (n, n), 0), rays, m)       # rays only outside the doorway
    img.alpha_composite(orn.fill_mask(rays.filter(ImageFilter.GaussianBlur(n * 0.006)), Image.new("RGB", (n, n), (240, 190, 90))))
    d = ImageDraw.Draw(img)
    # two leaves swung open (seen edge-on, narrow, at the jambs)
    for side in (-1, 1):
        jx = n * (0.5 + side * 0.23)
        leaf = [(jx, n * 0.89), (jx, n * 0.36), (jx - side * n * 0.075, n * 0.42), (jx - side * n * 0.075, n * 0.95)]
        d.polygon(leaf, fill=(112, 70, 34, 255), outline=(60, 36, 16, 255))
        for y in (0.52, 0.80):
            d.line([(jx, n * y), (jx - side * n * 0.075, n * (y + 0.04))], fill=(52, 44, 40, 255), width=w * 2)
    return orn.premul_resize(img, (int(s), int(s)))


def icon_arm(s, u):
    """A flexed arm in a sleeve: strength (قووەت / هێز)."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    m = Image.new("L", (n, n), 0)
    dm = ImageDraw.Draw(m)
    _capsule(dm, (n * 0.22, n * 0.72), (n * 0.64, n * 0.72), n * 0.17)          # upper arm
    dm.ellipse([n * 0.30, n * 0.50, n * 0.62, n * 0.76], fill=255)              # biceps
    _capsule(dm, (n * 0.66, n * 0.70), (n * 0.63, n * 0.36), n * 0.15)          # forearm
    dm.rounded_rectangle([n * 0.50, n * 0.16, n * 0.76, n * 0.40], radius=n * 0.08, fill=255)   # fist
    skin = orn.gradient_img(n, n, [(0, (236, 192, 150)), (1, (196, 140, 98))], "v")
    img.alpha_composite(orn.fill_mask(m, skin))
    _mask_outline(img, m, (120, 74, 44), 3 * u * SS)
    d = ImageDraw.Draw(img)
    w = max(1, int(3 * u * SS))
    for k in range(3):                                                          # fingers
        y = n * (0.22 + k * 0.055)
        d.arc([n * 0.47, y - n * 0.03, n * 0.60, y + n * 0.03], 270, 90, fill=(140, 90, 56, 255), width=w)
    d.arc([n * 0.36, n * 0.53, n * 0.58, n * 0.70], 200, 330, fill=(250, 214, 176, 255), width=w * 2)   # highlight
    # sleeve with a gold cuff
    d.rounded_rectangle([n * 0.06, n * 0.58, n * 0.30, n * 0.86], radius=n * 0.04, fill=(34, 56, 104, 255), outline=(16, 26, 50, 255), width=w)
    d.rectangle([n * 0.26, n * 0.58, n * 0.31, n * 0.86], fill=C["gold"] + (255,), outline=C["gold_dark"] + (255,), width=w)
    return orn.premul_resize(img, (int(s), int(s)))


def icon_kisra(s, u):
    """Taq Kasra (ئیوانا کسرا), the great arch of the Persian palace at Ctesiphon: the Persian state."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    w = max(1, int(3 * u * SS))
    edge = (104, 66, 34, 255)
    brick = orn.gradient_img(n, n, [(0, (222, 182, 128)), (1, (176, 128, 78))], "v")
    m = Image.new("L", (n, n), 0)
    dm = ImageDraw.Draw(m)
    dm.rectangle([n * 0.05, n * 0.40, n * 0.95, n * 0.86], fill=255)                 # wings
    vault = []
    for t in np.linspace(-1, 1, 60):                                                   # parabolic vault
        vault.append((n * 0.5 + t * n * 0.22, n * 0.15 + (t * t) * n * 0.71))
    dm.polygon(vault + [(n * 0.72, n * 0.86), (n * 0.28, n * 0.86)], fill=255)
    img.alpha_composite(orn.fill_mask(m, brick))
    _mask_outline(img, m, (104, 66, 34), 3 * u * SS)
    d = ImageDraw.Draw(img)
    # tiers of blind arches on the wings
    for row, (y0, y1) in enumerate(((0.44, 0.56), (0.59, 0.71), (0.74, 0.86))):
        for side in (-1, 1):
            for k in range(3):
                cx = n * (0.5 + side * (0.30 + k * 0.06))
                hw = n * 0.022
                arch = [(cx - hw, n * y1), (cx - hw, n * (y0 + 0.03))]
                for t in np.linspace(0, 1, 12):
                    a = math.pi * (1 - t)
                    arch.append((cx + hw * math.cos(a), n * (y0 + 0.03) - n * 0.03 * math.sin(a)))
                arch += [(cx + hw, n * (y0 + 0.03)), (cx + hw, n * y1)]
                d.polygon(arch, fill=(150, 104, 60, 255) if row else (162, 116, 70, 255), outline=edge)
        d.line([(n * 0.05, n * (y0 - 0.015)), (n * 0.28, n * (y0 - 0.015))], fill=edge, width=w)
        d.line([(n * 0.72, n * (y0 - 0.015)), (n * 0.95, n * (y0 - 0.015))], fill=edge, width=w)
    # the dark hall inside the vault
    inner = [(n * 0.5 + t * n * 0.16, n * 0.24 + (t * t) * n * 0.62) for t in np.linspace(-1, 1, 50)]
    d.polygon(inner, fill=(46, 30, 22, 255), outline=edge)
    for k in range(10):                                                                # brick courses of the vault ring
        t = -1 + 2 * (k + 0.5) / 10
        x_o, y_o = n * 0.5 + t * n * 0.22, n * 0.15 + t * t * n * 0.71
        x_i, y_i = n * 0.5 + t * n * 0.16, n * 0.24 + t * t * n * 0.62
        d.line([(x_i, y_i), (x_o, y_o)], fill=(150, 104, 60, 255), width=max(1, w // 2))
    d.rectangle([n * 0.03, n * 0.86, n * 0.97, n * 0.90], fill=(150, 116, 74, 255), outline=edge, width=w)
    return orn.premul_resize(img, (int(s), int(s)))


def icon_rome(s, u):
    """A Roman temple front (pediment, marble columns, steps): the Roman state."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    w = max(1, int(3 * u * SS))
    edge = (84, 90, 104, 255)
    marble = (226, 228, 232, 255)
    d.rectangle([n * 0.16, n * 0.40, n * 0.84, n * 0.78], fill=(96, 104, 122, 255))      # shadowed hall
    d.polygon([(n * 0.10, n * 0.33), (n * 0.50, n * 0.12), (n * 0.90, n * 0.33)], fill=marble, outline=edge, width=w)
    d.polygon([(n * 0.20, n * 0.305), (n * 0.50, n * 0.155), (n * 0.80, n * 0.305)], outline=(150, 156, 168, 255), width=w)
    r = n * 0.045                                                                         # gold laurel wreath
    d.arc([n * 0.5 - r, n * 0.245 - r, n * 0.5 + r, n * 0.245 + r], 110, 430, fill=C["gold"] + (255,), width=w * 2)
    d.rectangle([n * 0.09, n * 0.33, n * 0.91, n * 0.40], fill=marble, outline=edge, width=w)
    d.line([(n * 0.09, n * 0.365), (n * 0.91, n * 0.365)], fill=(170, 176, 188, 255), width=max(1, w // 2))
    for k in range(6):
        cx = n * (0.20 + k * 0.12)
        hw = n * 0.034
        d.rectangle([cx - hw * 1.3, n * 0.40, cx + hw * 1.3, n * 0.43], fill=marble, outline=edge, width=max(1, w // 2))
        d.rectangle([cx - hw, n * 0.43, cx + hw, n * 0.76], fill=marble, outline=edge, width=max(1, w // 2))
        for f in (-0.5, 0.0, 0.5):
            d.line([(cx + hw * f, n * 0.45), (cx + hw * f, n * 0.74)], fill=(176, 182, 194, 255), width=max(1, w // 2))
        d.rectangle([cx - hw * 1.3, n * 0.76, cx + hw * 1.3, n * 0.78], fill=marble, outline=edge, width=max(1, w // 2))
    for k, (x0, x1) in enumerate(((0.10, 0.90), (0.07, 0.93), (0.04, 0.96))):
        y = n * (0.78 + k * 0.035)
        d.rectangle([n * x0, y, n * x1, y + n * 0.035], fill=(210 - k * 12, 212 - k * 12, 218 - k * 12, 255), outline=edge, width=max(1, w // 2))
    return orn.premul_resize(img, (int(s), int(s)))


def icon_kaaba(s, u):
    """The Kaaba in three-quarter view: black kiswa, gold belt and gold door (کەعبە)."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    w = max(1, int(3 * u * SS))
    P = lambda x, y: (n * x, n * y)
    # marble floor shadow
    sh = Image.new("L", (n, n), 0)
    ImageDraw.Draw(sh).ellipse([n * 0.04, n * 0.80, n * 0.96, n * 0.98], fill=120)
    img.alpha_composite(orn.fill_mask(sh.filter(ImageFilter.GaussianBlur(n * 0.02)), Image.new("RGB", (n, n), (90, 70, 50))))
    A, B, Cc, D = (0.12, 0.30), (0.52, 0.38), (0.88, 0.28), (0.48, 0.21)    # top: front-left, front, right, back
    hgt = 0.52
    left = [P(*A), P(*B), P(B[0], B[1] + hgt), P(A[0], A[1] + hgt)]
    right = [P(*B), P(*Cc), P(Cc[0], Cc[1] + hgt), P(B[0], B[1] + hgt)]
    top = [P(*A), P(*D), P(*Cc), P(*B)]
    d.polygon(left, fill=(36, 33, 36, 255))
    d.polygon(right, fill=(20, 18, 21, 255))
    d.polygon(top, fill=(70, 64, 66, 255))
    # faint woven pattern on the kiswa
    for k in range(1, 8):
        f = k / 8
        d.line([P(A[0] + (B[0] - A[0]) * f, A[1] + (B[1] - A[1]) * f + 0.20),
                P(A[0] + (B[0] - A[0]) * f, A[1] + (B[1] - A[1]) * f + hgt - 0.02)], fill=(46, 42, 46, 255), width=max(1, w // 2))
        d.line([P(B[0] + (Cc[0] - B[0]) * f, B[1] + (Cc[1] - B[1]) * f + 0.20),
                P(B[0] + (Cc[0] - B[0]) * f, B[1] + (Cc[1] - B[1]) * f + hgt - 0.02)], fill=(30, 28, 32, 255), width=max(1, w // 2))

    def band(p0, p1, y0, y1, col):
        d.polygon([P(p0[0], p0[1] + y0), P(p1[0], p1[1] + y0), P(p1[0], p1[1] + y1), P(p0[0], p0[1] + y1)], fill=col)
    for (p0, p1) in ((A, B), (B, Cc)):
        band(p0, p1, 0.085, 0.155, C["gold"] + (255,))
        band(p0, p1, 0.085, 0.095, C["gold_light"] + (255,))
        band(p0, p1, 0.145, 0.155, C["gold_dark"] + (255,))
        for k in range(12):                                   # calligraphy flecks in the belt
            f = (k + 0.5) / 12
            x = p0[0] + (p1[0] - p0[0]) * f
            y = p0[1] + (p1[1] - p0[1]) * f + 0.12
            d.line([P(x - 0.012, y + 0.008), P(x + 0.012, y - 0.008)], fill=C["gold_dark"] + (255,), width=max(1, w))
    # the gold door, raised, on the right face
    def rp(f, y):                                             # a point on the right face: f along, y below the top edge
        return P(B[0] + (Cc[0] - B[0]) * f, B[1] + (Cc[1] - B[1]) * f + y)
    door = [rp(0.20, 0.25), rp(0.42, 0.25), rp(0.42, 0.45), rp(0.20, 0.45)]
    d.polygon(door, fill=C["gold"] + (255,), outline=C["gold_dark"] + (255,))
    d.polygon([rp(0.24, 0.28), rp(0.38, 0.28), rp(0.38, 0.42), rp(0.24, 0.42)], outline=C["gold_dark"] + (255,))
    d.line([rp(0.31, 0.28), rp(0.31, 0.42)], fill=C["gold_dark"] + (255,), width=w)
    # edges
    for poly in (left, right, top):
        d.polygon(poly, outline=(10, 9, 10, 255))
    d.line([P(*B), P(B[0], B[1] + hgt)], fill=(90, 84, 86, 255), width=w)
    d.line([P(*A), P(*B), P(*Cc)], fill=(110, 102, 100, 255), width=w)
    return orn.premul_resize(img, (int(s), int(s)))


def icon_camel(s, u):
    """A camel with a saddle blanket walking over a dune: the hijra (هجرەت)."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    w = max(1, int(3 * u * SS))
    # dune
    dune = Image.new("L", (n, n), 0)
    pts = [(n * x, n * (0.90 - 0.03 * math.sin(math.pi * x))) for x in np.linspace(0, 1, 40)] + [(n, n), (0, n)]
    ImageDraw.Draw(dune).polygon(pts, fill=255)
    img.alpha_composite(orn.fill_mask(dune, orn.gradient_img(n, n, [(0, (232, 200, 140)), (1, (200, 160, 100))], "v")))
    m = Image.new("L", (n, n), 0)
    dm = ImageDraw.Draw(m)
    dm.ellipse([n * 0.30, n * 0.42, n * 0.76, n * 0.66], fill=255)                 # body
    dm.ellipse([n * 0.38, n * 0.26, n * 0.66, n * 0.56], fill=255)                 # hump
    _capsule(dm, (n * 0.33, n * 0.52), (n * 0.23, n * 0.47), n * 0.085)            # neck, low
    _capsule(dm, (n * 0.23, n * 0.47), (n * 0.17, n * 0.30), n * 0.07)             # neck, rising
    dm.ellipse([n * 0.09, n * 0.24, n * 0.22, n * 0.33], fill=255)                 # head
    dm.ellipse([n * 0.05, n * 0.27, n * 0.14, n * 0.34], fill=255)                 # muzzle
    dm.polygon([(n * 0.18, n * 0.25), (n * 0.20, n * 0.20), (n * 0.215, n * 0.26)], fill=255)   # ear
    for (x0, x1) in ((0.37, 0.33), (0.43, 0.46), (0.65, 0.62), (0.71, 0.74)):     # legs, mid-stride
        _capsule(dm, (n * x0, n * 0.60), (n * (x0 + x1) / 2, n * 0.75), n * 0.042)
        _capsule(dm, (n * (x0 + x1) / 2, n * 0.75), (n * x1, n * 0.88), n * 0.034)
    tex = orn.gradient_img(n, n, [(0, (214, 170, 110)), (0.55, (190, 144, 88)), (1, (150, 108, 62))], "v")
    img.alpha_composite(orn.fill_mask(m, tex))
    _mask_outline(img, m, (92, 62, 30), 3 * u * SS)
    d = ImageDraw.Draw(img)
    d.line([(n * 0.76, n * 0.50), (n * 0.80, n * 0.63)], fill=(92, 62, 30, 255), width=w * 2)   # tail
    d.ellipse([n * 0.125, n * 0.265, n * 0.145, n * 0.285], fill=(40, 26, 14, 255))             # eye
    for (x0, x1) in ((0.33, 0.46), (0.62, 0.74)):                                           # hooves
        for x in (x0, x1):
            d.ellipse([n * (x - 0.03), n * 0.875, n * (x + 0.03), n * 0.905], fill=(110, 76, 40, 255))
    # saddle blanket over the hump, gold trim and tassels
    blanket = [(n * 0.40, n * 0.36), (n * 0.64, n * 0.36), (n * 0.68, n * 0.56), (n * 0.36, n * 0.56)]
    d.polygon(blanket, fill=(150, 34, 30, 255), outline=C["gold_dark"] + (255,))
    d.line([(n * 0.36, n * 0.55), (n * 0.68, n * 0.55)], fill=C["gold"] + (255,), width=w * 2)
    d.line([(n * 0.40, n * 0.37), (n * 0.64, n * 0.37)], fill=C["gold"] + (255,), width=w)
    d.polygon(orn.star_pts(n * 0.52, n * 0.46, n * 0.055, n * 0.04, 8, rot=math.pi / 8), fill=C["gold"] + (255,))
    for k in range(7):
        x = n * (0.375 + k * 0.05)
        d.line([(x, n * 0.56), (x, n * 0.60)], fill=C["gold"] + (255,), width=w)
    d.rounded_rectangle([n * 0.44, n * 0.24, n * 0.60, n * 0.32], radius=n * 0.03, fill=(196, 170, 120, 255),
                        outline=(110, 80, 44, 255), width=w)                       # rolled bundle
    d.line([(n * 0.52, n * 0.24), (n * 0.52, n * 0.32)], fill=(110, 80, 44, 255), width=w)
    return orn.premul_resize(img, (int(s), int(s)))


def icon_cushion(s, u):
    """A majlis floor cushion with a bolster and corner tassels: reclining (پالڤەدان)."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    w = max(1, int(3 * u * SS))
    red, red_d, edge = (150, 36, 32, 255), (112, 24, 22, 255), (70, 16, 14, 255)
    # rug under it
    d.rounded_rectangle([n * 0.04, n * 0.78, n * 0.96, n * 0.90], radius=n * 0.02, fill=(40, 58, 96, 255), outline=C["gold_dark"] + (255,), width=w)
    for k in range(9):
        x = n * (0.10 + k * 0.10)
        d.polygon(orn.star_pts(x, n * 0.84, n * 0.022, n * 0.011, 4), fill=C["gold"] + (255,))
    # seat cushion
    d.rounded_rectangle([n * 0.08, n * 0.58, n * 0.92, n * 0.80], radius=n * 0.06, fill=red, outline=edge, width=w)
    d.rounded_rectangle([n * 0.12, n * 0.61, n * 0.88, n * 0.66], radius=n * 0.02, fill=red_d)
    for k in range(7):
        x = n * (0.17 + k * 0.11)
        d.polygon([(x, n * 0.68), (x + n * 0.035, n * 0.72), (x, n * 0.76), (x - n * 0.035, n * 0.72)], fill=C["gold"] + (255,))
    # back cushion leaning on the wall
    d.rounded_rectangle([n * 0.14, n * 0.26, n * 0.86, n * 0.62], radius=n * 0.08, fill=(176, 50, 42, 255), outline=edge, width=w)
    d.rounded_rectangle([n * 0.20, n * 0.32, n * 0.80, n * 0.56], radius=n * 0.05, outline=C["gold"] + (255,), width=w * 2)
    d.polygon(orn.star_pts(n * 0.5, n * 0.44, n * 0.10, n * 0.075, 8, rot=math.pi / 8), fill=C["gold"] + (255,))
    d.polygon(orn.star_pts(n * 0.5, n * 0.44, n * 0.05, n * 0.035, 8, rot=math.pi / 8), fill=red_d)
    # bolster
    d.rounded_rectangle([n * 0.06, n * 0.48, n * 0.30, n * 0.64], radius=n * 0.08, fill=(196, 150, 70, 255), outline=(110, 74, 30, 255), width=w)
    for x in (0.12, 0.18, 0.24):
        d.line([(n * x, n * 0.49), (n * x, n * 0.63)], fill=(150, 104, 40, 255), width=w)
    # tassels
    for (x, y) in ((0.14, 0.26), (0.86, 0.26), (0.08, 0.79), (0.92, 0.79)):
        d.line([(n * x, n * y), (n * x, n * (y + 0.06))], fill=C["gold_dark"] + (255,), width=w)
        d.ellipse([n * (x - 0.02), n * (y + 0.05), n * (x + 0.02), n * (y + 0.09)], fill=C["gold"] + (255,))
    return orn.premul_resize(img, (int(s), int(s)))


def icon_cloak(s, u):
    """An Arab cloak (bisht) with gold-trimmed edges: putting one's clothes in order (خوە تەرتیب کرن)."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    w = max(1, int(3 * u * SS))
    m = Image.new("L", (n, n), 0)
    dm = ImageDraw.Draw(m)
    body = [(n * 0.36, n * 0.12), (n * 0.64, n * 0.12), (n * 0.94, n * 0.40), (n * 0.86, n * 0.48),
            (n * 0.80, n * 0.44), (n * 0.84, n * 0.92), (n * 0.16, n * 0.92), (n * 0.20, n * 0.44),
            (n * 0.14, n * 0.48), (n * 0.06, n * 0.40)]
    dm.polygon(body, fill=255)
    tex = orn.gradient_img(n, n, [(0, (150, 112, 70)), (0.6, (120, 86, 50)), (1, (92, 64, 36))], "v")
    img.alpha_composite(orn.fill_mask(m, tex))
    _mask_outline(img, m, (58, 38, 18), 3 * u * SS)
    d = ImageDraw.Draw(img)
    # white thawb seen in the open front
    d.polygon([(n * 0.44, n * 0.16), (n * 0.56, n * 0.16), (n * 0.60, n * 0.92), (n * 0.40, n * 0.92)], fill=(244, 238, 224, 255),
              outline=(150, 136, 110, 255))
    d.polygon([(n * 0.45, n * 0.16), (n * 0.50, n * 0.26), (n * 0.55, n * 0.16)], fill=(216, 206, 186, 255))
    # gold trim along both front edges and the collar
    for side in (-1, 1):
        pts = [(n * (0.5 + side * 0.07), n * 0.14), (n * (0.5 + side * 0.11), n * 0.92)]
        d.line(pts, fill=C["gold"] + (255,), width=w * 4)
        d.line(pts, fill=C["gold_light"] + (255,), width=max(1, w))
        for k in range(6):
            f = (k + 0.5) / 6
            x = n * (0.5 + side * (0.07 + 0.04 * f))
            y = n * (0.14 + 0.78 * f)
            d.ellipse([x - n * 0.012, y - n * 0.012, x + n * 0.012, y + n * 0.012], fill=C["gold_dark"] + (255,))
    d.line([(n * 0.36, n * 0.12), (n * 0.64, n * 0.12)], fill=C["gold"] + (255,), width=w * 3)
    # sleeve hems
    for (x0, y0, x1, y1) in ((0.06, 0.40, 0.14, 0.48), (0.94, 0.40, 0.86, 0.48)):
        d.line([(n * x0, n * y0), (n * x1, n * y1)], fill=C["gold"] + (255,), width=w * 3)
    # folds
    for x in (0.28, 0.72):
        d.line([(n * x, n * 0.50), (n * (x + (0.03 if x > 0.5 else -0.03)), n * 0.90)], fill=(84, 58, 32, 255), width=w)
    return orn.premul_resize(img, (int(s), int(s)))


def icon_cave(s, u):
    """A rocky mountain with a dark cave mouth under a gold crescent: the cave (غار).
    Only the place: never draw the Prophet ﷺ or a companion inside it."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    w = max(1, int(3 * u * SS))
    rng = np.random.default_rng(7)
    # sand at the foot
    sand = Image.new("L", (n, n), 0)     # a mound, not a full-width strip: it must fit inside round medallions
    ImageDraw.Draw(sand).ellipse([n * 0.02, n * 0.80, n * 0.98, n * 0.94], fill=255)
    img.alpha_composite(orn.fill_mask(sand, orn.gradient_img(n, n, [(0, (234, 204, 146)), (1, (204, 164, 104))], "v")))
    # the mountain: an uneven rocky ridge
    ridge = [(0.03, 0.88), (0.10, 0.62), (0.18, 0.54), (0.24, 0.40), (0.33, 0.33), (0.40, 0.22), (0.47, 0.18),
             (0.55, 0.24), (0.62, 0.21), (0.70, 0.32), (0.78, 0.38), (0.84, 0.52), (0.91, 0.60), (0.97, 0.88)]
    m = Image.new("L", (n, n), 0)
    ImageDraw.Draw(m).polygon([(n * x, n * y) for x, y in ridge], fill=255)
    rock = orn.gradient_img(n, n, [(0, (196, 146, 96)), (0.55, (158, 108, 66)), (1, (118, 78, 46))], "v")
    img.alpha_composite(orn.fill_mask(m, rock))
    d = ImageDraw.Draw(img)
    # lit faces and strata cracks
    for poly in ([(0.40, 0.22), (0.47, 0.18), (0.50, 0.34), (0.42, 0.40)],
                 [(0.18, 0.54), (0.24, 0.40), (0.30, 0.52), (0.22, 0.62)],
                 [(0.62, 0.21), (0.70, 0.32), (0.66, 0.40), (0.60, 0.33)]):
        d.polygon([(n * x, n * y) for x, y in poly], fill=(214, 170, 116, 255))
    cracks = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    dk = ImageDraw.Draw(cracks)
    for k in range(9):
        x0 = rng.uniform(0.12, 0.82); y0 = rng.uniform(0.34, 0.80); L = rng.uniform(0.06, 0.14)
        dk.line([(n * x0, n * y0), (n * (x0 + L), n * (y0 + rng.uniform(-0.02, 0.03)))], fill=(108, 70, 40, 255), width=w)
    cracks.putalpha(Image.fromarray(np.minimum(np.asarray(cracks.getchannel("A")), np.asarray(m))))
    img.alpha_composite(cracks)
    # the cave mouth: an irregular dark arch
    mouth = [(0.34, 0.84), (0.35, 0.70), (0.38, 0.60), (0.43, 0.54), (0.50, 0.52), (0.57, 0.55), (0.62, 0.61),
             (0.65, 0.70), (0.66, 0.84)]
    mm = Image.new("L", (n, n), 0)
    ImageDraw.Draw(mm).polygon([(n * x, n * y) for x, y in mouth], fill=255)
    img.alpha_composite(orn.fill_mask(mm, orn.gradient_img(n, n, [(0, (24, 16, 12)), (1, (58, 38, 26))], "v")))
    _mask_outline(img, mm, (84, 52, 28), 4 * u * SS)
    _mask_outline(img, m, (92, 60, 32), 3 * u * SS)
    d = ImageDraw.Draw(img)
    # boulders at the foot
    for (x, y, r) in ((0.26, 0.84, 0.05), (0.72, 0.85, 0.055), (0.80, 0.87, 0.035), (0.18, 0.87, 0.03)):
        d.ellipse([n * (x - r), n * (y - r * 0.75), n * (x + r), n * (y + r * 0.75)], fill=(150, 104, 64, 255),
                  outline=(92, 60, 32, 255), width=w)
    # gold crescent and star above the peak
    cx, cy, r = n * 0.80, n * 0.14, n * 0.075
    cres = Image.new("L", (n, n), 0)
    dc = ImageDraw.Draw(cres)
    dc.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    dc.ellipse([cx - r * 0.55, cy - r * 1.05, cx + r * 1.25, cy + r * 0.75], fill=0)
    img.alpha_composite(orn.fill_mask(cres, Image.new("RGB", (n, n), C["gold"])))
    ImageDraw.Draw(img).polygon(orn.star_pts(n * 0.86, n * 0.27, n * 0.028, n * 0.012, 5), fill=C["gold"] + (255,))
    return orn.premul_resize(img, (int(s), int(s)))


def _tooth_mask(n, cx, top, w, h, ang):
    """One tooth in the familiar tooth-sign shape: a crown with two rounded bumps and two roots."""
    m = Image.new("L", (n * 2, n * 2), 0)            # drawn at 2x, then reduced: smooth edges
    d = ImageDraw.Draw(m)
    X = lambda x: 2 * (cx - w / 2 + w * x)
    Y = lambda y: 2 * (top + h * y)
    d.ellipse([X(0.00), Y(0.00), X(0.56), Y(0.36)], fill=255)
    d.ellipse([X(0.44), Y(0.00), X(1.00), Y(0.36)], fill=255)
    d.rounded_rectangle([X(0.02), Y(0.14), X(0.98), Y(0.60)], radius=2 * w * 0.12, fill=255)
    for side in (0, 1):
        pts = [(0.04, 0.50), (0.46, 0.50), (0.40, 0.78), (0.32, 0.97), (0.22, 1.00), (0.15, 0.94), (0.09, 0.74)]
        if side:
            pts = [(1 - x, y) for x, y in pts]
        d.polygon([(X(x), Y(y)) for x, y in pts], fill=255)
    m = m.resize((n, n), Image.LANCZOS)
    return m.rotate(ang, resample=Image.BICUBIC, center=(cx, top + h / 2))


def icon_teeth(s, u):
    """Two teeth falling out (ددان / ثَنِيَّتَاهُ), drawn as the familiar tooth sign, tilted apart,
    with little fall marks under them. No mouth, no face, no blood."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    w = max(1, int(3 * u * SS))
    enamel = orn.gradient_img(n, n, [(0, (255, 255, 250)), (0.55, (244, 238, 222)), (1, (222, 210, 182))], "h")
    edge = (112, 92, 66)
    for cx, ang, top in ((0.30, 14, 0.20), (0.70, -14, 0.16)):
        tw, h = n * 0.36, n * 0.50
        m = _tooth_mask(n, n * cx, n * top, tw, h, ang)
        img.alpha_composite(orn.fill_mask(m, enamel))
        _mask_outline(img, m, edge, 3.5 * u * SS)
        # a soft shine on the crown
        hl = Image.new("L", (n, n), 0)
        ImageDraw.Draw(hl).ellipse([n * cx - tw * 0.30, n * top + h * 0.08, n * cx - tw * 0.10, n * top + h * 0.40], fill=190)
        hl = hl.rotate(ang, resample=Image.BICUBIC, center=(n * cx, n * top + h / 2))
        img.alpha_composite(orn.fill_mask(hl, Image.new("RGB", (n, n), (255, 255, 255))))
    d = ImageDraw.Draw(img)
    # fall marks: three short gold dashes under each tooth
    for cx in (0.28, 0.72):
        for k, dx in enumerate((-0.07, 0.0, 0.07)):
            y = 0.80 + 0.02 * abs(k - 1)
            d.line([(n * (cx + dx), n * y), (n * (cx + dx * 1.3), n * (y + 0.07))], fill=C["gold_dark"] + (255,), width=w)
    return orn.premul_resize(img, (int(s), int(s)))


def icon_chain_broken(s, u):
    """A chain of gold links broken in the middle: a chain of narration (سەنەد) that is broken /
    weak (مونقەتیع، دەعیف)."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    w = max(1, int(3 * u * SS))
    gold = orn.gradient_img(n, n, [(0, C["gold_pale"]), (0.5, C["gold"]), (1, C["gold_dark"])], "v")

    def link(cx, cy, rx, ry, ang, gap=False):
        m = Image.new("L", (n, n), 0)
        d = ImageDraw.Draw(m)
        t = ry * 0.42
        d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=255)
        d.ellipse([cx - rx + t, cy - ry + t, cx + rx - t, cy + ry - t], fill=0)
        if gap:                                    # the broken link: a wedge cut out of its outer end
            d.polygon([(cx, cy), (cx + rx * 1.3, cy - ry * 0.55), (cx + rx * 1.3, cy + ry * 0.55)], fill=0)
        m = m.rotate(ang, resample=Image.BICUBIC, center=(cx, cy))
        img.alpha_composite(orn.fill_mask(m, gold))
        _mask_outline(img, m, (110, 76, 28), 2.5 * u * SS)

    rx, ry = n * 0.15, n * 0.10
    # left piece (links alternate flat / edge-on), falling slightly down to the break
    link(n * 0.15, n * 0.36, rx, ry, -16)
    link(n * 0.29, n * 0.41, rx * 0.95, ry * 0.42, -16)
    link(n * 0.41, n * 0.47, rx, ry, -16, gap=True)
    # right piece
    link(n * 0.61, n * 0.55, rx, ry, 196, gap=True)
    link(n * 0.73, n * 0.61, rx * 0.95, ry * 0.42, 16)
    link(n * 0.86, n * 0.66, rx, ry, 16)
    # red-ink spark marks at the break
    d = ImageDraw.Draw(img)
    for (a, b) in (((0.51, 0.36), (0.51, 0.27)), ((0.45, 0.39), (0.40, 0.31)), ((0.57, 0.39), (0.62, 0.31)),
                   ((0.51, 0.68), (0.51, 0.77)), ((0.45, 0.65), (0.40, 0.73)), ((0.57, 0.65), (0.62, 0.73))):
        d.line([(n * a[0], n * a[1]), (n * b[0], n * b[1])], fill=(160, 36, 28, 255), width=w)
    return orn.premul_resize(img, (int(s), int(s)))


def icon_books(s, u):
    """A stack of three old bound books with gold bands, and an inkwell with a reed pen: the
    scholars' books (ئیبن کەسیر، دەهەبی…)."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    w = max(1, int(3 * u * SS))
    d = ImageDraw.Draw(img)
    edge = (70, 40, 22, 255)
    books = [((0.12, 0.66, 0.80, 0.82), (128, 38, 30), (88, 24, 20)),     # bottom: red leather
             ((0.17, 0.52, 0.76, 0.66), (30, 58, 108), (18, 36, 72)),      # middle: lapis
             ((0.14, 0.38, 0.72, 0.52), (98, 64, 34), (66, 42, 22))]       # top: brown
    for (x0, y0, x1, y1), col, dark in books:
        X0, Y0, X1, Y1 = n * x0, n * y0, n * x1, n * y1
        # page block showing on the right side
        d.rounded_rectangle([X1 - n * 0.06, Y0 + n * 0.012, X1 + n * 0.012, Y1 - n * 0.012], radius=n * 0.01,
                            fill=(246, 234, 206, 255), outline=edge, width=w)
        for k in range(1, 4):
            yy = Y0 + (Y1 - Y0) * k / 4
            d.line([(X1 - n * 0.05, yy), (X1 + n * 0.004, yy)], fill=(200, 182, 146, 255), width=max(1, w // 2))
        d.rounded_rectangle([X0, Y0, X1 - n * 0.05, Y1], radius=n * 0.02, fill=col + (255,), outline=edge, width=w)
        # spine bands and a gold title cartouche
        for bx in (X0 + n * 0.05, X0 + n * 0.08):
            d.line([(bx, Y0 + w), (bx, Y1 - w)], fill=C["gold"] + (255,), width=w)
        cx, cy = (X0 + X1 - n * 0.05) / 2 + n * 0.03, (Y0 + Y1) / 2
        d.rounded_rectangle([cx - n * 0.10, cy - n * 0.028, cx + n * 0.10, cy + n * 0.028], radius=n * 0.02,
                            fill=dark + (255,), outline=C["gold"] + (255,), width=w)
        d.line([(cx - n * 0.06, cy), (cx + n * 0.06, cy)], fill=C["gold_pale"] + (255,), width=w)
    # inkwell and reed pen on top
    d.rounded_rectangle([n * 0.52, n * 0.27, n * 0.66, n * 0.38], radius=n * 0.03, fill=(40, 34, 30, 255), outline=edge, width=w)
    d.rounded_rectangle([n * 0.555, n * 0.24, n * 0.625, n * 0.28], radius=n * 0.01, fill=C["gold"] + (255,), outline=C["gold_dark"] + (255,), width=w)
    d.line([(n * 0.59, n * 0.27), (n * 0.80, n * 0.08)], fill=(170, 120, 60, 255), width=int(w * 2.2))
    d.line([(n * 0.80, n * 0.08), (n * 0.83, n * 0.05)], fill=(60, 36, 20, 255), width=int(w * 1.4))
    return orn.premul_resize(img, (int(s), int(s)))


def icon_virtues(s, u):
    """An unrolled scroll listing many merits, each line opened by a gold star: «فەدائیلێت وی گەلەکن»
    (his virtues are many)."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    w = max(1, int(3 * u * SS))
    edge = (96, 66, 36, 255)
    # parchment sheet
    d.rectangle([n * 0.22, n * 0.13, n * 0.78, n * 0.87], fill=(244, 230, 196, 255), outline=edge, width=w)
    d.rectangle([n * 0.25, n * 0.16, n * 0.75, n * 0.84], outline=(176, 42, 32, 255), width=max(1, w // 2))
    # wooden rollers with gold knobs, top and bottom
    for y in (0.115, 0.885):
        d.rounded_rectangle([n * 0.17, n * (y - 0.035), n * 0.83, n * (y + 0.035)], radius=n * 0.03,
                            fill=(132, 86, 44, 255), outline=edge, width=w)
        d.line([(n * 0.19, n * (y - 0.012)), (n * 0.81, n * (y - 0.012))], fill=(176, 124, 70, 255), width=w)
        for x in (0.135, 0.865):
            r = n * 0.042
            d.ellipse([n * x - r, n * y - r, n * x + r, n * y + r], fill=C["gold"] + (255,), outline=C["gold_dark"] + (255,), width=w)
    # rows: a gold star (right, where the line starts) and a line of ink writing
    ink = (58, 38, 22, 255)
    for i, y in enumerate((0.27, 0.385, 0.50, 0.615, 0.73)):
        cx, cy = n * 0.67, n * y
        m = Image.new("L", (n, n), 0)
        ImageDraw.Draw(m).polygon(orn.star_pts(cx, cy, n * 0.045, n * 0.022, 8, rot=math.pi / 8), fill=255)
        img.alpha_composite(orn.fill_mask(m, orn.gold_fill(n, n, radial=True)))
        d = ImageDraw.Draw(img)
        d.polygon(orn.star_pts(cx, cy, n * 0.045, n * 0.022, 8, rot=math.pi / 8), outline=C["gold_dark"] + (255,))
        x0, x1 = n * 0.30 + (i % 2) * n * 0.04, n * 0.60
        pts = [(x1 - k * (x1 - x0) / 24, cy + n * 0.012 * math.sin(k * 1.9 + i)) for k in range(25)]
        d.line(pts, fill=ink, width=int(w * 1.3), joint="curve")
        for k in (6, 13, 19):                                  # letter dots
            px, py = pts[k]
            r = w * 0.9
            d.ellipse([px - r, py - n * 0.03 - r, px + r, py - n * 0.03 + r], fill=ink)
    return orn.premul_resize(img, (int(s), int(s)))


ICONS = {"virtues": icon_virtues, "teeth": icon_teeth, "chain_broken": icon_chain_broken, "books": icon_books, "cave": icon_cave, "cushion": icon_cushion, "cloak": icon_cloak, "kaaba": icon_kaaba, "camel": icon_camel, "spear": icon_spear, "arrows": icon_arrows, "shield_arrows": icon_shield_arrows, "thorn": icon_thorn,
         "red_line": icon_red_line, "purse": icon_purse, "kisra": icon_kisra, "rome": icon_rome, "worshipper": icon_worshipper, "worshippers": icon_worshippers, "medal": icon_medal, "mosque": icon_mosque,
         "door_closed": icon_door_closed, "door_open": icon_door_open, "arm": icon_arm, "scale": icon_scale, "prayer_rug": icon_prayer_rug, "crown": icon_crown, "helmet": icon_helmet, "armor": icon_armor, "flag": icon_flag, "swords": icon_swords, "tasbih": icon_tasbih, "heart": icon_heart, "quran": icon_quran, "sun": icon_sun, "moon": icon_moon,
         "shield": icon_shield, "bolt": icon_bolt, "storm": icon_storm, "lantern": icon_lantern,
         "mountain": icon_mountain, "drone": icon_drone, "cannon": icon_cannon}

# subtitles: Noto Sans Arabic Bold, the owner's choice: plain, clear on a phone, and it
# draws every Kurdish letter (ێ ۆ ڕ ڵ ڤ ە) right. Reem Kufi stays for labels and titles.
style.FONTS["sub"] = ("NotoSansArabic-Bold.ttf", None)
style.FONTS["sub_reg"] = ("NotoSansArabic-Medium.ttf", None)
# owner: the tags, titles and labels in the same plain font as the subtitles (not Kufi)
style.FONTS["label"] = ("NotoSansArabic-Medium.ttf", None)
style.FONTS["label_bold"] = ("NotoSansArabic-Bold.ttf", None)
# owner ("هەمی" = all of it): every text on screen in that font; only Qur'an verses keep Amiri Quran
for _r in ("title", "body_bold", "number"):
    style.FONTS[_r] = ("NotoSansArabic-Bold.ttf", None)
for _r in ("title_reg", "body"):
    style.FONTS[_r] = ("NotoSansArabic-Medium.ttf", None)


def make_medal(R, u):
    n = int(2 * R + 8 * u)
    big = Image.new("RGBA", (n * SS, n * SS), (0, 0, 0, 0))
    c = n * SS / 2
    m = Image.new("L", big.size, 0)
    ImageDraw.Draw(m).ellipse([c - R * SS, c - R * SS, c + R * SS, c + R * SS], fill=255)
    big.alpha_composite(orn.fill_mask(m, orn.gold_fill(big.width, big.height, radial=True)))
    d = ImageDraw.Draw(big)
    r2 = R * 0.90 * SS
    d.ellipse([c - r2, c - r2, c + r2, c + r2], fill=(246, 236, 212, 255))
    rng = np.random.default_rng(3)
    for _ in range(int(260 * (R / (250 * u)) ** 2)):
        a, rr = rng.uniform(0, 6.283), r2 * math.sqrt(rng.uniform(0, 0.97))
        x, y = c + rr * math.cos(a), c + rr * math.sin(a)
        dr = 1.6 * u * SS
        d.ellipse([x - dr, y - dr, x + dr, y + dr], fill=(196, 168, 112, 90))
    r3 = R * 0.85 * SS
    d.ellipse([c - r3, c - r3, c + r3, c + r3], outline=C["gold_dark"] + (255,), width=max(1, int(2 * u * SS)))
    return orn.premul_resize(big, (n, n))


class PairScene(A.Ambient):
    """Heading + two labelled icon medallions side by side (first item on the right, RTL)."""
    type = "pair"
    default_bg = "lapis"
    default_transition = "light"

    def prepare(self):
        u = self.u
        dark = self.theme == "dark"
        self.R = R = float(self.spec.get("r", 175)) * u
        self.medal = make_medal(R, u)
        self.medal_sh = S.shadow_sprite(self.medal, 20 * u, 0.6 if dark else 0.35)
        self.items = []
        for it in self.spec.get("items", [])[:2]:
            ic = ICONS[it["icon"]](R * 1.45, u)
            lab = self.block(it.get("label", ""), self.spec.get("label_role", "label_bold"), 64 * u, 440 * u, gold=dark,
                             color=None if dark else C["ink"], max_lines=1, line_h=1.4,
                             glow=(12 * u, (255, 200, 110), 0.3, 0) if dark else None)
            self.items.append((ic, lab))
        hd = self.spec.get("heading")
        self.heading = self.block(hd, "title", float(self.spec.get("heading_size", 120)) * u, 900 * u, gold=dark,
                                  color=None if dark else C["ink"], max_lines=2, line_h=1.4,
                                  glow=(14 * u, (255, 200, 110), 0.35, 0) if dark else None) if hd else None
        self.div = orn.divider(460 * u, u)
        self.halo = orn.glow(int(R * 1.5), (255, 205, 120), 0.4)
        self.prep_row()

    def draw(self, img, t):
        W, H, u = self.W, self.H, self.u
        e = A.env_at(self, t)
        y = H * 0.20
        if self.heading is not None:
            r = self.heading.reveal(ease_io(prog(t, 0.1, 1.0)), soft=80 * u)
            if r is not None:
                place(img, r, W / 2, y)
            place(img, orn.divider_reveal(self.div, ease_out(prog(t, 0.7, 1.2))), W / 2, y + self.heading.h / 2 + 24 * u)
        cy = H * 0.44
        at = self.spec.get("item_at")
        for k, (ic, lab) in enumerate(self.items):
            x = W * (0.71 if k == 0 else 0.29)
            t0 = (float(at[k]) - self.start) if at else 0.5 + 0.45 * k
            p = prog(t, t0, t0 + 0.6)
            s = 0.7 + 0.3 * ease_back(p)
            yy = cy + math.sin(t * 1.3 + k * 1.7) * 5 * u
            if self.theme == "dark":
                place(img, self.halo, x, yy, 1, ease_out(p) * (0.45 + 0.4 * e))
            place(img, self.medal_sh, x + 5 * u, yy + 14 * u, s, ease_out(p) ** 2)
            place(img, self.medal, x, yy, s, ease_out(p))
            pi = prog(t, t0 + 0.25, t0 + 0.8)
            place(img, ic, x, yy, (0.6 + 0.4 * ease_back(pi)) * s, ease_out(pi))
            sa = (self.spec.get("items", [])[k] or {}).get("strike_at")
            if sa is not None:
                ps = ease_out(prog(t, float(sa) - self.start, float(sa) - self.start + 0.3))
                if ps > 0:
                    d = ImageDraw.Draw(img)
                    R = self.R * 0.78
                    x0, y0 = x + R * 0.72, yy - R * 0.72
                    x1, y1 = x0 + (x - R * 0.72 - x0) * ps, y0 + (yy + R * 0.72 - y0) * ps
                    d.line([(x0 + 3 * u, y0 + 5 * u), (x1 + 3 * u, y1 + 5 * u)], fill=(0, 0, 0, 90), width=int(16 * u))
                    d.line([(x0, y0), (x1, y1)], fill=C["rubric"] + (255,), width=int(15 * u))
            r = lab.reveal(ease_io(prog(t, t0 + 0.6, t0 + 1.3)), soft=60 * u)
            if r is not None:
                place(img, r, x, yy + self.R + 30 * u + lab.h / 2)
        self.draw_row(img, t)

    def sfx(self):
        return [(0.0, "paper", 0.6), (0.95, "paper", 0.4)]


S.TYPES["pair"] = PairScene


class IconScene(A.Ambient):
    """A topic the speaker mentions: gold-rimmed medallion with an illustration and a label."""
    type = "icon"
    default_bg = "lapis"
    default_transition = "light"

    def prepare(self):
        u = self.u
        R = float(self.spec.get("r", 250)) * u
        self.R = R
        n = int(2 * R + 8 * u)
        big = Image.new("RGBA", (n * SS, n * SS), (0, 0, 0, 0))
        c = n * SS / 2
        m = Image.new("L", big.size, 0)
        ImageDraw.Draw(m).ellipse([c - R * SS, c - R * SS, c + R * SS, c + R * SS], fill=255)
        big.alpha_composite(orn.fill_mask(m, orn.gold_fill(big.width, big.height, radial=True)))
        d = ImageDraw.Draw(big)
        r2 = R * 0.90 * SS
        d.ellipse([c - r2, c - r2, c + r2, c + r2], fill=(246, 236, 212, 255))
        rng = np.random.default_rng(3)
        for _ in range(260):
            a, rr = rng.uniform(0, 6.283), r2 * math.sqrt(rng.uniform(0, 0.97))
            x, y = c + rr * math.cos(a), c + rr * math.sin(a)
            dr = 1.6 * u * SS
            d.ellipse([x - dr, y - dr, x + dr, y + dr], fill=(196, 168, 112, 90))
        r3 = R * 0.85 * SS
        d.ellipse([c - r3, c - r3, c + r3, c + r3], outline=C["gold_dark"] + (255,), width=max(1, int(2 * u * SS)))
        self.medal = orn.premul_resize(big, (n, n))
        self.medal_sh = S.shadow_sprite(self.medal, 24 * u, 0.6 if self.theme == "dark" else 0.35)
        self.icon = ICONS[self.spec.get("icon", "heart")](R * 1.45, u)
        self.halo = orn.glow(int(R * 1.6), (255, 205, 120), 0.45)
        dark = self.theme == "dark"
        lab = self.spec.get("label", "")
        self.label = self.block(lab, self.spec.get("label_role", "label_bold"), float(self.spec.get("label_size", 96)) * u, 860 * u, gold=dark,
                                color=None if dark else C["ink"], max_lines=1, line_h=1.4,
                                glow=(14 * u, (255, 200, 110), 0.3, 0) if dark else None) if lab else None
        self.div = orn.divider(420 * u, u)
        self.prep_row()

    def draw(self, img, t):
        W, H, u = self.W, self.H, self.u
        e = A.env_at(self, t)
        cx = W / 2
        cy = H * 0.37 + math.sin(t * 1.3) * 6 * u
        p = prog(t, 0, 0.7)
        s = 0.7 + 0.3 * ease_back(p)
        if self.theme == "dark":
            place(img, self.halo, cx, cy, 1, ease_out(p) * (0.5 + 0.5 * e))
        place(img, self.medal_sh, cx + 6 * u, cy + 16 * u, s, ease_out(p) ** 2)
        place(img, self.medal, cx, cy, s, ease_out(p))
        pi = prog(t, 0.35, 1.0)
        k = 1.0
        if self.spec.get("icon") == "heart":
            k = 1 + 0.07 * e
        place(img, self.icon, cx, cy, (0.6 + 0.4 * ease_back(pi)) * k * s, ease_out(pi))
        sa = self.spec.get("strike_at")
        if sa is not None:
            ps = ease_out(prog(t, float(sa) - self.start, float(sa) - self.start + 0.3))
            if ps > 0:
                d = ImageDraw.Draw(img)
                R = self.R * 0.78
                x0, y0 = cx + R * 0.72, cy - R * 0.72
                x1, y1 = x0 + (cx - R * 0.72 - x0) * ps, y0 + (cy + R * 0.72 - y0) * ps
                d.line([(x0 + 4 * u, y0 + 6 * u), (x1 + 4 * u, y1 + 6 * u)], fill=(0, 0, 0, 90), width=int(22 * u))
                d.line([(x0, y0), (x1, y1)], fill=C["rubric"] + (255,), width=int(20 * u))
        y = cy + self.R + 40 * u
        if self.label is not None:
            r = self.label.reveal(ease_io(prog(t, 0.8, 1.7)), soft=80 * u)
            if r is not None:
                place(img, r, cx, y + self.label.h / 2)
            y += self.label.h + 6 * u
        place(img, orn.divider_reveal(self.div, ease_out(prog(t, 1.4, 1.9))), cx, y)
        self.draw_row(img, t)

    def sfx(self):
        return [(0.0, "paper", 0.6)]


S.TYPES["icon"] = IconScene


class HadithLines(S.QuoteScene):
    """quote/hadith card with explicit lines (spec "lines") in a larger Naskh/Quran face."""

    def prepare(self):
        lines = self.spec.get("lines")
        if not lines:
            return super().prepare()
        u = self.u
        lines = list(lines)
        lines[0] = "«" + lines[0]
        lines[-1] = lines[-1] + "»"
        role = self.spec.get("role", "quran")
        size = float(self.spec.get("size", 62)) * u
        while max(S.text_width(l_, role, size) for l_ in lines) > 820 * u and size > 30 * u:
            size *= 0.95
        self.tb = S.TextBlock(lines, role, size, C["ink"], line_h=1.95)
        speaker = self.spec.get("speaker")
        src = self.spec.get("source")
        self.hdr = None
        if speaker:
            st = S.TextBlock([speaker], "title", 48 * u, gold=True, shadow=(3 * u, 0, 2 * u, (0, 0, 0), 0.6))
            self.hdr = orn.headpiece(min(820 * u, st.w + 220 * u), 86 * u, st.img, u)
        self.src = S.TextBlock(S.balanced_wrap(src, "sub_reg", 34 * u, 760 * u), "sub_reg", 34 * u,
                               C["rubric"], line_h=1.5) if src else None
        top = 80 * u + (self.hdr.height - 10 * u if self.hdr else 0)
        bottom = 80 * u + (self.src.h + 14 * u if self.src else 0)
        self.cw = 960 * u
        self.ch = top + self.tb.h + bottom
        self.card = orn.leaf(self.cw, self.ch, self.ctx.leaf_paper(), u)
        self.card_sh = S.shadow_sprite(self.card, 18 * u, 0.55)
        self.top, self.bottom = top, bottom
        rv = self.spec.get("reveal")
        self.r0, self.r1 = (rv[0] - self.start, rv[1] - self.start) if rv else (0.5, 4.0)
        self.cy = min(max(self.H * 0.40, 0.11 * self.H + self.ch / 2), self.H * 0.70 - self.ch / 2)
        self.div = orn.divider(300 * u, u)


S.TYPES["hadith"] = HadithLines
S.TYPES["quote"] = HadithLines


class VerseLines(S.VerseScene):
    """verse with explicit line breaks: spec "lines": [...] (joined text still in "text")."""

    def block(self, text, role, size, max_w, color=None, gold=False, max_lines=4, line_h=1.55,
              glow=None, shadow="auto", balanced=True):
        lines = self.spec.get("lines")
        if not lines or role != "quran":
            return super().block(text, role, size, max_w, color, gold, max_lines, line_h, glow, shadow, balanced)
        lines = list(lines)
        lines[0] = "﴿" + lines[0]
        lines[-1] = lines[-1] + "﴾"
        while max(S.text_width(l_, role, size) for l_ in lines) > max_w and size > 30:
            size *= 0.94
        sh = self.shadow() if shadow == "auto" else shadow
        return S.TextBlock(lines, role, size, color or self.text_col(), line_h=line_h, shadow=sh,
                           glow=glow, gold=gold)


for _c in (LampsRowScene, CrescentScene, ArcadeScene, MandalaScene, GirihScene, VerseLines):
    S.TYPES[_c.type] = _c

# ------------------------------------------------------------ social icons in the outro
def _rr_mask(n, r):
    m = Image.new("L", (n, n), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, n - 1, n - 1], radius=r, fill=255)
    return m


def social_icon(kind, s, u):
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    W_ = (255, 255, 255, 255)
    lw = max(1, int(n * 0.075))
    if kind == "instagram":
        yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
        f = np.clip((xx * 0.55 + (n - yy) * 0.45) / n, 0, 1)[..., None]
        stops = [(0.0, (254, 218, 117)), (0.3, (250, 126, 30)), (0.55, (214, 41, 118)), (0.8, (150, 47, 191)), (1.0, (79, 91, 213))]
        col = np.zeros((n, n, 3), np.float32)
        for (a, ca), (b, cb) in zip(stops[:-1], stops[1:]):
            m_ = ((f[..., 0] >= a) & (f[..., 0] <= b))[..., None]
            k = (f - a) / (b - a)
            col = np.where(m_, np.array(ca) * (1 - k) + np.array(cb) * k, col)
        g = Image.fromarray(col.clip(0, 255).astype(np.uint8), "RGB")
        img.alpha_composite(orn.fill_mask(_rr_mask(n, n * 0.24), g))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([n * 0.2, n * 0.2, n * 0.8, n * 0.8], radius=n * 0.17, outline=W_, width=lw)
        d.ellipse([n * 0.36, n * 0.36, n * 0.64, n * 0.64], outline=W_, width=lw)
        d.ellipse([n * 0.66, n * 0.27, n * 0.72, n * 0.33], fill=W_)
    elif kind == "youtube":
        m = Image.new("L", (n, n), 0)
        ImageDraw.Draw(m).rounded_rectangle([0, n * 0.16, n - 1, n * 0.84], radius=n * 0.2, fill=255)
        img.alpha_composite(orn.fill_mask(m, Image.new("RGB", (n, n), (255, 0, 0))))
        ImageDraw.Draw(img).polygon([(n * 0.40, n * 0.34), (n * 0.40, n * 0.66), (n * 0.68, n * 0.50)], fill=W_)
    elif kind == "tiktok":
        img.alpha_composite(orn.fill_mask(_rr_mask(n, n * 0.24), Image.new("RGB", (n, n), (12, 12, 14))))

        def glyph(dx, dy):
            m = Image.new("L", (n, n), 0)
            d = ImageDraw.Draw(m)
            def P(x, y):
                return (x + dx) * n, (y + dy) * n
            # bottom ring (its right edge meets the stem)
            cx, cy, ro, ri = 0.42, 0.66, 0.20, 0.085
            d.ellipse([*P(cx - ro, cy - ro), *P(cx + ro, cy + ro)], fill=255)
            d.ellipse([*P(cx - ri, cy - ri), *P(cx + ri, cy + ri)], fill=0)
            # stem
            d.rectangle([*P(0.50, 0.18), *P(0.62, 0.66)], fill=255)
            # flag: quarter annulus bulging up-right from the top of the stem (convex outer edge)
            fx, fy, fo, fi = 0.62, 0.38, 0.20, 0.075
            band = Image.new("L", (n, n), 0)
            db = ImageDraw.Draw(band)
            db.ellipse([*P(fx - fo, fy - fo), *P(fx + fo, fy + fo)], fill=255)
            db.ellipse([*P(fx - fi, fy - fi), *P(fx + fi, fy + fi)], fill=0)
            q = Image.new("L", (n, n), 0)
            ImageDraw.Draw(q).rectangle([*P(fx - 0.005, fy - fo - 0.01), *P(fx + fo + 0.01, fy)], fill=255)
            band = Image.fromarray(np.minimum(np.asarray(band), np.asarray(q)))
            return Image.fromarray(np.maximum(np.asarray(m), np.asarray(band)))

        o = 0.022
        img.alpha_composite(orn.fill_mask(glyph(-o, -o), Image.new("RGB", (n, n), (37, 244, 238))))
        img.alpha_composite(orn.fill_mask(glyph(o, o), Image.new("RGB", (n, n), (254, 44, 85))))
        img.alpha_composite(orn.fill_mask(glyph(0, 0), Image.new("RGB", (n, n), (255, 255, 255))))
    return orn.premul_resize(img, (int(s), int(s)))


class OutroSocial(S.OutroScene):
    """Outro plus a block of social-media rows (icon + handle) under the account handle."""

    def prepare(self):
        super().prepare()
        u = self.u
        self.rows = []
        for it in self.spec.get("social", []):
            ic = social_icon(it["kind"], 66 * u, u)
            tb = S.TextBlock([it["handle"]], "body_bold", 42 * u, C["ivory"], shadow=self.shadow())
            self.rows.append((ic, tb))
        if self.rows:
            self.handle = None  # each platform row carries its own handle

    def draw(self, img, t):
        super().draw(img, t)
        if not self.rows:
            return
        u, W, H = self.u, self.W, self.H
        fo = 1 - prog(t, self.dur - 0.7, self.dur)
        y = H * float(self.spec.get("social_y", 0.60))
        gap = 22 * u
        widths = [ic.width + gap + tb.w for ic, tb in self.rows]
        maxw = max(widths)
        x0 = W / 2 - maxw / 2
        for k, (ic, tb) in enumerate(self.rows):
            p = ease_out(prog(t, 1.9 + 0.3 * k, 2.4 + 0.3 * k))
            if p <= 0:
                continue
            yy = y + k * 96 * u + (1 - p) * 20 * u
            place(img, ic, x0 + ic.width / 2, yy, 1, p * fo)
            place(img, tb.img, x0 + ic.width + gap + tb.w / 2, yy, 1, p * fo)


S.TYPES["outro"] = OutroSocial


# ------------------------------------------------------------ subtitles on an illuminated plate
from . import subs as _subs  # noqa: E402


class PlateSubtitles(_subs.Subtitles):
    """House subtitles: bold Kufi on a gold-framed plate; house defaults for size/position."""
    _plates = {}
    DEFAULTS = {"size": 70, "max_words": 6, "max_chars": 34, "y": 0.77, "line_h": 1.45}

    def __init__(self, words, ctx, cfg=None, keywords=None):
        super().__init__(words, ctx, {**self.DEFAULTS, **(cfg or {})}, keywords)

    def plate(self, w, h, theme):
        u = self.ctx.u
        key = (int(w / (20 * u)), int(h), theme)
        if key not in self._plates:
            W2, H2 = int(w), int(h)
            img = Image.new("RGBA", (W2 * SS, H2 * SS), (0, 0, 0, 0))
            d = ImageDraw.Draw(img)
            r = 28 * u * SS
            if theme == "light":
                fill, a1, a2 = (250, 243, 226, 215), 230, 120
            else:
                fill, a1, a2 = (8, 15, 36, 175), 210, 110
            d.rounded_rectangle([0, 0, img.width - 1, img.height - 1], radius=r, fill=fill,
                                outline=C["gold"] + (a1,), width=max(1, int(2.4 * u * SS)))
            m = 8 * u * SS
            d.rounded_rectangle([m, m, img.width - 1 - m, img.height - 1 - m], radius=r * 0.75,
                                outline=C["gold"] + (a2,), width=max(1, int(1.2 * u * SS)))
            plate = orn.premul_resize(img, (W2, H2))
            star = orn.star_sprite(13 * u, u, C["gold_light"] if theme != "light" else C["gold"])
            out = Image.new("RGBA", (W2 + int(40 * u), H2), (0, 0, 0, 0))
            out.alpha_composite(plate, (int(20 * u), 0))
            for x in (int(20 * u), int(20 * u) + W2):
                out.alpha_composite(star, (int(x - star.width / 2), int(H2 / 2 - star.height / 2)))
            sh = S.shadow_sprite(out, 14 * u, 0.45 if theme != "light" else 0.2)
            self._plates[key] = (out, sh)
        return self._plates[key]

    def draw(self, img, t, theme):
        u = self.ctx.u
        W = self.ctx.W
        sp = S.text_width(" ", "sub", self.size)
        for ch in self.chunks:
            if not (ch["t0"] <= t < ch["t1"]):
                continue
            fade = 1 - prog(t, ch["t1"] - 0.14, ch["t1"])
            pa = ease_out(prog(t, ch["t0"], ch["t0"] + 0.22)) * fade
            n = len(ch["lines"])
            lw = max(sum(x[1] for x in line) + sp * (len(line) - 1) for line in ch["lines"])
            pw = max(lw + 110 * u, 360 * u)
            ph = n * self.line_h + 26 * u
            plate, sh = self.plate(pw, ph, theme)
            place(img, sh, W / 2 + 4 * u, self.y + 10 * u, 1, pa * 0.9)
            place(img, plate, W / 2, self.y, 1, pa)
        super().draw(img, t, theme)



# ------------------------------------------------------------ no push-in: the frame stays put
# The owner wants the page frame, background and logo to stay fixed; only the
# elements animate. A scene can still opt in with an explicit "zoom".
_orig_scene_init = S.Scene.__init__


def _scene_init_no_zoom(self, spec, ctx):
    _orig_scene_init(self, spec, ctx)
    if "zoom" not in spec:
        self.zoom = 0.0


S.Scene.__init__ = _scene_init_no_zoom

# ------------------------------------------------------------ logo watermark on every scene
_WM = {}


def _watermark(ctx):
    key = (ctx.W, ctx.H)
    if key not in _WM:
        logo = ctx.path(ctx.meta.get("watermark") or ctx.meta.get("logo") or "")
        if not logo or not os.path.exists(logo):
            _WM[key] = None
            return None
        u = ctx.u
        d = int(124 * u)
        im = S.cover(Image.open(logo).convert("RGBA"), d, d)
        m = Image.new("L", (d * 4, d * 4), 0)
        ImageDraw.Draw(m).ellipse([0, 0, d * 4 - 1, d * 4 - 1], fill=255)
        m = m.resize((d, d), Image.LANCZOS)
        im.putalpha(Image.fromarray(np.minimum(np.asarray(im.getchannel("A")), np.asarray(m))))
        pad = int(6 * u)
        ring = Image.new("RGBA", ((d + 2 * pad) * SS, (d + 2 * pad) * SS), (0, 0, 0, 0))
        rd = ImageDraw.Draw(ring)
        rd.ellipse([0, 0, ring.width - 1, ring.height - 1], fill=C["gold"] + (255,))
        ring = orn.premul_resize(ring, (d + 2 * pad, d + 2 * pad))
        ring.alpha_composite(im, (pad, pad))
        sh = S.shadow_sprite(ring, 10 * u, 0.6)
        _WM[key] = (ring, sh)
    return _WM[key]


_orig_render = S.Scene.render


def _render_with_wm(self, t):
    img = _orig_render(self, t)
    if self.type == "outro" or not self.spec.get("watermark", True):
        return img
    wm = _watermark(self.ctx)
    if wm is None:
        return img
    ring, sh = wm
    u = self.u
    a = ease_out(prog(t, 0.2, 0.8)) if self.spec.get("watermark_fade") else 1.0
    cx, cy = self.W - 120 * u, 150 * u
    place(img, sh, cx + 3 * u, cy + 6 * u, 1, 0.8 * a)
    place(img, ring, cx, cy, 1, 0.95 * a)
    return img


S.Scene.render = _render_with_wm

# wire into the engine last, so importing house first (e.g. cover.py) has no cycle
from . import engine as _engine  # noqa: E402
_engine.Subtitles = PlateSubtitles
