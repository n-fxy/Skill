#!/usr/bin/env python3
"""Clean portrait of the speaker from the clip, for the `name` card (`"image"`).

  python3 portrait.py INPUT.mp4 -o work/portrait.jpg [--box x0,y0,x1,y1] [--times 7,22,31]

* finds the real picture area (skips black letterbox bars), so no black band shows;
* samples a frame every second (or --times) and keeps the sharpest crop of the face box
  (writes all candidates to <out>_cands.jpg, best first, so you can pick one with --times);
* crops a square inside the picture, upscales with Lanczos, light unsharp mask + contrast.
Without --box the square is centred horizontally on the picture, at its top.
Pick a frame where the speaker faces the camera with a calm expression.
"""
import argparse
import os
import subprocess
from io import BytesIO

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter


def grab(src, t):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", src, "-frames:v", "1", "-f", "image2pipe",
                        "-vcodec", "png", "-"], capture_output=True)
    return Image.open(BytesIO(r.stdout)).convert("RGB") if r.stdout else None


def picture_bounds(im, thr=18):
    a = np.asarray(im).astype(float)
    rows = np.where(a.mean(axis=(1, 2)) > thr)[0]
    cols = np.where(a.mean(axis=(0, 2)) > thr)[0]
    return int(cols.min()), int(rows.min()), int(cols.max()), int(rows.max())


def sharpness(im):
    g = np.asarray(im.convert("L")).astype(float)
    return float(np.abs(g[1:-1, 1:-1] * 4 - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:]).var())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--box", help="square crop x0,y0,x1,y1 in source pixels (inside the picture)")
    ap.add_argument("--times", help="comma-separated candidate times (s); default every 1 s")
    ap.add_argument("--size", type=int, default=560)
    a = ap.parse_args()

    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                a.video], capture_output=True, text=True).stdout.strip() or 0)
    first = grab(a.video, min(1.0, dur / 2))
    x0, y0, x1, y1 = picture_bounds(first)
    pad = 6
    if a.box:
        box = tuple(int(v) for v in a.box.split(","))
    else:
        side = min(x1 - x0, y1 - y0) - 2 * pad
        cx = (x0 + x1) // 2
        box = (cx - side // 2, y0 + pad, cx + side // 2, y0 + pad + side)
    box = (max(box[0], x0 + pad), max(box[1], y0 + pad), min(box[2], x1 - pad), min(box[3], y1 - pad))
    times = [float(t) for t in a.times.split(",")] if a.times else list(np.arange(1, max(2, dur - 0.5), 1.0))
    cands = []
    for t in times:
        im = grab(a.video, t)
        if im is not None:
            c = im.crop(box)
            cands.append((sharpness(c), t, c))
    cands.sort(key=lambda x: -x[0])
    best = cands[0][2]
    p = best.resize((a.size, a.size), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=1.6, percent=70, threshold=2))
    ImageEnhance.Contrast(p).enhance(1.05).save(a.out, quality=96)
    thumbs = [c for _, _, c in cands[:8]]
    sheet = Image.new("RGB", (4 * 225, 2 * 225), "black")
    for i, c in enumerate(thumbs):
        sheet.paste(c.resize((220, 220)), ((i % 4) * 225, (i // 4) * 225))
    stem, ext = os.path.splitext(a.out)
    sheet.save(stem + "_cands" + ext, quality=88)
    print(f"picture {x0},{y0}-{x1},{y1}  box {box}  best t={cands[0][1]:.1f}s  ->", a.out)
    print("candidates (best first):", ", ".join(f"{t:.1f}" for _, t, _ in cands[:8]))


if __name__ == "__main__":
    main()
