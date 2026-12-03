#!/usr/bin/env python3
"""Cut game items out of pictures with a plain / patterned background (the user's
screenshots, posters, promo art) -> transparent PNGs usable as icons.

  python3 cutout.py in.jpg -o out.png                 # keep the big objects as one image
  python3 cutout.py towers.jpg -o tower.png --split   # one PNG per object: tower_1.png, tower_2.png
  python3 cutout.py in.jpg -o out.png --erase 0,0,0.3,0.3   # force a region (fractions) to background
  options: --tol 22 (colour tolerance), --keep 0.08 (min area vs. the biggest object),
           --no-grabcut, --add-to-pack NAME (also store in assets/cr as NAME)
  busy / blurred backgrounds (thumbnails, promo shots):
           --rect x0,y0,x1,y1   GrabCut from a box around the item (fractions), no colour model
           --outline 3          add a dark outline (art cut off a black background loses its own)

The background is learned from the image border (k-means colours), flood-filled from
the edges, refined with GrabCut, small bits (logos, watermarks) and thin frames dropped.
"""
import argparse
import json
import os

import numpy as np
from PIL import Image, ImageFilter

try:
    import cv2
except ImportError:  # pragma: no cover
    raise SystemExit("needs opencv: pip install opencv-python-headless")

HERE = os.path.dirname(os.path.abspath(__file__))
PACK = os.path.normpath(os.path.join(HERE, "..", "assets", "cr"))


def border_colours(lab, k=4):
    h, w = lab.shape[:2]
    b = max(2, min(h, w) // 60)
    px = np.concatenate([lab[:b].reshape(-1, 3), lab[-b:].reshape(-1, 3),
                         lab[:, :b].reshape(-1, 3), lab[:, -b:].reshape(-1, 3)]).astype(np.float32)
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5)
    _, labels, centers = cv2.kmeans(px, k, None, crit, 3, cv2.KMEANS_PP_CENTERS)
    counts = np.bincount(labels.ravel(), minlength=k)
    return centers[counts > len(px) * 0.03]


def cut(img, tol=22.0, keep=0.08, grabcut=True, erase=()):
    rgb = np.asarray(img.convert("RGB"))
    h, w = rgb.shape[:2]
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    cols = border_colours(lab)
    d = np.min(np.stack([np.linalg.norm(lab - c, axis=2) for c in cols]), axis=0)
    cand = (d < tol).astype(np.uint8)
    for (x0, y0, x1, y1) in erase:
        cand[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)] = 1
    n, lbl = cv2.connectedComponents(cand, connectivity=4)
    edge = set(np.unique(np.concatenate([lbl[0], lbl[-1], lbl[:, 0], lbl[:, -1]]))) - {0}
    for (x0, y0, x1, y1) in erase:
        edge |= set(np.unique(lbl[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)])) - {0}
    bg = np.isin(lbl, list(edge)) & (cand == 1)
    fg = (~bg).astype(np.uint8)
    k = max(3, min(h, w) // 200) | 1
    fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, np.ones((k, k), np.uint8))
    if grabcut and fg.sum() > 100:
        gc = np.where(fg == 1, cv2.GC_PR_FGD, cv2.GC_PR_BGD).astype(np.uint8)
        far = cv2.dilate(fg, np.ones((k * 5, k * 5), np.uint8)) == 0
        gc[far] = cv2.GC_BGD
        core = cv2.erode(fg, np.ones((k * 5, k * 5), np.uint8)) == 1
        gc[core] = cv2.GC_FGD
        bgm, fgm = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
        try:
            cv2.grabCut(rgb[..., ::-1].copy(), gc, None, bgm, fgm, 4, cv2.GC_INIT_WITH_MASK)
            fg = np.isin(gc, (cv2.GC_FGD, cv2.GC_PR_FGD)).astype(np.uint8)
        except cv2.error:
            pass
    # objects: drop small bits and thin frames, fill holes
    n, lbl, stats, _ = cv2.connectedComponentsWithStats(fg, connectivity=8)
    areas = stats[1:, cv2.CC_STAT_AREA]
    if not len(areas):
        raise SystemExit("nothing found - lower --tol")
    big = areas.max()
    objs = []
    for i in range(1, n):
        a = stats[i, cv2.CC_STAT_AREA]
        bw, bh = stats[i, cv2.CC_STAT_WIDTH], stats[i, cv2.CC_STAT_HEIGHT]
        if a >= keep * big and a / float(bw * bh) > 0.18:
            m = (lbl == i).astype(np.uint8)
            cnts, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
            filled = np.zeros_like(m)
            cv2.drawContours(filled, cnts, -1, 1, -1)
            objs.append((stats[i, cv2.CC_STAT_LEFT], filled))
    objs.sort(key=lambda o: o[0])
    return rgb, [m for _, m in objs]


def cut_rect(img, rect, iters=6):
    rgb = np.asarray(img.convert("RGB"))
    h, w = rgb.shape[:2]
    x0, y0, x1, y1 = rect
    r = (int(x0 * w), int(y0 * h), int((x1 - x0) * w), int((y1 - y0) * h))
    gc = np.zeros((h, w), np.uint8)
    bgm, fgm = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    cv2.grabCut(rgb[..., ::-1].copy(), gc, r, bgm, fgm, iters, cv2.GC_INIT_WITH_RECT)
    fg = np.isin(gc, (cv2.GC_FGD, cv2.GC_PR_FGD)).astype(np.uint8)
    n, lbl, st, _ = cv2.connectedComponentsWithStats(fg, connectivity=8)
    if n > 1:
        big = st[1:, cv2.CC_STAT_AREA].max()
        fg = np.isin(lbl, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] >= 0.05 * big]).astype(np.uint8)
    cnts, _ = cv2.findContours(fg, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    filled = np.zeros_like(fg)
    cv2.drawContours(filled, cnts, -1, 1, -1)
    return rgb, [filled]


def add_outline(im, px):
    a = im.getchannel("A")
    grown = a.filter(ImageFilter.MaxFilter(px * 2 + 1))
    out = Image.new("RGBA", im.size, (14, 12, 22, 0))
    out.putalpha(grown)
    out.alpha_composite(im)
    return out


def to_rgba(rgb, mask):
    a = Image.fromarray(mask * 255).filter(ImageFilter.GaussianBlur(0.8))
    im = Image.fromarray(rgb).convert("RGBA")
    im.putalpha(a)
    bb = a.point(lambda v: 255 if v > 8 else 0).getbbox()
    return im.crop(bb) if bb else im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("image")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--tol", type=float, default=22.0)
    ap.add_argument("--keep", type=float, default=0.08)
    ap.add_argument("--split", action="store_true")
    ap.add_argument("--no-grabcut", action="store_true")
    ap.add_argument("--erase", action="append", default=[], help="x0,y0,x1,y1 as fractions")
    ap.add_argument("--add-to-pack", help="also save into assets/cr under this name")
    ap.add_argument("--rect", help="x0,y0,x1,y1 fractions: GrabCut from this box instead of the colour model")
    ap.add_argument("--outline", type=int, default=0, help="add a dark outline of N px")
    ap.add_argument("--kind", default="item")
    a = ap.parse_args()
    erase = [tuple(float(v) for v in e.split(",")) for e in a.erase]
    if a.rect:
        rgb, masks = cut_rect(Image.open(a.image), [float(v) for v in a.rect.split(",")])
    else:
        rgb, masks = cut(Image.open(a.image), a.tol, a.keep, not a.no_grabcut, erase)
    outs = []
    if a.split and len(masks) > 1:
        base, ext = os.path.splitext(a.out)
        for i, m in enumerate(masks, 1):
            outs.append((f"{base}_{i}{ext or '.png'}", to_rgba(rgb, m), i))
    else:
        m = np.clip(sum(masks), 0, 1).astype(np.uint8)
        outs.append((a.out, to_rgba(rgb, m), 0))
    for path, im, i in outs:
        if a.outline:
            pad = a.outline + 2
            big = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
            big.alpha_composite(im, (pad, pad))
            im = add_outline(big, a.outline)
        im.save(path)
        print(f"{path}  {im.width}x{im.height}")
        if a.add_to_pack:
            name = a.add_to_pack + (f"_{i}" if i else "")
            s = 512 / max(im.width, im.height)
            pim = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS) if s < 1 else im
            pim.save(os.path.join(PACK, name + ".png"), optimize=True)
            mp = os.path.join(PACK, "manifest.json")
            man = json.load(open(mp, encoding="utf-8")) if os.path.exists(mp) else {}
            man[name] = {"file": name + ".png", "kind": a.kind, "w": pim.width, "h": pim.height,
                         "src": "user:" + os.path.basename(a.image)}
            json.dump(dict(sorted(man.items())), open(mp, "w", encoding="utf-8"), indent=1)
            print(f"  -> pack: {name}")


if __name__ == "__main__":
    main()
