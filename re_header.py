# -*- coding: utf-8 -*-
"""헤더가설 검증: [헤더4B: u16=2, u16=603][rec 603개 @0x4][글리프 @0x1358]
- rec k @ 0x4+k*4 = (w, fl, off), 글리프 = planar [(w-1)B 상단8행][(w-1)B 하단8행]
- 글리프를 실제로 렌더해 알아볼 수 있는 문자가 나오면 확정.
"""
import struct, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
raw = open('gtactw_jp_KR_149on.nds', 'rb').read()
TCB = 0x7a3200

h0, h1 = struct.unpack_from('<HH', raw, TCB)
print('헤더 후보 @0x0: u16=%d(0x%x), u16=%d(0x%x)' % (h0, h0, h1, h1))
print('  → count=%d 이면 rec끝 = 0x4 + %d*4 = 0x%x  (gap시작 0x970과 일치? %s)'
      % (h1, h1, 4 + h1*4, (4 + h1*4) == 0x970))

def rec(k): return struct.unpack_from('<BBH', raw, TCB + 4 + k*4)

def render(k, label=''):
    w, fl, off = rec(k)
    S = w - 1
    b = TCB + off
    cols = [raw[b+x] | (raw[b+S+x] << 8) for x in range(S)]
    print('\nrec[%d] %s w=%d fl=%d off=0x%x  (stride=%d, %dB)' % (k, label, w, fl, off, S, 2*S))
    for row in range(16):
        print('   ' + ''.join('#' if (cols[x] >> row) & 1 else '.' for x in range(S)))

# 처음 몇 글자 렌더 — 폰트 첫 글자는 보통 space/! / 숫자/영문
for k in range(0, 6):
    render(k)
# ASCII 영역 추정: 폰트가 ' !"#$...' 순이면 k=16근처가 '0'
for k in (15, 16, 17, 18):
    render(k)
