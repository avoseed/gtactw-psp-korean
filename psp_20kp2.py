#!/usr/bin/env python3
"""20KP 인덱스 구조 역해독 1단계: 헤더 + 배열(해시/오프셋/크기) 위치 파악."""
import struct
d = open('psp/GAME.PAK', 'rb').read()
u32 = lambda o: struct.unpack_from('<I', d, o)[0]
u16 = lambda o: struct.unpack_from('<H', d, o)[0]

print('size=%d (0x%x)' % (len(d), len(d)))
cnt = u32(4)
print('magic=%r count@4=0x%x(%d)' % (d[:4], cnt, cnt))
print('\nheader u32[0..32]:')
for i in range(0, 32, 8):
    print('  [%2d] %s' % (i, ' '.join('%08x' % u32((i+j)*4) for j in range(8))))

# 데이터 시작 추정: 첫 DS_GXT 또는 알려진 콘텐츠
gxt = d.find(b'DS_GXT')
print('\nfirst DS_GXT @0x%x' % gxt)

# 증가하는 u32 런 탐색(오프셋 테이블 후보): 헤더~2MB 구간
def find_incr_runs(lo, hi, minlen=100):
    runs = []
    i = lo; start = None; prev = None
    while i < hi - 4:
        v = u32(i)
        if prev is not None and v >= prev and v < len(d) and (v - prev) < 0x200000:
            if start is None: start = i - 4
        else:
            if start is not None and (i - start) // 4 >= minlen:
                runs.append((start, i, (i-start)//4))
            start = None
        prev = v
        i += 4
    if start is not None and (i-start)//4 >= minlen:
        runs.append((start, i, (i-start)//4))
    return runs

runs = find_incr_runs(0x20, 0x300000, minlen=200)
print('\n증가 u32 런(오프셋테이블 후보, >=200):')
for s, e, n in runs[:12]:
    print('  0x%x..0x%x  n=%d  first=0x%x last=0x%x' % (s, e, n, u32(s), u32(e-4)))

# count*4, count*12 등 인덱스 크기와 데이터시작 정합 확인
for mult, lbl in [(4,'off only'),(8,'off+size'),(12,'hash+off+size'),(16,'h+o+s+x')]:
    idxend = 0x30 + cnt*mult
    print('  if entry=%dB: index ends @0x%x' % (mult*1, idxend))
