"""Story scenes: small animated pictures that act out what the speaker says (owner, Dec 2026:
«تشتێ وەسا چێکە وەک حێشترا»), with no people in them. Each one plays inside the same
deckled photo card as `footage`, pinned to the archive board, with an optional hanging tag
(`label`, `label_at`) and gold `heading`.

  {"type": "story", "story": "caravan", "label": "کاروان", "label_at": 12.4}

  caravan  camels walking right to left along a desert ridge at sunset, palms, drifting sand
  cave     a mountain cave at night: a spider web spins across the mouth, a dove flies in
           and settles on its nest (the cave of Thawr, «ثانی اثنین اذ هما فی الغار»)
  kaaba    the Kaaba in 3D on the mataf, the camera slowly turning round it, birds circling
  coins    gold coins pour from a leather pouch and pile up (charity, wealth, spending)

Times in a story spec (label_at, web_at, dove_at, pour_at) are absolute, like name_at.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from . import archive as A
from . import orn
from . import scenes as S

place, prog, comp = S.place, S.prog, S.comp
ease_out, ease_io, ease_back = S.ease_out, S.ease_io, S.ease_back
K = 3          # supersampling for sprites drawn here


def _down(img, w, h):
    return orn.premul_resize(img, (int(round(w)), int(round(h))))


def _lerp(a, b, f):
    return tuple(int(round(x + (y - x) * f)) for x, y in zip(a, b))


def _vgrad(w, h, stops):
    """Vertical gradient image from [(pos 0..1, (r, g, b)), ...]."""
    ys = np.linspace(0, 1, h, dtype=np.float32)
    out = np.zeros((h, w, 3), np.float32)
    for c in range(3):
        out[..., c] = np.interp(ys, [p for p, _ in stops], [col[c] for _, col in stops])[:, None]
    return out


def _grain(arr, rng, amt=3.0):
    arr += rng.normal(0, amt, arr.shape[:2])[..., None]
    return arr


def _to_img(arr):
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def _bez(p0, p1, p2, n=24):
    out = []
    for i in range(n + 1):
        t = i / n
        a, b, c = (1 - t) ** 2, 2 * (1 - t) * t, t * t
        out.append((a * p0[0] + b * p1[0] + c * p2[0], a * p0[1] + b * p1[1] + c * p2[1]))
    return out


def _stroke(d, pts, w0, w1, fill):
    """Tapered stroke along a polyline (width w0 at the start, w1 at the end)."""
    left, right = [], []
    n = len(pts)
    for i, (x, y) in enumerate(pts):
        x0, y0 = pts[max(0, i - 1)]
        x1, y1 = pts[min(n - 1, i + 1)]
        dx, dy = x1 - x0, y1 - y0
        L = math.hypot(dx, dy) or 1
        nx, ny = -dy / L, dx / L
        w = (w0 + (w1 - w0) * i / max(1, n - 1)) / 2
        left.append((x + nx * w, y + ny * w))
        right.append((x - nx * w, y - ny * w))
    d.polygon(left + right[::-1], fill=fill)
    r0, r1 = w0 / 2, w1 / 2
    d.ellipse([pts[0][0] - r0, pts[0][1] - r0, pts[0][0] + r0, pts[0][1] + r0], fill=fill)
    d.ellipse([pts[-1][0] - r1, pts[-1][1] - r1, pts[-1][0] + r1, pts[-1][1] + r1], fill=fill)


# ================================================================== camel
def camel_sprite(phase, s, body=(40, 24, 18), far=(28, 17, 13), cloth=(112, 30, 24), gold=(214, 168, 84),
                 load=True):
    """A dromedary walking left (pacing gait), as a silhouette with a red saddle cloth.
    phase in radians (one stride per 2*pi); s = pixels per unit (body is ~300 units long).
    Returns (sprite, foot_y) where foot_y is the ground line in the sprite."""
    W, H = int(440 * s), int(380 * s)
    k = K
    img = Image.new("RGBA", (W * k, H * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    ox, oy = 230 * s * k, 350 * s * k          # ground point under the body centre
    bob = 4 * math.sin(2 * phase)

    def P(x, y):
        return (ox + x * s * k, oy + (y + bob) * s * k)

    def leg(hx, hy, ang, side_far, front):
        # hip (hx, hy); ang = swing (deg, + forward = to the left); the knee bends while the foot lifts
        lift = max(0.0, math.sin(math.radians(ang) * 3.2 + (0.6 if front else -0.6)))
        a1 = math.radians(ang)
        a2 = a1 + math.radians(-28 * lift if front else 30 * lift)
        L1, L2 = 78, 74
        kx, ky = hx - L1 * math.sin(a1), hy + L1 * math.cos(a1)
        fx, fy = kx - L2 * math.sin(a2), ky + L2 * math.cos(a2)
        fy = min(fy, -bob)
        col = far if side_far else body
        _stroke(d, [P(hx, hy), P(kx, ky)], 30 * s * k, 17 * s * k, col)
        _stroke(d, [P(kx, ky), P((kx + fx) / 2, (ky + fy) / 2), P(fx, fy)], 16 * s * k, 12 * s * k, col)
        d.ellipse([*P(fx - 13, fy - 7), *P(fx + 11, fy + 3)], fill=col)

    amp = 21
    sw_l = amp * math.sin(phase)                 # pace: both legs of one side swing together
    sw_r = amp * math.sin(phase + math.pi)
    leg(70, -150, sw_r, True, False)             # far side first
    leg(-62, -150, sw_r, True, True)
    # tail
    _stroke(d, _bez(P(100, -178), P(118, -150), P(108, -112), 10), 9 * s * k, 5 * s * k, body)
    d.ellipse([*P(100, -122), *P(116, -98)], fill=body)
    # body + hump + chest
    d.ellipse([*P(-100, -215), *P(104, -128)], fill=body)
    d.ellipse([*P(-58, -282), *P(72, -170)], fill=body)
    d.ellipse([*P(-108, -205), *P(-40, -132)], fill=body)
    # neck: down and forward, then up to the head (S curve)
    nod = 5 * math.sin(phase * 2 + 0.8)
    neck = _bez(P(-78, -182), P(-168, -160 + nod), P(-160, -262 + nod), 28)
    _stroke(d, neck, 50 * s * k, 26 * s * k, body)
    hx, hy = -172, -268 + nod
    d.ellipse([*P(hx - 32, hy - 15), *P(hx + 18, hy + 15)], fill=body)          # skull
    d.ellipse([*P(hx - 52, hy - 6), *P(hx - 16, hy + 16)], fill=body)           # muzzle
    d.polygon([P(hx + 4, hy - 12), P(hx + 14, hy - 30), P(hx + 16, hy - 10)], fill=body)   # ear
    if cloth is not None:
        # saddle cloth over the hump, gold trim and tassels
        cl = [P(-62, -232), P(-30, -268), P(40, -270), P(78, -232), P(74, -168), P(-56, -168)]
        d.polygon(cl, fill=cloth)
        d.line([P(-58, -176), P(72, -176)], fill=gold, width=max(1, int(5 * s * k)))
        d.line([P(-60, -226), P(-30, -262), P(40, -264), P(74, -228)], fill=gold, width=max(1, int(4 * s * k)))
        for i in range(7):
            x = -50 + i * 20
            sway = 3 * math.sin(phase * 2 + i)
            d.line([P(x, -170), P(x + sway, -150)], fill=gold, width=max(1, int(3 * s * k)))
            d.ellipse([*P(x + sway - 4, -154), *P(x + sway + 4, -144)], fill=gold)
        if load:
            # two bundles roped on the near side, a rolled rug on top
            d.rounded_rectangle([*P(-44, -230), *P(8, -184)], radius=20 * s * k, fill=(84, 56, 34))
            d.rounded_rectangle([*P(14, -234), *P(62, -186)], radius=20 * s * k, fill=(96, 64, 38))
            d.line([P(-44, -207), P(8, -207)], fill=(150, 112, 62), width=max(1, int(3 * s * k)))
            d.line([P(14, -210), P(62, -210)], fill=(150, 112, 62), width=max(1, int(3 * s * k)))
            d.rounded_rectangle([*P(-34, -290), *P(60, -266)], radius=12 * s * k, fill=(128, 44, 30))
            for x in (-20, 10, 40):
                d.line([P(x, -290), P(x, -266)], fill=gold, width=max(1, int(3 * s * k)))
    leg(70, -150, sw_l, False, False)            # near side on top
    leg(-62, -150, sw_l, False, True)
    out = _down(img, W, H)
    return _rim(out, s), oy / k


def _rim(sp, s, col=(255, 200, 120), dx=-2.5, dy=-2.5, op=0.75):
    """Warm rim light on the edges that face the sun (top left)."""
    a = np.asarray(sp.getchannel("A")).astype(np.float32)
    ox, oy = int(round(dx * max(1, s * 1.6))), int(round(dy * max(1, s * 1.6)))
    sh = np.zeros_like(a)
    H, W = a.shape
    ys, xs = slice(max(0, oy), H + min(0, oy)), slice(max(0, ox), W + min(0, ox))
    yd, xd = slice(max(0, -oy), H + min(0, -oy)), slice(max(0, -ox), W + min(0, -ox))
    sh[yd, xd] = a[ys, xs]
    rim = np.clip(a - sh, 0, 255) * op
    arr = np.asarray(sp).astype(np.float32)
    f = (rim / 255.0)[..., None]
    arr[..., :3] = arr[..., :3] * (1 - f) + np.array(col, np.float32) * f
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGBA")


def _palm(h, s, col):
    """A date palm silhouette, height h (px)."""
    W, H = int(h * 0.9), int(h * 1.05)
    k = K
    img = Image.new("RGBA", (W * k, H * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    bx, by = W * 0.5 * k, H * k
    top = (W * 0.56 * k, H * 0.12 * k)
    trunk = _bez((bx, by), (bx - h * 0.05 * k, H * 0.55 * k), top, 30)
    _stroke(d, trunk, h * 0.06 * k, h * 0.035 * k, col)
    for i in range(10):
        a = math.radians(-170 + i * 36 + (8 if i % 2 else 0))
        L = h * (0.42 if i % 2 else 0.36) * k
        droop = h * 0.16 * k
        end = (top[0] + L * math.cos(a), top[1] + L * math.sin(a) * 0.55 + droop)
        mid = (top[0] + L * 0.55 * math.cos(a), top[1] + L * 0.55 * math.sin(a) * 0.55 - droop * 0.5)
        pts = _bez(top, mid, end, 16)
        _stroke(d, pts, h * 0.035 * k, h * 0.004 * k, col)
        for j in range(3, 15, 2):            # leaflets
            x, y = pts[j]
            x2, y2 = pts[j + 1]
            nx, ny = -(y2 - y), (x2 - x)
            L2 = math.hypot(nx, ny) or 1
            ll = h * 0.07 * k * (1 - j / 18)
            d.line([(x, y), (x + nx / L2 * ll + (x2 - x) * 0.6, y + abs(ny / L2) * ll + 4 * k)], fill=col,
                   width=max(1, int(h * 0.008 * k)))
            d.line([(x, y), (x - nx / L2 * ll + (x2 - x) * 0.6, y + abs(ny / L2) * ll + 4 * k)], fill=col,
                   width=max(1, int(h * 0.008 * k)))
    for i in range(5):                        # date clusters
        cx, cy = top[0] + (i - 2) * h * 0.02 * k, top[1] + h * 0.05 * k
        d.ellipse([cx - h * 0.02 * k, cy - h * 0.01 * k, cx + h * 0.02 * k, cy + h * 0.05 * k], fill=col)
    return _down(img, W, H)


class Caravan:
    """Camels walking right to left along a dune ridge at sunset; the view tracks them,
    so the dunes, palms and sand slide right while the caravan stays in the picture."""

    def __init__(self, w, h, u, seed, spec):
        self.w, self.h, self.u = w, h, u
        rng = np.random.default_rng(seed)
        sky = _vgrad(w, h, [(0, (22, 36, 78)), (0.30, (70, 62, 112)), (0.50, (196, 104, 70)),
                            (0.60, (238, 162, 86)), (0.66, (250, 206, 128)), (1, (250, 206, 128))])
        self.sun_y = h * 0.60
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        dd = np.sqrt((xx - w * 0.38) ** 2 + (yy - self.sun_y) ** 2)
        sky += (np.clip(1 - dd / (w * 0.75), 0, 1) ** 2.5 * 70)[..., None] * np.array([1.0, 0.75, 0.35])
        sun = dd < w * 0.11
        sky[sun] = sky[sun] * 0.15 + np.array([255, 232, 170]) * 0.85
        for _ in range(70):                       # first stars in the dark top
            x, y = rng.uniform(0, w), rng.uniform(0, h * 0.25)
            r = rng.uniform(0.6, 1.6) * u
            sky[int(max(0, y - r)):int(y + r + 1), int(max(0, x - r)):int(x + r + 1)] += rng.uniform(60, 140)
        for i in range(4):                        # thin cloud bands
            cy = h * (0.42 + 0.045 * i)
            band = np.exp(-((yy - cy) / (h * 0.006)) ** 2) * np.clip(np.sin(xx / w * (3 + i) + i) + 0.2, 0, 1)
            sky += (band * 38)[..., None] * np.array([1.0, 0.8, 0.7])
        self.sky = _to_img(_grain(sky, rng, 2.5))
        self.fx_sun = (w * 0.38, self.sun_y)
        # dune layers: (base y, amplitude, wavelength, colour, parallax speed)
        self.layers = [(0.64, 0.025, 0.9, (150, 82, 70), 0.15), (0.72, 0.035, 0.7, (112, 58, 48), 0.35),
                       (0.83, 0.03, 1.1, (58, 30, 26), 1.0)]
        self.ridge_amp = 0.03
        self.phase0 = rng.uniform(0, 6)
        self.palms = [(_palm(h * 0.30, u, (104, 56, 46)), 0.25, 0.70, 0.80), (_palm(h * 0.21, u, (104, 56, 46)), 0.25, 0.705, 0.92),
                      (_palm(h * 0.34, u, (36, 18, 16)), 1.15, 0.90, 0.96)]
        self.n = int(spec.get("camels", 3))
        self.cs = 0.70 * u * (w / 840)
        self.cycle = 1.25                         # seconds per stride
        self.speed = 84 * self.cs                 # ground speed (px/s) matching the stride
        self.cache = {}
        self.dust = [(rng.uniform(0, 1), rng.uniform(0.56, 0.74), rng.uniform(0.3, 1.0)) for _ in range(26)]

    def ridge(self, x, scroll, base, amp, wl):
        X = (x + scroll) / (self.w * wl)
        return self.h * (base + amp * (math.sin(X * 2 * math.pi + self.phase0) * 0.7
                                       + math.sin(X * 4.3 * math.pi + 1.3) * 0.3))

    def _dune_layer(self, img, scroll, base, amp, wl, col):
        pts = [(x, self.ridge(x, scroll, base, amp, wl)) for x in range(0, self.w + 8, 8)]
        ImageDraw.Draw(img).polygon(pts + [(self.w, self.h), (0, self.h)], fill=col)

    def _camel(self, ph):
        key = int((ph % (2 * math.pi)) / (2 * math.pi) * 24) % 24
        if key not in self.cache:
            self.cache[key] = camel_sprite(key / 24 * 2 * math.pi, self.cs)
        return self.cache[key]

    def frame(self, t):
        w, h, u = self.w, self.h, self.u
        img = self.sky.copy().convert("RGBA")
        scroll = -t * self.speed                       # the view moves left with the camels
        for (base, amp, wl, col, par) in self.layers[:2]:
            self._dune_layer(img, scroll * par, base, amp, wl, col)
        for sp, par, yb, fx in self.palms[:2]:
            x = (w * fx + t * self.speed * par) % (w * 1.4) - w * 0.2
            comp(img, sp, x - sp.width / 2, h * yb - sp.height)
        base, amp, wl, col, par = self.layers[2]
        self._dune_layer(img, scroll, base, amp, wl, col)
        dr = ImageDraw.Draw(img)
        for j in range(7):                              # wind ripples on the near dune
            yb = h * (base + 0.035 + 0.02 * j)
            xo = (scroll + j * 130 * u) % (w * 0.7)
            for k2 in range(-1, 3):
                x1 = k2 * w * 0.7 - xo
                pts = [(x1 + i * 12 * u, yb + 5 * u * math.sin(i * 0.5 + j)) for i in range(26)]
                dr.line(pts, fill=(92, 52, 40), width=max(1, int(2 * u)))
        # the caravan, linked by a rope, lead camel on the left
        gap = 365 * self.cs
        x0 = w * 0.27 + 10 * u * math.sin(t * 0.6)
        heads = []
        for i in range(self.n):
            x = x0 + i * gap
            ph = 2 * math.pi * t / self.cycle + i * 1.7
            sp, fy = self._camel(ph)
            gy = self.ridge(x, scroll, base, amp, wl)
            comp(img, sp, x - 230 * self.cs, gy - fy + 6 * u)
            heads.append((x - 172 * self.cs, gy - 268 * self.cs + 6 * u, x + 105 * self.cs, gy - 150 * self.cs))
        d = ImageDraw.Draw(img)
        for i in range(1, len(heads)):
            hx, hy = heads[i][0] - 40 * self.cs, heads[i][1] + 10 * self.cs
            tx, ty = heads[i - 1][2], heads[i - 1][3]
            mid = ((hx + tx) / 2, max(hy, ty) + 30 * self.cs)
            d.line(_bez((tx, ty), mid, (hx, hy), 12), fill=(30, 18, 14), width=max(1, int(2.5 * u)))
        sp, par, yb, fx = self.palms[2]
        x = w * fx + t * self.speed * par                 # passes by in front, then is gone
        if x - sp.width / 2 < w:
            comp(img, sp, x - sp.width / 2, h * yb - sp.height + 40 * u)
        # drifting sand in the warm light
        for (fx, fy, sz) in self.dust:
            x = (fx * w + t * 60 * u * sz) % w
            y = fy * h + 6 * u * math.sin(t * 2 + fx * 9)
            r = (1.0 + 1.6 * sz) * u
            d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 214, 150, int(55 * sz)))
        return img.convert("RGB")


# ================================================================== cave
def dove_sprite(flap, s, col=(248, 246, 240), shade=(186, 188, 192), sitting=False):
    """A white dove flying left; flap in -1..1 (wings down .. up). sitting=True folds the wings."""
    W, H = int(240 * s), int(240 * s)
    k = K
    img = Image.new("RGBA", (W * k, H * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    ox, oy = W * 0.5 * k, H * 0.55 * k

    def P(x, y):
        return (ox + x * s * k, oy + y * s * k)

    def wing(th, c, dx=0.0):
        # leading edge from the shoulder to the tip, scalloped trailing edge back to the body
        sx, sy = -6 + dx, -8
        L = 100
        tx, ty = sx + 34 + dx * 0.3, sy - L * math.sin(th)
        lead = _bez(P(sx, sy), P(sx - 8, (sy + ty) / 2), P(tx, ty), 12)
        trail = []
        n = 6
        for i in range(n + 1):
            f = i / n
            bx = tx + (sx + 58 - tx) * f
            by = ty + (sy + 2 - ty) * f
            trail.append(P(bx + 10 * math.sin(f * math.pi), by))
        d.polygon(lead + trail, fill=c)
        for i in range(1, n):               # feather lines
            f = i / n
            bx = tx + (sx + 58 - tx) * f
            by = ty + (sy + 2 - ty) * f
            d.line([P(bx + 10 * math.sin(f * math.pi), by), P(sx + 10 + 20 * f, sy - 2)], fill=shade,
                   width=max(1, int(1.6 * s * k)))

    th = 1.15 * flap
    if not sitting:
        wing(th * 0.9, shade, dx=12)        # far wing
    d.polygon([P(46, -6), P(104, -20), P(112, -2), P(104, 14), P(46, 8)], fill=col)   # tail fan
    for yy in (-12, -2, 8):
        d.line([P(56, -1), P(106, yy)], fill=shade, width=max(1, int(1.4 * s * k)))
    d.ellipse([*P(-50, -22), *P(64, 22)], fill=col)                                     # body
    d.ellipse([*P(-60, -24), *P(-10, 18)], fill=col)                                    # breast
    d.ellipse([*P(-80, -44), *P(-40, -6)], fill=col)                                    # head
    d.polygon([P(-78, -26), P(-96, -21), P(-78, -16)], fill=(222, 150, 96))             # beak
    d.ellipse([*P(-68, -33), *P(-60, -25)], fill=(34, 26, 24))                          # eye
    if sitting:
        d.ellipse([*P(-28, -20), *P(70, 12)], fill=(232, 232, 230))
        for i in range(4):
            d.arc([*P(-20 + i * 18, -14), *P(40 + i * 18, 12)], 200, 300, fill=shade, width=max(1, int(1.6 * s * k)))
        d.line([P(-20, 20), P(-24, 34)], fill=(210, 120, 100), width=max(1, int(3 * s * k)))
        d.line([P(0, 20), P(-2, 34)], fill=(210, 120, 100), width=max(1, int(3 * s * k)))
    else:
        wing(th, col)                       # near wing
    return _down(img, W, H)


def _rock(w, h, seed, base=(86, 70, 62)):
    """A rounded boulder, lit from the upper right (moon), with a soft dark base."""
    rng = np.random.default_rng(seed)
    W, H = int(w), int(h)
    pts = []
    n = 14
    for i in range(n + 1):
        a = math.pi + math.pi * i / n
        rr = 1 + rng.normal(0, 0.06)
        pts.append((W / 2 + W / 2 * 0.96 * rr * math.cos(a), H * 0.98 + H * 0.95 * rr * math.sin(a)))
    m = Image.new("L", (W * K, H * K), 0)
    ImageDraw.Draw(m).polygon([(x * K, y * K) for x, y in pts], fill=255)
    m = m.resize((W, H), Image.LANCZOS)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nxp, nyp = (xx - W / 2) / (W / 2), (H - yy) / H                   # rough surface normal
    lit = np.clip(0.55 + 0.35 * nxp + 0.45 * nyp, 0.35, 1.25)
    facet = np.floor((xx / W * 3 + yy / H * 2 + rng.random())) % 2 * 0.06
    from . import bgs
    tex = bgs._smooth(H, W, max(3, W // 6), rng) * 0.18
    col = np.array(base, np.float32)[None, None, :] * (lit + facet + tex)[..., None]
    arr = np.zeros((H, W, 4), np.float32)
    arr[..., :3] = col
    arr[..., 3] = np.asarray(m)
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGBA")


def _web_threads(cx, cy, rx, ry, n=11, seed=3):
    rng = np.random.default_rng(seed)
    angs = [2 * math.pi * (i + rng.uniform(-0.25, 0.25)) / n for i in range(n)]
    return [(a, 0.85 + 0.15 * rng.random()) for a in angs]


class Cave:
    """Night on the mountain: the cave mouth, a spider web spinning across it, a dove that
    flies in and sits on its nest by the entrance."""

    def __init__(self, w, h, u, seed, spec):
        from . import bgs
        self.w, self.h, self.u = w, h, u
        self.start = float(spec.get("start", 0))
        self.web_at = float(spec.get("web_at", self.start + 0.4)) - self.start
        self.dove_at = float(spec.get("dove_at", self.start + 1.0)) - self.start
        rng = np.random.default_rng(seed)
        sc = w / 840
        sky = _vgrad(w, h, [(0, (8, 14, 36)), (0.40, (20, 32, 70)), (0.62, (44, 56, 100)), (1, (44, 56, 100))])
        for _ in range(170):
            x, y = rng.uniform(0, w), rng.uniform(0, h * 0.5)
            r = rng.uniform(0.5, 1.7) * u
            sky[int(max(0, y - r)):int(y + r + 1), int(max(0, x - r)):int(x + r + 1)] += rng.uniform(70, 170)
        img = _to_img(_grain(sky, rng, 2)).convert("RGBA")
        mx, my = w * 0.76, h * 0.13
        place(img, orn.glow(int(170 * u * sc), (250, 230, 170), 0.35), mx, my)
        m = Image.new("RGBA", (int(130 * u * K * sc), int(130 * u * K * sc)), (0, 0, 0, 0))
        md = ImageDraw.Draw(m)
        R, c = 52 * u * K * sc, 65 * u * K * sc
        md.ellipse([c - R, c - R, c + R, c + R], fill=(250, 238, 190, 255))
        md.ellipse([c - R + 28 * u * K * sc, c - R - 10 * u * K * sc, c + R + 28 * u * K * sc, c + R - 10 * u * K * sc],
                   fill=(0, 0, 0, 0))
        place(img, _down(m, 130 * u * sc, 130 * u * sc), mx, my)
        d = ImageDraw.Draw(img)
        far = [(x, h * (0.47 + 0.05 * math.sin(x / w * 5.2 + 1) + 0.015 * math.sin(x / w * 17))) for x in range(0, w + 6, 6)]
        d.polygon(far + [(w, h), (0, h)], fill=(28, 34, 60))
        # the mountain: broad and rounded, rocky edge
        mtn = []
        for x in range(0, w + 4, 4):
            f = x / w
            y = h * (0.24 + 0.36 * abs(2 * f - 1.06) ** 1.7 + 0.012 * math.sin(f * 23 + 1) + 0.006 * math.sin(f * 61))
            mtn.append((x, y))
        mi = Image.new("L", (w, h), 0)
        ImageDraw.Draw(mi).polygon(mtn + [(w, h), (0, h)], fill=255)
        mask = np.asarray(mi) > 0
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        n1 = bgs._smooth(h, w, max(8, int(90 * u)), rng)
        n2 = bgs._smooth(h, w, max(4, int(22 * u)), rng)
        lightx = np.clip((xx / w - 0.35) * 1.4, -0.4, 0.7)              # moonlight from the upper right
        rock = np.array([74, 60, 56], np.float32)[None, None, :] * (0.80 + 0.30 * n1[..., None] + 0.16 * n2[..., None]
                                                                     + 0.22 * lightx[..., None])
        arr = np.asarray(img).astype(np.float32)
        arr[mask, :3] = rock[mask]
        img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
        d = ImageDraw.Draw(img)
        d.line(mtn, fill=(122, 104, 96), width=max(1, int(2 * u)))       # moonlit skyline edge
        for _ in range(16):                                                # cracks
            x, y = rng.uniform(0.1, 0.9) * w, rng.uniform(0.40, 0.95) * h
            pts = [(x, y)]
            for _ in range(5):
                x += rng.normal(0, 14 * u); y += rng.uniform(8, 22) * u
                pts.append((x, y))
            d.line(pts, fill=(46, 36, 34), width=max(1, int(1.5 * u)))
        # the cave mouth: an organic opening, deep dark inside
        self.cx, self.cy = w * 0.50, h * 0.67
        self.rx, self.ry = w * 0.21, h * 0.15
        mouth = []
        ph = rng.uniform(0, 6)
        for i in range(90):
            a = math.pi + math.pi * i / 89
            rr = 1 + 0.06 * math.sin(3 * a + ph) + 0.035 * math.sin(7 * a + 2 * ph)
            mouth.append((self.cx + self.rx * rr * math.cos(a), self.cy + self.ry * rr * math.sin(a)))
        floor = [(self.cx + self.rx * 1.02, self.cy + self.ry * 0.30), (self.cx, self.cy + self.ry * 0.40),
                 (self.cx - self.rx * 1.02, self.cy + self.ry * 0.30)]
        self.mouth = mouth
        hole = Image.new("L", (w, h), 0)
        ImageDraw.Draw(hole).polygon(mouth + floor, fill=255)
        dark = np.zeros((h, w, 4), np.float32)
        dd = np.sqrt(((xx - self.cx) / self.rx) ** 2 + ((yy - self.cy - self.ry * 0.1) / self.ry) ** 2)
        dark[..., :3] = (np.array([30, 22, 20])[None, None, :] * np.clip(dd, 0, 1)[..., None] ** 1.5 + 4)
        dark[..., 3] = 255
        dimg = Image.fromarray(dark.astype(np.uint8), "RGBA")
        img.paste(dimg, (0, 0), hole)
        place(img, orn.glow(int(self.rx * 0.55), (255, 170, 90), 0.10), self.cx, self.cy + self.ry * 0.15)
        d = ImageDraw.Draw(img)
        d.line(mouth[30:], fill=(130, 110, 100), width=max(1, int(3 * u)))     # moonlit rim (right)
        d.line(mouth[:40], fill=(40, 30, 28), width=max(1, int(5 * u)))        # shadowed rim (left)
        # boulders round the entrance and the ledge for the nest
        for (fx, fy, rw, rh, sd) in [(0.20, 0.86, 170, 110, 1), (0.83, 0.88, 200, 120, 2), (0.69, 0.79, 110, 70, 3),
                                     (0.07, 0.75, 120, 90, 4), (0.95, 0.70, 90, 70, 5), (0.50, 0.96, 260, 90, 6)]:
            rk = _rock(rw * u * sc, rh * u * sc, seed + sd)
            place(img, S.shadow_sprite(rk, 8 * u, 0.5), fx * w + 8 * u, fy * h + 6 * u)
            place(img, rk, fx * w, fy * h)
        self.nest = (self.cx - self.rx * 1.02, self.cy - self.ry * 0.62)
        ledge = _rock(170 * u * sc, 70 * u * sc, seed + 11, base=(96, 80, 72))
        place(img, ledge, self.nest[0] - 6 * u, self.nest[1] + 40 * u * sc)
        self.base = img.convert("RGB")
        self.spokes = _web_threads(self.cx, self.cy, self.rx, self.ry, 13, seed)
        ds = 0.55 * u * sc
        self.doves = [dove_sprite(math.sin(i / 10 * 2 * math.pi), ds) for i in range(10)]
        self.dove_sit = dove_sprite(0.0, ds, sitting=True)
        self.nest_sp = self._nest(u * sc)
        self.glint = orn.star_sprite(7 * u, u, (255, 255, 255), n=4, inner=0.3)

    def _nest(self, s):
        W, H = int(150 * s), int(70 * s)
        img = Image.new("RGBA", (W * K, H * K), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        rng = np.random.default_rng(5)
        d.chord([6 * s * K, 0, (W - 6 * s) * K, (H - 6 * s) * K * 1.4], 0, 180, fill=(104, 74, 42, 255))
        d.ellipse([16 * s * K, 8 * s * K, (W - 16 * s) * K, 34 * s * K], fill=(58, 40, 24, 255))
        for _ in range(90):
            x0 = rng.uniform(10, 140) * s * K
            y0 = rng.uniform(16, 56) * s * K
            L = rng.uniform(20, 46) * s * K
            a = rng.normal(0, 0.35)
            d.line([(x0, y0), (x0 + L * math.cos(a), y0 + L * math.sin(a))],
                   fill=(150 + int(rng.uniform(-20, 30)), 110, 62, 255), width=max(1, int(2.2 * s * K)))
        return _down(img, W, H)

    def _web(self, img, t):
        p1 = ease_io(prog(t, self.web_at, self.web_at + 1.2))          # spokes
        p2 = ease_io(prog(t, self.web_at + 0.9, self.web_at + 3.0))    # spiral
        if p1 <= 0:
            return
        d = ImageDraw.Draw(img, "RGBA")
        u = self.u
        cx, cy = self.cx + self.rx * 0.05, self.cy - self.ry * 0.30
        col = (226, 232, 240, 200)
        ends = []
        for i, (a, rr) in enumerate(self.spokes):
            f = min(1.0, max(0.0, p1 * len(self.spokes) - i * 0.6) / 1.5)
            # anchor each spoke on the rim of the mouth (or the floor below it)
            j = int(((a % (2 * math.pi)) - math.pi) / math.pi * 89) if math.sin(a) < 0 else None
            if j is not None and 0 <= j < len(self.mouth):
                ex, ey = self.mouth[j]
            else:
                ex = cx + self.rx * 0.95 * math.cos(a)
                ey = self.cy + self.ry * 0.30
            ends.append((a, ex, ey))
            if f > 0:
                d.line([(cx, cy), (cx + (ex - cx) * f, cy + (ey - cy) * f)], fill=col, width=max(1, int(1.6 * u)))
        if p2 > 0:
            turns, n = 10, len(ends)
            total = int(turns * n * p2)
            pts = []
            for j in range(total + 1):
                i = j % n
                ring = 0.12 + 0.82 * (1 - j / (turns * n))
                a, ex, ey = ends[i]
                pts.append((cx + (ex - cx) * ring, cy + (ey - cy) * ring + 4 * u * ring))
            if len(pts) > 1:
                d.line(pts, fill=(236, 240, 246, 175), width=max(1, int(1.3 * u)))
        if p2 > 0.3:
            for i in range(0, len(ends), 3):
                a, ex, ey = ends[i]
                f = 0.3 + 0.5 * (0.5 + 0.5 * math.sin(t * 1.5 + i))
                place(img, self.glint, cx + (ex - cx) * f, cy + (ey - cy) * f, 1, 0.8 * p2)

    def frame(self, t):
        u = self.u
        img = self.base.copy().convert("RGBA")
        nx, ny = self.nest
        pn = ease_back(prog(t, self.dove_at + 1.4, self.dove_at + 1.9))
        if pn > 0:
            place(img, self.nest_sp, nx, ny + 8 * u, 0.6 + 0.4 * pn, min(1, pn))
        self._web(img, t)
        td = t - self.dove_at
        if td > 0:
            T = 1.9
            sit = (nx + 6 * u, ny - 14 * u)
            if td < T:
                f = ease_io(td / T)
                x0, y0 = self.w + 90 * u, self.h * 0.20
                x = x0 + (sit[0] - x0) * f
                y = y0 + (sit[1] - y0) * f - math.sin(f * math.pi) * 50 * u
                sp = self.doves[int(td * 20) % len(self.doves)]
                place(img, sp, x, y)
            else:
                bob = 1.5 * u * math.sin((td - T) * 3)
                place(img, self.dove_sit, sit[0], sit[1] + bob)
        return img.convert("RGB")


# ================================================================== kaaba (3D)
def _persp_coeffs(src, dst):
    """Coefficients for Image.transform(PERSPECTIVE) mapping output dst quad -> source src quad."""
    A, B = [], []
    for (x, y), (X, Y) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -X * x, -X * y]); B.append(X)
        A.append([0, 0, 0, x, y, 1, -Y * x, -Y * y]); B.append(Y)
    return np.linalg.solve(np.array(A, float), np.array(B, float)).tolist()


def _kiswa(w, h, u, door=False, seed=0):
    """One face of the kiswa: black woven cloth, the gold band (hizam) with ornament panels,
    gold lamp roundels under it; `door` adds the raised golden door."""
    rng = np.random.default_rng(seed)
    a = np.zeros((h, w, 3), np.float32) + 18
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    a += (np.sin(xx / 3.0) * np.sin(yy / 3.0) * 3)[..., None]            # weave
    a += (np.sin((xx + yy) / (18 * u)) * 4)[..., None]                    # damask diagonal sheen
    a += rng.normal(0, 2, (h, w))[..., None]
    img = _to_img(a).convert("RGBA")
    d = ImageDraw.Draw(img)
    gold, gold2 = (214, 170, 82), (150, 110, 46)
    by = int(h * 0.24)
    bh = int(h * 0.10)
    d.rectangle([0, by, w, by + bh], fill=(30, 24, 18))
    d.line([(0, by), (w, by)], fill=gold, width=max(1, int(4 * u)))
    d.line([(0, by + bh), (w, by + bh)], fill=gold, width=max(1, int(4 * u)))
    n = max(3, int(w / (bh * 2.2)))
    pw = w / n
    cy = by + bh / 2
    amp, lam = bh * 0.22, bh * 1.3           # a gold vine scroll along the band (ornament, not text)
    vine = [(x, cy + amp * math.sin(2 * math.pi * x / lam)) for x in range(0, w + 2, 2)]
    d.line(vine, fill=gold, width=max(1, int(2.5 * u)))
    for i in range(int(w / (lam / 2)) + 1):
        x = i * lam / 2 + lam / 4
        up = 1 if i % 2 else -1
        yb = cy + amp * math.sin(2 * math.pi * x / lam)
        r = bh * 0.17
        d.arc([x - r, yb + up * r * 0.9 - r, x + r, yb + up * r * 0.9 + r], 0, 360, fill=gold, width=max(1, int(2 * u)))
        d.ellipse([x - r * 0.35, yb + up * r * 0.9 - r * 0.35, x + r * 0.35, yb + up * r * 0.9 + r * 0.35], fill=gold)
    for i in range(n):                       # roundels below the band
        cx = (i + 0.5) * pw
        cy = by + bh + h * 0.10
        r = h * 0.035
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=gold2, width=max(1, int(2 * u)))
        d.polygon(orn.star_pts(cx, cy, r * 0.75, r * 0.35, 8), fill=gold2)
    if door:
        dw, dh = w * 0.20, h * 0.36
        x0, y0 = w * 0.62, h * 0.48
        d.rectangle([x0 - 8 * u, y0 - 10 * u, x0 + dw + 8 * u, y0 + dh], fill=(40, 30, 20))
        d.rectangle([x0, y0, x0 + dw, y0 + dh], fill=(196, 150, 64))
        d.rectangle([x0 + dw * 0.08, y0 + dh * 0.06, x0 + dw * 0.92, y0 + dh * 0.94], outline=(246, 214, 130), width=max(1, int(3 * u)))
        d.line([(x0 + dw / 2, y0), (x0 + dw / 2, y0 + dh)], fill=(120, 86, 34), width=max(1, int(3 * u)))
        for j in range(3):
            yy0 = y0 + dh * (0.2 + 0.3 * j)
            for xx0 in (x0 + dw * 0.25, x0 + dw * 0.75):
                d.polygon(orn.star_pts(xx0, yy0, dw * 0.1, dw * 0.05, 8), fill=(246, 214, 130))
    return img.convert("RGB")


class Kaaba:
    """The Kaaba in 3D on the white marble of the mataf; the camera turns slowly round it.
    Birds circle in the light. No people."""

    def __init__(self, w, h, u, seed, spec):
        self.w, self.h, self.u = w, h, u
        rng = np.random.default_rng(seed)
        sky = _vgrad(w, h, [(0, (12, 20, 46)), (0.35, (26, 40, 82)), (0.55, (70, 78, 116)), (1, (70, 78, 116))])
        for _ in range(90):
            x, y = rng.uniform(0, w), rng.uniform(0, h * 0.35)
            r = rng.uniform(0.5, 1.4) * u
            sky[int(max(0, y - r)):int(y + r + 1), int(max(0, x - r)):int(x + r + 1)] += rng.uniform(50, 130)
        img = _to_img(_grain(sky, rng, 2)).convert("RGBA")
        d = ImageDraw.Draw(img)
        # the haram arcades and minarets far behind, lit warm
        hz = h * 0.50
        d.rectangle([0, hz - 70 * u, w, hz + 10 * u], fill=(48, 46, 66))
        for i in range(14):
            x = i * w / 13
            d.rectangle([x - 18 * u, hz - 60 * u, x + 18 * u, hz - 20 * u], fill=(236, 200, 130))
            d.ellipse([x - 18 * u, hz - 78 * u, x + 18 * u, hz - 42 * u], fill=(236, 200, 130))
        for fx in (0.08, 0.30, 0.72, 0.93):
            x = w * fx
            mh = h * 0.30
            d.rectangle([x - 10 * u, hz - mh, x + 10 * u, hz], fill=(58, 56, 78))
            for j in range(3):
                yb = hz - mh * (0.35 + 0.22 * j)
                d.rectangle([x - 15 * u, yb, x + 15 * u, yb + 8 * u], fill=(236, 200, 130))
            d.polygon([(x - 9 * u, hz - mh), (x + 9 * u, hz - mh), (x, hz - mh - 40 * u)], fill=(214, 176, 100))
            place(img, orn.glow(int(40 * u), (255, 210, 140), 0.4), x, hz - mh - 30 * u)
        place(img, orn.glow(int(w * 0.6), (255, 220, 160), 0.25), w / 2, hz)
        # marble floor with the mataf rings in perspective
        fl = np.asarray(img).astype(np.float32)
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        floor = yy > hz
        depth = np.clip((yy - hz) / (h - hz), 0.001, 1)
        base = np.array([214, 214, 222], np.float32)
        from . import bgs
        vein = bgs._smooth(h, w, max(6, int(50 * u)), rng)[floor] * 10
        fl[floor, :3] = (base - 40 * (1 - depth[floor])[..., None] + vein[..., None]
                         + rng.normal(0, 3, floor.sum())[..., None])
        self.base = Image.fromarray(np.clip(fl, 0, 255).astype(np.uint8), "RGBA")
        d = ImageDraw.Draw(self.base)
        self.hz = hz
        self.fy = h * 0.72                                   # floor point under the Kaaba centre
        for i in range(7):
            rx = w * (0.34 + 0.10 * i)
            ry = rx * 0.20
            d.ellipse([w / 2 - rx, self.fy - ry, w / 2 + rx, self.fy + ry], outline=(176, 176, 188), width=max(1, int(2 * u)))
        place(self.base, orn.glow(int(w * 0.45), (255, 236, 190), 0.30), w / 2, self.fy - h * 0.12)
        tw, th = int(520 * u), int(600 * u)
        self.faces = [_kiswa(tw, th, u, door=(i == 0), seed=i) for i in range(4)]
        self.ang0 = math.radians(float(spec.get("angle", 28)))
        self.rate = math.radians(float(spec.get("turn", 7)))  # degrees per second
        rng2 = np.random.default_rng(seed + 9)
        self.birds = [(rng2.uniform(0, 6.28), rng2.uniform(0.7, 1.2), rng2.uniform(0.1, 0.3)) for _ in range(9)]
        self.bird = [dove_sprite(math.sin(i / 6 * 2 * math.pi), 0.16 * u) for i in range(6)]

    def _hijr(self, img, proj, hw, u):
        """Hijr Ismail: the low white semicircular wall beside the north-west face."""
        d = ImageDraw.Draw(img)
        rx, rz, hg, th, n = 1.25, 0.82, 0.22, 0.10, 26
        outer, inner = [], []
        for i in range(n + 1):
            q = math.pi * i / n
            outer.append((-hw - rx * math.sin(q), rz * math.cos(q)))
            inner.append((-hw - (rx - th) * math.sin(q), (rz - th) * math.cos(q)))
        quads = []
        for i in range(n):
            for ring, lum in ((outer, 1.0), (inner, 0.78)):
                (x0, z0), (x1, z1) = ring[i], ring[i + 1]
                p = [proj(x0, 0, z0), proj(x1, 0, z1), proj(x1, hg, z1), proj(x0, hg, z0)]
                quads.append((sum(q[2] for q in p) / 4, [q[:2] for q in p], lum))
            (x0, z0), (x1, z1) = outer[i], outer[i + 1]
            (x2, z2), (x3, z3) = inner[i + 1], inner[i]
            p = [proj(x0, hg, z0), proj(x1, hg, z1), proj(x2, hg, z2), proj(x3, hg, z3)]
            quads.append((sum(q[2] for q in p) / 4 - 0.001, [q[:2] for q in p], 1.12))
        for depth, pts, lum in sorted(quads, key=lambda z: -z[0]):
            c = tuple(min(255, int(v * lum)) for v in (214, 212, 208))
            d.polygon(pts, fill=c)

    def frame(self, t):
        w, h, u = self.w, self.h, self.u
        img = self.base.copy()
        a = self.ang0 + self.rate * t
        hw, hd, hh = 1.0, 0.86, 2.25                 # half width, half depth, height (units)
        cam_d = 9.0                                  # camera distance to the Kaaba centre (units)
        ch = 1.05                                    # camera height: below the roof, the roof stays hidden
        S3 = (self.fy - self.hz) / ch                # px per unit at the centre depth
        cx = w / 2

        def proj(x, y, z):
            xr = x * math.cos(a) - z * math.sin(a)
            zr = x * math.sin(a) + z * math.cos(a)
            f = cam_d / (cam_d + zr)
            return (cx + xr * S3 * f, self.hz - (y - ch) * S3 * f, zr)

        V = {}
        for sx in (-1, 1):
            for sz in (-1, 1):
                for yv in (0, hh):
                    V[(sx, yv, sz)] = proj(sx * hw, yv, sz * hd)
        faces = [  # corners bottom-left, bottom-right, top-right, top-left as seen from outside; outward normal
            ([(-1, 0, -1), (1, 0, -1), (1, hh, -1), (-1, hh, -1)], (0, 0, -1)),
            ([(1, 0, -1), (1, 0, 1), (1, hh, 1), (1, hh, -1)], (1, 0, 0)),
            ([(1, 0, 1), (-1, 0, 1), (-1, hh, 1), (1, hh, 1)], (0, 0, 1)),
            ([(-1, 0, 1), (-1, 0, -1), (-1, hh, -1), (-1, hh, 1)], (-1, 0, 0)),
        ]
        # soft contact shadow on the marble
        sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        base_pts = [V[(-1, 0, -1)][:2], V[(1, 0, -1)][:2], V[(1, 0, 1)][:2], V[(-1, 0, 1)][:2]]
        ImageDraw.Draw(sh).polygon([(x + 30 * u, y + 6 * u) for x, y in base_pts], fill=(30, 30, 50, 130))
        img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(16 * u)))
        vis = []
        for i, (keys, nrm) in enumerate(faces):
            nx, _, nz = nrm
            nzr = nx * math.sin(a) + nz * math.cos(a)      # camera sits at -z: a face shows when its normal points there
            if nzr < -0.02:
                vis.append((sum(V[k][2] for k in keys) / 4, i, keys, nrm, -nzr))
        vis.sort(reverse=True)
        hijr_front = any(i == 3 for _, i, _, _, _ in vis)
        if not hijr_front:
            self._hijr(img, proj, hw, u)
        yy = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
        for depth, i, keys, nrm, facing in vis:
            tex = self.faces[i]
            dst = [V[k][:2] for k in keys]
            src = [(0, tex.height), (tex.width, tex.height), (tex.width, 0), (0, 0)]
            warped = tex.transform((w, h), Image.PERSPECTIVE, _persp_coeffs(src, dst), Image.BICUBIC)
            nx, _, nz = nrm
            xr = nx * math.cos(a) - nz * math.sin(a)       # + = faces right
            lum = 0.50 + 0.45 * facing + 0.30 * xr            # floodlights from the front right
            arr = np.asarray(warped).astype(np.float32) * lum
            arr += (np.clip(yy - 0.55, 0, 1) * 40)            # warm bounce light from the marble near the base
            m = Image.new("L", (w, h), 0)
            ImageDraw.Draw(m).polygon(dst, fill=255)
            img.paste(_to_img(arr), (0, 0), m)
        d = ImageDraw.Draw(img)
        for depth, i, keys, nrm, facing in vis:
            d.line([V[keys[2]][:2], V[keys[3]][:2]], fill=(92, 86, 80), width=max(1, int(3 * u)))      # roof edge
            d.line([V[keys[0]][:2], V[keys[1]][:2]], fill=(214, 210, 204), width=max(1, int(9 * u)))   # marble base
        if hijr_front:
            self._hijr(img, proj, hw, u)
        # the vertical corner nearest the camera catches a line of light
        near = min(((k, V[k]) for k in V if k[1] == 0), key=lambda z: z[1][2])[0]
        top = (near[0], hh, near[2])
        d.line([V[near][:2], V[top][:2]], fill=(70, 64, 58), width=max(1, int(2 * u)))
        # a few birds circling high up
        for k, (ph, rr, hgt) in enumerate(self.birds[:6]):
            ang = ph + t * 0.45 * rr
            bx = cx + math.cos(ang) * w * 0.40 * rr
            by = h * (0.10 + hgt * 0.6) + math.sin(ang) * h * 0.03
            sp = self.bird[int(t * 12 + k) % len(self.bird)]
            if math.sin(ang) < 0:
                sp = sp.transpose(Image.FLIP_LEFT_RIGHT)
            place(img, sp, bx, by, 1, 0.85)
        return img.convert("RGB")


# ================================================================== coins
def _coin(r, u, face=True):
    n = int(2 * r + 4)
    img = Image.new("RGBA", (n * K, n * K), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = n * K / 2
    R = r * K
    d.ellipse([c - R, c - R, c + R, c + R], fill=(176, 128, 40, 255))
    d.ellipse([c - R * 0.9, c - R * 0.9, c + R * 0.9, c + R * 0.9], fill=(232, 186, 82, 255))
    d.ellipse([c - R * 0.78, c - R * 0.78, c + R * 0.78, c + R * 0.78], outline=(176, 128, 40, 255), width=max(1, int(R * 0.06)))
    if face:
        d.polygon(orn.star_pts(c, c, R * 0.55, R * 0.26, 8), fill=(190, 140, 50, 255))
    d.pieslice([c - R * 0.9, c - R * 0.9, c + R * 0.9, c + R * 0.9], 200, 260, fill=(255, 236, 170, 140))
    return _down(img, n, n)


class Coins:
    """Gold coins pour from a leather pouch and heap up on a cloth, under an arched lattice window."""

    def __init__(self, w, h, u, seed, spec):
        self.w, self.h, self.u = w, h, u
        self.start = float(spec.get("start", 0))
        self.pour_at = float(spec.get("pour_at", self.start + 0.5)) - self.start
        rng = np.random.default_rng(seed)
        sc = w / 840
        bg = _vgrad(w, h, [(0, (22, 34, 72)), (0.64, (40, 54, 98)), (0.645, (112, 36, 30)), (1, (76, 22, 20))])
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        dd = np.sqrt((xx - w * 0.5) ** 2 + (yy - h * 0.66) ** 2)
        bg += (np.clip(1 - dd / (w * 0.75), 0, 1) ** 2 * 55)[..., None] * np.array([1, 0.8, 0.45])
        cloth = yy > h * 0.645
        bg[cloth] += (np.sin(xx[cloth] / (5 * u)) * 3)[..., None]
        img = _to_img(_grain(bg, rng, 2.5)).convert("RGBA")
        # the arched window with a star lattice behind
        aw, ah = w * 0.62, h * 0.52
        ax, ay = w / 2, h * 0.08
        win = Image.new("RGBA", (int(aw * K), int(ah * K)), (0, 0, 0, 0))
        wd = ImageDraw.Draw(win)
        W2, H2 = aw * K, ah * K
        wd.rectangle([0, W2 / 2, W2, H2], fill=(58, 76, 126, 255))
        wd.ellipse([0, 0, W2, W2], fill=(58, 76, 126, 255))
        step = 46 * u * sc * K
        for gy in np.arange(-step, H2 + step, step):
            for gx in np.arange(-step, W2 + step, step):
                ox2 = step / 2 if int(gy / step) % 2 else 0
                wd.polygon(orn.star_pts(gx + ox2, gy, step * 0.42, step * 0.2, 8), outline=(140, 156, 200, 255),
                           width=max(1, int(2 * u * K)))
        mask = Image.new("L", win.size, 0)
        md = ImageDraw.Draw(mask)
        md.rectangle([0, W2 / 2, W2, H2], fill=255)
        md.ellipse([0, 0, W2, W2], fill=255)
        win.putalpha(mask)
        win = _down(win, aw, ah)
        place(img, orn.glow(int(aw * 0.6), (170, 190, 255), 0.18), ax, ay + ah * 0.5)
        comp(img, win, ax - aw / 2, ay)
        d = ImageDraw.Draw(img)
        d.arc([ax - aw / 2, ay, ax + aw / 2, ay + aw], 180, 360, fill=(214, 168, 84), width=max(1, int(5 * u)))
        d.line([(ax - aw / 2, ay + aw / 2), (ax - aw / 2, ay + ah)], fill=(214, 168, 84), width=max(1, int(5 * u)))
        d.line([(ax + aw / 2, ay + aw / 2), (ax + aw / 2, ay + ah)], fill=(214, 168, 84), width=max(1, int(5 * u)))
        # cloth edge with a gold border and a row of little stars
        ty = h * 0.645
        d.rectangle([0, ty, w, ty + 12 * u], fill=(150, 40, 30))
        d.line([(0, ty), (w, ty)], fill=(226, 180, 92), width=max(1, int(3 * u)))
        d.line([(0, ty + 12 * u), (w, ty + 12 * u)], fill=(226, 180, 92), width=max(1, int(2 * u)))
        for i in range(int(w / (30 * u)) + 1):
            d.polygon(orn.star_pts(i * 30 * u + 15 * u, ty + 26 * u, 6 * u, 3 * u, 8), fill=(206, 160, 80))
        self.base = img
        self.r = 26 * u * sc
        self.coin = _coin(self.r, u)
        self.floor = h * 0.86
        n = int(spec.get("count", 64))
        self.coins = []
        rows = 8
        k2 = 0
        slots = []
        for row in range(rows):                       # a heap: wide at the bottom, narrow on top
            m = rows - row + 4
            for c in range(m):
                slots.append((row, (c - (m - 1) / 2) * self.r * 1.55))
        slots = slots[:n]
        for i, (row, dx) in enumerate(slots):
            t0 = self.pour_at + 0.35 + i * 0.045 + rng.uniform(0, 0.03)
            self.coins.append(dict(t0=t0, rx=w * 0.47 + dx + rng.normal(0, self.r * 0.25),
                                   ry=self.floor - row * self.r * 0.42 + rng.normal(0, 2 * u),
                                   spin=rng.uniform(4, 9), ph=rng.uniform(0, 6.28)))
        self.pouch = self._pouch(u * sc)
        self.glint = orn.star_sprite(8 * u, u, (255, 240, 190), n=4, inner=0.3)

    def _pouch(self, s):
        """A leather drawstring purse; its mouth is at the top centre."""
        W, H = int(300 * s), int(320 * s)
        img = Image.new("RGBA", (W * K, H * K), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)

        def P(x, y):
            return (x * s * K, y * s * K)
        d.ellipse([*P(28, 100), *P(272, 314)], fill=(128, 78, 42, 255))
        d.polygon([P(86, 120), P(110, 52), P(190, 52), P(214, 120)], fill=(140, 88, 48, 255))
        for i in range(6):                                    # gathered folds at the neck
            x = 112 + i * 15
            d.line([P(x, 56), P(x - 8 + i * 3, 128)], fill=(104, 62, 32, 255), width=max(1, int(3 * s * K)))
        d.ellipse([*P(100, 34), *P(200, 66)], fill=(70, 40, 22, 255))            # the open mouth
        d.ellipse([*P(116, 40), *P(184, 60)], fill=(226, 180, 82, 255))          # coins inside
        d.rounded_rectangle([*P(94, 66), *P(206, 82)], radius=8 * s * K, fill=(176, 40, 30, 255))   # cord
        d.line([P(200, 74), P(236, 120), P(228, 150)], fill=(176, 40, 30, 255), width=max(1, int(5 * s * K)))
        d.ellipse([*P(220, 146), *P(238, 164)], fill=(226, 180, 82, 255))
        d.arc([*P(46, 116), *P(254, 300)], 200, 270, fill=(176, 120, 74, 255), width=max(1, int(7 * s * K)))
        d.polygon(orn.star_pts(150 * s * K, 220 * s * K, 34 * s * K, 15 * s * K, 8), outline=(214, 168, 84, 255),
                  width=max(1, int(4 * s * K)))
        return _down(img, W, H)

    def frame(self, t):
        w, h, u = self.w, self.h, self.u
        img = self.base.copy()
        tilt = 128 * ease_io(prog(t, self.pour_at, self.pour_at + 0.7))
        px, py = w * 0.66, h * 0.26                        # pouch centre
        th = math.radians(tilt)
        R = self.pouch.height * 0.40                        # centre -> mouth distance
        mx, my = px - R * math.sin(th), py - R * math.cos(th)
        place(img, orn.glow(int(w * 0.38), (255, 214, 120), 0.30 * ease_out(prog(t, self.pour_at + 0.5, self.pour_at + 2.0))),
              w * 0.47, self.floor - 30 * u)
        resting, flying = [], []
        g = 2600 * u
        for c in self.coins:
            dt = t - c["t0"]
            if dt < 0:
                continue
            x0, y0 = mx, my + 10 * u
            T = math.sqrt(2 * max(1.0, c["ry"] - y0) / g)
            if dt < T:
                f = dt / T
                x = x0 + (c["rx"] - x0) * f
                y = y0 + 0.5 * g * dt * dt
                flying.append((x, y, abs(math.cos(c["ph"] + dt * c["spin"])), dt * 300 * c["spin"]))
            else:
                db = dt - T
                bounce = abs(math.sin(db * 14)) * math.exp(-db * 9) * self.r * 0.8
                resting.append((c["rx"], c["ry"] - bounce, 0.38 + 0.3 * math.exp(-db * 6)))
        for (x, y, sq) in sorted(resting, key=lambda z: z[1]):
            sp = self.coin.resize((self.coin.width, max(2, int(self.coin.height * sq))), Image.BICUBIC)
            place(img, sp, x, y)
        for (x, y, sq, rot) in flying:
            sp = self.coin.resize((self.coin.width, max(2, int(self.coin.height * max(0.12, sq)))), Image.BICUBIC)
            place(img, sp, x, y, 1, 1, rot % 360)
            place(img, self.glint, x + 8 * u, y - 8 * u, 1, 0.6 * abs(math.sin(t * 9 + x)))
        if resting:
            for i in range(3):                              # sparkles on the heap
                x = w * 0.47 + (i - 1) * self.r * 3 + 10 * u * math.sin(t * 2 + i)
                place(img, self.glint, x, self.floor - self.r * (1.5 + i % 2), 1.2, 0.7 * abs(math.sin(t * 3 + i * 2)))
        place(img, self.pouch, px, py, 1, 1, tilt)
        return img.convert("RGB")


# ================================================================== archery
def _arrow(L, s, shaft=(150, 104, 60), head=(190, 196, 204), fletch=(170, 40, 32)):
    """An arrow pointing left (tip at x=0), length L px."""
    W, H = int(L), int(28 * s)
    img = Image.new("RGBA", (W * K, H * K), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cy = H * K / 2
    d.line([(14 * s * K, cy), (W * K, cy)], fill=shaft + (255,), width=max(1, int(3.2 * s * K)))
    d.polygon([(0, cy), (20 * s * K, cy - 7 * s * K), (16 * s * K, cy), (20 * s * K, cy + 7 * s * K)], fill=head + (255,))
    for sgn in (-1, 1):
        d.polygon([(W * K - 30 * s * K, cy), (W * K - 4 * s * K, cy + sgn * 11 * s * K), (W * K, cy + sgn * 11 * s * K),
                   (W * K - 14 * s * K, cy)], fill=fletch + (255,))
    return _down(img, W, H)


class Archery:
    """A straw target on its stand in the desert; arrows fly in from the right and hit it,
    one after another, near the centre. A quiver and a bow rest in the sand in front."""

    def __init__(self, w, h, u, seed, spec):
        self.w, self.h, self.u = w, h, u
        self.start = float(spec.get("start", 0))
        at = spec.get("arrow_at")
        self.hits = [float(x) - self.start for x in at] if at else [0.9, 1.7, 2.5]
        rng = np.random.default_rng(seed)
        sc = w / 840
        self.sc = sc
        sky = _vgrad(w, h, [(0, (96, 150, 204)), (0.45, (170, 196, 214)), (0.58, (238, 214, 170)), (1, (238, 214, 170))])
        img = _to_img(_grain(sky, rng, 2)).convert("RGBA")
        place(img, orn.glow(int(220 * u * sc), (255, 246, 210), 0.55), w * 0.80, h * 0.12)
        d = ImageDraw.Draw(img)
        d.ellipse([w * 0.80 - 34 * u * sc, h * 0.12 - 34 * u * sc, w * 0.80 + 34 * u * sc, h * 0.12 + 34 * u * sc], fill=(255, 250, 228))
        for j, (base, amp, col) in enumerate([(0.56, 0.03, (214, 170, 120)), (0.62, 0.035, (200, 150, 100)), (0.70, 0.04, (186, 132, 86))]):
            pts = [(x, h * (base + amp * math.sin(x / w * (3 + j) + j * 1.7))) for x in range(0, w + 6, 6)]
            d.polygon(pts + [(w, h), (0, h)], fill=col)
        for k2 in range(5):                                   # ripples on the near sand
            yb = h * (0.80 + 0.035 * k2)
            pts = [(x, yb + 4 * u * math.sin(x / (40 * u) + k2)) for x in range(0, w + 6, 6)]
            d.line(pts, fill=(170, 118, 76), width=max(1, int(2 * u)))
        sp = _palm(h * 0.26, u, (150, 110, 80))
        comp(img, sp, w * 0.86 - sp.width / 2, h * 0.585 - sp.height)
        # the target: a straw disk with painted rings on a wooden A-frame
        self.tx, self.ty, self.tr = w * 0.30, h * 0.50, 150 * u * sc
        tx, ty, tr = self.tx, self.ty, self.tr
        d.line([(tx - tr * 0.55, ty + tr * 0.2), (tx - tr * 0.85, h * 0.80)], fill=(96, 62, 36), width=max(1, int(12 * u * sc)))
        d.line([(tx + tr * 0.55, ty + tr * 0.2), (tx + tr * 0.85, h * 0.80)], fill=(96, 62, 36), width=max(1, int(12 * u * sc)))
        d.line([(tx + tr * 0.1, ty), (tx + tr * 0.45, h * 0.78)], fill=(80, 50, 28), width=max(1, int(10 * u * sc)))
        sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse([tx - tr * 1.1, h * 0.79, tx + tr * 1.1, h * 0.83], fill=(80, 50, 30, 110))
        img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8 * u)))
        tgt = Image.new("RGBA", (int(tr * 2 * K), int(tr * 2 * K)), (0, 0, 0, 0))
        td = ImageDraw.Draw(tgt)
        R = tr * K
        rings = [(1.0, (206, 170, 104)), (0.86, (238, 228, 200)), (0.70, (40, 60, 110)), (0.54, (238, 228, 200)),
                 (0.38, (172, 40, 32)), (0.20, (226, 180, 82))]
        for f, col in rings:
            td.ellipse([R - R * f, R - R * f, R + R * f, R + R * f], fill=col + (255,))
        for i in range(70):                                    # straw texture on the outer rim
            a = rng.uniform(0, 2 * math.pi)
            r0 = R * rng.uniform(0.88, 0.99)
            td.line([(R + r0 * math.cos(a), R + r0 * math.sin(a)), (R + (r0 - 10 * u * K) * math.cos(a + 0.05),
                     R + (r0 - 10 * u * K) * math.sin(a + 0.05))], fill=(160, 120, 64, 255), width=max(1, int(2 * u * K)))
        tgt = _down(tgt, tr * 2, tr * 2)
        tgt = tgt.resize((int(tr * 2 * 0.86), int(tr * 2)), Image.LANCZOS)       # turned a little toward us
        self.target = tgt
        comp(img, tgt, tx - tgt.width / 2, ty - tgt.height / 2)
        # quiver and bow resting in the sand (foreground right)
        q = Image.new("RGBA", (int(220 * u * sc * K), int(360 * u * sc * K)), (0, 0, 0, 0))
        qd = ImageDraw.Draw(q)
        s2 = u * sc * K
        for i, dx in enumerate((-22, -6, 10, 26)):
            qd.line([(110 * s2 + dx * s2, 120 * s2), (100 * s2 + dx * s2 * 1.6, 10 * s2)], fill=(150, 104, 60, 255), width=max(1, int(4 * s2)))
            qd.polygon([(100 * s2 + dx * s2 * 1.6, 10 * s2), (88 * s2 + dx * s2 * 1.6, 40 * s2), (112 * s2 + dx * s2 * 1.6, 40 * s2)],
                       fill=(176, 46, 34, 255) if i % 2 else (238, 228, 200, 255))
        qd.rounded_rectangle([70 * s2, 100 * s2, 150 * s2, 330 * s2], radius=24 * s2, fill=(120, 70, 38, 255))
        qd.rectangle([70 * s2, 140 * s2, 150 * s2, 160 * s2], fill=(176, 40, 30, 255))
        qd.rectangle([70 * s2, 270 * s2, 150 * s2, 290 * s2], fill=(176, 40, 30, 255))
        for yy in (150, 280):
            for xx in range(80, 150, 16):
                qd.ellipse([xx * s2 - 3 * s2, yy * s2 - 3 * s2, xx * s2 + 3 * s2, yy * s2 + 3 * s2], fill=(226, 180, 82, 255))
        qd.arc([150 * s2, 20 * s2, 260 * s2, 350 * s2], 100, 260, fill=(92, 54, 30, 255), width=max(1, int(10 * s2)))  # bow
        qd.line([(176 * s2, 28 * s2), (176 * s2, 342 * s2)], fill=(236, 226, 200, 255), width=max(1, int(2 * s2)))
        q = _down(q, 220 * u * sc, 360 * u * sc)
        self.quiver = q
        self.base = img
        self.arrow = _arrow(210 * u * sc, 1.5 * u * sc)
        rng2 = np.random.default_rng(seed + 3)
        self.spots = [(rng2.normal(0, 0.10), rng2.normal(0, 0.10), rng2.uniform(-12, -4)) for _ in self.hits]

    def frame(self, t):
        w, h, u = self.w, self.h, self.u
        img = self.base.copy()
        fl = 0.42                                   # flight time
        for k, th in enumerate(self.hits):
            dx, dy, ang = self.spots[k]
            hx = self.tx + dx * self.tr * 0.86
            hy = self.ty + dy * self.tr
            if t < th - fl:
                continue
            if t < th:                               # in flight: from off-screen right on a shallow arc
                f = (t - (th - fl)) / fl
                x0, y0 = w + 120 * u, self.ty - self.tr * 0.9
                x = x0 + (hx - x0) * f
                y = y0 + (hy - y0) * f - math.sin(f * math.pi) * 60 * u
                slope = math.degrees(math.atan2((hy - y0) - math.cos(f * math.pi) * math.pi * 60 * u, hx - x0))
                place(img, self.arrow, x + self.arrow.width / 2 * 0.95, y, 1, 1, -(slope - 180))
                for j in range(1, 5):                # a faint streak behind it
                    place(img, self.arrow, x + self.arrow.width / 2 + j * 26 * u, y - j * 3 * u, 1, 0.12 / j, -(slope - 180))
            else:                                    # stuck, the shaft quivers and settles
                dt = t - th
                wob = 7 * math.sin(dt * 40) * math.exp(-dt * 5)
                cut = int(self.arrow.width * 0.82)  # the head is buried in the straw
                sp = self.arrow.crop((self.arrow.width - cut, 0, self.arrow.width, self.arrow.height))
                place(img, sp, hx + sp.width / 2 - 2 * u, hy, 1, 1, ang + wob)
                if dt < 0.35:
                    place(img, orn.glow(int(46 * u), (255, 230, 160), 0.6), hx, hy, 1, 1 - dt / 0.35)
        comp(img, self.quiver, w * 0.80 - self.quiver.width / 2, h * 0.99 - self.quiver.height)
        return img.convert("RGB")


# ================================================================== idols
class Idols:
    """Rough stone idols (no faces) on a platform at night, torch light flickering, dust drifting.
    Pair it with strike_at on the scene for a red X: he never bowed to them."""

    def __init__(self, w, h, u, seed, spec):
        self.w, self.h, self.u = w, h, u
        rng = np.random.default_rng(seed)
        sc = w / 840
        sky = _vgrad(w, h, [(0, (14, 16, 34)), (0.5, (40, 34, 58)), (0.62, (70, 50, 60)), (1, (70, 50, 60))])
        for _ in range(110):
            x, y = rng.uniform(0, w), rng.uniform(0, h * 0.45)
            r = rng.uniform(0.5, 1.4) * u
            sky[int(max(0, y - r)):int(y + r + 1), int(max(0, x - r)):int(x + r + 1)] += rng.uniform(60, 150)
        img = _to_img(_grain(sky, rng, 2)).convert("RGBA")
        d = ImageDraw.Draw(img)
        far = [(x, h * (0.56 + 0.03 * math.sin(x / w * 6 + 2))) for x in range(0, w + 6, 6)]
        d.polygon(far + [(w, h), (0, h)], fill=(46, 34, 40))
        # stone platform
        py = h * 0.74
        d.polygon([(w * 0.08, py), (w * 0.92, py), (w * 0.98, py + 70 * u * sc), (w * 0.02, py + 70 * u * sc)], fill=(96, 84, 78))
        d.rectangle([w * 0.02, py + 70 * u * sc, w * 0.98, h], fill=(64, 54, 52))
        for i in range(9):
            x = w * (0.02 + 0.96 * i / 8)
            d.line([(x, py + 70 * u * sc), (x, h)], fill=(50, 42, 40), width=max(1, int(2 * u)))
        d.line([(w * 0.02, py + 70 * u * sc), (w * 0.98, py + 70 * u * sc)], fill=(120, 106, 98), width=max(1, int(2 * u)))
        # the idols: rough standing stones of different heights, faceless
        from . import bgs
        self.stones = []
        for (fx, hh, ww, sd) in [(0.27, 0.34, 0.16, 1), (0.50, 0.44, 0.19, 2), (0.73, 0.30, 0.15, 3)]:
            SW, SH = int(w * ww), int(h * hh)
            m = Image.new("L", (SW * K, SH * K), 0)
            md = ImageDraw.Draw(m)
            pts = []
            n = 18
            r2 = np.random.default_rng(seed + sd)
            for i in range(n + 1):
                a = math.pi + math.pi * i / n
                rr = 1 + r2.normal(0, 0.04)
                pts.append((SW * K / 2 + SW * K / 2 * 0.95 * rr * math.cos(a), SH * K * 0.30 + SH * K * 0.30 * rr * math.sin(a)))
            pts += [(SW * K * 0.98, SH * K), (SW * K * 0.02, SH * K)]
            md.polygon(pts, fill=255)
            m = m.resize((SW, SH), Image.LANCZOS)
            yy, xx = np.mgrid[0:SH, 0:SW].astype(np.float32)
            tex = bgs._smooth(SH, SW, max(3, SW // 5), r2) * 0.25 + bgs._smooth(SH, SW, max(2, SW // 18), r2) * 0.12
            lit = 0.55 + 0.5 * np.clip(1 - np.abs(xx / SW - 0.42) * 2.2, 0, 1)
            col = np.array([138, 110, 88], np.float32)[None, None, :] * (lit + tex)[..., None]
            arr = np.zeros((SH, SW, 4), np.float32)
            arr[..., :3] = col
            arr[..., 3] = np.asarray(m)
            st = Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGBA")
            sd2 = ImageDraw.Draw(st)
            for _ in range(5):                                      # cracks
                x0, y0 = r2.uniform(0.2, 0.8) * SW, r2.uniform(0.2, 0.9) * SH
                pl = [(x0, y0)]
                for _ in range(4):
                    x0 += r2.normal(0, 5 * u); y0 += r2.uniform(6, 14) * u
                    pl.append((x0, y0))
                sd2.line(pl, fill=(60, 52, 48, 255), width=max(1, int(1.4 * u)))
            sd2.rectangle([0, SH - 14 * u, SW, SH], fill=(84, 74, 68, 255))            # plinth
            self.stones.append((st, fx))
            comp(img, S.shadow_sprite(st, 10 * u, 0.5), fx * w - st.width / 2 + 10 * u, py + 6 * u - st.height)
            comp(img, st, fx * w - st.width / 2, py + 4 * u - st.height)
        self.base = img
        self.py = py
        # torches on both sides
        self.torches = [(w * 0.08, py - 20 * u), (w * 0.92, py - 20 * u)]
        for x, y in self.torches:
            d = ImageDraw.Draw(self.base)
            d.line([(x, y), (x, py + 60 * u)], fill=(70, 46, 30), width=max(1, int(8 * u)))
            d.polygon([(x - 14 * u, y), (x + 14 * u, y), (x + 8 * u, y + 16 * u), (x - 8 * u, y + 16 * u)], fill=(110, 70, 40))
        self.rng = np.random.default_rng(seed + 9)
        self.motes = [(self.rng.uniform(0, 1), self.rng.uniform(0.3, 0.9), self.rng.uniform(0.3, 1)) for _ in range(30)]
        self.flame = [self._flame(i) for i in range(6)]

    def _flame(self, i):
        u = self.u
        W, H = int(40 * u), int(70 * u)
        img = Image.new("RGBA", (W * K, H * K), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        wob = math.sin(i / 6 * 2 * math.pi) * 5 * u * K
        for f, col in ((1.0, (255, 140, 40, 230)), (0.66, (255, 200, 80, 240)), (0.36, (255, 244, 200, 255))):
            cx, by = W * K / 2, H * K
            d.polygon([(cx - W * K * 0.42 * f, by - 6 * u * K), (cx + wob * f, by - H * K * f), (cx + W * K * 0.42 * f, by - 6 * u * K)],
                      fill=col)
            d.ellipse([cx - W * K * 0.42 * f, by - 30 * u * K * f - 6 * u * K, cx + W * K * 0.42 * f, by], fill=col)
        return _down(img, W, H)

    def frame(self, t):
        w, h, u = self.w, self.h, self.u
        img = self.base.copy()
        fl = 0.85 + 0.15 * math.sin(t * 13) * math.sin(t * 7.3)
        for k, (x, y) in enumerate(self.torches):
            place(img, orn.glow(int(170 * u), (255, 160, 70), 0.30 * fl), x, y - 20 * u)
            place(img, self.flame[int(t * 12 + k * 3) % 6], x, y - 32 * u)
        d = ImageDraw.Draw(img, "RGBA")
        for (fx, fy, sz) in self.motes:              # dust in the torch light
            x = (fx * w + 14 * u * math.sin(t * 0.7 + fy * 9)) % w
            y = h * fy - (t * 14 * u * sz) % (h * 0.5)
            r = 1.6 * u * sz
            d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 210, 150, int(90 * sz)))
        return img.convert("RGB")


# ================================================================== seven days
class Days:
    """A timelapse over the mountains of Makkah: the sun rises and sets `days` times between
    `from` and `to` (absolute; default the whole scene), a row of day marks fills right to left,
    and from `three_at` three small lights glow on the hillside."""

    def __init__(self, w, h, u, seed, spec):
        self.w, self.h, self.u = w, h, u
        self.start = float(spec.get("start", 0))
        self.n = int(spec.get("days", 7))
        self.t0 = float(spec.get("from", self.start + 0.3)) - self.start
        self.t1 = float(spec.get("to", self.start + 0.3 + 1.25 * self.n)) - self.start
        ta = spec.get("three_at")
        self.three = (float(ta) - self.start) if ta is not None else None
        rng = np.random.default_rng(seed)
        sc = w / 840
        self.sc = sc
        self.hz = h * 0.66
        # mountains as an alpha mask (lit per frame)
        m = Image.new("L", (w, h), 0)
        md = ImageDraw.Draw(m)
        ridge1 = [(x, h * (0.50 + 0.10 * abs(math.sin(x / w * 4.1 + 0.6)) + 0.02 * math.sin(x / w * 23))) for x in range(0, w + 4, 4)]
        md.polygon(ridge1 + [(w, h), (0, h)], fill=150)
        ridge2 = [(x, h * (0.62 + 0.06 * abs(math.sin(x / w * 2.7 + 2.0)) + 0.015 * math.sin(x / w * 31))) for x in range(0, w + 4, 4)]
        md.polygon(ridge2 + [(w, h), (0, h)], fill=255)
        self.mask = np.asarray(m).astype(np.float32) / 255.0
        self.far = (self.mask > 0.9).astype(np.float32)      # near ridge
        self.mid = ((self.mask > 0.2) & (self.mask <= 0.9)).astype(np.float32)
        from . import bgs
        yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
        self.mshade = (1.15 - 0.55 * np.clip((yy - 0.5) / 0.5, 0, 1) + 0.18 * (bgs._smooth(h, w, max(6, int(60 * u)), rng) - 0.5))
        # old flat-roofed houses at the foot of the hills, with windows lit at night
        hm = Image.new("L", (w, h), 0)
        hd = ImageDraw.Draw(hm)
        wins = []
        x = -10 * u
        idx = 1
        facs = [0.0]
        while x < w:
            bw = rng.uniform(60, 110) * u * sc
            bh = rng.uniform(40, 95) * u * sc
            top = h * 0.93 - bh + rng.uniform(-8, 8) * u
            hd.rectangle([x, top, x + bw, h], fill=idx)
            hd.rectangle([x, top - 8 * u, x + bw, top], fill=idx)                         # parapet
            hd.rectangle([x + bw * 0.62, top, x + bw, h], fill=idx + 1)                   # shaded side
            facs += [rng.uniform(0.9, 1.05), 0.72]
            for _ in range(int(rng.integers(1, 3))):
                wx = x + rng.uniform(0.15, 0.55) * bw
                wy = top + rng.uniform(0.25, 0.5) * bh
                wins.append((wx, wy))
            idx += 2
            x += bw + rng.uniform(4, 16) * u
        lab = np.asarray(hm)
        self.houses = (lab > 0).astype(np.float32)
        self.hfac = np.array(facs + [1.0] * 4, np.float32)[lab]
        self.wins = wins
        self.stars = [(rng.uniform(0, w), rng.uniform(0, h * 0.5), rng.uniform(0.5, 1.5)) for _ in range(150)]
        self.ys = np.linspace(0, 1, h, dtype=np.float32)[:, None]
        self.lights = [(w * 0.40, h * 0.715), (w * 0.47, h * 0.73), (w * 0.55, h * 0.718)]
        self.sun = orn.glow(int(120 * u * sc), (255, 236, 180), 0.9)
        self.moon_r = 26 * u * sc
        self.mark_full = orn.star_sprite(18 * u, u, (238, 196, 96), n=8, inner=0.55)
        self.mark_empty = orn.star_sprite(18 * u, u, (120, 110, 140), n=8, inner=0.55)

    def _phase(self, t):
        p = (t - self.t0) / max(0.1, self.t1 - self.t0) * self.n
        return max(0.0, min(float(self.n), p))

    def frame(self, t):
        w, h, u = self.w, self.h, self.u
        p = self._phase(t)
        day, f = int(p), p - int(p)
        if p >= self.n:
            day, f = self.n, 0.30                       # rest on a calm morning after the last day
        # sun elevation over the day: up for f in [0, .62), night after
        if f < 0.62:
            e = math.sin(math.pi * f / 0.62)
        else:
            e = -math.sin(math.pi * (f - 0.62) / 0.38) * 0.8
        day_c = np.array([104, 160, 214], np.float32)
        night_c = np.array([10, 14, 38], np.float32)
        warm = np.array([246, 150, 90], np.float32)
        k = np.clip(e * 1.8, 0, 1)
        top = night_c + (day_c * 0.85 - night_c) * k
        hor = night_c * 1.6 + (np.array([226, 214, 190], np.float32) - night_c * 1.6) * k
        tw = max(0.0, 1 - abs(e) * 4)                    # dawn / dusk glow near the horizon
        hor = hor * (1 - tw * 0.8) + warm * tw * 0.8
        g = np.clip(self.ys / 0.66, 0, 1) ** 1.4
        sky = top[None, None, :] * (1 - g[..., None]) + hor[None, None, :] * g[..., None]
        sky = np.broadcast_to(sky, (h, w, 3)).copy()
        if e < 0.25:                                     # stars
            a = min(1.0, (0.25 - e) * 3)
            for x, y, r in self.stars:
                sky[int(y):int(y + r + 1), int(x):int(x + r + 1)] += 150 * a
        lum = 0.25 + 0.75 * k
        haze = hor * 0.35
        mtn_far = np.array([150, 120, 104], np.float32) * lum * 0.8 + haze * 0.5 + warm * tw * 0.15
        mtn_near = np.array([118, 88, 70], np.float32) * lum + warm * tw * 0.12
        mf = self.mid[..., None]
        mn = self.far[..., None]
        sh = self.mshade[..., None]
        sky = sky * (1 - mf) + (mtn_far[None, None, :] * sh) * mf
        sky = sky * (1 - mn) + (mtn_near[None, None, :] * sh) * mn
        hs = self.houses[..., None]
        house_c = np.array([196, 160, 120], np.float32) * (0.2 + 0.8 * k) + warm * tw * 0.2
        sky = sky * (1 - hs) + (house_c[None, None, :] * self.hfac[..., None]) * hs
        img = _to_img(sky).convert("RGBA")
        dd = ImageDraw.Draw(img)
        a = min(1.0, max(0.0, (0.5 - k) * 3))
        for i, (x, y) in enumerate(self.wins):           # windows: dark by day, lamp-lit at night
            r = 5 * u
            c = tuple(int(v) for v in (np.array([70, 50, 40]) * (1 - a) + np.array([255, 196, 110]) * a))
            dd.rectangle([x - r, y - r * 1.3, x + r, y + r * 1.3], fill=c)
        # sun or moon on an arc from right (rise) to left (set)
        if f < 0.62 and p < self.n or p >= self.n:
            q = f / 0.62
            sx = w * (0.92 - 0.84 * q)
            sy = self.hz - math.sin(math.pi * q) * h * 0.50
            lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            place(lay, self.sun, sx, sy, 1, 1)
            dd = ImageDraw.Draw(lay)
            r = 30 * u * self.sc
            dd.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(255, 246, 214, 255))
            cut = Image.fromarray(((self.mask <= 0.2) * 255).astype(np.uint8))
            lay.putalpha(Image.fromarray(np.minimum(np.asarray(lay.getchannel("A")), np.asarray(cut))))
            img.alpha_composite(lay)
        else:
            q = (f - 0.62) / 0.38
            mx = w * (0.85 - 0.7 * q)
            my = h * 0.30 - math.sin(math.pi * q) * h * 0.12
            dd = ImageDraw.Draw(img)
            r = self.moon_r
            dd.ellipse([mx - r, my - r, mx + r, my + r], fill=(246, 236, 196))
            dd.ellipse([mx - r + 12 * u, my - r - 5 * u, mx + r + 12 * u, my + r - 5 * u], fill=tuple(int(c) for c in top))
        # three small lights on the hillside (the first three Muslims)
        if self.three is not None and t > self.three:
            a = ease_out(prog(t, self.three, self.three + 0.6))
            night = 1 - k * 0.6
            for i, (x, y) in enumerate(self.lights):
                fl = 0.85 + 0.15 * math.sin(t * 9 + i * 2)
                place(img, orn.glow(int(46 * u), (255, 200, 110), 0.9 * a * night * fl), x, y)
                dd = ImageDraw.Draw(img)
                r = 4 * u
                dd.ellipse([x - r, y - r, x + r, y + r], fill=(255, 236, 180))
        # day marks: right to left
        n = self.n
        gap = 54 * u
        x0 = w / 2 + gap * (n - 1) / 2
        done = min(n, int(p + 0.38))                     # a day counts once its sun has set
        for i in range(n):
            x = x0 - i * gap
            sp = self.mark_full if i < done else self.mark_empty
            pop = 1.0
            if i == done - 1 and p < n + 0.5:
                tc = (int(p + 0.38) - 0.38)
                pop = 1 + 0.4 * math.exp(-max(0.0, p - tc) * 6)
            place(img, sp, x, h * 0.075, pop, 1.0 if i < done else 0.7)
        return img.convert("RGB")


# ================================================================== one third
class Third:
    """A gold medallion splits into three; one third fills with gold from `fill_at`."""

    def __init__(self, w, h, u, seed, spec):
        self.w, self.h, self.u = w, h, u
        self.start = float(spec.get("start", 0))
        fa = spec.get("fill_at")
        self.fill = (float(fa) - self.start) if fa is not None else 1.2
        rng = np.random.default_rng(seed)
        bg = _vgrad(w, h, [(0, (16, 26, 58)), (1, (26, 40, 84))])
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        dd = np.sqrt((xx - w / 2) ** 2 + (yy - h * 0.47) ** 2)
        bg += (np.clip(1 - dd / (w * 0.7), 0, 1) ** 2 * 50)[..., None] * np.array([1.0, 0.9, 0.6])
        img = _to_img(_grain(bg, rng, 2)).convert("RGBA")
        d = ImageDraw.Draw(img)
        step = 70 * u
        for gy in np.arange(0, h + step, step):                 # faint girih stars
            for gx in np.arange(0, w + step, step):
                ox = step / 2 if int(gy / step) % 2 else 0
                d.polygon(orn.star_pts(gx + ox, gy, step * 0.36, step * 0.17, 8), outline=(46, 62, 112), width=max(1, int(1.5 * u)))
        self.base = img
        self.cx, self.cy, self.R = w / 2, h * 0.47, w * 0.33
        df, dt = spec.get("days_from"), spec.get("days_to")
        self.days = (float(df) - self.start, float(dt) - self.start) if df is not None and dt is not None else None
        self.star_on = orn.star_sprite(20 * u, u, (240, 200, 100), n=8, inner=0.55)
        self.star_off = orn.star_sprite(20 * u, u, (90, 100, 150), n=8, inner=0.55)
        self.ring = orn.star_sprite(self.R * 1.20, u, (214, 168, 84), n=24, inner=0.93)
        self.ring2 = orn.star_sprite(self.R * 1.34, u, (120, 104, 80), n=12, inner=0.80)

    def frame(self, t):
        w, h, u = self.w, self.h, self.u
        img = self.base.copy()
        cx, cy, R = self.cx, self.cy, self.R
        place(img, self.ring2, cx, cy, 1, 0.45, -t * 4)
        place(img, self.ring, cx, cy, 1, 0.95, t * 6)
        lay = Image.new("RGBA", (int(2 * R * K + 8), int(2 * R * K + 8)), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        c = R * K + 4
        d.ellipse([c - R * K, c - R * K, c + R * K, c + R * K], fill=(30, 46, 92, 255), outline=(226, 186, 100, 255), width=max(1, int(8 * u * K)))
        if self.days is not None:                    # seven days light up on an arc above, right to left
            d0, d1 = self.days
            for i in range(7):
                ang = math.radians(-90 + (i - 3) * -17)
                x = cx + R * 1.42 * math.cos(ang)
                y = cy + R * 1.42 * math.sin(ang)
                ti = d0 + (d1 - d0) * i / 6
                on = t >= ti
                pop = 1 + 0.5 * math.exp(-max(0.0, t - ti) * 6) if on else 1
                place(img, self.star_on if on else self.star_off, x, y, pop, 1 if on else 0.7)
        pf = ease_io(prog(t, self.fill, self.fill + 1.2))
        if pf > 0:                                   # the filled third sweeps from the top, clockwise (RTL reading: right side first)
            a0 = -90
            d.pieslice([c - R * K * 0.94, c - R * K * 0.94, c + R * K * 0.94, c + R * K * 0.94], a0, a0 + 120 * pf,
                       fill=(222, 176, 84, 255))
        pl = ease_io(prog(t, 0.3, 1.0))
        for k in range(3):                           # the three dividing lines
            a = math.radians(-90 + 120 * k)
            d.line([(c, c), (c + R * K * 0.94 * pl * math.cos(a), c + R * K * 0.94 * pl * math.sin(a))],
                   fill=(226, 186, 100, 255), width=max(1, int(6 * u * K)))
        d.ellipse([c - 16 * u * K, c - 16 * u * K, c + 16 * u * K, c + 16 * u * K], fill=(226, 186, 100, 255))
        lay = _down(lay, 2 * R + 8 / K, 2 * R + 8 / K)
        place(img, lay, cx, cy)
        if pf > 0:
            a = math.radians(-90 + 60)
            gx, gy = cx + R * 0.55 * math.cos(a), cy + R * 0.55 * math.sin(a)
            place(img, orn.glow(int(R * 0.9), (255, 220, 140), 0.35 * pf), gx, gy)
            st = orn.star_sprite(16 * u, u, (255, 250, 220), n=4, inner=0.3)
            for i in range(3):
                place(img, st, gx + R * 0.3 * math.cos(t * 2 + i * 2), gy + R * 0.3 * math.sin(t * 2 + i * 2), 1,
                      pf * abs(math.sin(t * 3 + i)))
        return img.convert("RGB")


# ================================================================== the earth at night
class Earth:
    """The earth at night, turning slowly. From `fill_at` lights spread over the land from Makkah
    (billions of Muslims today); from `three_at` they all go out but three near Makkah."""

    def __init__(self, w, h, u, seed, spec):
        from . import bgs
        self.w, self.h, self.u = w, h, u
        self.start = float(spec.get("start", 0))
        fa, ta = spec.get("fill_at"), spec.get("three_at")
        self.fill = (float(fa) - self.start) if fa is not None else None
        self.three = (float(ta) - self.start) if ta is not None else None
        self.full0 = bool(spec.get("full", False))
        rng = np.random.default_rng(seed)
        bg = np.zeros((h, w, 3), np.float32) + np.array([6, 8, 20], np.float32)
        for _ in range(240):
            x, y = rng.uniform(0, w), rng.uniform(0, h)
            r = rng.uniform(0.5, 1.6) * u
            bg[int(max(0, y - r)):int(y + r + 1), int(max(0, x - r)):int(x + r + 1)] += rng.uniform(60, 180)
        self.bg = _to_img(bg).convert("RGBA")
        self.R = R = int(w * 0.40)
        self.cx, self.cy = w / 2, h * 0.50
        place(self.bg, orn.glow(int(R * 1.25), (90, 150, 255), 0.35), self.cx, self.cy)
        # land texture in lon/lat (procedural continents)
        TW, TH = 720, 360
        n = bgs._smooth(TH, TW, 34, rng) * 0.6 + bgs._smooth(TH, TW, 14, rng) * 0.28 + bgs._smooth(TH, TW, 5, rng) * 0.12
        lat = np.linspace(90, -90, TH)[:, None]
        n = n - 0.08 * (np.abs(lat) > 70)
        self.land = (n > np.quantile(n, 0.64)) & (np.abs(lat) < 68)
        # make sure Makkah (lon 40, lat 21) sits on land
        self.mk = (40.0, 21.0)
        li, lj = int((90 - 21) / 180 * TH), int((40 + 180) / 360 * TW)
        yy, xx = np.mgrid[0:TH, 0:TW]
        self.land |= ((yy - li) ** 2 + (xx - lj) ** 2) < 18 ** 2
        self.TW, self.TH = TW, TH
        # per-pixel sphere coords
        Y, X = np.mgrid[0:2 * R, 0:2 * R].astype(np.float32)
        nx, ny = (X - R + 0.5) / R, (Y - R + 0.5) / R
        rr = nx ** 2 + ny ** 2
        self.disk = rr <= 1
        nz = np.sqrt(np.clip(1 - rr, 0, 1))
        self.nx, self.ny, self.nz = nx, ny, nz
        self.lat_px = np.degrees(np.arcsin(np.clip(-ny, -1, 1)))
        self.shade = np.clip(0.35 + 0.65 * (nz * 0.8 - nx * 0.3 - ny * 0.2), 0.15, 1.0)
        # lights: points on land, spread weighted to land, with their distance from Makkah
        pts = []
        cities = []
        while len(cities) < 260:                        # light clusters (towns) over the land
            lo, la = rng.uniform(-180, 180), math.degrees(math.asin(rng.uniform(-0.85, 0.92)))
            i, j = int((90 - la) / 180 * (TH - 1)), int((lo + 180) / 360 * (TW - 1))
            if self.land[i, j]:
                cities.append((lo, la, rng.uniform(0.6, 3.5)))
        while len(pts) < 7000:
            if rng.random() < 0.7:
                lo0, la0, sp = cities[int(rng.integers(len(cities)))]
                lo, la = lo0 + rng.normal(0, sp), la0 + rng.normal(0, sp * 0.8)
                la = max(-80.0, min(80.0, la))
                lo = (lo + 180) % 360 - 180
            else:
                lo, la = rng.uniform(-180, 180), math.degrees(math.asin(rng.uniform(-0.85, 0.92)))
            i, j = int((90 - la) / 180 * (TH - 1)), int((lo + 180) / 360 * (TW - 1))
            if self.land[i, j]:
                pts.append((lo, la))
        pts = np.array(pts, np.float32)
        lo0, la0 = np.radians(self.mk[0]), np.radians(self.mk[1])
        lo1, la1 = np.radians(pts[:, 0]), np.radians(pts[:, 1])
        dist = np.arccos(np.clip(np.sin(la0) * np.sin(la1) + np.cos(la0) * np.cos(la1) * np.cos(lo1 - lo0), -1, 1))
        order = np.argsort(dist)
        self.pts, self.dist = pts[order], dist[order]
        self.bright = rng.uniform(0.5, 1.0, len(self.pts)).astype(np.float32)
        self.three_pts = np.array([[40.0, 21.0], [47.0, 25.0], [34.0, 17.0]], np.float32)
        self.glow3 = orn.glow(int(40 * u), (255, 214, 120), 0.95)

    def frame(self, t):
        w, h, u = self.w, self.h, self.u
        R = self.R
        rot = -10.0 + t * 4.0                         # degrees of longitude at the centre
        lon_c = self.mk[0] + rot * 0.0 - 5 + t * -3.0
        lat_c = 18.0
        # orthographic inverse: pixel -> lon/lat with centre (lon_c, lat_c)
        phi0 = math.radians(lat_c)
        x, y, z = self.nx, -self.ny, self.nz
        lat = np.arcsin(np.clip(y * math.cos(phi0) + z * math.sin(phi0), -1, 1))
        lon = math.radians(lon_c) + np.arctan2(x, z * math.cos(phi0) - y * math.sin(phi0))
        lon_d = (np.degrees(lon) + 180) % 360
        i = ((90 - np.degrees(lat)) / 180 * (self.TH - 1)).astype(np.int32).clip(0, self.TH - 1)
        j = (lon_d / 360 * (self.TW - 1)).astype(np.int32).clip(0, self.TW - 1)
        land = self.land[i, j]
        ocean = np.array([10, 24, 60], np.float32)
        ground = np.array([44, 52, 60], np.float32)
        col = np.where(land[..., None], ground, ocean) * self.shade[..., None]
        rim = np.clip((1 - self.nz) * 1.6, 0, 1) ** 3
        col = col * (1 - rim[..., None] * 0.45) + np.array([80, 140, 255], np.float32) * rim[..., None] * 0.45
        alpha = (self.disk * 255).astype(np.uint8)
        globe = np.dstack([col.clip(0, 255).astype(np.uint8), alpha])
        img = self.bg.copy()
        # lights
        buf = np.zeros((2 * R, 2 * R), np.float32)
        if self.fill is not None or self.full0:
            if self.full0 and (self.fill is None or t < self.fill):
                reach = 4.0
            else:
                reach = max(0.0, (t - self.fill)) * 1.5          # radians of spread per second
            lvl = 1.0
            if self.three is not None:
                lvl = 1 - ease_io(prog(t, self.three, self.three + 0.9))
            n = int(np.searchsorted(self.dist, reach))
            if n > 0 and lvl > 0:
                P = self.pts[:n]
                lo1, la1 = np.radians(P[:, 0]), np.radians(P[:, 1])
                dl = lo1 - math.radians(lon_c)
                xs = np.cos(la1) * np.sin(dl)
                ys = np.sin(la1) * math.cos(phi0) - np.cos(la1) * math.sin(phi0) * np.cos(dl)
                zs = np.sin(la1) * math.sin(phi0) + np.cos(la1) * math.cos(phi0) * np.cos(dl)
                vis = zs > 0.05
                px = ((xs[vis] + 1) * R).astype(np.int32).clip(0, 2 * R - 1)
                py = ((1 - ys[vis]) * R).astype(np.int32).clip(0, 2 * R - 1)
                fresh = np.clip((reach - self.dist[:n][vis]) * 3, 0, 1)
                limb = np.clip(zs[vis], 0, 1) ** 1.2         # fewer, dimmer lights toward the edge
                np.add.at(buf, (py, px), self.bright[:n][vis] * fresh * lvl * limb * 0.8)
        lights = Image.fromarray((buf.clip(0, 1) * 255).astype(np.uint8))
        halo = np.asarray(lights.filter(ImageFilter.GaussianBlur(4 * u))).astype(np.float32) / 255 * 9
        core = np.asarray(lights.filter(ImageFilter.GaussianBlur(0.8))).astype(np.float32) / 255 * 3
        add = (np.clip(halo, 0, 1)[..., None] * np.array([235, 150, 60], np.float32) * 0.8 +
               np.clip(core, 0, 1)[..., None] * np.array([255, 240, 200], np.float32))
        g = globe.astype(np.float32)
        g[..., :3] = np.clip(g[..., :3] + add * self.disk[..., None], 0, 255)
        img.alpha_composite(Image.fromarray(g.astype(np.uint8), "RGBA"), (int(self.cx - R), int(self.cy - R)))
        # the three lights stay
        if self.three is not None and t > self.three - 0.2:
            a = ease_out(prog(t, self.three - 0.2, self.three + 0.5))
            for k, (lo, la) in enumerate(self.three_pts):
                la1, dl = math.radians(la), math.radians(lo - lon_c)
                xs = math.cos(la1) * math.sin(dl)
                ys = math.sin(la1) * math.cos(phi0) - math.cos(la1) * math.sin(phi0) * math.cos(dl)
                X = self.cx - R + (xs + 1) * R
                Y = self.cy - R + (1 - ys) * R
                fl = 0.85 + 0.15 * math.sin(t * 8 + k * 2)
                place(img, self.glow3, X, Y, 1, a * fl)
                dd = ImageDraw.Draw(img)
                r = 4 * u
                dd.ellipse([X - r, Y - r, X + r, Y + r], fill=(255, 246, 214))
        return img.convert("RGB")


# ================================================================== three lanterns
def lantern_sprite(s, lit):
    """An old brass lantern with star-pierced glass panes; lit = warm light inside."""
    W, H = int(170 * s), int(330 * s)
    img = Image.new("RGBA", (W * K, H * K), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    def P(x, y):
        return (W * K / 2 + x * s * K, y * s * K)
    brass, dark = (196, 150, 72, 255), (120, 84, 40, 255)
    d.ellipse([*P(-10, 0), *P(10, 20)], outline=brass, width=max(1, int(4 * s * K)))          # ring
    d.polygon([P(-16, 18), P(16, 18), P(46, 62), P(-46, 62)], fill=brass)                      # cap
    d.chord([*P(-46, 40), *P(46, 84)], 180, 360, fill=brass)
    d.rectangle([*P(-60, 62), *P(60, 74)], fill=dark)
    glass_pts = [P(-56, 74), P(56, 74), P(72, 150), P(56, 236), P(-56, 236), P(-72, 150)]
    if lit:
        d.polygon(glass_pts, fill=(255, 206, 118, 255))
        d.ellipse([*P(-40, 110), *P(40, 200)], fill=(255, 240, 196, 255))
    else:
        d.polygon(glass_pts, fill=(62, 52, 50, 255))
    for x in (-56, -19, 19, 56):                                                                # frame bars
        d.line([P(x, 74), P(x * 1.28, 150), P(x, 236)], fill=dark, width=max(1, int(5 * s * K)))
    pane_c = [(-37, 150), (0, 150), (37, 150)]
    for (x, y) in pane_c:                                                                       # pierced stars
        for yy, r in ((y - 46, 9), (y, 14), (y + 46, 9)):
            cx, cy = P(x, yy)
            col = (255, 250, 230, 255) if lit else (90, 78, 72, 255)
            d.polygon(orn.star_pts(cx, cy, r * s * K, r * 0.45 * s * K, 8), fill=col)
    d.line(glass_pts + [glass_pts[0]], fill=dark, width=max(1, int(5 * s * K)))
    d.rectangle([*P(-58, 236), *P(58, 248)], fill=dark)
    d.chord([*P(-50, 220), *P(50, 284)], 0, 180, fill=brass)
    d.polygon([P(-8, 280), P(8, 280), P(0, 318)], fill=brass)                                    # finial
    d.ellipse([*P(-7, 300), *P(7, 314)], fill=brass)
    return _down(img, W, H)


class Lanterns:
    """Three hanging lanterns under an arcade at night; each lights up at its time in `lamp_at`
    (right to left), with a small name tag from `names`."""

    def __init__(self, w, h, u, seed, spec):
        self.w, self.h, self.u = w, h, u
        self.start = float(spec.get("start", 0))
        at = spec.get("lamp_at")
        self.at = [float(x) - self.start for x in at] if at else [0.6, 1.4, 2.2]
        names = spec.get("names") or []
        rng = np.random.default_rng(seed)
        sc = w / 840
        sky = _vgrad(w, h, [(0, (10, 14, 36)), (1, (30, 36, 72))])
        img = _to_img(_grain(sky, rng, 2)).convert("RGBA")
        d = ImageDraw.Draw(img)
        for _ in range(90):
            x, y = rng.uniform(0, w), rng.uniform(0, h)
            r = rng.uniform(0.5, 1.3) * u
            d.ellipse([x - r, y - r, x + r, y + r], fill=(200, 200, 230))
        wall = Image.new("RGBA", (w, h), (70, 54, 52, 255))
        md = Image.new("L", (w, h), 255)
        mdd = ImageDraw.Draw(md)
        self.xs = [w * 0.82, w * 0.50, w * 0.18]
        aw = w * 0.29
        self.spring = h * 0.34
        for x in self.xs:
            mdd.rectangle([x - aw / 2, self.spring, x + aw / 2, h * 0.86], fill=0)
            mdd.pieslice([x - aw / 2, self.spring - aw * 0.62, x + aw / 2, self.spring + aw * 0.62], 180, 360, fill=0)
        wd = ImageDraw.Draw(wall)
        for k in range(18):                       # stone courses
            y = h * 0.055 * k
            wd.line([(0, y), (w, y)], fill=(58, 44, 44), width=max(1, int(1.5 * u)))
            for j in range(8):
                x = (j + 0.5 * (k % 2)) * w / 7
                wd.line([(x, y), (x, y + h * 0.055)], fill=(58, 44, 44), width=max(1, int(1.5 * u)))
        wall.putalpha(md)
        for x in self.xs:
            wd.arc([x - aw / 2 - 7 * u, self.spring - aw * 0.62 - 7 * u, x + aw / 2 + 7 * u, self.spring + aw * 0.62 + 7 * u],
                   180, 360, fill=(196, 156, 90), width=max(1, int(6 * u)))
            wd.line([(x - aw / 2 - 4 * u, self.spring), (x - aw / 2 - 4 * u, h * 0.86)], fill=(196, 156, 90), width=max(1, int(4 * u)))
            wd.line([(x + aw / 2 + 4 * u, self.spring), (x + aw / 2 + 4 * u, h * 0.86)], fill=(196, 156, 90), width=max(1, int(4 * u)))
        wd.rectangle([0, h * 0.86, w, h], fill=(86, 70, 64, 255))
        wd.line([(0, h * 0.86), (w, h * 0.86)], fill=(196, 156, 90), width=max(1, int(3 * u)))
        img.alpha_composite(wall)
        self.base = img
        self.lit = lantern_sprite(u * sc * 0.95, True)
        self.dark = lantern_sprite(u * sc * 0.95, False)
        self.tags = [A.hanging_tag(nm, 30 * u, u) if nm else None for nm in names[:3]]
        while len(self.tags) < 3:
            self.tags.append(None)
        self.top = self.spring - aw * 0.62
        self.hang = h * 0.40

    def frame(self, t):
        w, h, u = self.w, self.h, self.u
        img = self.base.copy()
        d = ImageDraw.Draw(img)
        for k, x in enumerate(self.xs):
            sw = 2.2 * math.sin(t * 1.2 + k * 1.7)
            pl = prog(t, self.at[k], self.at[k] + 0.45)
            ly = self.hang
            bx = x + math.sin(math.radians(sw)) * (ly - self.top)
            d.line([(x, self.top + 4 * u), (bx, ly)], fill=(150, 116, 60), width=max(1, int(3 * u)))
            cy = ly + self.lit.height * 0.46
            if pl > 0:
                fl = 0.9 + 0.1 * math.sin(t * 11 + k * 3)
                burst = 1 + 0.5 * math.exp(-max(0.0, t - self.at[k]) * 4)
                place(img, orn.glow(int(190 * u * burst), (255, 190, 96), 0.6 * ease_out(pl) * fl), bx, cy)
            sp = self.dark if pl <= 0 else (self.lit if pl >= 1 else Image.blend(self.dark, self.lit, pl))
            place(img, sp, bx, ly + sp.height / 2, 1, 1, sw)
            tg = self.tags[k]
            if tg is not None and pl > 0:
                pn = ease_out(prog(t, self.at[k] + 0.1, self.at[k] + 0.45))
                place(img, tg, x, h * 0.79 + (1 - pn) * 16 * u, 1, pn, (-2, 1, 2)[k])
        return img.convert("RGB")


STORIES = {"caravan": Caravan, "cave": Cave, "kaaba": Kaaba, "coins": Coins, "archery": Archery, "idols": Idols,
           "days": Days, "third": Third, "earth": Earth, "lanterns": Lanterns}


class ArchiveStory(S.Scene):
    """An animated story picture on the photo card (no people), with an optional hanging tag."""
    type = "story"
    default_bg = "archive"
    default_transition = "dissolve"

    def prepare(self):
        u = self.u
        self.hd = A._heading(self)
        if self.hd is not None:
            self._div = orn.divider(460 * u, u)
        dw, dh, dcy = (760, 920, 0.462) if self.hd is not None else (840, 1020, 0.404)
        self.vw = int(float(self.spec.get("w", dw)) * u)
        self.vh = int(float(self.spec.get("h", dh)) * u)
        self.cy = float(self.spec.get("cy", dcy)) * self.H
        b = int(16 * u)
        self.border = b
        self.card = A.deckled_card(self.vw + 2 * b, self.vh + 2 * b, int(self.start * 10) % 89, color=(248, 242, 228), u=u)
        sh = Image.new("RGBA", self.card.size, (0, 0, 0, 0))
        sh.putalpha(self.card.getchannel("A"))
        self.shadow = S.shadow_sprite(sh, 22 * u, 0.6)
        self.pin = A.pin_sprite(u)
        kind = self.spec.get("story", "caravan")
        spec = dict(self.spec, start=self.start)
        self.pic = STORIES[kind](self.vw, self.vh, u, int(self.start * 7) % 101 + 3, spec)
        self.gr = float(self.spec.get("grade", 0.15))
        lb = self.spec.get("label")
        self.tag = A.hanging_tag(lb, float(self.spec.get("label_size", 52)) * u, u) if lb else None
        lb2 = self.spec.get("label2")
        self.tag2 = A.hanging_tag(lb2, float(self.spec.get("label_size", 52)) * u, u) if lb2 else None

    def draw(self, img, t):
        W, H, u = self.W, self.H, self.u
        if self.hd is not None:
            A._draw_heading(self, img, self.hd, t)
        p = prog(t, 0, 0.45)
        if p <= 0:
            return
        f = self.pic.frame(max(0.0, t))
        if self.gr > 0:
            f = Image.blend(f, S.grade(f), self.gr)
        card = self.card.copy()
        card.paste(f, (self.border, self.border))
        card.putalpha(self.card.getchannel("A"))
        e = ease_out(p)
        s = 1.0 if p >= 1 else 1.05 - 0.05 * e
        cx = W / 2
        place(img, self.shadow, cx + (4 + 6 * e) * u, self.cy + (8 + 12 * e) * u, s, e)
        place(img, card, cx, self.cy, s, e)
        place(img, self.pin, cx, self.cy - card.height / 2 + 24 * u, 1, ease_out(prog(t, 0.3, 0.45)))
        st = self.spec.get("strike_at")
        if st is not None:
            ps = ease_io(prog(t, float(st) - self.start, float(st) - self.start + 0.4))
            if ps > 0:
                A.red_x(img, cx, self.cy, min(self.vw, self.vh) * 0.36, ps, u, seed=7)
        l2 = self.spec.get("label2_at")
        t2 = (float(l2) - self.start) if (self.tag2 is not None and l2 is not None) else None
        if self.tag is not None:
            la = self.spec.get("label_at")
            t0 = (float(la) - self.start) if la is not None else 0.5
            pn = prog(t, t0, t0 + 0.35)
            if t2 is not None:
                pn = min(pn, 1 - prog(t, t2, t2 + 0.25))
            if pn > 0:
                x = cx + card.width / 2 - self.tag.width / 2 - 30 * u
                y = self.cy + card.height / 2 - 6 * u
                place(img, self.tag, x, y + (1 - ease_out(pn)) * 20 * u, 1, ease_out(pn), -2)
        if t2 is not None:
            pn = prog(t, t2 + 0.15, t2 + 0.5)
            if pn > 0:
                x = cx + card.width / 2 - self.tag2.width / 2 - 30 * u
                y = self.cy + card.height / 2 - 6 * u
                place(img, self.tag2, x, y + (1 - ease_out(pn)) * 20 * u, 1, ease_out(pn), 2)

    def sfx(self):
        return [(0.0, "paper", 0.7)] + super().sfx()


A.ARCHIVE_TYPES["story"] = ArchiveStory
S.TYPES["story"] = ArchiveStory
