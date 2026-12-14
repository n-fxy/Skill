"""Cut Mamosta Tahsin's explanations out of the lessons, one file per ayah (or group).

    python3 cut.py SURAH [SURAH ...]

Reads groups/N.json (attrib.py) and writes out/tafsir/NNN/<key>.m4a plus out/info/N.json (what was cut, how
long he speaks in each). Each piece starts after Minshawi's last sound has died away and ends just before
Minshawi starts again; the pieces of one key are joined. The level is evened out per lesson.
"""
import json
import os
import subprocess
import sys

import numpy as np

SR, HOP = 16000, 160
OUT = 'out'
TARGET = -18.0          # dBFS, the mean level of his speech: about that of the reciters


def levels(path):
    """dB RMS per 10 ms frame, cached."""
    cache = 'levels/' + os.path.basename(path) + '.npy'
    if os.path.exists(cache):
        return np.load(cache)
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'],
                         stdout=subprocess.PIPE)
    out, rest = [], np.zeros(0, np.float32)
    while True:
        raw = p.stdout.read(SR * 2 * 60)
        if not raw:
            break
        x = np.concatenate([rest, np.frombuffer(raw, np.int16).astype(np.float32) / 32768])
        n = len(x) // HOP
        out.append(10 * np.log10((x[:n * HOP].reshape(n, HOP) ** 2).mean(1) + 1e-10))
        rest = x[n * HOP:]
    p.wait()
    lev = np.concatenate(out).astype(np.float32)
    os.makedirs('levels', exist_ok=True)
    np.save(cache, lev)
    return lev


def runs(mask, n):
    """Start of every run of at least n True frames."""
    m = np.convolve(mask.astype(np.int8), np.ones(n, np.int8), 'valid') == n
    return np.flatnonzero(m & ~np.concatenate([[False], m[:-1]]))


def trim(lev, thr, s, e, at_file_start, at_file_end):
    """Frames [a, b) of his speech inside lesson frames [s, e)."""
    s, e = int(s), int(min(e, len(lev)))
    voiced = lev > thr
    if at_file_start:
        on = runs(voiced[s:e], 5)
        a = s + (int(on[0]) - 8 if len(on) else 0)
    else:
        # Minshawi's last sound (and the hall's echo) first: wait for a pause, then for the voice
        sil = runs(~voiced[s:min(e, s + 200)], 15)
        base = s + (int(sil[0]) if len(sil) else 40)
        on = runs(voiced[base:e], 5)
        a = base + (int(on[0]) - 8 if len(on) else 0)
    a = max(s, a)
    seg = voiced[a:e]
    on = runs(seg, 5)
    if not len(on):
        return a, a
    last = a + int(on[-1]) + 5
    while last < e and voiced[last]:
        last += 1
    b = min(e if at_file_end else e - 5, last + (30 if at_file_end else 12))
    return a, max(a, b)


def main(surahs):
    os.makedirs(OUT + '/info', exist_ok=True)
    for n in surahs:
        g = json.load(open('groups/%d.json' % n))
        lev = [levels(p) for p in g['lessons']]
        thr, gain = [], []
        for L in lev:
            t = float(np.percentile(L, 95)) - 30
            thr.append(t)
            v = L[L > t]
            speech = 10 * np.log10(np.mean(10 ** (v / 10)))
            gain.append(TARGET - speech)
        d = '%s/tafsir/%03d' % (OUT, n)
        os.makedirs(d, exist_ok=True)
        info = []
        for c in g['clips']:
            pieces = []
            for li, s, e in c['parts']:
                s, e = int(round(s * 100)), int(round(e * 100))
                at_start = s == 0
                at_end = e >= len(lev[li]) - 1
                if g.get('exact'):          # cut by ear already (al-Fatiha)
                    a, b = s - 8, e + 12
                else:
                    a, b = trim(lev[li], thr[li], s, e, at_start, at_end)
                if b - a >= 30:
                    pieces.append((li, a, b, int((lev[li][a:b] > thr[li]).sum())))
            rec = {'k': c['k'], 'from': c['from'], 'to': c['to'],
                   'pieces': [[li, a / 100, b / 100] for li, a, b, _ in pieces],
                   'dur': sum(b - a for _, a, b, _ in pieces) / 100,
                   'voiced': sum(v for *_, v in pieces) / 100}
            info.append(rec)
            if not pieces:
                continue
            args = ['ffmpeg', '-v', 'error', '-y']
            fl = []
            for i, (li, a, b, _) in enumerate(pieces):
                a0, dur = a / 100, (b - a) / 100
                args += ['-ss', '%.2f' % a0, '-t', '%.2f' % dur, '-i', g['lessons'][li]]
                fl.append('[%d:a]aformat=channel_layouts=mono,volume=%.2fdB,afade=t=in:d=0.04,'
                          'afade=t=out:st=%.2f:d=0.08[p%d]' % (i, gain[li], max(0, dur - 0.08), i))
            fl.append(''.join('[p%d]' % i for i in range(len(pieces))) +
                      'concat=n=%d:v=0:a=1,alimiter=limit=0.95:level=false[o]' % len(pieces))
            args += ['-filter_complex', ';'.join(fl), '-map', '[o]', '-ar', '22050', '-ac', '1',
                     '-c:a', 'aac', '-b:a', '32k', '-movflags', '+faststart', '-map_metadata', '-1',
                     '%s/%s.m4a' % (d, c['k'])]
            subprocess.run(args, check=True)
            rec['bytes'] = os.path.getsize('%s/%s.m4a' % (d, c['k']))
        json.dump({'surah': n, 'clips': info, 'flags': g['flags']}, open('%s/info/%d.json' % (OUT, n), 'w'),
                  ensure_ascii=False)
        print('done', n, len(info), flush=True)


if __name__ == '__main__':
    main([int(x) for x in sys.argv[1:]])
