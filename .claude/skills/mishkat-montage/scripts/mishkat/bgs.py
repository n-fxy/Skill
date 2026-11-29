"""Backgrounds: zar-afshan manuscript paper, lapis lattice, night sky.
All are deterministic (seeded) and cached to disk as PNG."""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .style import C
from .orn import girih_tile, tile_overlay, rosette, frame_lines, star_pts, SS


def _smooth(h, w, cell, rng):
    gh, gw = max(2, h // cell + 2), max(2, w // cell + 2)
    small = (rng.random((gh, gw)) * 255).astype(np.uint8)
    return np.asarray(Image.fromarray(small).resize((w, h), Image.BICUBIC)).astype(np.float32) / 255.0


def _radial(w, h, cx, cy, sx, sy):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    return np.sqrt(((xx - cx) / sx) ** 2 + ((yy - cy) / sy) ** 2)


def paper_texture(w, h, seed=7, u=1.0, flecks=True, vignette=True):
    """Ivory manuscript paper with laid lines, fibres, foxing and gold flecks."""
    rng = np.random.default_rng(seed)
    d = _radial(w, h, w / 2, h * 0.45, w * 0.78, h * 0.72)
    t = np.clip(d ** 1.8 * 0.85, 0, 1)[..., None]
    base = np.array(C["paper"], np.float32) * (1 - t) + np.array(C["paper_edge"], np.float32) * t
    warm = np.array([1.0, 0.93, 0.78], np.float32)
    n1 = _smooth(h, w, int(170 * u), rng) - 0.5
    n2 = _smooth(h, w, int(26 * u), rng) - 0.5
    base += (n1 * 16)[..., None] * warm + (n2 * 6)[..., None] * warm
    base += rng.normal(0, 2.2, (h, w, 1)).astype(np.float32)
    # laid lines + chain lines
    yy = np.arange(h)
    laid = (yy % max(3, int(6 * u)) == 0).astype(np.float32)[:, None, None] * 2.2
    base -= laid
    xx = np.arange(w)
    period = int(118 * u)
    chain = np.exp(-((xx % period) - period / 2) ** 2 / (2 * (1.4 * u) ** 2)).astype(np.float32)
    chain_mod = 0.6 + 0.8 * _smooth(h, w, int(90 * u), rng)
    base -= (chain[None, :] * chain_mod * 4.5)[..., None] * warm
    img = Image.fromarray(base.clip(0, 255).astype(np.uint8), "RGB").convert("RGBA")

    # fibres
    fib = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fib)
    for _ in range(int(900 * (w * h) / (1080 * 1920))):
        x, y = rng.random() * w, rng.random() * h
        L = (6 + rng.random() * 34) * u
        a = rng.random() * math.pi
        bend = (rng.random() - 0.5) * 0.8
        pts = [(x, y)]
        for k in range(1, 4):
            aa = a + bend * k / 3
            pts.append((pts[-1][0] + L / 3 * math.cos(aa), pts[-1][1] + L / 3 * math.sin(aa)))
        dark = rng.random() < 0.7
        col = (120, 92, 58, int(20 + rng.random() * 30)) if dark else (255, 250, 235, int(40 + rng.random() * 40))
        fd.line(pts, fill=col, width=1)
    fib = fib.filter(ImageFilter.GaussianBlur(0.5))
    img.alpha_composite(fib)

    # foxing
    fox = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    xd = ImageDraw.Draw(fox)
    for _ in range(14):
        x, y = rng.random() * w, rng.random() * h
        r = (14 + rng.random() * 50) * u
        xd.ellipse([x - r, y - r * 0.8, x + r, y + r * 0.8], fill=(140, 98, 50, int(10 + rng.random() * 16)))
    img.alpha_composite(fox.filter(ImageFilter.GaussianBlur(14 * u)))

    # zar-afshan gold flecks
    if flecks:
        fl = Image.new("RGBA", (w * 2, h * 2), (0, 0, 0, 0))
        dd = ImageDraw.Draw(fl)
        dens = _smooth(h, w, int(260 * u), rng)
        n = int(620 * (w * h) / (1080 * 1920))
        golds = [(214, 176, 88), (232, 200, 116), (190, 148, 62), (240, 214, 140), (176, 132, 52)]
        placed = 0
        tries = 0
        while placed < n and tries < n * 6:
            tries += 1
            x, y = rng.random() * w, rng.random() * h
            if rng.random() > 0.25 + dens[int(y), int(x)] * 0.9:
                continue
            placed += 1
            big = rng.random() < 0.06
            r = ((2.2 + rng.random() * 3.2) if big else (0.6 + rng.random() * 1.9)) * u * 2
            k = rng.integers(3, 7)
            pts = []
            for i in range(k):
                a = 2 * math.pi * i / k + rng.random() * 0.9
                rr = r * (0.5 + rng.random() * 0.7)
                pts.append((x * 2 + rr * math.cos(a), y * 2 + rr * math.sin(a)))
            col = golds[rng.integers(0, len(golds))]
            dd.polygon(pts, fill=col + (int(170 + rng.random() * 70),))
            if big:
                dd.ellipse([x * 2 - r * 0.25, y * 2 - r * 0.35, x * 2 + r * 0.15, y * 2], fill=(255, 244, 205, 220))
        fl = fl.resize((w, h), Image.LANCZOS)
        img.alpha_composite(fl)

    out = np.asarray(img.convert("RGB")).astype(np.float32)
    if vignette:
        v = np.clip((d - 0.42) / 0.75, 0, 1) ** 2 * 0.42
        tone = np.array([112, 80, 46], np.float32)
        out = out * (1 - v[..., None]) + tone * v[..., None]
    return Image.fromarray(out.clip(0, 255).astype(np.uint8), "RGB")


def jadwal(w, h, u=1.0):
    """Manuscript frame rules: gold band (ink-outlined), lapis rule, red rule, corner rosettes."""
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    m = 34 * u
    gw = max(3, int(7 * u))
    d.rectangle([m, m, w - m, h - m], outline=C["gold"] + (255,), width=gw)
    d.rectangle([m - 1, m - 1, w - m + 1, h - m + 1], outline=C["ink"] + (170,), width=1)
    d.rectangle([m + gw, m + gw, w - m - gw, h - m - gw], outline=C["ink"] + (170,), width=1)
    # tiny dots on the gold band (illumination)
    step = 18 * u
    for x in np.arange(m + step, w - m, step):
        for y in (m + gw / 2, h - m - gw / 2):
            d.ellipse([x - 1.3 * u, y - 1.3 * u, x + 1.3 * u, y + 1.3 * u], fill=C["gold_pale"] + (230,))
    for y in np.arange(m + step, h - m, step):
        for x in (m + gw / 2, w - m - gw / 2):
            d.ellipse([x - 1.3 * u, y - 1.3 * u, x + 1.3 * u, y + 1.3 * u], fill=C["gold_pale"] + (230,))
    m2 = m + gw + 8 * u
    d.rectangle([m2, m2, w - m2, h - m2], outline=C["lapis"] + (235,), width=max(2, int(2.6 * u)))
    m3 = m2 + 6 * u
    d.rectangle([m3, m3, w - m3, h - m3], outline=C["rubric"] + (210,), width=max(1, int(1.3 * u)))
    ro = rosette(17 * u)
    for (x, y) in [(m, m), (w - m, m), (m, h - m), (w - m, h - m)]:
        img.alpha_composite(ro, (int(x - ro.width / 2), int(y - ro.height / 2)))
    # mid-side ornaments
    st = Image.new("RGBA", (int(36 * u * SS), int(36 * u * SS)), (0, 0, 0, 0))
    ImageDraw.Draw(st).polygon(star_pts(18 * u * SS, 18 * u * SS, 16 * u * SS, 6 * u * SS, 4), fill=C["gold"] + (255,))
    st = st.resize((int(36 * u), int(36 * u)), Image.LANCZOS)
    for (x, y) in [(w / 2, m), (w / 2, h - m)]:
        img.alpha_composite(st, (int(x - st.width / 2), int(y - st.height / 2)))
    return img


def paper_bg(w, h, u=1.0, seed=7):
    img = paper_texture(w, h, seed, u).convert("RGBA")
    img.alpha_composite(jadwal(w, h, u))
    return img.convert("RGB")


def lapis_bg(w, h, u=1.0, seed=11):
    rng = np.random.default_rng(seed)
    d = _radial(w, h, w / 2, h * 0.36, w * 0.85, h * 0.62)
    t = np.clip(d, 0, 1.3)[..., None] / 1.3
    inner = np.array([36, 62, 116], np.float32)
    outer = np.array([6, 13, 32], np.float32)
    base = inner * (1 - t) + outer * t
    base += ((_smooth(h, w, int(200 * u), rng) - 0.5) * 12)[..., None]
    base += rng.normal(0, 1.8, (h, w, 1)).astype(np.float32)
    img = Image.fromarray(base.clip(0, 255).astype(np.uint8), "RGB").convert("RGBA")
    tile = girih_tile(int(128 * u), 1.5 * u, C["gold"])
    lat = tile_overlay(w, h, tile, 1.0, offset=(w / 2 - 64 * u, h * 0.36 - 64 * u))
    a = np.asarray(lat.getchannel("A")).astype(np.float32)
    fade = 0.05 + 0.09 * np.clip(d, 0, 1)
    lat.putalpha(Image.fromarray((a * fade).astype(np.uint8)))
    img.alpha_composite(lat)
    img.alpha_composite(frame_lines(w, h, u, 30, "dark"))
    return img.convert("RGB")


def night_bg(w, h, u=1.0, seed=5):
    rng = np.random.default_rng(seed)
    yy = np.linspace(0, 1, h)[:, None, None]
    top = np.array([4, 12, 22], np.float32)
    bot = np.array([14, 38, 50], np.float32)
    base = top * (1 - yy) + bot * yy + np.zeros((1, w, 1), np.float32)
    d = _radial(w, h, w / 2, h * 0.36, w * 0.55, h * 0.32)
    warm = np.clip(1 - d, 0, 1) ** 2
    base += warm[..., None] * np.array([46, 34, 12], np.float32)
    base += rng.normal(0, 1.6, (h, w, 1)).astype(np.float32)
    img = Image.fromarray(base.clip(0, 255).astype(np.uint8), "RGB").convert("RGBA")
    st = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(st)
    for _ in range(int(190 * w / 1080)):
        x, y = rng.random() * w, (rng.random() ** 1.6) * h * 0.95
        r = (0.5 + rng.random() * 1.4) * u
        a = int(60 + rng.random() * 170)
        sd.ellipse([x - r, y - r, x + r, y + r], fill=(255, 246, 220, a))
    for _ in range(10):
        x, y = rng.random() * w, rng.random() * h * 0.6
        r = (5 + rng.random() * 6) * u
        sd.polygon(star_pts(x, y, r, r * 0.18, 4), fill=(255, 240, 200, 150))
    img.alpha_composite(st.filter(ImageFilter.GaussianBlur(0.4)))
    tile = girih_tile(int(150 * u), 1.4 * u, C["gold"])
    lat = tile_overlay(w, h, tile, 0.045)
    img.alpha_composite(lat)
    img.alpha_composite(frame_lines(w, h, u, 30, "dark"))
    return img.convert("RGB")


BG_FUNCS = {"paper": paper_bg, "lapis": lapis_bg, "night": night_bg}


def get_bg(kind, w, h, u, cache_dir=None):
    path = os.path.join(cache_dir, f"bg_{kind}_{w}x{h}.png") if cache_dir else None
    if path and os.path.exists(path):
        return Image.open(path).convert("RGB")
    img = BG_FUNCS[kind](w, h, u)
    if path:
        os.makedirs(cache_dir, exist_ok=True)
        tmp = path + f".{os.getpid()}.tmp.png"
        img.save(tmp)
        os.replace(tmp, path)
    return img
