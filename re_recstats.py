# -*- coding: utf-8 -*-
"""컨테이너 #663 rec테이블(604) off 분포 실측 → 확장 재배치 전략 결정.
glyph영역 시작 = 0x970(컨테이너-상대). off가 0x970 미만을 가리키는 슬롯이 있으면
'전체 off += delta' 방식이 저슬롯을 깨므로 그 개수/정체를 파악."""
import struct, sys, io, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
raw = open('gtactw_jp_KR_149on.nds', 'rb').read()
TCB = 0x7a3200; N = 604
CONT_START = 0x7a3200; CONT_END = 0x7a7ece   # #663 (re_container.py)
GLYPH_LO_REL = N*4  # 0x970
def xshift(w): return 3 if w >= 16 else 0

offs = []
below = []   # glyph주소(off-xshift)가 rec테이블(<0x970) 안
zero = 0
inglyph = []
maxend = 0
for s in range(N):
    w, fl, off = struct.unpack_from('<BBH', raw, TCB + s*4)
    offs.append(off)
    gaddr = off - xshift(w)   # 컨테이너-상대 glyph 시작
    if off == 0: zero += 1
    if gaddr < GLYPH_LO_REL:
        below.append((s, w, off, gaddr))
    else:
        inglyph.append((s, gaddr))
        maxend = max(maxend, gaddr + 2*15)  # stride15 2plane
print('N=%d, glyph영역-상대시작=0x%x, 컨테이너크기=0x%x' % (N, GLYPH_LO_REL, CONT_END-CONT_START))
print('off==0 슬롯: %d개 (미사용)' % zero)
print('glyph<0x970(rec테이블 안 가리킴) 슬롯: %d개' % len(below))
print('  예:', [(s,'w%d'%w,'off0x%x'%o,'g0x%x'%g) for s,w,o,g in below[:12]])
print('glyph>=0x970 슬롯: %d개, 최대끝=0x%x (컨테이너끝-상대=0x%x)' % (len(inglyph), maxend, CONT_END-CONT_START))
print('glyph영역 슬랙: 0x%x .. 0x%x = 0x%x bytes 여유' % (maxend, CONT_END-CONT_START, (CONT_END-CONT_START)-maxend))

# 0x970 근처(신규 rec[604] 자리) 어느 슬롯 glyph가 점유?
lo, hi = GLYPH_LO_REL, GLYPH_LO_REL + 64
occ = [(s,g) for s,g in inglyph if g < hi and g+30 > lo]
print('\n신규 rec자리 [0x%x..0x%x) 겹치는 glyph 슬롯: %s' % (lo, hi, occ[:10]))
