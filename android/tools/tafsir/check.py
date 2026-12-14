"""Checks the cut audio tafsir against the book's text, and for left-over recitation.

    python3 check.py SURAH [SURAH ...]      -> checks/N.json

1. How long he speaks for each ayah (or group) against the length of the book's text for it. He reads the book's
   text and explains a little around it, so the two go together; a piece far too long or far too short for its
   text is flagged (a cut in the wrong place, or the text and the voice differ).
2. Minshawi's recitation inside a clip (a stretch of the lesson the cutting did not see as recitation).
"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from tafcut import features, loud_mask, MIN, REC  # noqa: E402

WWW = pathlib.Path(__file__).resolve().parents[2] / 'app/src/main/assets/www'

Q = str(WWW) + '/data/q/%d.json'


def units(n, clips, g4):
    """Ayah ranges joined so that each holds whole book groups and whole clips: [(first, last, [clip keys])]."""
    joins = [(c['from'], c['to']) for c in clips if c['k'] not in ('0', 'b', 'i')] + [tuple(g) for g in (g4 or [])]
    reach = list(range(n + 2))        # reach[a]: the last ayah joined with a
    for a, b in joins:
        for x in range(a, min(b, n) + 1):
            reach[x] = max(reach[x], b)
    out, a = [], 1
    while a <= n:
        b, x = reach[a], a
        while x <= b:
            b = max(b, reach[x])
            x += 1
        keys = [c['k'] for c in clips if c['k'] not in ('0', 'b', 'i') and a <= c['to'] <= b]
        out.append((a, b, keys))
        a = b + 1
    return out


def near(M, t, a, b):
    """Minshawi around ayahs a..b (two before, three after; what could be left in a clip about them), and the
    frame it starts at."""
    lo, hi = max(1, a - 2), min(len(t), max(b, 1) + 3)
    f0 = max(0, (t[lo - 1] - 3000) // 10 if lo > 1 else 0)
    f1 = len(M) if hi >= len(t) else min(len(M), t[hi] // 10 + 300)
    return M[f0:f1], f0


def leaks(surah, path, M, Ml, f0=0):
    """Stretches of the clip that are Minshawi's recitation: [(clip s, minshawi s, score)]."""
    C, Clev = features(path)
    cl = loud_mask(Clev)
    out = []
    L = 200
    if len(C) < L or len(M) < L:
        return out
    n = 1 << int(np.ceil(np.log2(len(M) + L)))
    FM = np.fft.rfft(M, n, axis=0)
    for s0 in range(0, len(C) - L, 150):
        probe = C[s0:s0 + L] * cl[s0:s0 + L, None]
        nz = int(cl[s0:s0 + L].sum())
        if nz < L // 3:
            continue
        c = np.fft.irfft((FM * np.conj(np.fft.rfft(probe, n, axis=0))).sum(1), n)[:len(M) - L + 1] / (40 * nz)
        j = int(np.argmax(c))
        other = np.concatenate([c[:max(0, j - 60)], c[j + 60:]])
        if c[j] > 0.6 and c[j] - other.max() > 0.15:
            out.append((s0 / 100, (j + f0) / 100, round(float(c[j]), 2)))
    return out


def main(surahs):
    for n in surahs:
        info = json.load(open('out/info/%d.json' % n))
        q = json.load(open(Q % n))
        t4 = q.get('t4') or []
        clips = info['clips']
        byk = {c['k']: c for c in clips}
        res = []
        for a, b, keys in units(len(q['a']), clips, q.get('g4')):
            chars = sum(len(t4[i - 1] or '') for i in range(a, b + 1) if i - 1 < len(t4))
            voiced = sum(byk[k]['voiced'] for k in keys)
            res.append({'from': a, 'to': b, 'keys': keys, 'chars': chars, 'voiced': round(voiced, 2),
                        'rate': round(chars / voiced, 1) if voiced > 0 else None})
        M, Mlev = features(MIN % n)
        Ml = loud_mask(Mlev)
        M = M * Ml[:, None]
        t = json.load(open(REC))['t'][n - 1]
        found = {}
        for c in clips:
            p = 'out/tafsir/%03d/%s.m4a' % (n, c['k'])
            try:
                Mw, f0 = near(M, t, c['from'], c['to'])
                lk = leaks(n, p, Mw, Ml, f0)
            except (ValueError, OSError):
                lk = []
            if lk:
                found[c['k']] = lk
        json.dump({'surah': n, 'units': res, 'leaks': found}, open('checks/%d.json' % n, 'w'), ensure_ascii=False)
        print('checked', n, 'units', len(res), 'leaks', len(found), flush=True)


if __name__ == '__main__':
    main([int(x) for x in sys.argv[1:]])
