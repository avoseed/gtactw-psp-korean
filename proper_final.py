# -*- coding: utf-8 -*-
"""고유명사 영문화 대상 정밀 추출: 차량명·레이스명·브랜드만 (지명 제외).
화이트리스트(차량/브랜드 사전) + 레이스명 패턴. 현재 한글음역된 것만."""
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
def is_hangul(t): return bool(re.search(r'[가-힣]', t))

# 차량 모델명 사전 (GTA:CTW)
CARS = ['Banshee', 'Bullet GT', 'Bullet', 'Cognoscenti', 'Comet', 'Coquette',
        'Hellenbach GT', 'Hellenbach', 'Infernus', 'Patriot', 'Rhino', 'Sabre GT',
        'Sabre', 'Sentinel', 'Rebla', 'Bulldozer']
# 브랜드/제품명 사전
BRANDS = ['Ammu-Nation', 'AmmuNation', 'Ammu Nation', 'Badger', 'Fully Cocked',
          'Fully-Cocked', "Cluckin' Bell", 'Burger Shot', 'eCola', 'Sprunk']
# 레이스명 접미 패턴(지명+단어)
RACE_SUFFIX = ['Streak', 'Charge', 'Burn-up', 'Burn up', 'Flash', 'Sprint', 'Assault',
               'Bully', 'Snake', 'Sweep', 'Dynamo', 'Open', 'Auto-trial', 'Classic',
               'Rally', 'Bust Out', 'Take', 'Dust Up', 'Slopes', 'Park TT', "Comet's Tail"]

def norm(s): return re.sub(r'\s+', ' ', s).strip()

targets = {}   # (ji,jsi) -> (cat, en)
for ji in sorted(tr.keys(), key=lambda x: int(x)):
    idx = int(ji)
    if idx >= len(euj): continue
    strs = euj[idx]['strings']
    for i, s in enumerate(strs):
        en = norm(eu_dec(s))
        if not en or len(en) > 30: continue
        kr = tr[ji].get(str(i), '')
        if not is_hangul(kr): continue   # 이미 영문
        cat = None
        # 차량명: en 전체가 차량명이거나 "차량명 + TT/GT/코스"
        for c in CARS:
            if en == c or re.match(r'^%s\b' % re.escape(c), en):
                cat = '차량명'; break
        if not cat:
            for b in BRANDS:
                if b.lower().replace('-', '').replace(' ', '') in en.lower().replace('-', '').replace(' ', ''):
                    cat = '브랜드'; break
        if not cat:
            for suf in RACE_SUFFIX:
                if en.endswith(suf) or (suf in en and len(en.split()) >= 2 and en[0].isupper()):
                    # 레이스명: 대문자 시작 2단어+ 코스명
                    if not re.search(r'[.!?]', en) and en[0].isupper():
                        cat = '미션/레이스명'; break
        if cat:
            targets[(ji, str(i))] = (cat, en)

from collections import Counter
print('영문화 대상: %d개' % len(targets))
print('카테고리:', dict(Counter(v[0] for v in targets.values())))
print()
for cat in ['차량명', '미션/레이스명', '브랜드']:
    items = [(k, v) for k, v in targets.items() if v[0] == cat]
    print('=== %s (%d개) ===' % (cat, len(items)))
    for (ji, jsi), (c, en) in sorted(items, key=lambda x: (int(x[0][0]), int(x[0][1])))[:30]:
        kr = tr[ji].get(jsi, '')
        print('  %s.%s  %-22s  현재:%s' % (ji, jsi, en[:22], kr[:18]))
json.dump({'%s.%s' % k: v[1] for k, v in targets.items()},
          open('scratchpad/proper_final.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print('-> scratchpad/proper_final.json')
