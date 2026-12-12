"""Which ayahs each of Mamosta Tahsin's explanations belongs to.

    python3 attrib.py SURAH            (reads plans/SURAH.json, prints groups/SURAH.json)

A plan (from tafcut.py) lists the stretches of Minshawi's recitation found in the lesson. Joined stretches
that were heard back to back are one recitation; between two recitations the lesson stops to explain.
Each stop is matched to an ayah boundary of Minshawi's timings (mp3quran), or to a pause inside a long
ayah (the explanation then belongs to that ayah too). A dynamic programme keeps the order.
"""
import json
import pathlib
import sys

import numpy as np

WWW = pathlib.Path(__file__).resolve().parents[2] / 'app/src/main/assets/www'

Q = str(WWW) + '/data/q/%d.json'
REC = str(WWW) + '/data/rec/minshawi.json'
PLANS = 'plans'
MID = 2.5          # cost of saying "this stop is inside an ayah"
CAP = 4.0          # seconds; beyond this a timing is simply wrong


def merged(blocks):
    """Stretches the lesson played without stopping (lesson time ~ Minshawi time) become one."""
    out = []
    for li, ls, le, ms, me, sc in blocks:
        if me - ms < 5 and out and out[-1]['li'] == li and ls - out[-1]['le'] < 150:
            out[-1]['le'], out[-1]['me'] = max(out[-1]['le'], le), max(out[-1]['me'], me)
            continue
        # (an unmatched stretch, as long in the lesson as in Minshawi; but not a long one: in 9:75 he speaks
        # for 15 s while the recording runs on unheard)
        if out and out[-1]['li'] == li and (ls - out[-1]['le']) - (ms - out[-1]['me']) < 150 and \
                ls - out[-1]['le'] < 400:
            out[-1]['le'], out[-1]['me'] = le, me
            continue
        out.append({'li': li, 'ls': ls, 'le': le, 'ms': ms, 'me': me})
    return out


def stops(blocks, t):
    """For each stop (after block i, i < last): ('ayah', j) = after ayah j (0 = the basmala), or ('in', a)."""
    T = [x / 1000 for x in t]
    n = len(T)
    B = [(blocks[i]['me'] + blocks[i + 1]['ms']) / 200 for i in range(len(blocks) - 1)]
    # positions: 2j = right at T[j] (end of ayah j); 2a-1 = inside ayah a (a = 1..n)
    P = 2 * n
    INF = float('inf')

    def cost(b, p):
        if p % 2 == 0:
            j = p // 2
            if j >= n:
                return INF
            d = min(abs(b - T[j]), CAP)
            return d * d / (4 if j == 0 else 1)      # the first timing (after the basmala) is often off
        a = (p + 1) // 2
        lo, hi = T[a - 1], (T[a] if a < n else INF)
        if hi - lo < 5 or not (lo + 2 < b < hi - 2):
            return INF
        return MID

    D = [[INF] * P for _ in B]
    back = [[-1] * P for _ in B]
    for p in range(P):
        if B:
            D[0][p] = cost(B[0], p)
    for i in range(1, len(B)):
        best, arg = INF, -1                      # best over all earlier positions q < p
        for p in range(P):
            if p - 1 >= 0 and D[i - 1][p - 1] < best:
                best, arg = D[i - 1][p - 1], p - 1
            c = cost(B[i], p)
            same = D[i - 1][p] if p % 2 == 1 else INF   # two stops inside the same ayah
            if same < best:
                D[i][p], back[i][p] = same + c, p
            else:
                D[i][p], back[i][p] = best + c, arg
    if not B:
        return [], B
    p = min(range(P), key=lambda q: D[-1][q])
    path = []
    for i in range(len(B) - 1, -1, -1):
        path.append(p)
        p = back[i][p]
    path.reverse()
    return [('ayah', p // 2) if p % 2 == 0 else ('in', (p + 1) // 2) for p in path], B


def basmala_end(path, s, e):
    """Where his basmala (2-6 s of speech, then a pause) ends after lesson second s, or None."""
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    from cut import levels, runs
    lev = levels(path)
    thr = float(np.percentile(lev, 95)) - 30
    a, b = int(s * 100), int(min(e * 100, len(lev)))
    v = lev[a:b] > thr
    sil = runs(~v[:200], 15)                    # Minshawi's last sound first
    base = int(sil[0]) if len(sil) else 0
    on = runs(v[base:], 5)
    if not len(on):
        return None
    on = base + int(on[0])
    pause = runs(~v[on:on + 800], 60)
    if not len(pause) or not 200 <= pause[0] <= 600:
        return None
    return round((a + on + int(pause[0]) + 30) / 100, 2)


def groups(surah):
    plan = json.load(open('%s/%d.json' % (PLANS, surah)))
    t = json.load(open(REC))['t'][surah - 1]
    n = len(t)
    bl = merged(plan['blocks'])
    st, B = stops(bl, t)
    st.append(('ayah', n))                      # the last explanation follows the last ayah
    flags = []
    clips = {}                                 # key -> list of (lesson, start s, end s)
    order = []
    if bl and (bl[0]['li'] > 0 or bl[0]['ls'] > 300):
        clips['0'] = [(0, 0.0, bl[0]['ls'] / 100)] if bl[0]['li'] == 0 else []
        order.append('0')
    last = 0
    for i, b in enumerate(bl):
        kind, k = st[i]
        key = 'b' if (kind, k) == ('ayah', 0) else str(k)
        if i + 1 < len(bl):
            nb = bl[i + 1]
            if nb['li'] == b['li']:
                parts = [(b['li'], b['le'] / 100, nb['ls'] / 100)]
            else:
                # the lesson goes on in the next file: to the end of this one (the next one starts again with
                # greetings and the recitation, not with this ayah)
                parts = [(b['li'], b['le'] / 100, plan['frames'][b['li']] / 100)]
            gapm = (nb['ms'] - b['me']) / 100
            if gapm > 1.0:
                flags.append('Minshawi %.1f-%.1f s not heard in the lesson' % (b['me'] / 100, nb['ms'] / 100))
        else:
            parts = [(b['li'], b['le'] / 100, plan['frames'][b['li']] / 100)]
        if key not in clips:
            clips[key] = []
            order.append(key)
        clips[key] += parts
        if kind == 'ayah':
            if k < last:
                flags.append('order: ayah %d after %d' % (k, last))
            last = k
            if i < len(B):
                d = B[i] - t[k] / 1000 if k < n else 0
                if abs(d) > 1.2:
                    flags.append('stop at %.1f s is %.1f s from ayah %d end' % (B[i], d, k))
    # Minshawi read only the basmala and then his first ayah was not played (al-Baqarah: he says "alif lam mim"
    # himself): the explanation starts with his own basmala, which goes after the reciter's
    first = next((k for k in order if k != '0'), None)
    if first and first != 'b' and t and t[0] > 1500 and abs(bl[0]['me'] * 10 - t[0]) < 1000:
        li, s, e = clips[first][0]
        sp = basmala_end(plan['lessons'][li], s, e)
        if sp:
            clips['b'] = [(li, s, sp)]
            clips[first][0] = (li, sp, e)
            order.insert(order.index(first), 'b')
            flags.append('his basmala split off at %.2f s' % sp)
    # each clip: the ayahs it explains
    out, prev = [], 0
    for key in order:
        if key in ('0', 'b'):
            out.append({'k': key, 'from': 0, 'to': 0, 'parts': clips[key]})
            continue
        k = int(key)
        out.append({'k': key, 'from': prev + 1, 'to': k, 'parts': clips[key]})
        prev = k
    end_m = bl[-1]['me'] / 100 if bl else 0
    return {'surah': surah, 'n': n, 'lessons': plan['lessons'], 'clips': out, 'flags': flags,
            'stops': [[round(b, 2)] + list(s) for b, s in zip(B, st)], 'minshawi_end': end_m}


if __name__ == '__main__':
    json.dump(groups(int(sys.argv[1])), sys.stdout, ensure_ascii=False)
