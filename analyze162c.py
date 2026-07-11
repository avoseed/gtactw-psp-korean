# -*- coding: utf-8 -*-
"""문제 구간(0-30, 12-30, 20-32, 42-54, 70-92) 대조표:
nds_si | strmap→jsi | JP원문 길이 | KR 현재 표시문자열 | EU[jsi] 영문 | tr[jsi] 한글"""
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

jp = read_cont(r'gtactw_jp.nds', OFF)
kr = read_cont(r'gtactw_jp_KR_149on.nds', OFF)
cmapj = json.load(open('nds_container_map.json', encoding='utf-8'))
sm = {int(k): v for k, v in cmapj['162']['strmap'].items()}
tr = json.load(open('translations.json', encoding='utf-8'))['162']
euj = json.load(open('gxt_EU.json', encoding='utf-8'))
eu = euj[162]['strings']  # EU[162] @0x2e1600 nstr=363 (서수 일치 확인됨)

a = json.load(open('kr_assign.json', encoding='utf-8'))
rev = {v: k for k, v in a.items()}
def kr_dec(sym): return ''.join(rev.get(c, '<%04x>' % c) for c in sym)
def eu_dec(sym):
    out = []
    for c in sym:
        if 0x20 <= c < 0x7f: out.append(chr(c))
        elif c == 0x100: out.append(' ')
        else: out.append('<%04x>' % c)
    return ''.join(out)

lines = []
for si in range(0, 100):
    jsi = sm.get(si)
    eutxt = eu_dec(eu[jsi]) if jsi is not None and jsi < len(eu) else ''
    trtxt = tr.get(str(jsi), '')
    lines.append('%3d | jsi=%3s | jplen=%2d | KR:%-24s | EU:%-36s | tr:%s'
                 % (si, jsi, len(jp[si]), kr_dec(kr[si])[:24], eutxt[:36], trtxt[:24]))
open(r'scratchpad\c162_cross.txt', 'w', encoding='utf-8').write('\n'.join(lines))
print('wrote scratchpad/c162_cross.txt')
