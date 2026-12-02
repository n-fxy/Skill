"""Audio: narration + Clash Royale game sounds + optional music (ducked under the voice).

SFX come from assets/cr_audio (sfx_<kind>.ogg, the game's own UI sounds); any kind without
a file is synthesized:
  pop     - short bubbly blip (caption words, panel items)
  whoosh  - fast airy swipe (slide transitions)
  coin    - bright metallic clink + shimmer (icons, rewards)
  tick    - tiny click (counting numbers)
  sparkle - rising glitter (outro)
Music: meta.music = a file the user supplies, or "cr:battle" / "cr:menu" / "cr:loop" (game music
in assets/cr_audio); looped, ducked under the voice. With no voice the music is the main bed.
"""
import json
import os
import subprocess

import numpy as np

SR = 48000
CR_AUDIO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "cr_audio"))
FALLBACK = {"item": "pop", "chest": "coin", "big": "coin"}


def music_path(m):
    if not m or m == "none":
        return None
    if m.startswith("cr:"):
        p = os.path.join(CR_AUDIO, f"music_{m[3:]}.ogg")
        return p if os.path.exists(p) else None
    return m


def _norm(x, peak=1.0):
    return x / (np.max(np.abs(x)) + 1e-9) * peak


def _band(x, lo, hi):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    m = np.clip((f - lo * 0.7) / (lo * 0.3 + 1e-6), 0, 1) * np.clip((hi * 1.3 - f) / (hi * 0.3), 0, 1)
    return np.fft.irfft(X * m, len(x)).astype(np.float32)


def sfx(kind, seed=0):
    p = os.path.join(CR_AUDIO, f"sfx_{kind}.ogg")
    if os.path.exists(p):
        x = decode(p)
        return x / (np.max(np.abs(x)) + 1e-9)
    if kind in FALLBACK:
        return sfx(FALLBACK[kind], seed)
    return synth(kind, seed)


def synth(kind, seed=0):
    rng = np.random.default_rng(seed)
    if kind == "pop":
        d = 0.13
        t = np.arange(int(SR * d)) / SR
        f0 = 520 + seed * 40
        f = f0 * (1 + 1.4 * np.exp(-t * 60))
        ph = 2 * np.pi * np.cumsum(f) / SR
        x = np.sin(ph) * np.exp(-t * 34) + 0.3 * np.sin(2 * ph) * np.exp(-t * 60)
        x = _norm(x.astype(np.float32))
        return np.stack([x, x], 1)
    if kind == "whoosh":
        d = 0.42
        n = int(SR * d)
        t = np.linspace(0, 1, n, dtype=np.float32)
        x = rng.standard_normal(n).astype(np.float32)
        out = np.zeros(n, np.float32)
        blk = 2048
        for i in range(0, n, blk // 2):
            seg = x[i:i + blk]
            if len(seg) < blk:
                seg = np.pad(seg, (0, blk - len(seg)))
            c = 500 * (6.0 ** (i / n))
            fr = np.fft.rfftfreq(blk, 1 / SR)
            m = np.exp(-(np.log((fr + 1) / c)) ** 2 / (2 * 0.6 ** 2))
            y = np.fft.irfft(np.fft.rfft(seg * np.hanning(blk)) * m, blk).astype(np.float32)
            out[i:i + blk] += y[: max(0, min(blk, n - i))]
        env = np.sin(np.pi * np.clip(t / 0.55, 0, 1) * 0.5) ** 2 * np.exp(-np.clip(t - 0.5, 0, 1) * 10)
        x = _norm(out * env)
        pan = t
        return np.stack([x * (1 - 0.6 * pan), x * (0.4 + 0.6 * pan)], 1)
    if kind == "coin":
        d = 0.7
        t = np.arange(int(SR * d)) / SR
        x = np.zeros_like(t)
        for k, (f, dec, a) in enumerate([(1880, 9, 1.0), (2510, 11, 0.6), (3760, 14, 0.45), (5020, 18, 0.3)]):
            x += a * np.sin(2 * np.pi * f * t) * np.exp(-t * dec)
            t2 = np.clip(t - 0.07, 0, None)
            x += 0.7 * a * np.sin(2 * np.pi * f * 1.26 * t2) * np.exp(-t2 * dec) * (t > 0.07)
        x += _band(rng.standard_normal(len(t)).astype(np.float32), 4000, 12000) * np.exp(-t * 6) * 0.15
        x = _norm(x.astype(np.float32))
        return np.stack([x, x * 0.95], 1)
    if kind == "tick":
        d = 0.04
        t = np.arange(int(SR * d)) / SR
        x = _norm((np.sin(2 * np.pi * 2400 * t) * np.exp(-t * 180)).astype(np.float32))
        return np.stack([x, x], 1)
    if kind == "sparkle":
        d = 1.2
        n = int(SR * d)
        x = np.zeros(n, np.float32)
        for k in range(18):
            st = int(n * k / 22)
            f = 1800 * 2 ** (k / 9) * rng.uniform(0.97, 1.03)
            t = np.arange(n - st) / SR
            x[st:] += (np.sin(2 * np.pi * f * t) * np.exp(-t * 16) * rng.uniform(0.4, 1)).astype(np.float32)
        x = _norm(x)
        return np.stack([x, np.roll(x, 300)], 1)
    raise ValueError(kind)


GAIN_DB = {"pop": -27, "whoosh": -24, "coin": -26, "tick": -32, "sparkle": -27, "item": -27, "chest": -24,
           "big": -25}


def decode(path, sr=SR):
    cmd = ["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "2", "-ar", str(sr), "-f", "f32le", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def write_wav(path, x, sr=SR):
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(sr), "-ac", "2", "-i", "-", path],
                   input=pcm.tobytes(), check=True)


def build_mix(voice_path, events, total, out_wav, sfx_on=True, sfx_level=0.0, music=None, music_db=None,
              voice_from=0.0):
    n = int(total * SR) + SR
    mix = np.zeros((n, 2), np.float32)
    v = None
    if voice_path:
        v = decode(voice_path)
        a = int(voice_from * SR)
        v = v[a:]
        mix[:min(n, len(v))] += v[:n]
    mono = mix.mean(1)
    fr = mono[: len(mono) // 2400 * 2400].reshape(-1, 2400)
    rms = np.sqrt((fr ** 2).mean(1)) if len(fr) else np.array([0.05])
    ref = np.percentile(rms, 90) if np.any(rms > 1e-4) else 0.08
    music = music_path(music)
    if music_db is None:
        music_db = -17.0 if v is not None else -4.0
    if music:
        m = decode(music)
        if len(m):
            reps = int(np.ceil(n / len(m)))
            m = np.tile(m, (reps, 1))[:n]
            m_rms = np.sqrt((m ** 2).mean()) + 1e-9
            m = m / m_rms * ref * 10 ** (music_db / 20) * 3.0
            # duck under speech (envelope of the voice)
            env = np.repeat((rms > ref * 0.25).astype(np.float32), 2400) if v is not None else np.zeros(n)
            env = np.pad(env, (0, max(0, n - len(env))))[:n]
            k = int(SR * 0.25)
            env = np.convolve(env, np.ones(k) / k, mode="same")
            duck = 1.0 - 0.55 * np.clip(env, 0, 1)
            fade = np.ones(n, np.float32)
            fo = int(SR * 1.2)
            end = int(total * SR)
            fade[max(0, end - fo):end] = np.linspace(1, 0, min(fo, end))
            fade[end:] = 0
            mix += m * (duck * fade)[:, None]
    if sfx_on:
        cache = {}
        for i, (t, kind, g) in enumerate(events):
            if t < 0 or t >= total:
                continue
            key = (kind, i % 3)
            if key not in cache:
                cache[key] = sfx(kind, seed=i % 3)
            s = cache[key]
            gain = ref * 32 * (10 ** ((GAIN_DB[kind] + sfx_level) / 20)) * g
            a = int(t * SR)
            b = min(n, a + len(s))
            mix[a:b] += s[: b - a] * gain
    tmp = out_wav + ".raw.wav"
    write_wav(tmp, mix)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", tmp, "-af",
                        "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    txt = r.stderr
    try:
        js = json.loads(txt[txt.rindex("{"): txt.rindex("}") + 1])
        af = ("loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={input_i}:measured_TP={input_tp}:"
              "measured_LRA={input_lra}:measured_thresh={input_thresh}:offset={target_offset}:linear=true"
              ).format(**js)
    except Exception:
        af = "loudnorm=I=-14:TP=-1.5:LRA=11"
    # limiter after loudness normalisation: keeps true peaks below -1.5 dBFS after AAC encoding
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", af + ",alimiter=limit=0.80:level=false",
                    "-ar", str(SR), out_wav], check=True)
    return out_wav
