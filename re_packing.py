# -*- coding: utf-8 -*-
"""가설검증:
H1) 테이블A 패킹 = off[k+1]-off[k] == 2*(w[k]-1)  (planar 2면, stride=w-1)
H2) A만으로 글리프영역 [0x1358..컨끝)이 전부 설명되는가 (=B는 글리프테이블이 아님)
H3) gap(0x970~0x1358)을 테이블로 볼 때 off증분 == f(w)인가
"""
import struct, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
raw = open('gtactw_jp_KR_149on.nds', 'rb').read()
TCB = 0x7a3200
def A(k): return struct.unpack_from('<BBH', raw, TCB + k*4)
def Bg(k): return struct.unpack_from('<BBH', raw, TCB + 0x970 + k*4)

# H1: A 패킹법칙 (슬롯1~603)
ok = bad = 0; bads = []
for k in range(1, 603):
    w, fl, off = A(k); w2, fl2, off2 = A(k+1)
    exp = 2*(w-1)
    if off2 - off == exp: ok += 1
    else:
        bad += 1
        if len(bads) < 8: bads.append((k, w, off, off2, off2-off, exp))
print('H1) A: off[k+1]-off[k] == 2*(w[k]-1) ?  일치 %d / 불일치 %d' % (ok, bad))
if bads: print('   불일치 예 (k,w,off,off+1,실증분,기대):', bads)

# H2: A 글리프 총량 vs 영역크기
tot = sum(2*(A(k)[0]-1) for k in range(1, 604))
lo = A(1)[2]; last = A(603); hi = last[2] + 2*(last[0]-1)
print('\nH2) A글리프 총바이트 = %d (0x%x)' % (tot, tot))
print('    A글리프 영역 = 0x%x .. 0x%x (크기 0x%x)' % (lo, hi, hi-lo))
print('    → A가 [0x1358..0x%x)를 빈틈없이 채움? %s' % (hi, tot == hi-lo))
print('    컨테이너 TOC크기=0x4cce, A글리프끝=0x%x → %s' % (hi, '초과!' if hi > 0x4cce else '이내'))

# H3: gap을 테이블로 볼 때 증분 법칙
print('\nH3) gap 테이블 가설: off증분 == f(w) ?')
for name, f in (('2*(w-1)', lambda w: 2*(w-1)), ('w-1', lambda w: w-1), ('w+1', lambda w: w+1),
                ('w', lambda w: w), ('2*w', lambda w: 2*w)):
    ok2 = sum(1 for k in range(633) if Bg(k+1)[2] - Bg(k)[2] == f(Bg(k)[0]))
    print('   %-9s 일치 %d / 633' % (name, ok2))

# gap 증분 vs 폭 실제 나열
print('\n   gap 처음 16개 (w, off, 증분):')
for k in range(16):
    w, fl, off = Bg(k); w1, _, off1 = Bg(k+1)
    print('     B[%2d] w%-2d off0x%-5x 증분%d' % (k, w, off, off1-off))
