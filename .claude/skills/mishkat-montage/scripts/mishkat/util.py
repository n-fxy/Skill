"""Easing, compositing and Arabic-aware text helpers."""
import math
import re
import unicodedata

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .style import HAS_RAQM, font, role_for

# ------------------------------------------------------------------ easing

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


def ease_sine(x):
    x = clamp01(x)
    return -(math.cos(math.pi * x) - 1) / 2


def ease_back(x, s=1.5):
    x = clamp01(x)
    c3 = s + 1
    return 1 + c3 * (x - 1) ** 3 + s * (x - 1) ** 2


def lerp(a, b, x):
    return a + (b - a) * x


def lerp_col(a, b, x):
    return tuple(int(round(lerp(a[i], b[i], x))) for i in range(len(a)))


# ------------------------------------------------------------- compositing

def with_alpha(img, a):
    if a >= 0.999:
        return img
    out = img.copy()
    out.putalpha(img.getchannel("A").point(lambda v: int(v * a)))
    return out


def comp(dst, src, x, y, alpha=1.0):
    """alpha_composite src onto dst at top-left (x, y); clips to the canvas."""
    if alpha <= 0.003 or src is None:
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


def transform(sprite, scale=1.0, rot=0.0):
    out = sprite
    if abs(scale - 1) > 0.002:
        w = max(1, int(round(sprite.width * scale)))
        h = max(1, int(round(sprite.height * scale)))
        out = out.resize((w, h), Image.BICUBIC)
    if abs(rot) > 0.05:
        out = out.rotate(rot, resample=Image.BICUBIC, expand=True)
    return out


def place(dst, sprite, cx, cy, scale=1.0, alpha=1.0, rot=0.0):
    """Composite sprite centred on (cx, cy)."""
    if sprite is None or alpha <= 0.003 or scale <= 0.01:
        return
    s = transform(sprite, scale, rot)
    comp(dst, s, cx - s.width / 2, cy - s.height / 2, alpha)


def premul_resize(img, size, resample=Image.LANCZOS):
    return img.convert("RGBa").resize(size, resample).convert("RGBA")


def blur_alpha(img, r):
    return img.filter(ImageFilter.GaussianBlur(r))


def shadow_of(sprite, blur, color=(0, 0, 0), opacity=0.5, spread=0):
    a = sprite.getchannel("A")
    if spread:
        a = a.filter(ImageFilter.MaxFilter(spread * 2 + 1))
    pad = int(blur * 3) + spread
    big = Image.new("L", (sprite.width + 2 * pad, sprite.height + 2 * pad), 0)
    big.paste(a, (pad, pad))
    big = big.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(v * opacity))
    out = Image.new("RGBA", big.size, color + (0,))
    out.putalpha(big)
    return out, pad


def with_shadow(sprite, blur, offset=(0, 0), color=(0, 0, 0), opacity=0.5, spread=0):
    """Return a new sprite = shadow under sprite, plus the (dx, dy) shift of the
    original inside it, so callers can keep positioning by the original."""
    sh, pad = shadow_of(sprite, blur, color, opacity, spread)
    ox, oy = int(offset[0]), int(offset[1])
    w = sh.width + abs(ox)
    h = sh.height + abs(oy)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sx, sy = max(0, ox), max(0, oy)
    out.alpha_composite(sh, (sx, sy))
    px = pad + max(0, -ox)
    py = pad + max(0, -oy)
    out.alpha_composite(sprite, (px, py))
    return out


def gradient_img(w, h, stops, direction="v"):
    """stops: list of (pos 0..1, rgb). direction v / h / d (diagonal)."""
    if direction == "v":
        t = np.linspace(0, 1, h)[:, None] * np.ones((1, w))
    elif direction == "h":
        t = np.ones((h, 1)) * np.linspace(0, 1, w)[None, :]
    else:
        yy, xx = np.mgrid[0:h, 0:w]
        t = (xx / max(1, w - 1) + yy / max(1, h - 1)) / 2
    out = np.zeros((h, w, 3), np.float32)
    pos = [s[0] for s in stops]
    for c in range(3):
        out[..., c] = np.interp(t, pos, [s[1][c] for s in stops])
    return Image.fromarray(out.clip(0, 255).astype(np.uint8), "RGB")


def fill_mask(mask, rgb_img):
    """RGB image + L mask -> RGBA."""
    out = rgb_img.convert("RGBA")
    out.putalpha(mask)
    return out


# ------------------------------------------------------------------- text

_AR = re.compile(r"[؀-ۿݐ-ݿﭐ-﷿ﹰ-﻿]")
_TASHKEEL = re.compile(r"[ؐ-ًؚ-ٰٟۖ-ۭـ]")
PUNCT = "،؛؟!.,:;«»\"'()[]{}﴿﴾…-–—"


def is_arabic(s):
    return bool(_AR.search(s))


def normalize_word(w):
    w = _TASHKEEL.sub("", w)
    return w.strip(PUNCT + " ").replace("أ", "ا").replace("إ", "ا").replace("آ", "ا")


def _visual(text):
    """Without raqm: reshape + bidi so PIL's basic layout draws Arabic right."""
    if HAS_RAQM or not is_arabic(text):
        return text
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display
        return get_display(arabic_reshaper.reshape(text))
    except Exception:
        return text


def text_width(text, role, size):
    f = font(role_for(role, text), size)
    return f.getlength(_visual(text))


class TextSprite:
    __slots__ = ("img", "bx", "by", "w", "h")

    def __init__(self, img, bx, by):
        self.img, self.bx, self.by = img, bx, by   # (bx, by) = baseline origin
        self.w, self.h = img.size


def render_text(text, role, size, fill, stroke=0, stroke_fill=None,
                shadow=None, glow=None):
    """Render one line. shadow=(blur, dx, dy, rgb, opacity); glow=(blur, rgb, opacity, spread).
    Returns TextSprite whose (bx, by) is the left end of the baseline."""
    r = role_for(role, text)
    f = font(r, size)
    vt = _visual(text)
    l, t, rr, b = f.getbbox(vt, anchor="ls", stroke_width=stroke)
    extra = 0
    if shadow:
        extra = max(extra, int(shadow[0] * 3 + max(abs(shadow[1]), abs(shadow[2]))))
    if glow:
        extra = max(extra, int(glow[0] * 3 + glow[3]))
    pad = int(size * 0.12) + extra + 2
    w, h = rr - l + 2 * pad, b - t + 2 * pad
    ox, oy = pad - l, pad - t
    layer = Image.new("RGBA", (w, h), tuple(fill[:3]) + (0,))
    d = ImageDraw.Draw(layer)
    d.text((ox, oy), vt, font=f, fill=tuple(fill), anchor="ls",
           stroke_width=stroke, stroke_fill=stroke_fill)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    a = layer.getchannel("A")
    if glow:
        gb, grgb, gop, gsp = glow
        ga = a.filter(ImageFilter.MaxFilter(gsp * 2 + 1)) if gsp else a
        ga = ga.filter(ImageFilter.GaussianBlur(gb)).point(lambda v: min(255, int(v * gop)))
        g = Image.new("RGBA", (w, h), tuple(grgb) + (0,))
        g.putalpha(ga)
        out.alpha_composite(g)
    if shadow:
        sb, sdx, sdy, srgb, sop = shadow
        sa = Image.new("L", (w, h), 0)
        sa.paste(a, (int(sdx), int(sdy)))
        sa = sa.filter(ImageFilter.GaussianBlur(sb)).point(lambda v: min(255, int(v * sop)))
        s = Image.new("RGBA", (w, h), tuple(srgb) + (0,))
        s.putalpha(sa)
        out.alpha_composite(s)
    out.alpha_composite(layer)
    return TextSprite(out, ox, oy)


_TAIL = re.compile(r"^[\u0660-\u0669\u06D6-\u06ED\ufd3e]+$")


def _words(text):
    """Split on spaces, keeping an ayah number / waqf sign / closing bracket on the
    line of the word before it (a mushaf never starts a line with an ayah marker)."""
    out = []
    for wd in text.split():
        if out and _TAIL.match(wd):
            out[-1] += " " + wd
        else:
            out.append(wd)
    return out


def wrap(text, role, size, max_w):
    words = _words(text)
    lines, cur = [], []
    for wd in words:
        trial = " ".join(cur + [wd])
        if cur and text_width(trial, role, size) > max_w:
            lines.append(" ".join(cur))
            cur = [wd]
        else:
            cur.append(wd)
    if cur:
        lines.append(" ".join(cur))
    return lines


def balanced_wrap(text, role, size, max_w):
    """Wrap, then rebalance so the last line is not a lonely word."""
    lines = wrap(text, role, size, max_w)
    if len(lines) < 2:
        return lines
    n = len(lines)
    words = _words(text)
    total = text_width(text, role, size)
    target = total / n * 1.04
    for _ in range(3):
        out, cur = [], []
        for wd in words:
            trial = " ".join(cur + [wd])
            if cur and text_width(trial, role, size) > target and len(out) < n - 1:
                out.append(" ".join(cur))
                cur = [wd]
            else:
                cur.append(wd)
        out.append(" ".join(cur))
        if all(text_width(l_, role, size) <= max_w for l_ in out):
            return out
        target *= 1.06
    return lines


class TextBlock:
    """Multi-line text block; keeps per-line bands for ink-wipe reveals.
    gold=True paints the glyphs with a metallic gold gradient."""

    def __init__(self, lines, role, size, fill=(255, 255, 255), line_h=1.55, align="center",
                 shadow=None, glow=None, gold=False, stroke=0, stroke_fill=None):
        if isinstance(lines, str):
            lines = [lines]
        sprites = [render_text(l_, role, size, fill if not gold else (255, 255, 255), stroke, stroke_fill)
                   for l_ in lines]
        self.lines = lines
        lh = size * line_h
        width = max([s.w for s in sprites] + [1])
        top_pad = max([s.by for s in sprites] + [0])
        bottom_pad = max([s.h - s.by for s in sprites] + [0])
        height = int(top_pad + lh * (len(sprites) - 1) + bottom_pad)
        body = Image.new("RGBA", (width, max(1, height)), (0, 0, 0, 0))
        bands = []
        self.role, self.size = role, size
        self.ink = []   # per line: (left x of the ink, advance width), body coordinates
        for i, s in enumerate(sprites):
            base_y = top_pad + lh * i
            x = (width - s.w) / 2 if align == "center" else (width - s.w if align == "right" else 0)
            y = base_y - s.by
            body.alpha_composite(s.img, (int(x), int(y)))
            ink_l = x + s.bx - 2
            ink_r = ink_l + text_width(lines[i], role, size) + 6
            bands.append([int(y), int(y + s.h), int(max(0, ink_l)), int(min(width, ink_r))])
            self.ink.append((x + s.bx, text_width(lines[i], role, size)))
        self._base = [top_pad + lh * i for i in range(len(sprites))]
        self._lh = lh
        if gold:
            body = gold_paint(body)
        pad = 0
        if shadow:
            pad = max(pad, int(shadow[0] * 3 + max(abs(shadow[1]), abs(shadow[2]))))
        if glow:
            pad = max(pad, int(glow[0] * 3 + glow[3]))
        if pad:
            out = Image.new("RGBA", (body.width + 2 * pad, body.height + 2 * pad), (0, 0, 0, 0))
            a = Image.new("L", out.size, 0)
            a.paste(body.getchannel("A"), (pad, pad))
            if glow:
                gb, grgb, gop, gsp = glow
                ga = a.filter(ImageFilter.MaxFilter(gsp * 2 + 1)) if gsp else a
                ga = ga.filter(ImageFilter.GaussianBlur(gb)).point(lambda v: min(255, int(v * gop)))
                g = Image.new("RGBA", out.size, tuple(grgb) + (0,))
                g.putalpha(ga)
                out.alpha_composite(g)
            if shadow:
                sb, sdx, sdy, srgb, sop = shadow
                sa = Image.new("L", out.size, 0)
                sa.paste(a, (int(sdx), int(sdy)))
                sa = sa.filter(ImageFilter.GaussianBlur(sb)).point(lambda v: min(255, int(v * sop)))
                sh = Image.new("RGBA", out.size, tuple(srgb) + (0,))
                sh.putalpha(sa)
                out.alpha_composite(sh)
            out.alpha_composite(body, (pad, pad))
            body = out
            for b in bands:
                b[0] += pad - pad
                b[1] += pad + pad
                b[2] += pad - pad // 2
                b[3] += pad + pad // 2
        self.img = body
        self.pad = pad
        # rows owned by each line (no overlap, so one line's reveal never shows
        # the marks of the line above/below it)
        n = len(self._base)
        self.rows = []
        for i, b in enumerate(self._base):
            top = 0 if i == 0 else int(pad + b - 0.58 * lh)
            bot = self.img.height if i == n - 1 else int(pad + b + 0.42 * lh)
            self.rows.append((top, bot))
        self.boxes = [tuple(b) for b in bands]
        self.w, self.h = self.img.size
        self._alpha = np.asarray(self.img.getchannel("A")).astype(np.float32)

    # ------------------------------------------------ word-by-word (RTL text)
    def unit_spans(self, units_per_line):
        """units_per_line: per line, a list of (text, space_before) in logical
        (reading) order whose concatenation is the line. Returns per line a list
        of (x_left, x_right) spans in image coordinates (RTL: first unit rightmost).
        Spaces are split between neighbours; the outer units reach the image edge."""
        out = []
        sp = text_width(" ", self.role, self.size)
        for (ink_x, adv), units in zip(self.ink, units_per_line):
            right = self.pad + ink_x + adv
            cur = right
            spans = []
            for k, (txt, space_before) in enumerate(units):
                if all(unicodedata.category(ch) == "Mn" for ch in txt) and space_before and k > 0:
                    # a lone mark (waqf sign) rides on the space before it
                    spans[-1][0] = cur
                    spans.append([cur - sp, cur])
                    cur -= sp
                    continue
                if space_before and k > 0:
                    cur -= sp
                    spans[-1][0] = cur + sp / 2      # previous unit ends mid-space
                w = text_width(txt, self.role, self.size)
                spans.append([cur - w, cur + (sp / 2 if space_before and k > 0 else 0)])
                cur -= w
            if spans:
                spans[0][1] = self.w
                spans[-1][0] = 0
            out.append([tuple(s) for s in spans])
        return out

    def reveal_units(self, spans, progress, soft=40, glow=None):
        """Each unit is wiped in right-to-left by its own progress (0..1).
        spans/progress: per line lists (from unit_spans). glow: per line list of
        0..1 highlight amounts (the word being recited), or None."""
        mask = np.zeros_like(self._alpha)
        hl = np.zeros_like(self._alpha) if glow is not None else None
        xs = np.arange(self.w, dtype=np.float32)
        for li, ((y0c, y1c), line_spans) in enumerate(zip(self.rows, spans)):
            for ui, (xl, xr) in enumerate(line_spans):
                p = progress[li][ui]
                if p <= 0:
                    continue
                a, b = int(max(0, math.floor(xl))), int(min(self.w, math.ceil(xr)))
                if b <= a:
                    continue
                if p >= 1:
                    col = np.ones(b - a, np.float32)
                else:
                    edge = xr - p * (xr - xl + soft)
                    col = np.clip((xs[a:b] - edge) / soft, 0, 1)
                mask[y0c:y1c, a:b] = np.maximum(mask[y0c:y1c, a:b], col[None, :])
                if hl is not None and glow[li][ui] > 0:
                    hl[y0c:y1c, a:b] = np.maximum(hl[y0c:y1c, a:b], col[None, :] * glow[li][ui])
        out = self.img.copy()
        out.putalpha(Image.fromarray((self._alpha * mask).astype(np.uint8), "L"))
        return out, hl

    def reveal(self, p, soft=60, rtl=True):
        """Ink-wipe: lines revealed one after another, right-to-left (or LTR)."""
        if p >= 1:
            return self.img
        if p <= 0:
            return None
        widths = [b[3] - b[2] + soft for b in self.boxes]
        total = sum(widths)
        amount = p * total
        mask = np.zeros_like(self._alpha)
        xs = np.arange(self.w, dtype=np.float32)
        for (y0, y1, x0, x1), wd in zip(self.boxes, widths):
            r = min(wd, max(0.0, amount))
            amount -= wd
            if r <= 0:
                continue
            if rtl:
                edge = x1 - r
                col = np.clip((xs - edge) / soft, 0, 1)
            else:
                edge = x0 + r
                col = np.clip((edge - xs) / soft, 0, 1)
            y0c, y1c = max(0, y0), min(self.h, y1)
            mask[y0c:y1c, :] = np.maximum(mask[y0c:y1c, :], col[None, :])
        out = self.img.copy()
        out.putalpha(Image.fromarray((self._alpha * mask).astype(np.uint8), "L"))
        return out


def gold_paint(img):
    """Repaint an RGBA glyph sprite with a metallic gold vertical gradient."""
    from .style import C
    h = img.height
    stops = [(0.0, C["gold_pale"]), (0.38, C["gold_light"]), (0.62, C["gold"]), (1.0, C["gold_dark"])]
    g = gradient_img(img.width, h, stops, "v").convert("RGBA")
    g.putalpha(img.getchannel("A"))
    return g


# ------------------------------------------------------------------ digits
_AI = "٠١٢٣٤٥٦٧٨٩"


def to_ai(s):
    return "".join(_AI[int(c)] if c.isdigit() and c in "0123456789" else c for c in str(s))


def from_ai(s):
    return "".join(str(_AI.index(c)) if c in _AI else c for c in str(s))


def uses_ai(s):
    return any(c in _AI for c in str(s))
