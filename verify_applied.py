# -*- coding: utf-8 -*-
"""정본 롬에 최신 번역 반영 현황 검증. 롬 디코드 vs translations.json 최신."""
import struct, json, re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
a = json.load(open('kr_assign.json', encoding='utf-8'))
rev = {v: k for k, v in a.items()}
tr = json.load(open('translations.json', encoding='utf-8'))
cmap = json.load(open('nds_container_map.json', encoding='utf-8'))
slot_ov = json.load(open('nds_slot_override.json', encoding='utf-8'))
raw = open('gtactw_jp_KR_149on.nds', 'rb').read()

def dec(s):
    o = []
    for c in s:
        if c == 0x0a: o.append('\n')
        elif c == 0x20: o.append(' ')
        elif 0x21 <= c < 0x7f: o.append(chr(c))
        elif c in rev: o.append(rev[c])
        elif 0xa8 <= c <= 0xc3: o.append('■')  # 버튼아이콘
        else: o.append('<%04x>' % c)
    return ''.join(o)
def norm(t): return re.sub(r'\s+', '', re.sub(r'<[0-9a-fA-F]{2,4}>|■', '', t))
def rom_str(ji, nds_si):
    off = int(cmap[ji]['nds_off']); n = struct.unpack_from('<H', raw, off+6)[0]
    p = off+8
    for i in range(n):
        ln = struct.unpack_from('<H', raw, p)[0]; p += 2
        if i == nds_si: return dec(list(struct.unpack_from('<%dH' % ln, raw, p)))
        p += 2*ln
    return ''
def want(ji, nds_si):
    if ji in slot_ov and str(nds_si) in slot_ov[ji]: return slot_ov[ji][str(nds_si)]
    sm = cmap[ji].get('strmap', {}); jsi = str(sm.get(str(nds_si), nds_si))
    return tr[ji].get(jsi, '')

# 주요 확인 항목 (ji, nds_si, 설명)
CHECK = [
 ('90', 140, '스팸이메일(사자상, 핵심누락 교정)'),
 ('96', 0, '케니 이메일 완전판'),
 ('90', 4, '스팸(풀리콕트 고객 전용)'),
 ('7', 25, '검열: 좆까!'),
 ('52', 6, '검열: 씹새끼'),
 ('86', 42, '검열: 자지'),
 ('86', 63, '검열: 호모새끼'),
 ('78', 62, '오역: 쩨쩨한 너한테'),
 ('191', 63, '오역: 스플릿 사이드스'),
 ('188', 231, '오역: 사기 치는 뱀'),
 ('162', 100, '오역: 후진 시 카메라'),
 ('149', 1161, '★149 마약명(미반영 예상)'),
 ('149', 273, '★149 오역 토너먼트(미반영 예상)'),
]
print('=== 롬 반영 현황 ===')
for ji, nsi, desc in CHECK:
    r = rom_str(ji, nsi); w = want(ji, nsi)
    ok = '✅반영' if norm(r) == norm(w) and norm(w) else ('⚠빈' if not norm(w) else '❌미반영')
    print('%s [%s.%d] %s' % (ok, ji, nsi, desc))
    print('    롬  : %s' % r.replace('\n', ' ')[:52])
    if ok != '✅반영':
        print('    최신: %s' % w.replace('\n', ' ')[:52])

# 전체 통계 (149 외)
print('\n=== 전체 일치율(149 외) ===')
match = mis = 0; mis_conts = {}
for ji, info in cmap.items():
    if ji not in tr or ji == '149': continue
    n = int(info['nstr'])
    for si in range(n):
        w = want(ji, si)
        if not norm(w): continue
        r = rom_str(ji, si)
        if norm(r) == norm(w): match += 1
        else:
            mis += 1; mis_conts[ji] = mis_conts.get(ji, 0) + 1
print('일치 %d, 불일치 %d (%.1f%% 반영)' % (match, mis, 100*match/max(1, match+mis)))
if mis_conts:
    top = sorted(mis_conts.items(), key=lambda x: -x[1])[:12]
    print('불일치 상위 컨테이너:', top)
