# -*- coding: utf-8 -*-
"""컨테이너 사이 갭(패딩) 구조 분석. 정렬 경계인지, 게임이 위치를 어떻게 찾는지 단서."""
import struct, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
raw = open('gtactw_jp_KR_149on.nds', 'rb').read()

allc = []; pos = 0
while True:
    i = raw.find(b'DS_GXT', pos)
    if i < 0: break
    pos = i+1
    if 0 < struct.unpack_from('<H', raw, i+6)[0] <= 4000: allc.append(i)
allc = sorted(set(allc))

spans = []
for c in allc:
    n = struct.unpack_from('<H', raw, c+6)[0]
    p = c+8
    for _ in range(n):
        ln = struct.unpack_from('<H', raw, p)[0]; p += 2+2*ln
    spans.append((c, p, n))

print('컨테이너 %d개' % len(allc))
# 각 컨테이너 시작 정렬 확인
aligns = {}
for c in allc:
    for a in (0x800,0x200,0x100,0x80,0x40,0x20,0x10,4):
        if c % a == 0:
            aligns[a] = aligns.get(a,0)+1
            break
print('시작주소 최대정렬 분포:', {hex(k):v for k,v in sorted(aligns.items(),reverse=True)})

# 갭 분석: 이전 컨테이너 끝 ~ 다음 컨테이너 시작
gaps = []
for k in range(1,len(spans)):
    prev_end = spans[k-1][1]
    cur_start = spans[k][0]
    gap = cur_start - prev_end
    gaps.append(gap)
print('갭 개수 %d, 합 %d, min %d, max %d' % (len(gaps), sum(gaps), min(gaps), max(gaps)))
# 갭 분포
from collections import Counter
gc = Counter(gaps)
print('갭 값 상위:', gc.most_common(10))
# 갭 내용(패딩 바이트) 샘플
for k in range(1,6):
    prev_end = spans[k-1][1]; cur_start = spans[k][0]
    print('  갭[%d] 0x%x~0x%x (%d): %s' % (k, prev_end, cur_start, cur_start-prev_end, raw[prev_end:cur_start].hex()))
# 다음 컨테이너 시작이 특정 정렬에 맞춰지나 (컨테이너 시작 - 이전끝)
# 각 컨테이너 시작이 이전끝을 올림한 정렬?
for align in (0x10,0x20,0x40,0x80,0x100,0x200):
    ok = sum(1 for k in range(1,len(spans)) if spans[k][0] == ((spans[k-1][1]+align-1)//align)*align)
    print('  정렬 0x%x로 올림 일치: %d/%d' % (align, ok, len(spans)-1))
