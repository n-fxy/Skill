"""data/tafsir.json from out/info/*.json, and the clips into place.

    python3 manifest.py          (al-Fatiha's clips go into the app, the others into the website)
"""
import json
import pathlib
import os
import shutil

ROOT = pathlib.Path(__file__).resolve().parents[3]

WWW = str(ROOT / 'android/app/src/main/assets/www')
SITE = str(ROOT / 'docs/app/tafsir')
BY = 'مامۆستا تەحسین ئیبراهیم دۆسکی'
# surahs whose clips were cut again after the app had them: "v" makes the app throw away the clips it saved
REV = {2: 2}    # al-Baqarah 1: Minshawi's alif-lam-mim taken out

out = {}
for n in range(1, 115):
    p = 'out/info/%d.json' % n
    if not os.path.exists(p):
        continue
    info = json.load(open(p))
    keys = [c['k'] for c in info['clips'] if c.get('bytes')]
    m = {}
    if 'i' in keys:
        m['i'] = 1
    if '0' in keys:
        m['o'] = 1
    if 'b' in keys:
        m['b'] = 1
    m['a'] = sorted(int(k) for k in keys if k.isdigit() and k != '0')
    m['z'] = sum(c.get('bytes', 0) for c in info['clips'])
    if n in REV:
        m['v'] = REV[n]
    out[str(n)] = m
    dst = os.path.join(WWW if n == 1 else SITE, 'tafsir' if n == 1 else '', '%03d' % n)
    shutil.rmtree(dst, ignore_errors=True)
    os.makedirs(dst)
    for k in keys:
        shutil.copy2('out/tafsir/%03d/%s.m4a' % (n, k), dst)
json.dump({'by': BY, 'x': 'm4a', 's': out}, open(WWW + '/data/tafsir.json', 'w'), ensure_ascii=False,
          separators=(',', ':'))
print(len(out), 'surahs,', sum(len(m['a']) for m in out.values()), 'ayah clips,',
      '%.0f MB' % (sum(m['z'] for m in out.values()) / 1e6))
