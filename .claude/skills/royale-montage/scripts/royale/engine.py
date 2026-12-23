"""Timeline assembly, frame composition, parallel rendering and mux."""
import json
import math
import os
import subprocess
import time
from multiprocessing import Process

from PIL import Image

from . import trans
from .audio import build_mix
from .particles import Particles
from .scenes import Ctx, make_scene
from .subs import Subtitles
from .tag import NameTag
from .util import clamp01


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
        W = int(res or meta.get("width", 1080))
        W -= W % 2
        H = int(round(W * 16 / 9))
        H -= H % 2
        self.W, self.H = W, H
        self.fps = int(fps or meta.get("fps", 30))

        words = plan.get("words")
        wl = []
        if isinstance(words, str):
            wl = json.load(open(os.path.join(base, words), encoding="utf-8"))
        elif isinstance(words, list):
            wl = words
        if isinstance(wl, dict):
            wl = wl.get("words", [])
        self.words = wl
        self.ctx = Ctx(W, H, self.fps, base, os.path.join(base, ".royale_cache"), meta, wl)
        self.audio = self.ctx.path(plan.get("audio"))
        self.audio_from = float(plan.get("audio_from", 0.0))
        self.audio_dur = max(0.0, probe_duration(self.audio) - self.audio_from) if self.audio else 0.0

        specs = sorted([dict(s) for s in plan["scenes"]], key=lambda s: float(s["start"]))
        words_end = max([float(w.get("e", w["s"])) for w in wl], default=0.0)
        content_end = max(self.audio_dur, words_end + 0.3,
                          float(specs[-1].get("end", float(specs[-1]["start"]) + 2.2)) if specs else 0.0)
        if meta.get("account") and not any(s.get("type") == "outro" for s in specs) and plan.get("auto_outro", True):
            st = content_end
            specs.append({"type": "outro", "start": st + 0.1, "end": st + 3.4})
        for i, s in enumerate(specs):
            if i + 1 < len(specs):
                s["end"] = float(specs[i + 1]["start"])
        last = specs[-1]
        self.total = max(float(last.get("end", 0)), self.audio_dur + 0.4, content_end)
        if last.get("type") == "outro":
            self.total = max(self.total, float(last["start"]) + 3.2)
        last["end"] = self.total
        self.scenes = [make_scene(s, self.ctx) for s in specs]
        self.scenes[0].start = min(0.0, self.scenes[0].start)

        scfg = plan.get("subtitles", {})
        self.subs = Subtitles(wl, W, H, self.ctx.u, scfg, plan.get("keywords")) \
            if wl and scfg.get("enabled", True) else None
        self.particles = Particles(W, H, self.ctx.u, density=float(plan.get("particles", 1.0))) \
            if float(plan.get("particles", 1.0)) > 0 else None
        self.tag = NameTag(meta["tag"], W, H, self.ctx.u, base) if meta.get("tag") else None
        self.nframes = int(math.ceil(self.total * self.fps))

    def scene_index(self, t):
        idx = 0
        for i, s in enumerate(self.scenes):
            if s.start <= t:
                idx = i
        return idx

    def _fg(self, scene, tl):
        lay = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))
        scene.draw(lay, tl)
        return lay

    def frame(self, t):
        sc = self.scenes
        i = self.scene_index(t)
        cur = sc[i]
        a, b, p = None, None, None
        if i + 1 < len(sc) and t >= sc[i + 1].start - sc[i + 1].tdur / 2:
            a, b = cur, sc[i + 1]
        elif i > 0 and t < cur.start + cur.tdur / 2:
            a, b = sc[i - 1], cur
        if b is not None:
            p = clamp01((t - (b.start - b.tdur / 2)) / b.tdur)
            bgA = a.bg_frame(t - a.start)
            bgB = b.bg_frame(t - b.start)
            img, fg = trans.compose(b.transition, bgA, bgB, self._fg(a, t - a.start), self._fg(b, t - b.start),
                                    p, self.W)
            pa = (1 - p) * float(a.particles) + p * float(b.particles)
            if self.particles:
                self.particles.draw(img, t, ("far", "mid"), pa)
            if fg is not None:
                img.alpha_composite(fg)
            fl = trans.flash_alpha(b.transition, p)
            if fl > 0.01:
                img.alpha_composite(Image.new("RGBA", img.size, (255, 250, 230, int(255 * fl))))
            dom = b if p >= 0.5 else a
        else:
            img = cur.bg_frame(t - cur.start).convert("RGBA")
            pa = float(cur.particles)
            if self.particles and pa > 0:
                self.particles.draw(img, t, ("far", "mid"), pa)
            cur.draw(img, t - cur.start)
            dom = cur
        if self.subs and dom.subs:
            self.subs.draw(img, t)
        if self.tag and type(dom).__name__ != "OutroScene":
            self.tag.draw(img, t)
        if self.particles and pa > 0:
            self.particles.draw(img, t, ("near",), pa)
        if t < 0.2:
            img.alpha_composite(Image.new("RGBA", img.size, (0, 0, 0, int(255 * (1 - t / 0.2)))))
        if t > self.total - 0.3:
            img.alpha_composite(Image.new("RGBA", img.size, (0, 0, 0, int(255 * clamp01((t - self.total + 0.3) / 0.3)))))
        return img.convert("RGB")

    def sfx_events(self):
        ev = []
        for i, s in enumerate(self.scenes):
            if i > 0 and s.transition in ("slide", "slide_left", "zoom"):
                ev.append((s.start - s.tdur / 2, "whoosh", 1.0))
            elif i > 0 and s.transition in ("pop", "flash"):
                ev.append((s.start, "pop", 1.0))
            for (lt, kind, g) in s.sfx():
                ev.append((s.start + lt, kind, g))
        return sorted(ev)

    def close(self):
        self.ctx.close()


def _worker(plan_path, res, fps, f0, f1, out, wid):
    tl = Timeline(plan_path, res, fps)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{tl.W}x{tl.H}",
           "-r", str(tl.fps), "-i", "-", "-c:v", "libx264", "-preset", "faster", "-crf", "19",
           "-maxrate", "12M", "-bufsize", "24M", "-pix_fmt", "yuv420p", "-threads", "2", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t0 = time.time()
    for f in range(f0, f1):
        p.stdin.write(tl.frame(f / tl.fps).tobytes())
        if wid == 0 and (f - f0) % 60 == 0 and f > f0:
            el = time.time() - t0
            done = (f - f0) / (f1 - f0)
            print(f"  [render] {done * 100:4.0f}%  ~{el / done - el:5.0f}s left", flush=True)
    p.stdin.close()
    p.wait()
    tl.close()


def render(plan_path, out_path, res=None, fps=None, workers=None, sfx_on=True, sfx_level=0.0,
           t_from=None, t_to=None):
    tl = Timeline(plan_path, res, fps)
    workers = workers or max(1, min(4, os.cpu_count() or 1))
    f_start = int((t_from or 0) * tl.fps)
    f_end = min(int(t_to * tl.fps) if t_to else tl.nframes, tl.nframes)
    tmpdir = os.path.join(os.path.dirname(os.path.abspath(out_path)), ".royale_tmp")
    os.makedirs(tmpdir, exist_ok=True)
    for s in tl.scenes:     # warm the procedural background cache once
        if s.bg in ("vault", "arena", "purple", "dark", "rays", "tiles", "tiles_blue"):
            tl.ctx.proc_bg(s.bg)
    print(f"[royale] {tl.W}x{tl.H}@{tl.fps}  {tl.total:.1f}s  {len(tl.scenes)} scenes  "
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
    wav = os.path.join(tmpdir, "mix.wav")
    meta = tl.plan.get("meta", {})
    music = meta.get("music", None if tl.audio else "cr:battle")
    if music and not str(music).startswith("cr:") and music != "none":
        music = tl.ctx.path(music)
    build_mix(tl.audio, tl.sfx_events(), tl.total, wav, sfx_on=sfx_on, sfx_level=sfx_level, music=music,
              music_db=float(meta["music_db"]) if "music_db" in meta else None, voice_from=tl.audio_from)
    for pr in procs:
        pr.join()
        if pr.exitcode != 0:
            raise SystemExit(f"worker failed with exit code {pr.exitcode}")
    lst = os.path.join(tmpdir, "list.txt")
    with open(lst, "w") as f:
        for s in segs:
            f.write(f"file '{s}'\n")
    a_from = f_start / tl.fps
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst,
                    "-ss", f"{a_from:.3f}", "-t", f"{n / tl.fps:.3f}", "-i", wav,
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", "-movflags", "+faststart", out_path], check=True)
    tl.close()
    print(f"[royale] done in {time.time() - t0:.0f}s -> {out_path}", flush=True)
    return out_path


def stills(plan_path, times, out_dir, res=None):
    tl = Timeline(plan_path, res)
    os.makedirs(out_dir, exist_ok=True)
    paths = []
    for t in times:
        p = os.path.join(out_dir, f"still_{t:07.2f}.jpg")
        tl.frame(t).save(p, quality=90)
        paths.append(p)
    tl.close()
    return paths, tl
