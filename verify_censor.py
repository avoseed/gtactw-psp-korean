# -*- coding: utf-8 -*-
"""검열 loc들의 json_si + 현재 tr 확인(정확 replace 위해)."""
import json, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
tr = json.load(open('translations.json', encoding='utf-8'))
cmap = json.load(open('nds_container_map.json', encoding='utf-8'))
cen = json.load(open('scratchpad/censor_found.json', encoding='utf-8'))
def js(ji, nsi):
    sm = {int(k): v for k, v in cmap[ji].get('strmap', {}).items()} if ji in cmap else {}
    return str(sm.get(nsi, nsi))
for c in cen:
    ji, nsi = c['loc'].split('.'); jsi = js(ji, int(nsi))
    cur = tr.get(ji, {}).get(jsi, '(없음)')
    print('[%s ->json%s] %s' % (c['loc'], jsi, c['type']))
    print('    현재: %s' % cur[:70])
    print('    제안핵심: %s' % c['fix'][:40])
