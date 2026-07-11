# -*- coding: utf-8 -*-
"""번역교정 스프레드시트 생성.
시트: 종류별(이메일/미션일지/미션브리핑/튜토리얼/PDA_UI/기타) + 범례.
컬럼: 위치 | 원본(영문) | 번역본(현재) | 참고(완전판) | 수정본(빈칸) | 차이
수정본 열은 노란배경(사용자 입력). ★=현재 롬번역이 완전판과 다름(우선검토)."""
import json
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

rows = json.load(open('scratchpad/trans_rows.json', encoding='utf-8'))

FONT = 'Arial'
hdr_fill = PatternFill('solid', fgColor='2F5496')
hdr_font = Font(name=FONT, bold=True, color='FFFFFF', size=10)
edit_fill = PatternFill('solid', fgColor='FFF2CC')   # 수정본 열(연노랑)
diff_fill = PatternFill('solid', fgColor='FCE4D6')   # ★차이행 위치셀(연주황)
cell_font = Font(name=FONT, size=10)
wrap = Alignment(wrap_text=True, vertical='top')
thin = Side(style='thin', color='D0D0D0')
border = Border(left=thin, right=thin, top=thin, bottom=thin)

COLS = [('위치', 9), ('원본(영문)', 55), ('번역본(현재 게임)', 55),
        ('참고(완전판)', 55), ('수정본(여기에 입력)', 55), ('차이', 6)]

# 종류 순서(우선순위)
ORDER = ['이메일', '미션일지', '미션브리핑', '튜토리얼/도움말', 'PDA/UI', '기타']
SHEETNAME = {'이메일':'이메일', '미션일지':'미션일지', '미션브리핑':'미션브리핑',
             '튜토리얼/도움말':'튜토리얼_도움말', 'PDA/UI':'PDA_UI', '기타':'기타(대사·시스템)'}
by_kind = {}
for r in rows:
    k = r['kind'] or '기타'
    by_kind.setdefault(k, []).append(r)

wb = Workbook()
# --- 범례 시트 ---
lg = wb.active
lg.title = '읽어주세요'
lg.sheet_view.showGridLines = False
legend = [
    ('GTA:CTW 한글패치 — 번역 교정 시트', 14, True),
    ('', 10, False),
    ('■ 사용법', 12, True),
    ('· 노란색 "수정본" 열에만 수정 번역을 입력하세요. 나머지 열은 참고용(수정 불필요).', 10, False),
    ('· "원본(영문)"과 "참고(완전판)"을 비교해 자연스러운 한국어로 다듬어 주세요.', 10, False),
    ('· "차이" 열의 ★ = 현재 게임에 나오는 번역이 완전판과 다름(축약/구버전). 우선 검토 대상.', 10, False),
    ('· 수정본을 비워두면 현재 번역(또는 완전판)이 그대로 유지됩니다.', 10, False),
    ('', 10, False),
    ('■ 표기 규칙 (중요 — 반드시 보존)', 12, True),
    ('· ⏎ = 줄바꿈. 수정본에서도 줄바꿈 위치에 ⏎ 를 그대로 넣어주세요.', 10, False),
    ('· <ff00> <ff0c> 등 <...> = 게임 제어코드(글자색·버튼아이콘·변수). 위치·개수를 바꾸지 말고 그대로 두세요.', 10, False),
    ('· <feff> = 게임이 채우는 변수(이름·금액 등). 삭제 금지.', 10, False),
    ('', 10, False),
    ('■ 시트 구성 (우선순위 순)', 12, True),
    ('· 이메일 → 미션일지 → 미션브리핑 → 튜토리얼/도움말 → PDA_UI → 기타(대사·시스템)', 10, False),
    ('· 서사(이메일·미션일지)가 톤/퀄리티에 가장 중요합니다.', 10, False),
    ('', 10, False),
    ('■ 예시 (이메일 시트 형식)', 12, True),
]
for i, (txt, sz, bold) in enumerate(legend, 1):
    c = lg.cell(row=i, column=1, value=txt)
    c.font = Font(name=FONT, size=sz, bold=bold)
lg.column_dimensions['A'].width = 120
# 예시 행
ex_r = len(legend) + 2
ex_hdr = ['위치', '원본(영문)', '번역본(현재 게임)', '참고(완전판)', '수정본(여기에 입력)', '차이']
ex_val = ['96.0',
          'Nephew, I miss your father dearly. He was like a brother to me. In fact, he was a brother to me.',
          '조카야, 네 아버지가 몹시 그립구나. 그는 나한테 형제 같았어. 사실, 형제였지.',
          '조카야, 네 아버지가 몹시 그립구나. 그는 나한테 형제 같았어. 사실, 형제였지.',
          '조카야, 네 아버지가 무척 그립구나. 그는 나에게 형제나 다름없었지. 아니, 사실 형제였어.',
          '']
for j, (h, v) in enumerate(zip(ex_hdr, ex_val), 1):
    hc = lg.cell(row=ex_r, column=j, value=h); hc.font = hdr_font; hc.fill = hdr_fill; hc.border = border
    vc = lg.cell(row=ex_r+1, column=j, value=v); vc.font = cell_font; vc.alignment = wrap; vc.border = border
    if j == 5: vc.fill = edit_fill
    lg.column_dimensions[get_column_letter(j)].width = COLS[j-1][1] if j <= len(COLS) else 20
lg.row_dimensions[ex_r+1].height = 60

# --- 종류별 시트 ---
for kind in ORDER:
    data = by_kind.get(kind, [])
    if not data: continue
    ws = wb.create_sheet(SHEETNAME[kind][:31])
    ws.freeze_panes = 'A2'
    ws.sheet_view.showGridLines = False
    for j, (h, w) in enumerate(COLS, 1):
        c = ws.cell(row=1, column=j, value=h)
        c.font = hdr_font; c.fill = hdr_fill; c.alignment = Alignment(wrap_text=True, vertical='center', horizontal='center'); c.border = border
        ws.column_dimensions[get_column_letter(j)].width = w
    for i, r in enumerate(data, 2):
        vals = [r['loc'], r['en'], r['cur'], r['ref'], '', r['differs']]
        for j, v in enumerate(vals, 1):
            c = ws.cell(row=i, column=j, value=v)
            c.font = cell_font; c.alignment = wrap; c.border = border
            if j == 5: c.fill = edit_fill
            if j == 1 and r['differs']: c.fill = diff_fill
    ws.auto_filter.ref = 'A1:F%d' % (len(data)+1)

wb.save('GTACTW_번역교정.xlsx')
print('저장: GTACTW_번역교정.xlsx (%d시트, %d행)' % (len(wb.sheetnames), len(rows)))
for s in wb.sheetnames:
    print('  -', s)
