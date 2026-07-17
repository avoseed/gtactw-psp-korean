# -*- coding: utf-8 -*-
"""폰트B(gap 테이블 @0x970, 603엔트리)의 글리프 블롭 찾기.
B의 off는 이 컨테이너 밖 기준 → off범위/패킹으로 블롭 크기를 역산하고,
game.pak TOC에서 그 크기에 맞는 컨테이너를 찾아 base 후보로 렌더 검증."""
import struct, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
raw = open('gtactw_jp_KR_149on.nds', 'rb').read()
TCB = 0x7a3200; N = 603; GAP = 0x970
def rec(k): return struct.unpack_from('<BBH', raw, TCB + 4 + k*4)
def gap(k): return struct.unpack_from('<BBH', raw, TCB + GAP + k*4)

offs = [gap(k)[2] for k in range(N)]
ws = [gap(k)[0] for k in range(N)]
print('B off: min=0x%x max=0x%x  span=0x%x' % (min(offs), max(offs), max(offs)-min(offs)))
kmax = offs.index(max(offs))
print('  max off 엔트리: k=%d w=%d' % (kmax, ws[kmax]))
# 정렬됐나? 패킹 법칙?
mono = sum(1 for a, b in zip(offs, offs[1:]) if b > a)
print('  off 단조증가: %d / %d' % (mono, N-1))
# 증분 분포 vs 2*(w-1) / (w-1) / w
from collections import Counter
d = [(offs[k+1]-offs[k], ws[k]) for k in range(N-1)]
for name, f in (('2*(w-1)', lambda w: 2*(w-1)), ('w-1', lambda w: w-1), ('w', lambda w: w),
                ('w+1', lambda w: w+1), ('2*w', lambda w: 2*w), ('(w-1)+1', lambda w: w)):
    print('  증분==%-8s : %d / %d' % (name, sum(1 for dd, w in d if dd == f(w)), N-1))
print('  증분 최빈 8:', Counter(dd for dd, _ in d).most_common(8))
# B 글리프 블롭 총크기 추정 = maxoff + 마지막글리프크기 - minoff
est_end = max(offs) + 2*(ws[kmax]-1)
print('\nB 블롭 추정: [0x%x .. 0x%x) 크기 0x%x (%d B)' % (min(offs), est_end, est_end-min(offs), est_end-min(offs)))
print('  (A 블롭 크기 = 0x%x)' % (0x4d4a-0x1358))

# game.pak TOC에서 크기 근접 컨테이너 검색
fat_off = struct.unpack_from('<I', raw, 0x48)[0]
f193s, f193e = struct.unpack_from('<II', raw, fat_off + 193*8)
f194s = struct.unpack_from('<I', raw, fat_off + 194*8)[0]
toc = raw[f193s:f193e]
fat = struct.unpack_from('<I', toc, 0)[0]; nf = fat//8; sto = fat+8
nslots = (len(toc)-sto)//4
conts = []
for i in range(nf):
    eo = 4 + i*8
    off = (struct.unpack_from('<I', toc, eo+3)[0] & 0xFFFFFF) << 8
    sp = struct.unpack_from('<H', toc, eo+6)[0]
    size = struct.unpack_from('<I', toc, sto+(sp << 2))[0] if sp < nslots else 0
    conts.append((i, off, size))
target = est_end
print('\n크기가 B블롭(≥0x%x)을 담을 만한 컨테이너 (#663 인접 우선):' % target)
for i, off, size in conts:
    if abs(i-663) <= 6 and size > 0:
        print('   #%-4d pak-off 0x%-8x size 0x%-6x  file 0x%x  매직 %s'
              % (i, off, size, f194s+off, raw[f194s+off:f194s+off+8].hex()))
