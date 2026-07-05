#!/usr/bin/env python3
"""중첩 컨테이너(@0x05f8c000) 오프셋테이블 파싱 → AA 폰트 서브리소스 식별."""
import struct
wad = open('psp/ROM.WAD', 'rb').read()
BASE = 0x05f8c000
SIZE = 0x5868d5

# 오프셋 테이블: 첫 u32가 첫 데이터 오프셋 → 테이블 길이 = 그 값
first = struct.unpack_from('<I', wad, BASE)[0]
print('container @0x%x size=0x%x  first off=0x%x' % (BASE, SIZE, first))
if first % 4 == 0 and 4 <= first < SIZE:
    n = first // 4
    offs = [struct.unpack_from('<I', wad, BASE + i*4)[0] for i in range(n)]
    # 단조 증가 검증
    mono = all(offs[i] <= offs[i+1] for i in range(len(offs)-1))
    print('table entries=%d  monotonic=%s  last off=0x%x (size=0x%x)' % (n, mono, offs[-1], SIZE))
    # 서브리소스: [off[i], off[i+1])
    subs = []
    for i in range(n):
        o = offs[i]
        e = offs[i+1] if i+1 < n else SIZE
        subs.append((i, o, e - o))
    # AA 폰트 후보: 충분히 크고 type2 헤더
    print('\n[큰 서브리소스 + 폰트형 헤더]')
    fonts = []
    for i, o, sz in subs:
        if sz < 1000:
            continue
        ao = BASE + o
        t, ng = struct.unpack_from('<HH', wad, ao)
        tag = 'FONT?' if (t in (1,2,3) and 50 <= ng <= 8000) else ''
        if sz > 50000 or tag:
            print('  sub[%d] rel=0x%-7x size=0x%-7x hdr=%s t=%d ng=%d %s' % (
                i, o, sz, ' '.join('%02x'%wad[ao+k] for k in range(6)), t, ng, tag))
            if tag:
                fonts.append((i, ao, sz, ng))
    print('\n폰트형 서브리소스 %d개' % len(fonts))
    # 이전에 찾은 AA 후보들이 어느 sub에 속하는지
    print('\n[기존 AA 후보 매핑]')
    for tgt in (0x05fc7600, 0x061f3800, 0x0638db00, 0x063f6500):
        rel = tgt - BASE
        for i, o, sz in subs:
            if o <= rel < o + sz:
                print('  0x%08x -> sub[%d] rel=0x%x size=0x%x (offset into sub=0x%x)' % (tgt, i, o, sz, rel-o))
                break
else:
    print('first u32 not a table offset; different structure')
    print('first 32 u32:', ' '.join('%x'%struct.unpack_from('<I',wad,BASE+i*4)[0] for i in range(32)))
