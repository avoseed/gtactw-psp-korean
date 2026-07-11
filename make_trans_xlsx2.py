# -*- coding: utf-8 -*-
"""번역교정 스프레드시트 v2: 종류 + 화자 열 추가(톤 참고용).
대분류별 시트, 각 행에 세부종류/화자. 수정본 열 노란배경."""
import json
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

rows = json.load(open('scratchpad/trans_rows2.json', encoding='utf-8'))
FONT = 'Arial'
hdr_fill = PatternFill('solid', fgColor='2F5496')
hdr_font = Font(name=FONT, bold=True, color='FFFFFF', size=10)
edit_fill = PatternFill('solid', fgColor='FFF2CC')
diff_fill = PatternFill('solid', fgColor='FCE4D6')
cell_font = Font(name=FONT, size=10)
wrap = Alignment(wrap_text=True, vertical='top')
thin = Side(style='thin', color='D0D0D0')
border = Border(left=thin, right=thin, top=thin, bottom=thin)

COLS = [('위치', 8), ('세부종류', 16), ('화자', 11), ('원본(영문)', 50),
        ('번역본(현재 게임)', 48), ('참고(완전판)', 48), ('수정본(여기에 입력)', 50), ('차이', 5)]

# 세부종류 → 대분류 시트
def group(kind):
    if kind.startswith('스토리'): return '스토리(대사)'
    if kind.startswith('이메일'): return '이메일'
    if kind.startswith('튜토리얼'): return '튜토리얼_도움말'
    if kind.startswith('미션'): return '미션(브리핑·일지)'
    if kind.startswith('NPC'): return 'NPC잡담'
    if kind == '크레딧': return '크레딧'
    if kind in ('PDA/UI', 'UI/시스템'): return 'UI_시스템'
    return '기타(안내)'

ORDER = ['스토리(대사)', '이메일', '미션(브리핑·일지)', '튜토리얼_도움말',
         'UI_시스템', 'NPC잡담', '크레딧', '기타(안내)']
by_grp = {}
for r in rows:
    by_grp.setdefault(group(r['kind']), []).append(r)

wb = Workbook()
# 범례
lg = wb.active; lg.title = '읽어주세요'; lg.sheet_view.showGridLines = False
legend = [
    ('GTA:CTW 한글패치 — 번역 교정 시트', 14, True), ('', 10, False),
    ('■ 사용법', 12, True),
    ('· 노란색 "수정본" 열에만 입력하세요. "종류"와 "화자" 열을 보고 어조·말투를 맞춰 주세요.', 10, False),
    ('· 함께 드린 "번역_프롬프트.md"에 캐릭터 성격·종류별 어조 가이드가 있습니다. 꼭 참고하세요.', 10, False),
    ('· "차이"=★ : 현재 게임 번역이 완전판과 다름(축약/구버전). 우선 검토.', 10, False),
    ('· 수정본을 비우면 현재 번역이 유지됩니다.', 10, False), ('', 10, False),
    ('■ 표기 규칙 (반드시 보존)', 12, True),
    ('· ⏎ = 줄바꿈. 위치 그대로 유지.', 10, False),
    ('· <ff00> <ff0c> <feff> 등 <...> = 게임 제어코드(색·버튼·변수). 개수·위치 바꾸지 말 것.', 10, False),
    ('', 10, False),
    ('■ 시트 (우선순위 순)', 12, True),
    ('· 스토리(대사) → 이메일 → 미션 → 튜토리얼/도움말 → UI/시스템 → NPC잡담 → 크레딧 → 기타', 10, False),
    ('· "화자" 열 = 대사의 말하는 인물. 캐릭터 성격에 맞는 말투로(프롬프트 참고).', 10, False),
]
for i, (t, sz, b) in enumerate(legend, 1):
    lg.cell(row=i, column=1, value=t).font = Font(name=FONT, size=sz, bold=b)
lg.column_dimensions['A'].width = 115

for grp in ORDER:
    data = by_grp.get(grp, [])
    if not data: continue
    ws = wb.create_sheet(grp[:31]); ws.freeze_panes = 'A2'; ws.sheet_view.showGridLines = False
    for j, (h, w) in enumerate(COLS, 1):
        c = ws.cell(row=1, column=j, value=h)
        c.font = hdr_font; c.fill = hdr_fill
        c.alignment = Alignment(wrap_text=True, vertical='center', horizontal='center'); c.border = border
        ws.column_dimensions[get_column_letter(j)].width = w
    for i, r in enumerate(data, 2):
        vals = [r['loc'], r['kind'], r['speaker'], r['en'], r['cur'], r['ref'], '', r['differs']]
        for j, v in enumerate(vals, 1):
            c = ws.cell(row=i, column=j, value=v)
            c.font = cell_font; c.alignment = wrap; c.border = border
            if j == 7: c.fill = edit_fill
            if j == 1 and r['differs']: c.fill = diff_fill
    ws.auto_filter.ref = 'A1:H%d' % (len(data)+1)

wb.save('GTACTW_번역교정.xlsx')
print('저장: GTACTW_번역교정.xlsx')
from collections import Counter
for s in wb.sheetnames:
    n = wb[s].max_row - 1 if s != '읽어주세요' else 0
    print('  %s: %d행' % (s, n))
