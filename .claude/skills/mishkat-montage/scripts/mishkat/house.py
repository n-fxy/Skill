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


SKIN = [(0, (236, 192, 150)), (1, (196, 140, 98))]
SKIN_EDGE = (120, 74, 44)


def _sleeve(d, box, color, u, cuff_side="right"):
    """A sleeve end (rounded rect) with a gold cuff on one side."""
    x0, y0, x1, y1 = box
    w = max(1, int(3 * u * SS))
    d.rounded_rectangle(box, radius=(x1 - x0) * 0.16, fill=color + (255,), outline=(16, 26, 50, 255), width=w)
    cw = (x1 - x0) * 0.20 if cuff_side in ("left", "right") else (y1 - y0) * 0.20
    cb = {"right": [x1 - cw, y0, x1, y1], "left": [x0, y0, x0 + cw, y1], "top": [x0, y0, x1, y0 + cw]}[cuff_side]
    d.rectangle(cb, fill=C["gold"] + (255,), outline=C["gold_dark"] + (255,), width=w)


def _fit(img, frac=0.86, cy=0.5):
    """Scale an icon drawing up so its ink fills `frac` of the square canvas."""
    n = img.width
    bb = img.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
    if not bb:
        return img
    sp = img.crop(bb)
    k = frac * n / max(sp.width, sp.height)
    sp = sp.resize((max(1, int(sp.width * k)), max(1, int(sp.height * k))), Image.LANCZOS)
    out = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    out.alpha_composite(sp, (int((n - sp.width) / 2), int(n * cy - sp.height / 2)))
    return out


def icon_fist(s, u):
    """A clenched fist thrown forward, sleeve and cuff behind it: a punch (مستەک, «فَوَكَزَهُۥ»)."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    w = max(1, int(3 * u * SS))
    m = Image.new("L", (n, n), 0)
    dm = ImageDraw.Draw(m)
    _capsule(dm, (n * 0.22, n * 0.53), (n * 0.44, n * 0.52), n * 0.17)                 # wrist
    dm.rounded_rectangle([n * 0.36, n * 0.30, n * 0.70, n * 0.68], radius=n * 0.10, fill=255)   # back of the hand
    for k in range(4):                                                                  # curled fingers
        y = n * (0.305 + k * 0.088)
        dm.rounded_rectangle([n * 0.56, y, n * 0.79, y + n * 0.092], radius=n * 0.045, fill=255)
    img.alpha_composite(orn.fill_mask(m, orn.gradient_img(n, n, SKIN, "v")))
    _mask_outline(img, m, SKIN_EDGE, 3 * u * SS)
    d = ImageDraw.Draw(img)
    for k in range(1, 4):                                                               # finger creases
        y = n * (0.305 + k * 0.088)
        d.line([(n * 0.60, y), (n * 0.78, y)], fill=SKIN_EDGE + (255,), width=w)
    mt = Image.new("L", (n, n), 0)                                                      # thumb across the fingers
    _capsule(ImageDraw.Draw(mt), (n * 0.44, n * 0.60), (n * 0.66, n * 0.555), n * 0.085)
    img.alpha_composite(orn.fill_mask(mt, orn.gradient_img(n, n, [(0, (240, 200, 160)), (1, (206, 150, 108))], "v")))
    _mask_outline(img, mt, SKIN_EDGE, 3 * u * SS)
    d = ImageDraw.Draw(img)
    for k in range(4):                                                                  # knuckle highlights
        y = n * (0.33 + k * 0.088)
        d.arc([n * 0.70, y, n * 0.77, y + n * 0.04], 280, 80, fill=(250, 220, 186, 255), width=w)
    _sleeve(d, [n * 0.03, n * 0.37, n * 0.27, n * 0.69], (34, 56, 104), u)
    for k, (dy, ln) in enumerate(((-0.13, 0.06), (0.0, 0.08), (0.13, 0.06))):          # impact strokes
        a = dy * 2.4
        x0, y0 = n * 0.84, n * (0.49 + dy)
        d.line([(x0, y0), (x0 + n * ln * math.cos(a), y0 + n * ln * math.sin(a))], fill=C["gold"] + (255,), width=w * 2)
    return orn.premul_resize(_fit(img, 0.84), (int(s), int(s)))


def _open_hand(n, u):
    """One open hand, palm out, fingers up, thumb on the left, sleeve at the bottom (n x n)."""
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    m = Image.new("L", (n, n), 0)
    dm = ImageDraw.Draw(m)
    dm.rounded_rectangle([n * 0.30, n * 0.42, n * 0.72, n * 0.82], radius=n * 0.12, fill=255)
    for x, top in ((0.36, 0.17), (0.46, 0.10), (0.565, 0.12), (0.66, 0.20)):
        _capsule(dm, (n * x, n * 0.50), (n * x, n * top), n * 0.088)
    _capsule(dm, (n * 0.34, n * 0.70), (n * 0.17, n * 0.47), n * 0.10)
    dm.rectangle([n * 0.36, n * 0.74, n * 0.66, n * 0.90], fill=255)
    img.alpha_composite(orn.fill_mask(m, orn.gradient_img(n, n, SKIN, "v")))
    _mask_outline(img, m, SKIN_EDGE, 3 * u * SS)
    d = ImageDraw.Draw(img)
    w = max(1, int(3 * u * SS))
    for x in (0.41, 0.512, 0.612):                                                      # gaps between fingers
        d.line([(n * x, n * 0.47), (n * x, n * 0.30)], fill=SKIN_EDGE + (255,), width=w)
    d.arc([n * 0.36, n * 0.50, n * 0.66, n * 0.74], 20, 160, fill=(170, 112, 76, 255), width=w)   # palm crease
    _sleeve(d, [n * 0.27, n * 0.84, n * 0.75, n * 1.0], (34, 56, 104), u, cuff_side="top")
    return img


def icon_dua(s, u):
    """Two open hands raised in supplication under a small gold star: dua (دوعا)."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    place(img, orn.glow(int(n * 0.36), (255, 210, 130), 0.6), n * 0.5, n * 0.15)
    d = ImageDraw.Draw(img)
    for k in range(9):                                                                  # rays rising from the hands
        a = -math.pi / 2 + (k - 4) * 0.17
        r0, r1 = n * 0.085, n * (0.12 if k % 2 else 0.15)
        d.line([(n * 0.5 + r0 * math.cos(a), n * 0.16 + r0 * math.sin(a)),
                (n * 0.5 + r1 * math.cos(a), n * 0.16 + r1 * math.sin(a))], fill=C["gold"] + (255,), width=max(1, int(4 * u * SS)))
    d.polygon(orn.star_pts(n * 0.5, n * 0.16, n * 0.075, n * 0.034, 8, rot=math.pi / 8), fill=C["gold"] + (255,),
              outline=C["gold_dark"] + (255,))
    hn = int(n * 0.70)
    hand = _open_hand(hn, u)
    for side in (-1, 1):
        h = hand if side < 0 else hand.transpose(Image.FLIP_LEFT_RIGHT)
        h = h.rotate(9 * -side, resample=Image.BICUBIC, expand=False)
        img.alpha_composite(h, (int(n * 0.5 + side * n * 0.175 - hn / 2), int(n * 0.255)))
    return orn.premul_resize(img, (int(s), int(s)))


def _teardrop(d, cx, cy, r, tx, ty, fill=255):
    """A flame tongue: a circle with straight tangents to a tip."""
    dx, dy = tx - cx, ty - cy
    D = math.hypot(dx, dy)
    th = math.atan2(dy, dx)
    al = math.acos(min(1.0, r / D))
    pts = [(tx, ty)]
    for i in range(41):
        a = th + al + (2 * math.pi - 2 * al) * i / 40
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    d.polygon(pts, fill=fill)


def icon_flame(s, u):
    """A flame with embers: the work of Satan, who was made of fire (کارێ شەیتانی)."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    m = Image.new("L", (n, n), 0)
    dm = ImageDraw.Draw(m)
    _teardrop(dm, n * 0.50, n * 0.64, n * 0.22, n * 0.53, n * 0.08)
    _teardrop(dm, n * 0.36, n * 0.70, n * 0.13, n * 0.25, n * 0.30)
    _teardrop(dm, n * 0.65, n * 0.69, n * 0.14, n * 0.76, n * 0.24)
    m = m.filter(ImageFilter.GaussianBlur(n * 0.012)).point(lambda v: 255 if v > 128 else 0)
    img.alpha_composite(orn.fill_mask(m, orn.gradient_img(n, n, [(0, (232, 108, 34)), (0.6, (196, 50, 26)), (1, (132, 22, 18))], "v")))
    _mask_outline(img, m, (96, 20, 14), 3 * u * SS)
    mi = Image.new("L", (n, n), 0)
    _teardrop(ImageDraw.Draw(mi), n * 0.50, n * 0.72, n * 0.12, n * 0.49, n * 0.36)
    mi = mi.filter(ImageFilter.GaussianBlur(n * 0.008))
    img.alpha_composite(orn.fill_mask(mi, orn.gradient_img(n, n, [(0, (255, 236, 150)), (1, (250, 170, 60))], "v")))
    d = ImageDraw.Draw(img)
    for (x, y, r) in ((0.28, 0.16, 0.018), (0.74, 0.12, 0.014), (0.83, 0.36, 0.012), (0.18, 0.44, 0.012)):
        d.ellipse([n * (x - r), n * (y - r), n * (x + r), n * (y + r)], fill=(236, 120, 40, 255))
    return orn.premul_resize(img, (int(s), int(s)))


def icon_handshake(s, u):
    """Two hands clasped, two sleeves: backing someone, being their helper (پشتەڤانی)."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    w = max(1, int(3 * u * SS))
    d = ImageDraw.Draw(img)
    _sleeve(d, [n * 0.02, n * 0.44, n * 0.24, n * 0.70], (34, 56, 104), u, "right")
    _sleeve(d, [n * 0.76, n * 0.44, n * 0.98, n * 0.70], (118, 34, 30), u, "left")
    ma = Image.new("L", (n, n), 0)                                                      # the left hand, under
    da = ImageDraw.Draw(ma)
    _capsule(da, (n * 0.25, n * 0.57), (n * 0.60, n * 0.53), n * 0.18)
    img.alpha_composite(orn.fill_mask(ma, orn.gradient_img(n, n, SKIN, "v")))
    _mask_outline(img, ma, SKIN_EDGE, 3 * u * SS)
    mb = Image.new("L", (n, n), 0)                                                      # the right hand, over it
    db = ImageDraw.Draw(mb)
    _capsule(db, (n * 0.75, n * 0.57), (n * 0.50, n * 0.58), n * 0.17)
    for k in range(4):                                                                  # its fingers wrapping the other hand
        x = n * (0.37 + k * 0.058)
        db.rounded_rectangle([x, n * 0.455, x + n * 0.062, n * 0.675], radius=n * 0.03, fill=255)
    img.alpha_composite(orn.fill_mask(mb, orn.gradient_img(n, n, [(0, (226, 178, 136)), (1, (184, 126, 86))], "v")))
    _mask_outline(img, mb, SKIN_EDGE, 3 * u * SS)
    d = ImageDraw.Draw(img)
    for k in range(1, 4):
        x = n * (0.37 + k * 0.058)
        d.line([(x, n * 0.49), (x, n * 0.64)], fill=SKIN_EDGE + (255,), width=w)
    mt = Image.new("L", (n, n), 0)                                                      # the left thumb on top
    _capsule(ImageDraw.Draw(mt), (n * 0.40, n * 0.47), (n * 0.56, n * 0.42), n * 0.07)
    img.alpha_composite(orn.fill_mask(mt, orn.gradient_img(n, n, SKIN, "v")))
    _mask_outline(img, mt, SKIN_EDGE, 3 * u * SS)
    return orn.premul_resize(_fit(img, 0.88), (int(s), int(s)))


def icon_cry(s, u):
    """A speech bubble with a red exclamation and sound arcs: a cry for help (هاوار)."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    w = max(1, int(3 * u * SS))
    m = Image.new("L", (n, n), 0)
    dm = ImageDraw.Draw(m)
    dm.ellipse([n * 0.12, n * 0.16, n * 0.74, n * 0.70], fill=255)
    dm.polygon([(n * 0.26, n * 0.60), (n * 0.40, n * 0.67), (n * 0.14, n * 0.86)], fill=255)
    img.alpha_composite(orn.fill_mask(m, orn.gradient_img(n, n, [(0, (252, 244, 226)), (1, (226, 208, 172))], "v")))
    _mask_outline(img, m, (78, 52, 30), 4 * u * SS)
    d = ImageDraw.Draw(img)
    cx = n * 0.43
    d.rounded_rectangle([cx - n * 0.04, n * 0.24, cx + n * 0.04, n * 0.50], radius=n * 0.04, fill=(170, 30, 26, 255))
    d.ellipse([cx - n * 0.045, n * 0.545, cx + n * 0.045, n * 0.635], fill=(170, 30, 26, 255))
    for k in range(3):                                                                  # sound arcs
        r = n * (0.38 + k * 0.065)
        d.arc([cx - r, n * 0.43 - r, cx + r, n * 0.43 + r], -22, 22, fill=C["gold"] + (255,), width=w * 2)
    return orn.premul_resize(img, (int(s), int(s)))


def _bust(img, n, u, robe=((60, 88, 140), (26, 42, 78))):
    """A man's bust in profile facing right (no face drawn): robe, cap, beard, ear; head at (0.40, 0.44)."""
    P = lambda x, y: (x * n, y * n)  # noqa: E731
    m = Image.new("L", (n, n), 0)
    dm = ImageDraw.Draw(m)
    dm.ellipse([n * 0.10, n * 0.66, n * 0.66, n * 1.14], fill=255)                     # shoulders
    dm.rectangle([0, n * 0.90, n, n], fill=0)
    _capsule(dm, P(0.37, 0.70), P(0.39, 0.56), n * 0.10)                                 # neck (robe collar)
    img.alpha_composite(orn.fill_mask(m, orn.gradient_img(n, n, [(0, robe[0]), (1, robe[1])], "v")))
    _mask_outline(img, m, (16, 26, 50), 3 * u * SS)
    mh = Image.new("L", (n, n), 0)
    dh = ImageDraw.Draw(mh)
    hx, hy, hr = n * 0.40, n * 0.44, n * 0.135
    dh.ellipse([hx - hr, hy - hr, hx + hr, hy + hr], fill=255)
    dh.polygon([(hx + hr * 0.90, hy - hr * 0.20), (hx + hr * 1.22, hy + hr * 0.10), (hx + hr * 0.90, hy + hr * 0.22)], fill=255)  # nose
    img.alpha_composite(orn.fill_mask(mh, orn.gradient_img(n, n, SKIN, "v")))
    _mask_outline(img, mh, SKIN_EDGE, 3 * u * SS)
    d = ImageDraw.Draw(img)
    d.chord([hx - hr * 1.05, hy - hr * 1.08, hx + hr * 1.05, hy + hr * 1.02], 192, 348, fill=(246, 242, 232, 255),
            outline=(150, 140, 120, 255), width=max(1, int(2 * u * SS)))                 # white cap
    d.chord([hx - hr * 1.02, hy - hr * 1.02, hx + hr * 1.02, hy + hr * 1.06], 15, 125, fill=(58, 40, 28, 255))   # beard on the jaw
    d.ellipse([hx - hr * 0.28, hy - hr * 0.10, hx - hr * 0.02, hy + hr * 0.30], fill=(214, 160, 118, 255),
              outline=SKIN_EDGE + (255,), width=max(1, int(2 * u * SS)))                # ear


def _hand_at_mouth(img, n, u, sleeve=((72, 102, 156), (36, 56, 98))):
    """The arm of a _bust raised so the cupped hand is beside the mouth."""
    P = lambda x, y: (x * n, y * n)  # noqa: E731
    ma = Image.new("L", (n, n), 0)
    da = ImageDraw.Draw(ma)
    _capsule(da, P(0.50, 0.80), P(0.69, 0.70), n * 0.10)
    _capsule(da, P(0.69, 0.70), P(0.63, 0.56), n * 0.085)
    img.alpha_composite(orn.fill_mask(ma, orn.gradient_img(n, n, [(0, sleeve[0]), (1, sleeve[1])], "v")))
    _mask_outline(img, ma, (16, 26, 50), 3 * u * SS)
    mk = Image.new("L", (n, n), 0)
    ImageDraw.Draw(mk).ellipse([n * 0.565, n * 0.41, n * 0.655, n * 0.58], fill=255)     # cupped hand
    img.alpha_composite(orn.fill_mask(mk, orn.gradient_img(n, n, SKIN, "v")))
    _mask_outline(img, mk, SKIN_EDGE, 3 * u * SS)


def icon_shout(s, u):
    """A man (bust, side view, no face) with a hand at his mouth, calling out: هاوار."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    _bust(img, n, u)
    _hand_at_mouth(img, n, u)
    d = ImageDraw.Draw(img)
    w = max(1, int(5 * u * SS))
    for k in range(3):                                                                  # the call going out
        r = n * (0.10 + k * 0.07)
        d.arc([n * 0.65 - r, n * 0.495 - r, n * 0.65 + r, n * 0.495 + r], -38, 38, fill=C["gold"] + (255,), width=w)
    return orn.premul_resize(_fit(img, 0.86), (int(s), int(s)))


def icon_whisper(s, u):
    """Two men whispering to each other, a bubble over them holding the fist of the punch:
    the people talking about him and the killing (بەحسێ کوشتنێ, «خَآئِفٗا يَتَرَقَّبُ»)."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    k = 0.72
    a = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    _bust(a, n, u)
    _hand_at_mouth(a, n, u)
    b = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    _bust(b, n, u, robe=((128, 70, 46), (72, 36, 22)))
    b = b.transpose(Image.FLIP_LEFT_RIGHT)
    kn = int(n * k)
    img.alpha_composite(a.resize((kn, kn), Image.LANCZOS), (int(-0.08 * n), int(0.29 * n)))
    img.alpha_composite(b.resize((kn, kn), Image.LANCZOS), (int(1.08 * n - kn), int(0.29 * n)))
    m = Image.new("L", (n, n), 0)                                                       # what they say: the punch
    dm = ImageDraw.Draw(m)
    dm.ellipse([n * 0.29, n * 0.02, n * 0.75, n * 0.34], fill=255)
    dm.polygon([(n * 0.42, n * 0.30), (n * 0.50, n * 0.33), (n * 0.39, n * 0.46)], fill=255)
    img.alpha_composite(orn.fill_mask(m, orn.gradient_img(n, n, [(0, (252, 246, 232)), (1, (228, 212, 180))], "v")))
    _mask_outline(img, m, (78, 52, 30), 3 * u * SS)
    fs = int(n * 0.28)
    fist = icon_fist(fs, u * SS)
    img.alpha_composite(fist, (int(n * 0.52 - fs / 2), int(n * 0.18 - fs / 2)))
    return orn.premul_resize(img, (int(s), int(s)))


def icon_help_hand(s, u):
    """One hand raised high and waving, sleeve below: calling for help (هاوار)."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    hn = int(n * 0.86)
    hand = _open_hand(hn, u).rotate(-8, resample=Image.BICUBIC, expand=False)
    img.alpha_composite(hand, (int(n * 0.5 - hn / 2), int(n * 0.10)))
    d = ImageDraw.Draw(img)
    w = max(1, int(5 * u * SS))
    for side in (-1, 1):                                                                # waving strokes
        for k in range(2):
            r = n * (0.30 + k * 0.07)
            a0, a1 = (200, 245) if side < 0 else (295, 340)
            d.arc([n * 0.52 - r, n * 0.42 - r, n * 0.52 + r, n * 0.42 + r], a0, a1, fill=C["gold"] + (255,), width=w)
    return orn.premul_resize(img, (int(s), int(s)))


def icon_gift(s, u):
    """A wrapped gift with a gold ribbon and light behind it: a blessing given (نیعمەت)."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    place(img, orn.glow(int(n * 0.42), (255, 214, 140), 0.55), n * 0.5, n * 0.45)
    d = ImageDraw.Draw(img)
    w = max(1, int(3 * u * SS))
    for k in range(12):
        a = math.pi * 2 * k / 12 + 0.13
        d.line([(n * 0.5 + n * 0.30 * math.cos(a), n * 0.50 + n * 0.30 * math.sin(a)),
                (n * 0.5 + n * 0.44 * math.cos(a), n * 0.50 + n * 0.44 * math.sin(a))], fill=C["gold"] + (200,), width=w * 2)
    red = orn.gradient_img(n, n, [(0, (196, 52, 44)), (1, (118, 20, 20))], "v")
    m = Image.new("L", (n, n), 0)
    ImageDraw.Draw(m).rectangle([n * 0.22, n * 0.50, n * 0.78, n * 0.86], fill=255)
    img.alpha_composite(orn.fill_mask(m, red))
    _mask_outline(img, m, (80, 14, 12), 3 * u * SS)
    ml = Image.new("L", (n, n), 0)
    ImageDraw.Draw(ml).rectangle([n * 0.18, n * 0.39, n * 0.82, n * 0.51], fill=255)
    img.alpha_composite(orn.fill_mask(ml, orn.gradient_img(n, n, [(0, (214, 66, 54)), (1, (150, 32, 28))], "v")))
    _mask_outline(img, ml, (80, 14, 12), 3 * u * SS)
    gold = orn.gold_fill(n, n, radial=True)
    mr = Image.new("L", (n, n), 0)
    dr = ImageDraw.Draw(mr)
    dr.rectangle([n * 0.455, n * 0.39, n * 0.545, n * 0.86], fill=255)                  # ribbon
    dr.rectangle([n * 0.22, n * 0.63, n * 0.78, n * 0.70], fill=255)
    for side in (-1, 1):                                                                # bow loops, tilted out
        lp = Image.new("L", (int(n * 0.26), int(n * 0.26)), 0)
        ImageDraw.Draw(lp).ellipse([lp.width * 0.06, lp.height * 0.30, lp.width * 0.94, lp.height * 0.70], fill=255)
        lp = lp.rotate(28 * side, resample=Image.BICUBIC)
        mr.paste(255, (int(n * (0.5 + side * 0.105) - lp.width / 2), int(n * 0.33 - lp.height / 2)), lp)
    img.alpha_composite(orn.fill_mask(mr, gold))
    _mask_outline(img, mr, C["gold_dark"], 2 * u * SS)
    d = ImageDraw.Draw(img)
    d.ellipse([n * 0.46, n * 0.33, n * 0.54, n * 0.41], fill=C["gold"] + (255,), outline=C["gold_dark"] + (255,), width=w)
    for (x, y, r) in ((0.14, 0.24, 0.035), (0.86, 0.30, 0.03), (0.84, 0.80, 0.025)):
        d.polygon(orn.star_pts(n * x, n * y, n * r, n * r * 0.4, 8, rot=math.pi / 8), fill=C["gold_light"] + (255,))
    return orn.premul_resize(img, (int(s), int(s)))


def icon_wheat(s, u):
    """A sheaf of golden wheat tied with a red band: provision, the good things given (نیعمەت)."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    w = max(1, int(4 * u * SS))
    gold, edge = (226, 172, 72), (130, 84, 26)
    base = (n * 0.5, n * 0.90)
    for ang in (-0.42, -0.21, 0.0, 0.21, 0.42):
        tip = (n * 0.5 + math.sin(ang) * n * 0.62, n * 0.90 - math.cos(ang) * n * 0.78)
        d.line([base, tip], fill=(196, 146, 60, 255), width=w)
        ux, uy = (tip[0] - base[0]) / 0.78 / n, (tip[1] - base[1]) / 0.78 / n           # unit along the stalk
        px, py = -uy, ux
        for k in range(7):                                                              # grains in pairs
            f = 0.50 + k * 0.042
            cx, cy = base[0] + (tip[0] - base[0]) * f, base[1] + (tip[1] - base[1]) * f
            for sd in (-1, 1):
                gx, gy = cx + sd * px * n * 0.028, cy + sd * py * n * 0.028
                g = Image.new("L", (int(n * 0.12), int(n * 0.12)), 0)
                gw, gh = n * 0.026, n * 0.05
                ImageDraw.Draw(g).ellipse([g.width / 2 - gw, g.height / 2 - gh, g.width / 2 + gw, g.height / 2 + gh], fill=255)
                g = g.rotate(-math.degrees(ang) - sd * 22, resample=Image.BICUBIC)
                tile = Image.new("RGBA", g.size, gold + (255,))
                tile.putalpha(g)
                img.alpha_composite(tile, (int(gx - g.width / 2), int(gy - g.height / 2)))
                ImageDraw.Draw(img)
        d = ImageDraw.Draw(img)
        d.line([tip, (tip[0] + ux * n * 0.07, tip[1] + uy * n * 0.07)], fill=edge + (255,), width=max(1, w // 2))
    d.rounded_rectangle([n * 0.43, n * 0.66, n * 0.57, n * 0.72], radius=n * 0.02, fill=(150, 32, 26, 255),
                        outline=C["gold"] + (255,), width=max(1, w // 2))
    return orn.premul_resize(img, (int(s), int(s)))


def icon_blessing_hands(s, u):
    """Two cupped hands with gold light and stars falling into them: receiving a blessing (نیعمەت)."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    place(img, orn.glow(int(n * 0.34), (255, 214, 140), 0.65), n * 0.5, n * 0.40)
    d = ImageDraw.Draw(img)
    for (x, y, r) in ((0.50, 0.10, 0.05), (0.38, 0.20, 0.035), (0.62, 0.22, 0.04), (0.47, 0.32, 0.03), (0.56, 0.38, 0.025)):
        d.polygon(orn.star_pts(n * x, n * y, n * r, n * r * 0.42, 8, rot=math.pi / 8), fill=C["gold"] + (255,),
                  outline=C["gold_dark"] + (255,))
    hn = int(n * 0.62)
    hand = _open_hand(hn, u)
    for side in (-1, 1):
        h = hand if side < 0 else hand.transpose(Image.FLIP_LEFT_RIGHT)
        h = h.rotate(14 * -side, resample=Image.BICUBIC, expand=False)
        img.alpha_composite(h, (int(n * 0.5 + side * n * 0.17 - hn / 2), int(n * 0.36)))
    return orn.premul_resize(img, (int(s), int(s)))


def icon_rain_sprout(s, u):
    """A white cloud raining on a green sprout: Allah's provision coming down (نیعمەت / ڕەحمەت)."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    m = _cloud_mask(n, n * 0.48, n * 0.27, n * 0.56)
    img.alpha_composite(orn.fill_mask(m, orn.gradient_img(n, n, [(0, (250, 250, 246)), (1, (196, 206, 220))], "v")))
    _mask_outline(img, m, (110, 122, 146), 3 * u * SS)
    d = ImageDraw.Draw(img)
    for (x, y) in ((0.28, 0.50), (0.42, 0.56), (0.56, 0.48), (0.70, 0.55), (0.35, 0.64), (0.63, 0.66)):
        md = Image.new("L", (n, n), 0)
        _teardrop(ImageDraw.Draw(md), n * x, n * y, n * 0.022, n * x, n * (y - 0.06))
        img.alpha_composite(orn.fill_mask(md, Image.new("RGB", (n, n), (78, 140, 206))))
    d = ImageDraw.Draw(img)
    w = max(1, int(3 * u * SS))
    d.chord([n * 0.12, n * 0.80, n * 0.88, n * 1.04], 180, 360, fill=(132, 88, 50, 255), outline=(84, 54, 28, 255), width=w)
    d.line([(n * 0.5, n * 0.82), (n * 0.5, n * 0.70)], fill=(70, 130, 60, 255), width=w * 2)
    for side in (-1, 1):                                                                # two leaves
        lf = Image.new("L", (int(n * 0.22), int(n * 0.22)), 0)
        ImageDraw.Draw(lf).ellipse([lf.width * 0.05, lf.height * 0.33, lf.width * 0.95, lf.height * 0.67], fill=255)
        lf = lf.rotate(-28 * side, resample=Image.BICUBIC)
        ml = Image.new("L", (n, n), 0)
        ml.paste(255, (int(n * (0.5 + side * 0.085) - lf.width / 2), int(n * 0.67 - lf.height / 2)), lf)
        img.alpha_composite(orn.fill_mask(ml, orn.gradient_img(n, n, [(0, (120, 186, 84)), (1, (58, 120, 50))], "v")))
        _mask_outline(img, ml, (40, 84, 36), 2 * u * SS)
    return orn.premul_resize(_fit(img, 0.86), (int(s), int(s)))


def icon_fruits(s, u):
    """A woven basket of dates, grapes and a pomegranate: the good things Allah gives (نیعمەتێن خودێ)."""
    n = int(s * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    w = max(1, int(3 * u * SS))
    d = ImageDraw.Draw(img)
    for k, (x, y) in enumerate(((0.33, 0.34), (0.40, 0.30), (0.37, 0.40), (0.44, 0.37), (0.30, 0.44), (0.41, 0.46),
                                (0.48, 0.44), (0.35, 0.51), (0.45, 0.53))):              # grapes
        r = n * 0.045
        d.ellipse([n * x - r, n * y - r, n * x + r, n * y + r], fill=(104, 46, 96, 255), outline=(56, 20, 50, 255), width=w)
        d.ellipse([n * x - r * 0.5, n * y - r * 0.6, n * x - r * 0.05, n * y - r * 0.15], fill=(170, 110, 160, 255))
    d.line([(n * 0.38, n * 0.26), (n * 0.42, n * 0.17)], fill=(96, 70, 40, 255), width=w * 2)
    d.polygon([(n * 0.42, n * 0.20), (n * 0.56, n * 0.14), (n * 0.50, n * 0.26)], fill=(96, 150, 70, 255), outline=(48, 90, 40, 255))
    px, py, pr = n * 0.62, n * 0.42, n * 0.13                                            # pomegranate
    mp = Image.new("L", (n, n), 0)
    dp = ImageDraw.Draw(mp)
    dp.ellipse([px - pr, py - pr, px + pr, py + pr], fill=255)
    dp.polygon([(px - pr * 0.35, py - pr * 0.85), (px - pr * 0.25, py - pr * 1.3), (px, py - pr * 1.05),
                (px + pr * 0.25, py - pr * 1.3), (px + pr * 0.35, py - pr * 0.85)], fill=255)
    img.alpha_composite(orn.fill_mask(mp, orn.gradient_img(n, n, [(0, (214, 70, 56)), (1, (132, 24, 26))], "v")))
    _mask_outline(img, mp, (80, 14, 12), 3 * u * SS)
    d = ImageDraw.Draw(img)
    d.arc([px - pr * 0.7, py - pr * 0.7, px + pr * 0.2, py + pr * 0.2], 200, 270, fill=(244, 150, 130, 255), width=w * 2)
    for (x, ang) in ((0.70, 20), (0.80, -10)):                                           # dates
        dm = Image.new("L", (int(n * 0.16), int(n * 0.16)), 0)
        ImageDraw.Draw(dm).ellipse([dm.width * 0.30, dm.height * 0.06, dm.width * 0.70, dm.height * 0.94], fill=255)
        dm = dm.rotate(ang, resample=Image.BICUBIC)
        md = Image.new("L", (n, n), 0)
        md.paste(255, (int(n * x - dm.width / 2), int(n * 0.50 - dm.height / 2)), dm)
        img.alpha_composite(orn.fill_mask(md, orn.gradient_img(n, n, [(0, (150, 84, 40)), (1, (86, 42, 18))], "v")))
        _mask_outline(img, md, (60, 28, 12), 2 * u * SS)
    mb = Image.new("L", (n, n), 0)                                                      # basket
    ImageDraw.Draw(mb).polygon([(n * 0.14, n * 0.56), (n * 0.86, n * 0.56), (n * 0.76, n * 0.88), (n * 0.24, n * 0.88)], fill=255)
    img.alpha_composite(orn.fill_mask(mb, orn.gradient_img(n, n, [(0, (204, 156, 92)), (1, (150, 104, 54))], "v")))
    _mask_outline(img, mb, (96, 62, 28), 3 * u * SS)
    d = ImageDraw.Draw(img)
    for k in range(1, 4):                                                               # weave
        y = n * (0.56 + k * 0.08)
        inset = (y - n * 0.56) / (n * 0.32) * n * 0.10
        d.line([(n * 0.14 + inset, y), (n * 0.86 - inset, y)], fill=(120, 80, 38, 255), width=w)
    for k in range(1, 8):
        x0 = n * (0.14 + k * 0.09)
        x1 = n * (0.24 + k * 0.065)
        d.line([(x0, n * 0.56), (x1, n * 0.88)], fill=(120, 80, 38, 200), width=max(1, w // 2))
    d.rounded_rectangle([n * 0.12, n * 0.54, n * 0.88, n * 0.60], radius=n * 0.03, fill=(176, 126, 66, 255),
                        outline=(96, 62, 28, 255), width=w)
    return orn.premul_resize(_fit(img, 0.86), (int(s), int(s)))


ICONS = {"fist": icon_fist, "dua": icon_dua, "flame": icon_flame, "handshake": icon_handshake, "cry": icon_cry,
         "rain_sprout": icon_rain_sprout, "fruits": icon_fruits, "whisper": icon_whisper,
         "shout": icon_shout, "help_hand": icon_help_hand, "gift": icon_gift, "wheat": icon_wheat,
         "blessing_hands": icon_blessing_hands,
         "kisra": icon_kisra, "rome": icon_rome, "worshipper": icon_worshipper, "worshippers": icon_worshippers, "medal": icon_medal, "mosque": icon_mosque,
         "door_closed": icon_door_closed, "door_open": icon_door_open, "arm": icon_arm, "scale": icon_scale, "prayer_rug": icon_prayer_rug, "crown": icon_crown, "helmet": icon_helmet, "armor": icon_armor, "flag": icon_flag, "swords": icon_swords, "tasbih": icon_tasbih, "heart": icon_heart, "quran": icon_quran, "sun": icon_sun, "moon": icon_moon,
         "shield": icon_shield, "bolt": icon_bolt, "storm": icon_storm, "lantern": icon_lantern,
         "mountain": icon_mountain, "drone": icon_drone, "cannon": icon_cannon}

# subtitles: Noto Sans Arabic Bold, the owner's choice: plain, clear on a phone, and it
# draws every Kurdish letter (ێ ۆ ڕ ڵ ڤ ە) right. Reem Kufi stays for labels and titles.
style.FONTS["sub"] = ("NotoSansArabic-Bold.ttf", None)
style.FONTS["sub_reg"] = ("NotoSansArabic-Medium.ttf", None)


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
