"""Easing + compositing helpers."""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def clamp01(x):
    return 0.0 if x < 0 else 1.0 if x > 1 else x


def prog(t, t0, t1):
    if t1 <= t0:
        return 1.0 if t >= t1 else 0.0
    return clamp01((t - t0) / (t1 - t0))


def ease_out(x):
    x = clamp01(x)
    return 1 - (1 - x) ** 3


def ease_in(x):
    x = clamp01(x)
    return x ** 3


def ease_io(x):
    x = clamp01(x)
    return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


def ease_back(x, s=1.7):
    x = clamp01(x)
    c3 = s + 1
    return 1 + c3 * (x - 1) ** 3 + s * (x - 1) ** 2


def ease_elastic(x):
    x = clamp01(x)
    if x in (0.0, 1.0):
        return x
    return 2 ** (-10 * x) * math.sin((x * 10 - 0.75) * (2 * math.pi) / 3) + 1


def lerp(a, b, x):
    return a + (b - a) * x


def with_alpha(img, a):
    if a >= 0.999:
        return img
    out = img.copy()
    out.putalpha(img.getchannel("A").point(lambda v: int(v * a)))
    return out


def comp(dst, src, x, y, alpha=1.0):
    """alpha_composite src onto dst at top-left (x, y), clipped to the canvas."""
    if src is None or alpha <= 0.003:
        return
    x, y = int(round(x)), int(round(y))
    sx0, sy0 = max(0, -x), max(0, -y)
    dx0, dy0 = max(0, x), max(0, y)
    w = min(src.width - sx0, dst.width - dx0)
    h = min(src.height - sy0, dst.height - dy0)
    if w <= 0 or h <= 0:
        return
    if sx0 or sy0 or w < src.width or h < src.height:
        src = src.crop((sx0, sy0, sx0 + w, sy0 + h))
    if alpha < 0.999:
        src = with_alpha(src, alpha)
    dst.alpha_composite(src, (dx0, dy0))


def place(dst, sprite, cx, cy, scale=1.0, alpha=1.0, rot=0.0, resample=Image.BILINEAR):
    if sprite is None or alpha <= 0.003 or scale <= 0.01:
        return
    s = sprite
    if abs(scale - 1) > 0.003:
        s = s.resize((max(1, int(s.width * scale)), max(1, int(s.height * scale))), resample)
    if abs(rot) > 0.1:
        s = s.rotate(rot, resample=Image.BICUBIC, expand=True)
    comp(dst, s, cx - s.width / 2, cy - s.height / 2, alpha)


def rrect_mask(w, h, r, ss=2):
    m = Image.new("L", (w * ss, h * ss), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w * ss - 1, h * ss - 1), r * ss, fill=255)
    return m.resize((w, h), Image.LANCZOS)


def vgrad(w, h, stops):
    ys = np.linspace(0, 1, h)
    pos = np.linspace(0, 1, len(stops))
    cols = np.array([s[:3] for s in stops], float)
    g = np.stack([np.interp(ys, pos, cols[:, c]) for c in range(3)], 1)
    arr = np.repeat(g[:, None, :], w, 1).astype(np.uint8)
    return Image.fromarray(arr, "RGB")


def radial(w, h, color, power=2.0, alpha=255):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    a = np.clip(1 - d, 0, 1) ** power * alpha
    im = Image.new("RGBA", (w, h), tuple(color) + (0,))
    im.putalpha(Image.fromarray(a.astype(np.uint8)))
    return im


def shadow(sprite, blur, opacity=0.55, spread=0):
    a = sprite.getchannel("A")
    if spread:
        a = a.filter(ImageFilter.MaxFilter(spread * 2 + 1))
    pad = int(blur * 3) + spread
    big = Image.new("L", (sprite.width + 2 * pad, sprite.height + 2 * pad), 0)
    big.paste(a, (pad, pad))
    big = big.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(v * opacity))
    out = Image.new("RGBA", big.size, (0, 0, 0, 0))
    out.putalpha(big)
    return out, pad


def hblur(img, k):
    """Cheap horizontal motion blur (k px) for RGBA/RGB images."""
    k = int(k)
    if k < 2:
        return img
    w, h = img.size
    f = max(1, k // 2)
    small = img.resize((max(1, w // f), h), Image.BILINEAR)
    return small.resize((w, h), Image.BILINEAR)
