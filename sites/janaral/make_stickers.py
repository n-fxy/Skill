#!/usr/bin/env python3
"""Make a WhatsApp / Instagram sticker of every emote on the site.

  python3 make_stickers.py [--sr RealESRGAN_x4plus.pth] [--only emote_king_gg,...]

For each emote in emotes.json it writes, into assets/stickers/:
  <key>.webp  512x512 WebP with a transparent background, as WhatsApp needs for a sticker:
              animated emotes stay animated (at most 500 KB, at most 10 s), still ones at most 100 KB.
  <key>.png   512x512 transparent PNG of the fullest frame, for an Instagram story sticker,
              WhatsApp's "Create sticker" and the iPhone's "Add Sticker".
build_web.py copies them to web/img/stickers/ and the emote dialog offers them.

Sources come from the royale-montage skill pack, the largest copy of each emote:
assets/cr_anim/<name>_anim.webp (animated) or assets/cr/<name>.png (still).
A trailing "_g" on a site key (a newer file name for the browser cache) is dropped to find it.

--sr: a Real-ESRGAN x4plus model file (RRDBNet, 23 blocks). Sources under 240 px are then
enlarged with it instead of plain resizing, which keeps the outlines sharp. Without it they are resized.
"""
import argparse
import io
import json
import os

import numpy as np
from PIL import Image, ImageSequence

HERE = os.path.dirname(os.path.abspath(__file__))
PACK = os.path.normpath(os.path.join(HERE, "..", "..", ".claude", "skills", "royale-montage", "assets"))
OUT = os.path.join(HERE, "assets", "stickers")
SIZE, BOX = 512, 480          # canvas, and the largest the emote may be inside it (16 px margin)
MAX_ANIM, MAX_STILL, MAX_MS = 500_000, 100_000, 9900


def load(key):
    base = key[:-2] if key.endswith("_g") else key
    for path in (os.path.join(PACK, "cr_anim", base + "_anim.webp"), os.path.join(PACK, "cr", base + ".png")):
        if os.path.exists(path):
            im = Image.open(path)
            frames = [f.convert("RGBA") for f in ImageSequence.Iterator(im)]
            durs = [max(20, f.info.get("duration", im.info.get("duration", 66)) or 66) for f in ImageSequence.Iterator(im)]
            return path, frames, durs
    raise SystemExit("no source for " + key)


def trim(frames):
    box = None
    for f in frames:
        bb = f.getchannel("A").point(lambda v: 255 if v > 16 else 0).getbbox()
        if bb:
            box = bb if box is None else (min(box[0], bb[0]), min(box[1], bb[1]), max(box[2], bb[2]), max(box[3], bb[3]))
    return [f.crop(box) for f in frames]


def place(f):
    w, h = f.size
    s = BOX / max(w, h)
    f = f.resize((max(1, round(w * s)), max(1, round(h * s))), Image.LANCZOS)
    c = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    c.alpha_composite(f, ((SIZE - f.width) // 2, (SIZE - f.height) // 2))
    return c


def webp(frames, durs, q):
    b = io.BytesIO()
    if len(frames) == 1:
        frames[0].save(b, "WEBP", quality=q, method=6)
    else:
        frames[0].save(b, "WEBP", save_all=True, append_images=frames[1:], duration=durs, loop=0,
                       quality=q, method=4, minimize_size=True)
    return b.getvalue()


def take(frames, durs, step):
    """every step-th frame, each lasting as long as the frames it stands for; at most 10 s in all"""
    fr = frames[::step]
    du = [sum(durs[i:i + step]) for i in range(0, len(durs), step)]
    total = sum(du)
    if total > MAX_MS:
        du = [max(10, round(d * MAX_MS / total)) for d in du]
    return fr, du


def fit(frames, durs, steps=range(1, 9)):
    """keep as many frames as possible (smooth motion), then the highest quality, within WhatsApp's 500 KB"""
    limit = MAX_ANIM - 10_000
    for step in steps:
        fr, du = take(frames, durs, step)
        data = webp(fr, du, 40)
        if len(data) > limit:
            continue
        lo, hi, best = 40, 82, (40, data)       # highest quality that still fits
        while hi - lo > 4:
            mid = (lo + hi) // 2
            d = webp(fr, du, mid)
            if len(d) <= limit:
                lo, best = mid, (mid, d)
            else:
                hi = mid
        return step, best[0], best[1]
    raise SystemExit("cannot fit 500 KB")


# ---- optional Real-ESRGAN x4plus (RRDBNet) for small sources ----
def sr_model(path):
    import torch
    import torch.nn as nn
    import torch.nn.functional as F

    class RDB(nn.Module):
        def __init__(s, nf=64, gc=32):
            super().__init__()
            s.conv1, s.conv2, s.conv3 = nn.Conv2d(nf, gc, 3, 1, 1), nn.Conv2d(nf + gc, gc, 3, 1, 1), nn.Conv2d(nf + 2 * gc, gc, 3, 1, 1)
            s.conv4, s.conv5 = nn.Conv2d(nf + 3 * gc, gc, 3, 1, 1), nn.Conv2d(nf + 4 * gc, nf, 3, 1, 1)
            s.lrelu = nn.LeakyReLU(0.2, True)

        def forward(s, x):
            x1 = s.lrelu(s.conv1(x))
            x2 = s.lrelu(s.conv2(torch.cat((x, x1), 1)))
            x3 = s.lrelu(s.conv3(torch.cat((x, x1, x2), 1)))
            x4 = s.lrelu(s.conv4(torch.cat((x, x1, x2, x3), 1)))
            return s.conv5(torch.cat((x, x1, x2, x3, x4), 1)) * 0.2 + x

    class RRDB(nn.Module):
        def __init__(s, nf):
            super().__init__()
            s.rdb1, s.rdb2, s.rdb3 = RDB(nf), RDB(nf), RDB(nf)

        def forward(s, x):
            return s.rdb3(s.rdb2(s.rdb1(x))) * 0.2 + x

    class RRDBNet(nn.Module):
        def __init__(s, nb=23, nf=64):
            super().__init__()
            s.conv_first = nn.Conv2d(3, nf, 3, 1, 1)
            s.body = nn.Sequential(*[RRDB(nf) for _ in range(nb)])
            s.conv_body, s.conv_up1, s.conv_up2 = nn.Conv2d(nf, nf, 3, 1, 1), nn.Conv2d(nf, nf, 3, 1, 1), nn.Conv2d(nf, nf, 3, 1, 1)
            s.conv_hr, s.conv_last = nn.Conv2d(nf, nf, 3, 1, 1), nn.Conv2d(nf, 3, 3, 1, 1)
            s.lrelu = nn.LeakyReLU(0.2, True)

        def forward(s, x):
            f = s.conv_first(x)
            f = f + s.conv_body(s.body(f))
            f = s.lrelu(s.conv_up1(F.interpolate(f, scale_factor=2, mode="nearest")))
            f = s.lrelu(s.conv_up2(F.interpolate(f, scale_factor=2, mode="nearest")))
            return s.conv_last(s.lrelu(s.conv_hr(f)))

    net = RRDBNet()
    sd = torch.load(path, map_location="cpu", weights_only=True)
    net.load_state_dict(sd.get("params_ema", sd))
    net.eval()

    @torch.no_grad()
    def up(arr):
        t = torch.from_numpy(arr.astype(np.float32) / 255).permute(2, 0, 1)[None]
        return (net(t).clamp(0, 1)[0].permute(1, 2, 0).numpy() * 255 + 0.5).astype(np.uint8)

    def up_rgba(im):
        a = np.asarray(im).astype(np.float32) / 255
        al, matte = a[..., 3:4], 0.5          # colour on a grey matte (no dark or light fringe), alpha on its own
        o = up(((a[..., :3] * al + matte * (1 - al)) * 255 + 0.5).astype(np.uint8)).astype(np.float32) / 255
        ao = up((np.repeat(al, 3, 2) * 255 + 0.5).astype(np.uint8)).astype(np.float32).mean(2, keepdims=True) / 255
        ao = np.clip((ao - 0.04) / 0.92, 0, 1)
        col = np.clip((o - matte * (1 - ao)) / np.maximum(ao, 1e-3), 0, 1)
        return Image.fromarray((np.concatenate([col, ao], 2) * 255 + 0.5).astype(np.uint8), "RGBA")

    return up_rgba


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sr")
    ap.add_argument("--only")
    a = ap.parse_args()
    keys = [e["k"] for e in json.load(open(os.path.join(HERE, "emotes.json"), encoding="utf-8"))]
    if a.only:
        keys = [k for k in keys if k in a.only.split(",")]
    up = None
    os.makedirs(OUT, exist_ok=True)
    for key in keys:
        src, frames, durs = load(key)
        frames = trim(frames)
        small = max(frames[0].size) < 240
        anim = len(frames) > 1
        if anim and small and a.sr:  # pick the frame step on quickly resized frames, then enlarge only the frames kept
            step, q, data = fit([place(f) for f in frames], durs)
            frames, durs = take(frames, durs, step)
        if small and a.sr:
            up = up or sr_model(a.sr)
            frames = [up(f) for f in frames]
        frames = [place(f) for f in frames]
        if anim:
            step, q, data = fit(frames, durs)
            frames = frames[::step]
        else:
            for q in (90, 80, 70, 60, 50):
                data = webp(frames, durs, q)
                if len(data) <= MAX_STILL - 2_000:
                    break
        open(os.path.join(OUT, key + ".webp"), "wb").write(data)
        best = max(frames, key=lambda f: np.asarray(f.getchannel("A"), dtype=np.uint32).sum())
        best.save(os.path.join(OUT, key + ".png"), optimize=True)
        print(key, os.path.relpath(src, PACK), "frames", len(frames), "q", q, "kb", len(data) // 1024,
              "sr" if small and a.sr else "", flush=True)


if __name__ == "__main__":
    main()
