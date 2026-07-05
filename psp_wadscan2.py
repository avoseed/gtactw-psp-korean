#!/usr/bin/env python3
"""ROM.WAD 전체 서브파일 종합 스캔 — 자막 폰트(AA/텍스처) 후보 재탐색."""
import struct
from collections import Counter
toc = open('psp/ROM.TOC', 'rb').read()
wad = open('psp/ROM.WAD', 'rb').read()
N = len(toc)//12
ent = [struct.unpack_from('<III', toc, k*12) for k in range(N)]
valid = [(h,o,s) for h,o,s in ent if 0<o<len(wad) and 0<s and o+s<=len(wad)]
print('valid subfiles:', len(valid))

# 매직 분포
mags = Counter()
for h,o,s in valid:
    mags[bytes(wad[o:o+4])] += 1
print('\n매직 분포(top20):')
for m,c in mags.most_common(20):
    pr = ''.join(chr(x) if 32<=x<127 else '.' for x in m)
    print('  %s %r : %d' % (m.hex(), pr, c))

# 텍스처/폰트 매직 검색 (GIM/TM2/PNG/font 등)
print('\n[텍스처/폰트 매직 서브파일]')
for h,o,s in valid:
    head = wad[o:o+16]
    if head[:4] in (b'.GIM', b'MIG\x00', b'\x89PNG') or head[:3]==b'GIM' or head[4:8]==b'MIG\x00' or head[:4]==b'GIM ':
        print('  off=0x%x size=%d magic=%s' % (o, s, head[:8].hex()))

# 큰 비-GXT 서브파일 (폰트 후보)
print('\n[큰 비-GXT 서브파일 (>20KB), 매직별]')
cnt=0
for h,o,s in sorted(valid, key=lambda e:-e[2]):
    if wad[o:o+6]==b'DS_GXT': continue
    if s < 20000: continue
    head=wad[o:o+8]
    pr=''.join(chr(x) if 32<=x<127 else '.' for x in head)
    cnt+=1
    if cnt<=30:
        print('  off=0x%08x size=%8d magic=%s %r' % (o,s,head.hex(),pr))
print('  ...(%d개 >20KB 비-GXT)'%cnt)

# GIM/MIG 전체 WAD 검색
print('\nWAD 전체 GIM 검색:', [hex(wad.find(m)) for m in (b'MIG.00', b'.GIM', b'MIG\x00\x00')])
