#!/usr/bin/env python3
"""GAME.PAK '20KP' 아카이브 구조 파악."""
import struct, re
d = open('psp/GAME.PAK', 'rb').read()
print('size', len(d))
print('header 64B:')
for r in range(0, 64, 16):
    print('  +%03x: %s  %s' % (r, ' '.join('%02x'%d[r+k] for k in range(16)),
          ''.join(chr(c) if 32<=c<127 else '.' for c in d[r:r+16])))
# 헤더 해석 시도
magic = d[:4]
v = struct.unpack_from('<I', d, 4)[0]
print('magic=%r  u32@4=0x%x(%d)' % (magic, v, v))
# u32 배열 앞부분
print('u32[0..16]:', ' '.join('0x%x'%struct.unpack_from('<I',d,i*4)[0] for i in range(16)))

# 평문 파일명 위치(.vehi 등) → 이름 테이블 찾기
names = list(re.finditer(rb'[ -~]{3,40}\.[a-z0-9]{2,4}\x00', d[:5_000_000]))
print('\n파일명(널종료) 첫 위치: 0x%x' % (names[0].start() if names else -1))
for m in names[:8]:
    print('  @0x%x %r' % (m.start(), m.group()))
# 이름 테이블 주변 구조(이름 앞에 오프셋/크기/해시?)
if names:
    nt = names[0].start()
    print('\n이름 테이블 시작 0x%x 앞 32B:' % nt)
    for r in range(max(0,nt-32), nt, 16):
        print('  +%x: %s' % (r, ' '.join('%02x'%d[r+k] for k in range(16))))
# 폰트/pgf 위치 재확인
print('\n.pgf @', [hex(d.find(b'.pgf'))])
print('"font" occurrences:', d.count(b'font'), 'first@', hex(d.find(b'font')))
# 'font' 주변(파일명일 수 있음)
fi = d.find(b'font')
if fi>=0: print('  around font:', d[fi-8:fi+20])
