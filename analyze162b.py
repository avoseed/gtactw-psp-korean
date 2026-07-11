# -*- coding: utf-8 -*-
"""162 정렬 2단계: PSP JP @0x2f5c00(363) ↔ EU 대응 컨테이너 찾기(서수/구조),
NDS JP(273) ↔ PSP JP(363) 집합/LCS 정렬로 nds_si→psp_si(=json_si) 도출."""
import struct, json, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

OFF = 0x834800
def read_cont(path, off):
    raw = open(path, 'rb').read()
    n = struct.unpack_from('<H', raw, off+6)[0]
    p = off + 8; strs = []
    for _ in range(n):
        ln = struct.unpack_from('<H', raw, p)[0]; p += 2
        strs.append(tuple(struct.unpack_from('<%dH' % ln, raw, p))); p += 2*ln
    return strs

jp_nds = read_cont(r'gtactw_jp.nds', OFF)
jpj = json.load(open('gxt_JP.json', encoding='utf-8'))
euj = json.load(open('gxt_EU.json', encoding='utf-8'))

# PSP JP 컨테이너 서수
jp_off = 0x2f5c00
jp_idx = next(i for i, c in enumerate(jpj) if c['off'] == jp_off)
jp_psp = [tuple(s) for s in jpj[jp_idx]['strings']]
print('PSP JP 컨테이너 서수: %d/%d nstr=%d' % (jp_idx, len(jpj), len(jp_psp)))

# EU 컨테이너: 같은 서수 + nstr 비교
print('EU 총 %d개' % len(euj))
for k in range(max(0, jp_idx-2), min(len(euj), jp_idx+3)):
    print('  EU[%d] @0x%x nstr=%d' % (k, euj[k]['off'], euj[k]['nstr']))
eu363 = [(i, c) for i, c in enumerate(euj) if c['nstr'] == len(jp_psp)]
print('EU nstr=363 컨테이너: %s' % [(i, hex(c['off'])) for i, c in eu363[:10]])

def eu_dec(sym):
    out = []
    for c in sym:
        if 0x20 <= c < 0x7f: out.append(chr(c))
        elif c == 0x100: out.append(' ')
        else: out.append('<%04x>' % c)
    return ''.join(out)

# NDS↔PSP JP 문자열 집합 일치도
set_nds = set(jp_nds); set_psp = set(jp_psp)
inter = set_nds & set_psp
print('NDS JP 고유문자열 %d, PSP JP %d, 교집합 %d' % (len(set_nds), len(set_psp), len(inter)))

# LCS 정렬 nds→psp
n, m = len(jp_nds), len(jp_psp)
L = [[0]*(m+1) for _ in range(n+1)]
for i in range(n-1, -1, -1):
    for j in range(m-1, -1, -1):
        L[i][j] = L[i+1][j+1]+1 if jp_nds[i] == jp_psp[j] else max(L[i+1][j], L[i][j+1])
mapping = {}
i = j = 0
while i < n and j < m:
    if jp_nds[i] == jp_psp[j]:
        mapping[i] = j; i += 1; j += 1
    elif L[i+1][j] >= L[i][j+1]: i += 1
    else: j += 1
print('LCS 일치 %d/%d' % (len(mapping), n))
unmapped = [i for i in range(n) if i not in mapping]
print('미매핑 nds_si:', unmapped)
json.dump({str(k): v for k, v in mapping.items()},
          open(r'scratchpad\nds2psp_162.json', 'w', encoding='utf-8'))

# EU 후보가 정해지면 표 생성 (첫 nstr=363 EU 사용, 서수 근접 우선)
if eu363:
    cand = min(eu363, key=lambda t: abs(t[0]-jp_idx))
    eu_strs = [eu_dec(s) for s in cand[1]['strings']]
    print('선택 EU[%d] @0x%x' % (cand[0], cand[1]['off']))
    rows = []
    for si in range(n):
        psi = mapping.get(si)
        eutxt = eu_strs[psi] if psi is not None and psi < len(eu_strs) else '(미매핑)'
        rows.append('%3d -> psp:%3s | %s' % (si, psi if psi is not None else ' - ', eutxt[:60]))
    open(r'scratchpad\c162_roles.txt', 'w', encoding='utf-8').write('\n'.join(rows))
    print('wrote scratchpad/c162_roles.txt')
