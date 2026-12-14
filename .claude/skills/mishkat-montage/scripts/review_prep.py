#!/usr/bin/env python3
"""Prepare a finished clip for the fresh-eyes review (clip-reviewer agent).

Writes, into OUT_DIR:
  hook.jpg        frames at 0, 0.5, 1, 1.5, 2 s side by side (what a scroller sees)
  sheet_NN.jpg    one frame every 2 s, 12 per sheet, with timestamps
  subs_NN.jpg     the subtitle band once a second, 24 per sheet, with timestamps
  end.jpg         the last 8 s, one frame a second (ending + outro)
  info.json       duration, size, loudness, true peak, first-frame brightness,
                  pauses longer than 0.9 s

Usage: python3 review_prep.py final.mp4 -o review/
"""
import argparse, json, os, re, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageStat


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def probe(path):
    r = run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format",
             "-show_streams", path])
    d = json.loads(r.stdout)
    v = next(s for s in d["streams"] if s["codec_type"] == "video")
    num, den = (v.get("avg_frame_rate") or "0/1").split("/")
    return {"duration": round(float(d["format"]["duration"]), 2),
            "width": v["width"], "height": v["height"],
            "fps": round(float(num) / float(den or 1), 2),
            "has_audio": any(s["codec_type"] == "audio" for s in d["streams"])}


def frame(path, t, width):
    with tempfile.NamedTemporaryFile(suffix=".png") as f:
        run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", path, "-frames:v", "1",
             "-vf", f"scale={width}:-2", f.name])
        try:
            return Image.open(f.name).convert("RGB")
        except Exception:
            return None


def stamp(img, text):
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 8 * len(text) + 8, 16], fill=(0, 0, 0))
    d.text((4, 2), text, fill=(255, 230, 0))
    return img


def tile(images, cols, pad=6, bg=(40, 40, 40)):
    w, h = images[0].size
    rows = (len(images) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w + (cols + 1) * pad, rows * h + (rows + 1) * pad), bg)
    for i, im in enumerate(images):
        r, c = divmod(i, cols)
        sheet.paste(im, (pad + c * (w + pad), pad + r * (h + pad)))
    return sheet


def mmss(t):
    return f"{int(t // 60)}:{t % 60:04.1f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("-o", "--out", default="review")
    ap.add_argument("--band", default="0.66,0.88",
                    help="subtitle band as top,bottom fractions of the height")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    info = probe(a.video)
    dur = info["duration"]

    # 1. The first two seconds
    hook = [stamp(im, mmss(t)) for t in (0, 0.5, 1.0, 1.5, 2.0)
            if (im := frame(a.video, t, 360))]
    tile(hook, 5).save(os.path.join(a.out, "hook.jpg"), quality=90)
    first = frame(a.video, 0, 360)
    info["first_frame_brightness"] = round(sum(ImageStat.Stat(first.convert("L")).mean), 1)

    # 2. Whole video, one frame every 2 s
    times = [float(t) for t in range(0, int(dur), 2)]
    frames = [stamp(im, mmss(t)) for t in times if (im := frame(a.video, t, 270))]
    for n in range(0, len(frames), 12):
        tile(frames[n:n + 12], 4).save(os.path.join(a.out, f"sheet_{n // 12 + 1:02d}.jpg"), quality=85)

    # 3. Subtitle band once a second
    top, bot = (float(x) for x in a.band.split(","))
    band = []
    for t in range(0, int(dur)):
        im = frame(a.video, t + 0.4, 540)
        if not im:
            continue
        H = im.height
        band.append(stamp(im.crop((0, int(H * top), im.width, int(H * bot))), mmss(t + 0.4)))
    for n in range(0, len(band), 24):
        tile(band[n:n + 24], 2).save(os.path.join(a.out, f"subs_{n // 24 + 1:02d}.jpg"), quality=85)

    # 4. The ending
    end = [stamp(im, mmss(t)) for t in [max(0, dur - 8 + i) for i in range(8)]
           if (im := frame(a.video, t, 270))]
    tile(end, 4).save(os.path.join(a.out, "end.jpg"), quality=85)

    # 5. Sound: loudness, true peak, long pauses
    if info["has_audio"]:
        r = run(["ffmpeg", "-nostats", "-i", a.video, "-af", "ebur128=peak=true", "-f", "null", "-"])
        summary = r.stderr[r.stderr.rfind("Summary:"):]
        m = re.search(r"I:\s+(-?[\d.]+) LUFS", summary)
        p = re.search(r"Peak:\s+(-?[\d.]+) dBFS", summary)
        info["loudness_lufs"] = float(m.group(1)) if m else None
        info["true_peak_dbfs"] = float(p.group(1)) if p else None
        r = run(["ffmpeg", "-nostats", "-i", a.video, "-af", "silencedetect=n=-35dB:d=0.9",
                 "-f", "null", "-"])
        starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", r.stderr)]
        ends = [float(x) for x in re.findall(r"silence_end: (-?[\d.]+)", r.stderr)]
        info["pauses_over_0.9s"] = [[round(s, 2), round(e, 2)] for s, e in zip(starts, ends)]

    with open(os.path.join(a.out, "info.json"), "w") as f:
        json.dump(info, f, ensure_ascii=False, indent=1)
    print(json.dumps(info, ensure_ascii=False))
    print("images:", ", ".join(sorted(x for x in os.listdir(a.out) if x.endswith(".jpg"))))


if __name__ == "__main__":
    sys.exit(main())
