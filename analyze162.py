# -*- coding: utf-8 -*-
"""컨테이너 162 3원 대조: NDS JP원본 / PSP EU(영문) / KR 현재롬.
목적: (1) strmap 오정렬 슬롯(17,25,47,48,87)의 올바른 문자열 결정
      (2) UI 밀림(위젯 2행 오프셋) 원인 후보 — 문자열 수/역할 어긋남 파악."""
import struct, json, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

OFF = 0x834800
def read_cont(path, off):
    raw = open(path, 'rb').read()
    assert raw[off:off+6] == b'DS_GXT', raw[off:off+8]
    n = struct.unpack_from('<H', raw, off+6)[0]
    p = off + 8; strs = []
    for _ in range(n):
        ln = struct.unpack_from('<H', raw, p)[0]; p += 2
        strs.append(list(struct.unpack_from('<%dH' % ln, raw, p))); p += 2*ln
    return strs

jp = read_cont(r'gtactw_jp.nds', OFF)          # NDS 일본어 원본
kr = read_cont(r'gtactw_jp_KR_149on.nds', OFF) # 현재 정본(수정 후)
print('NDS JP nstr=%d, KR nstr=%d' % (len(jp), len(kr)))

# KR 디코드(kr_assign 역참조)
a = json.load(open('kr_assign.json', encoding='utf-8'))
rev = {v: k for k, v in a.items()}
def kr_dec(sym):
    return ''.join(rev.get(c, '<%04x>' % c) for c in sym)

# PSP EU에서 대응 컨테이너 탐색: 'Settings' 단독 문자열 + 'Music Volume' 포함
eu = json.load(open('gxt_EU.json', encoding='utf-8'))
def eu_dec(sym):
    out = []
    for c in sym:
        if 0x20 <= c < 0x7f: out.append(chr(c))
        elif c == 0x100: out.append(' ')
        else: out.append('<%04x>' % c)
    return ''.join(out)

cands = []
for c in eu:
    txts = [eu_dec(s) for s in c['strings']]
    if any(t == 'Settings' for t in txts) and any('Music' in t and 'Volume' in t for t in txts):
        cands.append((c['off'], c['nstr'], txts))
print('EU 후보 컨테이너: %d개' % len(cands))
for off, n, txts in cands:
    print('  EU @0x%x nstr=%d' % (off, n))

# PSP JP 컨테이너 중 NDS162와 코드열이 가장 잘 맞는 것 탐색(정렬 확인용)
jpj = json.load(open('gxt_JP.json', encoding='utf-8'))
best = None
for c in jpj:
    strs = c['strings']
    m = sum(1 for i in range(min(len(strs), len(jp))) if strs[i] == jp[i])
    if best is None or m > best[0]:
        best = (m, c)
print('PSP JP 최적일치: %d/%d strings @0x%x nstr=%d' % (best[0], len(jp), best[1]['off'], best[1]['nstr']))

# 결과표: nds_si | JP원문코드(앞6) | KR현재 | EU(같은 인덱스, 각 후보)
sel = cands[0][2] if cands else None
rows = []
for si in range(len(jp)):
    jcodes = ' '.join('%04x' % x for x in jp[si][:6])
    krtxt = kr_dec(kr[si]) if si < len(kr) else ''
    eutxt = sel[si] if sel and si < len(sel) else ''
    rows.append('%3d | EU:%-40s | KR:%-30s | JP:%s' % (si, eutxt[:40], krtxt[:30], jcodes))
open(r'scratchpad\c162_table.txt', 'w', encoding='utf-8').write('\n'.join(rows))
print('wrote scratchpad/c162_table.txt (%d rows)' % len(rows))
