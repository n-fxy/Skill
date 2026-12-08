"""Audio: narration clean-up + soft, non-musical sound effects + loudness.

No music, by design. SFX are synthesised from filtered noise only:
  whoosh  - airy sweep that pans right -> left (transitions)
  paper   - parchment rustle (cards, labels)
  thud    - soft low stamp (seals, numbers)
  air     - long gentle breath of air (title, verse, outro)
"""
import json
import subprocess

import numpy as np

SR = 48000


def _noise(n, rng):
    return rng.standard_normal(n).astype(np.float32)


def _band(x, f_lo, f_hi):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    m = np.clip((f - f_lo * 0.7) / (f_lo * 0.3 + 1e-6), 0, 1) * np.clip((f_hi * 1.3 - f) / (f_hi * 0.3), 0, 1)
    return np.fft.irfft(X * m, len(x)).astype(np.float32)


def _sweep(x, f0, f1, width=0.9, block=1024):
    """Band-pass with a centre frequency gliding from f0 to f1 (overlap-add)."""
    n = len(x)
    out = np.zeros(n + block, np.float32)
    win = np.hanning(block).astype(np.float32)
    hop = block // 2
    f = np.fft.rfftfreq(block, 1 / SR)
    for i in range(0, n, hop):
        seg = x[i:i + block]
        if len(seg) < block:
            seg = np.pad(seg, (0, block - len(seg)))
        c = f0 * (f1 / f0) ** (i / max(1, n))
        m = np.exp(-(np.log((f + 1) / c)) ** 2 / (2 * width ** 2))
        y = np.fft.irfft(np.fft.rfft(seg * win) * m, block).astype(np.float32)
        out[i:i + block] += y
    return out[:n]


def _norm(x, peak=1.0):
    m = np.max(np.abs(x)) + 1e-9
    return x / m * peak


def sfx(kind, seed=0):
    rng = np.random.default_rng(seed)
    if kind == "whoosh":
        d = 0.75
        n = int(SR * d)
        t = np.linspace(0, 1, n, dtype=np.float32)
        x = _sweep(_noise(n, rng), 350, 2600, 0.7)
        env = np.sin(np.pi * np.clip(t / 0.62, 0, 1) * 0.5) ** 2 * np.exp(-np.clip(t - 0.6, 0, 1) * 9)
        x = _norm(x * env, 1.0)
        pan = np.clip(t * 1.2 - 0.1, 0, 1)          # right -> left
        return np.stack([x * (0.35 + 0.65 * pan), x * (1.0 - 0.65 * pan)], 1)
    if kind == "paper":
        d = 0.45
        n = int(SR * d)
        x = np.zeros(n, np.float32)
        k = 0
        while k < n - 800:
            L = int(SR * (0.002 + rng.random() * 0.01))
            amp = 0.3 + rng.random() * 0.7
            x[k:k + L] += _noise(L, rng) * amp * np.hanning(L).astype(np.float32)
            k += int(SR * (0.004 + rng.random() * 0.03))
        x = _band(x, 1800, 9000)
        t = np.linspace(0, 1, n, dtype=np.float32)
        x = _norm(x * np.exp(-t * 3.5), 1.0)
        return np.stack([x * 0.9, x], 1)
    if kind == "thud":
        d = 0.5
        n = int(SR * d)
        t = np.arange(n, dtype=np.float32) / SR
        body = np.sin(2 * np.pi * (62 + 30 * np.exp(-t * 30)) * t) * np.exp(-t * 11)
        click = _band(_noise(n, rng), 150, 1400) * np.exp(-t * 60) * 0.6
        x = _norm(body + click, 1.0)
        return np.stack([x, x], 1)
    if kind == "air":
        d = 1.8
        n = int(SR * d)
        t = np.linspace(0, 1, n, dtype=np.float32)
        x = _sweep(_noise(n, rng), 900, 5200, 1.1)
        env = np.clip(np.sin(np.pi * t), 0, None) ** 1.5   # sin(pi) is -1e-16: a negative base gives NaN
        x = _norm(x * env, 1.0)
        return np.stack([x, x * 0.92], 1)
    raise ValueError(kind)


GAIN_DB = {"whoosh": -21, "paper": -25, "thud": -19, "air": -27}


def decode(path, sr=SR):
    cmd = ["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "2", "-ar", str(sr), "-f", "f32le", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def write_wav(path, x, sr=SR):
    x = np.clip(x, -1, 1)
    pcm = (x * 32767).astype("<i2")
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(sr), "-ac", "2", "-i", "-", path]
    subprocess.run(cmd, input=pcm.tobytes(), check=True)


def build_mix(voice_path, events, total_dur, out_wav, sfx_on=True, denoise=False, sfx_level=0.0):
    """events: [(time, kind, gain_multiplier)]. Writes a loudness-normalised wav."""
    n = int(total_dur * SR) + SR
    mix = np.zeros((n, 2), np.float32)
    if voice_path:
        src = voice_path
        if denoise:
            tmp = out_wav + ".clean.wav"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", voice_path, "-af",
                            "highpass=f=70,afftdn=nf=-28", tmp], check=True)
            src = tmp
        v = decode(src)
        mix[:min(n, len(v))] += v[:n]
    if sfx_on:
        # reference level: voice RMS over its loud parts
        mono = mix.mean(1)
        frames = mono[: len(mono) // 2400 * 2400].reshape(-1, 2400)
        rms = np.sqrt((frames ** 2).mean(1)) if len(frames) else np.array([0.05])
        ref = np.percentile(rms, 90) if np.any(rms > 1e-4) else 0.08
        cache = {}
        for i, (t, kind, g) in enumerate(events):
            if t < 0 or t >= total_dur:
                continue
            key = (kind, i % 4)
            if key not in cache:
                cache[key] = sfx(kind, seed=i % 4)
            s = np.nan_to_num(cache[key])   # a NaN here would silence the narration under it
            gain = ref * 3.2 * (10 ** ((GAIN_DB[kind] + sfx_level) / 20)) * 10 * g
            a = int(t * SR)
            b = min(n, a + len(s))
            mix[a:b] += s[: b - a] * gain
    tmp = out_wav + ".raw.wav"
    write_wav(tmp, np.nan_to_num(mix))
    # two-pass loudness normalisation to -14 LUFS (social video standard)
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
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", af, "-ar", str(SR), out_wav], check=True)
    return out_wav
