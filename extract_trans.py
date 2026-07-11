# -*- coding: utf-8 -*-
"""번역교정 스프레드시트용 데이터 추출.
컬럼: 위치 | 화자/맥락 | 원본(영문) | 번역본(현재롬) | 참고(완전판) | 수정본(빈칸)
- 영문 = gxt_EU.json[ji][jsi]
- 번역본 = 게임 실제표시 (tr_nds 축약 우선 = nds_full_kr tstr 로직)
- 참고 = translations.json 공용 완전판 (tr_nds와 다를때 유용)"""
import json, re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

euj = json.load(open('gxt_EU.json', encoding='utf-8'))
tr = json.load(open('translations.json', encoding='utf-8'))
trn = json.load(open('translations_nds.json', encoding='utf-8'))
try: slot_ov = json.load(open('nds_slot_override.json', encoding='utf-8'))
except: slot_ov = {}

CTRL = re.compile(r'<([0-9a-fA-F]{2,4})>')
def eu_dec(sym):
    out = []
    for c in sym:
        if 0x20 <= c < 0x7f: out.append(chr(c))
        elif c == 0x100: out.append(' ')
        elif c == 0x0a: out.append('\n')
        elif c == 0xff00: out.append('')       # color end
        elif 0xff01 <= c <= 0xff20: out.append('')  # 제어(색/버튼)
        else: out.append('<%04x>' % c)
    return ''.join(out).strip()

# 컨테이너 종류 힌트
KIND = {'96':'이메일','90':'이메일','94':'이메일','95':'이메일','166':'미션일지',
        '131':'미션브리핑','149':'튜토리얼/도움말','162':'PDA/UI'}

rows = []
for ji in sorted(tr.keys(), key=lambda x: int(x)):
    idx = int(ji)
    eu_strs = euj[idx]['strings'] if idx < len(euj) else []
    for jsi in sorted(tr[ji].keys(), key=lambda x: int(x) if x.isdigit() else 0):
        pub = tr[ji].get(jsi, '')
        if not pub.strip(): continue
        # 번역본(현재 롬): slot_override > tr_nds > tr
        cur = pub
        if ji in trn and jsi in trn[ji]: cur = trn[ji][jsi]
        # 영문
        en = ''
        if jsi.isdigit() and int(jsi) < len(eu_strs):
            en = eu_dec(eu_strs[int(jsi)])
        # 영문 없거나 순수기호면 스킵(번역대상 아님)
        if not en or not re.search(r'[A-Za-z]', en): continue
        kind = KIND.get(ji, '')
        # 개행 표시 통일
        def show(s): return s.replace('\n', ' ⏎ ')
        differs = '★' if cur.strip() != pub.strip() else ''
        rows.append({
            'loc': '%s.%s' % (ji, jsi),
            'kind': kind,
            'en': en.replace('\n', ' ⏎ '),
            'cur': show(cur),
            'ref': show(pub),
            'differs': differs,
        })

print('추출 행: %d' % len(rows))
# 종류별 분포
from collections import Counter
kc = Counter(r['kind'] or '기타' for r in rows)
print('종류별:', dict(kc))
print('번역본≠참고(★): %d' % sum(1 for r in rows if r['differs']))
json.dump(rows, open('scratchpad/trans_rows.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('-> scratchpad/trans_rows.json')
# 샘플
for r in rows[:3]:
    print(r['loc'], '|', r['en'][:40], '|', r['cur'][:40])
