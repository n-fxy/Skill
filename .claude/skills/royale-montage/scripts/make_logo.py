#!/usr/bin/env python3
"""Logo-style title art for a scene: a transparent PNG to use as a hype scene's "icon".

  # event title: big lettering, the last line on a starburst badge (--badge-at corner|side), a ribbon under it
  # (--cr-logo adds the Clash Royale logo above; skip it when the scene's icon already shows one)
  python3 make_logo.py title --lines "ئێڤێنتێکی|نوێ!" --badge --ribbon "Naughty or Nice" --cr-logo --snow -o new_event.png
  # stacked multi-colour title: a line is "text[:palette][@scale]", palettes gold white red green blue purple
  python3 make_logo.py title --lines "Naughty:red|or:gold@0.5|Nice?:green@1" --snow -o non.png
  # calendar pages for dates (first day on the right for Kurdish/Arabic, an arrow to the last)
  python3 make_logo.py calendar --month "دیسەمبەر" --days 14,25 --snow -o dates.png

Use it in plan.json as {"type": "hype", "icon": "new_event.png", "icon_size": 0.9, "icon_y": 0.42,
"lines": []}: the logo carries the scene and the spoken words stay in the subtitles.
The lettering is the engine's own (Noto Kufi Arabic Black / Lilita One, gradient, dark outline,
3D extrude), so a logo matches the rest of the video. --snow puts snow caps on the letter bodies
(dots and marks stay clear) and on the pages, for winter / Christmas videos.
"""
import argparse
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageSequence
from scipy import ndimage as ndi

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from royale.style import C, PAL, is_rtl  # noqa: E402
from royale.text import sprite  # noqa: E402

SK = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
INK = tuple(C["ink"])
RIBBON = {"red": ((236, 58, 62), (150, 18, 36)), "green": ((80, 200, 70), (20, 110, 36)),
          "blue": ((70, 140, 240), (24, 60, 160)), "purple": ((150, 80, 230), (76, 28, 140)),
          "gold": ((255, 200, 50), (190, 104, 0))}
SNOW, ICE = (250, 252, 255, 255), (198, 222, 248, 255)


def trim(im, pad=0, thr=0):
    bb = im.getchannel("A").point(lambda v: 255 if v > thr else 0).getbbox()
    if not bb:
        return im
    x0, y0, x1, y1 = bb
    return im.crop((x0 - pad, y0 - pad, x1 + pad, y1 + pad))


def shift(m, dy=0, dx=0):
    """m moved down by dy / right by dx (negative: up / left), empty where it moved in from outside"""
    out = np.zeros_like(m)
    h, w = m.shape
    ys, yd = (slice(0, h - dy), slice(dy, h)) if dy >= 0 else (slice(-dy, h), slice(0, h + dy))
    xs, xd = (slice(0, w - dx), slice(dx, w)) if dx >= 0 else (slice(-dx, w), slice(0, w + dx))
    out[yd, xd] = m[ys, xs]
    return out


def snow_cap(im, depth, seed=1, drips=0.5, min_part=0.12):
    """white snow on the upward-facing edges of the art's big shapes (letter bodies, pages);
    small parts (dots, hamza, marks) stay clear and are drawn back on top"""
    pad = depth * 2
    big = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    big.alpha_composite(im, (pad, pad))
    im = big
    a = np.asarray(im.getchannel("A")) > 200
    h, w = a.shape
    k = max(1, depth // 3)
    er = ndi.binary_erosion(a, iterations=k)
    lab, n = ndi.label(er)
    body = a
    if n:
        sizes = ndi.sum(er, lab, range(1, n + 1))
        keep = np.nonzero(sizes >= sizes.max() * min_part)[0] + 1
        body = ndi.binary_dilation(np.isin(lab, keep), iterations=k + 1) & a
    small = a & ~ndi.binary_dilation(body, iterations=2)
    edge = body & ~shift(body, 1)
    rnd = np.random.default_rng(seed)
    x = np.arange(w)
    wave = 0.70 + 0.18 * np.sin(x / (depth * 1.9) + rnd.uniform(0, 6)) + 0.12 * np.sin(x / (depth * 0.7) + rnd.uniform(0, 6))
    kk = np.maximum(2, depth * wave)
    for c in rnd.choice(w, size=max(1, int(w / (depth * 10) * drips)), replace=False) if drips else []:
        r = depth * rnd.uniform(0.45, 0.8)
        span = np.arange(max(0, int(c - r)), min(w, int(c + r)))
        kk[span] = np.maximum(kk[span], depth * (1.2 + 0.8 * np.cos((span - c) / r * math.pi / 2)))
    kk = kk.astype(int)
    lift = max(2, depth // 3)
    snow = np.zeros_like(a)
    for y, xx in zip(*np.nonzero(edge)):
        snow[max(0, y - lift):y + kk[xx], xx] = True
    allowed = body.copy()
    for d in range(1, lift + 1):                                    # the cap may bulge a little above the edge
        allowed |= shift(body, -d)
    allowed = ndi.binary_dilation(allowed, structure=np.ones((1, 3), bool), iterations=max(1, depth // 7))
    snow &= allowed
    m = Image.fromarray((snow * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(depth * 0.22))
    mm = np.asarray(m) > 120
    ol = ndi.binary_dilation(mm, iterations=max(2, depth // 6))
    rgba = np.asarray(im).copy()
    rgba[ol] = INK + (255,)
    rgba[mm] = SNOW
    rim = mm & ~shift(mm, -max(2, depth // 3))                      # ice-blue underside of each cap
    rgba[rim] = ICE
    hi = mm & ~shift(mm, max(2, depth // 5)) & ~rim                 # bright top line
    rgba[hi] = (255, 255, 255, 255)
    out = Image.fromarray(rgba, "RGBA")
    if small.any():                                                 # dots and marks back on top of the snow
        orig = np.asarray(im).copy()
        orig[~ndi.binary_dilation(small, iterations=1)] = 0
        out.alpha_composite(Image.fromarray(orig, "RGBA"))
    return trim(out)


def word(text, size, pal, snow=False, seed=1):
    spr, _ = sprite(text, int(size), pal)
    spr = trim(spr, 2)
    if snow:
        spr = snow_cap(spr, max(7, int(size) // 7), seed=seed, drips=0.6)
    return spr


def sparkle(draw, cx, cy, r, col=(255, 246, 190, 255)):
    pts = []
    for i in range(8):
        ang = i * math.pi / 4
        rr = r if i % 2 == 0 else r * 0.22
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    draw.polygon(pts, fill=col)


def grad_fill(w, h, top, bottom, mask):
    g = np.linspace(0, 1, h)[:, None, None]
    arr = np.array(top, float)[None, None] * (1 - g) + np.array(bottom, float)[None, None] * g
    im = Image.fromarray(np.clip(arr.repeat(w, 1), 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    im.putalpha(mask)
    return im


def ribbon(text, width, colour="red", size=78):
    """a game-style ribbon banner: a curved band with folded tails, the text in white lettering"""
    top, dark = RIBBON.get(colour, RIBBON["red"])
    spr, box = sprite(text, size, "white")
    bw = max(width, (box[2] - box[0]) + size * 2.0)
    bh = size * 1.5
    S = 3
    W, H = int((bw + bh * 1.8) * S), int(bh * 2.0 * S)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx, cy = W / 2, H * 0.40
    half, hh, sag = bw * S / 2, bh * S / 2, bh * S * 0.18
    tail = bh * S * 0.85
    o = max(3, size // 12) * S
    for side in (-1, 1):                                            # tails behind the band, a little lower
        yo = hh * 0.55 + sag
        x_in, x_out = cx + side * (half - tail * 0.25), cx + side * (half + tail)
        poly = [(x_in, cy - hh + yo), (x_out, cy - hh + yo), (x_out - side * tail * 0.36, cy + yo),
                (x_out, cy + hh + yo), (x_in, cy + hh + yo)]
        d.polygon(poly, fill=INK + (255,))
        inner = [(x_in, poly[0][1] + o), (x_out - side * o * 1.4, poly[1][1] + o),
                 (x_out - side * (tail * 0.36 + o * 0.6), poly[2][1]), (x_out - side * o * 1.4, poly[3][1] - o),
                 (x_in, poly[4][1] - o)]
        d.polygon(inner, fill=tuple(int(c * 0.8) for c in dark) + (255,))
        fold = [(x_in, cy + hh + yo - o), (cx + side * (half - o), cy + hh + sag - o * 0.5),
                (cx + side * (half - o), cy + hh + yo - o)]
        d.polygon(fold, fill=tuple(int(c * 0.45) for c in dark) + (255,))
    n = 48
    upper = [(cx - half + 2 * half * i / n, cy - hh + sag * math.sin(math.pi * i / n)) for i in range(n + 1)]
    lower = [(cx + half - 2 * half * i / n, cy + hh + sag * math.sin(math.pi * (n - i) / n)) for i in range(n + 1)]
    d.polygon(upper + lower, fill=INK + (255,))
    band = Image.new("L", (W, H), 0)
    ImageDraw.Draw(band).polygon([(x + (o if i == 0 else -o if i == n else 0), y + o) for i, (x, y) in enumerate(upper)] +
                                 [(x + (-o if i == 0 else o if i == n else 0), y - o) for i, (x, y) in enumerate(lower)], fill=255)
    im.alpha_composite(grad_fill(W, H, top, dark, band))
    gm = Image.new("L", (W, H), 0)
    ImageDraw.Draw(gm).line([(x, y + o * 2.4) for x, y in upper[3:-3]], fill=80, width=int(o * 1.6))
    gl = Image.new("RGBA", (W, H), (255, 255, 255, 0))
    gl.putalpha(Image.fromarray(np.minimum(np.asarray(gm), np.asarray(band))))
    im.alpha_composite(gl)
    im = im.resize((W // S, H // S), Image.LANCZOS)
    tx = im.width / 2 - (box[0] + box[2]) / 2
    ty = im.height * 0.40 + sag / S * 0.5 - (box[1] + box[3]) / 2
    im.alpha_composite(spr, (int(tx), int(ty)))
    return trim(im)


def burst(text, size, pal="white", colour="red", angle=-9):
    """a starburst badge (like a shop's NEW! sticker) with the text on it"""
    spr, box = sprite(text, int(size), pal)
    tw, th = box[2] - box[0], box[3] - box[1]
    R = max(tw, th) * 0.5 / 0.62 + size * 0.15
    S = 3
    D = int(R * 2.3 * S)
    im = Image.new("RGBA", (D, D), (0, 0, 0, 0))
    c = D / 2

    def star(r, inner=0.82, n=16):
        return [(c + (r if i % 2 == 0 else r * inner) * S * math.cos(math.pi * i / n - math.pi / 2),
                 c + (r if i % 2 == 0 else r * inner) * S * math.sin(math.pi * i / n - math.pi / 2)) for i in range(2 * n)]
    d = ImageDraw.Draw(im)
    o = max(3, size * 0.07)
    d.polygon(star(R + o * 1.2), fill=INK + (255,))
    rim = Image.new("L", (D, D), 0)
    ImageDraw.Draw(rim).polygon(star(R), fill=255)
    im.alpha_composite(grad_fill(D, D, PAL["gold"][0], PAL["gold"][-1], rim))
    top, dark = RIBBON.get(colour, RIBBON["red"])
    face = Image.new("L", (D, D), 0)
    ImageDraw.Draw(face).polygon(star(R - o * 1.3), fill=255)
    im.alpha_composite(grad_fill(D, D, top, dark, face))
    im = im.resize((D // S, D // S), Image.LANCZOS)
    im.alpha_composite(spr, (int(im.width / 2 - (box[0] + box[2]) / 2), int(im.height / 2 - (box[1] + box[3]) / 2)))
    return trim(im.rotate(angle, Image.BICUBIC, expand=True))


def glow(im, radius, colour=(255, 214, 90), strength=0.5):
    pad = radius * 3
    out = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    a = Image.new("L", out.size, 0)
    a.paste(im.getchannel("A"), (pad, pad))
    g = Image.new("RGBA", out.size, colour + (0,))
    g.putalpha(a.filter(ImageFilter.GaussianBlur(radius)).point(lambda v: int(v * strength)))
    out.alpha_composite(g)
    out.alpha_composite(im, (pad, pad))
    return out


def cr_logo(width):
    im = Image.open(os.path.join(SK, "assets", "cr_anim", "cr_logo_anim.webp"))
    last = trim([f.convert("RGBA") for f in ImageSequence.Iterator(im)][-1], 0, 8)
    return last.resize((width, round(last.height * width / last.width)), Image.LANCZOS)


class Board:
    """free placement of parts, then one image around all of them"""
    def __init__(self):
        self.parts = []

    def put(self, im, cx, top):
        self.parts.append((im, int(cx - im.width / 2), int(top)))
        return top + im.height

    def render(self):
        x0 = min(x for _, x, _ in self.parts)
        y0 = min(y for _, _, y in self.parts)
        x1 = max(x + im.width for im, x, _ in self.parts)
        y1 = max(y + im.height for im, _, y in self.parts)
        out = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
        for im, x, y in self.parts:
            out.alpha_composite(im, (x - x0, y - y0))
        return out


def parse_lines(spec):
    out = []
    for i, part in enumerate(spec.split("|")):
        text, scale, pal = part, None, ""
        if "@" in text:
            text, s = text.rsplit("@", 1)
            scale = float(s)
        if ":" in text and text.rsplit(":", 1)[1] in PAL:
            text, pal = text.rsplit(":", 1)
        out.append((text.strip(), pal or ("gold" if i == 0 else "white"), scale))
    return out


def finish(art, size, sparkles, seed=7):
    art = glow(art, max(10, size // 5))
    d = ImageDraw.Draw(art)
    rnd = np.random.default_rng(seed)
    for _ in range(sparkles):
        side = rnd.choice([-1, 1])
        sparkle(d, art.width / 2 + side * rnd.uniform(0.28, 0.44) * art.width, rnd.uniform(0.18, 0.82) * art.height,
                rnd.uniform(0.05, 0.085) * size)
    return trim(art, 2)


def make_title(a):
    size = a.size
    lines = parse_lines(a.lines)
    badge = lines.pop() if a.badge and len(lines) > 1 else None
    words = [word(t, size * (sc or (1 if i == 0 else a.second)), pal, a.snow, seed=i + 3)
             for i, (t, pal, sc) in enumerate(lines)]
    b = Board()
    y = 0
    if a.cr_logo:
        y = b.put(cr_logo(int(max(w.width for w in words) * 0.5)), 0, 0) - size * 0.16
    main_top = y
    for i, w in enumerate(words):
        y = b.put(w, 0, y - (w.height * 0.16 if i else 0))
    if badge:
        bd = burst(badge[0], size * (0.56 if a.badge_at == "side" else 0.46), badge[1] if badge[1] != "gold" else "white", a.badge_colour,
                   -9 if is_rtl(badge[0]) else 9)
        first = words[0]
        side = -1 if is_rtl(lines[0][0]) else 1                     # the end of the line: left for RTL
        if a.badge_at == "side":                                     # beside the end of the line
            cx, cy = side * (first.width / 2 + bd.width * 0.40), main_top + first.height * 0.50
            y = max(y, cy + bd.height / 2 - size * 0.25)
        else:                                                       # on the top corner at the end of the line
            cx, cy = side * (first.width / 2 + bd.width * 0.05), main_top - bd.height * 0.12
        b.put(bd, cx, cy - bd.height / 2)
    if a.ribbon:
        rb = ribbon(a.ribbon, int(max(w.width for w in words) * 0.82), a.ribbon_colour, int(size * 0.40))
        b.put(rb, 0, y - size * 0.22)
    return finish(b.render(), size, a.sparkles)


def calendar_page(month, day, size, snow, tilt=0, band_col=(222, 48, 56)):
    S = 3
    w, h = int(size * S), int(size * 1.1 * S)
    r, o = int(size * 0.14 * S), int(max(3, size // 26) * S)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=INK + (255,))
    page = Image.new("L", (w, h), 0)
    ImageDraw.Draw(page).rounded_rectangle((o, o, w - 1 - o, h - 1 - o), r - o, fill=255)
    im.alpha_composite(grad_fill(w, h, (255, 255, 255), (214, 220, 232), page))
    bh = int(h * 0.31)
    band = Image.new("L", (w, h), 0)
    bd = ImageDraw.Draw(band)
    bd.rounded_rectangle((o, o, w - 1 - o, bh), r - o, fill=255)
    bd.rectangle((o, bh - r, w - 1 - o, bh), fill=255)
    im.alpha_composite(grad_fill(w, h, (244, 74, 74), band_col, band))
    ImageDraw.Draw(im).line([(o, bh), (w - o, bh)], fill=INK + (255,), width=o)
    im = im.resize((w // S, h // S), Image.LANCZOS)
    bh //= S
    if snow:
        im = snow_cap(im, max(10, size // 13), seed=day, drips=1.0)
    pad_top = (im.height - h // S)                                  # the snow grew the image upwards
    pad_x = (im.width - w // S) // 2
    d = ImageDraw.Draw(im)
    for fx in (0.27, 0.73):                                         # binder rings over the snow
        cx, rr = pad_x + w // S * fx, size * 0.05
        d.rounded_rectangle((cx - rr, pad_top - rr * 1.7, cx + rr, pad_top + rr * 1.3), rr,
                            fill=(84, 90, 110, 255), outline=INK + (255,), width=max(3, size // 55))
    msp, mb = sprite(month, int(size * 0.15), "white", stroke=max(3, size // 45), extrude=2, shadow=False)
    im.alpha_composite(msp, (int(im.width / 2 - (mb[0] + mb[2]) / 2), int(pad_top + bh * 0.60 - (mb[1] + mb[3]) / 2)))
    dsp, db = sprite(str(day), int(size * 0.50), ((86, 74, 120), (52, 40, 82), (34, 24, 58), (24, 16, 42)),
                     stroke=max(3, size // 45), extrude=0, shadow=False, outline=(255, 255, 255))
    body_cy = pad_top + bh + (h // S - bh) * 0.5
    im.alpha_composite(dsp, (int(im.width / 2 - (db[0] + db[2]) / 2), int(body_cy - (db[1] + db[3]) / 2)))
    im = trim(im, 1)
    if tilt:
        im = im.rotate(tilt, Image.BICUBIC, expand=True)
    pad = size // 8                                                 # soft drop shadow
    out = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("RGBA", out.size, (10, 4, 20, 0))
    sa = Image.new("L", out.size, 0)
    sa.paste(im.getchannel("A").point(lambda v: int(v * 0.55)), (pad + size // 40, pad + size // 20))
    sh.putalpha(sa.filter(ImageFilter.GaussianBlur(size // 30)))
    out.alpha_composite(sh)
    out.alpha_composite(im, (pad, pad))
    return trim(out)


def arrow(size, rtl=True):
    S = 3
    w, h = int(size * 0.5) * S, int(size * 0.4) * S
    pts = [(0, h / 2), (w * 0.5, 0), (w * 0.5, h * 0.28), (w, h * 0.28), (w, h * 0.72), (w * 0.5, h * 0.72), (w * 0.5, h)]
    if not rtl:
        pts = [(w - x, y) for x, y in pts]
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).polygon(pts, fill=INK + (255,))
    m = Image.new("L", (w, h), 0)
    cx, cy, sc = w / 2, h / 2, 0.76
    ImageDraw.Draw(m).polygon([(cx + (x - cx) * sc, cy + (y - cy) * sc) for x, y in pts], fill=255)
    im.alpha_composite(grad_fill(w, h, PAL["gold"][0], PAL["gold"][-1], m))
    return im.resize((w // S, h // S), Image.LANCZOS)


def make_calendar(a):
    days = [int(d) for d in a.days.split(",") if d.strip()]
    size = a.size * 3
    rtl = not a.ltr
    tilts = [4, -4] if rtl else [-4, 4]
    pages = [calendar_page(a.month, d, size, a.snow, tilts[i % 2] if len(days) > 1 else 0) for i, d in enumerate(days)]
    seq = list(reversed(pages)) if rtl else pages                   # Kurdish reads right to left: first day on the right
    ar = arrow(size, rtl)
    gap = int(size * 0.05)
    b = Board()
    x = 0
    h = max(p.height for p in pages)
    for i, p in enumerate(seq):
        if i:
            b.put(ar, x + gap + ar.width / 2, h * 0.56 - ar.height / 2)
            x += ar.width + 2 * gap
        b.put(p, x + p.width / 2, (h - p.height) / 2)
        x += p.width
    art = b.render()
    if a.caption:
        c = word(a.caption, size * 0.28, a.caption_pal, a.snow, seed=11)
        b2 = Board()
        b2.put(art, 0, 0)
        b2.put(c, 0, art.height + size * 0.02)
        art = b2.render()
    return finish(art, size // 3, a.sparkles, seed=3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=["title", "calendar"])
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--lines", default="", help='"text[:palette][@scale]|..."')
    ap.add_argument("--size", type=int, default=150, help="letter size of the first line (px)")
    ap.add_argument("--second", type=float, default=0.7, help="default size of the other lines, relative")
    ap.add_argument("--badge", action="store_true", help="put the last line on a starburst badge")
    ap.add_argument("--badge-colour", default="red")
    ap.add_argument("--badge-at", choices=["side", "corner"], default="side")
    ap.add_argument("--ribbon", default="")
    ap.add_argument("--ribbon-colour", default="red")
    ap.add_argument("--cr-logo", action="store_true")
    ap.add_argument("--snow", action="store_true")
    ap.add_argument("--sparkles", type=int, default=6)
    ap.add_argument("--month", default="")
    ap.add_argument("--days", default="")
    ap.add_argument("--ltr", action="store_true", help="calendar pages left to right")
    ap.add_argument("--caption", default="", help="calendar: a line under the pages")
    ap.add_argument("--caption-pal", default="gold")
    a = ap.parse_args()
    art = make_title(a) if a.kind == "title" else make_calendar(a)
    art.save(a.out, optimize=True)
    print(a.out, art.size)


if __name__ == "__main__":
    main()
