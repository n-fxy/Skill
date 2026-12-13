#!/usr/bin/env python3
"""Make a key-colour MP4 and a transparent GIF of every animated emote sticker.

  python3 make_sticker_videos.py [--only emote_king_gg,...]

Run it after make_stickers.py. For each animated assets/stickers/<key>.webp it writes
assets/stickers/<key>.mp4: 720x720 H.264, the emote on one flat colour, looped to at least 4 s.
  Instagram: Stories/Reels -> sticker -> Cutouts takes a video from the gallery and cuts the emote out of it,
             so the sticker stays animated.
  TikTok / CapCut: add it as an overlay and remove the flat colour with Chroma key.
The colour is green, or blue / magenta when the emote itself has a lot of green (a goblin),
so the key does not cut into the emote. Still emotes need no video: their PNG works in both apps.
It also writes assets/stickers/<key>.gif: 512x512, transparent, same frames and timing as the WebP.
  WhatsApp: its own "Create sticker" (+) takes the GIF and keeps it animated, but draws a white rectangle
            around the whole picture (seen on Android); a sticker app such as Sticker.ly (+ -> Animated)
            adds it as a pack without that frame. The iPhone's Photos cannot play an animated WebP, a GIF it can.
build_web.py copies the videos with the stickers and tells the page which emotes have one.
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
STK = os.path.join(HERE, "assets", "stickers")
SIZE, FPS, MIN_MS, MAX_MS = 720, 30, 4000, 10000
MAX_GIF = 2_000_000
KEYS = {"green": ((0, 255, 0), 120), "blue": ((0, 64, 255), 225), "magenta": ((255, 0, 255), 300)}


def frames_of(path):
    im = Image.open(path)
    fr, du = [], []
    for f in ImageSequence.Iterator(im):
        fr.append(f.convert("RGBA"))
        du.append(max(20, f.info.get("duration", 66) or 66))
    return fr, du


def gif(frames, durs, out):
    """transparent GIF: one palette per frame (255 colours + a transparent index), each frame replaces the last"""
    pics = []
    for f in frames:
        a = np.asarray(f)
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
    for step in (1, 2, 3, 4):     # keep every frame unless the file passes MAX_GIF; a sticker app shrinks it again anyway
        du = [max(20, round(sum(durs[i:i + step]) / 10) * 10) for i in range(0, len(durs), step)]
        b = io.BytesIO()
        pics[0::step][0].save(b, "GIF", save_all=True, append_images=pics[step::step], duration=du, loop=0, disposal=2,
                              transparency=255, optimize=False)
        if b.tell() <= MAX_GIF:
            break
    open(out, "wb").write(b.getvalue())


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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    a = ap.parse_args()
    keys = [e["k"] for e in json.load(open(os.path.join(HERE, "emotes.json"), encoding="utf-8"))]
    if a.only:
        keys = [k for k in keys if k in a.only.split(",")]
    for key in keys:
        src, out = os.path.join(STK, key + ".webp"), os.path.join(STK, key + ".mp4")
        frames, durs = frames_of(src)
        if len(frames) < 2:
            for x in (out, out[:-4] + ".gif"):
                if os.path.exists(x):
                    os.remove(x)
            continue
        gif(frames, durs, out[:-4] + ".gif")
        name = key_colour(frames)
        bg = Image.new("RGBA", (SIZE, SIZE), KEYS[name][0] + (255,))
        flat = [Image.alpha_composite(bg, f.resize((SIZE, SIZE), Image.LANCZOS)).convert("RGB").tobytes() for f in frames]
        loop = sum(durs)
        loops = max(1, min(math.ceil(MIN_MS / loop), MAX_MS // loop or 1))
        ends = np.cumsum(durs)
        n = round(loop * loops * FPS / 1000)
        cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{SIZE}x{SIZE}", "-r", str(FPS),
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
            raise SystemExit("ffmpeg failed for " + key)
        print(key, name, "frames", len(frames), "s", round(n / FPS, 1), "kb", os.path.getsize(out) // 1024,
              "gif kb", os.path.getsize(out[:-4] + ".gif") // 1024, flush=True)


if __name__ == "__main__":
    main()
