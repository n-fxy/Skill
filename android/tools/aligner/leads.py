"""Where the audio tafsir may pause each reciter early: as soon as his voice has ended, not at the end of his pause.

    python3 leads.py LEVELS_DIR ID...

The tafsir of an ayah stops the reciter where the next one starts, or at his stop after it ("c", stops.py): near the
end of his pause. With a reciter who pauses long (al-Husary: about 3 s between two ayahs), the listener waited
through all of it, and then for the clip, before the explanation came. Here, for every such stop, the end of his
voice before it is found in the recording (LEVELS_DIR/<id>/NNN.npy, as for stops.py): the player pauses him TAIL
after it, plays the explanation, and goes on from the stop itself, so the rest of the pause is not heard either.

Writes ../leads/<id>.json and "e" in www/data/rec/<id>.json: {surah: {ayah: ms before the stop after that ayah
(0: before ayah 1) where he is paused}}, only where that is at least MIN_LEAD; ReciteService and js/recite.js read it.
"""
import json
import os
import sys

import numpy as np

from stops import REC, voice

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '../leads')

DROP = 15        # dB: the pause before a stop is at least this far below his voice before it (else: no clear pause)
HALF = 0.5       # his voice ends where it falls below this share of the way from the pause up to his voice
TAIL = 250       # ms after that: the echo of the hall, a long vowel's fall
MIN_LEAD = 400   # ms: a shorter gain is not worth a seek
MAX_LEAD = 8000


def leads(lev, starts, stops):
    """{k: ms} for the stops after ayah k (start of ayah k + 1; 0 = before ayah 1) he can be paused before."""
    sm, _ = voice(lev)
    out = {}
    for k in range(len(starts)):
        s = stops.get(str(k), starts[k])
        if not s:
            continue        # he goes on into the next ayah: no stop there (or the file's start)
        f = min(s // 10, len(sm))
        if f < 120:
            continue
        deep = np.percentile(sm[f - 40:f], 30)             # the pause just before the stop
        loud = np.percentile(sm[max(0, f - 600):f - 40], 80)   # his voice in the seconds before it
        if loud - deep < DROP:
            continue
        on = sm[:f] > deep + HALF * (loud - deep)
        j = f - 1
        while j >= 0 and not on[j]:
            j -= 1
        if j < 0:
            continue
        lead = s - ((j + 1) * 10 + TAIL)
        if MIN_LEAD <= lead <= MAX_LEAD:
            out[k] = int(lead // 10 * 10)
    return out


def main():
    lev_dir = sys.argv[1]
    os.makedirs(OUT, exist_ok=True)
    for rid in sys.argv[2:]:
        rec = os.path.join(REC, rid + '.json')
        d = json.load(open(rec))
        res, n_stops, gained = {}, 0, []
        for n in range(1, 115):
            t = d['t'][n - 1]
            p = os.path.join(lev_dir, rid, '%03d.npy' % n)
            if not t or not os.path.exists(p):
                continue
            e = leads(np.load(p).astype(np.float32), t, d.get('c', {}).get(str(n), {}))
            n_stops += len(t)
            gained += list(e.values())
            if e:
                res[str(n)] = {str(k): v for k, v in sorted(e.items())}
        with open(os.path.join(OUT, rid + '.json'), 'w') as f:
            json.dump(res, f, separators=(',', ':'))
        d['e'] = res
        with open(rec, 'w') as f:
            json.dump(d, f, separators=(',', ':'))
        g = np.array(gained or [0])
        print('%s: paused early at %d of %d stops, by %.1f s on average (at most %.1f s)' % (
            rid, len(gained), n_stops, g.mean() / 1000, g.max() / 1000), flush=True)


if __name__ == '__main__':
    main()
