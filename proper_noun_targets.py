# -*- coding: utf-8 -*-
"""고유명사 영문화 대상 추출 + 카테고리별 규모.
컨테이너 149(지명/차량명/미션레이스명/지역) 위주로 looks_proper + 한글음역된 것."""
import json, re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

euj = json.load(open('gxt_EU.json', encoding='utf-8'))
tr = json.load(open('translations.json', encoding='utf-8'))

def eu_dec(sym):
    out = []
    for c in sym:
        if 0x20 <= c < 0x7f: out.append(chr(c))
        elif c == 0x100: out.append(' ')
        elif c == 0x0a: out.append(' ')
        elif 0xff00 <= c <= 0xff20: out.append('')
        else: out.append('')
    return ''.join(out).strip()

def has_alpha(t): return bool(re.search(r'[A-Za-z]', t))
def is_hangul(t): return bool(re.search(r'[가-힣]', t))
def looks_proper(t):
    if len(t) > 30 or not has_alpha(t): return False
    if re.search(r'[.!?]', t): return False
    if re.search(r'\b(the|you|your|a|to|of|and|is|are|press|hold|tap)\b', t.lower()):
        # 관사/대명사/동사 있으면 문장(단 지명 of는 예외처리)
        if not re.match(r'^[A-Z]', t): return False
    words = t.split()
    if not words: return False
    cap = sum(1 for w in words if w[:1].isupper())
    return cap >= max(1, len(words) - 1)

# 카테고리 힌트
CAR = set(['Rhino','Hellenbach','Banshee','Comet','Cognoscenti','Infernus','Patriot',
    'Sabre','Sentinel','Bullet','Coquette','Rebla','Sabre GT'])
PLACE = set(['Cerveza Heights','Chinatown','BOABO','Schottler','Willis','Fortside',
    'South Bohan','Lancaster','Little Italy','Northwood','Suffolk','Dukes','Algonquin',
    'Broker','Bohan','East Island City'])

targets = []
for ji in sorted(tr.keys(), key=lambda x: int(x)):
    idx = int(ji)
    if idx >= len(euj): continue
    strs = euj[idx]['strings']
    for i, s in enumerate(strs):
        en = eu_dec(s)
        if not looks_proper(en): continue
        kr = tr[ji].get(str(i), '')
        if not is_hangul(kr): continue   # 이미 영문이면 대상 아님
        # 카테고리
        cat = '기타명칭'
        if en in CAR or any(c in en for c in CAR): cat = '차량명'
        elif en in PLACE or any(p in en for p in PLACE): cat = '지명/구역'
        elif re.search(r'\b(TT|GT|Race|Rally|Trial|Sprint|Cup)\b', en): cat = '미션/레이스명'
        targets.append((ji, i, cat, en, kr))

from collections import Counter
print('고유명사 음역 대상: %d개' % len(targets))
print('카테고리:', dict(Counter(t[2] for t in targets)))
print('컨테이너별:', dict(Counter(t[0] for t in targets)))
print()
print('=== 샘플 (카테고리별) ===')
for cat in ['차량명', '지명/구역', '미션/레이스명', '기타명칭']:
    items = [t for t in targets if t[2] == cat]
    print('[%s] %d개:' % (cat, len(items)))
    for ji, i, c, en, kr in items[:8]:
        print('   %s.%d  %-24s → %s' % (ji, i, en[:24], kr[:20]))
json.dump([{'ji':t[0],'jsi':t[1],'cat':t[2],'en':t[3],'kr':t[4]} for t in targets],
          open('scratchpad/proper_targets.json','w',encoding='utf-8'), ensure_ascii=False)
print('-> scratchpad/proper_targets.json')
