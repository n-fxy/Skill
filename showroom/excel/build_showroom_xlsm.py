"""Build the macro-enabled showroom workbook: the workbook of build_showroom_xlsx.py plus an
entry form sheet (blue panel, gold-on-blue labels, white boxes) whose buttons save, load,
update and print contracts.

Usage:
    python build_showroom_xlsm.py OUT.xlsm [contracts.json|-] [instagram]

The VBA is plain ASCII: every text the user sees lives in hidden cells on the form sheet,
so the Kurdish wording can be changed there without opening the VBA editor.
"""
import io
import json
import re
import sys
import zipfile
from copy import copy
from xml.sax.saxutils import escape

from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

import build_showroom_xlsx as base
from build_showroom_xlsx import COLS, FMT, FONT, R1, R2, SC, SET, SG, SH, SP, SPR, SR, SS, q
from vba_project import build_vba_project

SF = 'فۆرم'
NAVY, BAND, GOLD, PANEL, EDGE = '1F3864', '2F5597', 'FFC000', 'DCE6F2', '8EA9DB'
COLNO = {k: i + 1 for i, (k, *_r) in enumerate(COLS)}
KIND = {k: kind for k, _h, _w, kind in COLS}

# three label/box pairs per row: (C,D) (F,G) (I,J); E and H are gaps
PAIRS = [('C', 'D'), ('F', 'G'), ('I', 'J')]
SECTIONS = [  # (title, rows); a row item is (label, key), None for an empty slot, or a special
    ('زانیاریێن گرێبەستێ', [
        [('ژمارا گرێبەستێ', 'no'), ('جۆرێ ڕێکەفتنێ', 'type'), 'swapbox'],
        [('مێژوو', 'date'), ('ڕۆژ', 'day'), ('دەمژمێر', 'time')],
    ]),
    ('فروشیار، بکر و خودانێ سەنەوییێ', [
        [('ناڤێ فروشیاری', 's_name'), ('موبایل', 's_phone'), ('ل کیڤە دژیت', 's_addr')],
        [('ناڤێ بکری', 'b_name'), ('موبایل', 'b_phone'), ('ل کیڤە دژیت', 'b_addr')],
        [('ناڤێ خودانێ سەنەوییێ', 'owner'), ('موبایل', 'ownerPhone'), ('ل کیڤە دژیت', 'ownerAddr')],
    ]),
    ('ترومبێل', [
        [('ژمارا ترومبێلێ', 'plate'), ('جۆر', 'make'), ('مودێل', 'year')],
        [('ژمارا ماتۆری', 'engine'), ('ماتۆر درستە؟', 'engineOk'), ('ڕەنگ', 'color')],
        [('ژمارا شاسی', 'vin'), ('شاسی درستە؟', 'vinOk'), None],
    ]),
    ('ترومبێلا گهورینێ — تنێ ل گهورینێ', [
        [('ژمارا ترومبێلێ', 'p2'), ('جۆر', 'm2'), ('مودێل', 'y2')],
        [('ژمارا شاسی', 'v2'), ('ڕەنگ', 'c2'), None],
    ]),
    ('پارە و غەرامە', [
        [('ب چەندێ کڕی ($)', 'buy'), ('ب چەندێ فروت ($)', 'price'), ('فایدە ($)', 'profit')],
        [('وەرگرتی ($)', 'paid'), ('مای ($)', 'rem'), ('هەتا مێژوویا', 'due')],
        [('غەرامە (دینار)', 'fine'), ('غەرامە', 'fineSt'), None],
    ]),
    ('تێبینی', [
        ['note1'], ['note2'], ['note3'],
        [('نڤیسەر', 'writer'), None, None],
    ]),
]
FORMULA_KEYS = {'day', 'rem', 'profit'}   # shown on the form, computed, never written
LISTS = {'engineOk': 'F', 'vinOk': 'F', 'fineSt': 'G', 'color': 'H', 'c2': 'H', 'make': 'I', 'm2': 'I'}
STATE = 'N'                               # hidden column with the form's state and texts
MESSAGES = [  # Msg(1).. in the VBA, kept in N6.. on the form sheet
    '✔ گرێبەست هاتە زێدەکرن. ژمارا وێ:',
    'ژمارا ترومبێلێ یان ژمارا شاسی بنڤیسە.',
    'ئەڤ ژمارا گرێبەستێ بەری نوکە هاتیە تومارکرن. ژمارەکا دی بنڤیسە، یان «بینە» و پاشی «نووکرن» بکاربینە.',
    'گرێبەست هاتە ئینان. پشتی گوهۆڕینێ «نووکرن» بکە.',
    'ئەڤ ژمارا گرێبەستێ نەهاتە دیتن.',
    '✔ گرێبەست هاتە نووکرن.',
    'پێشی ژمارا گرێبەستێ بنڤیسە و «بینە» بکە، پاشی «نووکرن».',
    'فۆرم پاقژ بوو. ژمارا گرێبەستا نوی:',
    f'جهێ گرێبەستان تژی بوو ({R2 - R1 + 1} ڕێز).',
    'بها، پارە و غەرامە دڤێت تنێ ژمارە بن.',
    'ژمارا گرێبەستێ بنڤیسە.',
    'ڕێزێن پەرا «گرێبەست» هاتینە گوهۆڕین. دیسا «بینە» بکە، پاشی «نووکرن».',
]
BUTTONS = [  # column, macro, text, primary
    ('C', 'AddContract', 'زێدەکرن', True), ('D', 'UpdateContract', 'نووکرن', False),
    ('F', 'ClearForm', 'پاقژکرن', False), ('G', 'LoadContract', 'بینە ب ژمارێ', False),
    ('I', 'PrintContract', 'چاپکرن', False), ('J', 'ShowHistory', 'مێژوویا ترومبێلێ', False),
]
WIDTHS = {'A': 2, 'B': 2.5, 'C': 17, 'D': 20, 'E': 1.5, 'F': 17, 'G': 20, 'H': 1.5, 'I': 17, 'J': 20, 'K': 2.5, 'L': 2}
CODENAMES = {SF: 'shForm', SG: 'shGuide', SC: 'shData', SH: 'shHist', SP: 'shPeople', SS: 'shSum',
             SPR: 'shPrint', SET: 'shSet', SR: 'shFind'}


def fill(c):
    return PatternFill('solid', start_color=c, end_color=c)


def add_form(wb, next_no):
    ws = wb.create_sheet(SF, 0)
    ws.sheet_view.rightToLeft = True
    ws.sheet_view.showGridLines = False
    ws.sheet_properties.tabColor = NAVY
    for col, w in WIDTHS.items():
        ws.column_dimensions[col].width = w
    ws.column_dimensions[STATE].hidden = True
    thin = Side(style='thin', color=EDGE)
    box = Border(left=thin, right=thin, top=thin, bottom=thin)
    rtl = dict(vertical='center', wrap_text=True, readingOrder=2)
    navy = Side(style='thin', color=NAVY)

    def label(ref, text, size=11):
        c = ws[ref]; c.value = text
        c.font = Font(name=FONT, size=size, bold=True, color=GOLD)
        c.fill = fill(BAND); c.alignment = Alignment(horizontal='center', **rtl)
        c.border = Border(left=navy, right=navy, top=navy, bottom=navy)

    def box_input(rng, fmt='@', bg='FFFFFF', bold=False, size=12, align='right'):
        if ':' in rng:
            ws.merge_cells(rng)
        for row in ws[rng] if ':' in rng else [[ws[rng]]]:
            for c in row:
                c.fill = fill(bg); c.border = box
                c.font = Font(name=FONT, size=size, bold=bold, color='111111')
                c.alignment = Alignment(horizontal=align, indent=1 if align == 'right' else 0, **rtl)
                c.number_format = fmt
        return ws[rng.split(':')[0]]

    cells, row, section_rows = {}, 5, []
    for title, lines in SECTIONS:
        ws.row_dimensions[row].height = 26
        section_rows.append(row)
        ws.merge_cells(f'C{row}:J{row}')
        c = ws[f'C{row}']; c.value = title
        c.font = Font(name=FONT, size=13, bold=True, color=NAVY)
        c.alignment = Alignment(horizontal='right', indent=1, **rtl)
        for cc in ws[f'C{row}:J{row}'][0]:
            cc.border = Border(bottom=Side(style='medium', color=BAND))
        row += 1
        for items in lines:
            ws.row_dimensions[row].height = 30
            if items[0] in ('note1', 'note2', 'note3'):
                n = int(items[0][-1])
                label(f'C{row}', "١٢٣"[n - 1], size=14)
                if n < 3:      # fixed notes come from the settings sheet
                    c = box_input(f'D{row}:J{row}', 'General', bg='F2F2F2', size=11)
                    c.value = f'={q(SET)}!$B${8 + n}&""'
                    cells[items[0]] = f'D{row}'
                else:
                    box_input(f'D{row}:J{row}')
                    cells['notes'] = f'D{row}'
                    ws.row_dimensions[row].height = 40
                row += 1
                continue
            for (lab, inp), item in zip(PAIRS, items):
                if item is None:
                    continue
                if item == 'swapbox':          # second radio box, filling the third pair
                    c = box_input(f'{lab}{row}:{inp}{row}', 'General', align='center')
                    c.value = f'=IF(${STATE}$2=2,"●  ","○  ")&{q(SET)}!$E$19'
                    cells['swapbox'] = f'{lab}{row}'
                    continue
                text, key = item
                label(f'{lab}{row}', text)
                if key == 'type':
                    c = box_input(f'{inp}{row}', 'General', align='center')
                    c.value = f'=IF(${STATE}$2=1,"●  ","○  ")&{q(SET)}!$E$18'
                    cells['type'] = f'{inp}{row}'
                    continue
                fmt = {'day': 'General', 'rem': '$#,##0', 'profit': '+$#,##0;-$#,##0;0'}.get(key) or FMT.get(KIND[key], '@')
                c = box_input(f'{inp}{row}', fmt, bg='F2F2F2' if key in FORMULA_KEYS else 'FFFFFF',
                              bold=key in ('no', 'plate', 'rem', 'profit'), size=11 if key in ('vin', 'v2') else 12)
                if key in ('vin', 'v2'):       # 17 characters: shrink rather than wrap
                    c.alignment = Alignment(horizontal='right', indent=1, vertical='center', shrink_to_fit=True, readingOrder=2)
                cells[key] = f'{inp}{row}'
            row += 1
        row += 1                                   # gap after each section
    last_field_row = row - 2

    # computed boxes
    d = cells['date']
    ws[cells['day']] = (f'=IF(ISNUMBER({d}),CHOOSE(WEEKDAY({d}),"ئێکشەمبی","دووشەمبی","سێشەمبی",'
                        f'"چارشەمبی","پێنجشەمبی","ئەینی","شەمبی"),"")')
    p, pd, b = cells['price'], cells['paid'], cells['buy']
    ws[cells['rem']] = f'=IF(ISNUMBER({p}),MAX(0,{p}-N({pd})),"")'
    ws[cells['rem']].font = Font(name=FONT, size=12, bold=True, color=base.RED)
    ws[cells['profit']] = f'=IF(AND(ISNUMBER({b}),ISNUMBER({p})),{p}-{b},"")'
    ws[cells['no']] = str(next_no)

    # title band
    ws.merge_cells('C3:J3')
    ws['C3'] = 'فۆرما تومارکرنا گرێبەستان'
    ws['C3'].font = Font(name=FONT, size=20, bold=True, color=GOLD)
    ws['C3'].fill = fill(NAVY)
    ws['C3'].alignment = Alignment(horizontal='center', **rtl)
    ws.row_dimensions[3].height = 44
    ws.merge_cells('C4:H4')
    ws['C4'] = 'خانێن سپی پڕ بکە، پاشی «زێدەکرن». بۆ گوهۆڕینا گرێبەستەکا کەڤن: ژمارا وێ بنڤیسە و «بینە» بکە.'
    ws['C4'].font = Font(name=FONT, size=10, color=NAVY)
    ws['C4'].alignment = Alignment(horizontal='center', **rtl)
    ws.merge_cells('I4:J4')                         # a link, so search works without macros (and on phones)
    ws['I4'] = f'=HYPERLINK("#{q(SR)}!B3","گەڕیان ب ژمارا ترومبێلێ، ناڤ یان موبایل")'
    ws['I4'].font = Font(name=FONT, size=11, bold=True, color=GOLD, underline='single')
    ws['I4'].fill = fill(BAND)
    ws['I4'].alignment = Alignment(horizontal='center', **rtl)
    ws.row_dimensions[4].height = 34

    btn_row = last_field_row + 2
    status = f'C{btn_row + 2}'
    ws.row_dimensions[btn_row].height = 40
    ws.row_dimensions[btn_row + 1].height = 6
    ws.merge_cells(f'{status}:J{btn_row + 2}')
    ws[status] = 'خانێن سپی پڕ بکە، پاشی دوگمەیا «زێدەکرن» بکە.'
    ws[status].font = Font(name=FONT, size=12, bold=True, color=NAVY)
    ws[status].fill = fill('FFFFFF')
    ws[status].alignment = Alignment(horizontal='center', **rtl)
    ws[status].border = Border(top=thin, bottom=thin)
    ws.row_dimensions[btn_row + 2].height = 34
    bottom = btn_row + 3

    # light blue panel with a thick navy frame (B2:K<bottom>)
    edge = Side(style='thick', color=NAVY)
    for r in range(2, bottom + 1):
        for col in 'BCDEFGHIJK':
            c = ws[f'{col}{r}']
            if c.fill is None or c.fill.fgColor.rgb in (None, '00000000'):
                c.fill = fill(PANEL)
            bd = copy(c.border)
            c.border = Border(left=edge if col == 'K' else bd.left, right=edge if col == 'B' else bd.right,
                              top=edge if r == 2 else bd.top, bottom=edge if r == bottom else bd.bottom)
    ws.row_dimensions[1].height = 10
    ws.row_dimensions[2].height = 10
    ws.row_dimensions[bottom].height = 10
    for r in range(1, bottom + 1):                 # fixed heights: hidden helper text can't stretch rows
        if ws.row_dimensions[r].height is None:
            ws.row_dimensions[r].height = 12

    # hidden state and texts
    ws[f'{STATE}1'] = 'state'
    ws[f'{STATE}2'] = 1                 # 1 = sale, 2 = exchange
    for i, text in enumerate(MESSAGES, start=6):
        ws[f'{STATE}{i}'] = text
    for r in range(1, 6 + len(MESSAGES)):          # wrapped text never spills out of the hidden column
        ws[f'{STATE}{r}'].alignment = Alignment(wrap_text=True, vertical='top')
    ws[f'{STATE}4'].number_format = '@'            # loaded contract number stays text (keeps 001569)

    # exchange boxes fade out unless the type is exchange; the chosen radio is highlighted
    ex_rows = range(section_rows[3] + 1, section_rows[4] - 1)
    grey = FormulaRule(formula=[f'${STATE}$2<>2'], fill=fill('E4E9F2'), font=Font(color='A6B3C9'))
    for r in ex_rows:
        ws.conditional_formatting.add(f'C{r}:J{r}', grey)
    for ref, n in ((cells['type'], 1), (cells['swapbox'], 2)):
        ws.conditional_formatting.add(ref, FormulaRule(formula=[f'${STATE}$2={n}'], fill=fill('FFF2CC'),
                                                       font=Font(bold=True, color=NAVY)))
    for k in ('engineOk', 'vinOk'):
        ws.conditional_formatting.add(cells[k], FormulaRule(formula=[f'TRIM({cells[k]})={q(SET)}!$F$19'],
                                                            fill=fill(base.RED), font=Font(bold=True, color='FFFFFF')))
        ws.conditional_formatting.add(cells[k], FormulaRule(formula=[f'TRIM({cells[k]})={q(SET)}!$F$18'],
                                                            font=Font(bold=True, color='1F7A4D')))
    f, fs = cells['fine'], cells['fineSt']
    ws.conditional_formatting.add(fs, FormulaRule(formula=[f'TRIM({fs})={q(SET)}!$G$18'], font=Font(bold=True, color='1F7A4D')))
    ws.conditional_formatting.add(fs, FormulaRule(formula=[f'TRIM({fs})={q(SET)}!$G$19'], fill=fill(base.RED),
                                                  font=Font(bold=True, color='FFFFFF')))
    pr_ = cells['profit']
    ws.conditional_formatting.add(pr_, FormulaRule(formula=[f'AND(ISNUMBER({pr_}),{pr_}<0)'], font=Font(bold=True, color=base.RED)))
    ws.conditional_formatting.add(pr_, FormulaRule(formula=[f'AND(ISNUMBER({pr_}),{pr_}>0)'], font=Font(bold=True, color='1F7A4D')))
    for key, col in LISTS.items():
        dv = DataValidation(type='list', formula1=f"{q(SET)}!${col}$18:${col}$45", allow_blank=True)
        dv.showErrorMessage = False
        dv.add(cells[key])
        ws.add_data_validation(dv)
    ws.print_area = f'B2:K{bottom}'
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.orientation = 'portrait'
    ws.page_setup.fitToWidth = 1; ws.page_setup.fitToHeight = 1
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_options.horizontalCentered = True
    ws.sheet_view.selection[0].activeCell = cells['s_name']
    ws.sheet_view.selection[0].sqref = cells['s_name']
    return ws, cells, status, btn_row


def vba_modules(cells, status):
    keys = [k for k, *_r in COLS if k in cells and k not in FORMULA_KEYS and k != 'type']
    addr = ', '.join(f'"{cells[k]}"' for k in keys)
    cols = ', '.join(str(COLNO[k]) for k in keys)
    numeric = ', '.join(f'"{cells[k]}"' for k in keys if KIND[k] in ('usd', 'iqd', 'int'))
    calc_cols = ', '.join(str(COLNO[k]) for k in base.CALC)
    form = f'''Option Explicit

' Entry form of the showroom workbook (generated by build_showroom_xlsm.py).
' Texts shown to the user are in hidden cells {STATE}6:{STATE}{5 + len(MESSAGES)} of the form sheet.

Private Const FIRST_ROW As Long = {R1}
Private Const LAST_ROW As Long = {R2}
Private Const COL_NO As Long = {COLNO['no']}
Private Const COL_TYPE As Long = {COLNO['type']}
Private Const LAST_COL As Long = {len(COLS)}
Private Const STATUS_CELL As String = "{status}"
Private Const NO_CELL As String = "{cells['no']}"
Private Const DATE_CELL As String = "{cells['date']}"
Private Const TIME_CELL As String = "{cells['time']}"
Private Const WRITER_CELL As String = "{cells['writer']}"
Private Const PLATE_CELL As String = "{cells['plate']}"
Private Const VIN_CELL As String = "{cells['vin']}"
Private Const FIRST_INPUT As String = "{cells['s_name']}"
Private Const TYPE_CELL As String = "{STATE}2"
Private Const ROW_CELL As String = "{STATE}3"
Private Const LOADED_NO_CELL As String = "{STATE}4"

Private Function FormCells() As Variant
    FormCells = Array({addr})
End Function

Private Function DataCols() As Variant
    DataCols = Array({cols})
End Function

Private Function NumberCells() As Variant
    NumberCells = Array({numeric})
End Function

Private Function Msg(ByVal n As Long) As String
    Msg = CStr(shForm.Range("{STATE}" & (5 + n)).Value)
End Function

Private Sub ShowMsg(ByVal text As String, ByVal ok As Boolean)
    With shForm.Range(STATUS_CELL)
        .Value = text
        If ok Then
            .Font.Color = RGB(31, 122, 77)
        Else
            .Font.Color = RGB(198, 42, 47)
        End If
    End With
End Sub

Private Function Blank(ByVal v As Variant) As Boolean
    If IsError(v) Then
        Blank = True
    Else
        Blank = (Trim(CStr(v)) = "")
    End If
End Function

Private Function FormNo() As String
    FormNo = Trim(CStr(shForm.Range(NO_CELL).Value))
End Function

Private Function IsCalcCol(ByVal c As Long) As Boolean
    Select Case c
        Case {calc_cols}
            IsCalcCol = True
        Case Else
            IsCalcCol = False
    End Select
End Function

Private Function DataBlock() As Variant
    DataBlock = shData.Range(shData.Cells(FIRST_ROW, 1), shData.Cells(LAST_ROW, LAST_COL)).Value
End Function

' First free row after the last row that has anything typed in it.
Private Function NextDataRow() As Long
    Dim v As Variant, r As Long, c As Long
    v = DataBlock()
    For r = UBound(v, 1) To LBound(v, 1) Step -1
        For c = 1 To LAST_COL
            If Not IsCalcCol(c) Then
                If Not Blank(v(r, c)) Then
                    NextDataRow = FIRST_ROW + r - LBound(v, 1) + 1
                    Exit Function
                End If
            End If
        Next c
    Next r
    NextDataRow = FIRST_ROW
End Function

Private Function FindRow(ByVal no As String) As Long
    Dim v As Variant, r As Long
    FindRow = 0
    no = Trim(no)
    If no = "" Then Exit Function
    v = DataBlock()
    For r = LBound(v, 1) To UBound(v, 1)
        If Not Blank(v(r, COL_NO)) Then
            If Trim(CStr(v(r, COL_NO))) = no Then
                FindRow = FIRST_ROW + r - LBound(v, 1)
                Exit Function
            End If
        End If
    Next r
End Function

Private Function NextNo() As String
    Dim v As Variant, r As Long, mx As Double
    mx = 0
    v = DataBlock()
    For r = LBound(v, 1) To UBound(v, 1)
        If Not Blank(v(r, COL_NO)) Then
            If IsNumeric(v(r, COL_NO)) Then
                If CDbl(v(r, COL_NO)) > mx Then mx = CDbl(v(r, COL_NO))
            End If
        End If
    Next r
    NextNo = CStr(Int(mx) + 1)
End Function

Private Function TypeNo() As Long
    If Val(CStr(shForm.Range(TYPE_CELL).Value)) = 2 Then TypeNo = 2 Else TypeNo = 1
End Function

Private Function ValidForm() As Boolean
    Dim a As Variant, i As Long, v As Variant
    ValidForm = False
    If Blank(shForm.Range(PLATE_CELL).Value) And Blank(shForm.Range(VIN_CELL).Value) Then
        ShowMsg Msg(2), False
        Exit Function
    End If
    a = NumberCells()
    For i = LBound(a) To UBound(a)
        v = shForm.Range(a(i)).Value
        If Not Blank(v) Then
            If Not IsNumeric(v) Then
                ShowMsg Msg(10), False
                shForm.Range(a(i)).Select
                Exit Function
            End If
        End If
    Next i
    ValidForm = True
End Function

Private Sub WriteRow(ByVal r As Long)
    Dim a As Variant, cols As Variant, i As Long, v As Variant
    a = FormCells()
    cols = DataCols()
    For i = LBound(a) To UBound(a)
        v = shForm.Range(a(i)).Value
        If Blank(v) Then
            shData.Cells(r, cols(i)).ClearContents
        Else
            If VarType(v) = vbString Then v = Trim(v)
            shData.Cells(r, cols(i)).Value = v
        End If
    Next i
    If TypeNo() = 2 Then
        shData.Cells(r, COL_TYPE).Value = shSet.Range("E19").Value
    Else
        shData.Cells(r, COL_TYPE).Value = shSet.Range("E18").Value
    End If
End Sub

Private Sub ClearInputs()
    Dim a As Variant, i As Long
    a = FormCells()
    For i = LBound(a) To UBound(a)
        shForm.Range(a(i)).MergeArea.ClearContents
    Next i
    shForm.Range(TYPE_CELL).Value = 1
    shForm.Range(ROW_CELL).ClearContents
    shForm.Range(LOADED_NO_CELL).ClearContents
End Sub

Private Sub GoFirstInput()
    On Error Resume Next
    If ActiveSheet.Name = shForm.Name Then shForm.Range(FIRST_INPUT).Select
End Sub

Public Sub AddContract()
    Dim r As Long, no As String
    If Not ValidForm() Then Exit Sub
    no = FormNo()
    If no = "" Then
        no = NextNo()
        shForm.Range(NO_CELL).Value = no
    End If
    If FindRow(no) > 0 Then
        ShowMsg Msg(3), False
        Exit Sub
    End If
    r = NextDataRow()
    If r > LAST_ROW Then
        ShowMsg Msg(9), False
        Exit Sub
    End If
    WriteRow r
    shForm.Range(ROW_CELL).Value = r
    shForm.Range(LOADED_NO_CELL).Value = no
    ShowMsg Msg(1) & " " & no, True
End Sub

Public Sub LoadContract()
    Dim no As String, r As Long, a As Variant, cols As Variant, i As Long, v As Variant
    no = FormNo()
    If no = "" Then
        ShowMsg Msg(11), False
        Exit Sub
    End If
    r = FindRow(no)
    If r = 0 Then
        ShowMsg Msg(5), False
        Exit Sub
    End If
    ClearInputs
    a = FormCells()
    cols = DataCols()
    For i = LBound(a) To UBound(a)
        v = shData.Cells(r, cols(i)).Value
        If Not IsError(v) Then
            If Not Blank(v) Then shForm.Range(a(i)).Value = v
        End If
    Next i
    If Trim(CStr(shData.Cells(r, COL_TYPE).Value)) = Trim(CStr(shSet.Range("E19").Value)) Then
        shForm.Range(TYPE_CELL).Value = 2
    Else
        shForm.Range(TYPE_CELL).Value = 1
    End If
    shForm.Range(ROW_CELL).Value = r
    shForm.Range(LOADED_NO_CELL).Value = no
    ShowMsg Msg(4), True
End Sub

Public Sub UpdateContract()
    Dim r As Long, other As Long, no As String
    r = Val(CStr(shForm.Range(ROW_CELL).Value))
    If r < FIRST_ROW Or r > LAST_ROW Then
        ShowMsg Msg(7), False
        Exit Sub
    End If
    If Trim(CStr(shData.Cells(r, COL_NO).Value)) <> Trim(CStr(shForm.Range(LOADED_NO_CELL).Value)) Then
        ShowMsg Msg(12), False
        Exit Sub
    End If
    If Not ValidForm() Then Exit Sub
    no = FormNo()
    If no = "" Then
        ShowMsg Msg(11), False
        Exit Sub
    End If
    other = FindRow(no)
    If other > 0 And other <> r Then
        ShowMsg Msg(3), False
        Exit Sub
    End If
    WriteRow r
    shForm.Range(LOADED_NO_CELL).Value = no
    ShowMsg Msg(6), True
End Sub

Public Sub ClearForm()
    Dim no As String
    ClearInputs
    no = NextNo()
    shForm.Range(NO_CELL).Value = no
    shForm.Range(DATE_CELL).Value = Date
    shForm.Range(TIME_CELL).Value = TimeSerial(Hour(Now), Minute(Now), 0)
    If Not Blank(shSet.Range("B6").Value) Then shForm.Range(WRITER_CELL).Value = shSet.Range("B6").Value
    ShowMsg Msg(8) & " " & no, True
    GoFirstInput
End Sub

Public Sub PrintContract()
    Dim no As String
    no = FormNo()
    If no = "" Then
        ShowMsg Msg(11), False
        Exit Sub
    End If
    If FindRow(no) = 0 Then
        ShowMsg Msg(5), False
        Exit Sub
    End If
    shPrint.Range("B1").Value = no
    shPrint.Activate
End Sub

' The two type boxes are covered by clear shapes that run these.
Public Sub SetSale()
    shForm.Range(TYPE_CELL).Value = 1
End Sub

Public Sub SetSwap()
    shForm.Range(TYPE_CELL).Value = 2
End Sub

Public Sub ShowHistory()
    Dim key As String
    key = Trim(CStr(shForm.Range(PLATE_CELL).Value))
    If key = "" Then key = Trim(CStr(shForm.Range(VIN_CELL).Value))
    If key = "" Then
        ShowMsg Msg(2), False
        Exit Sub
    End If
    shHist.Range("B3").Value = key
    shHist.Activate
End Sub
'''
    mods = [{'name': 'ThisWorkbook', 'kind': 'doc', 'base': 'workbook', 'code': ''}]
    for sheet_name, code_name in CODENAMES.items():
        mods.append({'name': code_name, 'kind': 'doc', 'base': 'sheet',
                     'code': ''})
    mods.append({'name': 'modForm', 'kind': 'std', 'code': form})
    return mods


def drawing_xml(btn_row, radio_row, hotspots):
    px = lambda w: int(w * 7 + 0.5)               # column width -> pixels (Calibri 11 default font)
    emu = 9525
    height = 40 * 96 // 72 - 10                   # button height in pixels inside a 40pt row
    parts = []
    for i, (col, macro, text, primary) in enumerate(BUTTONS, start=2):
        width = px(WIDTHS[col]) - 10
        bg, fg = (NAVY, GOLD) if primary else (BAND, GOLD)
        parts.append(f'''<xdr:oneCellAnchor><xdr:from><xdr:col>{ord(col) - 65}</xdr:col><xdr:colOff>{5 * emu}</xdr:colOff><xdr:row>{btn_row - 1}</xdr:row><xdr:rowOff>{5 * emu}</xdr:rowOff></xdr:from><xdr:ext cx="{width * emu}" cy="{height * emu}"/><xdr:sp macro="[0]!{macro}" textlink=""><xdr:nvSpPr><xdr:cNvPr id="{i}" name="btn{macro}"/><xdr:cNvSpPr/></xdr:nvSpPr><xdr:spPr><a:prstGeom prst="roundRect"><a:avLst/></a:prstGeom><a:solidFill><a:srgbClr val="{bg}"/></a:solidFill><a:ln w="{19050 if primary else 9525}"><a:solidFill><a:srgbClr val="{GOLD if primary else NAVY}"/></a:solidFill></a:ln></xdr:spPr><xdr:txBody><a:bodyPr vertOverflow="clip" horzOverflow="clip" wrap="square" lIns="36000" rIns="36000" tIns="0" bIns="0" rtlCol="1" anchor="ctr"/><a:lstStyle/><a:p><a:pPr algn="ctr" rtl="1"/><a:r><a:rPr lang="ar-IQ" sz="{1400 if primary else (1100 if len(text) > 12 else 1200)}" b="1"><a:solidFill><a:srgbClr val="{fg}"/></a:solidFill><a:latin typeface="{FONT}"/><a:cs typeface="{FONT}"/></a:rPr><a:t>{escape(text)}</a:t></a:r></a:p></xdr:txBody></xdr:sp><xdr:clientData fPrintsWithSheet="0"/></xdr:oneCellAnchor>''')
    # clear click areas over the sale / exchange boxes (fully transparent fill stays clickable)
    for i, (cols, macro) in enumerate(hotspots, start=len(BUTTONS) + 2):
        col = cols[0]
        width, high = sum(px(WIDTHS[c]) for c in cols) - 4, 30 * 96 // 72 - 4
        parts.append(f'''<xdr:oneCellAnchor><xdr:from><xdr:col>{ord(col) - 65}</xdr:col><xdr:colOff>{2 * emu}</xdr:colOff><xdr:row>{radio_row - 1}</xdr:row><xdr:rowOff>{2 * emu}</xdr:rowOff></xdr:from><xdr:ext cx="{width * emu}" cy="{high * emu}"/><xdr:sp macro="[0]!{macro}" textlink=""><xdr:nvSpPr><xdr:cNvPr id="{i}" name="pick{macro[3:]}"/><xdr:cNvSpPr/></xdr:nvSpPr><xdr:spPr><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:solidFill><a:srgbClr val="FFFFFF"><a:alpha val="0"/></a:srgbClr></a:solidFill><a:ln><a:noFill/></a:ln></xdr:spPr></xdr:sp><xdr:clientData fPrintsWithSheet="0"/></xdr:oneCellAnchor>''')
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<xdr:wsDr xmlns:xdr="http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing" '
            'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">' + ''.join(parts) + '</xdr:wsDr>')


def add_buttons(path, sheet_name, btn_row, radio_row, hotspots):
    """Attach a drawing with macro buttons to one sheet of a saved workbook."""
    src = zipfile.ZipFile(path)
    files = {n: src.read(n) for n in src.namelist()}
    src.close()
    wbxml = files['xl/workbook.xml'].decode('utf-8')
    rid = re.search(r'<sheet [^>]*name="%s"[^>]*r:id="(rId\d+)"' % re.escape(escape(sheet_name)), wbxml).group(1)
    rels = files['xl/_rels/workbook.xml.rels'].decode('utf-8')
    target = re.search(r'<Relationship [^>]*Id="%s"[^>]*/>' % rid, rels).group(0)
    target = re.search(r'Target="([^"]+)"', target).group(1).lstrip('/')
    sheet_path = target if target.startswith('xl/') else 'xl/' + target
    n = 1
    while f'xl/drawings/drawing{n}.xml' in files:
        n += 1
    drawing = f'xl/drawings/drawing{n}.xml'
    files[drawing] = drawing_xml(btn_row, radio_row, hotspots).encode('utf-8')
    rel_path = sheet_path.replace('worksheets/', 'worksheets/_rels/') + '.rels'
    rel = (f'<Relationship Id="rIdBtn1" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
           f'relationships/drawing" Target="../drawings/drawing{n}.xml"/>')
    if rel_path in files:
        files[rel_path] = files[rel_path].decode('utf-8').replace('</Relationships>', rel + '</Relationships>').encode('utf-8')
    else:
        files[rel_path] = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns='
                           '"http://schemas.openxmlformats.org/package/2006/relationships">' + rel + '</Relationships>').encode('utf-8')
    sx = files[sheet_path].decode('utf-8')
    if 'xmlns:r=' not in sx[:600]:
        sx = sx.replace('<worksheet ', '<worksheet xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" ', 1)
    for tag in ('<legacyDrawing', '<legacyDrawingHF', '<picture', '<oleObjects', '<controls', '<webPublishItems',
                '<tableParts', '<extLst', '</worksheet>'):
        i = sx.find(tag)
        if i >= 0:
            sx = sx[:i] + '<drawing r:id="rIdBtn1"/>' + sx[i:]
            break
    files[sheet_path] = sx.encode('utf-8')
    ct = files['[Content_Types].xml'].decode('utf-8')
    ct = ct.replace('</Types>', f'<Override PartName="/{drawing}" ContentType='
                    '"application/vnd.openxmlformats-officedocument.drawing+xml"/></Types>')
    files['[Content_Types].xml'] = ct.encode('utf-8')
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as out:
        for name in ['[Content_Types].xml'] + [k for k in files if k != '[Content_Types].xml']:
            out.writestr(name, files[name])


def update_guide(wb):
    g = wb[SG]
    g['B1'] = 'سیستەمێ مەعرەزێ — Excel ب فۆرم'
    g['B4'] = ('1. پەرا «فۆرم»: زانیاریان ل خانێن سپی بنڤیسە و دوگمەیا «زێدەکرن» بکە، گرێبەست ب خۆ دچیتە پەرا «گرێبەست». '
               '«بینە ب ژمارێ» گرێبەستەکا کەڤن دئینیتە ناڤ فۆرمێ، «نووکرن» گوهۆڕینان پاشکەفت دکەت، «پاقژکرن» فۆرمێ بۆ گرێبەستەکا نوی ئامادە دکەت.')
    last = g.max_row + 2
    rows = [
        ('دوگمە و ماکرۆ', True),
        ('ئەڤ فایلە .xlsm ە و دوگمێن وێ ب ماکرۆ کار دکەن. ئەگەر Excel دوگمان ڕاوەستینیت: فایلێ داگرتی ب ڕاستێ ماوسێ کلیک بکە ← Properties ← Unblock ← OK، پاشی فایلی ڤەکە و «Enable Content» بکە.', False),
        ('هەر دەم وەکی .xlsm پاشکەفت بکە (Save)، ئەگەر وەکی .xlsx پاشکەفت بکەی دوگمە کار ناکەن.', False),
        ('ل سەر مۆبایلێ و Google Sheets ماکرۆ کار ناکەن، لێ دکاری ڕاستەوخۆ ل پەرا «گرێبەست» بنڤیسی.', False),
        ('گەڕیان بێ ماکرۆ ژی کار دکەت: ل پەرا «گەڕیان» یان «مێژوویا ترومبێلێ» بنڤیسە و Enter بکە.', False),
    ]
    for i, (t, h) in enumerate(rows, start=last):
        c = g[f'B{i}']; c.value = t
        base.style(c, 14 if h else 12, h, base.BLUE if h else '14213A', border=False)


def next_number(contracts):
    best = 0
    for c in contracts:
        try:
            best = max(best, int(float(str(c.get('no', '')).strip())))
        except ValueError:
            pass
    return best + 1


def build(out, contracts, search_plate='', people_key='', print_no='', shop=None):
    wb = base.make_workbook(contracts, search_plate, people_key, print_no, shop)
    ws, cells, status, btn_row = add_form(wb, next_number(contracts))
    update_guide(wb)
    wb.code_name = 'ThisWorkbook'
    for sheet in wb.worksheets:
        sheet.sheet_properties.codeName = CODENAMES[sheet.title]
    bin_ = build_vba_project(vba_modules(cells, status))
    arc = io.BytesIO()
    with zipfile.ZipFile(arc, 'w') as z:
        z.writestr('xl/vbaProject.bin', bin_)
        z.writestr('_rels/.rels', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"/>')
        z.writestr('[Content_Types].xml', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                   '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Override PartName="/xl/vbaProject.bin" ContentType="application/vnd.ms-office.vbaProject"/></Types>')
    wb.vba_archive = zipfile.ZipFile(arc)
    for name, pos in ((SR, 1), (SH, 2)):           # search tabs right after the form
        wb.move_sheet(name, offset=pos - wb.sheetnames.index(name))
    wb.active = 0
    for sheet in wb.worksheets:
        sheet.sheet_view.tabSelected = sheet.title == SF
    wb.save(out)
    t, sw = cells['type'], cells['swapbox']
    hotspots = [([t[0]], 'SetSale'), ([sw[0], chr(ord(sw[0]) + 1)], 'SetSwap')]
    add_buttons(out, SF, btn_row, int(t[1:]), hotspots)
    return cells, status, btn_row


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
            'notes': 'ڕێزا نموونە: ژێببە و گرێبەستێن خۆ تومار بکە.'}]
    shop = {'instagram': sys.argv[3]} if len(sys.argv) > 3 else None
    plate = (data[0].get('car') or {}).get('plate', '') if data else ''
    who = ((data[0].get('b') or {}).get('name') or '') if data else ''
    build(out, data, plate, who, str(data[0].get('no', '')) if data else '', shop)
    print('wrote', out)
