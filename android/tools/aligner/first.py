"""The first ayah starts again, from the opening of the recording only: for the surahs that start with separate
letters (alif-lam-mim, said by their names), and for recordings that start straight with ayah 1 (no basmala).

    python3 first.py ID SURAH [SURAH ...]   (AUDIO=dir with NNN.mp3; a surah not there: the first 2.5 MB of its
                                            file is fetched; DRY=1 only prints)

The isti'adha and the basmala (each when heard before ayah 2: "shaytan", "bismillah") and the first ayahs (about 20 s of them,
by the starts the app has now) are aligned with the recording up to a few seconds after them. A surah that does not
start with letters and has its basmala is left as it is (the whole surah was aligned with it). Ayah 1's start, and
the start after an ayah that is only letters, move to what is found (into the pause before it, as post.py does)
when the aligner is sure of them (of the ayah after it, for an ayah that is only letters), and the ayahs after them
are found within 1.5 s of where the app has them (else the opening is not what it seems). They are written into
../timings/ID.json; then build_reciters.py (or merging them into www/data/rec/ID.json) puts them in the app.
"""
import json
import os
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..'))
import align as A  # noqa: E402
import post  # noqa: E402
import build_reciters as B  # noqa: E402

UA = {'User-Agent': 'Mozilla/5.0 (pawan app data build)'}
SURE = 0.3          # the least sureness of an ayah's words for its start to be taken


def fetch(rid, n, dst):
    """The first 2.5 MB of the surah's file (about 100 s at 192 kb/s; ffmpeg decodes what is there), or BYTES."""
    folder = dict((k, f) for k, _, f in B.RECITERS)[rid]
    if folder.startswith('https://archive.org/download/'):
        item = folder.rsplit('/', 1)[1]
        meta = json.load(urllib.request.urlopen(urllib.request.Request(
            'https://archive.org/metadata/' + item, headers=UA), timeout=60))
        name = [f['name'] for f in meta['files'] if f['name'].startswith('%03d' % n) and f['name'].endswith('.mp3')][0]
        url = folder + '/' + urllib.parse.quote(name)
    else:
        base = folder if folder.startswith('https://') else 'https://cdn.mp3quran.net/audio/' + folder
        url = '%s/%03d.mp3' % (base, n)
    req = urllib.request.Request(url, headers=dict(UA, Range='bytes=0-%d' % int(os.environ.get('BYTES', 2500000))))
    with urllib.request.urlopen(req, timeout=120) as r, open(dst, 'wb') as f:
        f.write(r.read())


def letters_only(n, i):
    """Whether ayah i is only separate letters (its words all said by their names)."""
    text = json.load(open(A.WWW + '/data/q/%d.json' % n))['a'][i - 1]
    w = A.plain(text).split()
    return len(w) == 1 and ((i == 1 and A.OPENING.get(n) == w[0]) or (n == 42 and i == 2))


def main():
    rid = sys.argv[1]
    rec = json.load(open(os.path.join(A.WWW, 'data/rec/%s.json' % rid)))
    tpath = os.path.join(HERE, '../timings/%s.json' % rid)
    comp = json.load(open(tpath)) if os.path.exists(tpath) else {'t': {}, 'isti': [], 'left_out': {}}
    tmp = tempfile.mkdtemp()
    for n in map(int, sys.argv[2:]):
        cur = comp['t'].get(str(n)) or rec['t'][n - 1]
        if not cur:
            print(rid, n, 'no starts'); continue
        src = os.path.join(os.environ.get('AUDIO', tmp), '%03d.mp3' % n)
        if not os.path.exists(src):
            src = os.path.join(tmp, '%03d.mp3' % n)
            fetch(rid, n, src)
        wav = A.audio(src)
        # the first ayahs: about 20 s of them, at least the one after the letters
        k = 1
        while k < len(cur) and (cur[k] - cur[0] < 20000 or k < 2 + (n == 42)):
            k += 1
        end = len(wav) if k >= len(cur) else min(len(wav), int((cur[k] / 1000 + 4) * 16000))
        em = A.emissions(wav[:end])
        ayahs = json.load(open(A.WWW + '/data/q/%d.json' % n))['a']
        # the words before ayah 1 that are heard before ayah 2: the isti'adha ("shaytan") and the basmala ("bismillah")
        upto = em[:int(min(cur[1] if len(cur) > 1 else 1e9, end / 16) / A.FRAME_MS)]
        pre = A.opening_said(upto, n)
        with_pre = A.BASMALA in pre
        if with_pre and n not in A.OPENING and n != 42:
            print(rid, n, 'basmala, kept', flush=True); continue
        words, owner = [], []
        for p in pre:
            for w in p.split():
                words.append(A.roman(w)); owner.append(0)
        for i in range(1, k + 1):
            for w in A.ayah_words(n, i, ayahs[i - 1]):
                words.append(w); owner.append(i)
        start, sc = A.align_words(em, words)
        owner = np.array(owner)
        st = [int(start[int(np.flatnonzero(owner == i)[0])] * A.FRAME_MS) for i in range(1, k + 1)]
        sure = [float(np.mean([sc[j] for j in np.flatnonzero(owner == i)])) for i in range(1, k + 1)]
        lev = post.levels(src)
        if src.startswith(tmp):
            os.remove(src)
        snapped = post.snap(st, post.pauses(lev))
        new = list(cur)
        moved = []
        # the ayahs after these must be found where the app has them: else the opening is not what the alignment
        # takes it for (a surah said twice, something before it the model does not hear) and is left as it is
        movable = [i for i in range(1, k + 1) if i == 1 or letters_only(n, i - 1) or (n == 42 and i == 3)]
        others = [i for i in range(1, k + 1) if i not in movable][:2]
        off = [abs(snapped[i - 1] - cur[i - 1]) for i in others]
        if any(d > 1500 for d in off):
            print(rid, n, 'disagrees, kept', ' '.join('%d: %.2f/%.2f' % (i, cur[i - 1] / 1000, snapped[i - 1] / 1000)
                                                      for i in others), flush=True)
            continue
        def words_after_sure(i):
            # the first ayah after i that is not only letters (ash-Shura: "ha mim", then "'ayn sin qaf")
            j = i + 1
            while j <= k and letters_only(n, j):
                j += 1
            return j <= k and sure[j - 1] >= SURE

        for i in movable:
            # an ayah that is only letters is drawn out ("taaa haaa") and the model is never sure of it: it starts
            # where the words before it end (the basmala, or the start of the recording), so the words after it are
            # what has to be sure
            if sure[i - 1] >= SURE or (letters_only(n, i) and words_after_sure(i)):
                new[i - 1] = snapped[i - 1]
                moved.append(i)
        if any(b <= a for a, b in zip(new, new[1:])):
            print(rid, n, 'out of order, kept', new[:4]); continue
        comp['t'][str(n)] = new
        print(rid, n, ('isti\'adha+' if A.ISTI in pre else '') + ('basmala' if with_pre else 'no basmala'), ' '.join(
            '%d: %.2f->%.2f (%.2f)' % (i, cur[i - 1] / 1000, new[i - 1] / 1000, sure[i - 1]) for i in moved) or 'unsure',
            flush=True)
        if not os.environ.get('DRY'):
            json.dump(comp, open(tpath + '.tmp', 'w'), separators=(',', ':'))
            os.replace(tpath + '.tmp', tpath)


if __name__ == '__main__':
    main()
