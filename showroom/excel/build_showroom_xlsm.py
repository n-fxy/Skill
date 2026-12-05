"""Build the macro-enabled showroom workbook: the workbook of build_showroom_xlsx.py plus an
entry form sheet (blue panel, gold-on-blue labels, white boxes) whose buttons save, load,
update and print contracts.

Usage:
    python build_showroom_xlsm.py OUT.xlsm [contracts.json]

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
from build_showroom_xlsx import COLS, FMT, FONT, R1, R2, SC, SET, SG, SH, SP, SPR, SS, q
from vba_project import build_vba_project

SF = 'فۆرم'
NAVY, BAND, GOLD, PANEL, EDGE = '1F3864', '2F5597', 'FFC000', 'DCE6F2', '8EA9DB'
COLNO = {k: i + 1 for i, (k, *_r) in enumerate(COLS)}
KIND = {k: kind for k, _h, _w, kind in COLS}

# form layout: rows of (label, key, cell) on the right half (C, D:E) and the left half (G, H:I)
SECTIONS = [
    ('زانیاریێن گرێبەستێ', None, [
        (('ژمارا گرێبەستێ', 'no'), ('مێژوو', 'date')),
        (('جۆرێ ڕێکەفتنێ', 'type'), ('دەمژمێر', 'time')),
        (('ڕۆژ', 'day'), ('نڤیسەر', 'writer')),
    ]),
    ('فروشیار — لایێ ئێکێ', 'بکر — لایێ دوویێ', [
        (('ناڤ', 's_name'), ('ناڤ', 'b_name')),
        (('خوجهی', 's_addr'), ('خوجهی', 'b_addr')),
        (('موبایل', 's_phone'), ('موبایل', 'b_phone')),
        (('کار', 's_job'), ('کار', 'b_job')),
    ]),
    ('ترومبێل', None, [
        (('ژمارا ترومبێلێ', 'plate'), ('جۆر', 'make')),
        (('شێوە', 'body'), ('مودێل', 'year')),
        (('ژمارا شاسی', 'vin'), ('ژمارا ماتۆری', 'engine')),
        (('ڕەنگ', 'color'), ('کیلۆمەتر', 'km')),
        (('گێر', 'gear'), ('سووتەمەنی', 'fuel')),
        (('خودان ل هاتن و چوونێ', 'owner'), ('موبایلا خودانی', 'ownerPhone')),
        (('ژمارا سالنامێ', 'reg'), ('ڕەوشا ترومبێلێ', 'cond')),
    ]),
    ('ترومبێلا گهورینێ — تنێ ل گهورینێ', None, [
        (('ژمارا ترومبێلێ', 'p2'), ('جۆر', 'm2')),
        (('مودێل', 'y2'), ('ژمارا شاسی', 'v2')),
        (('ڕەنگ', 'c2'), None),
    ]),
    ('پارە و سزا', None, [
        (('بها ($)', 'price'), ('وەرگرتی ($)', 'paid')),
        (('مای ($)', 'rem'), ('هەتا مێژوویا', 'due')),
        (('سزایێ ترومبێلا لایێ ئێکێ (دینار)', 'feeS'), ('سزایێ ترومبێلا لایێ دوویێ (دینار)', 'feeB')),
        (('سزایێ پاشڤەبوونێ ($)', 'pen'), None),
        (('تێبینی', 'notes'), 'wide'),
    ]),
]
FORMULA_KEYS = {'day', 'rem'}          # shown on the form, computed, never written
LISTS = {'body': 'F', 'gear': 'G', 'fuel': 'H', 'color': 'I', 'c2': 'I', 'make': 'J', 'm2': 'J'}
MESSAGES = [  # Msg(1).. in the VBA, kept in M6.. on the form sheet
    '✔ گرێبەست هاتە زێدەکرن. ژمارا وێ:',
    'ژمارا ترومبێلێ یان ژمارا شاسی بنڤیسە.',
    'ئەڤ ژمارا گرێبەستێ بەری نوکە هاتیە تومارکرن. ژمارەکا دی بنڤیسە، یان «بینە» و پاشی «نووکرن» بکاربینە.',
    'گرێبەست هاتە ئینان. پشتی گوهۆڕینێ «نووکرن» بکە.',
    'ئەڤ ژمارا گرێبەستێ نەهاتە دیتن.',
    '✔ گرێبەست هاتە نووکرن.',
    'پێشی ژمارا گرێبەستێ بنڤیسە و «بینە» بکە، پاشی «نووکرن».',
    'فۆرم پاقژ بوو. ژمارا گرێبەستا نوی:',
    f'جهێ گرێبەستان تژی بوو ({R2 - R1 + 1} ڕێز).',
    'بها، پارە، سزا و کیلۆمەتر دڤێت تنێ ژمارە بن.',
    'ژمارا گرێبەستێ بنڤیسە.',
    'ڕێزێن پەرا «گرێبەست» هاتینە گوهۆڕین. دیسا «بینە» بکە، پاشی «نووکرن».',
]
BUTTONS = [  # column, macro, text, primary
    ('C', 'AddContract', 'زێدەکرن', True), ('D', 'UpdateContract', 'نووکرن', False),
    ('E', 'ClearForm', 'پاقژکرن', False), ('G', 'LoadContract', 'بینە ب ژمارێ', False),
    ('H', 'PrintContract', 'چاپکرن', False), ('I', 'ShowHistory', 'مێژوویا ترومبێلێ', False),
]
WIDTHS = {'A': 2, 'B': 2.5, 'C': 19, 'D': 15, 'E': 15, 'F': 2.5, 'G': 19, 'H': 15, 'I': 15, 'J': 2.5, 'K': 2}
CODENAMES = {SF: 'shForm', SG: 'shGuide', SC: 'shData', SH: 'shHist', SP: 'shPeople', SS: 'shSum',
             SPR: 'shPrint', SET: 'shSet'}


def fill(c):
    return PatternFill('solid', start_color=c, end_color=c)


def add_form(wb, next_no):
    ws = wb.create_sheet(SF, 0)
    ws.sheet_view.rightToLeft = True
    ws.sheet_view.showGridLines = False
    ws.sheet_properties.tabColor = NAVY
    for col, w in WIDTHS.items():
        ws.column_dimensions[col].width = w
    ws.column_dimensions['M'].hidden = True
    thin = Side(style='thin', color=EDGE)
    box = Border(left=thin, right=thin, top=thin, bottom=thin)
    rtl = dict(vertical='center', wrap_text=True, readingOrder=2)

    def label(ref, text):
        c = ws[ref]; c.value = text
        c.font = Font(name=FONT, size=11, bold=True, color=GOLD)
        c.fill = fill(BAND); c.alignment = Alignment(horizontal='center', **rtl)
        c.border = Border(left=Side(style='thin', color=NAVY), right=Side(style='thin', color=NAVY),
                          top=Side(style='thin', color=NAVY), bottom=Side(style='thin', color=NAVY))

    def box_input(rng, fmt='@', bg='FFFFFF', bold=False):
        first = rng.split(':')[0]
        if ':' in rng:
            ws.merge_cells(rng)
        for row in ws[rng] if ':' in rng else [[ws[rng]]]:
            for c in row:
                c.fill = fill(bg); c.border = box
                c.font = Font(name=FONT, size=12, bold=bold, color='111111')
                c.alignment = Alignment(horizontal='right', indent=1, **rtl)
                c.number_format = fmt
        return ws[first]

    cells, row = {}, 5
    section_rows = []
    for head_r, head_l, lines in SECTIONS:
        ws.row_dimensions[row].height = 26
        section_rows.append(row)
        for text, rng in ((head_r, 'C{0}:E{0}' if head_l else 'C{0}:I{0}'), (head_l, 'G{0}:I{0}')):
            if not text:
                continue
            rng = rng.format(row)
            ws.merge_cells(rng)
            c = ws[rng.split(':')[0]]; c.value = text
            c.font = Font(name=FONT, size=13, bold=True, color=NAVY)
            c.alignment = Alignment(horizontal='right', indent=1, **rtl)
            for cc in ws[rng][0]:
                cc.border = Border(bottom=Side(style='medium', color=BAND))
        row += 1
        for right, left in lines:
            ws.row_dimensions[row].height = 30
            for half, spec in ((0, right), (1, left)):
                lab, inp = ('C', 'D{0}:E{0}') if half == 0 else ('G', 'H{0}:I{0}')
                if spec == 'wide':
                    continue
                if spec is None:
                    continue
                text, key = spec
                label(f'{lab}{row}', text)
                if key == 'type':
                    for ref, n in ((f'D{row}', 1), (f'E{row}', 2)):
                        c = box_input(ref)
                        c.value = f'=IF($M$2={n},"●  ","○  ")&{q(SET)}!$E${17 + n}'
                        c.alignment = Alignment(horizontal='center', **rtl)
                        c.number_format = 'General'
                    cells[key] = f'D{row}'
                    continue
                rng = (inp if left != 'wide' else 'D{0}:I{0}').format(row)
                fmt = {'day': 'General', 'rem': '$#,##0'}.get(key) or FMT.get(KIND[key], '@')
                c = box_input(rng, fmt, bg='F2F2F2' if key in FORMULA_KEYS else 'FFFFFF',
                              bold=key in ('no', 'plate', 'rem'))
                cells[key] = rng.split(':')[0]
            if left == 'wide':
                ws.row_dimensions[row].height = 46
            row += 1
        row += 1                                   # gap after each section
    last_field_row = row - 2

    # computed boxes
    d, p, pd = cells['date'], cells['price'], cells['paid']
    ws[cells['day']] = (f'=IF(ISNUMBER({d}),CHOOSE(WEEKDAY({d}),"ئێکشەمبی","دووشەمبی","سێشەمبی",'
                        f'"چارشەمبی","پێنجشەمبی","ئەینی","شەمبی"),"")')
    ws[cells['rem']] = f'=IF(ISNUMBER({p}),MAX(0,{p}-N({pd})),"")'
    ws[cells['rem']].font = Font(name=FONT, size=12, bold=True, color=base.RED)
    ws[cells['no']] = str(next_no)

    # title band
    ws.merge_cells('C3:I3')
    ws['C3'] = 'فۆرما تومارکرنا گرێبەستان'
    ws['C3'].font = Font(name=FONT, size=20, bold=True, color=GOLD)
    ws['C3'].fill = fill(NAVY)
    ws['C3'].alignment = Alignment(horizontal='center', **rtl)
    ws.row_dimensions[3].height = 44
    ws.merge_cells('C4:I4')
    ws['C4'] = 'خانێن سپی پڕ بکە، پاشی «زێدەکرن». بۆ گوهۆڕینا گرێبەستەکا کەڤن: ژمارا وێ بنڤیسە و «بینە» بکە.'
    ws['C4'].font = Font(name=FONT, size=10, color=NAVY)
    ws['C4'].alignment = Alignment(horizontal='center', **rtl)
    ws.row_dimensions[4].height = 30

    btn_row = last_field_row + 2
    status = f'C{btn_row + 2}'
    ws.row_dimensions[btn_row].height = 40
    ws.row_dimensions[btn_row + 1].height = 6
    ws.merge_cells(f'{status}:I{btn_row + 2}')
    ws[status] = 'خانێن سپی پڕ بکە، پاشی دوگمەیا «زێدەکرن» بکە.'
    ws[status].font = Font(name=FONT, size=12, bold=True, color=NAVY)
    ws[status].fill = fill('FFFFFF')
    ws[status].alignment = Alignment(horizontal='center', **rtl)
    ws[status].border = Border(top=thin, bottom=thin)
    ws.row_dimensions[btn_row + 2].height = 34
    bottom = btn_row + 3

    # light blue panel with a thick navy frame (B2:J<bottom>)
    edge = Side(style='thick', color=NAVY)
    for r in range(2, bottom + 1):
        for col in 'BCDEFGHIJ':
            c = ws[f'{col}{r}']
            if c.fill is None or c.fill.fgColor.rgb in (None, '00000000'):
                c.fill = fill(PANEL)
            b = copy(c.border)
            c.border = Border(left=edge if col == 'J' else b.left, right=edge if col == 'B' else b.right,
                              top=edge if r == 2 else b.top, bottom=edge if r == bottom else b.bottom)
    ws.row_dimensions[2].height = 10
    ws.row_dimensions[bottom].height = 10
    ws.row_dimensions[1].height = 10
    for r in range(1, bottom + 1):                 # fixed heights: hidden helper text can't stretch rows
        if ws.row_dimensions[r].height is None:
            ws.row_dimensions[r].height = 12

    # hidden state and texts (column M)
    ws['M1'] = 'state'
    ws['M2'] = 1                    # 1 = sale, 2 = exchange
    ws['M3'] = None                 # data row of the contract on the form
    ws['M4'] = None                 # its contract number when it was loaded
    for i, text in enumerate(MESSAGES, start=6):
        ws[f'M{i}'] = text
    for r in range(1, 6 + len(MESSAGES)):          # wrapped text never spills out of the hidden column
        ws[f'M{r}'].alignment = Alignment(wrap_text=True, vertical='top')

    # exchange boxes fade out unless the type is exchange; the chosen radio is highlighted
    ex_rows = [r for r in range(section_rows[3] + 1, section_rows[4] - 1)]
    grey = FormulaRule(formula=['$M$2<>2'], fill=fill('E4E9F2'), font=Font(color='A6B3C9'))
    for r in ex_rows:
        ws.conditional_formatting.add(f'C{r}:I{r}', grey)
    t = cells['type']; tr = int(t[1:])
    ws.conditional_formatting.add(f'D{tr}', FormulaRule(formula=['$M$2=1'], fill=fill('FFF2CC'),
                                                        font=Font(bold=True, color=NAVY)))
    ws.conditional_formatting.add(f'E{tr}', FormulaRule(formula=['$M$2=2'], fill=fill('FFF2CC'),
                                                        font=Font(bold=True, color=NAVY)))
    for key, col in LISTS.items():
        dv = DataValidation(type='list', formula1=f"{q(SET)}!${col}$18:${col}$45", allow_blank=True)
        dv.showErrorMessage = False
        dv.add(cells[key])
        ws.add_data_validation(dv)
    ws.print_area = f'B2:J{bottom}'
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
    form = f'''Option Explicit

' Entry form of the showroom workbook (generated by build_showroom_xlsm.py).
' Texts shown to the user are in hidden cells M6:M17 of the form sheet.

Private Const FIRST_ROW As Long = {R1}
Private Const LAST_ROW As Long = {R2}
Private Const COL_NO As Long = {COLNO['no']}
Private Const COL_TYPE As Long = {COLNO['type']}
Private Const COL_DAY As Long = {COLNO['day']}
Private Const COL_REM As Long = {COLNO['rem']}
Private Const LAST_COL As Long = {len(COLS)}
Private Const STATUS_CELL As String = "{status}"
Private Const NO_CELL As String = "{cells['no']}"
Private Const DATE_CELL As String = "{cells['date']}"
Private Const TIME_CELL As String = "{cells['time']}"
Private Const WRITER_CELL As String = "{cells['writer']}"
Private Const PLATE_CELL As String = "{cells['plate']}"
Private Const VIN_CELL As String = "{cells['vin']}"
Private Const FIRST_INPUT As String = "{cells['s_name']}"
Private Const TYPE_CELL As String = "M2"
Private Const ROW_CELL As String = "M3"
Private Const LOADED_NO_CELL As String = "M4"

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
    Msg = CStr(shForm.Range("M" & (5 + n)).Value)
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

Private Function DataBlock() As Variant
    DataBlock = shData.Range(shData.Cells(FIRST_ROW, 1), shData.Cells(LAST_ROW, LAST_COL)).Value
End Function

' First free row after the last row that has anything typed in it.
Private Function NextDataRow() As Long
    Dim v As Variant, r As Long, c As Long
    v = DataBlock()
    For r = UBound(v, 1) To LBound(v, 1) Step -1
        For c = 1 To LAST_COL
            If c <> COL_DAY And c <> COL_REM Then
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


def drawing_xml(btn_row, radio_row):
    px = lambda w: int(w * 7 + 0.5)               # column width -> pixels (Calibri 11 default font)
    emu = 9525
    height = 40 * 96 // 72 - 10                   # button height in pixels inside a 40pt row
    parts = []
    for i, (col, macro, text, primary) in enumerate(BUTTONS, start=2):
        width = px(WIDTHS[col]) - 10
        bg, fg = (NAVY, GOLD) if primary else (BAND, GOLD)
        parts.append(f'''<xdr:oneCellAnchor><xdr:from><xdr:col>{ord(col) - 65}</xdr:col><xdr:colOff>{5 * emu}</xdr:colOff><xdr:row>{btn_row - 1}</xdr:row><xdr:rowOff>{5 * emu}</xdr:rowOff></xdr:from><xdr:ext cx="{width * emu}" cy="{height * emu}"/><xdr:sp macro="[0]!{macro}" textlink=""><xdr:nvSpPr><xdr:cNvPr id="{i}" name="btn{macro}"/><xdr:cNvSpPr/></xdr:nvSpPr><xdr:spPr><a:prstGeom prst="roundRect"><a:avLst/></a:prstGeom><a:solidFill><a:srgbClr val="{bg}"/></a:solidFill><a:ln w="{19050 if primary else 9525}"><a:solidFill><a:srgbClr val="{GOLD if primary else NAVY}"/></a:solidFill></a:ln></xdr:spPr><xdr:txBody><a:bodyPr vertOverflow="clip" horzOverflow="clip" wrap="square" lIns="36000" rIns="36000" tIns="0" bIns="0" rtlCol="1" anchor="ctr"/><a:lstStyle/><a:p><a:pPr algn="ctr" rtl="1"/><a:r><a:rPr lang="ar-IQ" sz="{1400 if primary else (1100 if len(text) > 12 else 1200)}" b="1"><a:solidFill><a:srgbClr val="{fg}"/></a:solidFill><a:latin typeface="{FONT}"/><a:cs typeface="{FONT}"/></a:rPr><a:t>{escape(text)}</a:t></a:r></a:p></xdr:txBody></xdr:sp><xdr:clientData fPrintsWithSheet="0"/></xdr:oneCellAnchor>''')
    # clear click areas over the sale / exchange boxes (fully transparent fill stays clickable)
    for i, (col, macro) in enumerate((('D', 'SetSale'), ('E', 'SetSwap')), start=len(BUTTONS) + 2):
        width, high = px(WIDTHS[col]) - 4, 30 * 96 // 72 - 4
        parts.append(f'''<xdr:oneCellAnchor><xdr:from><xdr:col>{ord(col) - 65}</xdr:col><xdr:colOff>{2 * emu}</xdr:colOff><xdr:row>{radio_row - 1}</xdr:row><xdr:rowOff>{2 * emu}</xdr:rowOff></xdr:from><xdr:ext cx="{width * emu}" cy="{high * emu}"/><xdr:sp macro="[0]!{macro}" textlink=""><xdr:nvSpPr><xdr:cNvPr id="{i}" name="pick{macro[3:]}"/><xdr:cNvSpPr/></xdr:nvSpPr><xdr:spPr><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:solidFill><a:srgbClr val="FFFFFF"><a:alpha val="0"/></a:srgbClr></a:solidFill><a:ln><a:noFill/></a:ln></xdr:spPr></xdr:sp><xdr:clientData fPrintsWithSheet="0"/></xdr:oneCellAnchor>''')
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<xdr:wsDr xmlns:xdr="http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing" '
            'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">' + ''.join(parts) + '</xdr:wsDr>')


def add_buttons(path, sheet_name, btn_row, radio_row):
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
    files[drawing] = drawing_xml(btn_row, radio_row).encode('utf-8')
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


def build(out, contracts, search_plate='', people_key='', print_no=''):
    wb = base.make_workbook(contracts, search_plate, people_key, print_no)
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
    wb.active = 0
    for sheet in wb.worksheets:
        sheet.sheet_view.tabSelected = sheet.title == SF
    wb.save(out)
    add_buttons(out, SF, btn_row, int(cells['type'][1:]))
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
            'car': {'plate': '24 M 11111', 'make': 'MG5', 'body': 'صالون', 'year': '2025', 'color': 'سپی'},
            'price': 10000, 'paid': 9000, 'due': '2027-01-01', 'feeS': 150000,
            'notes': 'ڕێزا نموونە: ژێببە و گرێبەستێن خۆ تومار بکە.'}]
    plate = (data[0].get('car') or {}).get('plate', '') if data else ''
    who = ((data[0].get('b') or {}).get('name') or '') if data else ''
    build(out, data, plate, who, str(data[0].get('no', '')) if data else '')
    print('wrote', out)
