#!/usr/bin/env python3
"""Add animated Clash Royale emotes from GIPHY (transparent stickers) to the pack.

  python3 fetch_giphy.py <giphy_id> --as emote_king_laugh_anim [--max 420]
  python3 fetch_giphy.py --list ids.txt          # lines: "<giphy_id> <name>"

The id is the last part of a giphy.com URL (giphy.com/stickers/...-<id>) or the
media.giphy.com/media/<id>/ path. Only media.giphy.com is fetched (the giphy.com
pages block scripts; read them with a browser/web fetch to find ids).
Frames are trimmed to the animation's bounding box, scaled to <= --max px and saved
as an animated WebP in assets/cr_anim/<name>.webp; the manifest gets kind
"emote_anim" with the GIF's frame rate. Name it "<static emote name>_anim" to make
an existing still emote animate everywhere automatically.
Stickers are transparent; GIFs with a coloured background are keyed only if --key is
given (flood fill from the border, like cutout.py).
"""
import argparse
import io
import json
import os
import urllib.request

from PIL import Image, ImageSequence

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.normpath(os.path.join(HERE, "..", "assets"))
UA = {"User-Agent": "Mozilla/5.0 (video-montage asset fetch)"}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return r.read()


def frames_of(data):
    im = Image.open(io.BytesIO(data))
    frames, durs = [], []
    for fr in ImageSequence.Iterator(im):
        frames.append(fr.convert("RGBA"))
        durs.append(max(20, fr.info.get("duration", im.info.get("duration", 66)) or 66))
    return frames, durs


def add(gid, name, max_side=420, key=False):
    data = None
    for fmt in ("giphy.gif", "giphy.webp"):
        try:
            data = get(f"https://media.giphy.com/media/{gid}/{fmt}")
            break
        except Exception:  # noqa: BLE001
            continue
    if data is None:
        raise SystemExit(f"could not download {gid}")
    frames, durs = frames_of(data)
    if key:
        import numpy as np
        import cv2
        out = []
        for fr in frames:
            a = np.asarray(fr).copy()
            rgb = np.ascontiguousarray(a[..., :3])
            h, w = rgb.shape[:2]
            mask = np.zeros((h + 2, w + 2), np.uint8)
            for seed in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]:
                cv2.floodFill(rgb.copy(), mask, seed, 0, (18, 18, 18), (18, 18, 18),
                              cv2.FLOODFILL_MASK_ONLY | (255 << 8))
            a[..., 3] = np.where(mask[1:-1, 1:-1] > 0, 0, a[..., 3])
            out.append(Image.fromarray(a))
        frames = out
    bb = None
    for fr in frames:
        b = fr.getchannel("A").point(lambda v: 255 if v > 12 else 0).getbbox()
        if b:
            bb = b if bb is None else (min(bb[0], b[0]), min(bb[1], b[1]), max(bb[2], b[2]), max(bb[3], b[3]))
    if bb:
        frames = [f.crop(bb) for f in frames]
    s = min(1.0, max_side / max(frames[0].size))
    if s < 1:
        frames = [f.resize((max(1, int(f.width * s)), max(1, int(f.height * s))), Image.LANCZOS) for f in frames]
    fps = round(1000.0 / (sum(durs) / len(durs)), 2)
    os.makedirs(os.path.join(ASSETS, "cr_anim"), exist_ok=True)
    path = os.path.join(ASSETS, "cr_anim", name + ".webp")
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=durs, loop=0, lossless=False,
                   quality=88, method=4)
    mp = os.path.join(ASSETS, "cr", "manifest.json")
    man = json.load(open(mp, encoding="utf-8"))
    man[name] = {"file": "../cr_anim/" + name + ".webp", "kind": "emote_anim", "w": frames[0].width,
                 "h": frames[0].height, "fps": fps, "frames": len(frames), "src": "giphy:" + gid}
    json.dump(dict(sorted(man.items())), open(mp, "w", encoding="utf-8"), indent=1)
    print(f"  {name:32s} {len(frames):3d} fr @ {fps:5.1f} fps  {frames[0].width}x{frames[0].height}  "
          f"{os.path.getsize(path) // 1024} KB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("gid", nargs="?")
    ap.add_argument("--as", dest="name")
    ap.add_argument("--list")
    ap.add_argument("--max", type=int, default=420)
    ap.add_argument("--key", action="store_true")
    a = ap.parse_args()
    if a.list:
        for line in open(a.list, encoding="utf-8"):
            parts = line.split()
            if len(parts) >= 2 and not line.startswith("#"):
                add(parts[0], parts[1], a.max, a.key or (len(parts) > 2 and parts[2] == "key"))
    elif a.gid and a.name:
        add(a.gid, a.name, a.max, a.key)
    else:
        ap.error("give <id> --as NAME, or --list FILE")


if __name__ == "__main__":
    main()
