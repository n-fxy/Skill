#!/usr/bin/env python3
"""Render a Mishkat-style video from a plan.json.

  python3 render.py plan.json -o out.mp4               # full render (1080x1920)
  python3 render.py plan.json -o draft.mp4 --res 720   # faster draft
  python3 render.py plan.json --stills 1,4.5,9         # PNG/JPG stills + contact sheet
  python3 render.py plan.json --sheet 2                # contact sheet, one still every 2 s
  python3 render.py plan.json -o part.mp4 --from 10 --to 25
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PIL import Image  # noqa: E402

from mishkat.engine import render, stills, Timeline  # noqa: E402


def contact_sheet(paths, out, cols=6, thumb_w=270):
    ims = [Image.open(p) for p in paths]
    if not ims:
        return
    th = int(thumb_w * ims[0].height / ims[0].width)
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * thumb_w, rows * th), (0, 0, 0))
    for i, im in enumerate(ims):
        sheet.paste(im.resize((thumb_w, th)), ((i % cols) * thumb_w, (i // cols) * th))
    sheet.save(out, quality=88)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    ap.add_argument("-o", "--out")
    ap.add_argument("--res", type=int, help="width in px (720 or 1080; height = 16:9 vertical)")
    ap.add_argument("--fps", type=int)
    ap.add_argument("--workers", type=int)
    ap.add_argument("--from", dest="t_from", type=float)
    ap.add_argument("--to", dest="t_to", type=float)
    ap.add_argument("--no-sfx", action="store_true", help="narration only, no sound effects")
    ap.add_argument("--sfx-level", type=float, default=-16.0,
                    help="dB offset for all sound effects (owner asked three times for quieter effects: -16 by default)")
    ap.add_argument("--denoise", action="store_true", help="light FFT denoise + high-pass on the voice")
    ap.add_argument("--stills", help="comma-separated times (s)")
    ap.add_argument("--sheet", type=float, help="contact sheet: one still every N seconds")
    ap.add_argument("--stills-dir", default=None)
    a = ap.parse_args()

    if a.stills or a.sheet:
        out_dir = a.stills_dir or os.path.join(os.path.dirname(os.path.abspath(a.plan)), "stills")
        if a.stills:
            times = [float(x) for x in a.stills.split(",") if x.strip()]
        else:
            tl = Timeline(a.plan, a.res)
            n = int(tl.total / a.sheet) + 1
            times = [min(tl.total - 0.05, 0.4 + i * a.sheet) for i in range(n)]
        paths, tl = stills(a.plan, times, out_dir, a.res or 540)
        sheet = contact_sheet(paths, os.path.join(out_dir, "contact.jpg"))
        print("stills:", out_dir)
        print("sheet:", sheet)
        return
    if not a.out:
        ap.error("-o/--out is required for a video render")
    render(a.plan, a.out, a.res, a.fps, a.workers, sfx_on=not a.no_sfx, denoise=a.denoise,
           t_from=a.t_from, t_to=a.t_to, sfx_level=a.sfx_level)


if __name__ == "__main__":
    main()
