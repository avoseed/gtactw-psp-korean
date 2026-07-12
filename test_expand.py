# -*- coding: utf-8 -*-
"""용량확장 정밀실험: 첫 컨테이너를 늘리고 후속을 '빈틈없이 연속' 밀기.
이전 실험(빈틈 0xff)의 오해 해소. 순차스캔이면 연속밀기는 정상부팅.
블록끝 여유(299B) 내에서 총 +16 확장."""
import struct, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
raw = bytearray(open('gtactw_jp_KR_149on.nds', 'rb').read())

allc = []; pos = 0
while True:
    i = raw.find(b'DS_GXT', pos)
    if i < 0: break
    pos = i+1
    if 0 < struct.unpack_from('<H', raw, i+6)[0] <= 4000: allc.append(i)
allc = sorted(set(allc))
first = allc[0]

spans = []
for c in allc:
    n = struct.unpack_from('<H', raw, c+6)[0]
    p = c+8
    for _ in range(n):
        ln = struct.unpack_from('<H', raw, p)[0]; p += 2+2*ln
    spans.append((c, p))
block_end = spans[-1][1]
print('block 0x%x~0x%x, %d containers' % (first, block_end, len(allc)))

c0s, c0e = spans[0]
n0 = struct.unpack_from('<H', raw, c0s+6)[0]
p = c0s+8; laststart = None
for _ in range(n0):
    laststart = p
    ln = struct.unpack_from('<H', raw, p)[0]; p += 2+2*ln
lastlen = struct.unpack_from('<H', raw, laststart)[0]
c0 = bytearray(raw[c0s:c0e])
off_in = laststart - c0s
struct.pack_into('<H', c0, off_in, lastlen+8)
ins = bytes(c0[:off_in+2+2*lastlen]) + struct.pack('<8H', *([0x20]*8)) + bytes(c0[off_in+2+2*lastlen:])
newblock = ins
for (s, e) in spans[1:]:
    newblock += bytes(raw[s:e])
print('old %d, new %d (+%d)' % (block_end-first, len(newblock), len(newblock)-(block_end-first)))
assert first+len(newblock) <= 0x84ba01, 'overflow free space'
raw[first:first+len(newblock)] = newblock
for k in range(first+len(newblock), block_end): raw[k] = 0xff
open('gtactw_test_expand.nds', 'wb').write(bytes(raw))
print('gtactw_test_expand.nds created: c0 +16, rest continuous shift')
print('=> normal boot=sequential scan(expandable!), hang=offset ref')
