# -*- coding: utf-8 -*-
"""헤더보정 후 gap 정체: gap[k].w == rec[k].w 인가(=같은 문자집합의 2번째 글리프셋)?
그리고 gap의 off 기준(base) 후보를 렌더로 판정."""
import struct, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
raw = open('gtactw_jp_KR_149on.nds', 'rb').read()
TCB = 0x7a3200
N = 603
GAP = 0x970
def rec(k): return struct.unpack_from('<BBH', raw, TCB + 4 + k*4)
def gap(k): return struct.unpack_from('<BBH', raw, TCB + GAP + k*4)

# 1) 폭 전수 대조
same = sum(1 for k in range(N) if gap(k)[0] == rec(k)[0])
samefl = sum(1 for k in range(N) if gap(k)[1] == rec(k)[1])
print('gap[k].w == rec[k].w : %d / %d (%.1f%%)' % (same, N, 100*same/N))
print('gap[k].fl == rec[k].fl: %d / %d' % (samefl, N))
# 밀림 가설도 확인
for d in (1, -1):
    s = sum(1 for k in range(N-1) if gap(k)[0] == rec(k+d)[0] and 0 <= k+d < N)
    print('  (참고) gap[k].w == rec[k%+d].w : %d' % (d, s))

# 2) gap 테이블 크기: 603개면 끝 = GAP+603*4
print('\ngap 시작 0x%x, 603엔트리면 끝=0x%x, 글리프시작 0x1358까지 남는 바이트=%d'
      % (GAP, GAP + N*4, 0x1358 - (GAP + N*4)))

# 3) gap off 기준 후보 렌더 (rec[0]='+' 였으므로 gap[0]도 '+'의 다른 글리프여야)
w, fl, off = gap(0)
print('\ngap[0]: w=%d fl=%d off=0x%x' % (w, fl, off))
cands = {
    'off (직접)': off,
    'GAP+off': GAP + off,
    'off-0x8c': off - 0x8c,
    'GAP+off-0x8c': GAP + off - 0x8c,
    '0x1358+off-0x9f2': 0x1358 + off - 0x9f2,
    'off+0x966': off + 0x966,
}
for name, addr in cands.items():
    S = w - 1
    if not (0 <= addr and addr + 2*S <= 0x4d4a):
        print('  %-18s -> 0x%-5x (범위밖)' % (name, addr)); continue
    b = TCB + addr
    cols = [raw[b+x] | (raw[b+S+x] << 8) for x in range(S)]
    ink = sum(bin(c).count('1') for c in cols)
    print('\n  %-18s -> 0x%x (ink=%d)' % (name, addr, ink))
    for row in range(16):
        print('     ' + ''.join('#' if (cols[x] >> row) & 1 else '.' for x in range(S)))
