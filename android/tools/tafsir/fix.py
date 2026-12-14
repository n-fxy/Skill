"""Takes out of the clips the recitation check.py found left in them, then cut.py and check.py run again.

    python3 fix.py SURAH        (rewrites groups/N.json)

A leak is a stretch of the lesson where Minshawi is heard although no stretch of the plan covers it (the search
missed it, often the first words of an ayah). Its place in Minshawi is known from the check, so the lesson is
compared with Minshawi at that offset, frame by frame, as far as it keeps matching either way; that stretch of the
lesson leaves the clip.
"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from tafcut import features, MIN  # noqa: E402


def extent(V, Vl, M, Ml, f, d, reach=1500):
    """Lesson frames [a, b) around f that are Minshawi at lesson = minshawi + d."""
    lo, hi = max(0, f - reach, d), min(len(V), f + reach, len(M) + d)
    sim = (V[lo:hi] * M[lo - d:hi - d]).sum(1) / 40
    both = Vl[lo:hi] & Ml[lo - d:hi - d]
    W = 50
    k = np.ones(W)
    nb = np.convolve(both, k, 'same')
    mean = np.convolve(np.where(both, sim, 0), k, 'same') / np.maximum(nb, 1)
    vonly = np.convolve(Vl[lo:hi] & ~Ml[lo - d:hi - d], k, 'same')
    bad = ((nb >= 15) & (mean < 0.4)) | (vonly > 30)
    c = f - lo
    a = c
    while a > 0 and not bad[a - 1]:
        a -= 1
    b = c
    while b < len(bad) and not bad[b]:
        b += 1
    good = np.flatnonzero(both[a:b] & (sim[a:b] > 0.3))
    if not len(good):
        return None
    a, b = lo + a + int(good[0]), lo + a + int(good[-1]) + 1
    # and the rest of the words he is saying there (their soft starts and ends match less)
    for _ in range(150):
        if a - 1 - d < 0 or not Ml[a - 1 - d]:
            break
        a -= 1
    for _ in range(150):
        if b - d >= len(Ml) or not Ml[b - d]:
            break
        b += 1
    return a, b


def main(n):
    g = json.load(open('groups/%d.json' % n))
    info = {c['k']: c for c in json.load(open('out/info/%d.json' % n))['clips']}
    leaks = json.load(open('checks/%d.json' % n))['leaks']
    if not leaks:
        print(n, 'no leaks')
        return
    M, Mlev = features(MIN % n)
    Ml = np.abs(M).sum(1) > 0
    feats = {}
    cuts = {}                                   # lesson index -> [(a, b) frames to leave out]
    for k, found in leaks.items():
        pieces = info[k]['pieces']
        for clip_s, min_s, score in found:
            # where in the lesson the clip's second clip_s + 1 (the middle of the 2 s probe) is
            t, li, at = clip_s + 1.0, None, None
            for pl, pa, pb in pieces:
                if t <= pb - pa:
                    li, at = pl, pa + t
                    break
                t -= pb - pa
            if li is None:
                continue
            if li not in feats:
                V, Vlev = features(g['lessons'][li])
                feats[li] = (V, np.abs(V).sum(1) > 0)
            V, Vl = feats[li]
            f = int(at * 100)
            d = f - int((min_s + 1.0) * 100)
            # the probe's offset is within a few frames: take the best one
            best = max(range(d - 20, d + 21), key=lambda dd: float((V[f - 100:f + 100] *
                                                                     M[f - 100 - dd:f + 100 - dd]).sum()))
            ex = extent(V, Vl, M, Ml, f, best)
            if ex:
                cuts.setdefault(li, []).append(ex)
                print('%d/%s: lesson %.2f-%.2f s is Minshawi %.2f-%.2f s' % (
                    n, k, ex[0] / 100, ex[1] / 100, (ex[0] - best) / 100, (ex[1] - best) / 100))
    for c in g['clips']:
        parts = []
        for li, s, e in c['parts']:
            segs = [(s, e)]
            for a, b in cuts.get(li, []):
                a, b = a / 100, b / 100
                nxt = []
                for x, y in segs:
                    if b <= x or a >= y:
                        nxt.append((x, y))
                        continue
                    if a - x >= 0.3:
                        nxt.append((x, a))
                    if y - b >= 0.3:
                        nxt.append((b, y))
                segs = nxt
            parts += [[li, round(x, 2), round(y, 2)] for x, y in segs]
        c['parts'] = parts
    g.setdefault('fixed', []).extend(sorted(leaks))
    json.dump(g, open('groups/%d.json' % n, 'w'), ensure_ascii=False)


if __name__ == '__main__':
    for x in sys.argv[1:]:
        main(int(x))
