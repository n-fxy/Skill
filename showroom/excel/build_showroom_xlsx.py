"""Build the showroom Excel workbook (Kurdish Badini, right to left).

Usage:
    python build_showroom_xlsx.py OUT.xlsx [contracts.json] [search_plate]

contracts.json is a list of contracts in the web app's shape (see showroom/index.html).
Without it, one example row is written. Only Excel 2007-era functions are used, so the
workbook works in Excel 2010+, Excel on phones, LibreOffice and Google Sheets.
"""
import json
import sys
from copy import copy
import datetime as dt

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.datavalidation import DataValidation

N = 2000                 # contract rows prepared with formulas
R1, R2 = 2, 2 + N - 1    # data rows on the contracts sheet
FONT = 'Arial'
BLUE, RED, YEL, GREY, PAPER, LINE = '1D4F91', 'C62A2F', 'FFF2B3', 'EEF1F6', 'FBF0B8', 'C9D2E3'

SG, SC, SH, SP, SS, SPR, SET = ('ڕێنمایی', 'گرێبەست', 'مێژوویا ترومبێلێ', 'کڕیار و فروشیار',
                                'پوختە', 'چاپا گرێبەستێ', 'ڕێکخستن')
SR = 'گەڕیان'
q = lambda s: "'" + s + "'"

# key, header, width, kind
COLS = [
    ('no', 'ژمارا گرێبەستێ', 12, 'text'), ('type', 'جۆرێ ڕێکەفتنێ', 12, 'text'),
    ('date', 'مێژوو', 12, 'date'), ('day', 'ڕۆژ', 11, 'f'), ('time', 'دەمژمێر', 9, 'time'),
    ('s_name', 'ناڤێ فروشیاری', 22, 'text'), ('s_phone', 'موبایلا فروشیاری', 14, 'text'),
    ('s_addr', 'فروشیار ل کیڤە دژیت', 14, 'text'),
    ('b_name', 'ناڤێ بکری', 22, 'text'), ('b_phone', 'موبایلا بکری', 14, 'text'),
    ('b_addr', 'بکر ل کیڤە دژیت', 14, 'text'),
    ('owner', 'ناڤێ خودانێ سەنەوییێ', 22, 'text'), ('ownerPhone', 'موبایلا خودانێ سەنەوییێ', 14, 'text'),
    ('ownerAddr', 'خودانێ سەنەوییێ ل کیڤە دژیت', 14, 'text'),
    ('plate', 'ژمارا ترومبێلێ', 14, 'text'), ('make', 'جۆر', 14, 'text'), ('year', 'مودێل', 8, 'text'),
    ('color', 'ڕەنگ', 9, 'text'), ('engine', 'ژمارا ماتۆری', 14, 'text'), ('engineOk', 'ژمارا ماتۆری درستە؟', 11, 'text'),
    ('vin', 'ژمارا شاسی', 22, 'text'), ('vinOk', 'ژمارا شاسی درستە؟', 11, 'text'),
    ('p2', 'گهورین: ژمارا ترومبێلا دوویێ', 16, 'text'), ('m2', 'گهورین: جۆر', 14, 'text'),
    ('y2', 'گهورین: مودێل', 9, 'text'), ('v2', 'گهورین: شاسی', 20, 'text'), ('c2', 'گهورین: ڕەنگ', 9, 'text'),
    ('buy', 'ب چەندێ هاتیە کڕین ($)', 12, 'usd'), ('price', 'ب چەندێ هاتیە فروتن ($)', 12, 'usd'),
    ('profit', 'فایدە ($)', 11, 'f'), ('paid', 'وەرگرتی ($)', 11, 'usd'), ('rem', 'مای ($)', 11, 'f'),
    ('due', 'هەتا مێژوویا', 12, 'date'), ('fine', 'غەرامە (دینار)', 13, 'iqd'),
    ('fineSt', 'غەرامە: واصل / غیر واصل', 13, 'text'),
    ('notes', 'تێبینی ٣', 30, 'text'), ('writer', 'نڤیسەر', 16, 'text'),
]
HELP = ['pk', 'vk', 'pk2', 'vk2', 'sort', 'vinhit', 'vinrow', 'vplate', 'side', 'hrank', 'salerank',
        'sellhit', 'buyhit', 'prank', 'debt', 'drank', 'fine1', 'frank', 'shit', 'srank']
SEARCH_IN = ('no', 'plate', 'p2', 'vin', 'v2', 's_name', 's_phone', 'b_name', 'b_phone',
             'owner', 'ownerPhone', 'make', 'm2')   # fields the search sheet looks in
SROWS = 50                                            # result rows on the search sheet
CALC = ('day', 'profit', 'rem')   # computed columns on the contracts sheet
OK_VALUES, FINE_VALUES = ('درستە', 'نە درستە'), ('واصل', 'غیر واصل')
C = {k: L(i + 1) for i, (k, *_r) in enumerate(COLS)}
for j, k in enumerate(HELP):
    C[k] = L(len(COLS) + j + 1)
FMT = {'date': 'd/m/yyyy', 'time': 'h:mm', 'usd': '$#,##0', 'iqd': '#,##0', 'int': '#,##0', 'text': '@'}

def rg(k):  # data range of a contracts column
    return f"{q(SC)}!${C[k]}${R1}:${C[k]}${R2}"

def cr(k):  # whole contracts column, for INDEX by row number
    return f"{q(SC)}!${C[k]}:${C[k]}"

AR_DIGITS = '٠١٢٣٤٥٦٧٨٩'
def norm(ref):
    """Plate key: no spaces or separators, Kurdish/Arabic digits as 0-9, upper case."""
    e = f'TRIM({ref})'
    for ch in (' ', '-', '/', '.'):
        e = f'SUBSTITUTE({e},"{ch}","")'
    for i, d in enumerate(AR_DIGITS):
        e = f'SUBSTITUTE({e},"{d}","{i}")'
    return f'UPPER({e})'

thin = Side(style='thin', color=LINE)
BOX = Border(left=thin, right=thin, top=thin, bottom=thin)
def font(**k):
    k.setdefault('name', FONT)
    return Font(**k)
def fill(c):
    return PatternFill('solid', start_color=c, end_color=c)
RIGHT = Alignment(horizontal='right', vertical='center', wrap_text=True, readingOrder=2)
CENTER = Alignment(horizontal='center', vertical='center', wrap_text=True, readingOrder=2)

def style(c, size=11, bold=False, color='14213A', bg=None, al=RIGHT, fmt=None, border=True):
    c.font = font(size=size, bold=bold, color=color)
    c.alignment = al
    if bg:
        c.fill = fill(bg)
    if fmt:
        c.number_format = fmt
    if border:
        c.border = BOX

def title(ws, text, sub, width_to):
    ws.merge_cells(f'A1:{width_to}1')
    c = ws['A1']; c.value = text; style(c, 20, True, BLUE, border=False)
    ws.row_dimensions[1].height = 34
    ws.merge_cells(f'A2:{width_to}2')
    c = ws['A2']; c.value = sub; style(c, 11, False, '56627A', border=False)
    ws.row_dimensions[2].height = 30

def rtl(ws, tab):
    ws.sheet_view.rightToLeft = True
    ws.sheet_properties.tabColor = tab

def input_cell(ws, ref, size=16):
    c = ws[ref]
    c.font = font(size=size, bold=True, color='111111')
    c.fill = fill(YEL)
    c.alignment = CENTER
    c.number_format = '@'
    med = Side(style='medium', color='111111')
    c.border = Border(left=med, right=med, top=med, bottom=med)


def make_workbook(contracts, search_plate, people_key, print_no, shop=None):
    wb = Workbook()
    try:
        wb._named_styles['Normal'].font = Font(name=FONT, size=11)
    except Exception:
        pass

    # ---------------- guide ----------------
    g = wb.active; g.title = SG; rtl(g, BLUE)
    g.column_dimensions['A'].width = 4; g.column_dimensions['B'].width = 100
    g['B1'] = 'سیستەمێ مەعرەزێ — Excel'; style(g['B1'], 22, True, BLUE, border=False)
    lines = [
        ('چاوا کار دکەت', True),
        ('1. هەر گرێبەستەکا نوی ل سەر ڕێزەکا نوی ل پەرا «گرێبەست» بنڤیسە (ژ ڕێزا 2 دەستپێدکەت).', False),
        ('2. پەرا «گەڕیان»: هەر تشتەکی بنڤیسە، ژمارا ترومبێلێ، ناڤ، موبایل، ژمارا شاسی یان ژمارا گرێبەستێ. پارچەک ژی بەسە (وەک 28143). هەمی گرێبەستێن تێدا دیار دبن.', False),
        ('3. پەرا «مێژوویا ترومبێلێ»: ژمارا ترومبێلێ (یان پارچەکا وێ) ل خانەیا زەر بنڤیسە. هەمی گرێبەست، خودانێ ئێکێ، خودانێ نوکە و جیاوازیا بهای دیار دبن.', False),
        ('4. پەرا «کڕیار و فروشیار»: ناڤ یان موبایلا کەسەکی بنڤیسە، هەمی کڕین و فروتنێن وی دیار دبن.', False),
        ('5. پەرا «پوختە»: کۆیێ کڕین و فروتنێ، فایدە، لیستا پارێن مای ل سەر خەلکی و لیستا غەرامێن غیر واصل.', False),
        ('6. پەرا «چاپا گرێبەستێ»: ژمارا گرێبەستێ بنڤیسە، گرێبەست وەکی کاغەزێ دیار دبیت، پاشی Ctrl+P بۆ چاپکرنێ.', False),
        ('7. پەرا «ڕێکخستن»: ناڤێ مەعرەزێ، موبایل، ئینستاگرام، تێبینیێن گرێبەستێ و لیستێن هەلبژارتنێ (جۆر، ڕەنگ...).', False),
        ('', False),
        ('خانە و ڕەنگ', True),
        ('خانێن زەر: تو دنڤیسی. ستوونێن خۆلەمێشی ل پەرا «گرێبەست» (ڕۆژ، فایدە، مای) ب خۆ دهێنە حسابکرن، دەست نەدەیێ.', False),
        ('ژمارا ترومبێلێ ب هەر شێوەیەکی بنڤیسە: 24 M 28143 یان 24M28143 یان ب ژمارێن کوردی، هەمی وەکی ئێک دهێنە ناسین.', False),
        ('ئەگەر ژمارا شاسی ل گرێبەستان هاتبیتە نڤیسین، ترومبێل دەمێ ژمارا وێ دهێتە گوهۆڕین ژی هەمان مێژوو دمینیت.', False),
        ('ل گهورینێ: ترومبێلا لایێ دوویێ ل ستوونێن «گهورین» بنڤیسە، ئەو ژی ل مێژوویا خۆ دیار دبیت.', False),
        ('', False),
        ('تێبینی', True),
        (f'ئەڤ فایلە بۆ {N} گرێبەستان ئامادەیە. ستوونێن {C[HELP[0]]} هەتا {C[HELP[-1]]} ڤەشارتینە و حسابێن گەڕیانێ تێدا نە، ژێ نەبە.', False),
        ('دکاری ڕێزان ژێببەی یان ڕێکبێخی. Excel 2010 یان نووتر، Excel ل سەر مۆبایلێ، LibreOffice و Google Sheets.', False),
        ('ژ سیستەمێ وێبێ (سیستەمێ مەعرەزێ) دکاری گرێبەستان وەکی CSV داگری و ل ڤێرە ژ ڕێزا 2 بکەیە د ناڤ دا (Paste).', False),
    ]
    for i, (t, h) in enumerate(lines, start=3):
        c = g[f'B{i}']; c.value = t
        style(c, 14 if h else 12, h, BLUE if h else '14213A', border=False)
        g.row_dimensions[i].height = 26 if h else 34

    # ---------------- settings ----------------
    st = wb.create_sheet(SET); rtl(st, '7A4A00')
    title(st, 'ڕێکخستن', 'زانیاریێن مەعرەزێ ل سەر گرێبەستا چاپکری، تێبینی و لیستێن هەلبژارتنێ. خانێن زەر بگوهۆڕە.', 'I')
    st.column_dimensions['A'].width = 22; st.column_dimensions['B'].width = 70; st.column_dimensions['C'].width = 3
    shop = shop or {}
    info = [('ناڤێ مەعرەزێ', shop.get('name', 'مەعرەزا ترومبێلان')), ('ناڤ و نیشان', shop.get('addr', 'زاخۆ')),
            ('موبایل', shop.get('phone', '')), ('نڤیسەرێ گرێبەستان', shop.get('writer', '')),
            ('ئینستاگرام', shop.get('instagram', ''))]
    for i, (lab, val_) in enumerate(info, start=3):
        st[f'A{i}'] = lab; style(st[f'A{i}'], bold=True)
        st[f'B{i}'] = val_; style(st[f'B{i}'], bg=YEL, fmt='@')
    st['A8'] = 'تێبینیێن گرێبەستێ'; style(st['A8'], 13, True, BLUE, border=False)
    st['B8'] = 'ئەڤ تێبینیە ل سەر هەمی گرێبەستان دهێنە چاپکرن. تێبینیا ٣ ل فۆرمێ بۆ هەر گرێبەستەکێ دهێتە نڤیسین.'
    style(st['B8'], 10, color='56627A', border=False)
    NOTES = ['فروشیار بەرپرسە ژ غەراما و تەحویلا سیارێ و برین و قولپینێ.',
             'سیارە پشتی ترائێ فحم × فحم.']
    for i, t in enumerate(NOTES, start=9):
        st[f'A{i}'] = f'تێبینی {"١٢"[i - 9]}'; style(st[f'A{i}'])
        st[f'B{i}'] = t; style(st[f'B{i}'], bg=YEL)
        st.row_dimensions[i].height = 40
    lists = {
        'E': ('جۆرێ ڕێکەفتنێ', ['فروتن', 'گهورین']),
        'F': ('ماتۆر / شاسی', list(OK_VALUES)),
        'G': ('غەرامە', list(FINE_VALUES)),
        'H': ('ڕەنگ', ['سپی', 'ڕەش', 'زیڤی', 'خۆلەمێشی', 'سۆر', 'شین', 'کەسک', 'قاوەیی', 'بێژ', 'زەر']),
        'I': ('جۆرێن ترومبێلان', ['MG5', 'MG ZS', 'MG RX5', 'Toyota Land Cruiser', 'Toyota Camry', 'Toyota Corolla',
                                'Toyota Hilux', 'Hyundai Elantra', 'Hyundai Sonata', 'Hyundai Tucson', 'Hyundai Santa Fe',
                                'Kia Sportage', 'Kia K5', 'Kia Cerato', 'Nissan Patrol', 'Nissan Sunny', 'Chevrolet Malibu',
                                'Chevrolet Tahoe', 'GMC Yukon', 'Ford Taurus', 'Changan CS35', 'Geely Coolray', 'Haval H6']),
    }
    st['E16'] = 'لیستێن هەلبژارتنێ: دکاری ناڤان زێدە بکەی (هەتا ڕێزا 45).'
    st.merge_cells('E16:I16'); style(st['E16'], 10, color='56627A', border=False)
    for col, (head, vals) in lists.items():
        st.column_dimensions[col].width = 18 if col != 'I' else 22
        st[f'{col}17'] = head; style(st[f'{col}17'], bold=True, color='FFFFFF', bg=BLUE, al=CENTER)
        for i in range(18, 46):
            c = st[f'{col}{i}']
            c.value = vals[i - 18] if i - 18 < len(vals) else None
            style(c, bg=YEL)

    # ---------------- contracts ----------------
    ws = wb.create_sheet(SC, 1); rtl(ws, BLUE)
    tips = {'plate': 'وەک 24 M 28143', 'type': 'فروتن یان گهورین', 'date': 'وەک 29/7/2026',
            'time': 'وەک 19:30', 'buy': 'مە ب چەندێ کڕیە، ب دۆلار', 'price': 'مە ب چەندێ فروتیە، ب دۆلار',
            'paid': 'ئەو پارێ ژ بکری هاتیە وەرگرتن', 'fine': 'ب دینار، تنێ ژمارە',
            'vin': 'ژمارا شاسی ترومبێلێ ب یێن جودا ڤە گرێددەت دەمێ ژمارا وێ دهێتە گوهۆڕین',
            'p2': 'تنێ ل گهورینێ: ژمارا ترومبێلا کو بکر ددەتە فروشیاری'}
    for k, head, w, kind in COLS:
        c = ws[f'{C[k]}1']; c.value = head
        style(c, 11, True, 'FFFFFF', BLUE if kind != 'f' else '5A6E93', CENTER)
        ws.column_dimensions[C[k]].width = w
        if k in tips:
            c.comment = Comment(tips[k], 'سیستەم')
    for k in HELP:
        ws[f'{C[k]}1'] = k; style(ws[f'{C[k]}1'], 9, color='888888')
    ws.row_dimensions[1].height = 44
    HK, HV, PK, SK = f"{q(SH)}!$M$3", f"{q(SH)}!$M$4", f"{q(SP)}!$M$3", f"{q(SR)}!$M$3"
    c_ = C
    def rr(k):
        return f'${c_[k]}${R1}:${c_[k]}${R2}'
    fixed = {k: kind for k, _h, _w, kind in COLS}
    for r in range(R1, R2 + 1):
        F = {
            'day': f'=IF(ISNUMBER({c_["date"]}{r}),CHOOSE(WEEKDAY({c_["date"]}{r}),"ئێکشەمبی","دووشەمبی","سێشەمبی","چارشەمبی","پێنجشەمبی","ئەینی","شەمبی"),"")',
            'rem': f'=IF(ISNUMBER({c_["price"]}{r}),MAX(0,{c_["price"]}{r}-N({c_["paid"]}{r})),"")',
            'profit': f'=IF(AND(ISNUMBER({c_["buy"]}{r}),ISNUMBER({c_["price"]}{r})),{c_["price"]}{r}-{c_["buy"]}{r},"")',
            'pk': '=' + norm(f'{c_["plate"]}{r}'),
            'vk': f'=UPPER(SUBSTITUTE(TRIM({c_["vin"]}{r})," ",""))',
            'pk2': '=' + norm(f'{c_["p2"]}{r}'),
            'vk2': f'=UPPER(SUBSTITUTE(TRIM({c_["v2"]}{r})," ",""))',
            'sort': f'=IF(AND({c_["plate"]}{r}="",{c_["vin"]}{r}="",{c_["p2"]}{r}=""),"",IF(ISNUMBER({c_["date"]}{r}),{c_["date"]}{r},0)+IF(ISNUMBER({c_["time"]}{r}),MOD({c_["time"]}{r},1),0)+ROW()/10000000)',
            'vinhit': f'=IF({HK}="","",IF(AND({c_["pk"]}{r}={HK},{c_["vk"]}{r}<>""),{c_["vk"]}{r},IF(AND({c_["pk2"]}{r}={HK},{c_["vk2"]}{r}<>""),{c_["vk2"]}{r},"")))',
            'vinrow': f'=IF({c_["vinhit"]}{r}="","",ROW())',
            # plates that carry the searched car's chassis number: links a later plate or an exchange
            'vplate': f'=IF({HV}="","",IF(AND({c_["vk"]}{r}<>"",{c_["vk"]}{r}={HV}),{c_["pk"]}{r},IF(AND({c_["vk2"]}{r}<>"",{c_["vk2"]}{r}={HV}),{c_["pk2"]}{r},"")))',
            'side': (f'=IF(OR({HK}="",{c_["sort"]}{r}=""),"",IF(OR({c_["pk"]}{r}={HK},AND({c_["vk"]}{r}<>"",OR({c_["vk"]}{r}={HK},{c_["vk"]}{r}={HV})),'
                     f'AND({c_["pk"]}{r}<>"",{HV}<>"",SUMPRODUCT(--({rr("vplate")}={c_["pk"]}{r}))>0)),1,'
                     f'IF(OR(AND({c_["pk2"]}{r}<>"",{c_["pk2"]}{r}={HK}),AND({c_["vk2"]}{r}<>"",OR({c_["vk2"]}{r}={HK},{c_["vk2"]}{r}={HV})),'
                     f'AND({c_["pk2"]}{r}<>"",{HV}<>"",SUMPRODUCT(--({rr("vplate")}={c_["pk2"]}{r}))>0)),2,"")))'),
            'hrank': f'=IF({c_["side"]}{r}="","",SUMPRODUCT(ISNUMBER({rr("side")})*({rr("sort")}<={c_["sort"]}{r})))',
            'salerank': f'=IF(AND({c_["hrank"]}{r}<>"",{c_["type"]}{r}<>"گهورین",N({c_["price"]}{r})>0),{c_["hrank"]}{r},"")',
            'sellhit': f'=IF(OR({PK}="",{c_["sort"]}{r}=""),"",IF(ISNUMBER(SEARCH({PK},{c_["s_name"]}{r}&"|"&{c_["s_phone"]}{r})),1,""))',
            'buyhit': f'=IF(OR({PK}="",{c_["sort"]}{r}=""),"",IF(ISNUMBER(SEARCH({PK},{c_["b_name"]}{r}&"|"&{c_["b_phone"]}{r})),1,""))',
            'prank': f'=IF(AND({c_["sellhit"]}{r}="",{c_["buyhit"]}{r}=""),"",SUMPRODUCT((({rr("sellhit")}=1)+({rr("buyhit")}=1)>0)*({rr("sort")}<={c_["sort"]}{r})))',
            'debt': f'=IF(N({c_["rem"]}{r})>0,1,"")',
            'drank': f'=IF({c_["debt"]}{r}="","",SUMPRODUCT(({rr("debt")}=1)*({rr("sort")}<={c_["sort"]}{r})))',
            'fine1': f'=IF(AND(N({c_["fine"]}{r})>0,TRIM({c_["fineSt"]}{r})<>{q(SET)}!$G$18),1,"")',
            'frank': f'=IF({c_["fine1"]}{r}="","",SUMPRODUCT(({rr("fine1")}=1)*({rr("sort")}<={c_["sort"]}{r})))',
            # search sheet: the typed text, without spaces, anywhere in the row's names, phones, plates...
            'shit': (f'=IF(OR({SK}="",{c_["sort"]}{r}=""),"",IF(ISNUMBER(SEARCH({SK},'
                     + norm('&"|"&'.join(f'{c_[k]}{r}' for k in SEARCH_IN)) + ')),1,""))'),
            'srank': f'=IF({c_["shit"]}{r}="","",SUMPRODUCT(({rr("shit")}=1)*({rr("sort")}>={c_["sort"]}{r})))',
        }
        for k, f in F.items():
            cell = ws[f'{c_[k]}{r}']; cell.value = f
            if k in CALC:
                cell.fill = fill(GREY); cell.font = font(size=11)
                cell.number_format = 'General' if k == 'day' else ('+$#,##0;-$#,##0;0' if k == 'profit' else '$#,##0')
        for k, kind in fixed.items():
            if kind in FMT:
                ws[f'{c_[k]}{r}'].number_format = FMT[kind]
    ws.freeze_panes = 'B2'
    ws.auto_filter.ref = f'A1:{c_["writer"]}{R2}'
    ws.column_dimensions.group(c_[HELP[0]], c_[HELP[-1]], hidden=True)
    ws.conditional_formatting.add(f'{c_["rem"]}{R1}:{c_["rem"]}{R2}',
                                  CellIsRule(operator='greaterThan', formula=['0'], font=Font(name=FONT, bold=True, color=RED)))
    ws.conditional_formatting.add(f'{c_["profit"]}{R1}:{c_["profit"]}{R2}',
                                  CellIsRule(operator='lessThan', formula=['0'], font=Font(name=FONT, bold=True, color=RED)))
    for k in ('engineOk', 'vinOk'):
        ws.conditional_formatting.add(f'{c_[k]}{R1}:{c_[k]}{R2}', FormulaRule(
            formula=[f'TRIM({c_[k]}{R1})={q(SET)}!$F$19'], font=Font(name=FONT, bold=True, color='FFFFFF'), fill=fill(RED)))
    ws.conditional_formatting.add(f'{c_["fineSt"]}{R1}:{c_["fineSt"]}{R2}', FormulaRule(
        formula=[f'AND(N({c_["fine"]}{R1})>0,TRIM({c_["fineSt"]}{R1})<>{q(SET)}!$G$18)'], font=Font(name=FONT, bold=True, color=RED)))
    def dv(col_key, ref, strict):
        d = DataValidation(type='list', formula1=ref, allow_blank=True)
        if not strict:
            d.showErrorMessage = False
        d.add(f'{c_[col_key]}{R1}:{c_[col_key]}{R2}')
        ws.add_data_validation(d)
    dv('type', f"{q(SET)}!$E$18:$E$19", True)
    for k in ('engineOk', 'vinOk'):
        dv(k, f"{q(SET)}!$F$18:$F$45", False)
    dv('fineSt', f"{q(SET)}!$G$18:$G$45", False)
    for k in ('color', 'c2'):
        dv(k, f"{q(SET)}!$H$18:$H$45", False)
    for k in ('make', 'm2'):
        dv(k, f"{q(SET)}!$I$18:$I$45", False)

    def parse_date(s):
        try:
            y, m, d = (int(x) for x in str(s).split('-'))
            return dt.date(y, m, d)
        except Exception:
            return None
    def parse_time(s):
        try:
            h, m = (int(x) for x in str(s).split(':')[:2])
            return dt.time(h, m)
        except Exception:
            return None
    for i, c in enumerate(contracts):
        r = R1 + i
        s, b, car, car2 = c.get('s') or {}, c.get('b') or {}, c.get('car') or {}, c.get('car2') or {}
        numv = lambda x: x if isinstance(x, (int, float)) and not isinstance(x, bool) else None
        fine = c.get('fine')
        if fine in (None, '') and (numv(c.get('feeS')) or numv(c.get('feeB'))):
            fine = (numv(c.get('feeS')) or 0) + (numv(c.get('feeB')) or 0)
        vals = {
            'no': str(c.get('no', '')), 'type': 'گهورین' if c.get('type') == 'swap' else 'فروتن',
            'date': parse_date(c.get('date')), 'time': parse_time(c.get('time')),
            's_name': s.get('name'), 's_phone': s.get('phone'), 's_addr': s.get('addr'),
            'b_name': b.get('name'), 'b_phone': b.get('phone'), 'b_addr': b.get('addr'),
            'owner': car.get('owner'), 'ownerPhone': car.get('ownerPhone'), 'ownerAddr': car.get('ownerAddr'),
            'plate': car.get('plate'), 'make': car.get('make'), 'year': str(car.get('year') or ''),
            'color': car.get('color'), 'engine': car.get('engine'), 'engineOk': car.get('engineOk'),
            'vin': car.get('vin'), 'vinOk': car.get('vinOk'),
            'p2': car2.get('plate'), 'm2': car2.get('make'), 'y2': str(car2.get('year') or ''),
            'v2': car2.get('vin'), 'c2': car2.get('color'),
            'buy': numv(c.get('buy')), 'price': numv(c.get('price')), 'paid': numv(c.get('paid')),
            'due': parse_date(c.get('due')), 'fine': numv(fine), 'fineSt': c.get('fineSt'),
            'notes': c.get('notes'), 'writer': c.get('writer'),
        }
        for k, v in vals.items():
            if v not in (None, ''):
                ws[f'{c_[k]}{r}'] = v

    def val(k, row):
        return f'IF(INDEX({cr(k)},{row})="","",INDEX({cr(k)},{row}))'
    def pick(k1, k2, row):
        a = val(k1, row)
        b = val(k2, row) if k2 else '""'
        return f'IF(INDEX({cr("side")},{row})=2,{b},{a})'

    def table_head(sh, row, heads, widths):
        for j, (h, w) in enumerate(zip(heads, widths)):
            col = L(j + 1)
            c = sh[f'{col}{row}']; c.value = h
            style(c, 11, True, 'FFFFFF', BLUE, CENTER)
            sh.column_dimensions[col].width = w
        sh.row_dimensions[row].height = 30

    # ---------------- car history ----------------
    h = wb.create_sheet(SH, 2); rtl(h, 'F6D34A')
    title(h, 'مێژوویا ترومبێلێ', 'ژمارا ترومبێلێ یان ژمارا شاسی ل خانەیا زەر بنڤیسە (پارچەک ژی بەسە، وەک 28143)، هەمی گرێبەستێن وێ ترومبێلێ و زنجیرا خودانان دێ دیار بن.', 'L')
    h['A3'] = 'ژمارا ترومبێلێ:'; style(h['A3'], 13, True, border=False)
    h.merge_cells('B3:D3'); h['B3'] = search_plate
    input_cell(h, 'B3', 24)
    for col in 'CD':
        h[f'{col}3'].border = copy(h['B3'].border)
    h.row_dimensions[3].height = 46
    # N3 typed key; exact plate/chassis hits, else the one plate (or chassis) that contains it
    pkr, pk2r, vkr, vk2r = rg('pk'), rg('pk2'), rg('vk'), rg('vk2')
    first = lambda a, b: f'IFERROR(INDEX({a},MATCH("*"&N3&"*",{a},0)),IFERROR(INDEX({b},MATCH("*"&N3&"*",{b},0)),""))'
    h['N3'] = '=' + norm('B3')
    h['N4'] = f'=IF(N3="",0,COUNTIF({pkr},N3)+COUNTIF({pk2r},N3)+COUNTIF({vkr},N3)+COUNTIF({vk2r},N3))'
    h['N5'] = f'=IF(N3="","",{first(pkr, pk2r)})'
    h['N6'] = f'=IF(N3="",0,COUNTIF({pkr},"*"&N3&"*")+COUNTIF({pk2r},"*"&N3&"*"))'
    h['N7'] = f'=IF(N5="",0,COUNTIF({pkr},N5)+COUNTIF({pk2r},N5))'
    h['N8'] = f'=IF(N3="","",{first(vkr, vk2r)})'
    h['N9'] = f'=IF(N3="",0,COUNTIF({vkr},"*"&N3&"*")+COUNTIF({vk2r},"*"&N3&"*"))'
    h['N10'] = f'=IF(N8="",0,COUNTIF({vkr},N8)+COUNTIF({vk2r},N8))'
    h['N11'] = '=AND(N3<>"",N4=0,OR(N6>N7,AND(N6=0,N9>N10)))'      # part of several cars
    h['M3'] = '=IF(N3="","",IF(N4>0,N3,IF(AND(N6>0,N6=N7),N5,IF(AND(N6=0,N9>0,N9=N10),N8,N3))))'
    h.column_dimensions['N'].hidden = True
    h['M4'] = f'=IF(COUNT({rg("vinrow")})=0,"",INDEX({cr("vinhit")},MIN({rg("vinrow")})))'
    h['M9'] = f'=IF(M3="",0,MAX({rg("hrank")}))'
    h['M5'] = f'=IF(M9=0,"",MATCH(M9,{rg("hrank")},0)+1)'
    h['M6'] = f'=IF(M9=0,"",MATCH(1,{rg("hrank")},0)+1)'
    h['M7'] = f'=IF(COUNT({rg("salerank")})=0,"",MATCH(MIN({rg("salerank")}),{rg("salerank")},0)+1)'
    h['M8'] = f'=IF(COUNT({rg("salerank")})=0,"",MATCH(MAX({rg("salerank")}),{rg("salerank")},0)+1)'
    h.merge_cells('E3:L3')
    h['E3'] = ('=IF(B3="","",IF(M9=0,IF(N11,"چەند ترومبێلێن جودا ئەڤ ژمارە تێدا هەیە: ژمارێ تمام بنڤیسە، یان ل پەرا «گەڕیان» ببینە.",'
               '"چ گرێبەست ب ڤێ ژمارێ نەهاتنە دیتن."),"ئەڤ ترومبێلە "&M9&" گرێبەست هەنە."))')
    style(h['E3'], 13, True, BLUE, border=False)
    def okfmt(num_k, ok_k):
        n, ok = pick(num_k, None, "$M$5"), pick(ok_k, None, "$M$5")
        return f'IF({ok}="",{n},{n}&" — "&{ok})'
    card = [
        ('ترومبێل', f'=IF($M$5="","",TRIM({pick("make","m2","$M$5")}&" "&{pick("year","y2","$M$5")}))'),
        ('ڕەنگ', f'=IF($M$5="","",{pick("color","c2","$M$5")})'),
        ('ژمارا شاسی', f'=IF($M$5="","",IF($M$4<>"",$M$4,{pick("vin","v2","$M$5")})&IF(OR(INDEX({cr("side")},$M$5)=2,{val("vinOk","$M$5")}=""),""," — "&{val("vinOk","$M$5")}))'),
        ('ژمارا ماتۆری', f'=IF($M$5="","",{okfmt("engine","engineOk")})'),
        ('خودانێ سەنەوییێ', f'=IF($M$5="","",{pick("owner",None,"$M$5")})'),
        ('موبایلا خودانێ سەنەوییێ', f'=IF($M$5="","",{pick("ownerPhone",None,"$M$5")})'),
    ]
    card2 = [
        ('خودانێ ئێکێ', f'=IF($M$6="","",IF(INDEX({cr("side")},$M$6)=2,{val("b_name","$M$6")},{val("s_name","$M$6")}))', None),
        ('خودانێ نوکە', f'=IF($M$5="","",IF(INDEX({cr("side")},$M$5)=2,{val("s_name","$M$5")},{val("b_name","$M$5")}))', None),
        ('ژمارا گرێبەستان', '=IF(M9=0,"",M9)', '0'),
        ('بهایێ ئێکەم فروتنێ', f'=IF($M$7="","",{val("price","$M$7")})', '$#,##0'),
        ('بهایێ دوماهیک فروتنێ', f'=IF($M$8="","",{val("price","$M$8")})', '$#,##0'),
        ('جیاوازیا بهای', '=IF(OR($M$7="",$M$8="",$M$7=$M$8),"",G10-G9)', '+$#,##0;-$#,##0;0'),
    ]
    for i, (lab, f) in enumerate(card, start=6):
        h[f'A{i}'] = lab; style(h[f'A{i}'], color='56627A', bg=PAPER)
        h.merge_cells(f'B{i}:D{i}'); h[f'B{i}'] = f; style(h[f'B{i}'], 12, True, bg=PAPER)
    for i, (lab, f, fm) in enumerate(card2, start=6):
        h[f'E{i}'] = lab; style(h[f'E{i}'], color='56627A', bg=PAPER); h.merge_cells(f'E{i}:F{i}')
        h[f'G{i}'] = f; style(h[f'G{i}'], 12, True, bg=PAPER, fmt=fm); h.merge_cells(f'G{i}:H{i}')
        h.row_dimensions[i].height = 22
    h.conditional_formatting.add('G11', CellIsRule(operator='lessThan', formula=['0'], font=Font(name=FONT, bold=True, color=RED)))
    h.conditional_formatting.add('G11', CellIsRule(operator='greaterThan', formula=['0'], font=Font(name=FONT, bold=True, color='1F7A4D')))
    h.merge_cells('A13:L13')
    h['A13'] = 'هەمی گرێبەستێن ڤێ ترومبێلێ، ژ کەڤنترین بۆ نووترین'; style(h['A13'], 13, True, BLUE, border=False)
    heads = ['ڕیز', 'ژمارا گرێبەستێ', 'جۆر', 'مێژوو', 'ڕۆژ', 'ژمارا ترومبێلێ', 'ژ کێ (فروشیار)', 'بۆ کێ (بکر)', 'کڕین ($)', 'فروتن ($)', 'مای ($)', 'تێبینی']
    table_head(h, 14, heads, [18, 13, 9, 12, 11, 15, 22, 22, 11, 11, 11, 30])
    h.column_dimensions['M'].hidden = True
    for r in range(15, 55):
        n = r - 14
        h[f'M{r}'] = f'=IFERROR(MATCH({n},{rg("hrank")},0)+1,"")'
        row = f'$M{r}'
        cells = {
            'A': (f'=IF({row}="","",{n})', None), 'B': (f'=IF({row}="","",{val("no", row)})', None),
            'C': (f'=IF({row}="","",{val("type", row)})', None), 'D': (f'=IF({row}="","",{val("date", row)})', 'd/m/yyyy'),
            'E': (f'=IF({row}="","",{val("day", row)})', None), 'F': (f'=IF({row}="","",{pick("plate","p2",row)})', None),
            'G': (f'=IF({row}="","",IF(INDEX({cr("side")},{row})=2,{val("b_name",row)},{val("s_name",row)}))', None),
            'H': (f'=IF({row}="","",IF(INDEX({cr("side")},{row})=2,{val("s_name",row)},{val("b_name",row)}))', None),
            'I': (f'=IF({row}="","",{val("buy", row)})', '$#,##0'), 'J': (f'=IF({row}="","",{val("price", row)})', '$#,##0'),
            'K': (f'=IF({row}="","",{val("rem", row)})', '$#,##0'), 'L': (f'=IF({row}="","",{val("notes", row)})', None),
        }
        for col, (f, fm) in cells.items():
            c = h[f'{col}{r}']; c.value = f; style(c, fmt=fm, al=CENTER if col in 'ABCDEF' else RIGHT)
    h.conditional_formatting.add('K15:K54', CellIsRule(operator='greaterThan', formula=['0'], font=Font(name=FONT, bold=True, color=RED)))
    h.conditional_formatting.add('A15:L54', FormulaRule(formula=['AND($M15<>"",MOD($A15,2)=0)'], fill=fill('F5F7FB')))
    h.freeze_panes = 'A4'

    # ---------------- people ----------------
    p = wb.create_sheet(SP, 3); rtl(p, '1F7A4D')
    title(p, 'کڕیار و فروشیار', 'ناڤ یان موبایلا کەسەکی (یان پارچەکا وێ) بنڤیسە، هەمی کڕین و فروتنێن وی دیار دبن.', 'K')
    p['A3'] = 'ناڤ یان موبایل:'; style(p['A3'], 13, True, border=False)
    p.merge_cells('B3:D3'); p['B3'] = people_key; input_cell(p, 'B3', 18)
    for col in 'CD':
        p[f'{col}3'].border = copy(p['B3'].border)
    p.row_dimensions[3].height = 40
    p['M3'] = '=TRIM(B3)'
    p.column_dimensions['M'].hidden = True
    summ = [('ترومبێلێن کڕین', f'=IF($M$3="","",COUNTIF({rg("buyhit")},1))', '0'),
            ('ترومبێلێن فروتین', f'=IF($M$3="","",COUNTIF({rg("sellhit")},1))', '0'),
            ('پارێ ل سەر مای (وەک بکر)', f'=IF($M$3="","",SUMIFS({rg("rem")},{rg("buyhit")},1))', '$#,##0')]
    for j, (lab, f, fm) in enumerate(summ):
        col1, col2 = L(1 + j * 2), L(2 + j * 2)
        p[f'{col1}5'] = lab; style(p[f'{col1}5'], color='56627A', bg=PAPER)
        p[f'{col2}5'] = f; style(p[f'{col2}5'], 14, True, bg=PAPER, fmt=fm)
    p.conditional_formatting.add('F5', CellIsRule(operator='greaterThan', formula=['0'], font=Font(name=FONT, size=14, bold=True, color=RED)))
    heads = ['ڕیز', 'ژمارا گرێبەستێ', 'مێژوو', 'کڕی یان فروتی', 'ژمارا ترومبێلێ', 'جۆر', 'لایێ دی', 'موبایلا لایێ دی', 'بها ($)', 'وەرگرتی ($)', 'مای ($)']
    table_head(p, 7, heads, [18, 13, 12, 12, 15, 18, 22, 15, 11, 11, 11])
    for r in range(8, 58):
        n = r - 7
        p[f'M{r}'] = f'=IFERROR(MATCH({n},{rg("prank")},0)+1,"")'
        row = f'$M{r}'
        sold = f'INDEX({cr("sellhit")},{row})=1'
        cells = {
            'A': (f'=IF({row}="","",{n})', None), 'B': (f'=IF({row}="","",{val("no", row)})', None),
            'C': (f'=IF({row}="","",{val("date", row)})', 'd/m/yyyy'),
            'D': (f'=IF({row}="","",IF({sold},"فروتی","کڕی"))', None),
            'E': (f'=IF({row}="","",{val("plate", row)})', None),
            'F': (f'=IF({row}="","",TRIM({val("make", row)}&" "&{val("year", row)}))', None),
            'G': (f'=IF({row}="","",IF({sold},{val("b_name",row)},{val("s_name",row)}))', None),
            'H': (f'=IF({row}="","",IF({sold},{val("b_phone",row)},{val("s_phone",row)}))', None),
            'I': (f'=IF({row}="","",{val("price", row)})', '$#,##0'), 'J': (f'=IF({row}="","",{val("paid", row)})', '$#,##0'),
            'K': (f'=IF({row}="","",{val("rem", row)})', '$#,##0'),
        }
        for col, (f, fm) in cells.items():
            c = p[f'{col}{r}']; c.value = f; style(c, fmt=fm, al=CENTER if col in 'ABCDEH' else RIGHT)
    p.conditional_formatting.add('K8:K57', CellIsRule(operator='greaterThan', formula=['0'], font=Font(name=FONT, bold=True, color=RED)))
    p.freeze_panes = 'A4'

    # ---------------- summary ----------------
    s = wb.create_sheet(SS, 4); rtl(s, RED)
    title(s, 'پوختە', 'هەمی ژمار ب خۆ ژ پەرا «گرێبەست» دهێنە حسابکرن.', 'L')
    month = 'DATE(YEAR(TODAY()),MONTH(TODAY()),1)'
    kpis = [('ژمارا گرێبەستان', f'=SUMPRODUCT(--({rg("sort")}<>""))', '0'),
            ('کۆیێ کڕینێ ($)', f'=SUM({rg("buy")})', '$#,##0'),
            ('کۆیێ فروتنێ ($)', f'=SUM({rg("price")})', '$#,##0'),
            ('کۆیێ فایدەیێ ($)', f'=SUM({rg("profit")})', '+$#,##0;-$#,##0;0'),
            ('غەرامێن غیر واصل (دینار)', f'=SUMIFS({rg("fine")},{rg("fine1")},1)', '#,##0'),
            ('پارێن مای ل سەر خەلکی ($)', f'=SUM({rg("rem")})', '$#,##0')]
    for j, (lab, f, fm) in enumerate(kpis):
        col = L(1 + j * 2); col2 = L(2 + j * 2)
        s.merge_cells(f'{col}4:{col2}4'); s.merge_cells(f'{col}5:{col2}5')
        s[f'{col}4'] = lab; style(s[f'{col}4'], color='56627A', bg=PAPER, al=CENTER)
        s[f'{col}5'] = f; style(s[f'{col}5'], 20, True, RED if j in (4, 5) else '14213A', PAPER, CENTER, fm)
        s[f'{col2}4'].border = copy(BOX); s[f'{col2}5'].border = copy(BOX)
    s.row_dimensions[5].height = 40
    s.merge_cells('A7:L7')
    s['A7'] = 'پارێن مای ل سەر خەلکی'; style(s['A7'], 13, True, BLUE, border=False)
    heads = ['ڕیز', 'ژمارا گرێبەستێ', 'مێژوو', 'بکر', 'موبایل', 'ژمارا ترومبێلێ', 'جۆر', 'بها ($)', 'وەرگرتی ($)', 'مای ($)', 'هەتا مێژوویا', 'ڕەوش']
    table_head(s, 8, heads, [6, 13, 12, 22, 15, 15, 16, 11, 11, 11, 12, 12])
    s.column_dimensions['M'].hidden = True
    for r in range(9, 69):
        n = r - 8
        s[f'M{r}'] = f'=IFERROR(MATCH({n},{rg("drank")},0)+1,"")'
        row = f'$M{r}'
        cells = {
            'A': (f'=IF({row}="","",{n})', None), 'B': (f'=IF({row}="","",{val("no", row)})', None),
            'C': (f'=IF({row}="","",{val("date", row)})', 'd/m/yyyy'), 'D': (f'=IF({row}="","",{val("b_name", row)})', None),
            'E': (f'=IF({row}="","",{val("b_phone", row)})', None), 'F': (f'=IF({row}="","",{val("plate", row)})', None),
            'G': (f'=IF({row}="","",TRIM({val("make", row)}&" "&{val("year", row)}))', None),
            'H': (f'=IF({row}="","",{val("price", row)})', '$#,##0'), 'I': (f'=IF({row}="","",{val("paid", row)})', '$#,##0'),
            'J': (f'=IF({row}="","",{val("rem", row)})', '$#,##0'), 'K': (f'=IF({row}="","",{val("due", row)})', 'd/m/yyyy'),
            'L': (f'=IF(OR({row}="",K{r}=""),"",IF(K{r}<TODAY(),"دەرباز بوو",""))', None),
        }
        for col, (f, fm) in cells.items():
            c = s[f'{col}{r}']; c.value = f; style(c, fmt=fm, al=CENTER if col in 'ABCEFKL' else RIGHT)
    s.conditional_formatting.add('J9:J68', CellIsRule(operator='greaterThan', formula=['0'], font=Font(name=FONT, bold=True, color=RED)))
    s.conditional_formatting.add('L9:L68', FormulaRule(formula=['$L9="دەرباز بوو"'], font=Font(name=FONT, bold=True, color='FFFFFF'), fill=fill(RED)))
    s.merge_cells('A71:L71')
    s['A71'] = 'غەرامێن غیر واصل (فروشیار بەرپرسە)'; style(s['A71'], 13, True, BLUE, border=False)
    s.row_dimensions[71].height = 30
    fheads = ['ڕیز', 'ژمارا گرێبەستێ', 'مێژوو', 'فروشیار', 'موبایل', 'ژمارا ترومبێلێ', 'جۆر', 'غەرامە (دینار)', 'ڕەوش']
    for j, hd in enumerate(fheads):
        c = s[f'{L(j + 1)}72']; c.value = hd; style(c, 11, True, 'FFFFFF', BLUE, CENTER)
    s.row_dimensions[72].height = 30
    for r in range(73, 113):
        n = r - 72
        s[f'M{r}'] = f'=IFERROR(MATCH({n},{rg("frank")},0)+1,"")'
        row = f'$M{r}'
        cells = {
            'A': (f'=IF({row}="","",{n})', None), 'B': (f'=IF({row}="","",{val("no", row)})', None),
            'C': (f'=IF({row}="","",{val("date", row)})', 'd/m/yyyy'), 'D': (f'=IF({row}="","",{val("s_name", row)})', None),
            'E': (f'=IF({row}="","",{val("s_phone", row)})', None), 'F': (f'=IF({row}="","",{val("plate", row)})', None),
            'G': (f'=IF({row}="","",TRIM({val("make", row)}&" "&{val("year", row)}))', None),
            'H': (f'=IF({row}="","",{val("fine", row)})', '#,##0'),
            'I': (f'=IF({row}="","",IF({val("fineSt", row)}="",{q(SET)}!$G$19,{val("fineSt", row)}))', None),
        }
        for col, (f, fm) in cells.items():
            c = s[f'{col}{r}']; c.value = f; style(c, fmt=fm, al=CENTER if col in 'ABCEFI' else RIGHT)
    s.conditional_formatting.add('I73:I112', FormulaRule(formula=['$I73<>""'], font=Font(name=FONT, bold=True, color=RED)))

    # ---------------- printable contract ----------------
    pr = wb.create_sheet(SPR, 5); rtl(pr, '56627A')
    for col, w in zip('ABCDEF', [17, 24, 17, 24, 15, 22]):
        pr.column_dimensions[col].width = w
    pr['A1'] = 'ژمارا گرێبەستێ:'; style(pr['A1'], 13, True, border=False)
    pr['B1'] = print_no; input_cell(pr, 'B1', 16)
    pr.merge_cells('C1:F1'); pr['C1'] = 'ژمارا گرێبەستێ بنڤیسە، پاشی Ctrl+P بۆ چاپکرنێ.'
    style(pr['C1'], 10, color='56627A', border=False)
    pr.row_dimensions[1].height = 34
    pr['H1'] = f'=IF(B1="","",IFERROR(MATCH(B1&"",{rg("no")},0)+1,IFERROR(MATCH(VALUE(B1),{rg("no")},0)+1,"")))'
    pr.column_dimensions['H'].hidden = True
    RW = '$H$1'
    def pv(k, fm=None):
        return f'=IF({RW}="","",{val(k, RW)})'
    dbl = Side(style='double', color=BLUE)
    pr.merge_cells('A3:F3'); pr['A3'] = f"={q(SET)}!$B$3&\"\""
    style(pr['A3'], 22, True, BLUE, al=CENTER, border=False)
    pr.merge_cells('A4:F4')
    pr['A4'] = (f'="بۆ کڕین و فروتنا هەمی جۆرێن ترومبێلا"&IF({q(SET)}!$B$4<>""," — "&{q(SET)}!$B$4,"")'
                f'&IF({q(SET)}!$B$5<>"","   "&{q(SET)}!$B$5,"")&IF({q(SET)}!$B$7<>"","   "&{q(SET)}!$B$7,"")')
    style(pr['A4'], 12, True, RED, al=CENTER, border=False)
    for r in (3, 4):
        for col in 'ABCDEF':
            c = pr[f'{col}{r}']
            c.border = Border(top=dbl if r == 3 else None, bottom=dbl if r == 4 else None,
                              right=dbl if col == 'A' else None, left=dbl if col == 'F' else None)
    pr.row_dimensions[3].height = 36; pr.row_dimensions[4].height = 24
    pr.merge_cells('A6:F6')
    pr['A6'] = f'=IF({RW}="","ژمارا گرێبەستێ ل خانەیا زەر بنڤیسە",IF(INDEX({cr("type")},{RW})="گهورین","ڕێکەفتنا گهورینا ترومبێلا","ڕێکەفتنا فروتنا ترومبێلا"))'
    style(pr['A6'], 18, True, RED, al=CENTER, border=False); pr.row_dimensions[6].height = 32

    def pair(row, items):
        for j, (lab, k, fm) in enumerate(items):
            lc, vc = L(1 + j * 2), L(2 + j * 2)
            pr[f'{lc}{row}'] = lab; style(pr[f'{lc}{row}'], 10, color='56627A')
            pr[f'{vc}{row}'] = pv(k) if k else ''
            style(pr[f'{vc}{row}'], 12, True, fmt=fm)
        pr.row_dimensions[row].height = 24
    def section(row, text):
        pr.merge_cells(f'A{row}:F{row}')
        pr[f'A{row}'] = text; style(pr[f'A{row}'], 13, True, BLUE, 'EAF0F9', border=False)
        pr.row_dimensions[row].height = 24
    pair(7, [('ژمارە', 'no', '@'), ('ڕۆژ', 'day', None), ('مێژوو', 'date', 'd/m/yyyy')])
    pair(8, [('دەمژمێر', 'time', 'h:mm'), ('نڤیسەر', 'writer', None)])
    for row, head, p_ in ((10, 'فروشیار (لایێ ئێکێ)', 's'), (12, 'بکر (لایێ دوویێ)', 'b'), (14, 'خودانێ سەنەوییێ', 'o')):
        section(row, head)
        keys = ('owner', 'ownerPhone', 'ownerAddr') if p_ == 'o' else (f'{p_}_name', f'{p_}_phone', f'{p_}_addr')
        pair(row + 1, [('ناڤ', keys[0], None), ('موبایل', keys[1], '@'), ('ل کیڤە دژیت', keys[2], None)])
    section(16, 'ترومبێل')
    pair(17, [('ژمارە', 'plate', None), ('جۆر', 'make', None), ('مودێل', 'year', None)])
    pair(18, [('ژمارا ماتۆری', 'engine', None), ('ماتۆر درستە؟', 'engineOk', None), ('ڕەنگ', 'color', None)])
    pair(19, [('ژمارا شاسی', 'vin', None), ('شاسی درستە؟', 'vinOk', None)])
    swap = f'AND({RW}<>"",INDEX({cr("type")},{RW})="گهورین")'
    pr.merge_cells('A20:F20')
    pr['A20'] = f'=IF({swap},"ترومبێلا لایێ دوویێ کو دایە لایێ ئێکێ","")'
    style(pr['A20'], 13, True, BLUE, border=False)
    for row, items in ((21, [('ژمارە', 'p2'), ('جۆر', 'm2'), ('مودێل', 'y2')]), (22, [('ژمارا شاسی', 'v2'), ('ڕەنگ', 'c2')])):
        for j, (lab, k) in enumerate(items):
            lc, vc = L(1 + j * 2), L(2 + j * 2)
            pr[f'{lc}{row}'] = f'=IF({swap},"{lab}","")'; style(pr[f'{lc}{row}'], 10, color='56627A', border=False)
            pr[f'{vc}{row}'] = f'=IF({swap},{val(k, RW)},"")'; style(pr[f'{vc}{row}'], 12, True, border=False)
    section(24, 'پارە')
    pair(25, [('بهایێ ترومبێلێ', 'price', '$#,##0'), ('ژێ هاتە وەرگرتن', 'paid', '$#,##0'), ('یێ مایی', 'rem', '$#,##0')])
    pair(26, [('هەتا مێژوویا', 'due', 'd/m/yyyy'), ('غەرامە', 'fine', '#,##0" دینار"'), ('غەرامە', 'fineSt', None)])
    section(28, 'تێبینی')
    for i, f in enumerate([f"={q(SET)}!$B$9&\"\"", f"={q(SET)}!$B$10&\"\"", pv('notes')]):
        r = 29 + i
        pr[f'A{r}'] = f'{"١٢٣"[i]}-'; style(pr[f'A{r}'], 13, True, BLUE, al=CENTER)
        pr.merge_cells(f'B{r}:F{r}'); pr[f'B{r}'] = f; style(pr[f'B{r}'], 12, True)
        pr.row_dimensions[r].height = 34
    for j, (lab, k) in enumerate([('لایێ ئێکێ (فروشیار)', 's_name'), ('لایێ دوویێ (بکر)', 'b_name'), ('نڤیسەر', 'writer')]):
        a, b = L(1 + j * 2), L(2 + j * 2)
        pr.merge_cells(f'{a}34:{b}34'); pr.merge_cells(f'{a}35:{b}35')
        pr[f'{a}34'] = lab; style(pr[f'{a}34'], 11, color='56627A', al=CENTER, border=False)
        pr[f'{a}35'] = pv(k); style(pr[f'{a}35'], 12, True, al=CENTER, border=False)
        top = Side(style='thin', color='111111')
        pr[f'{a}34'].border = Border(top=top); pr[f'{b}34'].border = Border(top=top)
    pr.row_dimensions[33].height = 44
    pr.print_area = 'A3:F35'
    pr.page_setup.paperSize = pr.PAPERSIZE_A4
    pr.page_setup.orientation = 'portrait'
    pr.page_setup.fitToWidth = 1; pr.page_setup.fitToHeight = 1
    pr.sheet_properties.pageSetUpPr.fitToPage = True
    pr.print_options.horizontalCentered = True
    pr.page_margins.left = pr.page_margins.right = 0.4

    # helper cells: computed, never shown
    for sh, cols in ((h, 'M'), (p, 'M'), (s, 'M'), (pr, 'H')):
        for row in sh.iter_rows(min_col=sh[cols + '1'].column, max_col=sh[cols + '1'].column):
            for c in row:
                if c.value is not None:
                    c.number_format = ';;;'
    p.row_dimensions[5].height = 36
    search_sheet(wb, val, table_head)
    wb.active = 0
    return wb


def search_sheet(wb, val, table_head):
    """One box: any part of a plate, name, phone, chassis or contract number; newest contracts first."""
    s = wb.create_sheet(SR, 2); rtl(s, '0B7A75')
    title(s, 'گەڕیان', 'ژمارا ترومبێلێ، ناڤ، موبایل، ژمارا شاسی یان ژمارا گرێبەستێ ل خانەیا زەر بنڤیسە. پارچەک ژی بەسە، وەک 28143 یان 0750.', 'L')
    s['A3'] = 'گەڕیان:'; style(s['A3'], 14, True, border=False)
    s.merge_cells('B3:D3'); input_cell(s, 'B3', 20)
    for col in 'CD':
        s[f'{col}3'].border = copy(s['B3'].border)
    s.row_dimensions[3].height = 46
    s['M3'] = '=' + norm('B3')
    s['M4'] = f'=COUNT({rg("srank")})'
    s.merge_cells('E3:L3')
    s['E3'] = (f'=IF(B3="","تشتەکی بنڤیسە و Enter بکە.",IF(M4=0,"چ گرێبەست نەهاتنە دیتن.",'
               f'M4&" گرێبەست هاتنە دیتن"&IF(M4>{SROWS},"، {SROWS} یێن نووترین ل خوارێ نە.",".")))')
    style(s['E3'], 13, True, BLUE, border=False)
    s.merge_cells('A4:L4')
    s['A4'] = f'=HYPERLINK("#{q(SH)}!B3","بۆ هەمی مێژوویا ترومبێلەکێ و زنجیرا خودانان: ژمارا وێ ل پەرا «{SH}» بنڤیسە ←")'
    style(s['A4'], 11, False, BLUE, border=False)
    s['A4'].font = font(size=11, color=BLUE, underline='single')
    s.row_dimensions[4].height = 24
    heads = ['ڕیز', 'ژمارا گرێبەستێ', 'مێژوو', 'جۆر', 'ژمارا ترومبێلێ', 'ترومبێل', 'فروشیار', 'موبایلا فروشیاری',
             'بکر', 'موبایلا بکری', 'فروتن ($)', 'مای ($)']
    table_head(s, 6, heads, [7, 13, 12, 9, 22, 16, 20, 15, 20, 15, 11, 11])
    s.column_dimensions['M'].hidden = True
    top, end = 7, 7 + SROWS - 1
    for r in range(top, end + 1):
        n = r - top + 1
        s[f'M{r}'] = f'=IFERROR(MATCH({n},{rg("srank")},0)+1,"")'
        row = f'$M{r}'
        cells = {
            'A': (f'=IF({row}="","",{n})', None), 'B': (f'=IF({row}="","",{val("no", row)})', None),
            'C': (f'=IF({row}="","",{val("date", row)})', 'd/m/yyyy'), 'D': (f'=IF({row}="","",{val("type", row)})', None),
            'E': (f'=IF({row}="","",{val("plate", row)}&IF({val("p2", row)}="",""," ⇄ "&{val("p2", row)}))', None),
            'F': (f'=IF({row}="","",TRIM({val("make", row)}&" "&{val("year", row)}))', None),
            'G': (f'=IF({row}="","",{val("s_name", row)})', None), 'H': (f'=IF({row}="","",{val("s_phone", row)})', '@'),
            'I': (f'=IF({row}="","",{val("b_name", row)})', None), 'J': (f'=IF({row}="","",{val("b_phone", row)})', '@'),
            'K': (f'=IF({row}="","",{val("price", row)})', '$#,##0'), 'L': (f'=IF({row}="","",{val("rem", row)})', '$#,##0'),
        }
        for col, (f, fm) in cells.items():
            c = s[f'{col}{r}']; c.value = f; style(c, fmt=fm, al=CENTER if col in 'ABCDEHJ' else RIGHT)
    s.conditional_formatting.add(f'L{top}:L{end}', CellIsRule(operator='greaterThan', formula=['0'], font=Font(name=FONT, bold=True, color=RED)))
    s.conditional_formatting.add(f'A{top}:L{end}', FormulaRule(formula=[f'AND($M{top}<>"",MOD($A{top},2)=0)'], fill=fill('F5F7FB')))
    s.freeze_panes = 'A7'
    return s


def build(out, contracts, search_plate, people_key, print_no):
    make_workbook(contracts, search_plate, people_key, print_no).save(out)


if __name__ == '__main__':
    out = sys.argv[1]
    if len(sys.argv) > 2 and sys.argv[2] != '-':
        data = json.load(open(sys.argv[2], encoding='utf-8'))
    else:
        data = [{
            'no': '1', 'type': 'sale', 'date': '2026-12-01', 'time': '10:30',
            's': {'name': 'ئازاد سلێمان', 'addr': 'زاخۆ', 'phone': '07500000001'},
            'b': {'name': 'دلشاد ئەحمەد', 'addr': 'دهۆک', 'phone': '07500000002'},
            'car': {'plate': '24 M 11111', 'make': 'MG5', 'year': '2025', 'color': 'سپی', 'engine': 'E123456',
                    'engineOk': 'درستە', 'vin': 'LSJA00000S0000001', 'vinOk': 'درستە',
                    'owner': 'ئازاد سلێمان', 'ownerPhone': '07500000001', 'ownerAddr': 'زاخۆ'},
            'buy': 9500, 'price': 10000, 'paid': 9000, 'due': '2027-01-01', 'fine': 150000, 'fineSt': 'غیر واصل',
            'notes': 'ڕێزا نموونە: ژێببە و گرێبەستێن خۆ بنڤیسە.'}]
    plate = sys.argv[3] if len(sys.argv) > 3 else (data[0].get('car') or {}).get('plate', '')
    who = ((data[0].get('b') or {}).get('name') or '') if data else ''
    build(out, data, plate, who, str(data[0].get('no', '')) if data else '')
    print('wrote', out)
