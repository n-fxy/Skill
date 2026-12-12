#!/usr/bin/env python3
"""Small fixes to the app's Quran font (www/fonts/amiri-quran.ttf, Amiri Quran, SIL Open Font License 1.1).

    python3 android/tools/quran_font.py

1. The small high madda (U+06E4) is moved to the left and a little down, off the stem of the letter before and clear
   of its fatha: js/quran.js (Q.show) uses it in place of the madda on the small alif of an alif maqsura
   ("وَعَلَىٰٓ", "إِلَىٰٓ"), which the font put against the lam and its fatha. The Quran text has no U+06E4 of its
   own, so nothing else moves.
2. A small (dagger) alif after a fatha ("ٱلرَّحْمَٰنِ", "هَٰذَا") is moved up and a little to the right: the font
   puts the small alif's foot against the fatha's end, so the two read as one sign. With a madda on that small alif
   ("أُو۟لَٰٓئِكَ", "يَٰٓأَيُّهَا") the madda, which the font draws low across both, goes on top of the small alif.
   These are positioning rules for just those marks in a row (fatha, small alif, madda), added at the end of the
   font's mark feature, after the marks are placed. The amounts were chosen by measuring every ayah with
   tools/quran_marks.py (--gap 8, i.e. closer than 1/8 em): a small alif or madda that near its own letter or that
   letter's other marks, 10212 times before and 2068 after (those left are mostly a madda on top of its small alif,
   as in the mushaf, and the small alif of an alif maqsura, which these rules leave alone); near the marks of the
   letters beside it, 3652 times before and 1841 after.

Run again, it changes nothing (the madda is put at one place, not moved by a step; the rule is set, not added twice).
"""
import pathlib

from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import otTables as ot

FONT = pathlib.Path(__file__).resolve().parents[1] / 'app/src/main/assets/www/fonts/amiri-quran.ttf'
AT = (-284, 748)   # where the small high madda's lower left corner goes (font units; it was at -184, 788)
FATHA, ALIF, MADDA = 'uni064E', 'uni0670', 'uni0653'
# marks in a row and how far each is moved (font units, x to the right, y up); the first rule that fits is used.
# FATHA stands for the fatha and the font's other fatha shapes (after a shadda). The small alif goes up and a little
# right, clear of the fatha's raised end but not over the next letter's marks; a madda on it goes on its top.
RULES = [
    ([FATHA, ALIF, MADDA], {1: (60, 110), 2: (-82, 587)}),
    ([FATHA, ALIF], {1: (60, 110)}),
]


def move_madda(f):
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
    print('small high madda at', (g.xMin, g.yMin, g.xMax, g.yMax), 'moved by', (dx, dy))
    return bool(dx or dy)


def lookup(kind, flag, sub):
    lk = ot.Lookup()
    lk.LookupType, lk.LookupFlag, lk.SubTable, lk.SubTableCount = kind, flag, [sub], 1
    return lk


def coverage(*glyphs):
    c = ot.Coverage()
    c.glyphs = list(glyphs)
    return c


def single(lookups, glyph, x, y):
    st = ot.SinglePos()
    st.Format, st.Coverage, st.ValueFormat = 1, coverage(glyph), 0x3   # x and y placement
    st.Value = ot.ValueRecord()
    st.Value.XPlacement, st.Value.YPlacement = x, y
    lookups.append(lookup(1, 0, st))
    return len(lookups) - 1


def fathas(f):
    """The fatha and the shapes the font swaps it for (single substitutions), e.g. the smaller one after a shadda."""
    out = [FATHA]
    for lk in f['GSUB'].table.LookupList.Lookup:
        for st in lk.SubTable:
            st = st.ExtSubTable if lk.LookupType == 7 else st
            to = (getattr(st, 'mapping', None) or {}).get(FATHA)
            if to and to not in out:
                out.append(to)
    return out


def rule(lookups, inputs, moves):
    st = ot.ChainContextPos()
    st.Format = 3
    st.BacktrackCoverage, st.InputCoverage, st.LookAheadCoverage = [], [coverage(*g) for g in inputs], []
    st.BacktrackGlyphCount, st.InputGlyphCount, st.LookAheadGlyphCount = 0, len(inputs), 0
    st.PosLookupRecord = []
    for i, (x, y) in sorted(moves.items()):
        rec = ot.PosLookupRecord()
        rec.SequenceIndex, rec.LookupListIndex = i, single(lookups, inputs[i][0], x, y)
        st.PosLookupRecord.append(rec)
    st.PosCount = len(st.PosLookupRecord)
    return st


def move_small_alif(f):
    gpos = f['GPOS'].table
    lookups = gpos.LookupList.Lookup
    names = {FATHA: fathas(f), ALIF: [ALIF], MADDA: [MADDA]}
    want = [([names[g] for g in glyphs], moves) for glyphs, moves in RULES]
    for lk in lookups:   # set already?
        st = lk.SubTable[0]
        if lk.LookupType == 8 and st.Format == 3 and [c.glyphs[0] for c in st.InputCoverage] == [FATHA, ALIF, MADDA]:
            had = [([c.glyphs for c in s.InputCoverage],
                    {r.SequenceIndex: (lookups[r.LookupListIndex].SubTable[0].Value.XPlacement,
                                       lookups[r.LookupListIndex].SubTable[0].Value.YPlacement) for r in s.PosLookupRecord})
                   for s in lk.SubTable]
            if had == want:
                print('small alif after a fatha: rules were there')
                return False
            raise SystemExit('the font has other small alif rules: put back the font from before them (git) and run again')
    chain = lookup(8, 0, None)
    chain.SubTable = [rule(lookups, inputs, moves) for inputs, moves in want]
    chain.SubTableCount = len(chain.SubTable)
    lookups.append(chain)   # last, so after the marks are attached
    gpos.LookupList.LookupCount = len(lookups)
    for fr in gpos.FeatureList.FeatureRecord:
        if fr.FeatureTag == 'mark':
            fr.Feature.LookupListIndex.append(len(lookups) - 1)
            fr.Feature.LookupCount = len(fr.Feature.LookupListIndex)
    print('small alif after a fatha (%s): rules added' % ', '.join(names[FATHA]))
    return True


def main():
    f = TTFont(FONT)
    changed = move_madda(f)
    changed = move_small_alif(f) or changed
    if changed:
        f.save(FONT)


if __name__ == '__main__':
    main()
