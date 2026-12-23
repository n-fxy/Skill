#!/usr/bin/env python3
"""Rebuild app/src/main/assets/www/data/ from the original sources.

Sources (downloaded into the folder given as argv[1]):
  uthmani.json   https://api.alquran.cloud/v1/quran/quran-uthmani   (Tanzil Uthmani text)
  meta.json      https://api.alquran.cloud/v1/meta

The explanation under the ayahs, Tafsira Sanahi, is added by build_sanahi.py; this script keeps it.

Usage: python3 -I tools/build_quran_data.py /path/to/downloads
"""
import json
import re
import sys
from pathlib import Path

SRC = Path(sys.argv[1])
OUT = Path(__file__).resolve().parent.parent / 'app/src/main/assets/www/data'
(OUT / 'q').mkdir(parents=True, exist_ok=True)

U = json.load(open(SRC / 'uthmani.json'))['data']['surahs']
M = json.load(open(SRC / 'meta.json'))['data']

HARAKAT = re.compile('[ؐ-ًؚ-ٰٟۖ-ۭ࣓-ࣿ]')


def bare(t):
    return HARAKAT.sub('', t).replace('ٱ', 'ا')


BASMALA = bare(U[0]['ayahs'][0]['text'].lstrip('﻿')).replace(' ', '')


for s in U:
    n = s['number']
    ar = []
    for a in s['ayahs']:
        t = a['text'].lstrip('﻿').strip()
        if a['numberInSurah'] == 1 and n not in (1, 9):
            w = t.split(' ')
            assert bare(' '.join(w[:4])).replace(' ', '') == BASMALA, n
            t = ' '.join(w[4:])  # the basmala is shown as a header instead
        ar.append(t)
    data = {'n': n, 'a': ar,
            'juz': [a['juz'] for a in s['ayahs']],
            'sajda': [i + 1 for i, a in enumerate(s['ayahs']) if a['sajda']]}
    old = OUT / f'q/{n}.json'
    if old.exists():  # Tafsira Sanahi comes from build_sanahi.py: keep it
        prev = json.load(open(old))
        data.update({k: prev[k] for k in ('t4', 'g4', 'i4') if k in prev})
    json.dump(data, open(OUT / f'q/{n}.json', 'w'), ensure_ascii=False, separators=(',', ':'))

# names the source gives with a vowel missing (58, 60) or a stray tatweel (5)
NAME_FIX = {5: 'المَائِدَةِ', 58: 'المُجَادِلَةِ', 60: 'المُمۡتَحِنَةِ'}
index = {
    'surahs': [{'n': r['number'], 'ar': NAME_FIX.get(r['number']) or r['name'].replace('سُورَةُ ', '').strip(), 'en': r['englishName'],
                'c': r['numberOfAyahs'], 't': 'm' if r['revelationType'] == 'Meccan' else 'd',
                'p': U[r['number'] - 1]['ayahs'][0]['page']} for r in M['surahs']['references']],
    'juz': [[j['surah'], j['ayah']] for j in M['juzs']['references']],
}
json.dump(index, open(OUT / 'index.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('ok')
