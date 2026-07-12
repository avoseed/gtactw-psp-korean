# -*- coding: utf-8 -*-
"""오역 점검 결과 → 스프레드시트(GTACTW_오역목록.xlsx). 심각도순 정렬."""
import json
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

rows = json.load(open('scratchpad/mistrans_all.json', encoding='utf-8'))
sev_order = {'높음': 0, '중간': 1, '낮음': 2}
rows.sort(key=lambda r: (sev_order.get(r['sev'], 3), r['loc']))

FONT = 'Arial'
wb = Workbook(); ws = wb.active; ws.title = '오역목록'
ws.freeze_panes = 'A2'; ws.sheet_view.showGridLines = False
hdr_fill = PatternFill('solid', fgColor='C00000')
hdr_font = Font(name=FONT, bold=True, color='FFFFFF', size=10)
sev_fill = {'높음': PatternFill('solid', fgColor='FFC7CE'),
            '중간': PatternFill('solid', fgColor='FFEB9C'),
            '낮음': PatternFill('solid', fgColor='E2EFDA')}
cell_font = Font(name=FONT, size=10)
wrap = Alignment(wrap_text=True, vertical='top')
thin = Side(style='thin', color='D0D0D0'); border = Border(left=thin, right=thin, top=thin, bottom=thin)

COLS = [('위치', 9), ('심각도', 8), ('종류', 13), ('유형', 14),
        ('영문 원본', 46), ('현재 번역', 34), ('제안 수정', 46)]
for j, (h, w) in enumerate(COLS, 1):
    c = ws.cell(row=1, column=j, value=h)
    c.font = hdr_font; c.fill = hdr_fill
    c.alignment = Alignment(wrap_text=True, vertical='center', horizontal='center'); c.border = border
    ws.column_dimensions[chr(64+j)].width = w
for i, r in enumerate(rows, 2):
    vals = [r['loc'], r['sev'], r['cat'], r['type'], r['en'], r['cur'], r['fix']]
    for j, v in enumerate(vals, 1):
        c = ws.cell(row=i, column=j, value=v)
        c.font = cell_font; c.alignment = wrap; c.border = border
        if j == 2: c.fill = sev_fill.get(r['sev'])
ws.auto_filter.ref = 'A1:G%d' % (len(rows)+1)
wb.save('GTACTW_오역목록.xlsx')
from collections import Counter
sc = Counter(r['sev'] for r in rows)
print('오역목록 %d건 (높음 %d, 중간 %d, 낮음 %d)' % (len(rows), sc['높음'], sc['중간'], sc['낮음']))
