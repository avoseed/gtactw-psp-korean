# -*- coding: utf-8 -*-
"""알려진 고유명사(지명·차량명·미션명·라디오국) 키워드로 EU 검색 → 컨테이너·현재번역."""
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

# 카테고리별 알려진 고유명사
GROUPS = {
    '지명(구역)': ['Cerveza', 'Chinatown', 'Kowloon', 'BOABO', 'Broker', 'Dukes',
                'Bohan', 'Algonquin', 'Northwood', 'Schottler', 'Lancaster',
                'East Island', 'Little Italy', 'Suffolk', 'Fortside', 'Willis'],
    '차량명': ['Sentinel', 'Hellenbach', 'Banshee', 'Cognoscenti', 'Infernus',
             'Comet', 'Sabre', 'Rhino', 'Coquette', 'Bullet', 'Rebla', 'Patriot'],
    '라디오국': ['Radio', 'The Mix', 'Deadmau5', 'Ticklah', 'Prairie Cartel'],
    '조직/갱': ['Triad', 'Spanish Lords', 'Midtown Gangsters', 'Angels of Death',
             'Yardies', 'Messina'],
    '기타고유': ['Yu Jian', 'Liberty City', 'Badger', 'Ammu-Nation'],
}

for grp, kws in GROUPS.items():
    print('=== %s ===' % grp)
    seen = set()
    for ji in sorted(tr.keys(), key=lambda x: int(x)):
        idx = int(ji)
        if idx >= len(euj): continue
        strs = euj[idx]['strings']
        for i, s in enumerate(strs):
            t = eu_dec(s)
            for kw in kws:
                if kw in t and len(t) <= 40:
                    key = (kw,)
                    krt = tr[ji].get(str(i), '')
                    tag = '%s.%d' % (ji, i)
                    line = '  [%s] "%s" → "%s"' % (tag, t[:34], krt[:34])
                    if line not in seen:
                        seen.add(line); print(line)
                    break
        if len(seen) > 40: break
