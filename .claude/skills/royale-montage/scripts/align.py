#!/usr/bin/env python3
"""Turn a narration script (or an SRT) into word timings for the subtitles.

  python3 align.py --audio work/voice.wav --text script.txt -o work/words.json
  python3 align.py --audio work/voice.wav --srt subs.srt     -o work/words.json
  python3 align.py --text script.txt --chunks chunks.json   -o work/words.json

Script markup:
  *word*   highlight the word (keyword colour + underline)
  |        force a subtitle break before the next word
  # ...    comment line (ignored)

Without a speech recogniser, timing comes from the audio itself: speech
segments are detected from the energy envelope, words are spread over voiced
time by length, and sentence ends are snapped to real pauses. Good enough for
word-by-word reveals; for exact timing give an SRT or chunk timings.
--chunks: JSON list of {"s": start, "e": end, "text": "..."} with known phrase
times (e.g. read off an existing video); words are spread inside each phrase.
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prep import speech_segments  # noqa: E402

TASHKEEL = re.compile(r"[ؐ-ًؚ-ٰٟۖ-ۭـ]")
SENT = tuple("،.؟?!:؛;")


def tokens(text):
    out = []
    brk = False
    for line in text.splitlines():
        if line.strip().startswith("#"):
            continue
        for tok in line.split():
            if tok == "|":
                brk = True
                continue
            k = 0
            if tok.startswith("*") or tok.endswith("*") or "*" in tok:
                k = 1
                tok = tok.replace("*", "")
            if not tok:
                continue
            out.append({"w": tok, "k": k, "br": brk})
            brk = False
    return out


def weight(w):
    core = TASHKEEL.sub("", w)
    core = re.sub(r"[^\w]", "", core)
    return max(1, len(core)) + 1.6


def spread(words, t0, t1, segs=None):
    """Distribute words over [t0, t1]; only voiced time counts if segs given."""
    if not words:
        return
    if segs:
        vs = [(max(a, t0), min(b, t1)) for a, b in segs if b > t0 and a < t1]
        vs = [(a, b) for a, b in vs if b - a > 0.02]
    else:
        vs = []
    if not vs:
        vs = [(t0, t1)]
    total_v = sum(b - a for a, b in vs)
    ws = [weight(w["w"]) for w in words]
    tw = sum(ws)

    def at(frac):
        target = frac * total_v
        acc = 0.0
        for a, b in vs:
            if acc + (b - a) >= target - 1e-9:
                return a + (target - acc)
            acc += b - a
        return vs[-1][1]

    c = 0.0
    for w, wt in zip(words, ws):
        s = at(c / tw)
        c += wt
        e = at(c / tw)
        w["s"], w["e"] = round(s, 3), round(max(s + 0.08, e - 0.02), 3)


def align_text(words, segs, pauses):
    if not segs:
        raise SystemExit("no speech detected in the audio")
    start, end = segs[0][0], segs[-1][1]
    spread(words, start, end, segs)
    # anchor sentence/phrase ends to the nearest real pause
    anchors = [(0, start)]
    used = set()
    for i, w in enumerate(words[:-1]):
        if w["w"].endswith(SENT):
            best, bd = None, 0.9
            for j, (pa, pb) in enumerate(pauses):
                d = abs(pa - w["e"])
                if d < bd and j not in used and pa > anchors[-1][1] + 0.2:
                    best, bd = j, d
            if best is not None:
                used.add(best)
                anchors.append((i + 1, pauses[best][1], pauses[best][0]))
    anchors.append((len(words), end))
    for k in range(len(anchors) - 1):
        i0 = anchors[k][0]
        t0 = anchors[k][1]
        i1 = anchors[k + 1][0]
        t1 = anchors[k + 1][2] if len(anchors[k + 1]) > 2 else anchors[k + 1][1]
        spread(words[i0:i1], t0, t1, segs)
    return words


def parse_srt(path):
    txt = open(path, encoding="utf-8-sig").read()
    blocks = re.split(r"\n\s*\n", txt.strip())
    out = []
    for b in blocks:
        lines = [l_ for l_ in b.strip().splitlines() if l_.strip()]
        for i, l_ in enumerate(lines):
            m = re.match(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", l_)
            if m:
                g = [int(x) for x in m.groups()]
                s = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
                e = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
                out.append({"s": s, "e": e, "text": " ".join(lines[i + 1:])})
                break
    return out


def from_chunks(chunks, segs=None):
    words = []
    for c in chunks:
        ws = tokens(c["text"])
        if ws:
            ws[0]["br"] = True
        spread(ws, float(c["s"]), float(c["e"]), segs)
        words += ws
    return words


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--audio")
    ap.add_argument("--text")
    ap.add_argument("--srt")
    ap.add_argument("--chunks")
    ap.add_argument("-o", "--out", required=True)
    a = ap.parse_args()
    segs, pauses = (speech_segments(a.audio) if a.audio else ([], []))
    if a.srt:
        words = from_chunks(parse_srt(a.srt), segs)
    elif a.chunks:
        words = from_chunks(json.load(open(a.chunks, encoding="utf-8")), segs)
    elif a.text:
        if not a.audio:
            ap.error("--text needs --audio")
        words = align_text(tokens(open(a.text, encoding="utf-8").read()), segs, pauses)
    else:
        ap.error("give --text, --srt or --chunks")
    for w in words:
        if not w.get("br"):
            w.pop("br", None)
    json.dump(words, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(f"{len(words)} words, {words[0]['s']:.2f}s -> {words[-1]['e']:.2f}s  -> {a.out}")


if __name__ == "__main__":
    main()
