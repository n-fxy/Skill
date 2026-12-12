#!/usr/bin/env python3
"""Small fixes to the app's Quran font (www/fonts/amiri-quran.ttf, Amiri Quran, SIL Open Font License 1.1).

    python3 android/tools/quran_font.py

1. The small high madda (U+06E4) is moved to the left and a little down, off the stem of the letter before and clear
   of its fatha: js/quran.js (Q.show) uses it in place of the madda on the small alif of an alif maqsura
   ("وَعَلَىٰٓ", "إِلَىٰٓ"), which the font put against the lam and its fatha. The Quran text has no U+06E4 of its
   own, so nothing else moves.
2. A small (dagger) alif after a fatha ("ٱلرَّحْمَٰنِ", "هَٰذَا") is moved up and a little to the right: the font
   puts the small alif's foot against the fatha's end, so the two read as one sign. With a madda on that small alif
   ("أُو۟لَٰٓئِكَ", "يَٰٓأَيُّهَا") the madda, which the font draws low across both, goes on top of the small alif
   (higher after a shadda, "ٱلسَّٰٓئِحُونَ", where the fatha and the small alif sit higher).
3. The small meem after a tanween (U+06ED, U+06E2), which the font puts against a shadda ("عَدُوًّۭا", "صُمٌّۢ",
   "وَلِىٍّۢ") or on the tail of the letter under it ("غُلَٰمٌۭ", "قَوْمٍۭ"), goes beside them.
   2 and 3 are positioning rules for just those marks in a row (RULES), added at the end of the font's mark
   feature, after the marks are placed. The amounts were chosen by measuring every ayah with tools/quran_marks.py,
   as the smallest moves that leave none of them touching (closer than 1/16 em for the small meem).

Then tools/quran_spacing.py gives room between letters whose marks run into each other. With both, marks that touch
in the whole Quran (tools/quran_marks.py, --gap 0) went from 3187 (6.3.6) to 4, rare signs of 2:72, 12:11, 36:52.

Run again, it changes nothing (the madda is put at one place, not moved by a step; the rule is set, not added twice).
To change RULES, put back the Amiri Quran font from before these fixes (git show cd621ae^:<the font's path>), run
this, then tools/quran_spacing.py.
"""
import pathlib

from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import otTables as ot

FONT = pathlib.Path(__file__).resolve().parents[1] / 'app/src/main/assets/www/fonts/amiri-quran.ttf'
AT = (-284, 748)   # where the small high madda's lower left corner goes (font units; it was at -184, 788)
FATHA, ALIF, MADDA, SHADDA = 'uni064E', 'uni0670', 'uni0653', 'uni0651'
FATHATAN, DAMMATAN, KASRATAN, LOW_MEEM, HIGH_MEEM = 'uni064B', 'uni064C', 'uni064D', 'uni06ED', 'uni06E2'
# marks in a row and how far each is moved (font units, x to the right, y up); the first rule that fits is used.
# FATHA, FATHATAN and DAMMATAN stand for the mark and the font's other shapes of it (smaller ones after a shadda).
# The small alif goes up and a little right, clear of the fatha's raised end but not over the next letter's marks;
# a madda on it goes on its top (after a shadda the fatha and so the small alif sit higher, and the madda with them).
# The small meem after a tanween with a shadda, which the font puts against the shadda, goes beside the tanween.
RULES = [
    ([SHADDA, FATHA, ALIF, MADDA], {2: (60, 110), 3: (25, 757)}),
    ([FATHA, ALIF, MADDA], {1: (60, 110), 2: (-82, 587)}),
    ([FATHA, ALIF], {1: (60, 110)}),
    ([SHADDA, FATHATAN, LOW_MEEM], {2: (-120, 320)}),
    ([SHADDA, DAMMATAN, LOW_MEEM], {2: (-140, 320)}),
    ([SHADDA, KASRATAN, HIGH_MEEM], {2: (-140, 0)}),
    ([SHADDA, DAMMATAN, HIGH_MEEM], {2: (-200, 0)}),
    ([SHADDA, FATHATAN, HIGH_MEEM], {2: (-220, 0)}),
    # the small meem under a letter, which the font puts on its tail: final mim ("غُلَٰمٌۭ"), mim ("قَوْمٍۭ"), final
    # hah ("إِصْلَٰحٍۭ", "رِيحٌۭ")
    (['glyph00532', DAMMATAN, LOW_MEEM], {2: (100, 0)}),
    (['uni0645', KASRATAN, LOW_MEEM], {2: (-100, 0)}),
    (['glyph00480', KASRATAN, LOW_MEEM], {2: (-260, 0)}),
    (['glyph00936', DAMMATAN, LOW_MEEM], {2: (-400, 100)}),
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


def shapes(f, mark):
    """The mark and the shapes the font swaps it for (single substitutions), e.g. the smaller one after a shadda."""
    out = [mark]
    for lk in f['GSUB'].table.LookupList.Lookup:
        for st in lk.SubTable:
            st = st.ExtSubTable if lk.LookupType == 7 else st
            to = (getattr(st, 'mapping', None) or {}).get(mark)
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


def move_marks(f):
    gpos = f['GPOS'].table
    lookups = gpos.LookupList.Lookup
    names = {g: shapes(f, g) if g in (FATHA, FATHATAN, DAMMATAN) else [g] for glyphs, _ in RULES for g in glyphs}
    want = [([names[g] for g in glyphs], moves) for glyphs, moves in RULES]
    for lk in lookups:   # set already?
        st = lk.SubTable[0]
        if lk.LookupType == 8 and st.Format == 3 and [c.glyphs[0] for c in st.InputCoverage] in (RULES[0][0], [FATHA, ALIF, MADDA]):
            had = [([c.glyphs for c in s.InputCoverage],
                    {r.SequenceIndex: (lookups[r.LookupListIndex].SubTable[0].Value.XPlacement,
                                       lookups[r.LookupListIndex].SubTable[0].Value.YPlacement) for r in s.PosLookupRecord})
                   for s in lk.SubTable]
            if had == want:
                print('marks: rules were there')
                return False
            raise SystemExit('the font has other mark rules: put back the font from before them (git) and run again')
    chain = lookup(8, 0, None)
    chain.SubTable = [rule(lookups, inputs, moves) for inputs, moves in want]
    chain.SubTableCount = len(chain.SubTable)
    lookups.append(chain)   # last, so after the marks are attached
    gpos.LookupList.LookupCount = len(lookups)
    for fr in gpos.FeatureList.FeatureRecord:
        if fr.FeatureTag == 'mark':
            fr.Feature.LookupListIndex.append(len(lookups) - 1)
            fr.Feature.LookupCount = len(fr.Feature.LookupListIndex)
    print('marks: %d rules added (fatha shapes: %s)' % (len(want), ', '.join(names[FATHA])))
    return True


def main():
    f = TTFont(FONT)
    changed = move_madda(f)
    changed = move_marks(f) or changed
    if changed:
        f.save(FONT)


if __name__ == '__main__':
    main()
