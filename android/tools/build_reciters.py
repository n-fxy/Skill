#!/usr/bin/env python3
"""Builds www/data/rec/<reciter>.json for the recitation player and the offline downloads.

    {"t": [[start ms of each ayah] or null, ... 114], "s": [file size in bytes, ... 114],
     "i": [surahs whose file starts with the isti'adha],
     "c": {surah: {ayah: ms where the reciter stops after it, or 0 where he goes on into the next ayah}},
     "e": {surah: {ayah: ms before that stop where his voice has already ended}},
     "x": {surah: [[from ms, to ms], ...]}}

Timings come from the mp3quran.net API (ayat_timing); a surah whose timings do not list every ayah once, in
order, gets null (the player then shows no ayah for it). timings/<id>.json, when there is one, has the surahs
whose starts were found in the recording itself (aligner/README.md): for a reciter mp3quran has none for, or
mp3quran's moved to the pause just before each ayah's first sound. Sizes are the Content-Length of the surah files on
the server (for an archive.org item, the sizes its metadata lists), so the app can say how much a download takes;
0 for a surah the reciter has not there (mp3quran's CDN redirects it to another reciter's file).
"c" (stops/<id>.json, from aligner/stops.py) is only where that is not the next ayah's start: the audio tafsir
stops the reciter there, or waits for his next stop. "e" (leads/<id>.json, aligner/leads.py): where his pause is
long, he is paused that long before the stop, as his voice ends, and goes on from the stop. "x" (skips.json) are the parts of a file that are not of the
surah, which the player passes over: al-Fatiha and the takbir in a recording made in prayer.

    python3 android/tools/build_reciters.py [CACHE_DIR]

CACHE_DIR keeps the API answers (<read id>-<surah>.json) so a rebuild does not ask again.
Keep the list in step with P.RECITERS in www/js/recite.js.
"""
import json
import pathlib
import sys
import threading
import urllib.request
from concurrent.futures import ThreadPoolExecutor

# (id in the app, mp3quran "read" id for the ayah timings or None when it has none, folder on cdn.mp3quran.net/audio/
#  or the whole address of the folder elsewhere)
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
    ('peshawa', None, 'peshawa-kurdi/r1'),
    ('abkar', 12, 'idrees-abkar/r1'),
    ('luhaidan', None, 'muhammad-luhaidan/r1'),
    ('badr', None, 'badr-turki/r1'),
    ('jalil', 20, 'khalid-jalil/r1'),
    ('mousa', 243, 'abdullah-mousa/r1'),
    ('suwaid', None, 'https://server15.mp3quran.net/a-rushdi/Almusshaf-Al-Mo-lim'),  # "al-mushaf al-mu'allim"
    ('sobhi', None, 'islam-sobhi/r1'),  # 109 surahs: the CDN sends the other 5 to another reciter's files
    # Rayan al-Muhaisni (not on mp3quran): files named "NNN - <surah>.mp3" (named in recite.js). Not the item
    # 002_20250107: 50 of its files (surahs 31 to 84) stop after a few minutes.
    ('rayan', None, 'https://archive.org/download/a0_20251030aaaaaaaaas'),
]
# Ayah starts checked against the audio itself. mp3quran's can be up to 1.2 s off (inside the long vowel that ends
# the ayah before), and husary has none for al-Fatiha. Each start here sits just before the ayah's first sound, so
# the audio tafsir can pause the reciter there, between two ayahs. {surah: {id: [start ms of each ayah]}}
FIXED = {
    1: {
        'raad': [4160, 7230, 12980, 14840, 17020, 23030, 26060],
        'alafasy': [6260, 12330, 17840, 22410, 26990, 33630, 39170],
        'maher2': [7670, 14150, 20970, 26090, 31730, 38710, 45210],
        'alijaber': [600, 8340, 15740, 20420, 25310, 33600, 39100],
        'ayyub': [8050, 14620, 21180, 26100, 30920, 37880, 43790],
        'bukhatir': [3720, 7580, 12650, 16940, 20680, 26800, 31470],
        'abdulbasit': [5110, 9950, 15160, 19490, 23690, 29450, 34870],
        'husary': [6400, 12350, 18080, 22580, 27380, 34190, 39670],
        'minshawi': [7600, 12760, 18330, 22650, 26940, 33070, 38110],
        'sudais': [3580, 6170, 10350, 11840, 14140, 18290, 21910],
        'ghamdi': [3760, 6790, 12300, 16450, 20260, 25420, 29700],
        'dosari': [300, 3350, 9020, 16270, 22460, 29390, 32140],
        'shatri': [8060, 14370, 19530, 23520, 29450, 35770, 41300],
        'ajmi': [3270, 6160, 10620, 14160, 17410, 22550, 26050],
        'qatami': [500, 3580, 8050, 10780, 14200, 19510, 24860],
        'abbad': [100, 5570, 10970, 15290, 19270, 25800, 30320],
    },
    # mp3quran has no timings for Minshawi's at-Tawbah: these are quran.com's for the same recording, each ayah
    # start found again in the mp3quran file (it runs a little longer: its pauses differ).
    9: {
        'minshawi': [
            0, 12990, 28000, 65790, 92690, 122130, 141170, 167050, 186610, 202600, 214740, 230310, 253810, 280010,
            293910, 307740, 332050, 353300, 377310, 403880, 424830, 438520, 450530, 478840, 523150, 552190, 572790,
            585960, 619730, 649060, 676650, 706650, 723090, 736410, 770680, 791200, 836200, 873450, 901610, 920530,
            959760, 978680, 1007640, 1021690, 1043090, 1060910, 1080350, 1104790, 1123060, 1145110, 1166570,
            1184040, 1219050, 1236150, 1267870, 1291820, 1307690, 1320130, 1337380, 1365910, 1397560, 1429730,
            1446400, 1468670, 1492250, 1515020, 1541510, 1572220, 1594780, 1647960, 1684710, 1722890, 1755020,
            1773300, 1826470, 1860520, 1874880, 1893320, 1908320, 1931360, 1960240, 2005720, 2019410, 2054410,
            2078200, 2100240, 2121520, 2133630, 2156080, 2172940, 2193640, 2222270, 2250210, 2273500, 2310560,
            2338940, 2354540, 2376500, 2401500, 2437720, 2479200, 2508660, 2530870, 2552740, 2571600, 2594140,
            2610420, 2644720, 2672860, 2703320, 2722350, 2771850, 2804560, 2828770, 2859320, 2878600, 2898050,
            2928850, 2968850, 2979540, 3041890, 3064170, 3096730, 3120010, 3147730, 3162730, 3180340, 3207690,
            3226100
        ],
    },
}
# The reciters whose surah file starts with "a'udhu billahi mina sh-shaytani r-rajim", checked by ear for these
# surahs: the audio tafsir then plays Mamosta Tahsin's own isti'adha too. {surah: [ids]}
ISTI = {
    1: ['raad', 'alafasy', 'maher', 'maher2', 'ayyub', 'bukhatir', 'abdulbasit', 'husary', 'minshawi', 'sudais', 'ghamdi',
        'shatri', 'ajmi', 'jalil', 'mousa'],
}
ROOT = pathlib.Path(__file__).resolve().parents[1] / 'app/src/main/assets/www'
COMPUTED = pathlib.Path(__file__).resolve().parent / 'timings'
STOPS = pathlib.Path(__file__).resolve().parent / 'stops'
SKIPS = pathlib.Path(__file__).resolve().parent / 'skips.json'
OUT = ROOT / 'data/rec'
UA = {'User-Agent': 'Mozilla/5.0 (pawan app data build)'}


def timing(cache, read, s):
    f = cache / f'{read}-{s}.json'
    if not f.exists():
        url = f'https://www.mp3quran.net/api/v3/ayat_timing?surah={s}&read={read}'
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
            f.write_bytes(r.read())
    return json.loads(f.read_text())


_ITEMS, _LOCK = {}, threading.Lock()


def size(folder, s):
    if folder.startswith('https://archive.org/download/'):
        item = folder.rsplit('/', 1)[1]
        with _LOCK:
            if item not in _ITEMS:
                req = urllib.request.Request(f'https://archive.org/metadata/{item}', headers=UA)
                with urllib.request.urlopen(req, timeout=60) as r:
                    files = json.load(r)['files']
                _ITEMS[item] = {f['name'][:3]: int(f['size']) for f in files
                                if f['name'].lower().endswith('.mp3') and f.get('source') == 'original'}
        return _ITEMS[item][f'{s:03d}']
    base = folder if folder.startswith('https://') else f'https://cdn.mp3quran.net/audio/{folder}'
    url = f'{base}/{s:03d}.mp3'
    for _ in range(3):
        try:
            req = urllib.request.Request(url, method='HEAD', headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r:
                # redirected: not his (mp3quran's CDN gives another reciter's file for a surah it has not got)
                return 0 if r.geturl() != url else int(r.headers['Content-Length'])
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
            computed = json.loads((COMPUTED / f'{key}.json').read_text()) if (COMPUTED / f'{key}.json').exists() else None
            if computed:
                # (with mp3quran's timings the surahs not in it stay as mp3quran has them)
                # (surahs it left out get none: their starts did not fit the recording)
                times = [[{'ayah': a, 'start_time': ms} for a, ms in enumerate(computed['t'][str(s)], 1)]
                         if str(s) in computed['t'] else
                         ([] if str(s) in computed.get('left_out', {}) or not read else d) for s, d in enumerate(times, 1)]
            sizes = list(pool.map(lambda s: size(folder, s), range(1, 115)))
            t, missing = [], []
            for s, d in enumerate(times, 1):
                d = [x for x in d if x.get('ayah', 0) >= 1]
                st = [int(x['start_time']) for x in d]
                ok = [x['ayah'] for x in d] == list(range(1, counts[s - 1] + 1)) and all(b >= a for a, b in zip(st, st[1:]))
                if key in FIXED.get(s, {}):
                    st, ok = FIXED[s][key], True
                t.append(st if ok else None)
                if not ok:
                    missing.append(s)
            isti = {s for s in ISTI if key in ISTI[s]} | set(computed.get('isti', []) if computed else [])
            out = {'t': t, 's': sizes, 'i': sorted(isti)}
            # where the reciter stops after each ayah, for the audio tafsir (aligner/stops.py)
            if (STOPS / f'{key}.json').exists():
                out['c'] = json.loads((STOPS / f'{key}.json').read_text())
            if (STOPS.parent / 'leads' / f'{key}.json').exists():
                out['e'] = json.loads((STOPS.parent / 'leads' / f'{key}.json').read_text())
            skips = json.loads(SKIPS.read_text()).get(key) if SKIPS.exists() else None
            if skips:
                out['x'] = skips
            (OUT / f'{key}.json').write_text(json.dumps(out, separators=(',', ':')))
            print(f'{key}: {sum(sizes) / 1e9:.2f} GB, surahs without timing: {"all" if not (read or computed) else missing}')


if __name__ == '__main__':
    main()
