# -*- coding: utf-8 -*-
"""수정본 엑셀 + 고유명사 영문화를 translations.json에 반영.
우선순위: 고유명사(영문) > 수정본 > 기존. 제어코드/개행 보존."""
import json, re, sys, io, shutil
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from openpyxl import load_workbook

XLSX = r'E:\download\GTACTW_번역교정_수정본.xlsx'
tr = json.load(open('translations.json', encoding='utf-8'))
proper = json.load(open('scratchpad/proper_final.json', encoding='utf-8'))  # {"ji.jsi": en}

shutil.copy('translations.json', 'translations.json.pre_rev')

# 1) 수정본 읽기
edits = {}   # (ji,jsi) -> text
wb = load_workbook(XLSX)
for s in wb.sheetnames:
    if s == '읽어주세요': continue
    ws = wb[s]
    hdr = [ws.cell(1, c).value for c in range(1, ws.max_column+1)]
    try:
        lc = hdr.index('위치')+1; ec = hdr.index('수정본(여기에 입력)')+1
    except ValueError:
        continue
    for r in range(2, ws.max_row+1):
        loc = ws.cell(r, lc).value
        v = ws.cell(r, ec).value
        if loc and v and str(v).strip():
            ji, jsi = str(loc).split('.')
            txt = str(v).replace(' ⏎ ', '\n').replace('⏎', '\n')
            edits[(ji, jsi)] = txt

# 2) 고유명사 영문화: 현재 tr값의 제어코드/래핑 보존하고 명칭만 영문으로
def re_englishize(cur, en):
    m = re.match(r'^((?:<[0-9a-fA-F]{2,4}>)*)(.*?)((?:<[0-9a-fA-F]{2,4}>)*)$', cur, re.S)
    pre, mid, post = m.groups()
    return pre + en + post

# 3) 반영
n_proper = n_edit = 0
for key, en in proper.items():
    ji, jsi = key.split('.')
    if ji in tr and jsi in tr[ji]:
        tr[ji][jsi] = re_englishize(tr[ji][jsi], en)
        n_proper += 1
proper_keys = set(proper.keys())
for (ji, jsi), txt in edits.items():
    if ('%s.%s' % (ji, jsi)) in proper_keys:  # 고유명사 우선
        continue
    if ji in tr:
        tr[ji][jsi] = txt
        n_edit += 1

json.dump(tr, open('translations.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('반영 완료: 고유명사 영문화 %d개, 수정본 %d개' % (n_proper, n_edit))
print('백업: translations.json.pre_rev')
# 수정된 컨테이너 목록
conts = set(ji for ji, _ in edits) | set(k.split('.')[0] for k in proper)
print('수정된 컨테이너 %d개: %s' % (len(conts), ','.join(sorted(conts, key=int))))
