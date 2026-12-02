#!/usr/bin/env python3
"""Inspect an input clip and prepare a work folder.

  python3 prep.py INPUT.mp4 -o work/

Writes:
  work/voice.wav     narration (48 kHz stereo)
  work/info.json     duration, size, fps, has_video, is_static, speech segments, pauses
  work/contact.jpg   thumbnails across the clip (to see what the footage shows)
"""
import argparse
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "format=duration:stream=codec_type,width,height,r_frame_rate",
                        "-of", "json", path], capture_output=True, text=True, check=True)
    js = json.loads(r.stdout)
    info = {"duration": float(js["format"].get("duration", 0)), "has_video": False, "has_audio": False}
    for s in js.get("streams", []):
        if s["codec_type"] == "video" and not info["has_video"]:
            info["has_video"] = True
            info["width"], info["height"] = s.get("width"), s.get("height")
            num, den = s.get("r_frame_rate", "30/1").split("/")
            info["fps"] = round(float(num) / max(1.0, float(den)), 3)
        if s["codec_type"] == "audio":
            info["has_audio"] = True
    return info


def speech_segments(wav_path, sr=16000):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", wav_path, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32)
    hop = int(sr * 0.01)
    win = int(sr * 0.03)
    n = max(0, (len(x) - win) // hop)
    if n == 0:
        return [], []
    idx = np.arange(win)[None, :] + hop * np.arange(n)[:, None]
    rms = np.sqrt((x[idx] ** 2).mean(1) + 1e-12)
    db = 20 * np.log10(rms)
    floor = np.percentile(db, 10)
    peak = np.percentile(db, 97)
    thr = max(floor + 9, peak - 32)
    voiced = db > thr
    # close short gaps (< 120 ms), drop blips (< 80 ms)
    v = voiced.copy()
    i = 0
    while i < n:
        if not v[i]:
            j = i
            while j < n and not v[j]:
                j += 1
            if 0 < i and j < n and (j - i) < 12:
                v[i:j] = True
            i = j
        else:
            i += 1
    segs = []
    i = 0
    while i < n:
        if v[i]:
            j = i
            while j < n and v[j]:
                j += 1
            if j - i >= 8:
                segs.append([round(i * 0.01, 3), round(j * 0.01 + 0.02, 3)])
            i = j
        else:
            i += 1
    pauses = []
    for a, b in zip(segs, segs[1:]):
        if b[0] - a[1] >= 0.18:
            pauses.append([a[1], b[0]])
    return segs, pauses


def is_static(path, dur):
    if dur <= 0:
        return True
    fr = []
    for k in range(10):
        t = dur * (k + 0.5) / 10
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", path, "-frames:v", "1",
                            "-vf", "scale=64:114,format=gray", "-f", "rawvideo", "-"], capture_output=True)
        if len(r.stdout) == 64 * 114:
            fr.append(np.frombuffer(r.stdout, np.uint8).astype(np.float32))
    if len(fr) < 2:
        return True
    diffs = [np.abs(a - b).mean() for a, b in zip(fr, fr[1:])]
    return float(np.mean(diffs)) < 2.0


def contact(path, dur, out, n=24):
    thumbs = []
    for k in range(n):
        t = dur * (k + 0.5) / n
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", path, "-frames:v", "1",
                            "-vf", "scale=240:-2", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True)
        if r.stdout:
            from io import BytesIO
            thumbs.append(Image.open(BytesIO(r.stdout)).convert("RGB"))
    if not thumbs:
        return None
    cols = 8
    w, h = thumbs[0].size
    rows = (len(thumbs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * h))
    for i, im in enumerate(thumbs):
        sheet.paste(im.resize((w, h)), ((i % cols) * w, (i // cols) * h))
    sheet.save(out, quality=85)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("-o", "--out", default="work")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    info = probe(a.input)
    info["input"] = os.path.abspath(a.input)
    wav = os.path.join(a.out, "voice.wav")
    if info["has_audio"]:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.input, "-vn", "-ac", "2", "-ar", "48000", wav], check=True)
        segs, pauses = speech_segments(wav)
        info["voice"] = os.path.abspath(wav)
        info["speech"] = segs
        info["pauses"] = pauses
        info["speech_start"] = segs[0][0] if segs else 0
        info["speech_end"] = segs[-1][1] if segs else info["duration"]
    if info["has_video"]:
        info["is_static"] = is_static(a.input, info["duration"])
        c = contact(a.input, info["duration"], os.path.join(a.out, "contact.jpg"))
        info["contact"] = os.path.abspath(c) if c else None
    json.dump(info, open(os.path.join(a.out, "info.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in info.items() if k not in ("speech", "pauses")}, indent=1, ensure_ascii=False))
    if info.get("pauses") is not None:
        print(f"speech segments: {len(info['speech'])}, pauses >=0.18s: {len(info['pauses'])}")


if __name__ == "__main__":
    sys.exit(main())
