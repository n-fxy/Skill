"""Game-title lettering: gradient fill, thick dark outline, 3D extrude, gloss, soft shadow.

sprite(text, size, pal) -> (RGBA image, ink box)  -- cached
TitleLines: multi-line, word-by-word "pop" captions (RTL aware).
"""
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

from .style import C, PAL, draw_kwargs, font_for, is_rtl, shape
from .util import clamp01, ease_back

_SPR = {}


def _grad(h, stops):
    ys = np.linspace(0, 1, max(1, h))
    pos = np.linspace(0, 1, len(stops))
    cols = np.array(stops, float)
    return np.stack([np.interp(ys, pos, cols[:, c]) for c in range(3)], 1)


def sprite(text, size, pal="gold", stroke=None, extrude=None, outline=None, shadow=True, gloss=True):
    key = (text, int(size), pal, stroke, extrude, outline, shadow, gloss)
    if key in _SPR:
        return _SPR[key]
    fnt = font_for(text, size)
    outline = outline or C["ink"]
    stroke = stroke if stroke is not None else max(3, int(size * 0.095))
    extrude = extrude if extrude is not None else max(2, int(size * 0.065))
    kw = draw_kwargs(text)
    s = shape(text)
    bb = fnt.getbbox(s, stroke_width=stroke, **kw)
    pad = stroke + extrude + int(size * 0.25)
    w = bb[2] - bb[0] + 2 * pad
    h = bb[3] - bb[1] + 2 * pad
    org = (pad - bb[0], pad - bb[1])
    m_fill = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m_fill).text(org, s, font=fnt, fill=255, **kw)
    m_str = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m_str).text(org, s, font=fnt, fill=255, stroke_width=stroke, stroke_fill=255, **kw)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if shadow:
        sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        sm = ImageChops.offset(m_str, 0, extrude + max(2, size // 20)).filter(
            ImageFilter.GaussianBlur(max(2, size / 16)))
        sh.putalpha(sm.point(lambda v: int(v * 0.6)))
        out = Image.alpha_composite(out, sh)
    dark = tuple(int(c * 0.5) for c in outline) + (255,)
    for dy in range(extrude, 0, -1):
        ex = Image.new("RGBA", (w, h), dark)
        ex.putalpha(ImageChops.offset(m_str, 0, dy))
        out = Image.alpha_composite(out, ex)
    ol = Image.new("RGBA", (w, h), tuple(outline) + (255,))
    ol.putalpha(m_str)
    out = Image.alpha_composite(out, ol)
    fa = np.array(m_fill)
    rows = np.nonzero(fa.max(1))[0]
    y0, y1 = (int(rows[0]), int(rows[-1])) if len(rows) else (0, h - 1)
    stops = PAL.get(pal, PAL["gold"]) if isinstance(pal, str) else pal
    g = _grad(y1 - y0 + 1, stops)
    arr = np.zeros((h, w, 3), np.uint8)
    arr[:y0] = g[0]
    arr[y0:y1 + 1] = g[:, None, :]
    arr[y1 + 1:] = g[-1]
    fill = Image.fromarray(arr, "RGB").convert("RGBA")
    fill.putalpha(m_fill)
    out = Image.alpha_composite(out, fill)
    if gloss and size >= 40:
        er = np.array(m_fill.filter(ImageFilter.MinFilter(5 if size > 70 else 3)), np.float32) / 255
        yy = np.arange(h, dtype=np.float32)[:, None]
        cy, hw = y0 + (y1 - y0) * 0.24, (y1 - y0) * 0.15 + 1
        band = np.clip(1 - np.abs(yy - cy) / hw, 0, 1)
        gl = Image.new("RGBA", (w, h), (255, 255, 255, 0))
        gl.putalpha(Image.fromarray((er * band * 0.33 * 255).astype(np.uint8)))
        out = Image.alpha_composite(out, gl)
    cols = np.nonzero(fa.max(0))[0]
    x0, x1 = (int(cols[0]), int(cols[-1])) if len(cols) else (0, w - 1)
    res = (out, (x0, y0, x1, y1))
    _SPR[key] = res
    return res


def plain(text, size, color=(255, 255, 255), stroke=0, stroke_col=None):
    """Simple flat text sprite (pill subtitles, small labels)."""
    key = ("plain", text, int(size), color, stroke, stroke_col)
    if key in _SPR:
        return _SPR[key]
    fnt = font_for(text, size)
    kw = draw_kwargs(text)
    s = shape(text)
    bb = fnt.getbbox(s, stroke_width=stroke, **kw)
    pad = stroke + 4
    w, h = bb[2] - bb[0] + 2 * pad, bb[3] - bb[1] + 2 * pad
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((pad - bb[0], pad - bb[1]), s, font=fnt, fill=color + (255,),
                            stroke_width=stroke, stroke_fill=(stroke_col or C["ink"]) + (255,), **kw)
    _SPR[key] = im
    return im


def fit_size(text, size, max_w, pal="gold", min_size=40):
    while size > min_size:
        spr, (x0, _, x1, _) = sprite(text, size, pal)
        if x1 - x0 <= max_w:
            return size
        size = int(size * 0.92)
    return size


# ------------------------------------------------------------------ titles

class TitleLines:
    """Big centred caption lines whose words pop in one by one.

    lines: [{"words": [{"t": str, "at": float}], "pal": "gold", "size": 128}]
    Word order inside a line is reading order; RTL lines are laid right-to-left.
    """

    def __init__(self, lines, W, u, max_w=None, line_gap=1.30):
        self.W = W
        self.u = u
        self.max_w = max_w or W - 110 * u
        self.lines = []
        for ln in lines:
            size = int(ln.get("size", 128) * u)
            pal = ln.get("pal", "gold")
            words = [w for w in ln["words"] if w["t"].strip()]
            while True:
                sps = [sprite(w["t"], size, pal) for w in words]
                gap = int(size * 0.28)
                inks = [b[2] - b[0] for _, b in sps]
                total = sum(inks) + gap * (len(sps) - 1)
                if total <= self.max_w or size <= 44 * u:
                    break
                size = int(size * 0.93)
            rtl = any(is_rtl(w["t"]) for w in words)
            self.lines.append(dict(words=words, sps=sps, inks=inks, gap=gap, total=total, size=size,
                                   rtl=rtl, h=size * line_gap))
        self.height = sum(l["h"] for l in self.lines)

    def draw(self, img, t, cy, alpha=1.0, pop=0.24):
        """t = timeline time; words with at > t are hidden."""
        y = cy - self.height / 2
        for l in self.lines:
            lcy = y + l["h"] / 2
            y += l["h"]
            if l["rtl"]:
                cursor = self.W / 2 + l["total"] / 2
            else:
                cursor = self.W / 2 - l["total"] / 2
            for w, (spr, box), ink in zip(l["words"], l["sps"], l["inks"]):
                if l["rtl"]:
                    x0 = cursor - ink
                    cursor = x0 - l["gap"]
                else:
                    x0 = cursor
                    cursor = x0 + ink + l["gap"]
                dt = t - w["at"]
                if dt < 0:
                    continue
                p = ease_back(clamp01(dt / pop), 1.9)
                sc = 0.35 + 0.65 * p
                a = clamp01(dt / 0.07) * alpha
                # anchor: centre of the ink box
                icx = (box[0] + box[2]) / 2
                icy = (box[1] + box[3]) / 2
                cx = x0 + ink / 2
                ccy = lcy + (1 - p) * 30 * self.u
                _place_anchor(img, spr, cx, ccy, icx, icy, sc, a)


def _place_anchor(img, spr, cx, cy, ax, ay, sc, a):
    from .util import comp
    if sc <= 0.02 or a <= 0.01:
        return
    if abs(sc - 1) > 0.01:
        s = spr.resize((max(1, int(spr.width * sc)), max(1, int(spr.height * sc))), Image.BILINEAR)
    else:
        s, sc = spr, 1.0
    comp(img, s, cx - ax * sc, cy - ay * sc, a)


def place_text(img, spr_box, cx, cy, scale=1.0, alpha=1.0):
    spr, box = spr_box
    _place_anchor(img, spr, cx, cy, (box[0] + box[2]) / 2, (box[1] + box[3]) / 2, scale, alpha)
