"""Transitions between scenes.

arch      new scene opens through a growing mihrab-arch window with a gold rim
star      new scene opens through a rotating 8-point star (khatam)
page      new scene slides in from the left like a turned manuscript page (RTL book)
light     soft golden light bloom while cross-dissolving
dissolve  plain cross-dissolve
dark      dip through deep lapis
"""
import math

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

from .style import C
from .orn import arch_pts, star_pts
from .util import ease_io, ease_out

Q = 4  # masks drawn at 1/Q resolution then upscaled (soft edge, fast)


def _mask_poly(W, H, pts):
    m = Image.new("L", (W // Q, H // Q), 0)
    ImageDraw.Draw(m).polygon([(x / Q, y / Q) for x, y in pts], fill=255)
    return m


def _arch(W, H, p):
    w = max(2.0, W * 2.6 * p)
    h = w * 1.45
    cx, cy = W / 2, H * 0.52
    return arch_pts(cx - w / 2, cy - h * 0.62, cx + w / 2, cy + h * 0.38 + H * p, 0.22, steps=40)


def _star(W, H, p):
    r = max(1.0, H * 1.25 * p)
    return star_pts(W / 2, H * 0.42, r, r * 0.72, 8, rot=p * math.pi / 4)


def _masked(a, b, W, H, pts_fn, p, rim=True):
    m_small = _mask_poly(W, H, pts_fn(W, H, p))
    m = m_small.resize((W, H), Image.BILINEAR)
    out = Image.composite(b, a, m)
    if rim and 0.02 < p < 0.98:
        inner = _mask_poly(W, H, pts_fn(W, H, p * 0.965)).resize((W, H), Image.BILINEAR)
        ring = ImageChops.subtract(m, inner).filter(ImageFilter.GaussianBlur(2))
        ring = ring.point(lambda v: min(255, int(v * 2.2 * (1 - p * 0.5))))
        gold = Image.new("RGB", (W, H), C["gold_light"])
        out = Image.composite(gold, out, ring)
    return out


def apply(kind, a, b, p):
    """a, b: RGB images of equal size; p: 0..1 linear progress."""
    W, H = a.size
    e = ease_io(p)
    if kind == "arch":
        return _masked(a, b, W, H, _arch, e)
    if kind == "star":
        return _masked(a, b, W, H, _star, e)
    if kind == "page":
        x = int(-W * (1 - e))
        out = a.copy()
        if e < 1:
            shift = int(W * 0.18 * e)
            dark = Image.blend(a, Image.new("RGB", a.size, (10, 8, 6)), 0.45 * e)
            out = Image.new("RGB", a.size)
            out.paste(dark, (shift, 0))
            out.paste(dark.crop((0, 0, max(1, shift), H)), (0, 0))
        # shadow cast by the incoming page edge
        sw = int(W * 0.08)
        edge = x + W
        if 0 < edge < W + sw:
            grad = np.linspace(0.55, 0, sw)[None, :].repeat(H, 0)
            sh = Image.fromarray((grad * 255).astype(np.uint8), "L")
            black = Image.new("RGB", (sw, H), (20, 12, 4))
            region = out.crop((edge, 0, edge + sw, H))
            region = Image.composite(black, region, sh)
            out.paste(region, (edge, 0))
        out.paste(b.crop((max(0, -x), 0, W, H)), (max(0, x), 0))
        return out
    if kind == "light":
        out = Image.blend(a, b, e)
        k = math.sin(math.pi * p) * 0.38
        if k > 0.01:
            glow = Image.new("RGB", (W, H), (255, 226, 160))
            out = Image.blend(out, glow, k * 0.55)
        return out
    if kind == "dark":
        d = Image.new("RGB", (W, H), C["lapis_dark"])
        if p < 0.5:
            return Image.blend(a, d, ease_io(p * 2))
        return Image.blend(d, b, ease_io((p - 0.5) * 2))
    return Image.blend(a, b, e)
