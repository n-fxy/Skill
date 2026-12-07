"""Timeline assembly + parallel rendering + mux."""
import json
import math
import os
import subprocess
import sys
import time
from multiprocessing import Process

import numpy as np
from PIL import Image

from .scenes import Ctx, make_scene
from .subs import Subtitles
from . import trans
from .audio import build_mix
from .style import C, BG_THEME


def probe_duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                        "default=nw=1:nk=1", path], capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


class Timeline:
    def __init__(self, plan_path, res=None, fps=None):
        self.plan_path = os.path.abspath(plan_path)
        base = os.path.dirname(self.plan_path)
        plan = json.load(open(plan_path, encoding="utf-8"))
        self.plan = plan
        meta = plan.get("meta", {})
        if "source_video" in plan:
            meta.setdefault("source_video", plan["source_video"])
        W = int(res or meta.get("width", 1080))
        W -= W % 2
        H = int(round(W * 16 / 9))
        H -= H % 2
        self.fps = int(fps or meta.get("fps", 30))
        cache = os.path.join(base, ".mishkat_cache")
        self.ctx = Ctx(W, H, self.fps, cache, base, meta)
        self.W, self.H = W, H
        self.audio = self.ctx.path(plan.get("audio"))
        if self.audio:
            self.ctx.meta.setdefault("audio_path", self.audio)
        self.audio_dur = probe_duration(self.audio) if self.audio else 0.0

        specs = sorted(plan["scenes"], key=lambda s: float(s["start"]))
        # auto outro if an account is known and the plan has none
        if meta.get("account") and not any(s.get("type") == "outro" for s in specs) and plan.get("auto_outro", True):
            st = max(self.audio_dur, float(specs[-1].get("end", specs[-1]["start"]))) if specs else self.audio_dur
            specs.append({"type": "outro", "start": st + 0.15, "end": st + 4.3})
        # make the timeline contiguous: each scene ends where the next starts
        for i, s in enumerate(specs):
            if i + 1 < len(specs):
                s["end"] = float(specs[i + 1]["start"])
        last = specs[-1]
        last_end = float(last.get("end", 0))
        self.total = max(last_end, self.audio_dur + (0.6 if last.get("type") != "outro" else 0))
        if last.get("type") == "outro":
            self.total = max(self.total, float(last["start"]) + 4.0)
        last["end"] = self.total
        self.scenes = [make_scene(s, self.ctx) for s in specs]
        if self.scenes:
            self.scenes[0].start = min(0.0, self.scenes[0].start)

        words = plan.get("words")
        wl = []
        if isinstance(words, str):
            wl = json.load(open(self.ctx.path(words), encoding="utf-8"))
        elif isinstance(words, list):
            wl = words
        if isinstance(wl, dict):
            wl = wl.get("words", [])
        scfg = plan.get("subtitles", {})
        self.subs = Subtitles(wl, self.ctx, scfg, plan.get("keywords")) if wl and scfg.get("enabled", True) else None
        self.nframes = int(math.ceil(self.total * self.fps))
        self.grain = None

    # ------------------------------------------------------------- frames
    def scene_index(self, t):
        idx = 0
        for i, s in enumerate(self.scenes):
            if s.start <= t:
                idx = i
        return idx

    def frame(self, t):
        sc = self.scenes
        i = self.scene_index(t)
        cur = sc[i]
        a_scene, b_scene, p = cur, None, None
        if i + 1 < len(sc):
            nx = sc[i + 1]
            if t >= nx.start - nx.tdur / 2:
                a_scene, b_scene, p = cur, nx, (t - (nx.start - nx.tdur / 2)) / nx.tdur
        if b_scene is None and i > 0 and t < cur.start + cur.tdur / 2:
            a_scene, b_scene, p = sc[i - 1], cur, (t - (cur.start - cur.tdur / 2)) / cur.tdur
        if b_scene is not None:
            p = min(1.0, max(0.0, p))
            A = a_scene.render(t - a_scene.start).convert("RGB")
            B = b_scene.render(t - b_scene.start).convert("RGB")
            img = trans.apply(b_scene.transition, A, B, p).convert("RGBA")
            dom = b_scene if p >= 0.5 else a_scene
        else:
            img = cur.render(t - cur.start)
            dom = cur
        if self.subs and dom.subs:
            self.subs.draw(img, t, BG_THEME.get(dom.bg, "dark"))
        fi = float(self.ctx.meta.get("fade_in", 0))   # off by default: the first frame is the Reel's preview
        if t < fi:                                 # and a dark one makes people scroll past
            ov = Image.new("RGBA", img.size, C["lapis_dark"] + (int(255 * (1 - t / fi)),))
            img.alpha_composite(ov)
        ef = float(self.plan.get("end_fade", 0) or 0)
        if ef > 0 and t > self.total - ef:   # optional fade out to lapis at the very end
            a = min(1.0, (t - (self.total - ef)) / ef)
            ov = Image.new("RGBA", img.size, C["lapis_dark"] + (int(255 * a * a * (3 - 2 * a)),))
            img.alpha_composite(ov)
        return self.post(img.convert("RGB"), t)

    def post(self, img, t):
        if self.grain is None:
            rng = np.random.default_rng(1)
            self.grain = [rng.normal(0, 2.2, (self.H // 2, self.W // 2)).astype(np.float32) for _ in range(6)]
        g = self.grain[(int(t * self.fps) // 2) % 6]
        g = np.repeat(np.repeat(g, 2, 0), 2, 1)[: self.H, : self.W]
        arr = np.asarray(img).astype(np.float32)
        arr += g[..., None]
        return Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGB")

    # --------------------------------------------------------------- audio
    def sfx_events(self):
        ev = []
        for i, s in enumerate(self.scenes):
            if i > 0 and s.transition not in ("dissolve",):
                ev.append((s.start - s.tdur / 2, "whoosh", 1.0))
            elif i > 0:
                ev.append((s.start - s.tdur / 2, "whoosh", 0.55))
            for (lt, kind, g) in s.sfx():
                ev.append((s.start + lt, kind, g))
        return sorted(ev)


def _worker(plan_path, res, fps, f0, f1, out, wid):
    tl = Timeline(plan_path, res, fps)
    # encoder quality: meta "crf" (lower = sharper, bigger file), "maxrate" (e.g. "18M"), "preset"
    m = tl.ctx.meta
    crf, maxrate = str(m.get("crf", 20)), str(m.get("maxrate", "9M"))
    bufsize = f"{int(float(maxrate.rstrip('Mm')) * 2)}M"
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{tl.W}x{tl.H}",
           "-r", str(tl.fps), "-i", "-", "-c:v", "libx264", "-preset", str(m.get("preset", "faster")), "-crf", crf,
           "-maxrate", maxrate, "-bufsize", bufsize, "-tune", "film",
           "-pix_fmt", "yuv420p", "-threads", "2", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t0 = time.time()
    for f in range(f0, f1):
        im = tl.frame(f / tl.fps)
        p.stdin.write(im.tobytes())
        if wid == 0 and (f - f0) % 60 == 0 and f > f0:
            el = time.time() - t0
            done = (f - f0) / (f1 - f0)
            print(f"  [render] {done*100:4.0f}%  ~{el/done - el:5.0f}s left", flush=True)
    p.stdin.close()
    p.wait()
    for s in tl.scenes:
        r = getattr(s, "reader", None)
        if r:
            r.close()


def render(plan_path, out_path, res=None, fps=None, workers=None, sfx_on=True, denoise=False,
           t_from=None, t_to=None, sfx_level=0.0):
    tl = Timeline(plan_path, res, fps)
    workers = workers or max(1, min(4, os.cpu_count() or 1))
    f_start = int((t_from or 0) * tl.fps)
    f_end = int(t_to * tl.fps) if t_to else tl.nframes
    f_end = min(f_end, tl.nframes)
    tmpdir = os.path.join(os.path.dirname(os.path.abspath(out_path)), ".mishkat_tmp")
    os.makedirs(tmpdir, exist_ok=True)
    # warm the background cache once (workers then just load PNGs)
    for s in tl.scenes:
        if s.bg in ("paper", "lapis", "night"):
            tl.ctx.bg(s.bg)
    print(f"[mishkat] {tl.W}x{tl.H}@{tl.fps}  {tl.total:.1f}s  {len(tl.scenes)} scenes  "
          f"frames {f_start}-{f_end}  workers={workers}", flush=True)
    n = f_end - f_start
    bounds = [f_start + n * k // workers for k in range(workers + 1)]
    segs, procs = [], []
    t0 = time.time()
    for k in range(workers):
        seg = os.path.join(tmpdir, f"seg_{k:02d}.mp4")
        segs.append(seg)
        pr = Process(target=_worker, args=(plan_path, res, fps, bounds[k], bounds[k + 1], seg, k))
        pr.start()
        procs.append(pr)
    # audio while video renders
    wav = os.path.join(tmpdir, "mix.wav")
    build_mix(tl.audio, tl.sfx_events(), tl.total, wav, sfx_on=sfx_on, denoise=denoise, sfx_level=sfx_level)
    for pr in procs:
        pr.join()
        if pr.exitcode != 0:
            raise SystemExit(f"worker failed with exit code {pr.exitcode}")
    lst = os.path.join(tmpdir, "list.txt")
    with open(lst, "w") as f:
        for s in segs:
            f.write(f"file '{s}'\n")
    a_from = f_start / tl.fps
    dur = n / tl.fps
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst,
           "-ss", f"{a_from:.3f}", "-t", f"{dur:.3f}", "-i", wav,
           "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
           "-shortest", "-movflags", "+faststart", out_path]
    subprocess.run(cmd, check=True)
    print(f"[mishkat] done in {time.time()-t0:.0f}s -> {out_path}", flush=True)
    return out_path


def stills(plan_path, times, out_dir, res=None):
    tl = Timeline(plan_path, res)
    os.makedirs(out_dir, exist_ok=True)
    paths = []
    for t in times:
        im = tl.frame(t)
        p = os.path.join(out_dir, f"still_{t:07.2f}.jpg")
        im.save(p, quality=90)
        paths.append(p)
    return paths, tl


# channel house style: extra scenes, icons, plate subtitles, logo watermark, social outro
from . import house  # noqa: E402,F401
from . import archive  # noqa: E402,F401  "archive" house style (meta style: archive)
