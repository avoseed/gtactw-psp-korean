#!/usr/bin/env python3
"""PSP ROM.WAD 직접 스캔 — TOC 무관하게 텍스트/폰트 존재 확인 (PoC 타당성)."""
import struct

wad = open('psp/ROM.WAD', 'rb').read()
print('ROM.WAD %d bytes (%.1f MB)' % (len(wad), len(wad) / 1048576))

# 1) DS_GXT 텍스트 서브파일 전수 스캔
gxt = []
pos = 0
while True:
    i = wad.find(b'DS_GXT', pos)
    if i < 0:
        break
    nstr = struct.unpack_from('<H', wad, i + 6)[0]
    gxt.append((i, nstr))
    pos = i + 6
print('\n[TEXT] DS_GXT occurrences: %d' % len(gxt))
tot = 0
for off, nstr in gxt[:10]:
    print('   @0x%08x  nstr=%d' % (off, nstr))
for off, nstr in gxt:
    tot += nstr
print('   ... total %d DS_GXT, ~%d strings' % (len(gxt), tot))

# 2) 인트로/대표 GXT 디코드 표본 (포맷 호환 확인)
if gxt:
    off, nstr = gxt[0]
    pos = off + 8
    print('\n[GXT decode test] sub@0x%x nstr=%d 첫 6문자열:' % (off, nstr))
    for s in range(min(nstr, 6)):
        L = struct.unpack_from('<H', wad, pos)[0]; pos += 2
        syms = struct.unpack_from('<%dH' % L, wad, pos)[0:L] if L < 200 else ()
        pos += L * 2
        printable = ''.join(chr(c) if 32 <= c < 127 else '·' for c in syms[:40])
        print('   [%d] len=%d  %s' % (s, L, printable))

# 3) 폰트 후보 스캔: gtafontjp류 헤더 (u16 type∈{1,2,3}, u16 nGlyphs 50..6000) at 256-align
print('\n[FONT] header candidates (256-aligned, type/nGlyphs):')
cnt = 0
for off in range(0, len(wad) - 8, 256):
    t, ng = struct.unpack_from('<HH', wad, off)
    if t in (1, 2, 3) and 50 <= ng <= 6000:
        # 레코드 폭 바이트가 합리적인지 1차 확인 (NDS: {u8 w,u8 fl,u16 off})
        w0 = wad[off + 4]
        if 0 < w0 <= 64:
            cnt += 1
            if cnt <= 20:
                print('   @0x%08x type=%d nGlyphs=%d firstW=%d' % (off, t, ng, w0))
print('   (%d candidates)' % cnt)

# 4) PSP 특화: GIM/PNG/텍스처 폰트 흔적 (PSP는 텍스처 폰트일 수 있음)
print('\n[TEXTURE] PSP 텍스처/이미지 매직:')
for mg in (b'.GIM', b'MIG.', b'\x89PNG', b'GIM ', b'TIM2', b'\x10\x00\x00\x00'):
    c = wad.count(mg)
    if c:
        i = wad.find(mg)
        print('   %r : %d (first @0x%x)' % (mg, c, i))
