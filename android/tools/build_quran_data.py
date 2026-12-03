#!/usr/bin/env python3
"""Rebuild app/src/main/assets/www/data/ from the original sources.

Sources (downloaded into the folder given as argv[1]):
  uthmani.json   https://api.alquran.cloud/v1/quran/quran-uthmani   (Tanzil Uthmani text)
  asan.json      https://api.alquran.cloud/v1/quran/ku.asan          (Tafsiri Asan, Burhan Muhammad-Amin)
  meta.json      https://api.alquran.cloud/v1/meta
  bamoki.sqlite  https://quranenc.com/downloads/sqlite/kurdish_bamoki.sqlite (QuranEnc / Rowwad)
  kmr/<n>.json   https://quranenc.com/api/v1/translation/sura/kurmanji_ismail/<n>  for n = 1..114
                 (Badini/Kurmanji translation, Dr. Ismail Sageri, QuranEnc V1.0.0)

Usage: python3 -I tools/build_quran_data.py /path/to/downloads
"""
import json
import re
import sqlite3
import sys
from pathlib import Path

SRC = Path(sys.argv[1])
OUT = Path(__file__).resolve().parent.parent / 'app/src/main/assets/www/data'
(OUT / 'q').mkdir(parents=True, exist_ok=True)

U = json.load(open(SRC / 'uthmani.json'))['data']['surahs']
A = json.load(open(SRC / 'asan.json'))['data']['surahs']
M = json.load(open(SRC / 'meta.json'))['data']
db = sqlite3.connect(SRC / 'bamoki.sqlite')
B = {(int(s), int(a)): t for s, a, t in db.execute('select sura, aya, translation from translations')}

HARAKAT = re.compile('[ؐ-ًؚ-ٰٟۖ-ۭ࣓-ࣿ]')


def bare(t):
    return HARAKAT.sub('', t).replace('ٱ', 'ا')


KMR = str.maketrans({'ك': 'ک', 'ي': 'ی'})
BASMALA = bare(U[0]['ayahs'][0]['text'].lstrip('﻿')).replace(' ', '')


def ku(t):
    """Old Sorani encoding -> standard Kurdish letters (same text, proper code points)."""
    t = t.replace('ه‌', 'ە').replace('ي', 'ی').replace('ى', 'ی').replace('ك', 'ک')
    t = re.sub(r'^‌+|‌+(?=\s)|(?<=\s)‌+', '', t)
    t = t.replace('اللە', 'الله')  # keep the word Allah intact
    return re.sub(r'[ \t]+', ' ', t).strip()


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
    t1 = [ku(a['text']) for a in A[n - 1]['ayahs']]
    t2 = [ku(B[(n, i)]) for i in range(1, len(ar) + 1)]
    # Badini: words exactly as published; only the API's verse-number prefix goes, and Arabic kaf/yeh
    # code points become the Kurdish letters
    K = json.load(open(SRC / 'kmr' / f'{n}.json'))['result']
    t3 = [re.sub(r'^\d+\.\s*', '', r['translation'].strip()).translate(KMR) for r in K]
    assert len(ar) == len(t1) == len(t2) == len(t3)
    data = {'n': n, 'a': ar, 't1': t1, 't2': t2, 't3': t3,
            'juz': [a['juz'] for a in s['ayahs']],
            'sajda': [i + 1 for i, a in enumerate(s['ayahs']) if a['sajda']]}
    old = OUT / f'q/{n}.json'
    if old.exists():  # Tafsira Sanahi comes from build_sanahi.py: keep it
        prev = json.load(open(old))
        data.update({k: prev[k] for k in ('t4', 'g4', 'i4') if k in prev})
    json.dump(data, open(OUT / f'q/{n}.json', 'w'), ensure_ascii=False, separators=(',', ':'))

index = {
    'surahs': [{'n': r['number'], 'ar': r['name'].replace('سُورَةُ ', '').strip(), 'en': r['englishName'],
                'c': r['numberOfAyahs'], 't': 'm' if r['revelationType'] == 'Meccan' else 'd',
                'p': U[r['number'] - 1]['ayahs'][0]['page']} for r in M['surahs']['references']],
    'juz': [[j['surah'], j['ayah']] for j in M['juzs']['references']],
}
json.dump(index, open(OUT / 'index.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('ok')
