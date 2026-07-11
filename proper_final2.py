# -*- coding: utf-8 -*-
"""고유명사 영문화 최종 대상: 순수 명칭만(차량명·레이스명·브랜드 단독).
제외: 무기 일반명사, 게임액션, 문장형, 지명 단독."""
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
def norm(s): return re.sub(r'\s+', ' ', s).strip()

CARS = ['Banshee', 'Bullet GT', 'Cognoscenti', 'Comet', 'Coquette',
        'Hellenbach GT', 'Hellenbach', 'Infernus', 'Patriot', 'Rhino',
        'Sabre GT', 'Sabre', 'Sentinel', 'Rebla', 'Bulldozer']
BRANDS = ['Ammu-Nation', 'AmmuNation', 'Badger', 'Fully-Cocked', 'Fully Cocked',
          'Burger Shot', 'Sprunk', 'eCola', "Cluckin' Bell"]
RACE_SUFFIX = ['Streak', 'Charge', 'Burn-up', 'Flash', 'Assault$', 'Bully', 'Snake',
               'Sweep', 'Dynamo', 'Auto-trial', 'Classic', 'Rally', 'Bust Out',
               'Dust Up', 'Skirmish', 'Sprint$', 'Takedown', 'Take Down', 'Strike Out',
               'Park TT', "Comet's Tail", 'Chase', 'Open$', 'Dust Up TT']
# 제외: 무기·일반명사
WEAPON = ['Rifle', 'Pistol', 'Shotgun', 'SMG', 'Grenade', 'Uzi', 'Launcher',
          'Minigun', 'Flamethrower', 'Molotov', 'Sniper']
PLACE_SOLO = ['South Slopes', 'Charge Island', 'BOABO', 'Cerveza Heights', 'Schottler',
              'Willis', 'Fortside', 'South Bohan', 'Lancaster', 'Northwood', 'Suffolk',
              'Dukes', 'Algonquin', 'Broker', 'East Island City', 'Chinatown',
              'Little Italy', 'Bohan']

def has_verb_or_prep(en):
    return bool(re.search(r'\b(the|from|about|of|to|your|you|is|are|open|find|get|go)\b', en.lower())) \
        and not re.match(r'^[A-Z][a-z]+ (Open|Charge)$', en)

targets = {}
for ji in sorted(tr.keys(), key=lambda x: int(x)):
    idx = int(ji)
    if idx >= len(euj): continue
    for i, s in enumerate(euj[idx]['strings']):
        en = norm(eu_dec(s))
        if not en or len(en) > 26: continue
        kr = tr[ji].get(str(i), '')
        if not is_hangul(kr): continue
        if any(w in en for w in WEAPON): continue          # 무기 제외
        if en in PLACE_SOLO: continue                       # 지명 단독 제외
        if re.search(r'[.!?]', en): continue                # 문장 제외
        words = en.split()
        cat = None
        # 차량명 단독 (정확히 사전항목)
        if en in CARS: cat = '차량명'
        # 브랜드 단독/명칭 (문장 아님, 브랜드로 시작)
        elif any(en == b or en.startswith(b + ' ') for b in BRANDS) and not has_verb_or_prep(en):
            cat = '브랜드'
        # 레이스명: 2~4단어, 전부 대문자시작, 레이스접미
        elif 2 <= len(words) <= 4 and all(w[0].isupper() or w in ("of",) for w in words):
            for suf in RACE_SUFFIX:
                pat = suf[:-1] + '$' if suf.endswith('$') else re.escape(suf)
                if re.search(pat if suf.endswith('$') else (r'\b' + re.escape(suf) + r'\b'), en):
                    cat = '미션/레이스명'; break
            # 차량명+코스 (Sabre Strike Out 등)
            if not cat and words[0] in [c.split()[0] for c in CARS]:
                cat = '미션/레이스명'
        if cat:
            targets[(ji, str(i))] = (cat, en, kr)

from collections import Counter
print('최종 영문화 대상: %d개' % len(targets))
print('카테고리:', dict(Counter(v[0] for v in targets.values())))
print()
for cat in ['차량명', '미션/레이스명', '브랜드']:
    items = sorted([(k, v) for k, v in targets.items() if v[0] == cat],
                   key=lambda x: (int(x[0][0]), int(x[0][1])))
    print('=== %s (%d) ===' % (cat, len(items)))
    for (ji, jsi), (c, en, kr) in items:
        print('  %s.%s  %-22s → (현재:%s)' % (ji, jsi, en, kr[:16]))
json.dump({'%s.%s' % k: v[1] for k, v in targets.items()},
          open('scratchpad/proper_final.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print('\n-> scratchpad/proper_final.json')
