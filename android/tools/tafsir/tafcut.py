"""Find Minshawi's recitation inside one of Mamosta Tahsin's tafsir lessons; what lies between is his tafsir.

    python3 tafcut.py SURAH LESSON_AUDIO [LESSON_AUDIO ...] > plan.json

The lessons play Muhammad Siddiq al-Minshawi's murattal (the mp3quran r1 recording) one ayah or group at a
time, then explain it. Minshawi's surah file is mapped onto the lesson: each stretch of it is found with a
cross-correlation of log-mel frames, then followed frame by frame until the lesson stops matching (the tafsir
starts). Every gap between two stretches is tafsir, belonging to the ayahs just recited.
"""
import json
import pathlib
import subprocess
import sys

import numpy as np

WWW = pathlib.Path(__file__).resolve().parents[2] / 'app/src/main/assets/www'

SR, HOP, NWIN = 16000, 160, 512
EDGES = np.geomspace(100, 4000, 41)
MIN = 'minshawi/%03d.mp3'
REC = str(WWW) + '/data/rec/minshawi.json'


def features(path):
    """Per 10 ms frame: 40 log-mel bands (gain removed, each band standardised), and the level in dB."""
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'],
                         stdout=subprocess.PIPE)
    f = np.fft.rfftfreq(NWIN, 1 / SR)
    bands = [(f >= lo) & (f < hi) for lo, hi in zip(EDGES, EDGES[1:])]
    win = np.hanning(NWIN).astype(np.float32)
    feats, levels, rest = [], [], np.zeros(0, np.float32)
    while True:
        raw = p.stdout.read(SR * 2 * 60)
        if not raw:
            break
        x = np.concatenate([rest, np.frombuffer(raw, np.int16).astype(np.float32) / 32768])
        n = (len(x) - NWIN) // HOP + 1
        if n <= 0:
            rest = x
            continue
        fr = np.lib.stride_tricks.sliding_window_view(x, NWIN)[::HOP][:n] * win
        S = np.abs(np.fft.rfft(fr, axis=1)) ** 2
        M = np.log(np.stack([S[:, b].sum(1) for b in bands], 1) + 1e-9)
        levels.append(10 * np.log10(S.mean(1) + 1e-12))
        feats.append((M - M.mean(1, keepdims=True)).astype(np.float32))   # the same whatever the volume
        rest = x[n * HOP:]
    p.wait()
    F, lev = np.concatenate(feats), np.concatenate(levels)
    loud = loud_mask(lev)
    F = (F - F[loud].mean(0)) / (F[loud].std(0) + 1e-6)   # each band against its own usual level
    F *= np.sqrt(40) / (np.linalg.norm(F, axis=1, keepdims=True) + 1e-6)   # so frame . frame / 40 is a cosine
    F[~loud] = 0                                        # pauses say nothing
    return F, lev


def loud_mask(level):
    """Frames with sound in them (not the pauses)."""
    return level > np.percentile(level, 95) - 30


def find(probe, V, a, b):
    """Best place of probe (frames x 40, silent frames zeroed) in V[a:b]: (frame, score, runner-up)."""
    b = min(b, len(V))
    L = len(probe)
    if b - a < L:
        return None
    n = 1 << int(np.ceil(np.log2(b - a + L)))
    c = np.fft.irfft((np.fft.rfft(V[a:b], n, axis=0) * np.conj(np.fft.rfft(probe, n, axis=0))).sum(1), n)
    c = c[:b - a - L + 1] / (40 * max(1, int((np.abs(probe).sum(1) > 0).sum())))
    j = int(np.argmax(c))
    other = np.concatenate([c[:max(0, j - 60)], c[j + 60:]])
    return a + j, float(c[j]), float(other.max()) if len(other) else -1.0


def walk(M, Ml, V, Vl, m0, d):
    """From Minshawi frame m0 (lesson frame m0 + d), the last Minshawi frame the lesson still matches.
    It stops at the first half second that is not him: little likeness where both sound (his own recitation
    is alike at 0.6-0.9, other speech below 0.4), or speech where Minshawi pauses. Stopping too early costs
    nothing (the next search finds the rest), going on too long would swallow the tafsir."""
    m1 = min(len(M), len(V) - d)
    sim = (M[m0:m1] * V[m0 + d:m1 + d]).sum(1) / 40
    ml, vl = Ml[m0:m1], Vl[m0 + d:m1 + d]
    both = ml & vl
    W = 50
    k = np.ones(W)
    nb = np.convolve(both, k, 'valid')
    mean = np.convolve(np.where(both, sim, 0), k, 'valid') / np.maximum(nb, 1)
    vonly = np.convolve(~ml & vl, k, 'valid')
    bad = ((nb >= 15) & (mean < 0.4)) | (vonly > 30)
    stop = int(np.argmax(bad)) if bad.any() else len(sim)
    good = both & (sim > 0.3)
    g = np.flatnonzero(good[:stop + 10])
    return m0 + (int(g[-1]) if len(g) else 0)


def anchors(M, Ml, V, step=1000, D=2, L=125):
    """Sure points (Minshawi frame, lesson frame) in order: a coarse search every step frames, then the
    heaviest chain that moves forward in both (the lesson never runs faster than Minshawi)."""
    def coarse(F):
        n = len(F) // D * D
        return F[:n].reshape(-1, D, F.shape[1]).mean(1)
    Vc, Mc = coarse(V), coarse(M)
    mlc = coarse(Ml[:, None].astype(np.float32))[:, 0] > 0.5
    n = 1 << int(np.ceil(np.log2(len(Vc) + L)))
    FV = np.fft.rfft(Vc, n, axis=0)
    pts = []
    for s0 in range(0, len(Mc) - L, step // D):
        loud = np.flatnonzero(mlc[s0:s0 + step // D])
        if not len(loud):
            continue
        s = s0 + int(loud[0])
        probe = Mc[s:s + L] * mlc[s:s + L, None]
        nz = int(mlc[s:s + L].sum())
        if nz < L // 3:
            continue
        c = np.fft.irfft((FV * np.conj(np.fft.rfft(probe, n, axis=0))).sum(1), n)[:len(Vc) - L + 1] / (40 * nz)
        j = int(np.argmax(c))
        other = np.concatenate([c[:max(0, j - 30)], c[j + 30:]])
        if c[j] > 0.5 and c[j] - other.max() > 0.1:
            pts.append((s * D, j * D, float(c[j])))
    best, prev = [], []
    for i, (m, v, sc) in enumerate(pts):
        b, k = sc, -1
        for h in range(i):
            if v - pts[h][1] >= m - pts[h][0] - 100 and best[h] + sc > b:
                b, k = best[h] + sc, h
        best.append(b)
        prev.append(k)
    if not pts:
        return []
    i = int(np.argmax(best))
    chain = []
    while i >= 0:
        chain.append(pts[i][:2])
        i = prev[i]
    return chain[::-1]


def plan(surah, paths):
    M, Mlev = features(MIN % surah)
    Ml = loud_mask(Mlev)
    feats, starts = [], [0]
    for path in paths:                      # the parts of a long lesson, one after another
        V, Vlev = features(path)
        feats.append((V, loud_mask(Vlev)))
        starts.append(starts[-1] + len(V))
    V = np.concatenate([f[0] for f in feats])
    Vl = np.concatenate([f[1] for f in feats])
    del feats
    times = (json.load(open(REC))['t'][surah - 1]) or []
    chain = anchors(M, Ml, V)
    blocks = []          # (lesson index, lesson start, lesson end, minshawi start, minshawi end, score)
    pos_v, pos_m, skipped = 0, 0, []
    last_loud = int(np.flatnonzero(Ml)[-1])
    while pos_m < last_loud - 30:
        loud = np.flatnonzero(Ml[pos_m:])
        if not len(loud):
            break
        s = pos_m + int(loud[0])
        probe = M[s:s + 250] * Ml[s:s + 250, None]
        # never past the next sure point, nor before the last one
        nxt = [v for m, v in chain if m > s + 250]
        hi = (nxt[0] + 1000) if nxt else len(V)
        lo = max([pos_v] + [v - 1000 for m, v in chain if m <= s - 1000 and v - 1000 > pos_v][-1:])
        hit = None
        for span in (4000, 60000, len(V)):
            r = find(probe, V, lo, min(hi, lo + span))
            if r and r[1] > 0.45 and r[1] - r[2] > 0.12:
                hit = r
                break
            if lo + span >= hi:
                break
        if not hit:
            skipped.append(s)
            pos_m = s + 100
            continue
        vs, score = hit[0], hit[1]
        li = int(np.searchsorted(starts, vs, side='right') - 1)
        end = starts[li + 1]
        e = walk(M, Ml, V[:end], Vl[:end], s, vs - s)
        blocks.append((li, vs - starts[li], vs + e - s - starts[li], s, e, round(score, 2)))
        pos_m, pos_v = e + 1, vs + e - s + 1
    return {'surah': surah, 'lessons': list(paths), 'times': times, 'blocks': blocks,
            'skipped': skipped, 'frames': [b - a for a, b in zip(starts, starts[1:])],
            'anchors': chain}


if __name__ == '__main__':
    json.dump(plan(int(sys.argv[1]), sys.argv[2:]), sys.stdout)
