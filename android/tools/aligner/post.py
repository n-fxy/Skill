"""From align.py's word starts to the ayah starts the app uses, checked, for build_reciters.py.

    python3 post.py AUDIO_DIR ALIGN_DIR ID      -> android/tools/timings/ID.json

align.py puts an ayah's start on its first letter, right at the sound. The app pauses the reciter at an ayah's start
for the audio tafsir, so each start moves back into the pause before it (half of it, at most 0.25 s), as
mp3quran's do; a start with no pause just before it moves back 0.1 s.

A surah is left out (the app then shows no ayah and plays no tafsir with it) unless every ayah is there, in order,
and nearly every ayah lasts about as long, in its share of the surah, as with the reciters mp3quran has timings for.

The output: {"t": {surah: [start ms of each ayah]}, "isti": [surahs whose recording starts with the isti'adha],
"left_out": {surah: why}}
"""
import json
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
WWW = os.path.join(HERE, '../../app/src/main/assets/www')


def levels(path):
    """dB of each 10 ms."""
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', '16000', '-f', 's16le', '-'],
                         stdout=subprocess.PIPE)
    out, rest = [], np.zeros(0, np.float32)
    while True:
        raw = p.stdout.read(16000 * 2 * 60)
        if not raw:
            break
        x = np.concatenate([rest, np.frombuffer(raw, np.int16).astype(np.float32) / 32768])
        k = len(x) // 160
        out.append(10 * np.log10((x[:k * 160].reshape(k, 160) ** 2).mean(1) + 1e-10))
        rest = x[k * 160:]
    p.wait()
    return np.concatenate(out)


def pauses(lev):
    """(first, end) 10 ms frames of each pause: well below the voice around it (recordings differ in how quiet a
    pause is: silence, or the hall's echo 12 dB down)."""
    sm = np.convolve(lev, np.ones(5) / 5, 'same')
    B = 50
    nb = (len(sm) + B - 1) // B
    pad = np.concatenate([sm, np.full(nb * B - len(sm), sm[-1])]).reshape(nb, B)
    blk = np.percentile(pad, 80, axis=1)
    ref = np.repeat(np.array([blk[max(0, i - 3):i + 4].max() for i in range(nb)]), B)[:len(sm)]
    v = (sm >= ref - 9) & (sm > np.percentile(sm, 95) - 35)
    e = np.flatnonzero(np.diff(np.concatenate([[0], (~v).astype(np.int8), [0]])))
    return [(a, b) for a, b in zip(e[::2], e[1::2]) if b - a >= 8]


def snap(t, P):
    ends = np.array([b for a, b in P])
    out = []
    for c in t:
        f = c // 10
        k = np.flatnonzero((ends >= f - 30) & (ends <= f + 15))
        if len(k):
            a, b = P[k[np.argmin(np.abs(ends[k] - f))]]
            s = b - min(25, (b - a) // 2)
        else:
            s = f - 10
        out.append(max(0, int(s) * 10))
    for i in range(1, len(out)):                   # never at or before the ayah before
        if out[i] <= out[i - 1]:
            out[i] = t[i]
    return out


_REFS = []


def shares(n, rid):
    """Each ayah's share of the time from ayah 1's start to the file's end, with the reciters mp3quran has timings
    for (the median; the last ayah as long, a letter, as the others)."""
    if not _REFS:
        d = os.path.join(WWW, 'data/rec')
        for f in sorted(os.listdir(d)):
            t = json.load(open(os.path.join(d, f)))['t']
            if all(t) and f != rid + '.json':
                _REFS.append(t)
    ayahs = json.load(open(os.path.join(WWW, 'data/q/%d.json' % n)))['a']
    L = np.array([max(1, sum(1 for ch in a if 'ء' <= ch <= 'ي')) for a in ayahs], float)
    out = []
    for t in _REFS:
        st = np.array(t[n - 1], float)
        d = np.diff(st)
        if len(ayahs) > 1 and (d <= 0).any():
            continue
        per = np.median(d / L[:-1]) if len(ayahs) > 1 else 1.0
        full = np.append(d, per * L[-1] * 1.08)
        out.append(full / full.sum())
    s = np.median(np.array(out), 0)
    return s / s.sum()


def check(rid, n, t, total):
    """Why these starts look wrong, or None."""
    if any(b <= a for a, b in zip(t, t[1:])):
        return 'not in order'
    sh = shares(n, rid)
    if len(sh) != len(t):
        return 'ayah count'
    r = np.diff(np.append(t, total)) / (sh * (total - t[0]))
    bad = (r < 0.3) | (r > 3.5)
    bad[-1] = r[-1] < 0.3                          # the last ayah runs on to the file's end (and may be said again)
    if (len(t) >= 10 and bad.mean() > 0.1) or (len(t) < 10 and bad.sum() > 1):
        return '%d of %d ayahs far too long or short' % (bad.sum(), len(t))
    return None


def main():
    src, ali, rid = sys.argv[1:4]
    out = {'t': {}, 'isti': [], 'left_out': {}}
    for n in range(1, 115):
        f = os.path.join(ali, '%03d.json' % n)
        if not os.path.exists(f):
            out['left_out'][n] = 'not aligned'
            continue
        r = json.load(open(f))
        lev = levels(os.path.join(src, '%03d.mp3' % n))
        t = snap(r['t'], pauses(lev))
        why = check(rid, n, t, len(lev) * 10)
        if why:
            out['left_out'][n] = why
        else:
            out['t'][n] = t
        # the isti'adha's five words heard clearly
        if np.mean([s for ms, s in r['pre'][:5]]) > 0.5:
            out['isti'].append(n)
    path = os.path.join(os.environ.get('TIMINGS') or os.path.join(HERE, '../timings'), '%s.json' % rid)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w') as fh:
        json.dump(out, fh, separators=(',', ':'))
    print(rid, len(out['t']), 'surahs;', 'left out:', out['left_out'] or 'none', '; isti\'adha:', out['isti'])


if __name__ == '__main__':
    main()
