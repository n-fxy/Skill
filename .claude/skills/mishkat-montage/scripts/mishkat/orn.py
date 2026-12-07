"""Islamic ornaments drawn procedurally (supersampled for clean edges):
girih star lattice, shamsa sunburst medallion, mihrab arch, cartouche,
illuminated panel, manuscript leaf, divider, seal, mishkat lamp, glow."""
import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .style import C
from .util import gradient_img, fill_mask, premul_resize, lerp_col

SS = 3  # supersampling factor


def _ss(w, h, mode="RGBA", color=(0, 0, 0, 0)):
    return Image.new(mode, (int(w * SS), int(h * SS)), color)


def _down(img, w, h):
    if img.mode == "L":
        return img.resize((int(w), int(h)), Image.LANCZOS)
    return premul_resize(img, (int(w), int(h)))


def star_pts(cx, cy, r_out, r_in, n, rot=0.0):
    pts = []
    for i in range(2 * n):
        r = r_out if i % 2 == 0 else r_in
        a = rot + math.pi * i / n - math.pi / 2
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def ngon(cx, cy, r, n, rot=0.0):
    return [(cx + r * math.cos(rot + 2 * math.pi * i / n), cy + r * math.sin(rot + 2 * math.pi * i / n))
            for i in range(n)]


def gold_fill(w, h, light_angle=-2.3, radial=False):
    """Metallic gold texture (RGB) of size w x h."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    if radial:
        cx, cy = w / 2, h / 2
        ang = np.arctan2(yy - cy, xx - cx)
        r = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / (max(w, h) / 2)
        t = 0.55 + 0.30 * np.cos(ang - light_angle) - 0.25 * r
    else:
        t = 0.75 - 0.5 * (yy / max(1, h)) + 0.12 * np.sin(xx / max(1, w) * 3.1)
    t = np.clip(t, 0, 1)
    stops = [(0.0, C["gold_dark"]), (0.45, C["gold"]), (0.8, C["gold_light"]), (1.0, C["gold_pale"])]
    out = np.zeros((h, w, 3), np.float32)
    for c in range(3):
        out[..., c] = np.interp(t, [s[0] for s in stops], [s[1][c] for s in stops])
    return Image.fromarray(out.astype(np.uint8), "RGB")


# ------------------------------------------------------------ girih lattice

def octagram(draw, cx, cy, r, width, fill, rot=0.0):
    v = [(cx + r * math.cos(rot + i * math.pi / 4), cy + r * math.sin(rot + i * math.pi / 4)) for i in range(8)]
    for i in range(8):
        draw.line([v[i], v[(i + 3) % 8]], fill=fill, width=width)


@lru_cache(maxsize=8)
def girih_tile(cell, lw, color=C["gold"]):
    """Seamless tile of an 8-fold star lattice (khatam + interlace)."""
    c = int(cell)
    img = _ss(c, c, color=tuple(color) + (0,))
    d = ImageDraw.Draw(img)
    s = SS
    width = max(1, int(lw * s))
    fill = tuple(color) + (255,)
    for (x, y) in [(0, 0), (c, 0), (0, c), (c, c), (c / 2, c / 2)]:
        octagram(d, x * s, y * s, c * 0.5 * s, width, fill, rot=math.pi / 8)
        d.ellipse([x * s - 2.2 * lw * s, y * s - 2.2 * lw * s, x * s + 2.2 * lw * s, y * s + 2.2 * lw * s],
                  outline=fill, width=width)
    for (x, y) in [(c / 2, 0), (0, c / 2), (c, c / 2), (c / 2, c)]:
        pts = star_pts(x * s, y * s, c * 0.11 * s, c * 0.05 * s, 4, rot=math.pi / 4)
        d.polygon(pts, outline=fill, width=width)
    return _down(img, c, c)


def tile_overlay(w, h, tile, opacity=0.1, offset=(0, 0)):
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    tw, th = tile.size
    ox, oy = int(offset[0]) % tw - tw, int(offset[1]) % th - th
    for y in range(oy, h, th):
        for x in range(ox, w, tw):
            out.paste(tile, (x, y))
    if opacity < 1:
        out.putalpha(out.getchannel("A").point(lambda v: int(v * opacity)))
    return out


# ------------------------------------------------------------------ rosette

def rosette(r, petals=8, fill=C["gold"], center=C["lapis"], outline=C["gold_dark"]):
    size = int(r * 2 + 4)
    img = _ss(size, size)
    d = ImageDraw.Draw(img)
    cx = cy = size * SS / 2
    R = r * SS
    for i in range(petals):
        a = 2 * math.pi * i / petals
        px, py = cx + R * 0.55 * math.cos(a), cy + R * 0.55 * math.sin(a)
        pr = R * 0.42
        d.ellipse([px - pr, py - pr, px + pr, py + pr], fill=tuple(fill) + (255,),
                  outline=tuple(outline) + (255,), width=max(1, int(SS * 0.8)))
    cr = R * 0.36
    d.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], fill=tuple(center) + (255,),
              outline=tuple(C["gold_pale"]) + (255,), width=max(1, int(SS)))
    return _down(img, size, size)


# ------------------------------------------------------------------- shamsa

def shamsa(R, n=32, ray_a=None, ray_b=None, disc=C["lapis"], u=1.0):
    """Sunburst medallion. Returns (rays_img, disc_img), both (2R+pad)^2."""
    pad = int(8 * u)
    size = int(2 * R + 2 * pad)
    S = size * SS
    cx = cy = S / 2
    rd = R * 0.64 * SS
    # rays mask (long/short alternating)
    m_long = Image.new("L", (S, S), 0)
    m_short = Image.new("L", (S, S), 0)
    dl, ds = ImageDraw.Draw(m_long), ImageDraw.Draw(m_short)
    half = math.pi / n * 1.02
    for i in range(n):
        a = 2 * math.pi * i / n - math.pi / 2
        long_ = i % 2 == 0
        rt = (R if long_ else R * 0.86) * SS
        pts = [(cx + rd * 0.97 * math.cos(a - half), cy + rd * 0.97 * math.sin(a - half)),
               (cx + rt * math.cos(a), cy + rt * math.sin(a)),
               (cx + rd * 0.97 * math.cos(a + half), cy + rd * 0.97 * math.sin(a + half))]
        (dl if long_ else ds).polygon(pts, fill=255)
    gold = gold_fill(S, S, radial=True)
    rays = fill_mask(m_long, gold)
    tq = gradient_img(S, S, [(0, ray_b or C["turq_light"]), (1, ray_b or C["turq"])], "d")
    rays.alpha_composite(fill_mask(m_short, tq))
    # outlines
    edge = Image.new("L", (S, S), 0)
    both = Image.fromarray(np.maximum(np.asarray(m_long), np.asarray(m_short)))
    edge = both.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(3))
    rays.alpha_composite(fill_mask(edge.point(lambda v: min(255, v * 2)),
                                   Image.new("RGB", (S, S), C["gold_dark"])))
    d = ImageDraw.Draw(rays)
    for i in range(0, n, 2):
        a = 2 * math.pi * i / n - math.pi / 2
        rr = (R + 0.5) * SS
        pr = 3.2 * u * SS
        x, y = cx + rr * math.cos(a), cy + rr * math.sin(a)
        d.ellipse([x - pr, y - pr, x + pr, y + pr], fill=C["gold_pale"] + (255,))
    rays_img = _down(rays, size, size)

    # disc
    dm = Image.new("L", (S, S), 0)
    ImageDraw.Draw(dm).ellipse([cx - rd, cy - rd, cx + rd, cy + rd], fill=255)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    rr = np.sqrt((xx - cx) ** 2 + (yy - cy * 0.92) ** 2) / rd
    base = np.array(disc, np.float32)
    lite = np.array(C["lapis_light"], np.float32) if disc == C["lapis"] else base * 1.35
    t = np.clip(1 - rr, 0, 1)[..., None]
    arr = (base * (1 - t) + lite * t).clip(0, 255).astype(np.uint8)
    disc_img = fill_mask(dm, Image.fromarray(arr, "RGB"))
    # faint lattice inside disc
    tile = girih_tile(int(60 * u * SS), 1.0 * SS * u, C["gold"])
    lat = tile_overlay(S, S, tile, 0.12)
    lat_a = np.asarray(lat.getchannel("A")).astype(np.float32) * (np.asarray(dm) / 255.0)
    lat.putalpha(Image.fromarray(lat_a.astype(np.uint8)))
    disc_img.alpha_composite(lat)
    d = ImageDraw.Draw(disc_img)
    ring = 0.075 * R * SS
    g = gold_fill(S, S, radial=True)
    rm = Image.new("L", (S, S), 0)
    dr = ImageDraw.Draw(rm)
    dr.ellipse([cx - rd, cy - rd, cx + rd, cy + rd], fill=255)
    dr.ellipse([cx - rd + ring, cy - rd + ring, cx + rd - ring, cy + rd - ring], fill=0)
    disc_img.alpha_composite(fill_mask(rm, g))
    lw = max(1, int(1.2 * u * SS))
    d.ellipse([cx - rd, cy - rd, cx + rd, cy + rd], outline=C["gold_dark"] + (255,), width=lw)
    ri = rd - ring
    d.ellipse([cx - ri, cy - ri, cx + ri, cy + ri], outline=C["gold_dark"] + (255,), width=lw)
    ri2 = ri - 7 * u * SS
    d.ellipse([cx - ri2, cy - ri2, cx + ri2, cy + ri2], outline=C["gold_light"] + (200,), width=lw)
    # pearls on the ring
    for i in range(36):
        a = 2 * math.pi * i / 36
        rm_ = rd - ring / 2
        x, y = cx + rm_ * math.cos(a), cy + rm_ * math.sin(a)
        pr = ring * 0.22
        d.ellipse([x - pr, y - pr, x + pr, y + pr], fill=C["gold_pale"] + (255,))
    disc_img = _down(disc_img, size, size)
    return rays_img, disc_img


# --------------------------------------------------------------- mihrab arch

def arch_pts(x0, y0, x1, y1, d=0.22, steps=60):
    """Pointed (two-centred) arch inside the box; apex at y0."""
    w = x1 - x0
    mid = (x0 + x1) / 2
    dd = d * w
    R = w / 2 + dd
    hA = math.sqrt(R * R - dd * dd)
    ys = y0 + hA
    th_end = math.acos(-dd / R)
    pts = [(x0, y1), (x0, ys)]
    for i in range(1, steps + 1):  # left arc: centre (mid+dd, ys), angle pi -> th_end
        th = math.pi + (th_end - math.pi) * i / steps
        pts.append((mid + dd + R * math.cos(th), ys - R * math.sin(th)))
    for i in range(0, steps + 1):  # right arc: centre (mid-dd, ys)
        th = (math.pi - th_end) + (0 - (math.pi - th_end)) * i / steps
        pts.append((mid - dd + R * math.cos(th), ys - R * math.sin(th)))
    pts += [(x1, ys), (x1, y1)]
    return pts


def arch_mask(w, h, inset=0.0, d=0.22, ss=SS):
    m = Image.new("L", (int(w * ss), int(h * ss)), 0)
    pts = arch_pts(inset * ss, inset * 1.5 * ss, (w - inset) * ss, (h - inset) * ss, d)
    ImageDraw.Draw(m).polygon(pts, fill=255)
    return m


def arch_frame(w, h, band=16, u=1.0, fill=None, lattice=True, d=0.22):
    """Gold mihrab frame. Returns (frame_rgba, inner_mask_L) at final size.
    fill: None (transparent window) or an RGB colour for a solid card."""
    S = SS
    W, H = int(w * S), int(h * S)
    outer = arch_mask(w, h, 0, d)
    inner = arch_mask(w, h, band, d)
    inner2 = arch_mask(w, h, band + 5 * u, d)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if fill is not None:
        base = gradient_img(W, H, [(0, lerp_col(fill, C["lapis_light"], 0.45)), (0.55, fill), (1, lerp_col(fill, (0, 0, 0), 0.35))], "v")
        img.alpha_composite(fill_mask(inner, base))
        if lattice:
            tile = girih_tile(int(70 * u * S), 1.1 * u * S, C["gold"])
            lat = tile_overlay(W, H, tile, 0.13)
            a = (np.asarray(lat.getchannel("A")).astype(np.float32) * np.asarray(inner) / 255).astype(np.uint8)
            lat.putalpha(Image.fromarray(a))
            img.alpha_composite(lat)
    band_m = Image.fromarray((np.asarray(outer).astype(np.int16) - np.asarray(inner)).clip(0, 255).astype(np.uint8))
    img.alpha_composite(fill_mask(band_m, gold_fill(W, H)))
    edges = [outer, inner]
    for m in edges:
        e = m.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(3))
        img.alpha_composite(fill_mask(e, Image.new("RGB", (W, H), C["gold_dark"])))
    e2 = inner2.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(3))
    img.alpha_composite(fill_mask(e2.point(lambda v: int(v * 0.8)), Image.new("RGB", (W, H), C["gold_light"])))
    # pearls along the band centre line
    mid_pts = arch_pts(band / 2 * S, band / 2 * 1.5 * S, (w - band / 2) * S, (h - band / 2) * S, d, steps=200)
    dd = ImageDraw.Draw(img)
    acc, last = 0.0, mid_pts[0]
    step = 26 * u * S
    pr = band * 0.18 * S
    for p in mid_pts[1:-1]:
        acc += math.dist(p, last)
        last = p
        if acc >= step:
            acc = 0
            dd.ellipse([p[0] - pr, p[1] - pr, p[0] + pr, p[1] + pr], fill=C["gold_pale"] + (255,),
                       outline=C["gold_dark"] + (255,), width=max(1, int(0.6 * S)))
    out = _down(img, w, h)
    return out, _down(inner, w, h)


# ----------------------------------------------------------------- cartouche

def cartouche(w, h, fill=C["lapis"], border=None, u=1.0, tip=0.42):
    """Elongated hexagon cartouche (sura-header style) with gold border."""
    pad = int(h * 0.22)
    W, H = int(w + 2 * pad), int(h + 2 * pad)
    img = _ss(W, H)
    d = ImageDraw.Draw(img)
    S = SS

    def hexa(x0, y0, x1, y1):
        hh = y1 - y0
        t = hh * tip
        return [(x0, (y0 + y1) / 2), (x0 + t, y0), (x1 - t, y0), (x1, (y0 + y1) / 2), (x1 - t, y1), (x0 + t, y1)]

    x0, y0, x1, y1 = pad * S, pad * S, (pad + w) * S, (pad + h) * S
    b = 5 * u * S
    gm = Image.new("L", (W * S, H * S), 0)
    ImageDraw.Draw(gm).polygon(hexa(x0, y0, x1, y1), fill=255)
    img.alpha_composite(fill_mask(gm, gold_fill(W * S, H * S)))
    fm = Image.new("L", (W * S, H * S), 0)
    ImageDraw.Draw(fm).polygon(hexa(x0 + b, y0 + b, x1 - b, y1 - b), fill=255)
    base = gradient_img(W * S, H * S, [(0, lerp_col(fill, (255, 255, 255), 0.10)), (1, lerp_col(fill, (0, 0, 0), 0.18))], "v")
    img.alpha_composite(fill_mask(fm, base))
    lw = max(1, int(1.1 * u * S))
    d.polygon(hexa(x0, y0, x1, y1), outline=C["gold_dark"] + (255,), width=lw)
    d.polygon(hexa(x0 + b + 4 * u * S, y0 + b + 4 * u * S, x1 - b - 4 * u * S, y1 - b - 4 * u * S),
              outline=C["gold_light"] + (170,), width=lw)
    for x in (x0 - 7 * u * S, x1 + 7 * u * S):
        r = 5 * u * S
        cy = (y0 + y1) / 2
        d.polygon(star_pts(x, cy, r * 1.5, r * 0.6, 4), fill=C["gold"] + (255,))
    return _down(img, W, H)


# ------------------------------------------------------- illuminated panel

def panel(w, h, fill=C["lapis"], u=1.0, band=10, corner=True):
    """Rectangular illuminated panel (verse / sura-header style)."""
    S = SS
    W, H = int(w * S), int(h * S)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    b = band * u * S
    full = Image.new("L", (W, H), 0)
    ImageDraw.Draw(full).rounded_rectangle([0, 0, W - 1, H - 1], radius=int(6 * u * S), fill=255)
    img.alpha_composite(fill_mask(full, gold_fill(W, H)))
    inner = Image.new("L", (W, H), 0)
    ImageDraw.Draw(inner).rectangle([b, b, W - b, H - b], fill=255)
    base = gradient_img(W, H, [(0, lerp_col(fill, C["lapis_light"], 0.35)), (0.6, fill), (1, lerp_col(fill, (0, 0, 0), 0.3))], "v")
    img.alpha_composite(fill_mask(inner, base))
    tile = girih_tile(int(64 * u * S), 1.0 * u * S, C["gold"])
    lat = tile_overlay(W, H, tile, 0.10)
    a = (np.asarray(lat.getchannel("A")).astype(np.float32) * np.asarray(inner) / 255).astype(np.uint8)
    lat.putalpha(Image.fromarray(a))
    img.alpha_composite(lat)
    d = ImageDraw.Draw(img)
    lw = max(1, int(1.2 * u * S))
    d.rounded_rectangle([0, 0, W - 1, H - 1], radius=int(6 * u * S), outline=C["gold_dark"] + (255,), width=lw)
    d.rectangle([b, b, W - b, H - b], outline=C["gold_dark"] + (255,), width=lw)
    g = b + 7 * u * S
    d.rectangle([g, g, W - g, H - g], outline=C["gold_light"] + (150,), width=lw)
    # dotted band
    step = 22 * u * S
    pr = b * 0.17
    for x in np.arange(b, W - b, step):
        for y in (b / 2, H - b / 2):
            d.ellipse([x - pr, y - pr, x + pr, y + pr], fill=C["gold_pale"] + (255,))
    for y in np.arange(b, H - b, step):
        for x in (b / 2, W - b / 2):
            d.ellipse([x - pr, y - pr, x + pr, y + pr], fill=C["gold_pale"] + (255,))
    out = _down(img, w, h)
    if corner:
        ro = rosette(14 * u)
        for (x, y) in [(0, 0), (w, 0), (0, h), (w, h)]:
            out.alpha_composite(ro, (int(x - ro.width / 2 + (band * u / 2 if x == 0 else -band * u / 2)),
                                     int(y - ro.height / 2 + (band * u / 2 if y == 0 else -band * u / 2))))
    return out


# ---------------------------------------------------------- manuscript leaf

def leaf(w, h, paper_img, u=1.0):
    """A manuscript page card: zar-afshan paper + jadwal rules (gold/lapis/red)."""
    card = paper_img.resize((int(w), int(h)), Image.BICUBIC).convert("RGBA")
    d = ImageDraw.Draw(card)
    m = 18 * u
    gw = max(2, int(5 * u))
    d.rectangle([m, m, w - m, h - m], outline=C["gold"] + (255,), width=gw)
    d.rectangle([m - 1, m - 1, w - m + 1, h - m + 1], outline=C["ink"] + (200,), width=1)
    d.rectangle([m + gw, m + gw, w - m - gw, h - m - gw], outline=C["ink"] + (200,), width=1)
    m2 = m + gw + 6 * u
    d.rectangle([m2, m2, w - m2, h - m2], outline=C["lapis"] + (220,), width=max(1, int(2 * u)))
    m3 = m2 + 5 * u
    d.rectangle([m3, m3, w - m3, h - m3], outline=C["rubric"] + (200,), width=1)
    edge = Image.new("L", card.size, 255)
    ImageDraw.Draw(edge).rectangle([0, 0, card.width - 1, card.height - 1], outline=200, width=2)
    return card


# ----------------------------------------------------------------- divider

def divider(w=420, u=1.0, color=C["gold"], center=C["lapis"]):
    """Ornament row ("iqd", a necklace of stars) - no straight line:
    dot · dot · 4-point star · 8-point star · 4-point star · dot · dot"""
    k = max(0.75, min(1.25, w / (420 * u))) * u
    W, H = int(230 * k), int(44 * k)
    img = _ss(W, H)
    d = ImageDraw.Draw(img)
    S = SS
    cx, cy = W * S / 2, H * S / 2
    col = tuple(color) + (255,)
    # centre khatam star with inner star
    d.polygon(star_pts(cx, cy, 17 * k * S, 9.5 * k * S, 8, rot=math.pi / 8), fill=col)
    d.polygon(star_pts(cx, cy, 8 * k * S, 4.6 * k * S, 8, rot=math.pi / 8), fill=tuple(center) + (255,))
    d.ellipse([cx - 2.2 * k * S, cy - 2.2 * k * S, cx + 2.2 * k * S, cy + 2.2 * k * S], fill=col)
    for sgn in (-1, 1):
        x = cx + sgn * 42 * k * S
        d.polygon(star_pts(x, cy, 10 * k * S, 3.6 * k * S, 4), fill=col)
        for off, r in ((66, 4.2), (84, 3.0), (99, 2.0), (111, 1.3)):
            x = cx + sgn * off * k * S
            rr = r * k * S
            d.ellipse([x - rr, cy - rr, x + rr, cy + rr], fill=col)
    return _down(img, W, H)


def divider_reveal(img, p):
    """Ornaments appear from the centre outward (soft edge)."""
    if p >= 1:
        return img
    if p <= 0:
        return None
    w = img.width
    soft = w * 0.12
    xs = np.abs(np.arange(w, dtype=np.float32) - w / 2)
    m = np.clip((p * (w / 2 + soft) - xs) / soft, 0, 1)
    a = np.asarray(img.getchannel("A")).astype(np.float32) * m[None, :]
    out = img.copy()
    out.putalpha(Image.fromarray(a.astype(np.uint8)))
    return out


def khatam_outline(r, u=1.0, color=C["gold"], lw=2.2):
    """Large interlaced 8-point star (two squares + octagon + rings), outline only."""
    size = int(2 * r + 8)
    S = SS
    img = _ss(size, size)
    d = ImageDraw.Draw(img)
    c = size * S / 2
    R = r * S
    w = max(1, int(lw * u * S))
    col = tuple(color) + (255,)
    for rot in (0, math.pi / 4):
        sq = ngon(c, c, R, 4, rot)
        d.polygon(sq, outline=col, width=w)
        sq2 = ngon(c, c, R * 0.9, 4, rot)
        d.polygon(sq2, outline=col, width=max(1, w // 2))
    d.ellipse([c - R * 0.7, c - R * 0.7, c + R * 0.7, c + R * 0.7], outline=col, width=max(1, w // 2))
    oc = ngon(c, c, R * 0.62, 8, math.pi / 8)
    d.polygon(oc, outline=col, width=w)
    for (x, y) in ngon(c, c, R, 8, 0):
        rr = 4 * u * S
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=col)
    return _down(img, size, size)


def star_sprite(r, u=1.0, color=C["gold"], n=8, inner=0.45):
    size = int(2 * r + 4)
    img = _ss(size, size)
    c = size * SS / 2
    ImageDraw.Draw(img).polygon(star_pts(c, c, r * SS, r * inner * SS, n, rot=math.pi / n if n == 8 else 0),
                                fill=tuple(color) + (255,))
    return _down(img, size, size)


def headpiece(w, h, text_img=None, u=1.0):
    """Illuminated manuscript headpiece (sarlawh): lapis band, gold frame, domed crest."""
    S = SS
    crest = h * 0.55
    W, H = int(w), int(h + crest)
    img = _ss(W, H)
    d = ImageDraw.Draw(img)
    y0 = crest * S
    # crest (small pointed dome) above the band centre
    dome = arch_pts(W * S / 2 - h * 0.75 * S, 0, W * S / 2 + h * 0.75 * S, y0 + 6 * u * S, 0.22, steps=30)
    gm = Image.new("L", img.size, 0)
    gd = ImageDraw.Draw(gm)
    gd.polygon(dome, fill=255)
    gd.rectangle([0, y0, W * S - 1, H * S - 1], fill=255)
    img.alpha_composite(fill_mask(gm, gold_fill(W * S, H * S)))
    b = 6 * u * S
    im = Image.new("L", img.size, 0)
    idr = ImageDraw.Draw(im)
    idr.rectangle([b, y0 + b, W * S - b, H * S - b], fill=255)
    dome_in = arch_pts(W * S / 2 - h * 0.75 * S + b, b * 1.6, W * S / 2 + h * 0.75 * S - b, y0 + b + 6 * u * S, 0.22, steps=30)
    idr.polygon(dome_in, fill=255)
    base = gradient_img(W * S, H * S, [(0, C["lapis_light"]), (0.6, C["lapis"]), (1, C["lapis_dark"])], "v")
    img.alpha_composite(fill_mask(im, base))
    lw = max(1, int(1.2 * u * S))
    d.rectangle([b + 4 * u * S, y0 + b + 4 * u * S, W * S - b - 4 * u * S, H * S - b - 4 * u * S],
                outline=C["gold_light"] + (150,), width=lw)
    # small rosette in the dome
    cx, cy = W * S / 2, y0 - crest * 0.18 * S
    d.polygon(star_pts(cx, cy, crest * 0.30 * S, crest * 0.14 * S, 8, rot=math.pi / 8), fill=C["gold"] + (255,))
    # end lobes
    for x in (b * 3, W * S - b * 3):
        d.polygon(star_pts(x, (y0 + H * S) / 2, h * 0.16 * S, h * 0.07 * S, 4), fill=C["gold"] + (255,))
    out = _down(img, W, H)
    if text_img is not None:
        out.alpha_composite(text_img, (int((W - text_img.width) / 2), int(crest + (h - text_img.height) / 2 + 2 * u)))
    return out


# -------------------------------------------------------------------- seal

def seal(r, text, color=C["rubric"], u=1.0, font_fn=None, seed=3):
    size = int(2 * r + 8)
    S = SS
    img = _ss(size, size)
    d = ImageDraw.Draw(img)
    cx = cy = size * S / 2
    R = r * S
    lw = int(5 * u * S)
    col = tuple(color) + (255,)
    d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=col, width=lw)
    R2 = R - 11 * u * S
    d.ellipse([cx - R2, cy - R2, cx + R2, cy + R2], outline=col, width=int(2 * u * S))
    for i in range(16):
        a = 2 * math.pi * i / 16
        x, y = cx + (R - 5.5 * u * S) * math.cos(a), cy + (R - 5.5 * u * S) * math.sin(a)
        pr = 1.6 * u * S
        d.ellipse([x - pr, y - pr, x + pr, y + pr], fill=col)
    img = _down(img, size, size)
    if font_fn is not None and text:
        f = font_fn(r * 0.62 if len(text) < 6 else r * 0.44)
        td = ImageDraw.Draw(img)
        td.text((size / 2, size / 2), text, font=f, fill=col, anchor="mm")
    # stamp grunge: erode alpha randomly
    rng = np.random.default_rng(seed)
    a = np.asarray(img.getchannel("A")).astype(np.float32)
    noise = rng.random((size // 3 + 1, size // 3 + 1))
    noise = np.asarray(Image.fromarray((noise * 255).astype(np.uint8)).resize((size, size), Image.BICUBIC)) / 255.0
    a = a * np.clip(0.55 + noise * 0.9, 0, 1)
    img.putalpha(Image.fromarray(a.astype(np.uint8)))
    return img


# -------------------------------------------------------------- mishkat lamp

def lamp(h, u=1.0, chain=0):
    """Hanging mosque lamp (mishkat). Sprite anchor = top centre (chain top)."""
    w = int(h * 0.62)
    total_h = int(h + chain)
    S = SS
    img = _ss(w, total_h)
    d = ImageDraw.Draw(img)
    cx = w * S / 2
    top = chain * S
    col = C["gold"] + (255,)
    dark = C["gold_dark"] + (255,)
    # chains
    for dx in (-0.22, 0, 0.22):
        d.line([(cx, 0), (cx + dx * w * S, top + h * 0.18 * S)], fill=dark, width=max(1, int(1.4 * u * S)))
    y = top
    # crown
    d.polygon([(cx - w * 0.16 * S, y + h * 0.18 * S), (cx + w * 0.16 * S, y + h * 0.18 * S),
               (cx + w * 0.10 * S, y + h * 0.10 * S), (cx - w * 0.10 * S, y + h * 0.10 * S)], fill=col)
    # neck (flared)
    neck = [(cx - w * 0.14 * S, y + h * 0.18 * S), (cx + w * 0.14 * S, y + h * 0.18 * S),
            (cx + w * 0.30 * S, y + h * 0.40 * S), (cx - w * 0.30 * S, y + h * 0.40 * S)]
    d.polygon(neck, fill=C["gold_light"] + (235,), outline=dark)
    # body (glass bowl)
    bx0, by0, bx1, by1 = cx - w * 0.46 * S, y + h * 0.36 * S, cx + w * 0.46 * S, y + h * 0.86 * S
    d.ellipse([bx0, by0, bx1, by1], fill=(250, 214, 120, 255), outline=dark, width=max(1, int(1.6 * u * S)))
    # band with medallions
    d.rectangle([bx0 + w * 0.06 * S, y + h * 0.55 * S, bx1 - w * 0.06 * S, y + h * 0.63 * S], fill=C["lapis"] + (255,))
    for k in (-1, 0, 1):
        mx, my = cx + k * w * 0.24 * S, y + h * 0.59 * S
        rr = h * 0.03 * S
        d.ellipse([mx - rr, my - rr, mx + rr, my + rr], fill=C["gold_pale"] + (255,))
    # foot
    d.polygon([(cx - w * 0.12 * S, y + h * 0.85 * S), (cx + w * 0.12 * S, y + h * 0.85 * S),
               (cx + w * 0.18 * S, y + h * 0.97 * S), (cx - w * 0.18 * S, y + h * 0.97 * S)], fill=col)
    out = _down(img, w, total_h)
    return out


@lru_cache(maxsize=16)
def glow(r, color=(255, 214, 140), strength=1.0):
    size = int(2 * r)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    d = np.sqrt((xx - r) ** 2 + (yy - r) ** 2) / r
    a = np.clip(1 - d, 0, 1) ** 2.2 * 255 * strength
    img = Image.new("RGBA", (size, size), tuple(color) + (0,))
    img.putalpha(Image.fromarray(a.clip(0, 255).astype(np.uint8)))
    return img


def frame_lines(w, h, u=1.0, inset=30, theme="dark"):
    """Thin double gold frame + corner stars for dark backgrounds."""
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    m = inset * u
    a1 = 150 if theme == "dark" else 255
    d.rectangle([m, m, w - m, h - m], outline=C["gold"] + (a1,), width=max(1, int(2 * u)))
    m2 = m + 7 * u
    d.rectangle([m2, m2, w - m2, h - m2], outline=C["gold"] + (int(a1 * 0.6),), width=1)
    st = Image.new("RGBA", (int(40 * u * SS), int(40 * u * SS)), (0, 0, 0, 0))
    ImageDraw.Draw(st).polygon(star_pts(20 * u * SS, 20 * u * SS, 15 * u * SS, 7 * u * SS, 8), fill=C["gold"] + (a1,))
    st = _down(st, 40 * u, 40 * u)
    for (x, y) in [(m, m), (w - m, m), (m, h - m), (w - m, h - m)]:
        img.alpha_composite(st, (int(x - st.width / 2), int(y - st.height / 2)))
    return img


# ------------------------------------------------------------------- lawha

@lru_cache(maxsize=4)
def lawha(w, h, win, u=1.0, crest=62, band=30):
    """Illuminated plaque (lawha) for a reciter: a gold strapwork border (a lapis channel
    threaded with gold stars and pearls), khatam corner blocks, a low domed crest over the
    top edge, a lapis field with a faint girih lattice, and a framed window for footage.
    win: (x0, y0, x1, y1) of the window, relative to the panel's top-left corner.
    Returns (img, win_mask): img is w x (h + crest) - the crest sits above the panel,
    so the panel's top edge is at y = crest; win_mask (L) is the window's size."""
    S = 2
    w, h = int(w), int(h)
    cr = int(crest * u)
    W, H = w * S, (h + cr) * S
    oy = cr * S
    B = band * u * S
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    gold = gold_fill(W, H)
    lw = max(1, int(1.2 * u * S))
    wx0, wy0, wx1, wy1 = [v * S for v in win]
    wy0 += oy
    wy1 += oy
    rad = int(12 * u * S)

    # crest: a low pointed dome rising from the top edge
    cw = 250 * u * S
    arc = arch_pts(W / 2 - cw / 2, 0, W / 2 + cw / 2, cw, 0.10, steps=50)[1:-1]   # springline -> apex -> springline
    ys = max(p[1] for p in arc)
    k = (oy + B * 0.6) / ys                    # squash into a low dome, springing inside the top band
    dome = [(x, y * k) for x, y in arc]
    dm = Image.new("L", (W, H), 0)
    ImageDraw.Draw(dm).polygon(dome, fill=255)
    img.alpha_composite(fill_mask(dm, gold))
    inner_dome = [(W / 2 + (x - W / 2) * 0.86, 7 * u * S + y * 0.86) for x, y in dome]
    di = Image.new("L", (W, H), 0)
    ImageDraw.Draw(di).polygon(inner_dome, fill=255)
    img.alpha_composite(fill_mask(di, gradient_img(W, H, [(0, C["lapis_light"]), (0.2, C["lapis"]), (1, C["lapis_dark"])], "v")))
    d.polygon(dome, outline=C["gold_dark"] + (255,), width=lw)
    d.polygon(inner_dome, outline=C["gold_light"] + (200,), width=lw)
    scy = oy * 0.58
    d.polygon(star_pts(W / 2, scy, 22 * u * S, 11 * u * S, 8, rot=math.pi / 8), fill=C["gold"] + (255,))
    d.polygon(star_pts(W / 2, scy, 10 * u * S, 5.5 * u * S, 8, rot=math.pi / 8), fill=C["lapis"] + (255,))
    rr = 3 * u * S
    d.ellipse([W / 2 - rr, scy - rr, W / 2 + rr, scy + rr], fill=C["gold_pale"] + (255,))
    for sgn in (-1, 1):
        x = W / 2 + sgn * 62 * u * S
        d.polygon(star_pts(x, oy * 0.80, 8 * u * S, 3 * u * S, 4), fill=C["gold"] + (255,))

    # border band (gold) and field
    outer = Image.new("L", (W, H), 0)
    ImageDraw.Draw(outer).rounded_rectangle([0, oy, W - 1, H - 1], radius=int(10 * u * S), fill=255)
    field = Image.new("L", (W, H), 0)
    ImageDraw.Draw(field).rectangle([B, oy + B, W - B, H - B], fill=255)
    hole = Image.new("L", (W, H), 0)
    ImageDraw.Draw(hole).rounded_rectangle([wx0, wy0, wx1, wy1], radius=rad, fill=255)
    band_m = Image.fromarray((np.asarray(outer).astype(np.int16) - np.asarray(field)).clip(0, 255).astype(np.uint8))
    img.alpha_composite(fill_mask(band_m, gold))
    fld = Image.fromarray((np.asarray(field).astype(np.int16) - np.asarray(hole)).clip(0, 255).astype(np.uint8))
    base = gradient_img(W, H, [(0, lerp_col(C["lapis"], C["lapis_light"], 0.35)), (0.55, C["lapis"]),
                               (1, lerp_col(C["lapis"], (0, 0, 0), 0.40))], "v")
    fl = fill_mask(fld.point(lambda v: int(v * 0.94)), base)
    img.alpha_composite(fl)
    lat = tile_overlay(W, H, girih_tile(int(66 * u * S), 1.0 * u * S, C["gold"]), 0.08)
    a = (np.asarray(lat.getchannel("A")).astype(np.float32) * np.asarray(fld) / 255).astype(np.uint8)
    lat.putalpha(Image.fromarray(a))
    img.alpha_composite(lat)
    # lapis channel inside the band, threaded with stars and pearls
    c0, c1 = B * 0.26, B * 0.74
    ch = Image.new("L", (W, H), 0)
    cd = ImageDraw.Draw(ch)
    cd.rectangle([c0, oy + c0, W - c0, H - c0], fill=255)
    cd.rectangle([c1, oy + c1, W - c1, H - c1], fill=0)
    img.alpha_composite(fill_mask(ch, Image.new("RGB", (W, H), lerp_col(C["lapis"], (0, 0, 0), 0.25))))
    d.rectangle([c0, oy + c0, W - c0, H - c0], outline=C["gold_dark"] + (255,), width=lw)
    d.rectangle([c1, oy + c1, W - c1, H - c1], outline=C["gold_dark"] + (255,), width=lw)
    m = B / 2
    step = 34 * u * S
    sr = (c1 - c0) * 0.42

    def bead(x, y, i):
        if i % 2 == 0:
            d.polygon(star_pts(x, y, sr, sr * 0.42, 4), fill=C["gold"] + (255,))
        else:
            q = sr * 0.36
            d.ellipse([x - q, y - q, x + q, y + q], fill=C["gold_pale"] + (255,))
    n = int((W - 4 * B) / step)
    x0 = (W - n * step) / 2
    for i in range(n + 1):
        x = x0 + i * step
        bead(x, oy + m, i)
        bead(x, H - m, i)
    n = int((H - oy - 4 * B) / step)
    y0 = oy + (H - oy - n * step) / 2
    for i in range(n + 1):
        y = y0 + i * step
        bead(m, y, i)
        bead(W - m, y, i)
    d.rounded_rectangle([0, oy, W - 1, H - 1], radius=int(10 * u * S), outline=C["gold_dark"] + (255,), width=lw)
    d.rectangle([B, oy + B, W - B, H - B], outline=C["gold_dark"] + (255,), width=lw)
    g = B + 9 * u * S
    d.rectangle([g, oy + g, W - g, H - g], outline=C["gold_light"] + (130,), width=lw)

    # corner blocks: gold square, lapis diamond, gold khatam
    cs = B * 1.9
    for (x, y) in [(m, oy + m), (W - m, oy + m), (m, H - m), (W - m, H - m)]:
        sq = Image.new("L", (W, H), 0)
        ImageDraw.Draw(sq).rectangle([x - cs / 2, y - cs / 2, x + cs / 2, y + cs / 2], fill=255)
        img.alpha_composite(fill_mask(sq, gold))
        d.rectangle([x - cs / 2, y - cs / 2, x + cs / 2, y + cs / 2], outline=C["gold_dark"] + (255,), width=lw)
        d.polygon(ngon(x, y, cs * 0.46, 4), fill=C["lapis_dark"] + (255,), outline=C["gold_dark"] + (255,))
        d.polygon(star_pts(x, y, cs * 0.34, cs * 0.17, 8, rot=math.pi / 8), fill=C["gold"] + (255,))
        q = cs * 0.07
        d.ellipse([x - q, y - q, x + q, y + q], fill=C["turq"] + (255,))

    # window frame: gold rule and a hairline
    fw = 6 * u * S
    fr = Image.new("L", (W, H), 0)
    fd = ImageDraw.Draw(fr)
    fd.rounded_rectangle([wx0 - fw, wy0 - fw, wx1 + fw, wy1 + fw], radius=rad + int(fw), fill=255)
    fd.rounded_rectangle([wx0, wy0, wx1, wy1], radius=rad, fill=0)
    img.alpha_composite(fill_mask(fr, gold))
    d.rounded_rectangle([wx0 - fw, wy0 - fw, wx1 + fw, wy1 + fw], radius=rad + int(fw), outline=C["gold_dark"] + (255,), width=lw)
    o = fw + 9 * u * S
    d.rounded_rectangle([wx0 - o, wy0 - o, wx1 + o, wy1 + o], radius=rad + int(o), outline=C["gold_light"] + (150,), width=lw)
    out = _down(img, w, h + cr)
    wm = hole.crop((int(wx0), int(wy0), int(wx1), int(wy1))).resize((int(win[2] - win[0]), int(win[3] - win[1])), Image.LANCZOS)
    return out, wm


# ------------------------------------------------------------ ayah brackets

@lru_cache(maxsize=16)
def ayah_bracket(h, u=1.0, side="right"):
    """Ornate ayah bracket, this channel's own design (not a font glyph): a slender gold
    crescent bowed outward, a khatam medallion (gold star, lapis star, turquoise eye) on
    its bow and small four-point buds at both tips, turned toward the verse.
    side "right" = opening bracket (right of the first line), "left" = closing."""
    S = SS
    w = h * 0.42
    pad = 6 * u
    W, H = int(w + 2 * pad), int(h + 2 * pad)
    img = _ss(W, H)
    d = ImageDraw.Draw(img)
    mid = H * S / 2
    half = h * 0.47 * S
    x_tip = (pad + w * 0.16) * S
    x_out = (pad + w * 0.78) * S
    x_in = (pad + w * 0.52) * S

    def bow(x_ext, ts):
        return [(x_tip + (x_ext - x_tip) * (1 - t * t) ** 0.75, mid + t * half) for t in ts]
    n = 60
    ts = [-1 + 2 * i / n for i in range(n + 1)]
    outer = bow(x_out, ts)
    inner = bow(x_in, ts[::-1])
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).polygon(outer + inner, fill=255)
    img.alpha_composite(fill_mask(m, gold_fill(img.width, img.height)))
    lw = max(1, int(0.9 * u * S))
    d.line(outer, fill=C["gold_dark"] + (255,), width=lw)
    d.line(inner, fill=C["gold_dark"] + (255,), width=lw)
    # medallion on the bow
    cx, r = (pad + w * 0.64) * S, w * 0.40 * S
    mm = Image.new("L", img.size, 0)
    ImageDraw.Draw(mm).polygon(star_pts(cx, mid, r, r * 0.72, 8, rot=math.pi / 8), fill=255)
    img.alpha_composite(fill_mask(mm, gold_fill(img.width, img.height, radial=True)))
    d.polygon(star_pts(cx, mid, r, r * 0.72, 8, rot=math.pi / 8), outline=C["gold_dark"] + (255,), width=lw)
    d.polygon(star_pts(cx, mid, r * 0.66, r * 0.48, 8, rot=math.pi / 8), fill=C["lapis"] + (255,))
    d.polygon(star_pts(cx, mid, r * 0.42, r * 0.30, 8), fill=C["gold"] + (255,))
    q = r * 0.15
    d.ellipse([cx - q, mid - q, cx + q, mid + q], fill=C["turq"] + (255,), outline=C["gold_pale"] + (255,), width=lw)
    # buds at the tips, and a pearl on each arm between tip and medallion
    for sgn in (-1, 1):
        y = mid + sgn * half
        br = w * 0.17 * S
        d.polygon(star_pts(x_tip - br * 0.2, y, br, br * 0.38, 4), fill=C["gold_light"] + (255,),
                  outline=C["gold_dark"] + (255,))
        t = 0.62
        px = x_tip + ((x_out + x_in) / 2 - x_tip) * (1 - t * t) ** 0.75
        py = mid + sgn * t * half
        pr = w * 0.075 * S
        d.ellipse([px - pr, py - pr, px + pr, py + pr], fill=C["gold_pale"] + (255,), outline=C["gold_dark"] + (255,), width=lw)
    out = _down(img, W, H)
    if side == "left":
        out = out.transpose(Image.FLIP_LEFT_RIGHT)
    return out


# ------------------------------------------------------------- name banner

@lru_cache(maxsize=4)
def ribbon_banner(w, h, u=1.0):
    """Name banner (lafita) for a reciter: a lapis band with a gold double rule and khatam
    studs at its ends, over folded ribbon tails with notched ends. Text is added by the
    caller. Returns the sprite; the band is centred, the tails reach out past it."""
    S = SS
    tail = h * 0.62
    W, H = int(w + 2 * tail), int(h * 1.32)
    img = _ss(W, H)
    d = ImageDraw.Draw(img)
    gold = gold_fill(W * S, H * S)
    lw = max(1, int(1.1 * u * S))
    bx0, bx1 = tail * S, (tail + w) * S
    by0, by1 = 0, h * S
    # tails: lower and behind the band, notched outer ends, a dark fold where they meet it
    ty0, ty1 = h * 0.32 * S, H * S - 1
    for sgn in (-1, 1):
        if sgn < 0:
            outer, inner = 0, bx0 + tail * 0.55 * S
        else:
            outer, inner = W * S - 1, bx1 - tail * 0.55 * S
        notch = outer - sgn * tail * 0.42 * S
        poly = [(inner, ty0), (outer, ty0), (notch, (ty0 + ty1) / 2), (outer, ty1), (inner, ty1)]
        m = Image.new("L", img.size, 0)
        ImageDraw.Draw(m).polygon(poly, fill=255)
        img.alpha_composite(fill_mask(m, Image.new("RGB", img.size, lerp_col(C["lapis"], (0, 0, 0), 0.35))))
        d.polygon(poly, outline=C["gold_dark"] + (255,), width=lw)
        e = 5 * u * S
        d.line([(inner, ty0 + e), (outer - sgn * e, ty0 + e)], fill=C["gold"] + (200,), width=lw)
        d.line([(inner, ty1 - e), (outer - sgn * e, ty1 - e)], fill=C["gold"] + (200,), width=lw)
        fold = [(bx0 if sgn < 0 else bx1, by1), (inner, ty1), (inner, by1)]
        d.polygon(fold, fill=lerp_col(C["lapis"], (0, 0, 0), 0.6) + (255,))
    # band
    gm = Image.new("L", img.size, 0)
    ImageDraw.Draw(gm).rounded_rectangle([bx0, by0, bx1, by1], radius=int(8 * u * S), fill=255)
    img.alpha_composite(fill_mask(gm, gold))
    b = 6 * u * S
    fm = Image.new("L", img.size, 0)
    ImageDraw.Draw(fm).rounded_rectangle([bx0 + b, by0 + b, bx1 - b, by1 - b], radius=int(5 * u * S), fill=255)
    base = gradient_img(W * S, H * S, [(0, lerp_col(C["lapis"], C["lapis_light"], 0.45)), (0.5, C["lapis"]),
                                       (1, lerp_col(C["lapis"], (0, 0, 0), 0.35))], "v")
    img.alpha_composite(fill_mask(fm, base))
    lat = tile_overlay(W * S, H * S, girih_tile(int(54 * u * S), 1.0 * u * S, C["gold"]), 0.10)
    a = (np.asarray(lat.getchannel("A")).astype(np.float32) * np.asarray(fm) / 255).astype(np.uint8)
    lat.putalpha(Image.fromarray(a))
    img.alpha_composite(lat)
    d.rounded_rectangle([bx0, by0, bx1, by1], radius=int(8 * u * S), outline=C["gold_dark"] + (255,), width=lw)
    g = b + 5 * u * S
    d.rounded_rectangle([bx0 + g, by0 + g, bx1 - g, by1 - g], radius=int(4 * u * S), outline=C["gold_light"] + (170,), width=lw)
    for x in (bx0 + b * 0.5, bx1 - b * 0.5):
        r = h * 0.16 * S
        d.polygon(star_pts(x, (by0 + by1) / 2, r, r * 0.55, 8, rot=math.pi / 8), fill=C["gold"] + (255,),
                  outline=C["gold_dark"] + (255,))
        q = r * 0.3
        d.ellipse([x - q, (by0 + by1) / 2 - q, x + q, (by0 + by1) / 2 + q], fill=C["turq"] + (255,))
    return _down(img, W, H)
