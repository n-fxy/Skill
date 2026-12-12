#!/usr/bin/env python3
"""Find the marks (harakat) that touch, or come too near, other marks or letters, in every ayah as the app shows it.

    pip install uharfbuzz freetype-py numpy fonttools
    python3 android/tools/quran_marks.py [FONT] [--gap PX] [--show N]

FONT is the app's Quran font by default. Each ayah gets the app's own changes (js/quran.js Q.show, kept the same
here), is shaped with HarfBuzz (as Chrome and the Android WebView do) and each glyph is drawn by FreeType at 64 px
per em. Two glyphs count when their ink (alpha >= 96) shares a pixel, or with --gap PX comes closer than PX
(8 px is 1/8 em). A mark on its own letter is left out, but for the small alif and the maddas it counts too.

It prints how many times each pair of glyphs is that near, "(own)" for marks of one letter and "(near)" for a mark
of the letter beside, with the first places it is found (surah:ayah word). Pairs with a "*" are a letter.
Used to choose the moves in tools/quran_font.py.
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
PX = 64
WATCH = {'uni0670', 'uni0653', 'uni06E4'}   # small alif, madda, small high madda: near their own letter counts too


JOINED_MADDA = re.compile('([\u0644\u0633\u0639\u0637\u062d\u064a\u0647\u0643\u0645\u0642\u0646\u0635])\u0653(?=[\u0621-\u064a]\u0653)')


def show(t):
    """js/quran.js Q.show"""
    t = t.replace('\u0644\u0653\u0645\u0653', '\u0644\u0653\u0640\u0640\u0645\u0653')
    t = JOINED_MADDA.sub('\\1\u0653\u0640', t)
    return t.replace('\u0649\u0670\u0653', '\u0649\u0670\u06e4')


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

    def near(self, text):
        """(glyph, glyph, cluster) for each pair that is too near in this text."""
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf, {})
        boxes, pen = [], 0
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            m, left, top = self.ink(info.codepoint)
            x = int(round((pen + pos.x_offset) * PX / self.upm + left))
            y = int(round(-pos.y_offset * PX / self.upm - top))   # rows go down
            if m.any():
                boxes.append((x, y, x + m.shape[1], y + m.shape[0], m, info.codepoint, info.cluster))
            pen += pos.x_advance
        boxes.sort(key=lambda b: b[0])
        for i, a in enumerate(boxes):
            for b in boxes[i + 1:]:
                if b[0] >= a[2]:
                    break
                ma, mb = self.mark(a[5]), self.mark(b[5])
                if not (ma or mb):
                    continue
                if ma != mb and a[6] == b[6] and not ({self.order[a[5]], self.order[b[5]]} & WATCH):
                    continue
                x0, x1, y0, y1 = max(a[0], b[0]), min(a[2], b[2]), max(a[1], b[1]), min(a[3], b[3])
                if x0 < x1 and y0 < y1 and (a[4][y0 - a[1]:y1 - a[1], x0 - a[0]:x1 - a[0]]
                                            & b[4][y0 - b[1]:y1 - b[1], x0 - b[0]:x1 - b[0]]).sum() >= 2:
                    na, nb = sorted(self.order[g[5]] + ('' if self.mark(g[5]) else '*') for g in (a, b))
                    yield na, nb + (' (own)' if a[6] == b[6] else ' (near)'), min(a[6], b[6])


def main():
    args = sys.argv[1:]
    opt = {k: int(args[args.index(k) + 1]) for k in ('--gap', '--show') if k in args}
    paths = [a for i, a in enumerate(args) if not a.startswith('--') and (i == 0 or not args[i - 1].startswith('--'))]
    font = Font(paths[0] if paths else WWW / 'fonts/amiri-quran.ttf', opt.get('--gap', 0) // 2)
    counts, where = collections.Counter(), collections.defaultdict(list)
    for n in range(1, 115):
        for i, ayah in enumerate(json.loads((WWW / ('data/q/%d.json' % n)).read_text(encoding='utf-8'))['a'], 1):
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
