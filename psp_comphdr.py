#!/usr/bin/env python3
"""압축 파일 헤더 포맷 식별: zlib 블롭 앞 메타 + 비-zlib 영역 헤더 + deadbeef 마커."""
import struct, zlib
d = open('psp/GAME.PAK', 'rb').read()
u32 = lambda o: struct.unpack_from('<I', d, o)[0]

# deadbeef 마커 분포 (파일 경계 추정)
import re
db = [m.start() for m in re.finditer(b'\xef\xbe\xad\xde', d)]
print('0xdeadbeef 마커 %d개. 처음 10:' % len(db), ['0x%x'%x for x in db[:10]])
if len(db) >= 3:
    gaps = [db[i+1]-db[i] for i in range(min(8,len(db)-1))]
    print('  마커 간격:', ['0x%x'%g for g in gaps])

# zlib 블롭 앞 32바이트(파일 헤더 추정)
zoff = [0x64b0800, 0x06455000, 0x06523000]
for z in zoff:
    print('\n=== zlib 블롭 @0x%x, 앞 32B (헤더?) ==='%z)
    for r in range(-32,8,16):
        b=d[z+r:z+r+16]
        print('  %+04x: %s  %s'%(r,' '.join('%02x'%c for c in b),''.join(chr(c) if 32<=c<127 else '.' for c in b)))

# 비-zlib 고엔트로피 영역 + 앞 헤더
print('\n=== 비-zlib 고엔트로피 @0x1cb1000, 앞뒤 ===')
o=0x1cb1000
for r in range(-48,16,16):
    b=d[o+r:o+r+16]
    print('  %+04x: %s  %s'%(r,' '.join('%02x'%c for c in b),''.join(chr(c) if 32<=c<127 else '.' for c in b)))

# deadbeef 직후 구조(파일 헤더) 표본
if db:
    o=db[0]
    print('\n=== 첫 deadbeef @0x%x 직후 48B ==='%o)
    for r in range(0,48,16):
        b=d[o+r:o+r+16]
        print('  +%x: %s  %s'%(r,' '.join('%02x'%c for c in b),''.join(chr(c) if 32<=c<127 else '.' for c in b)))
