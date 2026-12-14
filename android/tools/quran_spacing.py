#!/usr/bin/env python3
"""Room between letters whose marks run into each other, in every word of the Quran as the app shows it.

    pip install uharfbuzz freetype-py numpy fonttools
    python3 android/tools/quran_spacing.py

Run it after tools/quran_font.py. The Quran font sets the marks above the letters at one height, so where letters
are narrow the marks of two letters side by side run into one sign: a fatha into the madda of the alif after it
("بِمَآ", "فَلَمَّآ"), a damma into the madda of the waw after it and that madda into the small zero on the alif
("قَالُوٓا۟"), a shadda into a sukun. Every word of the Quran (and the surah names), as js/quran.js (Q.show) shows
it, is shaped with HarfBuzz and drawn with FreeType at 64 px per em, as tools/quran_marks.py does, and where marks
of two letters come closer than GAP px:

1. Two letters that join get a tatweel between them: they are drawn apart, still joined, each mark over its own
   letter, as the mushaf stretches a word (a second tatweel where one is not enough). The words that get one are
   written to js/kashida.js, and Q.show puts the tatweels in.
2. Two letters that do not join (after alif, dal, ra, waw, or a small waw after a heh): the letter after gets more
   room, by a rule at the end of the font's mark feature for those glyphs in a row (the letter before with its
   marks, the letter after with its marks), STEP font units at a time until the marks are ROOM_GAP px apart.

Run again, it measures from the font without its own rule and writes the same.
"""
import collections
import pathlib
import sys
import tempfile
import unicodedata

from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import otTables as ot

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import quran_marks as qm  # noqa: E402

FONT = qm.WWW / 'fonts/amiri-quran.ttf'
GAP = 2        # px at 64 px per em: marks closer than 1/32 em get a tatweel between their letters
ROOM_GAP = 4   # and letters that do not join get room until their marks are 1/16 em apart
STEP = 20      # font units of room added at a time
MOST = 3       # tatweels at one place
TATWEEL = qm.TATWEEL
DUAL = set('بتثجحخسشصضطظعغفقكلمنهيئى' + TATWEEL)   # letters that join the letter after them
JOINS = DUAL | set('آأؤإاةدذرزوٱ')                  # letters that join the letter before them


def ours(gpos, i):
    """The SinglePos lookups that lookup i (this tool's rule) uses, if it is this tool's rule."""
    lk = gpos.LookupList.Lookup[i]
    if lk.LookupType != 8 or any(st.Format != 3 for st in lk.SubTable):
        return None
    used = {r.LookupListIndex for st in lk.SubTable for r in st.PosLookupRecord}
    if all(gpos.LookupList.Lookup[u].LookupType == 1 and gpos.LookupList.Lookup[u].SubTable[0].ValueFormat == 4 for u in used):
        return used
    return None


def strip(tt):
    """Take this tool's rule (and its lookups, which are the last ones) out of the font."""
    gpos = tt['GPOS'].table
    lookups = gpos.LookupList.Lookup
    last = len(lookups) - 1
    used = ours(gpos, last)
    if used is None:
        return False
    if sorted(used | {last}) != list(range(last - len(used), last + 1)):
        raise SystemExit('the spacing rule is not at the end of the font: put back the font from before it (git)')
    del lookups[last - len(used):]
    gpos.LookupList.LookupCount = len(lookups)
    for fr in gpos.FeatureList.FeatureRecord:
        fr.Feature.LookupListIndex = [i for i in fr.Feature.LookupListIndex if i < len(lookups)]
        fr.Feature.LookupCount = len(fr.Feature.LookupListIndex)
    return True


def words():
    """every word as Q.show shows it before js/kashida.js, and how often"""
    out = collections.Counter()
    for _, _, ayah in qm.ayahs():
        out.update(qm.rules(ayah).split(' '))
    index = qm.json.loads((qm.WWW / 'data/index.json').read_text(encoding='utf-8'))
    out.update(qm.rules(s['ar']) for s in index['surahs'])
    return out


def places(font, gids, clusters, pos):
    """For each two letters whose marks are too near: (first cluster, cluster after it)."""
    starts = sorted(set(clusters))
    for i, j in font.pairs(gids, clusters, pos):
        c1 = min(clusters[i], clusters[j])
        if clusters[i] != clusters[j] and c1 != starts[-1]:
            yield c1, starts[starts.index(c1) + 1]


def joins(w, c1, c2):
    """Do the letters of the clusters at c1 and c2 join (so a tatweel can go between)?"""
    last = [ch for ch in w[c1:c2] if unicodedata.category(ch) != 'Mn']
    return bool(last) and last[-1] in DUAL and w[c2] in JOINS


def stretch(font, w):
    """The word with tatweels between joined letters whose marks are too near."""
    for _ in range(MOST):
        gids, clusters, pos = font.shape(w)
        at = {c2 for c1, c2 in places(font, gids, clusters, pos) if joins(w, c1, c2)}
        if not at:
            break
        for c2 in sorted(at, reverse=True):
            w = w[:c2] + TATWEEL + w[c2:]
    return w


def write_kashida(found):
    body = ' '.join(sorted(stretched_marked(w, s) for w, s in found.items()))
    qm.KASHIDA.write_text(
        '/* Made by tools/quran_spacing.py: the words of the Quran that js/quran.js (Q.show) draws with a tatweel,\n'
        '   "+" where it goes (between two joined letters whose marks the Quran font would run into each other). */\n'
        "window.Pawan.kashida = '%s';\n" % body, encoding='utf-8')


def stretched_marked(w, s):
    """the stretched word s with "+" for each tatweel it has more than w"""
    out, i = [], 0
    for ch in s:
        if i < len(w) and ch == w[i]:
            out.append(ch)
            i += 1
        else:
            out.append('+')
    assert i == len(w) and ''.join(out).replace('+', TATWEEL) == s
    return ''.join(out)


def room(font, ws):
    """{(glyphs of the letter before, glyphs of the letter after): font units of room} for letters that do not join"""
    need, todo = collections.Counter(), []
    for w in ws:
        gids, clusters, pos = font.shape(w)
        glyphs = collections.OrderedDict()   # cluster -> its glyphs (index), in the text's order
        for k in range(len(gids) - 1, -1, -1):
            glyphs.setdefault(clusters[k], []).append(k)
        name = lambda c: tuple(font.order[gids[k]] for k in glyphs[c])
        starts = list(glyphs)
        after = dict(zip(starts, starts[1:]))
        # the letter after a letter it does not join -> (its rule, its first glyph, which gets the room)
        here = {c2: ((name(c1), name(c2)), glyphs[c2][0]) for c1, c2 in after.items() if not joins(w, c1, c2)}
        if any(c2 in here for _, c2 in places(font, gids, clusters, pos)):
            todo.append((gids, clusters, pos, after, here))
    for _ in range(40):
        grow = set()
        for gids, clusters, pos, after, here in todo:
            more = {g: need[k] for k, g in here.values() if need[k]}
            for i, j in font.pairs(gids, clusters, pos, more):
                c2 = after.get(min(clusters[i], clusters[j]))
                if clusters[i] != clusters[j] and c2 in here:
                    grow.add(here[c2][0])
        if not grow:
            break
        for k in grow:
            need[k] += STEP
    return need


def coverage(*glyphs):
    c = ot.Coverage()
    c.glyphs = list(glyphs)
    return c


def add_rule(tt, need):
    gpos = tt['GPOS'].table
    lookups = gpos.LookupList.Lookup
    single = {}
    for amount in sorted(set(need.values())):
        st = ot.SinglePos()
        st.Format, st.ValueFormat = 1, 0x4   # x advance
        st.Coverage = coverage(*sorted({k[1][0] for k, a in need.items() if a == amount}, key=tt.getGlyphID))
        st.Value = ot.ValueRecord()
        st.Value.XAdvance = amount
        lk = ot.Lookup()
        lk.LookupType, lk.LookupFlag, lk.SubTable, lk.SubTableCount = 1, 0, [st], 1
        lookups.append(lk)
        single[amount] = len(lookups) - 1
    chain = ot.Lookup()
    chain.LookupType, chain.LookupFlag, chain.SubTable = 8, 0, []
    for (before, after), amount in sorted(need.items()):
        st = ot.ChainContextPos()
        st.Format = 3
        st.BacktrackCoverage = [coverage(g) for g in reversed(before)]
        st.InputCoverage = [coverage(after[0])]
        st.LookAheadCoverage = [coverage(g) for g in after[1:]]
        st.BacktrackGlyphCount, st.InputGlyphCount, st.LookAheadGlyphCount = len(before), 1, len(after) - 1
        rec = ot.PosLookupRecord()
        rec.SequenceIndex, rec.LookupListIndex = 0, single[amount]
        st.PosLookupRecord, st.PosCount = [rec], 1
        chain.SubTable.append(st)
    chain.SubTableCount = len(chain.SubTable)
    lookups.append(chain)   # last, so after the marks are placed
    gpos.LookupList.LookupCount = len(lookups)
    for fr in gpos.FeatureList.FeatureRecord:
        if fr.FeatureTag == 'mark':
            fr.Feature.LookupListIndex.append(len(lookups) - 1)
            fr.Feature.LookupCount = len(fr.Feature.LookupListIndex)


def main():
    tt = TTFont(FONT)
    before = tt['GPOS'].compile(tt)
    had = strip(tt)
    with tempfile.TemporaryDirectory() as tmp:
        bare = pathlib.Path(tmp) / 'bare.ttf'
        tt.save(bare)
        font = qm.Font(bare, GAP // 2)
        count = words()
        found = {w: s for w in count if (s := stretch(font, w)) != w}
        write_kashida(found)
        print('tatweels: %d words (%d times in the Quran), %d tatweels'
              % (len(found), sum(count[w] for w in found), sum(s.count(TATWEEL) - w.count(TATWEEL) for w, s in found.items())))
        need = room(qm.Font(bare, ROOM_GAP // 2), [found.get(w, w) for w in count])
    if need:
        add_rule(tt, need)
    same = tt['GPOS'].compile(tt) == before
    if not same:
        tt.save(FONT)
    print('room: %d places in the font (%s units), rule %s' % (
        len(need), ', '.join('%d x%d' % (a, n) for a, n in sorted(collections.Counter(need.values()).items())),
        'was there' if same else 'made again' if had else 'added'))


if __name__ == '__main__':
    main()
