# -*- coding: utf-8 -*-
"""오역 loc들의 정확한 json_si + 현재 tr 확인 + 마약명 위치 탐색."""
import json, re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
tr = json.load(open('translations.json', encoding='utf-8'))
cmap = json.load(open('nds_container_map.json', encoding='utf-8'))
euj = json.load(open('gxt_EU.json', encoding='utf-8'))
def eu_dec(sym):
    o = []
    for c in sym:
        if 0x20 <= c < 0x7f: o.append(chr(c))
        elif c == 0x100: o.append(' ')
        elif 0xff00 <= c <= 0xff20: o.append('')
        else: o.append('')
    return ''.join(o).strip()
def js(ji, nsi):
    sm = {int(k): v for k, v in cmap[ji].get('strmap', {}).items()} if ji in cmap else {}
    return str(sm.get(nsi, nsi))

LOCS = ['47.8','47.10','85.53','85.89','85.14','87.98','78.62','131.13','191.63',
        '149.767','34.1','126.5','188.231','165.52','162.108','166.60','162.156','149.273','149.354']
print('=== 오역 loc 현재값 ===')
for loc in LOCS:
    ji, nsi = loc.split('.'); jsi = js(ji, int(nsi))
    cur = tr.get(ji, {}).get(jsi, '(없음)')
    en = eu_dec(euj[int(ji)]['strings'][int(jsi)]) if int(jsi) < len(euj[int(ji)]['strings']) else '?'
    print('[%s ->json%s] EN:%s' % (loc, jsi, en[:40]))
    print('    현재: %s' % cur[:60])

print('\n=== 마약명 위치 탐색 ===')
DRUGS = ['Weed', 'Heroin', 'Cocaine', 'Ecstasy', 'Acid', 'Downers', 'Uppers', 'Ludes']
for ji in sorted(tr.keys(), key=lambda x: int(x)):
    idx = int(ji)
    if idx >= len(euj): continue
    for i, s in enumerate(euj[idx]['strings']):
        en = eu_dec(s)
        if en in DRUGS or (len(en) <= 12 and en in DRUGS):
            jsi = str(i)
            print('  %s.%s  EN:%-10s 현재tr:%s' % (ji, jsi, en, tr[ji].get(jsi, '')[:18]))
