"""Icons: Clash Royale game images from the asset pack (assets/cr, see manifest.json),
plus procedural cartoon icons as a fallback (prefix "draw:").

icon("chest_legendary", 420)  -> RGBA sprite (cached)
  CR pack names: chest_*, lucky_chest*, pass_royale, gold, gold_crate*, magic_coin, wild_*,
                 token_*, tower_*, emote_*, card_<card>, chr_<character>, trophy, ... (manifest.json)
  generic aliases: chest[:wood|purple|gold|blue], coins, coin, crown, badge, trophy, gift, gem, star,
                   card:<card> -> CR images where the pack has a good one
  draw:<name>  -> procedural icon (chest, coins, coin, crown, trophy, star, gem, gift, badge, card)
  a path to a PNG/JPG -> the user's own image
"""
import json
import os

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

from .style import C

INK = C["ink"]
GOLD = [(255, 246, 170), (255, 214, 60), (246, 160, 10), (200, 104, 0)]
GOLD_D = [(240, 190, 50), (196, 120, 10), (150, 76, 0)]
WOOD = [(214, 136, 66), (170, 92, 40), (118, 58, 24)]
WOOD_L = [(232, 160, 84), (190, 110, 50), (140, 70, 30)]
PURPLE = [(222, 150, 255), (160, 80, 240), (98, 36, 170)]
BLUE = [(150, 214, 255), (66, 140, 240), (30, 70, 180)]
RED = [(255, 150, 140), (236, 60, 64), (160, 20, 40)]
GREEN = [(190, 255, 150), (90, 210, 70), (30, 130, 40)]
CHEST_SKINS = {
    "wood": (WOOD_L, WOOD, GOLD),
    "purple": (PURPLE, [(150, 70, 230), (110, 44, 190), (70, 24, 130)], GOLD),
    "blue": (BLUE, [(70, 130, 230), (40, 90, 200), (24, 56, 150)], GOLD),
    "gold": (GOLD, GOLD_D, [(255, 255, 230), (220, 230, 255), (160, 170, 210)]),
}
GEMS = {"purple": PURPLE, "green": GREEN, "red": RED, "blue": BLUE}


class Painter:
    def __init__(self, S, ss=2, aspect=1.0):
        self.S = S
        self.D = S * ss
        self.Dw, self.Dh = self.D, int(self.D * aspect)
        self.im = Image.new("RGBA", (self.Dw, self.Dh), (0, 0, 0, 0))

    # unit coords -> px
    def P(self, pts):
        return [(x * self.Dw, y * self.Dh) for x, y in pts]

    def B(self, box):
        x0, y0, x1, y1 = box
        return (x0 * self.Dw, y0 * self.Dh, x1 * self.Dw, y1 * self.Dh)

    def mask(self):
        return Image.new("L", (self.Dw, self.Dh), 0)

    def m_poly(self, pts):
        m = self.mask()
        ImageDraw.Draw(m).polygon(self.P(pts), fill=255)
        return m

    def m_ell(self, box):
        m = self.mask()
        ImageDraw.Draw(m).ellipse(self.B(box), fill=255)
        return m

    def m_rrect(self, box, r):
        m = self.mask()
        ImageDraw.Draw(m).rounded_rectangle(self.B(box), r * self.D, fill=255)
        return m

    def m_line(self, pts, w):
        m = self.mask()
        ImageDraw.Draw(m).line(self.P(pts), fill=255, width=int(w * self.D), joint="curve")
        for x, y in self.P([pts[0], pts[-1]]):
            r = w * self.D / 2
            ImageDraw.Draw(m).ellipse((x - r, y - r, x + r, y + r), fill=255)
        return m

    def m_arc(self, box, a0, a1, w):
        m = self.mask()
        ImageDraw.Draw(m).arc(self.B(box), a0, a1, fill=255, width=int(w * self.D))
        return m

    @staticmethod
    def union(*ms):
        out = ms[0]
        for m in ms[1:]:
            out = ImageChops.lighter(out, m)
        return out

    @staticmethod
    def sub(a, b):
        return ImageChops.subtract(a, b)

    @staticmethod
    def inter(a, b):
        return ImageChops.multiply(a, b)

    def dilate(self, m, w):
        r = w * self.D
        if r < 1:
            return m
        b = m.filter(ImageFilter.GaussianBlur(r * 0.55))
        return b.point(lambda v: 255 if v > 10 else int(v * 25)).filter(ImageFilter.GaussianBlur(1))

    def shift(self, m, dx, dy):
        return ImageChops.offset(m, int(dx * self.Dw), int(dy * self.Dh))

    def fill(self, m, stops, ow=0.022, outline=INK, horiz=False):
        """Outline (dilated, ink) then vertical gradient fill over the mask's bbox."""
        if ow:
            om = self.dilate(m, ow)
            lay = Image.new("RGBA", self.im.size, tuple(outline) + (255,))
            lay.putalpha(om)
            self.im.alpha_composite(lay)
        self.grad(m, stops, horiz)

    def grad(self, m, stops, horiz=False, alpha=1.0):
        bb = m.getbbox()
        if not bb:
            return
        x0, y0, x1, y1 = bb
        n = (x1 - x0) if horiz else (y1 - y0)
        ys = np.linspace(0, 1, max(1, n))
        pos = np.linspace(0, 1, len(stops))
        cols = np.array([s[:3] for s in stops], float)
        g = np.stack([np.interp(ys, pos, cols[:, c]) for c in range(3)], 1).astype(np.uint8)
        arr = np.zeros((self.Dh, self.Dw, 3), np.uint8)
        if horiz:
            arr[:, x0:x1] = g[None, :, :]
            arr[:, :x0] = g[0]
            arr[:, x1:] = g[-1]
        else:
            arr[y0:y1] = g[:, None, :]
            arr[:y0] = g[0]
            arr[y1:] = g[-1]
        lay = Image.fromarray(arr, "RGB").convert("RGBA")
        lay.putalpha(m if alpha >= 1 else m.point(lambda v: int(v * alpha)))
        self.im.alpha_composite(lay)

    def color(self, m, col, alpha=1.0):
        lay = Image.new("RGBA", self.im.size, tuple(col[:3]) + (255,))
        lay.putalpha(m if alpha >= 1 else m.point(lambda v: int(v * alpha)))
        self.im.alpha_composite(lay)

    def gloss(self, m, box, alpha=0.55, blur=0.01):
        """Soft white highlight clipped to mask m."""
        g = self.m_ell(box).filter(ImageFilter.GaussianBlur(blur * self.D))
        self.color(self.inter(g, m), (255, 255, 255), alpha)

    def shade_bottom(self, m, dy=0.03, col=(0, 0, 0), alpha=0.25):
        rim = self.sub(m, self.shift(m, 0, -dy))
        self.color(rim.filter(ImageFilter.GaussianBlur(dy * self.D * 0.3)), col, alpha)

    def sparkle(self, cx, cy, r, alpha=1.0):
        pts = []
        import math
        for k in range(8):
            a = k * math.pi / 4
            rr = r if k % 2 == 0 else r * 0.22
            pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
        m = self.m_poly(pts).filter(ImageFilter.GaussianBlur(1.5))
        self.color(m, (255, 255, 240), alpha)

    def out(self):
        im = self.im.resize((self.S, int(self.S * self.Dh / self.Dw)), Image.LANCZOS)
        bb = im.getchannel("A").getbbox()
        return im.crop(bb) if bb else im


# ------------------------------------------------------------------ icons

def draw_coin(p, cx, cy, r, emblem=True, ow=0.02):
    m = p.m_ell((cx - r, cy - r, cx + r, cy + r))
    p.fill(m, [(232, 150, 20), (190, 100, 0)], ow)
    r2 = r * 0.86
    face = p.m_ell((cx - r2, cy - r2 - r * 0.04, cx + r2, cy + r2 - r * 0.04))
    p.grad(face, GOLD)
    r3 = r * 0.62
    ring = p.sub(p.m_ell((cx - r3, cy - r3 - r * 0.04, cx + r3, cy + r3 - r * 0.04)),
                 p.m_ell((cx - r3 * 0.86, cy - r3 * 0.86 - r * 0.04, cx + r3 * 0.86, cy + r3 * 0.86 - r * 0.04)))
    p.color(ring, (214, 128, 0), 0.8)
    if emblem:
        s = r * 0.42
        y = cy - r * 0.04
        crown = p.m_poly([(cx - s, y + s * 0.5), (cx - s, y - s * 0.45), (cx - s * 0.45, y),
                          (cx, y - s * 0.7), (cx + s * 0.45, y), (cx + s, y - s * 0.45), (cx + s, y + s * 0.5)])
        p.color(crown, (214, 128, 0), 0.9)
    p.gloss(face, (cx - r * 0.7, cy - r * 0.85, cx + r * 0.2, cy - r * 0.2), 0.55)


def ic_coin(S):
    p = Painter(S)
    draw_coin(p, 0.5, 0.5, 0.42, ow=0.03)
    return p.out()


def ic_coins(S):
    p = Painter(S)
    ow = 0.016

    def stack(cx, base, n, rx=0.17, ry=0.06, h=0.05):
        for k in range(n):
            y = base - k * h
            side = p.union(p.m_rrect((cx - rx, y - ry, cx + rx, y + ry), 0.0),
                           p.m_ell((cx - rx, y, cx + rx, y + 2 * ry)))
            side = p.inter(side, p.union(p.m_rrect((cx - rx, y, cx + rx, y + ry), 0.0),
                                         p.m_ell((cx - rx, y, cx + rx, y + 2 * ry))))
            body = p.union(p.m_ell((cx - rx, y - ry, cx + rx, y + ry)),
                           p.m_rrect((cx - rx, y, cx + rx, y + ry), 0), p.m_ell((cx - rx, y, cx + rx, y + 2 * ry)))
            p.fill(body, [(236, 150, 20), (186, 96, 0)], ow)
            top = p.m_ell((cx - rx, y - ry, cx + rx, y + ry))
            p.grad(top, GOLD)
            inner = p.m_ell((cx - rx * 0.65, y - ry * 0.62, cx + rx * 0.65, y + ry * 0.62))
            p.color(inner, (226, 140, 0), 0.45)
        return base - (n - 1) * h - ry

    stack(0.30, 0.80, 5)
    stack(0.70, 0.82, 4)
    stack(0.50, 0.86, 8)
    draw_coin(p, 0.24, 0.78, 0.13, ow=ow)
    draw_coin(p, 0.78, 0.80, 0.11, ow=ow)
    p.sparkle(0.62 * p.Dw, 0.30 * p.Dh, 0.07 * p.D)
    return p.out()


def ic_chest(S, skin="wood"):
    lidc, bodyc, metal = CHEST_SKINS.get(skin, CHEST_SKINS["wood"])
    p = Painter(S)
    ow = 0.024
    # body
    body = p.m_rrect((0.12, 0.47, 0.88, 0.88), 0.04)
    p.fill(body, bodyc, ow)
    for y in (0.62, 0.75):
        p.color(p.m_rrect((0.14, y, 0.86, y + 0.012), 0.004), INK, 0.35)
    # lid (rounded top)
    lid = p.union(p.m_ell((0.12, 0.16, 0.88, 0.62)))
    lid = p.inter(lid, p.m_rrect((0.0, 0.0, 1.0, 0.50), 0))
    lid = p.union(lid, p.m_rrect((0.12, 0.38, 0.88, 0.50), 0.0))
    p.fill(lid, lidc, ow)
    p.gloss(lid, (0.22, 0.18, 0.62, 0.34), 0.35, 0.02)
    # metal bands
    for x0 in (0.20, 0.70):
        band = p.inter(p.union(lid, body), p.m_rrect((x0, 0.0, x0 + 0.10, 1.0), 0))
        p.fill(band, metal, 0.012)
        for y in (0.30, 0.58, 0.80):
            p.color(p.m_ell((x0 + 0.035, y, x0 + 0.065, y + 0.03)), INK, 0.6)
    rim = p.m_rrect((0.09, 0.45, 0.91, 0.53), 0.02)
    p.fill(rim, metal, 0.016)
    p.gloss(rim, (0.12, 0.44, 0.7, 0.49), 0.5, 0.006)
    foot = p.m_rrect((0.09, 0.82, 0.91, 0.90), 0.02)
    p.fill(foot, metal, 0.016)
    # lock
    lock = p.m_rrect((0.40, 0.42, 0.60, 0.66), 0.035)
    p.fill(lock, metal, 0.02)
    kh = p.union(p.m_ell((0.475, 0.49, 0.525, 0.54)), p.m_poly([(0.49, 0.52), (0.51, 0.52), (0.52, 0.60), (0.48, 0.60)]))
    p.color(kh, INK, 0.9)
    p.gloss(lock, (0.41, 0.42, 0.53, 0.50), 0.6, 0.005)
    # light leaking from the lid seam
    seam = p.m_rrect((0.16, 0.43, 0.84, 0.46), 0.01).filter(ImageFilter.GaussianBlur(0.01 * p.D))
    p.color(seam, (255, 240, 170), 0.55)
    p.sparkle(0.80 * p.Dw, 0.20 * p.Dh, 0.07 * p.D)
    p.sparkle(0.24 * p.Dw, 0.36 * p.Dh, 0.04 * p.D, 0.8)
    return p.out()


def ic_crown(S):
    p = Painter(S)
    pts = [(0.15, 0.70), (0.10, 0.30), (0.32, 0.48), (0.50, 0.18), (0.68, 0.48), (0.90, 0.30), (0.85, 0.70)]
    spikes = p.m_poly(pts)
    band = p.m_rrect((0.13, 0.62, 0.87, 0.82), 0.04)
    p.fill(p.union(spikes, band), GOLD, 0.026)
    p.grad(band, [(255, 214, 60), (226, 140, 0), (186, 96, 0)])
    p.shade_bottom(spikes, 0.04, (160, 70, 0), 0.35)
    for (x, y) in [(0.10, 0.30), (0.50, 0.18), (0.90, 0.30)]:
        b = p.m_ell((x - 0.05, y - 0.05, x + 0.05, y + 0.05))
        p.fill(b, GOLD, 0.018)
        p.gloss(b, (x - 0.04, y - 0.045, x + 0.01, y - 0.005), 0.8, 0.003)
    for (x, col) in [(0.30, BLUE), (0.50, RED), (0.70, BLUE)]:
        j = p.m_ell((x - 0.055, 0.66, x + 0.055, 0.78))
        p.fill(j, col, 0.014)
        p.gloss(j, (x - 0.04, 0.665, x + 0.01, 0.705), 0.8, 0.003)
    p.gloss(spikes, (0.2, 0.35, 0.55, 0.5), 0.35, 0.02)
    p.sparkle(0.70 * p.Dw, 0.24 * p.Dh, 0.06 * p.D)
    return p.out()


def ic_trophy(S):
    p = Painter(S)
    ow = 0.024
    hl = p.m_arc((0.08, 0.20, 0.42, 0.56), 90, 270, 0.07)
    hr = p.m_arc((0.58, 0.20, 0.92, 0.56), 270, 90, 0.07)
    p.fill(p.union(hl, hr), GOLD_D, ow)
    cup = p.union(p.m_poly([(0.22, 0.16), (0.78, 0.16), (0.74, 0.40), (0.58, 0.58), (0.42, 0.58), (0.26, 0.40)]),
                  p.m_ell((0.22, 0.20, 0.78, 0.60)))
    cup = p.inter(cup, p.m_rrect((0, 0.16, 1, 0.62), 0))
    stem = p.m_poly([(0.45, 0.56), (0.55, 0.56), (0.58, 0.72), (0.42, 0.72)])
    base1 = p.m_rrect((0.30, 0.70, 0.70, 0.78), 0.02)
    base2 = p.m_rrect((0.24, 0.77, 0.76, 0.90), 0.025)
    p.fill(p.union(cup, stem, base1), GOLD, ow)
    p.fill(base2, PURPLE, ow)
    p.color(p.m_rrect((0.36, 0.81, 0.64, 0.86), 0.01), (255, 214, 60), 0.9)
    rim = p.m_ell((0.22, 0.12, 0.78, 0.21))
    p.fill(rim, [(255, 230, 120), (220, 140, 0)], 0.014)
    p.color(p.m_ell((0.26, 0.135, 0.74, 0.195)), (170, 86, 0), 0.9)
    star = _star_pts(0.5, 0.36, 0.10, 0.045)
    p.fill(p.m_poly(star), [(255, 255, 230), (255, 220, 90)], 0.01, outline=(190, 100, 0))
    p.gloss(cup, (0.27, 0.22, 0.42, 0.46), 0.55, 0.01)
    p.sparkle(0.76 * p.Dw, 0.18 * p.Dh, 0.07 * p.D)
    return p.out()


def _star_pts(cx, cy, R, r, n=5, rot=-90):
    import math
    pts = []
    for k in range(n * 2):
        a = math.radians(rot + k * 180 / n)
        rr = R if k % 2 == 0 else r
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return pts


def ic_star(S):
    p = Painter(S)
    m = p.m_poly(_star_pts(0.5, 0.54, 0.44, 0.2)).filter(ImageFilter.GaussianBlur(0.012 * p.D)).point(
        lambda v: 255 if v > 110 else 0)
    p.fill(m, GOLD, 0.03)
    p.gloss(m, (0.3, 0.2, 0.6, 0.5), 0.45, 0.02)
    return p.out()


def ic_gem(S, col="purple"):
    c = GEMS.get(col, PURPLE)
    p = Painter(S)
    top = [(0.28, 0.24), (0.72, 0.24), (0.90, 0.42), (0.10, 0.42)]
    whole = p.m_poly([(0.28, 0.24), (0.72, 0.24), (0.90, 0.42), (0.50, 0.88), (0.10, 0.42)])
    p.fill(whole, c, 0.028)
    light = tuple(min(255, int(v * 1.12 + 30)) for v in c[0])
    p.color(p.m_poly(top), light, 0.75)
    p.color(p.m_poly([(0.40, 0.24), (0.60, 0.24), (0.66, 0.42), (0.34, 0.42)]), (255, 255, 255), 0.35)
    p.color(p.m_poly([(0.10, 0.42), (0.34, 0.42), (0.50, 0.88)]), c[2], 0.45)
    p.color(p.m_poly([(0.66, 0.42), (0.90, 0.42), (0.50, 0.88)]), c[2], 0.7)
    p.color(p.m_poly([(0.34, 0.42), (0.66, 0.42), (0.50, 0.88)]), c[1], 0.3)
    for a, b in [((0.34, 0.42), (0.50, 0.88)), ((0.66, 0.42), (0.50, 0.88)), ((0.10, 0.42), (0.90, 0.42)),
                 ((0.40, 0.24), (0.34, 0.42)), ((0.60, 0.24), (0.66, 0.42))]:
        p.color(p.m_line([a, b], 0.008), INK, 0.35)
    p.sparkle(0.36 * p.Dw, 0.30 * p.Dh, 0.08 * p.D)
    return p.out()


def ic_gift(S, col="red"):
    box_c = {"red": RED, "purple": PURPLE, "blue": BLUE, "green": GREEN}.get(col, RED)
    p = Painter(S)
    ow = 0.024
    loopL = p.m_ell((0.22, 0.12, 0.50, 0.40))
    loopR = p.m_ell((0.50, 0.12, 0.78, 0.40))
    p.fill(p.union(loopL, loopR), GOLD, ow)
    p.color(p.m_ell((0.29, 0.20, 0.45, 0.33)), (190, 100, 0), 0.9)
    p.color(p.m_ell((0.55, 0.20, 0.71, 0.33)), (190, 100, 0), 0.9)
    box = p.m_rrect((0.17, 0.46, 0.83, 0.88), 0.03)
    p.fill(box, box_c, ow)
    lid = p.m_rrect((0.12, 0.34, 0.88, 0.50), 0.03)
    p.fill(lid, [tuple(min(255, v + 30) for v in box_c[0]), box_c[1]], ow)
    rib = p.inter(p.union(box, lid), p.m_rrect((0.44, 0, 0.56, 1), 0))
    p.fill(rib, GOLD, 0.012)
    knot = p.m_rrect((0.43, 0.28, 0.57, 0.40), 0.03)
    p.fill(knot, GOLD, 0.016)
    p.gloss(lid, (0.16, 0.35, 0.5, 0.42), 0.4, 0.006)
    p.sparkle(0.82 * p.Dw, 0.26 * p.Dh, 0.06 * p.D)
    return p.out()


def ic_badge(S):
    p = Painter(S, aspect=1.15)
    shape = p.union(p.m_rrect((0.12, 0.08, 0.88, 0.62), 0.08),
                    p.m_poly([(0.12, 0.55), (0.88, 0.55), (0.50, 0.90)]))
    p.fill(shape, GOLD, 0.03)
    inner = p.union(p.m_rrect((0.20, 0.16, 0.80, 0.58), 0.05), p.m_poly([(0.20, 0.52), (0.80, 0.52), (0.50, 0.80)]))
    p.color(p.sub(inner, p.dilate(p.m_rrect((0.25, 0.21, 0.75, 0.55), 0.04), 0.0)), (220, 140, 0), 0.5)
    s, cx, y = 0.18, 0.5, 0.40
    crown = p.union(p.m_poly([(cx - s, y + s * 0.45), (cx - s * 1.05, y - s * 0.5), (cx - s * 0.45, y - s * 0.05),
                              (cx, y - s * 0.75), (cx + s * 0.45, y - s * 0.05), (cx + s * 1.05, y - s * 0.5),
                              (cx + s, y + s * 0.45)]))
    p.fill(crown, [(255, 236, 140), (240, 170, 20)], 0.016, outline=(150, 70, 0))
    p.fill(p.m_ell((cx - 0.035, y + 0.0, cx + 0.035, y + 0.07)), BLUE, 0.008)
    p.gloss(shape, (0.18, 0.1, 0.55, 0.3), 0.45, 0.015)
    return p.out()


def ic_card(S, inner="draw:crown", frame="gold"):
    p = Painter(S, aspect=1.2)
    fr = GOLD if frame == "gold" else [(240, 244, 255), (176, 190, 220), (110, 120, 160)]
    outer = p.m_rrect((0.06, 0.05, 0.94, 0.95), 0.10)
    p.fill(outer, fr, 0.03)
    inn = p.m_rrect((0.14, 0.12, 0.86, 0.88), 0.07)
    bg = {"crown": PURPLE, "gem": BLUE, "star": PURPLE, "coin": BLUE, "chest": PURPLE, "gift": BLUE,
          "trophy": BLUE}.get(inner, PURPLE)
    p.grad(inn, [tuple(min(255, int(v * 0.8)) for v in bg[1]), bg[2], tuple(int(v * 0.6) for v in bg[2])])
    p.color(p.m_ell((0.1, 0.1, 0.9, 0.6)).filter(ImageFilter.GaussianBlur(0.08 * p.D)), (255, 255, 255), 0.18)
    im = p.out()
    ic = icon(inner if inner.startswith("draw:") else "draw:" + inner, int(S * 0.62))
    out = im.copy()
    out.alpha_composite(ic, ((im.width - ic.width) // 2, (im.height - ic.height) // 2))
    return out


CR_DIR = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "cr"))
_CR = None
ALIASES = {
    "chest": "chest_magical", "chest:wood": "chest_wooden", "chest:purple": "chest_magical",
    "chest:gold": "chest_gold", "chest:blue": "chest_giant", "chest:legendary": "chest_legendary",
    "coins": "gold_crate", "coin": "magic_coin", "crown": "pass_royale", "badge": "pass_royale",
    "pass": "pass_royale", "trophy": "trophy", "gift": "lucky_drop", "lucky": "lucky_chest",
    "gem": "draw:gem:green", "star": "draw:star",
}


def cr_manifest():
    global _CR
    if _CR is None:
        p = os.path.join(CR_DIR, "manifest.json")
        _CR = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
    return _CR


def cr_names(kind=None):
    return sorted(n for n, v in cr_manifest().items() if kind is None or v.get("kind") == kind)


def resolve(name):
    """Generic/alias name -> CR pack name, 'draw:<icon>' or the name itself."""
    if name in cr_manifest() or name.startswith("draw:"):
        return name
    if name.startswith("card:"):
        key = "card_" + name[5:].replace("-", "_")
        if key in cr_manifest():
            return key
        return "draw:" + name if name[5:].partition(":")[0] in ICONS else "draw:card:crown"
    a = ALIASES.get(name)
    if a and (a.startswith("draw:") or a in cr_manifest()):
        return a
    nm = name.partition(":")[0]
    return "draw:" + name if nm in ICONS else name


def anim_name(name):
    """The animated version of an emote, if the pack has one (from emote_from_recording.py)."""
    r = resolve(name) if name else ""
    for cand in (r, r + "_anim"):
        if cr_manifest().get(cand, {}).get("kind") == "emote_anim":
            return cand
    return None


_SEQ = {}


def load_sequence(name, size):
    """All frames of an animated emote, scaled so the longer side = size. -> (frames, fps)"""
    key = (name, int(size))
    if key not in _SEQ:
        from PIL import ImageSequence
        meta = cr_manifest()[name]
        src = Image.open(os.path.join(CR_DIR, meta["file"]))
        frames = []
        for fr in ImageSequence.Iterator(src):
            im = fr.convert("RGBA")
            s = min(3.0, size / max(im.width, im.height))
            frames.append(im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS))
        _SEQ[key] = (frames, float(meta.get("fps", 30)))
    return _SEQ[key]


def load_cr(name, size):
    if cr_manifest()[name].get("kind") == "emote_anim":      # static use: the last (final pose) frame
        frames, _ = load_sequence(name, size)
        return frames[-1]
    im = Image.open(os.path.join(CR_DIR, cr_manifest()[name]["file"])).convert("RGBA")
    s = size / max(im.width, im.height)
    s = min(s, 3.0)                        # never blow small game icons up into mush
    im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
    if s > 1.3:
        im = im.filter(ImageFilter.UnsharpMask(2, 60, 2))
    return im


ICONS = {"coin": ic_coin, "coins": ic_coins, "chest": ic_chest, "crown": ic_crown, "trophy": ic_trophy,
         "star": ic_star, "gem": ic_gem, "gift": ic_gift, "badge": ic_badge, "card": ic_card}
_CACHE = {}


def load_image_icon(path, size):
    im = Image.open(path).convert("RGBA")
    bb = im.getchannel("A").getbbox()
    if bb:
        im = im.crop(bb)
    s = size / max(im.width, im.height)
    return im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)


def icon(name, size, base_dir=None):
    key = (name, int(size), base_dir)
    if key in _CACHE:
        return _CACHE[key]
    path = name if os.path.isabs(name) or base_dir is None else os.path.join(base_dir, name)
    if os.path.splitext(name)[1].lower() in (".png", ".jpg", ".jpeg", ".webp") and os.path.exists(path):
        im = load_image_icon(path, size)
    elif resolve(name) in cr_manifest():
        im = load_cr(resolve(name), size)
    else:
        r = resolve(name)
        nm, _, var = (r[5:] if r.startswith("draw:") else r).partition(":")
        fn = ICONS.get(nm)
        if fn is None:
            raise ValueError(f"unknown icon '{name}'. CR pack: see assets/cr/manifest.json; "
                             f"drawn: {', '.join('draw:' + k for k in ICONS)}")
        S = int(size)
        im = fn(S, var) if var else fn(S)
        s = size / max(im.width, im.height)
        if abs(s - 1) > 0.01:
            im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
    _CACHE[key] = im
    return im
