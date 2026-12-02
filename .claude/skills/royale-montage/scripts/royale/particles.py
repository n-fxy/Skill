"""Falling gold coins and floating reward cards (depth layers), plus coin bursts.

Deterministic in t, so parallel workers render identical frames.
"""
import math
import random

from PIL import Image, ImageFilter

from .icons import cr_manifest, cr_names, icon
from .util import place


def tile_pool():
    """Floating items: Clash Royale cards and emotes from the pack (drawn cards if the pack is missing)."""
    cards, emotes = cr_names("card"), cr_names("emote")
    if cards or emotes:
        return cards * 2 + emotes
    return ["draw:card:crown", "draw:card:gem", "draw:card:star", "draw:card:chest", "draw:card:gift"]


COIN = "gold" if "gold" in cr_manifest() else "draw:coin"
GEM = "gem_icon" if "gem_icon" in cr_manifest() else "draw:gem:green"


class Particles:
    LAYERS = {
        #        count  size(px@1080)  speed(px/s)  blur  alpha
        "far": (20, (22, 34), (60, 110), 1.6, 0.55),
        "mid": (14, (40, 64), (130, 210), 0.0, 0.95),
        "near": (4, (120, 170), (260, 360), 7.0, 0.85),
    }

    def __init__(self, W, H, u, seed=7, density=1.0):
        self.W, self.H, self.u = W, H, u
        rnd = random.Random(seed)
        pool = tile_pool()
        self.items = {k: [] for k in self.LAYERS}
        self.spr = {}
        for layer, (n, (s0, s1), (v0, v1), blur, alpha) in self.LAYERS.items():
            n = int(round(n * density))
            for i in range(n):
                kind = "coin" if rnd.random() < 0.68 else "tile"
                size = rnd.uniform(s0, s1) * u * (0.85 if kind == "coin" else 1.15)
                x = rnd.random()
                if layer == "near":   # keep big blurred ones at the edges
                    x = rnd.uniform(0.0, 0.16) if i % 2 == 0 else rnd.uniform(0.84, 1.0)
                self.items[layer].append(dict(
                    kind=kind, inner=rnd.choice(pool), size=size, x=x, y0=rnd.random(),
                    v=rnd.uniform(v0, v1) * u, sway=rnd.uniform(6, 26) * u, sw=rnd.uniform(0.4, 1.3),
                    ph=rnd.uniform(0, 6.28), rot0=rnd.uniform(-40, 40), om=rnd.uniform(-55, 55),
                    spin=rnd.uniform(2.0, 5.0), blur=blur * u, alpha=alpha))

    def _sprite(self, it):
        key = (it["kind"], it["inner"] if it["kind"] == "tile" else "", int(it["size"]), round(it["blur"], 1))
        if key not in self.spr:
            if it["kind"] == "coin":
                im = icon(COIN, int(it["size"]))
            else:
                im = icon(it["inner"], int(it["size"] * (0.9 if it["inner"].startswith("emote") else 1.0)))
            if it["blur"] > 0.5:
                pad = int(it["blur"] * 3)
                big = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
                big.paste(im, (pad, pad))
                im = big.filter(ImageFilter.GaussianBlur(it["blur"]))
            self.spr[key] = im
        return self.spr[key]

    def draw(self, img, t, layers=("far", "mid"), alpha=1.0):
        if alpha <= 0.01:
            return
        H, W = self.H, self.W
        for layer in layers:
            for it in self.items[layer]:
                span = H + it["size"] * 2
                y = (it["y0"] * span + it["v"] * t) % span - it["size"]
                x = it["x"] * W + math.sin(t * it["sw"] + it["ph"]) * it["sway"]
                spr = self._sprite(it)
                if it["kind"] == "coin":
                    c = abs(math.cos(t * it["spin"] + it["ph"]))
                    sx = max(0.14, c)
                    s = spr.resize((max(1, int(spr.width * sx)), spr.height), Image.BILINEAR)
                    place(img, s, x, y, 1.0, it["alpha"] * alpha, rot=it["rot0"] * 0.3)
                else:
                    rot = it["rot0"] + it["om"] * t * 0.4
                    place(img, spr, x, y, 1.0, it["alpha"] * alpha, rot=rot)


class Burst:
    """Coins exploding out of a point at time t0 (local seconds), falling with gravity."""

    def __init__(self, cx, cy, u, n=16, seed=3, size=58, power=1.0):
        rnd = random.Random(seed)
        self.cx, self.cy, self.u = cx, cy, u
        self.parts = []
        for i in range(n):
            a = rnd.uniform(-math.pi * 0.95, -math.pi * 0.05)
            sp = rnd.uniform(700, 1500) * u * power
            self.parts.append(dict(vx=math.cos(a) * sp, vy=math.sin(a) * sp, s=rnd.uniform(0.6, 1.2),
                                   spin=rnd.uniform(4, 9), ph=rnd.uniform(0, 6), kind="coin" if i % 4 else "gem"))
        self.coin = icon(COIN, int(size * u))
        self.gem = icon(GEM, int(size * u * 0.8))

    def draw(self, img, dt):
        if dt < 0 or dt > 1.6:
            return
        g = 2600 * self.u
        a = 1.0 if dt < 1.1 else max(0.0, 1 - (dt - 1.1) / 0.5)
        for p in self.parts:
            x = self.cx + p["vx"] * dt
            y = self.cy + p["vy"] * dt + 0.5 * g * dt * dt
            spr = self.coin if p["kind"] == "coin" else self.gem
            c = max(0.15, abs(math.cos(dt * p["spin"] + p["ph"]))) if p["kind"] == "coin" else 1.0
            s = spr.resize((max(1, int(spr.width * p["s"] * c)), max(1, int(spr.height * p["s"]))), Image.BILINEAR)
            place(img, s, x, y, 1.0, a)
