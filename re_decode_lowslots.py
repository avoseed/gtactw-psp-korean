# -*- coding: utf-8 -*-
"""미사용 저슬롯(1~163)의 현재 글리프 정체 파악: 공백? 라틴? 가나? 실제 잉크?
title_font_kr 없이 직접 planar 디코드(16px, stride 렌더는 title_kr_patch식)."""
import struct, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
raw = open('gtactw_jp_KR_149on.nds', 'rb').read()
TCB = 0x7a3200
def xs(w): return 3 if w >= 16 else 0
def decode(slot):
    w, fl, off = struct.unpack_from('<BBH', raw, TCB + slot*4)
    b = TCB + off - xs(w)
    S = 15
    cols = []
    for x in range(S):
        lo = raw[b+x]; hi = raw[b+S+x]
        cols.append(lo | (hi << 8))
    ink = sum(bin(c).count('1') for c in cols)
    return w, fl, off, cols, ink

# 대표 저슬롯 잉크량 프로파일 (공백=0잉크)
print('저슬롯 잉크 프로파일(w/off/ink):')
blank = 0; inked = []
for s in list(range(1, 40)) + list(range(90, 110)) + list(range(150, 164)):
    w, fl, off, cols, ink = decode(s)
    tag = 'BLANK' if ink == 0 else ('ink%d' % ink)
    if ink == 0: blank += 1
    else: inked.append(s)
    if s < 20 or ink == 0 or s in (100, 150, 163):
        print('  s%-4d code0x%04x w%-2d off0x%-4x ink=%s' % (s, 0x4023+s, w, off, tag))

# 전체 1~163 잉크 통계
allblank = [s for s in range(1, 164) if decode(s)[4] == 0]
allink = [s for s in range(1, 164) if decode(s)[4] > 0]
print('\nslot 1~163: 공백(ink0) %d개, 잉크있음 %d개' % (len(allblank), len(allink)))
print('  공백 슬롯 예:', allblank[:20])
print('  잉크 슬롯 예:', allink[:20])
# 잉크 슬롯 몇 개 시각화(16x16)
print('\n잉크 저슬롯 비트맵(있으면 라틴/가나/기호 판별):')
for s in allink[:4]:
    w, fl, off, cols, ink = decode(s)
    print(' slot%d (code0x%x) w%d:' % (s, 0x4023+s, w))
    for row in range(16):
        line = ''.join('#' if (cols[x] >> row) & 1 else '.' for x in range(min(w+1, 15)))
        print('   ' + line)
