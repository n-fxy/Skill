#!/usr/bin/env python3
"""Turn a phone screen recording of an emote playing in Clash Royale (e.g. the selected
emote in Collection -> Emotes) into an animated, coloured, transparent emote for the pack.

  python3 emote_from_recording.py rec.mp4 --box 0,1195,300,230 --name emote_mega_knight_thumbs_anim

  --box x,y,w,h   the emote's tile in the recording (pixels); find it on a frame first
  --colors        skin=#FFD8AA,sleeve=#2F7FE8,lines=#F26EE0  (defaults fit most emotes)
  --scale 2.4     upscale factor (the tile is small on a phone)
  --gray          keep it grey (no colouring)

Emotes the player does not own are shown in grey in the Collection, so the frames are
re-coloured by region: light grey parts with an outline -> skin, mid-grey bands touching
skin -> sleeve (blue), soft grey strokes floating on the white bubble -> impact lines
(pink), dark greys (armour, outlines) stay grey. The blue tile background is keyed out
by saturation. One loop is detected (it starts on the empty bubble) and saved as an
animated WebP in assets/cr_anim/<name>.webp + an entry in assets/cr/manifest.json
(kind "emote_anim"). The engine then plays it frame by frame wherever the emote is used.
"""
import argparse
import glob
import json
import os
import subprocess
import tempfile

import numpy as np
from PIL import Image, ImageFilter

try:
    import cv2
except ImportError:  # pragma: no cover
    raise SystemExit("needs opencv: pip install opencv-python-headless")

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.normpath(os.path.join(HERE, "..", "assets"))


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def frames_from(video, box, fps):
    x, y, w, h = box
    d = tempfile.mkdtemp(prefix="emote_")
    subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vf", f"fps={fps},crop={w}:{h}:{x}:{y}",
                    os.path.join(d, "%04d.png")], check=True)
    return [np.asarray(Image.open(f).convert("RGB")) for f in sorted(glob.glob(os.path.join(d, "*.png")))]


def key_alpha(rgb):
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV).astype(np.float32)
    s, v = hsv[..., 1] / 255, hsv[..., 2] / 255
    a = np.clip((0.40 - s) / 0.16, 0, 1)
    a[v < 0.16] = 1.0
    # keep the emote (largest blob) and what overlaps it; drop UI bits of the tile
    m = (a > 0.5).astype(np.uint8)
    n, lbl, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    if n > 2:
        big = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
        x, y, w, h = st[big, :4]
        keep = np.zeros(n, bool)
        keep[big] = True
        for i in range(1, n):
            cx, cy = st[i, 0] + st[i, 2] / 2, st[i, 1] + st[i, 3] / 2
            if x - 10 <= cx <= x + w + 10 and y - 40 <= cy <= y + h and st[i, cv2.CC_STAT_AREA] >= 4:
                keep[i] = True
        drop = ~keep[lbl] & (m == 1)
        a = cv2.dilate(np.where(drop, 1, 0).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & (a > 0) \
            & ~keep[lbl] | False
        a = np.where(drop | (a & (m == 0)), 0, np.clip((0.40 - s) / 0.16, 0, 1) + (v < 0.16))
        a = np.clip(a, 0, 1)
    # the phone screen can clip the emote at the crop's left/right edge: soften that cut
    ramp = np.clip(np.arange(rgb.shape[1]) / 4.0, 0, 1)
    a = a * ramp[None, :] * ramp[::-1][None, :]
    return a


def ring_stats(comp, classes, k=3):
    ring = cv2.dilate(comp, np.ones((k, k), np.uint8)) & (1 - comp)
    n = max(1, int(ring.sum()))
    return {name: float((ring & m).sum()) / n for name, m in classes.items()}


def colourise(rgb, alpha, cols, gray=False):
    g = rgb[..., 0].astype(np.float32)                 # red channel: least polluted by the blue bg
    solid = alpha > 0.5
    white = (solid & (g >= 236)).astype(np.uint8)
    light = (solid & (g >= 172) & (g < 236)).astype(np.uint8)
    mid = (solid & (g >= 92) & (g < 172)).astype(np.uint8)
    armour = (solid & (g >= 52) & (g < 92)).astype(np.uint8)
    ink = (solid & (g < 52)).astype(np.uint8)
    out = np.dstack([g, g, g]).astype(np.float32)
    if gray:
        return out
    skin = np.zeros_like(light)
    pink = np.zeros_like(light)
    sleeve = np.zeros_like(light)
    # impact lines: soft grey strokes with no ink outline
    n, lbl, st, _ = cv2.connectedComponentsWithStats(light, connectivity=8)
    for i in range(1, n):
        comp = (lbl == i).astype(np.uint8)
        r = ring_stats(comp, {"ink": ink, "armour": armour}, 5)
        if st[i, cv2.CC_STAT_AREA] < 900 and r["ink"] < 0.15 and r["armour"] < 0.2:   # not a helmet shine
            pink |= comp
        else:
            skin |= comp
    # sleeves: mid-grey bands with skin just across their outline; plates/spikes sit in armour
    n, lbl, st, _ = cv2.connectedComponentsWithStats(mid, connectivity=8)
    for i in range(1, n):
        comp = (lbl == i).astype(np.uint8)
        near = ring_stats(comp, {"ink": ink, "armour": armour}, 5)
        far = ring_stats(comp, {"skin": skin, "armour": armour}, 11)
        if st[i, cv2.CC_STAT_AREA] < 900 and near["ink"] < 0.15 and near["armour"] < 0.2:
            pink |= comp
        elif far["skin"] > 0.12 and far["armour"] < 0.3:
            sleeve |= comp
    # bits of a line cut off by the bubble outline: small grey pieces right next to pink
    if pink.any():
        pk = cv2.dilate(pink, np.ones((9, 9), np.uint8))
        rest = ((light | mid) & (1 - pink) & (1 - sleeve)).astype(np.uint8)
        n, lbl, st, _ = cv2.connectedComponentsWithStats(rest, connectivity=8)
        for i in range(1, n):
            comp = (lbl == i).astype(np.uint8)
            if st[i, cv2.CC_STAT_AREA] < 200 and (comp & pk).any() and \
                    ring_stats(comp, {"armour": armour}, 5)["armour"] < 0.2:
                pink |= comp
                skin &= 1 - comp
    t = np.clip((g - 172) / 64, 0, 1)[..., None]
    sk_d, sk_l = np.array(cols["skin_dark"], np.float32), np.array(cols["skin"], np.float32)
    out = np.where(skin[..., None] == 1, sk_d + (sk_l - sk_d) * t, out)
    t = np.clip((g - 92) / 80, 0, 1)[..., None]
    sl_d, sl_l = np.array(cols["sleeve_dark"], np.float32), np.array(cols["sleeve"], np.float32)
    out = np.where(sleeve[..., None] == 1, sl_d + (sl_l - sl_d) * t, out)
    out = np.where(pink[..., None] == 1, np.array(cols["lines"], np.float32), out)
    # soft edges: dark ink (they are outlines in this art style)
    edge = (alpha > 0.02) & (alpha <= 0.5)
    out[edge] = (24, 22, 30)
    return out


def find_loop(frames, alphas):
    """Loop = from the first 'empty bubble' frame to the next one."""
    busy = []
    for f, a in zip(frames, alphas):
        g = f[..., 0]
        busy.append(int(((a > 0.5) & (g < 200)).sum()))
    busy = np.array(busy, np.float32)
    lo = busy.min()
    empty = busy < lo + (np.median(busy) - lo) * 0.25
    starts = [i for i in range(1, len(empty)) if empty[i] and not empty[i - 1]]
    if empty[0]:
        starts = [0] + starts
    if len(starts) >= 2:
        return starts[0], starts[1]
    return 0, len(frames)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--box", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--scale", type=float, default=2.4)
    ap.add_argument("--colors", default="")
    ap.add_argument("--gray", action="store_true")
    ap.add_argument("--preview", help="save a contact sheet of the result here")
    a = ap.parse_args()
    box = [int(v) for v in a.box.split(",")]
    cols = {"skin": (255, 220, 178), "skin_dark": (222, 150, 104), "sleeve": (84, 168, 255),
            "sleeve_dark": (20, 74, 186), "lines": (244, 108, 226)}
    for kv in filter(None, a.colors.split(",")):
        k, v = kv.split("=")
        cols[k.strip()] = hexrgb(v.strip())
        if k.strip() in ("skin", "sleeve"):
            c = hexrgb(v.strip())
            cols[k.strip() + "_dark"] = tuple(int(x * 0.72) for x in c)
    frames = frames_from(a.video, box, a.fps)
    alphas = [key_alpha(f) for f in frames]
    s0, s1 = find_loop(frames, alphas)
    print(f"{len(frames)} frames, loop {s0}-{s1} ({(s1 - s0) / a.fps:.2f} s)")
    out = []
    for f, al in zip(frames[s0:s1], alphas[s0:s1]):
        rgb = colourise(f, al, cols, a.gray)
        im = Image.fromarray(np.dstack([rgb.clip(0, 255), al * 255]).astype(np.uint8), "RGBA")
        W, H = int(im.width * a.scale), int(im.height * a.scale)
        im = im.convert("RGBa").resize((W, H), Image.LANCZOS).convert("RGBA")
        im = im.filter(ImageFilter.UnsharpMask(2, 70, 2))
        out.append(im)
    bb = None
    for im in out:
        b = im.getchannel("A").point(lambda v: 255 if v > 10 else 0).getbbox()
        if b:
            bb = b if bb is None else (min(bb[0], b[0]), min(bb[1], b[1]), max(bb[2], b[2]), max(bb[3], b[3]))
    out = [im.crop(bb) for im in out]
    os.makedirs(os.path.join(ASSETS, "cr_anim"), exist_ok=True)
    path = os.path.join(ASSETS, "cr_anim", a.name + ".webp")
    out[0].save(path, save_all=True, append_images=out[1:], duration=int(1000 / a.fps), loop=0,
                lossless=False, quality=90, method=4)
    mp = os.path.join(ASSETS, "cr", "manifest.json")
    man = json.load(open(mp, encoding="utf-8"))
    man[a.name] = {"file": "../cr_anim/" + a.name + ".webp", "kind": "emote_anim", "w": out[0].width,
                   "h": out[0].height, "fps": a.fps, "frames": len(out), "src": "recording:" + os.path.basename(a.video)}
    json.dump(dict(sorted(man.items())), open(mp, "w", encoding="utf-8"), indent=1)
    print(f"{path}  {len(out)} frames  {out[0].width}x{out[0].height}  {os.path.getsize(path) // 1024} KB")
    if a.preview:
        idx = np.linspace(0, len(out) - 1, 12).astype(int)
        T = 260
        sh = Image.new("RGB", (T * 6, T * 2), (40, 70, 160))
        for j, i in enumerate(idx):
            im = out[i].copy()
            im.thumbnail((T - 8, T - 8))
            sh.paste(im, ((j % 6) * T + 4, (j // 6) * T + 4), im)
        sh.save(a.preview, quality=90)


if __name__ == "__main__":
    main()
