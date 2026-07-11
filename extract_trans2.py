# -*- coding: utf-8 -*-
"""번역교정 데이터 추출 v2: 종류(카테고리) + 화자 열 추가.
톤/어조 참고용으로 각 행에 종류와 화자를 표기.
컬럼: 위치 | 종류 | 화자 | 원본(영문) | 번역본(현재) | 참고(완전판) | 수정본(빈) | 차이"""
import json, re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

euj = json.load(open('gxt_EU.json', encoding='utf-8'))
tr = json.load(open('translations.json', encoding='utf-8'))
trn = json.load(open('translations_nds.json', encoding='utf-8'))

def eu_dec(sym, nl='\n'):
    out = []
    for c in sym:
        if 0x20 <= c < 0x7f: out.append(chr(c))
        elif c == 0x100: out.append(' ')
        elif c == 0x0a: out.append(nl)
        elif c == 0xff00: out.append('')
        elif 0xff01 <= c <= 0xff20: out.append('')
        else: out.append('<%04x>' % c)
    return ''.join(out).strip()

def has_alpha(t): return bool(re.search(r'[A-Za-z]', t))

# 화자 한글 표기
SPEAKER_KR = {
    'Huang': '황 리', 'Kenny': '케니 삼촌', 'Hsin': '신', 'Chan': '챈',
    'Zhou': '쩌우', 'Lester': '레스터', 'Heston': '헤스턴', 'Mel': '멜',
    'Melanie': '멜라니', 'Xin': '신(부하)', 'Xai': '자이', 'Ling': '링',
    "D'Avanzo": '다반조', 'Chen': '첸', 'Wade': '웨이드', 'Zhou Ming': '쩌우 밍',
}

# 컨테이너 종류 명시 매핑
CONT_KIND = {
    '90': '이메일(스팸/상점)', '94': '이메일', '95': '이메일', '96': '이메일(케니 등)',
    '166': '미션일지(황 리 독백)', '131': '미션 브리핑', '149': '튜토리얼/도움말',
    '162': 'PDA/UI', '63': '크레딧', '64': '크레딧',
}

NAME_RE = re.compile(r"^([A-Z][A-Za-z'\.]{1,14}(?: [A-Z][A-Za-z'\.]{1,14})?)$")
def first_line_name(en_text):
    """영문 첫 줄이 짧은 화자명이면 반환(개행으로 화자/본문 구분)."""
    fl = en_text.split('\n')[0].strip()
    if NAME_RE.match(fl) and len(fl) <= 16:
        return fl
    return ''

def classify(ji, asc):
    if ji in CONT_KIND: return CONT_KIND[ji]
    if not asc: return 'UI/시스템'
    avg = sum(len(t) for t in asc) / len(asc)
    dialog = sum(1 for t in asc if first_line_name(t))
    credit = sum(1 for t in asc if any(k in t.upper() for k in
        ['DIRECTOR', 'ARTIST', 'PRODUCER', 'ROCKSTAR', 'PROGRAMMER', 'DESIGNER', 'LEEDS']))
    if credit > len(asc) * 0.3: return '크레딧'
    if dialog > len(asc) * 0.3: return '스토리(컷씬 대사)'
    if len(asc) >= 60 and avg < 42: return 'NPC 잡담(거리)'
    if avg < 25: return 'UI/시스템'
    return '기타(안내·시스템)'

def speaker_of(en_text):
    nm = first_line_name(en_text)
    return SPEAKER_KR.get(nm, nm) if nm else ''

rows = []
for ji in sorted(tr.keys(), key=lambda x: int(x)):
    idx = int(ji)
    eu_strs = euj[idx]['strings'] if idx < len(euj) else []
    asc_all = [eu_dec(s) for s in eu_strs if has_alpha(eu_dec(s))]
    kind = classify(ji, asc_all)
    for jsi in sorted(tr[ji].keys(), key=lambda x: int(x) if x.isdigit() else 0):
        pub = tr[ji].get(jsi, '')
        if not pub.strip(): continue
        cur = trn[ji][jsi] if (ji in trn and jsi in trn[ji]) else pub
        en = ''
        if jsi.isdigit() and int(jsi) < len(eu_strs):
            en = eu_dec(eu_strs[int(jsi)])
        if not en or not has_alpha(en): continue
        spk = speaker_of(en)
        # 대사 화자 제거한 본문(원본/번역 대조 편의) — 유지: 원문은 그대로
        def show(s): return s.replace('\n', ' ⏎ ')
        rows.append({
            'loc': '%s.%s' % (ji, jsi), 'kind': kind, 'speaker': spk,
            'en': en.replace('\n', ' ⏎ '), 'cur': show(cur), 'ref': show(pub),
            'differs': '★' if cur.strip() != pub.strip() else '',
        })

print('추출 행: %d' % len(rows))
from collections import Counter
print('종류별:', dict(Counter(r['kind'] for r in rows)))
print('화자 있는 행:', sum(1 for r in rows if r['speaker']))
print('번역본≠참고(★):', sum(1 for r in rows if r['differs']))
json.dump(rows, open('scratchpad/trans_rows2.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('-> scratchpad/trans_rows2.json')
