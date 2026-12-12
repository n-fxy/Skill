#!/usr/bin/env python3
"""Small fixes to the app's Quran font (www/fonts/amiri-quran.ttf, Amiri Quran, SIL Open Font License 1.1).

    python3 android/tools/quran_font.py

The small high madda (U+06E4) is moved to the left and a little down, off the stem of the letter before and clear
of its fatha: js/quran.js (Q.show) uses it in place of the madda on the small alif of an alif maqsura ("وَعَلَىٰٓ",
"إِلَىٰٓ"), which the font put against the lam and its fatha. The Quran text has no U+06E4 of its own, so nothing
else moves. Run again, it changes nothing (the glyph is put at one place, not moved by a step).
"""
import pathlib

from fontTools.ttLib import TTFont

FONT = pathlib.Path(__file__).resolve().parents[1] / 'app/src/main/assets/www/fonts/amiri-quran.ttf'
AT = (-284, 748)   # where the small high madda's lower left corner goes (font units; it was at -184, 788)


def main():
    f = TTFont(FONT)
    glyf = f['glyf']
    name = f.getBestCmap()[0x06E4]
    g = glyf[name]
    g.recalcBounds(glyf)
    dx, dy = AT[0] - g.xMin, AT[1] - g.yMin
    if dx or dy:
        g.getCoordinates(glyf)[0].translate((dx, dy))
        g.recalcBounds(glyf)
        # the left side bearing goes with it: renderers place a glyph by it, so with the old one it would not move sideways
        f['hmtx'][name] = (f['hmtx'][name][0], g.xMin)
        f.save(FONT)
    print('small high madda at', (g.xMin, g.yMin, g.xMax, g.yMax), 'moved by', (dx, dy))


if __name__ == '__main__':
    main()
