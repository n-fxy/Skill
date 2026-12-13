#!/usr/bin/env python3
"""Make the WhatsApp / Instagram / TikTok stickers of every emote on the site.

  python3 make_stickers.py [--sr RealESRGAN_x4plus.pth] [--only emote_king_gg,...]

For each emote in emotes.json it writes, into assets/stickers/:
  <key>.webp  512x512 transparent WebP, as WhatsApp needs for a sticker pack: animated ones within 500 KB and 10 s
              (frames thinned to fit), still ones within 100 KB.
  <key>.png   512x512 transparent PNG of the fullest frame: WhatsApp's own "Create sticker" (+),
              Instagram Stories/Reels -> sticker -> Cutouts, TikTok Stickers -> photo.
and for every animated emote, with all of its frames at the source's own timing (no thinning, so no lag):
  <key>.gif   512x512 transparent GIF. WhatsApp's own + keeps it animated but draws a white rectangle around it;
              Sticker.ly (+ -> Animated) adds it as a pack without one. The iPhone's Photos plays a GIF, not an animated WebP.
              Over 3 MB it is made smaller (448, 384, 320 px) rather than losing frames.
  <key>.mp4   720x720 H.264, the emote on one flat key colour (green, or blue / magenta for a green emote), looped to
              at least 4 s: Instagram Cutouts cuts it out as an animated sticker; CapCut removes the colour with Chroma key.
build_web.py copies them to web/img/stickers/ and tells the page which emotes have a video.

Sources come from the royale-montage skill pack, the largest copy of each emote:
assets/cr_anim/<name>_anim.webp (animated) or assets/cr/<name>.png (still).
A trailing "_g" on a site key (a newer file name for the browser cache) is dropped to find it.

--sr: a Real-ESRGAN x4plus model file (RRDBNet, 23 blocks). Sources under 240 px are then
enlarged with it instead of plain resizing, which keeps the outlines sharp (a few seconds a frame on a CPU;
the enlarged frames are kept in assets/sr_cache/ for the next run).
"""
import argparse
import io
import json
import math
import os
import subprocess

import numpy as np
from PIL import Image, ImageSequence

HERE = os.path.dirname(os.path.abspath(__file__))
PACK = os.path.normpath(os.path.join(HERE, "..", "..", ".claude", "skills", "royale-montage", "assets"))
OUT = os.path.join(HERE, "assets", "stickers")
SIZE, BOX = 512, 480          # canvas, and the largest the emote may be inside it (16 px margin)
MAX_ANIM, MAX_STILL, MAX_MS = 500_000, 100_000, 9900
MAX_GIF, GIF_SIZES = 3_000_000, (512, 448, 384, 320)
VID, VID_BOX, FPS, VID_MIN_MS, VID_MAX_MS = 720, 675, 30, 4000, 10000
KEYS = {"green": ((0, 255, 0), 120), "blue": ((0, 64, 255), 225), "magenta": ((255, 0, 255), 300)}


def load(key):
    base = key[:-2] if key.endswith("_g") else key
    for path in (os.path.join(PACK, "cr_anim", base + "_anim.webp"), os.path.join(PACK, "cr", base + ".png")):
        if os.path.exists(path):
            im = Image.open(path)
            frames, durs = [], []
            for f in ImageSequence.Iterator(im):
                frames.append(f.convert("RGBA"))                 # loading a frame is what sets its own duration
                durs.append(max(20, f.info.get("duration") or 66))
            return path, frames, durs
    raise SystemExit("no source for " + key)


def trim(frames):
    box = None
    for f in frames:
        bb = f.getchannel("A").point(lambda v: 255 if v > 16 else 0).getbbox()
        if bb:
            box = bb if box is None else (min(box[0], bb[0]), min(box[1], bb[1]), max(box[2], bb[2]), max(box[3], bb[3]))
    return [f.crop(box) for f in frames]


def place(f, size=SIZE, box=BOX):
    w, h = f.size
    s = box / max(w, h)
    f = f.resize((max(1, round(w * s)), max(1, round(h * s))), Image.LANCZOS)
    c = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    c.alpha_composite(f, ((size - f.width) // 2, (size - f.height) // 2))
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


def gif(frames, durs, out):
    """transparent GIF: one palette per frame (255 colours + a transparent index), each frame replaces the last.
    Over MAX_GIF it first keeps every other frame while that still leaves 15 frames a second (the game's own rate
    for most emotes), then gets smaller (448, 384, 320 px): fewer frames below that would look like lag."""
    fps = 1000 * len(durs) / sum(durs)
    tries = [(size, step) for size in GIF_SIZES for step in range(1, max(1, int(fps / 15)) + 1)]
    for size, step in tries:
        fr = frames[::step]
        ends = np.round(np.cumsum(durs)[step - 1::step] / 10) * 10    # GIF counts in 1/100 s: round the running time,
        if len(ends) < len(fr):                                        # not each frame, so the loop keeps its length
            ends = np.append(ends, round(sum(durs) / 10) * 10)
        du = [int(max(20, d)) for d in np.diff(np.concatenate([[0], ends]))]
        pics = []
        for f in fr:
            a = np.asarray(f if size == SIZE else f.resize((size, size), Image.LANCZOS))
            clear = a[..., 3] < 110
            rgb = a[..., :3].copy()
            rgb[clear] = rgb[~clear].mean(0).astype(np.uint8) if (~clear).any() else 0
            p = Image.fromarray(rgb).quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
            idx = np.asarray(p).copy()
            idx[clear] = 255
            pal = (p.getpalette() or [])[:255 * 3]
            q = Image.fromarray(idx, "P")
            q.putpalette(pal + [0] * (768 - len(pal)))
            q.info["transparency"] = 255
            pics.append(q)
        b = io.BytesIO()
        pics[0].save(b, "GIF", save_all=True, append_images=pics[1:], duration=du, loop=0, disposal=2,
                     transparency=255, optimize=False)
        if b.tell() <= MAX_GIF:
            break
    open(out, "wb").write(b.getvalue())
    return f"{size}px {len(fr)}f", b.tell()


def key_colour(frames):
    """the key colour whose hue the emote uses least (green unless the emote is green itself)"""
    px = np.concatenate([np.asarray(f.resize((128, 128))).reshape(-1, 4) for f in frames[::max(1, len(frames) // 6)]])
    px = px[px[:, 3] > 128, :3].astype(np.float32) / 255
    mx, mn = px.max(1), px.min(1)
    sat = (mx - mn) / np.maximum(mx, 1e-6)
    hsv = np.asarray(Image.fromarray((px[None] * 255).astype(np.uint8), "RGB").convert("HSV"))[0]
    hue = hsv[:, 0].astype(np.float32) * 360 / 255
    vivid = (sat > 0.35) & (mx > 0.3)
    share = {}
    for name, (_, h) in KEYS.items():
        d = np.abs((hue - h + 180) % 360 - 180)
        share[name] = float(np.mean(vivid & (d < 40))) if len(px) else 0.0
    return "green" if share["green"] < 0.01 else min(share, key=share.get)


def mp4(frames, durs, out):
    """the emote on one flat key colour, sampled at 30 fps from its own timing, looped to at least 4 s"""
    name = key_colour(frames)
    bg = Image.new("RGBA", (VID, VID), KEYS[name][0] + (255,))
    flat = [Image.alpha_composite(bg, f).convert("RGB").tobytes() for f in frames]
    loop = sum(durs)
    loops = max(1, min(math.ceil(VID_MIN_MS / loop), VID_MAX_MS // loop or 1))
    ends = np.cumsum(durs)
    n = round(loop * loops * FPS / 1000)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{VID}x{VID}", "-r", str(FPS),
           "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
           "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-profile:v", "high",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
           "-movflags", "+faststart", "-an", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n):
        t = (i * 1000 / FPS) % loop
        p.stdin.write(flat[min(int(np.searchsorted(ends, t, side="right")), len(flat) - 1)])
    p.stdin.close()
    if p.wait():
        raise SystemExit("ffmpeg failed for " + out)
    return name, round(n / FPS, 1)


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
        with torch.autocast("cpu", dtype=torch.bfloat16):    # about 3x faster on a CPU with bf16 (AMX), looks the same
            o = net(t)
        return (o.float().clamp(0, 1)[0].permute(1, 2, 0).numpy() * 255 + 0.5).astype(np.uint8)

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
        if small and a.sr:      # enlarged frames are kept in assets/sr_cache/<key>/ so a second run is quick
            cache = os.path.join(HERE, "assets", "sr_cache", key)
            os.makedirs(cache, exist_ok=True)
            done = []
            for i, f in enumerate(frames):
                path = os.path.join(cache, "%03d.png" % i)
                if not os.path.exists(path):
                    up = up or sr_model(a.sr)
                    up(f).save(path)
                done.append(Image.open(path).convert("RGBA"))
            frames = done
        out = os.path.join(OUT, key)
        stk = [place(f) for f in frames]
        if len(frames) > 1:
            step, q, data = fit(stk, durs)
            kept = stk[::step]
            gsize, gbytes = gif(stk, durs, out + ".gif")
            colour, secs = mp4([place(f, VID, VID_BOX) for f in frames], durs, out + ".mp4")
            extra = f"gif {gsize} {gbytes // 1024} KB, mp4 {colour} {secs} s {os.path.getsize(out + '.mp4') // 1024} KB"
        else:
            kept = stk
            for q in (90, 80, 70, 60, 50):
                data = webp(stk, durs, q)
                if len(data) <= MAX_STILL - 2_000:
                    break
            for x in (out + ".gif", out + ".mp4"):
                if os.path.exists(x):
                    os.remove(x)
            extra = ""
        open(out + ".webp", "wb").write(data)
        best = max(kept, key=lambda f: np.asarray(f.getchannel("A"), dtype=np.uint32).sum())
        best.save(out + ".png", optimize=True)
        print(key, os.path.relpath(src, PACK), "frames", len(frames), f"{sum(durs)} ms", "webp", len(kept), "q", q,
              len(data) // 1024, "KB", "sr" if small and a.sr else "", extra, flush=True)

if __name__ == "__main__":
    main()
