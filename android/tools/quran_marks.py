#!/usr/bin/env python3
"""Find the marks (harakat) that touch, or come too near, other marks or letters, in every ayah as the app shows it.

    pip install uharfbuzz freetype-py numpy fonttools
    python3 android/tools/quran_marks.py [FONT] [--gap PX] [--show N]

FONT is the app's Quran font by default. Each ayah gets the app's own changes (js/quran.js Q.show, kept the same
here, with the tatweels of js/kashida.js), is shaped with HarfBuzz (as Chrome and the Android WebView do) and each
glyph is drawn by FreeType at 64 px per em. Two glyphs count when their ink (alpha >= 96) shares a pixel, or with
--gap PX comes closer than PX (8 px is 1/8 em). A mark on its own letter is left out, but for the small alif, the
maddas and the small meems it counts too.

It prints how many times each pair of glyphs is that near, "(own)" for marks of one letter and "(near)" for a mark
of the letter beside, with the first places it is found (surah:ayah word). Pairs with a "*" are a letter.
Used to choose the moves in tools/quran_font.py; tools/quran_spacing.py uses it to measure.
"""
import collections
import json
import pathlib
import re
import sys

import freetype
import numpy as np
import uharfbuzz as hb
from fontTools.ttLib import TTFont

WWW = pathlib.Path(__file__).resolve().parents[1] / 'app/src/main/assets/www'
KASHIDA = WWW / 'js/kashida.js'
TATWEEL = '\u0640'
PX = 64
# small alif, madda, small high madda, small meems: near their own letter counts too
WATCH = {'uni0670', 'uni0653', 'uni06E4', 'uni06E2', 'uni06ED'}


JOINED_MADDA = re.compile('([\u0644\u0633\u0639\u0637\u062d\u064a\u0647\u0643\u0645\u0642\u0646\u0635])\u0653(?=[\u0621-\u064a]\u0653)')


def rules(t):
    """js/quran.js Q.show, before the words of js/kashida.js"""
    t = t.replace('\u0644\u0653\u0645\u0653', '\u0644\u0653\u0640\u0640\u0645\u0653')
    t = JOINED_MADDA.sub('\\1\u0653\u0640', t)
    return t.replace('\u0649\u0670\u0653', '\u0649\u0670\u06e4')


def kashida():
    """js/kashida.js: each word that gets tatweels -> the word with them ("+" in the file marks where they go)."""
    if not KASHIDA.exists():
        return {}
    words = re.search(r"'([^']*)'", KASHIDA.read_text(encoding='utf-8')).group(1).split(' ')
    return {w.replace('+', ''): w.replace('+', TATWEEL) for w in words if w}


_kashida = None


def show(t):
    """js/quran.js Q.show"""
    global _kashida
    if _kashida is None:
        _kashida = kashida()
    return ' '.join(_kashida.get(w, w) for w in rules(t).split(' '))


def ayahs():
    """(surah, ayah, text) for every ayah"""
    for n in range(1, 115):
        for i, ayah in enumerate(json.loads((WWW / ('data/q/%d.json' % n)).read_text(encoding='utf-8'))['a'], 1):
            yield n, i, ayah


class Font:
    def __init__(self, path, grow):
        tt = TTFont(path)
        self.order = tt.getGlyphOrder()
        self.classes = tt['GDEF'].table.GlyphClassDef.classDefs
        self.upm = tt['head'].unitsPerEm
        self.face = freetype.Face(str(path))
        self.face.set_pixel_sizes(0, PX)
        self.hb = hb.Font(hb.Face(hb.Blob.from_file_path(str(path))))
        self.grow = grow
        self.cache = {}

    def mark(self, gid):
        return self.classes.get(self.order[gid]) == 3

    def ink(self, gid):
        """The glyph's ink, grown by `grow` px on every side, and where its top left corner is (x right, y up)."""
        if gid not in self.cache:
            self.face.load_glyph(gid, freetype.FT_LOAD_RENDER | freetype.FT_LOAD_NO_HINTING)
            g = self.face.glyph
            b = g.bitmap
            a = np.array(b.buffer, dtype=np.uint8).reshape(b.rows, b.pitch)[:, :b.width] if b.rows else np.zeros((0, 0), np.uint8)
            m, r = a >= 96, self.grow
            if r:
                big = np.zeros((m.shape[0] + 2 * r, m.shape[1] + 2 * r), bool)
                for dy in range(2 * r + 1):
                    for dx in range(2 * r + 1):
                        if (dx - r) ** 2 + (dy - r) ** 2 <= r * r:
                            big[dy:dy + m.shape[0], dx:dx + m.shape[1]] |= m
                m = big
            self.cache[gid] = (m, g.bitmap_left - r, g.bitmap_top + r)
        return self.cache[gid]

    def shape(self, text):
        """glyph ids, clusters and [x advance, x offset, y offset] of each glyph, left to right"""
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf, {})
        return ([i.codepoint for i in buf.glyph_infos], [i.cluster for i in buf.glyph_infos],
                [[p.x_advance, p.x_offset, p.y_offset] for p in buf.glyph_positions])

    def pairs(self, gids, clusters, pos, more=None):
        """(i, j) for each two glyphs that are too near; more: {glyph: x advance to add}"""
        boxes, pen = [], 0
        for k, (gid, (adv, dx, dy)) in enumerate(zip(gids, pos)):
            m, left, top = self.ink(gid)
            x = int(round((pen + dx) * PX / self.upm + left))
            y = int(round(-dy * PX / self.upm - top))   # rows go down
            if m.any():
                boxes.append((x, y, x + m.shape[1], y + m.shape[0], m, k))
            pen += adv + (more.get(k, 0) if more else 0)
        boxes.sort(key=lambda b: b[0])
        for i, a in enumerate(boxes):
            for b in boxes[i + 1:]:
                if b[0] >= a[2]:
                    break
                ga, gb = gids[a[5]], gids[b[5]]
                ma, mb = self.mark(ga), self.mark(gb)
                if not (ma or mb):
                    continue
                if ma != mb and clusters[a[5]] == clusters[b[5]] and not ({self.order[ga], self.order[gb]} & WATCH):
                    continue
                x0, x1, y0, y1 = max(a[0], b[0]), min(a[2], b[2]), max(a[1], b[1]), min(a[3], b[3])
                if x0 < x1 and y0 < y1 and (a[4][y0 - a[1]:y1 - a[1], x0 - a[0]:x1 - a[0]]
                                            & b[4][y0 - b[1]:y1 - b[1], x0 - b[0]:x1 - b[0]]).sum() >= 2:
                    yield a[5], b[5]

    def near(self, text):
        """(glyph, glyph, cluster) for each pair that is too near in this text."""
        gids, clusters, pos = self.shape(text)
        for i, j in self.pairs(gids, clusters, pos):
            na, nb = sorted(self.order[gids[k]] + ('' if self.mark(gids[k]) else '*') for k in (i, j))
            yield na, nb + (' (own)' if clusters[i] == clusters[j] else ' (near)'), min(clusters[i], clusters[j])


def main():
    args = sys.argv[1:]
    opt = {k: int(args[args.index(k) + 1]) for k in ('--gap', '--show') if k in args}
    paths = [a for i, a in enumerate(args) if not a.startswith('--') and (i == 0 or not args[i - 1].startswith('--'))]
    font = Font(paths[0] if paths else WWW / 'fonts/amiri-quran.ttf', opt.get('--gap', 0) // 2)
    counts, where = collections.Counter(), collections.defaultdict(list)
    for n, i, ayah in ayahs():
        text = show(ayah)
        for a, b, cl in font.near(text):
            key = a + ' + ' + b
            counts[key] += 1
            if len(where[key]) < 3:
                where[key].append('%d:%d %s' % (n, i, text[:cl].split(' ')[-1] + text[cl:].split(' ')[0]))
    print('pairs:', sum(counts.values()))
    for key, c in counts.most_common(opt.get('--show', 40)):
        print('%6d  %-40s %s' % (c, key, ' | '.join(where[key])))


if __name__ == '__main__':
    main()
