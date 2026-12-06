"""Ayah starts by forced alignment: the surah's text (romanised) against the recording, with the MMS aligner
(torchaudio's MMS_FA, a wav2vec2 model trained on 1100 languages; pip install torch torchaudio uroman).

    python3 align.py AUDIO_DIR OUT_DIR SURAH [SURAH ...]     AUDIO_DIR/NNN.mp3 -> OUT_DIR/NNN.json
        {"t": [start ms of each ayah's first word], "sc": [how sure, 0..1, each ayah],
         "pre": [[start ms, how sure] of each word before ayah 1: the isti'adha, then the basmala]}

THREADS=n sets the CPU threads (4), BF16=1 runs the model in bfloat16 (twice as fast, a little less sure),
QINT8=1 with 8-bit linear layers (1.7 times as fast, the same results).
A run that is stopped goes on where it was: the model's output so far is kept in OUT_DIR/NNN.json.em.
STOP_AT=t (seconds since 1970) stops it at that time, keeping that output, so that a run fits a time limit.

The basmala (not in the surah's text, except al-Fatiha's first ayah) and an isti'adha may come first: they are
put in front of the text as words of their own, optional (a star token absorbs what is not there). The surah is
also aligned without them, and that is kept when its first ayah is clearly surer (a recording that starts straight
with ayah 1: the words in front otherwise take its first words).
A long surah is aligned a few minutes at a time: the aligner keeps a table of (frames x tokens).
"""
import json
import os
import re
import subprocess
import sys
import time

import numpy as np
import torch
import torchaudio
import uroman as ur

WWW = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../app/src/main/assets/www')
torch.set_num_threads(int(os.environ.get('THREADS', '4')))
BF16 = os.environ.get('BF16') == '1'
bundle = torchaudio.pipelines.MMS_FA
model = bundle.get_model(with_star=True).eval()
if os.environ.get('QINT8') == '1':
    # the linear layers in 8-bit integers: about 1.7 times as fast on a CPU, the same best token in every frame
    model = torch.ao.quantization.quantize_dynamic(model, {torch.nn.Linear}, dtype=torch.qint8)
DICT = bundle.get_dict(star='*')
STAR = DICT['*']
UR = ur.Uroman()
BASMALA = 'بسم الله الرحمن الرحيم'
ISTI = 'اعوذ بالله من الشيطان الرجيم'
LIMIT = float(os.environ.get('LIMIT', '8e8'))           # frames x states the aligner may take in one go (a byte each)
BLOCK = 9000           # frames (3 minutes) of text a window holds, when it must be windowed
FRAME_MS = 20
STOP_AT = float(os.environ.get('STOP_AT', 'inf'))


class Stopped(Exception):
    pass


def plain(s):
    """Letters only: no vowel signs, small high letters or pause marks; alef wasla as alef."""
    s = s.replace('\u0671', '\u0627')
    s = re.sub('[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u08d3-\u08ff]', '', s)
    s = re.sub('[^\u0621-\u064a ]', ' ', s)
    return re.sub(' +', ' ', s).strip()


def roman(word):
    r = UR.romanize_string(word).lower()
    r = ''.join(ch for ch in r if ch in DICT and ch != '*')
    return r or 'a'


def audio(path):
    p = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', '16000',
                        '-f', 's16le', '-'], stdout=subprocess.PIPE, check=True)
    return torch.from_numpy(np.frombuffer(p.stdout, np.int16).astype(np.float32) / 32768)


def emissions(wav, keep=None):
    """Log-probabilities per 20 ms frame, in 30 s pieces with 1 s overlap.
    keep: a file the pieces done so far are saved to (every 10 pieces, and at the end), so that a stopped run goes on
    from there."""
    sr = 16000
    step, over = 30 * sr, sr
    outs = []
    if keep and os.path.exists(keep):
        outs = torch.load(keep)
    had = len(outs)
    with torch.inference_mode():
        for s in range(len(outs) * step, len(wav), step):
            stop = time.time() > STOP_AT
            if keep and outs and (len(outs) % 10 == 0 or stop):
                torch.save(outs, keep + '.tmp')
                os.replace(keep + '.tmp', keep)
            if stop:
                raise Stopped('stopped at %d s of %d' % (s // sr, len(wav) // sr))
            a = max(0, s - over)
            b = min(len(wav), s + step + over)
            if BF16:
                with torch.autocast('cpu', dtype=torch.bfloat16):
                    e, _ = model(wav[a:b].unsqueeze(0))
                e = e[0].float()
            else:
                e, _ = model(wav[a:b].unsqueeze(0))
                e = e[0]
            f0 = (s - a) // 320
            f1 = f0 + (min(len(wav), s + step) - s) // 320
            outs.append(e[f0:f1])
    if keep and len(outs) > had:
        torch.save(outs, keep + '.tmp')                 # all of it, should the alignment after it fail
        os.replace(keep + '.tmp', keep)
    return torch.cat(outs)


def align_words(em, words):
    """Each word's first frame and how sure the aligner is of it (its letters' mean probability)."""
    toks, word_of = [], []
    for wi, w in enumerate(words):
        toks.append(STAR); word_of.append(-1)
        for ch in w:
            toks.append(DICT[ch]); word_of.append(wi)
    toks.append(STAR); word_of.append(-1)
    targets = torch.tensor([toks], dtype=torch.int32)
    ali, scores = torchaudio.functional.forced_align(em.unsqueeze(0), targets, blank=0)
    spans = torchaudio.functional.merge_tokens(ali[0], scores[0].exp())
    assert len(spans) == len(toks), (len(spans), len(toks))
    start = [None] * len(words)
    sc = [[] for _ in words]
    for sp, wi in zip(spans, word_of):
        if wi >= 0:
            if start[wi] is None:
                start[wi] = sp.start
            sc[wi].append(float(sp.score))
    return start, [float(np.mean(x)) for x in sc]


def ntok(words):
    return sum(len(w) + 1 for w in words) + 1


def align(path, n, keep=None):
    return align_wav(audio(path), n, keep)


def align_wav(wav, n, keep=None):
    em = emissions(wav, keep)
    r = align_em(em, n, True)
    if not r['windowed']:
        # in a recording that starts straight with ayah 1 the isti'adha and basmala, which are not there, can take
        # its first words (ad-Duha's first two ayahs squeezed into half a second); the words before ayah 1 stay as
        # found with them (the isti'adha's, for "isti" in post.py)
        r2 = align_em(em, n, False)
        if r2['sc'][0] > r['sc'][0] + 0.2:
            r = dict(r2, pre=r['pre'])
    r.pop('windowed')
    return r


def align_em(em, n, with_pre):
    ayahs = json.load(open(WWW + '/data/q/%d.json' % n))['a']
    words, owner = [], []           # owner: the ayah of each word (0 = what comes before ayah 1)
    pre = ([ISTI] + ([BASMALA] if n not in (1, 9) else [])) if with_pre else []
    for p in pre:
        for w in p.split():
            words.append(roman(w)); owner.append(0)
    for i, a in enumerate(ayahs, 1):
        for w in plain(a).split():
            words.append(roman(w)); owner.append(i)
    owner = np.array(owner)
    T = len(em)
    windowed = T * (2 * ntok(words) + 1) > LIMIT
    if not windowed:
        start, sc = align_words(em, words)
    else:
        start, sc = [None] * len(words), [0.0] * len(words)
        rate = T / ntok(words)                  # frames a token, pauses included
        first = {a: int(np.flatnonzero(owner == a)[0]) for a in range(len(ayahs) + 1)}
        a0, pos = 0, 0                          # the window starts with ayah a0, around frame pos
        while True:
            a1, est = a0, 0.0                   # ayahs a0..a1-1 in this window
            while a1 <= len(ayahs) and (est < BLOCK or a1 - a0 < 3):
                ws = words[first[a1]:first[a1 + 1]] if a1 < len(ayahs) else words[first[a1]:]
                est += ntok(ws) * rate
                a1 += 1
            last = a1 > len(ayahs)
            w0, w1 = first[a0], (len(words) if last else first[a1])
            f0 = max(0, pos - 150)
            f1 = T if last else min(T, pos + int(2 * est) + 1500)
            need = 2 * ntok(words[w0:w1])           # frames the aligner needs at least for these words
            if f1 - f0 < need:
                if f1 < need:
                    raise ValueError('the recording is too short for the text')
                f0 = f1 - need                      # (the window before went too far)
            st, s = align_words(em[f0:f1], words[w0:w1])
            keep = a1 if last else a1 - (1 if a1 - a0 <= 3 else 2)
            wk = len(words) if last else first[keep]
            for k in range(w0, wk):
                start[k], sc[k] = st[k - w0] + f0, s[k - w0]
            if last:
                break
            done = start[wk - 1] - start[w0]
            if done > 0:
                rate = 0.5 * rate + 0.5 * done / ntok(words[w0:wk])
            a0, pos = keep, st[wk - w0] + f0
            print('  window to ayah %d (%.0f s)' % (keep, pos * FRAME_MS / 1000), flush=True)
    t = [int(start[first_w] * FRAME_MS) for first_w in (int(np.flatnonzero(owner == i)[0]) for i in range(1, len(ayahs) + 1))]
    sure = [round(float(np.mean([sc[k] for k in np.flatnonzero(owner == i)])), 3) for i in range(1, len(ayahs) + 1)]
    pre_out = [[int(start[k] * FRAME_MS), round(sc[k], 3)] for k in np.flatnonzero(owner == 0)]
    return {'t': t, 'sc': sure, 'pre': pre_out, 'windowed': windowed}


if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]
    os.makedirs(dst, exist_ok=True)
    for n in map(int, sys.argv[3:]):
        f = os.path.join(dst, '%03d.json' % n)
        if os.path.exists(f):
            continue
        t0 = time.time()
        try:
            r = align(os.path.join(src, '%03d.mp3' % n), n, f + '.em')
        except Stopped as e:
            print(n, e, flush=True)
            break
        json.dump(r, open(f + '.tmp', 'w'))
        os.replace(f + '.tmp', f)
        if os.path.exists(f + '.em'):
            os.remove(f + '.em')
        print(n, 'done in %.0f s' % (time.time() - t0), flush=True)
