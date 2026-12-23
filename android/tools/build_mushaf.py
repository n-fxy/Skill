#!/usr/bin/env python3
"""Mushaf pages for the reader: www/data/mushaf.json, the 604 pages of the Madinah mushaf, 15 lines each,
in the King Fahd Complex's Hafs text (the text of fonts/kfgqpc-hafs.ttf).

    python3 android/tools/build_mushaf.py CACHE_DIR

Fetches each page's words with their line from api.quran.com (into CACHE_DIR, once) and writes
  {"pages": [page, ...]}  page = [line, ...]  line = {"h": surah} (the surah's name), {"b": 1} (the basmala),
  or [[surah, ayah, "words"], ...] the words of each ayah on that line; an ayah's last piece ends with its number.
Lines no word is on are the name and basmala of the surah that starts after them. Where the print has them at the
foot of the page before (21 surahs), they open the surah's own page instead: that page has 16 lines, the one before
14 (or 15 and 13)."""
import json, os, sys, urllib.request

cache = sys.argv[1]
os.makedirs(cache, exist_ok=True)
URL = ('https://api.quran.com/api/v4/verses/by_page/%d?words=true&word_fields=text_qpc_hafs,line_number,page_number'
       '&per_page=50')


def page(p):
    f = os.path.join(cache, '%d.json' % p)
    if not os.path.exists(f) or not os.path.getsize(f):
        with urllib.request.urlopen(URL % p, timeout=60) as r, open(f, 'wb') as o:
            o.write(r.read())
    d = json.load(open(f, encoding='utf-8'))
    assert d['pagination']['total_pages'] == 1, p
    return d['verses']


lines, starts = {}, {}  # (page, line) -> [[s, a, [words]]]; surah -> (page, line) of its first word
for p in range(1, 605):
    for v in page(p):
        s, a = map(int, v['verse_key'].split(':'))
        for w in v['words']:
            at = (p, w['line_number'])  # the words' own page_number is wrong for a few (5:77, 83:5); pages end on an ayah
            if a == 1 and w['position'] == 1:
                starts[s] = at
            segs = lines.setdefault(at, [])
            if not segs or segs[-1][:2] != [s, a]:
                segs.append([s, a, []])
            segs[-1][2].append(w['text_qpc_hafs'])

out = [[None] * (8 if p < 3 else 15) for p in range(1, 605)]
for (p, l), segs in lines.items():
    out[p - 1][l - 1] = [[s, a, ' '.join(t)] for s, a, t in segs]
moved = 0
# each surah's name (and basmala) on the line(s) before its first word; the last surah first, as a name put at the
# top of a page moves the lines after it
for s, (p, l) in sorted(starts.items(), reverse=True):
    heads = [{'h': s}] + ([{'b': 1}] if s not in (1, 9) else [])
    if l - 1 >= len(heads):
        assert all(x is None for x in out[p - 1][l - 1 - len(heads):l - 1]), s
        out[p - 1][l - 1 - len(heads):l - 1] = heads
    else:  # the print begins it at the foot of the page before; here it opens its own page, so the surah shows its name
        assert all(x is None for x in out[p - 1][:l - 1] + out[p - 2][15 - len(heads) + l - 1:]), s
        out[p - 1][:l - 1] = heads
        moved += 1
out = [pg[:max(i for i, x in enumerate(pg) if x is not None) + 1] for pg in out]  # the lines a moved name left

missing = [(p + 1, i + 1) for p, pg in enumerate(out) for i, x in enumerate(pg) if x is None]
assert not missing, missing
assert sum(1 for pg in out for ln in pg if isinstance(ln, dict) and 'h' in ln) == 114
ends = sum(1 for pg in out for ln in pg if isinstance(ln, list) for s, a, t in ln if t.split()[-1].isdigit())
assert ends == 6236, ends
dst = os.path.join(os.path.dirname(__file__), '../app/src/main/assets/www/data/mushaf.json')
with open(dst, 'w', encoding='utf-8') as f:
    json.dump({'pages': out}, f, ensure_ascii=False, separators=(',', ':'))
print('pages', len(out), 'names moved to their own page', moved, 'bytes', os.path.getsize(dst))
