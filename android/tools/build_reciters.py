#!/usr/bin/env python3
"""Builds www/data/rec/<reciter>.json for the recitation player and the offline downloads.

    {"t": [[start ms of each ayah] or null, ... 114], "s": [file size in bytes, ... 114]}

Timings come from the mp3quran.net API (ayat_timing); a surah whose timings do not list every ayah once, in
order, gets null (the player then shows no ayah for it). Sizes are the Content-Length of the surah files on
the CDN, so the app can say how much a download takes.

    python3 android/tools/build_reciters.py [CACHE_DIR]

CACHE_DIR keeps the API answers (<read id>-<surah>.json) so a rebuild does not ask again.
Keep the list in step with P.RECITERS in www/js/recite.js.
"""
import json
import pathlib
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

# (id in the app, mp3quran "read" id for the ayah timings or None when it has none, folder on cdn.mp3quran.net/audio/)
RECITERS = [
    ('raad', 221, 'raad-kurdi/r1'),
    ('alafasy', 123, 'mishary-alafasy/r1'),
    ('maher', None, 'maher-muaiqly/r1'),  # murattal: mp3quran has no timings for it
    ('maher2', 133, 'maher-muaiqly/r3'),  # mujawwad
    ('alijaber', 76, 'ali-jaber/r1'),
    ('ayyub', 109, 'muhammad-ayyub/r1'),
    ('bukhatir', 46, 'salah-bukhatir/r1'),
    ('abdulbasit', 53, 'abdulbasit-abdulsamad/r3'),
    ('husary', 118, 'mahmoud-husary/r1'),
    ('minshawi', 112, 'muhammad-minshawi/r1'),
    ('sudais', 54, 'abdulrahman-sudais/r1'),
    ('ghamdi', 30, 'saad-ghamdi/r1'),
    ('dosari', 92, 'yasser-dosari/r1'),
    ('shatri', 4, 'abubakr-shatri/r1'),
    ('ajmi', 5, 'ahmad-ajmi/r1'),
    ('qatami', 86, 'nasser-qatami/r1'),
    ('abbad', 81, 'fares-abbad/r1'),
]
ROOT = pathlib.Path(__file__).resolve().parents[1] / 'app/src/main/assets/www'
OUT = ROOT / 'data/rec'
UA = {'User-Agent': 'Mozilla/5.0 (pawan app data build)'}


def timing(cache, read, s):
    f = cache / f'{read}-{s}.json'
    if not f.exists():
        url = f'https://www.mp3quran.net/api/v3/ayat_timing?surah={s}&read={read}'
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
            f.write_bytes(r.read())
    return json.loads(f.read_text())


def size(folder, s):
    url = f'https://cdn.mp3quran.net/audio/{folder}/{s:03d}.mp3'
    for _ in range(3):
        try:
            req = urllib.request.Request(url, method='HEAD', headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r:
                return int(r.headers['Content-Length'])
        except Exception:  # noqa: BLE001 - a retry is all we can do
            pass
    raise SystemExit(f'no size for {url}')


def main():
    cache = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else '/tmp/pawan-rec-cache')
    cache.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    counts = [s['c'] for s in json.loads((ROOT / 'data/index.json').read_text())['surahs']]
    with ThreadPoolExecutor(16) as pool:
        for key, read, folder in RECITERS:
            times = list(pool.map(lambda s: timing(cache, read, s), range(1, 115))) if read else [[]] * 114
            sizes = list(pool.map(lambda s: size(folder, s), range(1, 115)))
            t, missing = [], []
            for s, d in enumerate(times, 1):
                d = [x for x in d if x.get('ayah', 0) >= 1]
                st = [int(x['start_time']) for x in d]
                ok = [x['ayah'] for x in d] == list(range(1, counts[s - 1] + 1)) and all(b >= a for a, b in zip(st, st[1:]))
                t.append(st if ok else None)
                if not ok:
                    missing.append(s)
            (OUT / f'{key}.json').write_text(json.dumps({'t': t, 's': sizes}, separators=(',', ':')))
            print(f'{key}: {sum(sizes) / 1e9:.2f} GB, surahs without timing: {"all" if not read else missing}')


if __name__ == '__main__':
    main()
