#!/usr/bin/env python3
"""Adds «تەفسیرا ساناهی» to app/src/main/assets/www/data/q/<n>.json from the printed book's PDF.

The book: التفسیر المیسر (a group of scholars, supervised by Dr. Abdullah al-Turki), Kurmanji translation by
Mamosta Tahsin Ibrahim Doski, 2nd edition 1429 AH / 2008. It is added with his permission, under his name and
with the words unchanged: this tool only turns the PDF's old font codes back into Unicode letters.

    python3 -I android/tools/build_sanahi.py /path/to/sanahi.pdf

Run it after build_quran_data.py (which keeps these fields when it rewrites the files). Needs pdfplumber, pypdf
and fontTools. Each surah file gets:
    t4  [the explanation of each ayah]; "" for the later ayahs of a group
    g4  [[first, last], ...] ayahs the book explains together, "(١-٤)" or "(٨، ٩)"; the text is on the first one
    i4  the words the book puts before the first ayah (only al-Fatiha has some)

How the PDF is read: the book was set with old Kurdish Mac fonts (Abd-Halabja, Abd-Kerkuk) whose glyphs carry no
Unicode, so each glyph is looked up by its name in the embedded font and mapped by the table G below. The names
are not reliable (the glyph called afii57410, alef madda, is drawn as Kurdish keheh), so the table was made by
looking at the drawn shapes. Letters are put in order by their place on the line, right to left; a space is a
gap of more than 0.15 em (the PDF's own space glyphs are drawn in the wrong places); numbers read left to right.
Surahs start at the headings set in Abd-Kerkuk; each ayah's explanation starts at its number in brackets.
"""
import collections
import io
import json
import pathlib
import re
import sys

import pdfplumber
import pypdf
from fontTools import agl
from fontTools.ttLib import TTFont

ROOT = pathlib.Path(__file__).resolve().parents[1] / 'app/src/main/assets/www/data'
FIRST_PAGE = 8          # pages before this are the title and the translator's preface

# glyph name -> text, from the drawn shapes; names not listed here are standard and go through the AGL
G = {
    'afii52364': 'ی', 'afii52400': 'آ', 'afii52957': 'پ', 'afii57369': 'ڤ', 'afii57371': 'ڤ', 'afii57372': 'ڤ',
    'afii57447': 'ە', 'afii57555': 'ی', 'afii62754': 'أ', 'afii62755': 'ؤ', 'afii62756': 'إ', 'afii62757': 'ئ',
    'afii62758': 'ئ', 'afii62760': 'ا', 'afii62761': 'ب', 'afii62762': 'ب', 'afii62763': 'ب', 'afii62764': 'ة',
    'afii62765': 'ت', 'afii62766': 'ت', 'afii62767': 'ت', 'afii62768': 'ث', 'afii62769': 'ث', 'afii62770': 'ث',
    'afii62771': 'ج', 'afii62772': 'ج', 'afii62773': 'ج', 'afii62774': 'ح', 'afii62775': 'ح', 'afii62776': 'ح',
    'afii62777': 'خ', 'afii62778': 'خ', 'afii62780': 'د', 'afii62781': 'ذ', 'afii62782': 'ر', 'afii62783': 'ز',
    'afii62784': 'س', 'afii62785': 'س', 'afii62786': 'س', 'afii62787': 'ش', 'afii62788': 'ش', 'afii62789': 'ش',
    'afii62790': 'ص', 'afii62791': 'ص', 'afii62792': 'ص', 'afii62793': 'ض', 'afii62794': 'ض', 'afii62796': 'ط',
    'afii62797': 'ط', 'afii62799': 'ظ', 'afii62800': 'ظ', 'afii62802': 'ع', 'afii62803': 'ع', 'afii62804': 'ع',
    'afii62805': 'غ', 'afii62806': 'غ', 'afii62807': 'غ', 'afii62808': 'ف', 'afii62809': 'ف', 'afii62810': 'ف',
    'afii62811': 'ق', 'afii62812': 'ق', 'afii62813': 'ق', 'afii62815': 'ک', 'afii62816': 'ک', 'afii62817': 'ل',
    'afii62818': 'ل', 'afii62819': 'ل', 'afii62820': 'م', 'afii62821': 'م', 'afii62822': 'م', 'afii62823': 'ن',
    'afii62824': 'ن', 'afii62825': 'ن', 'afii62827': 'ه', 'afii62828': 'ە', 'afii62829': 'و', 'afii62830': 'ی',
    'afii62831': 'ی', 'afii62832': 'ی', 'afii62833': 'ی', 'afii62836': 'لأ', 'afii62838': 'لإ', 'afii62840': 'لا',
    'afii62841': 'لا', 'afii62884': 'َّ', 'afii62956': 'پ', 'afii62958': 'پ', 'afii62959': 'چ',
    'afii62960': 'چ', 'afii62961': 'چ', 'afii62962': 'ژ', 'afii62965': 'گ', 'afii62966': 'گ', 'afii62967': 'گ',
    'tatweel': '', 'uni06c6': 'ۆ', 'uni06ce': 'ێ', 'unifbda': 'ۆ', 'uniE001': 'ڕ', 'uniE004': 'ێ', 'uniE005': 'ێ',
    'uniE006': 'ێ', 'uniFBFE': 'ی', 'uniFBFF': 'ی',
    'afii57410': 'ک', 'afii57443': 'ک', 'afii57449': 'ی', 'afii57450': 'ی', 'afii57470': 'ه',
}
MARK = re.compile('[ً-ْٰ]+')
MIRROR = str.maketrans('()[]{}«»', ')(][}{»«')
NUMBER = re.compile('[٠-٩0-9]+(?:[،,.٫/][٠-٩0-9]+)*')   # "45،46" set without a space is one left-to-right run
DIGITS = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
AYAH = re.compile(r'\(\s*([٠-٩]+(?:\s*[،,\-–]\s*[٠-٩]+)*)\s*\)')


def text_of(glyph):
    if glyph in G:
        return G[glyph]
    u = agl.toUnicode(glyph)
    if not u:
        raise SystemExit(f'unknown glyph {glyph}')
    return u


class Fonts:
    """code -> glyph name for every font embedded in the PDF, by its BaseFont name."""

    def __init__(self, path):
        self.maps = {}
        for page in pypdf.PdfReader(path).pages:
            for ref in ((page.get('/Resources') or {}).get('/Font') or {}).values():
                f = ref.get_object()
                name = str(f.get('/BaseFont')).lstrip('/')
                fd = f.get('/FontDescriptor')
                ff = fd.get_object().get('/FontFile2') if fd else None
                if name in self.maps or ff is None:
                    continue
                font = TTFont(io.BytesIO(ff.get_object().get_data()))
                t = font['cmap'].getcmap(1, 0)
                if t:
                    self.maps[name] = dict(t.cmap)
                else:
                    t = font['cmap'].getcmap(3, 0)
                    self.maps[name] = {c & 0xFF: g for c, g in t.cmap.items()} if t else {}

    def text(self, c):
        t, fn = c['text'], c['fontname']
        if t.startswith('(cid:'):
            code = int(t[5:-1])
        elif len(t) == 1:
            try:  # pdfminer reads the codes above 127 as Windows-1252
                code = t.encode('cp1252')[0] if ord(t) >= 128 else ord(t)
            except UnicodeEncodeError:
                code = ord(t)
        else:
            return t
        g = self.maps.get(fn, {}).get(code)
        if g is None:
            if '++' not in fn and code < 128:
                return t        # plain punctuation in the MacRoman subsets
            raise SystemExit(f'no glyph for {code} in {fn}')
        return ' ' if g == 'space' else text_of(g)


def kind(fontname):
    b = fontname.split('+')[-1]
    return 'H' if 'Kerkuk' in b else 'N' if 'Halabja-New' in b else 'B'


def lines_of(page, fonts):
    rows = collections.defaultdict(list)
    for c in page.chars:
        rows[round((c['top'] + c['bottom']) / 6)].append(c)
    merged = []
    for k in sorted(rows):
        if merged and k - merged[-1][0] <= 1:
            merged[-1][1].extend(rows[k]); merged[-1][0] = k
        else:
            merged.append([k, list(rows[k])])
    for _, cs in merged:
        items, seen = [], set()
        for c in cs:
            key = (c['text'], c['fontname'], round(c['x0']), round(c['top']))
            if key in seen:
                continue        # headings are drawn several times over (fake bold)
            seen.add(key)
            t = fonts.text(c)
            if t and not t.strip():
                continue
            items.append((c, t.translate(MIRROR)))
        bases = sorted([x for x in items if not MARK.fullmatch(x[1])], key=lambda x: -x[0]['x1'])
        texts = [t for _, t in bases]
        for c, t in items:      # a vowel mark follows the letter it sits on
            if not MARK.fullmatch(t) or not bases:
                continue
            mid = (c['x0'] + c['x1']) / 2
            i = min(range(len(bases)), key=lambda i: 0 if bases[i][0]['x0'] <= mid <= bases[i][0]['x1']
                    else min(abs(bases[i][0]['x0'] - mid), abs(bases[i][0]['x1'] - mid)))
            texts[i] += t
        s, prev, kinds = '', None, collections.Counter()
        for (c, _), t in zip(bases, texts):
            if prev is not None and prev['x0'] - c['x1'] > c['size'] * 0.15:
                s += ' '
            s += t
            kinds[kind(c['fontname'])] += 1
            prev = c
        s = ' '.join(NUMBER.sub(lambda m: m.group(0)[::-1], s).split())
        if s:
            yield (kinds.most_common(1)[0][0], s)


def main():
    pdf_path = sys.argv[1]
    counts = [s['c'] for s in json.loads((ROOT / 'index.json').read_text())['surahs']]
    fonts = Fonts(pdf_path)
    surahs = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages[FIRST_PAGE - 1:]:
            for k, t in lines_of(page, fonts):
                if k == 'N' and re.fullmatch('[٠-٩]+', t):
                    continue    # page number
                if k == 'H':
                    surahs.append([]); continue
                surahs[-1].append(t)
    assert len(surahs) == 114, len(surahs)
    notes = []
    for n, lines in enumerate(surahs, 1):
        text = ''
        for t in lines:         # "=" marks a sentence running on over the page break
            text = text[:-1] + t[1:] if text.endswith('=') and t.startswith('=') else (text + ' ' + t).strip()
        # the book's own forms of ێ and ۆ: a yeh or waw with a fatha over it
        text = text.replace('یَ', 'ێ').replace('وَ', 'ۆ')
        pieces, last, expect, intro, cur = [], 0, 1, '', None
        for m in AYAH.finditer(text):
            nums = [int(x.translate(DIGITS)) for x in re.findall('[٠-٩]+', m.group(1))]
            a, b = min(nums), max(nums)   # "(٦٨، ٧١)" too means 68 to 71
            if b > counts[n - 1] or b - a > 20 or not expect <= a <= expect + 3:
                notes.append(f'{n}: kept {m.group(0)} as text (waiting for ayah {expect})')
                continue
            if a > expect:      # a number the book left out: the explanation before it covers that ayah too
                notes.append(f'{n}:{expect}-{a - 1} explained with ayah {cur[0]}')
                cur = (cur[0], a - 1)
            if cur is None:
                intro = text[last:m.start()]
            else:
                pieces.append((cur, text[last:m.start()]))
            cur, last, expect = (a, b), m.end(), b + 1
        pieces.append((cur, text[last:]))
        assert expect == counts[n - 1] + 1, (n, expect)
        t4, g4 = [''] * counts[n - 1], []
        for (a, b), chunk in pieces:
            t4[a - 1] = ' '.join(chunk.split())
            assert t4[a - 1], (n, a)
            if b > a:
                g4.append([a, b])
        f = ROOT / f'q/{n}.json'
        d = json.loads(f.read_text())
        d['t4'] = t4
        d.pop('g4', None); d.pop('i4', None)
        if g4:
            d['g4'] = g4
        if intro.strip():
            d['i4'] = ' '.join(intro.split())
        f.write_text(json.dumps(d, ensure_ascii=False, separators=(',', ':')))
    print('\n'.join(notes))
    print('ok: 114 surahs')


if __name__ == '__main__':
    main()
