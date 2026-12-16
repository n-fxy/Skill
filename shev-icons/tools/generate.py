"""Turn the icon map + rendered PNGs into Android resources for the Shev Icons app.

Usage: python3 generate.py <data_dir> <icons.json> <png_root> <app_src_main_dir>
<png_root> holds one folder of rendered PNGs per style (see render.js). The "dark" style goes to src/main;
every other style goes to src/<style>/res, where the product flavour of the same name overrides the same-named icons.
"""
import json, os, sys, re, math, random, shutil
from multiprocessing import Pool
from xml.sax.saxutils import escape, quoteattr
import numpy as np
from PIL import Image, ImageFilter

DATA, MAP, PNG, MAIN = sys.argv[1:5]
RES = os.path.join(MAIN, 'res')
ASSETS = os.path.join(MAIN, 'assets')
m = json.load(open(MAP, encoding='utf-8'))
glyphs, items = m['glyphs'], m['items']


def mk(*p):
    d = os.path.join(*p); os.makedirs(d, exist_ok=True); return d


# ---------------------------------------------------------------- icons -> webp, one set per style
STYLES = ['dark', 'color', 'glass', 'glassColor', 'blue']


def style_res(style):
    return RES if style == 'dark' else os.path.join(MAIN, '..', style, 'res')


def to_webp(job):
    src, dst = job
    Image.open(src).convert('RGBA').save(dst, 'WEBP', quality=92, method=4, alpha_quality=100)


jobs = []
for style in STYLES:
    nodpi = mk(style_res(style), 'drawable-nodpi')
    for f in os.listdir(nodpi):
        if f.endswith('.webp') or (f.endswith('.png') and style != 'dark'): os.remove(os.path.join(nodpi, f))
    for name in [g['res'] for g in glyphs] + ['iconback']:
        jobs.append((os.path.join(PNG, style, name + '.png'), os.path.join(nodpi, name + '.webp')))
NODPI = mk(RES, 'drawable-nodpi')
with Pool() as pool:
    pool.map(to_webp, jobs, chunksize=64)

# ---------------------------------------------------------------- appfilter / drawable / list
def appfilter_xml():
    out = ['<?xml version="1.0" encoding="utf-8"?>', '<resources>',
           '    <!-- apps without an icon in the pack are drawn small on a black plate -->',
           '    <iconback img1="iconback" />', '    <scale factor="0.64" />']
    for it in items:
        out.append('    <item component=%s drawable="%s" />' % (quoteattr('ComponentInfo{%s}' % it['component']), it['res']))
    out.append('</resources>')
    return '\n'.join(out) + '\n'


def drawable_xml():
    out = ['<?xml version="1.0" encoding="utf-8"?>', '<resources>', '    <version>1</version>']
    groups = [('Apps', [g for g in glyphs if g['kind'] != 'ms']), ('System', [g for g in glyphs if g['kind'] == 'ms'])]
    for title, gs in groups:
        out.append('    <category title="%s" />' % title)
        for g in sorted(gs, key=lambda g: g['title'].lower()):
            out.append('    <item drawable="%s" />' % g['res'])
    out.append('</resources>')
    return '\n'.join(out) + '\n'


XML = mk(RES, 'xml'); mk(ASSETS)
for name, body in (('appfilter.xml', appfilter_xml()), ('drawable.xml', drawable_xml())):
    open(os.path.join(XML, name), 'w', encoding='utf-8').write(body)
    open(os.path.join(ASSETS, name), 'w', encoding='utf-8').write(body)

with open(os.path.join(ASSETS, 'icons.tsv'), 'w', encoding='utf-8') as f:
    for g in sorted(glyphs, key=lambda g: (g['kind'] == 'ms', g['title'].lower())):
        f.write('%s\t%s\t%s\n' % (g['res'], g['title'].replace('\t', ' '), 'system' if g['kind'] == 'ms' else 'app'))

with open(os.path.join(mk(RES, 'values'), 'pack_stats.xml'), 'w', encoding='utf-8') as f:
    f.write('<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'
            '    <integer name="icon_count">%d</integer>\n    <integer name="app_count">%d</integer>\n</resources>\n'
            % (len(glyphs), len(items)))

# ---------------------------------------------------------------- launcher icons, per style
for style in STYLES:
    res = style_res(style)
    for dpi in ('mdpi', 'hdpi', 'xhdpi', 'xxhdpi', 'xxxhdpi'):
        shutil.copy(os.path.join(PNG, style, '_launcher_%s.png' % dpi), os.path.join(mk(res, 'mipmap-' + dpi), 'ic_launcher.png'))
    shutil.copy(os.path.join(PNG, style, '_launcher_fg.png'), os.path.join(mk(res, 'mipmap-xxxhdpi'), 'ic_launcher_fg.png'))
    # adaptive-icon background: the plate gradient, flattened onto black
    stops = json.load(open(os.path.join(PNG, style, '_plate.json')))['stops']

    def flat(c, a):
        return '#FF%02X%02X%02X' % tuple(round(int(c[i:i + 2], 16) * a) for i in (1, 3, 5))
    cols = [flat(c, a) for _, c, a in stops]
    open(os.path.join(mk(res, 'drawable'), 'ic_launcher_bg.xml'), 'w').write(
        '<?xml version="1.0" encoding="utf-8"?>\n<shape xmlns:android="http://schemas.android.com/apk/res/android">\n'
        '    <gradient android:angle="270" android:startColor="%s" android:centerColor="%s" android:endColor="%s" />\n'
        '</shape>\n' % tuple(cols))

# ---------------------------------------------------------------- UI vector icons (Material Symbols, Apache-2.0)
UI = {'ic_info': 'info', 'ic_apply': 'format_paint', 'ic_icons': 'apps', 'ic_request': 'add_comment',
      'ic_wallpaper': 'wallpaper', 'ic_share': 'share', 'ic_search': 'search', 'ic_back': 'arrow_back',
      'ic_help': 'help', 'ic_check': 'check_circle'}
DRAW = mk(RES, 'drawable')
for res, sym in UI.items():
    svg = open(os.path.join(DATA, 'ms/package/rounded', sym + '-fill.svg'), encoding='utf-8').read()
    paths = re.findall(r'<path d="([^"]+)"', svg)
    body = ''.join('<path android:fillColor="#FFFFFFFF" android:pathData="%s"/>' % p for p in paths)
    open(os.path.join(DRAW, res + '.xml'), 'w').write(
        '<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="24dp" android:height="24dp" '
        'android:viewportWidth="960" android:viewportHeight="960"><group android:translateY="960">%s</group></vector>\n' % body)

# ---------------------------------------------------------------- wallpapers (generated, original)
W, H = 1080, 2400
WALL = mk(ASSETS, 'wallpapers')
for f in os.listdir(WALL): os.remove(os.path.join(WALL, f))


def wallpaper(seed, base, blobs, streaks=0, W=W, H=H):
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    img = np.zeros((H, W, 3), np.float32) + np.array(base, np.float32)
    for (cx, cy, rx, ry, col, a) in blobs:
        g = np.exp(-(((xx - cx * W) / (rx * W)) ** 2 + ((yy - cy * H) / (ry * H)) ** 2))
        img += g[..., None] * np.array(col, np.float32) * a
    for i in range(streaks):          # soft diagonal light bands
        ang = math.radians(rng.uniform(55, 70)); off = rng.uniform(-0.2, 1.0) * W
        d = (xx * math.cos(ang) - yy * math.sin(ang) * 0.45 + off) / W
        band = np.exp(-(d / rng.uniform(0.05, 0.16)) ** 2) * rng.uniform(0.25, 0.6)
        img += band[..., None] * np.array([70, 110, 220], np.float32) * (yy / H)[..., None] ** 0.3
    vign = 1 - 0.55 * (((xx / W - 0.5) * 1.3) ** 2 + ((yy / H - 0.45) * 1.1) ** 2)
    img *= np.clip(vign, 0.35, 1)[..., None]
    img += rng.normal(0, 2.2, img.shape)  # grain, avoids banding on AMOLED
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6))


WALLS = [
    ('01_aurora_blue', 11, (4, 6, 18), [(0.3, 0.25, 0.7, 0.35, (40, 80, 200), 1.0), (0.85, 0.7, 0.5, 0.4, (70, 60, 190), 0.8),
                                        (0.55, 0.55, 0.3, 0.2, (110, 160, 255), 0.45)], 3),
    ('02_midnight', 12, (2, 2, 3), [(0.5, 0.0, 0.9, 0.35, (38, 40, 52), 0.9), (0.5, 1.05, 0.8, 0.25, (20, 22, 30), 0.8)], 0),
    ('03_violet_haze', 13, (6, 3, 14), [(0.2, 0.75, 0.6, 0.35, (90, 40, 170), 0.9), (0.9, 0.2, 0.55, 0.3, (40, 50, 170), 0.8),
                                        (0.6, 0.45, 0.25, 0.15, (170, 90, 220), 0.35)], 0),
    ('04_teal_night', 14, (2, 8, 10), [(0.5, 1.0, 0.9, 0.45, (10, 140, 130), 0.75), (0.1, 0.15, 0.45, 0.25, (20, 70, 100), 0.6)], 0),
    ('05_deep_ocean', 15, (2, 5, 14), [(0.75, 0.3, 0.6, 0.5, (20, 60, 140), 0.9), (0.2, 0.85, 0.5, 0.3, (10, 90, 160), 0.6)], 2),
]
for name, seed, base, blobs, streaks in WALLS:
    im = wallpaper(seed, base, blobs, streaks)
    im.save(os.path.join(WALL, name + '.jpg'), quality=90, optimize=True, progressive=True)

# banner behind the preview icons on the home screen of the app
hero = wallpaper(21, (3, 5, 16), [(0.35, 0.15, 0.45, 0.55, (50, 100, 230), 1.0), (0.95, 0.9, 0.45, 0.6, (120, 90, 220), 0.9),
                                  (0.05, 0.95, 0.35, 0.4, (40, 40, 150), 0.7), (0.65, 0.5, 0.2, 0.35, (120, 170, 255), 0.35)],
                 3, W=1080, H=620)
hero.save(os.path.join(NODPI, 'hero_bg.jpg'), quality=90, optimize=True)

print('icons:', len(glyphs), 'appfilter items:', len(items), 'wallpapers:', len(WALLS))
