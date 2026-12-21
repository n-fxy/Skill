"""Where the audio tafsir may stop each reciter: only where he stops himself.

    python3 stops.py LEVELS_DIR ID...

The tafsir of an ayah plays when the reciter gets to the start of the next one (www/data/rec/<id>.json "t"). Where he
joins two ayahs without a pause, stopping him there cut him off in the flow, and the listener heard the first sound of
the next ayah before the explanation. Here every ayah end is looked at in the recording (LEVELS_DIR/<id>/NNN.npy: the
dB of each 10 ms, as post.levels gives them):

- a clear pause there (at least MIN_PAUSE long, falling to near the recording's silence, around the next ayah's
  start, or ending a moment before it with only a breath between): the tafsir stops him in it (where the start is,
  when that is well inside it; else just before its end, half the pause, at most 0.25 s, before the sound);
- none: he goes on into the next ayah, and the tafsir of this one waits for the next place he does stop, where the
  explanations of the ayahs since play one after the other.

A stop that, after all that, lies inside a sound that began after a clear pause (the next ayah's first syllable: its
start was found a little late, as with al-Minshawi's "inna" whose nasal the aligner did not take) moves to just
before that sound (onset()).

Before ayah 1 (the reciter's basmala, after which Mamosta Tahsin says his) the same: with no pause there, his basmala
comes first, before the reciter's (al-Fatiha's starts were checked by ear, and are kept).

Writes ../stops/<id>.json: {surah: {ayah: ms where the tafsir after that ayah stops the reciter, or 0 where he
does not stop}}, only where that is not the next ayah's start, and puts it in www/data/rec/<id>.json as "c" (as
build_reciters.py does), which ReciteService and js/recite.js read.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REC = os.path.join(HERE, '../../app/src/main/assets/www/data/rec')
OUT = os.path.join(HERE, '../stops')

MIN_PAUSE = 15       # frames (10 ms): a shorter gap is a breath between two words, or a consonant
QUIET = 0.3          # ... and in a stop the sound falls (most of it) to near the recording's silence (as it is in
                     # his long pauses): at most this share of the way from there to his voice (a soft consonant or
                     # a nasal hum between two ayahs he joins is "9 dB down" too, but not this far)
BEFORE = 60          # a stop may end this long before the next ayah's start, with only a breath after it
AFTER = 5            # ... or start at most this long after it (the start is just before the first sound)
BREATH = 0.55        # a breath: at most this share of the way from silence to voice
# A short or shallow dip right at the start (a quick stop in a hall's echo, or two ayahs joined through a soft sound)
# is used only where he would otherwise go on through more than LONG_RUN ayah ends without a clear stop.
WEAK_PAUSE, WEAK_QUIET, LONG_RUN = 10, 0.55, 2
MOVE = 2             # frames: a stop this close to the start is the start
DOWN = 6             # dB below the voice around it: a dip that may be a pause (QUIET decides)


def voice(lev):
    """How loud the voice is around each frame (as post.pauses measures it)."""
    sm = np.convolve(lev, np.ones(5) / 5, 'same')
    B = 50
    nb = (len(sm) + B - 1) // B
    pad = np.concatenate([sm, np.full(nb * B - len(sm), sm[-1])]).reshape(nb, B)
    blk = np.percentile(pad, 80, axis=1)
    ref = np.repeat(np.array([blk[max(0, i - 3):i + 4].max() for i in range(nb)]), B)[:len(sm)]
    return sm, ref


def gaps(lev, down=DOWN):
    """(first, end) frames of each dip at least `down` dB below the voice around it, as post.pauses (which takes
    9 dB: some recordings are pressed into 10 dB from silence to voice, and their pauses are only 8 dB down)."""
    sm, ref = voice(lev)
    v = (sm >= ref - down) & (sm > np.percentile(sm, 95) - 35)
    e = np.flatnonzero(np.diff(np.concatenate([[0], (~v).astype(np.int8), [0]])))
    return [(a, b) for a, b in zip(e[::2], e[1::2]) if b - a >= 8]


def silence(lev, P):
    """The recording's level in its long pauses (not its quietest frames: some files start with digital silence)."""
    long = [np.percentile(lev[a:b], 25) for a, b in P if b - a >= 30]
    return float(np.median(long)) if len(long) >= 3 else float(np.percentile(lev, 3))


def decide(lev, t, first=1):
    """{k: ms or 0} for the boundaries k (the tafsir after ayah k, at the start of ayah k + 1; 0 = before ayah 1)
    whose stop is not t[k]."""
    P = gaps(lev)
    sm, _ = voice(lev)
    floor = silence(lev, P)
    span = max(6.0, np.percentile(lev, 95) - floor)
    clear, weak = {}, {}
    for k in range(first, len(t)):
        f = t[k] // 10
        for a, b in P:
            if b < f - BEFORE or a > f + AFTER:
                continue
            q = (np.percentile(lev[a:b], 25) - floor) / span
            if b - a >= MIN_PAUSE and q <= QUIET:
                if b < f and (sm[b:f + 1].max() - floor) / span > BREATH:
                    continue            # ended before the start, and more than a breath came after it
                # the one ending nearest the start
                if k not in clear or abs(b - f) < abs(clear[k][1] - f):
                    clear[k] = (a, b)
            elif b - a >= WEAK_PAUSE and q <= WEAK_QUIET and a <= f - 3 and b >= f + 3:
                weak[k] = (a, b)
    # where he goes on long without a clear stop, the last dip before it gets too long breaks it up
    run, last = 0, None
    for k in range(max(1, first), len(t)):
        if k in clear:
            run, last = 0, None
            continue
        run += 1
        if k in weak:
            last = k
        if run > LONG_RUN and last is not None:
            clear[last] = weak[last]
            run, last = k - last, None
    out = {}
    for k in range(first, len(t)):
        f = t[k] // 10
        if k not in clear:
            out[k] = 0
            continue
        a, b = clear[k]
        if a + 5 <= f - 3 and f + 8 <= b:
            continue                    # the start is well inside the pause already
        s = b - min(25, (b - a) // 2)
        if a <= f - 3 < b - 5 and s > f:
            s = f                       # the start is in the pause already; never after it
        if abs(s - f) > MOVE:
            out[k] = int(s) * 10
    for k in range(first, len(t)):
        s = out.get(k, t[k])
        r = onset(sm, s // 10) if s else None
        if r is not None:
            out[k] = int(r) * 10
    return out


ONSET = 12          # frames: a stop this far into a sound or more...
ONSET_GAP = 30      # ... with at least this long a quiet before the sound, goes back to just before it
ONSET_MAX = 100     # (further in, it is not the next ayah's first syllable: left as it is)


def onset(sm, f):
    """The frame just before the sound f lies in, when f is ONSET or more into one that began after a clear pause."""
    if f < 160 or f + 60 > len(sm):
        return None
    lo = np.percentile(sm[f - 150:f + 50], 10)
    hi = np.percentile(sm[max(0, f - 600):f + 600], 80)
    if hi - lo < 12:
        return None
    on = sm > lo + 0.5 * (hi - lo)
    r = f
    while r > f - ONSET_MAX and on[r - 1]:
        r -= 1
    if not ONSET <= f - r < ONSET_MAX:
        return None
    g = r
    while g > r - ONSET_GAP and not on[g - 1]:
        g -= 1
    return r - 5 if r - g >= ONSET_GAP else None


def main():
    lev_dir = sys.argv[1]
    os.makedirs(OUT, exist_ok=True)
    for rid in sys.argv[2:]:
        T = json.load(open(os.path.join(REC, rid + '.json')))['t']
        res, n_all, n_moved, n_joined = {}, 0, 0, 0
        for n in range(1, 115):
            t = T[n - 1]
            p = os.path.join(lev_dir, rid, '%03d.npy' % n)
            if not t or not os.path.exists(p):
                continue
            lev = np.load(p).astype(np.float32)
            d = decide(lev, t, first=1 if n in (1, 9) or t[0] <= 300 else 0)   # (no basmala in 9; 1's checked by ear)
            n_all += len(t) - 1
            n_joined += sum(1 for v in d.values() if v == 0)
            n_moved += sum(1 for v in d.values() if v)
            if d:
                res[str(n)] = {str(k): v for k, v in sorted(d.items())}
        with open(os.path.join(OUT, rid + '.json'), 'w') as f:
            json.dump(res, f, separators=(',', ':'))
        # and in the app's data now (build_reciters.py puts it there too)
        rec = os.path.join(REC, rid + '.json')
        d = json.load(open(rec))
        d['c'] = res
        with open(rec, 'w') as f:
            json.dump(d, f, separators=(',', ':'))
        print('%s: %d ayah ends, %d stopped a little away from the start, %d without a stop (%.1f%%)' % (
            rid, n_all, n_moved, n_joined, 100 * n_joined / max(1, n_all)), flush=True)


if __name__ == '__main__':
    main()
