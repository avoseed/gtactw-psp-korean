# -*- coding: utf-8 -*-
"""오역 + 검열 교정을 통합 스프레드시트로(GTACTW_교정목록.xlsx)."""
import json
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

mis = json.load(open('scratchpad/mistrans_all.json', encoding='utf-8'))
cen = json.load(open('scratchpad/censor_found.json', encoding='utf-8'))
rows = []
for m in mis:
    rows.append({'loc': m['loc'], 'kind': '오역', 'detail': '%s/%s' % (m['sev'], m['type']),
                 'en': m['en'], 'cur': m['cur'], 'fix': m['fix']})
for c in cen:
    rows.append({'loc': c['loc'], 'kind': '검열', 'detail': c['type'],
                 'en': c['en'], 'cur': c['cur'], 'fix': c['fix']})

FONT = 'Arial'
wb = Workbook(); ws = wb.active; ws.title = '교정목록'
ws.freeze_panes = 'A2'; ws.sheet_view.showGridLines = False
hf = PatternFill('solid', fgColor='2F5496'); hfont = Font(name=FONT, bold=True, color='FFFFFF', size=10)
kf = {'오역': PatternFill('solid', fgColor='FFEB9C'), '검열': PatternFill('solid', fgColor='F4CCCC')}
cf = Font(name=FONT, size=10); wrap = Alignment(wrap_text=True, vertical='top')
thin = Side(style='thin', color='D0D0D0'); bd = Border(left=thin, right=thin, top=thin, bottom=thin)
COLS = [('위치', 9), ('구분', 6), ('유형', 15), ('영문 원본', 44), ('현재 번역', 34), ('반영된 수정', 44)]
for j, (h, w) in enumerate(COLS, 1):
    c = ws.cell(1, j, h); c.font = hfont; c.fill = hf
    c.alignment = Alignment(wrap_text=True, vertical='center', horizontal='center'); c.border = bd
    ws.column_dimensions[chr(64+j)].width = w
rows.sort(key=lambda r: (r['kind'], r['loc']))
for i, r in enumerate(rows, 2):
    for j, v in enumerate([r['loc'], r['kind'], r['detail'], r['en'], r['cur'], r['fix']], 1):
        c = ws.cell(i, j, v); c.font = cf; c.alignment = wrap; c.border = bd
        if j == 2: c.fill = kf.get(r['kind'])
ws.auto_filter.ref = 'A1:F%d' % (len(rows)+1)
wb.save('GTACTW_교정목록.xlsx')
print('교정목록 %d건 (오역 %d, 검열 %d)' % (len(rows), len(mis), len(cen)))
