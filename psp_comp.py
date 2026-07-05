#!/usr/bin/env python3
"""GAME.PAK 압축 알고리즘 식별 시도."""
import struct, zlib
d = open('psp/GAME.PAK', 'rb').read()
# 0x800 정렬 오프셋에서 알려진 압축 헤더 검색
print('[zlib/gzip 헤더 검색 @0x800 정렬]')
zlib_hdrs = (b'\x78\x01', b'\x78\x9c', b'\x78\xda', b'\x78\x5e')
found=0
for off in range(0, len(d)-2, 0x800):
    h2 = d[off:off+2]
    if h2 in zlib_hdrs:
        # zlib 시도
        try:
            out = zlib.decompressobj().decompress(d[off:off+4096])
            if len(out) > 100:
                found+=1
                if found<=5: print('  zlib? @0x%x -> %d bytes decompressed'%(off,len(out)))
        except: pass
print('  zlib 헤더 후보:', found)

# LZ류 흔적: 자주 쓰는 게임 압축 매직
for mg,nm in [(b'LZ',' LZ'),(b'\x10',' LZSS(0x10)'),(b'\x11','LZ11(0x11)'),(b'RNC','RNC'),(b'\x1b\x4c\x5a','LZ4?'),(b'\x04\x22\x4d\x18','LZ4'),(b'CMP','CMP')]:
    print('  %r count=%d'%(nm,d.count(mg) if len(mg)>1 else 0))

# 고엔트로피 영역 샘플 바이트 분포 (압축이면 균일)
import math
from collections import Counter
def stats(o,n=4096):
    b=d[o:o+n]; c=Counter(b); N=len(b)
    e=-sum((v/N)*math.log2(v/N) for v in c.values())
    return e, len(c)
print('\n[샘플 영역 통계]')
for o in [0x10000, 0x100000, 0x1000000, 0x1cb1000, 0x5000000]:
    e,uniq=stats(o)
    print('  @0x%08x entropy=%.2f uniqueBytes=%d head=%s'%(o,e,uniq,d[o:o+12].hex()))

# male01.ped 파일(무압축, 경로보유) 주변 구조 — 파일 헤더 포맷 단서
o=0xdb800
print('\n[male01.ped 파일 헤더 @0x%x]'%o)
print('  ', d[o:o+64].hex())
print('  u32:', [hex(struct.unpack_from('<I',d,o+i*4)[0]) for i in range(8)])
