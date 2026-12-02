"""Transitions between scenes. Backgrounds and foreground layers move separately,
so footage keeps playing underneath while titles/panels whip across."""
from PIL import Image

from .util import clamp01, ease_in, ease_io, ease_out, hblur

KINDS = ("slide", "slide_left", "zoom", "pop", "flash", "cut")


def _shift(dst, layer, dx, blur):
    if blur > 2:
        layer = hblur(layer, blur)
    dst.alpha_composite(layer, (int(dx), 0)) if dx >= 0 else dst.alpha_composite(
        layer.crop((int(-dx), 0, layer.width, layer.height)), (0, 0))


def _scaled(dst, layer, s, alpha):
    if alpha <= 0.01 or s <= 0.02:
        return
    W, H = layer.size
    if abs(s - 1) > 0.003:
        L = layer.resize((max(1, int(W * s)), max(1, int(H * s))), Image.BILINEAR)
    else:
        L = layer
    if alpha < 0.999:
        L = L.copy()
        L.putalpha(L.getchannel("A").point(lambda v: int(v * alpha)))
    x, y = (W - L.width) // 2, (H - L.height) // 2
    if x >= 0:
        dst.alpha_composite(L, (x, y))
    else:
        dst.alpha_composite(L.crop((-x, -y, -x + W, -y + H)), (0, 0))


def compose(kind, bgA, bgB, fgA, fgB, p, W):
    """bg*: RGB frames, fg*: RGBA layers (or None). Returns (bg RGBA, fg RGBA layer) for progress p."""
    p = clamp01(p)
    if kind == "cut":
        return (bgB if p >= 0.5 else bgA).convert("RGBA"), (fgB if p >= 0.5 else fgA)
    bg = Image.blend(bgA, bgB, ease_io(clamp01((p - 0.15) / 0.7))).convert("RGBA")
    fg = Image.new("RGBA", (W, bgA.height), (0, 0, 0, 0))
    if kind in ("slide", "slide_left"):
        d = -1 if kind == "slide" else 1          # slide: old exits left, new enters from right
        e = ease_io(p)
        speed = abs(ease_io(min(1, p + 0.05)) - ease_io(max(0, p - 0.05))) * 10
        blur = speed * W * 0.022
        if fgA is not None:
            _shift(fg, fgA, d * e * W, blur)
        if fgB is not None:
            _shift(fg, fgB, -d * (1 - e) * W, blur)
        return bg, fg
    if kind == "zoom":
        if fgA is not None and p < 0.6:
            _scaled(fg, fgA, 1 + 0.5 * ease_in(p / 0.6), 1 - clamp01(p / 0.5))
        if fgB is not None and p > 0.3:
            q = clamp01((p - 0.3) / 0.7)
            _scaled(fg, fgB, 1.45 - 0.45 * ease_out(q), clamp01(q * 2.5))
        return bg, fg
    if kind == "pop":
        if fgA is not None and p < 0.5:
            _scaled(fg, fgA, 1 - ease_in(p / 0.5) * 0.9, 1 - ease_in(p / 0.5))
        if fgB is not None and p >= 0.5:
            fg.alpha_composite(fgB) if p >= 0.999 else _scaled(fg, fgB, 0.2 + 0.8 * ease_out((p - 0.5) / 0.5),
                                                              clamp01((p - 0.5) * 6))
        return bg, fg
    if kind == "flash":
        fg = fgB if p >= 0.5 else fgA
        return (bgB if p >= 0.5 else bgA).convert("RGBA"), fg
    raise ValueError(f"unknown transition '{kind}' ({', '.join(KINDS)})")


def flash_alpha(kind, p):
    """White flash amount for this transition at progress p."""
    if kind == "flash":
        return max(0.0, 1 - abs(p - 0.5) / 0.5) ** 2 * 0.85
    if kind == "zoom":
        return max(0.0, 1 - abs(p - 0.45) / 0.25) * 0.35
    return 0.0
