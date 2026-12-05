"""Checks mp3quran's ayah starts against the recording, and moves each to the pause just before its ayah's first
sound.

    python3 refine.py ID [SURAH ...]      -> ../timings/ID.json (the surahs given are added to what is there)

mp3quran's starts are often a little early, in the long vowel that ends the ayah before (with some reciters by more
than a second), and for some surahs they belong to another edit of the recording (all of them 47 s late, say).
The audio tafsir pauses the reciter at the next ayah's start, so it cut the reciter off.

1. The shift that puts the most starts in a pause of the recording: when it is more than 1.5 s and clearly better
   than none, all the starts move by it.
2. A start well inside a pause moves to just before the pause's end (half the pause, at most 0.25 s, before the
   sound). Any other start is looked for again: the last words of the ayah before and the first words of its own
   ayah are aligned (align.py's model) with 3 s of the recording either side, and it goes just before its first
   word.
3. When the starts still do not fit the recording (few in a pause whatever the shift, or many found again far
   from where they were), the whole surah is aligned as for a reciter mp3quran has no timings for (align.py and
   post.py); if that does not pass post.py's check either, the surah is left without timings.

The surah files are fetched from mp3quran's CDN one at a time (AUDIO=dir to read them from there instead).
"""
import json
import os
import sys
import tempfile
import time
import urllib.request

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import align as A  # noqa: E402
import post  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from build_reciters import RECITERS  # noqa: E402

BASMALA_END = [A.roman(w) for w in A.BASMALA.split()[-3:]]
WIN = 3000          # ms of the recording either side of a start that is looked for again
MAXSHIFT = 9000     # frames (90 s)


def levels(x):
    k = len(x) // 160
    return 10 * np.log10((x[:k * 160].reshape(k, 160) ** 2).mean(1) + 1e-10)


def words_of(n):
    return [[A.roman(w) for w in A.plain(a).split()] for a in json.load(open(A.WWW + '/data/q/%d.json' % n))['a']]


def offset(t, P, nframes):
    """The shift (10 ms frames) that puts the most starts (after the first) in a pause or up to 0.2 s before one
    (in the vowel before it), and the share of them there with no shift and with that one."""
    m = MAXSHIFT
    q = np.zeros(nframes + 2 * m)
    for a, b in P:
        if b - a >= 10:
            q[m + max(0, a - 20):m + b + 10] = 1
    B = np.array([s // 10 for s in t[1:]])
    B = B[(B >= 0) & (B < nframes + m)]
    if not len(B):
        return 0, 0.0, 0.0
    n = len(q)
    imp = np.zeros(n)
    np.add.at(imp, B, 1)
    corr = np.fft.irfft(np.fft.rfft(q, 2 * n) * np.conj(np.fft.rfft(imp, 2 * n)), 2 * n)[:2 * m + 1]
    sc = corr / max(1, len(t) - 1)          # sc[j]: the share in a pause shifted by j - m
    j = int(np.argmax(sc))
    return j - m, float(sc[m]), float(sc[j])


def refine(wav, n, t, P):
    """The new starts, and how each was found: 'p' in a pause, 'a' aligned, '-' left as it was; and how many of
    the aligned ones were more than a second away."""
    x = wav.numpy()
    W = words_of(n)
    out, how, far = list(t), [], 0
    for k, s in enumerate(t):
        if k == 0 and (n in (1, 9) or s <= 300):
            how.append('-')                 # al-Fatiha's were checked by ear; at-Tawbah, or no basmala: the start
            continue
        f = s // 10
        inside = [(a, b) for a, b in P if a + 5 <= f <= b - 5 and b - a >= 20]
        if inside:
            a, b = inside[0]
            out[k] = int(b - min(25, (b - a) // 2)) * 10
            how.append('p')
            continue
        w0 = max(0, s - WIN) * 16
        w1 = min(len(x), (s + WIN) * 16)
        if w1 - w0 < 2 * WIN * 16 * 0.6:
            how.append('-')                 # at the file's end
            far += 1
            continue
        prev = W[k - 1][-3:] if k else BASMALA_END
        st, sc = A.align_words(A.emissions(wav[w0:w1]), prev + W[k][:3])
        o = w0 // 16 + st[len(prev)] * A.FRAME_MS
        if abs(o - s) > 1000:
            far += 1
        if abs(o - s) > WIN - 500:
            how.append('-')                 # at the window's edge: not found
            continue
        out[k] = post.snap([o], P)[0]
        how.append('a')
    for k in range(1, len(out)):
        if out[k] <= out[k - 1]:
            out[k] = t[k]
            how[k] = '-'
    return out, ''.join(how), far


def surah(wav, n, t, rid):
    """(starts or None, how each was found, a note)"""
    lev = levels(wav.numpy())
    P = post.pauses(lev)
    d, s0, s1 = offset(t, P, len(lev))
    note = 'in a pause %.2f' % s0
    if len(t) >= 12 and abs(d) >= 150 and s1 - s0 >= 0.2 and s1 >= 0.6:      # (a few starts prove nothing)
        t = [max(0, s + d * 10) for s in t]
        note += ', all moved %+.1f s (then %.2f)' % (d / 100, s1)
    if max(s0, s1) >= 0.55:
        new, how, far = refine(wav, n, t, P)
        note += ', %d in a pause, %d aligned (%d far), %d kept' % (how.count('p'), how.count('a'), far, how.count('-'))
        if far <= max(2, 0.15 * len(t)) and all(b > a for a, b in zip(new, new[1:])):
            return new, how, note
    # the starts do not fit this recording: align the whole surah
    try:
        new = post.snap(A.align_wav(wav, n)['t'], P)
        why = post.check(rid, n, new, len(lev) * 10)
    except (ValueError, RuntimeError) as e:
        new, why = None, 'failed (%s)' % str(e)[:60]
    note += '; aligned whole: ' + (why or 'ok')
    return (None if why else new), ('x' if why else 'w') * len(t), note


def main():
    rid = sys.argv[1]
    surahs = [int(x) for x in sys.argv[2:]] or range(1, 115)
    folder = {k: f for k, r, f in RECITERS}[rid]
    T = json.load(open(A.WWW + '/data/rec/%s.json' % rid))['t']
    path = os.path.join(os.environ.get('TIMINGS') or os.path.join(HERE, '../timings'), '%s.json' % rid)
    res = json.load(open(path)) if os.path.exists(path) else {}
    for k in ('t', 'how', 'note', 'left_out'):
        res.setdefault(k, {})
    os.makedirs(os.path.dirname(path), exist_ok=True)
    src = os.environ.get('AUDIO')
    for n in surahs:
        if str(n) in res['note'] or not T[n - 1]:
            continue
        t0 = time.time()
        if src:
            wav = A.audio(os.path.join(src, '%03d.mp3' % n))
        else:
            with tempfile.NamedTemporaryFile(suffix='.mp3') as tmp:
                url = 'https://cdn.mp3quran.net/audio/%s/%03d.mp3' % (folder, n)
                req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (pawan app data build)'})
                for attempt in range(4):
                    try:
                        tmp.seek(0)
                        tmp.truncate()
                        with urllib.request.urlopen(req, timeout=120) as r:
                            while True:
                                b = r.read(1 << 20)
                                if not b:
                                    break
                                tmp.write(b)
                        break
                    except OSError:
                        if attempt == 3:
                            raise
                        time.sleep(10 * (attempt + 1))
                tmp.flush()
                wav = A.audio(tmp.name)
        new, how, note = surah(wav, n, T[n - 1], rid)
        res['note'][str(n)] = note
        if new is None:
            res['left_out'][str(n)] = note
        else:
            res['t'][str(n)], res['how'][str(n)] = new, how
        with open(path + '.tmp', 'w') as fh:
            json.dump(res, fh, separators=(',', ':'))
        os.replace(path + '.tmp', path)
        print(rid, n, note, '%.0f s' % (time.time() - t0), flush=True)


if __name__ == '__main__':
    main()
